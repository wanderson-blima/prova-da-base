"""Junta as execuções gravadas em docs/dados.js, que a página lê sem servidor e sem chave, e refaz o pacote para baixar.

    python montar_pagina.py
"""
import json
import re
import sys
import zipfile
from pathlib import Path

from teste_de_conhecimento.documento import dividir
from teste_de_conhecimento.relatorio import carregar, por_pergunta

RAIZ = Path(__file__).parent
PACOTE = RAIZ / "docs" / "teste-de-conhecimento-ia.zip"
# Nada que identifique a máquina ou a conta de quem gravou pode ir para a página.
PROIBIDO = re.compile(r"\b[A-Za-z]:[\\/]|/Users/|/home/|sk-ant-|[\w.+-]+@(?!tamborim\.example)[\w-]+\.\w+", re.I)


def achar_proibido(arquivo: Path) -> str | None:
    texto = arquivo.read_text(encoding="utf-8")
    if arquivo.suffix == ".json":
        texto = texto.replace("\\n", "\n")  # "limitam a:" e quebra de linha pareceria um caminho do Windows
    achado = PROIBIDO.search(texto)
    return achado and achado[0]


def bastidores(e: dict) -> dict:
    """O que a tela "assistir" precisa além das respostas: de onde saiu cada peça e quanto tempo levou de verdade."""
    segundos = {}
    for u in e["uso"]:
        etapa = u["etapa"].split(":")[0]
        # as três sessões de resposta correm ao mesmo tempo; as outras etapas somam as tentativas
        segundos[etapa] = max(segundos.get(etapa, 0), u["segundos"]) if etapa == "responder" else segundos.get(etapa, 0) + u["segundos"]
    return {
        "trechos": e["combinado"]["trechos"],
        "pergunta_do_trecho": [p.get("trecho") for p in e["prova"]["perguntas"]],
        "nota_do_trecho": [n["trecho"] for n in e["estudo"]["notas"]],
        "citacoes": [n["citacao"] for n in e["estudo"]["notas"]],
        "letras": e["correcao"]["chave"],
        "derrubadas": len(e["prova"]["derrubadas"]),
        "segundos": round(sum(segundos.values())),
        "tempos": {etapa: round(s) for etapa, s in segundos.items()},
    }


def montar(pasta_das_execucoes: Path, destino: Path) -> None:
    execucoes, portao = [], {}
    for pasta in sorted(pasta_das_execucoes.glob("*/5-resultado.json")):
        pasta = pasta.parent
        if pasta.name.startswith("simulado-"):
            continue
        for arquivo in filter(Path.is_file, pasta.rglob("*")):
            if achado := achar_proibido(arquivo):
                raise SystemExit(f"{arquivo}: tem dado que não pode ser publicado ({achado[:4]}…)")
        e = carregar(pasta)
        c, r = e["combinado"], e["resultado"]
        if "agente" in c:  # a prova feita pelo agente que consome a base, e não pelas notas
            portao[pasta.name.removeprefix("agente-")] = {"resultado": r, "perguntas": [{"n": p["n"], "tipo": p["tipo"], "pergunta": p["pergunta"], **p["quem"]["so_notas"]} for p in por_pergunta(e)]}
            continue
        cenario = "antiga" if c["estudar_de"] != c["documento"] else "politica" if c["documento"].startswith("politica") else "lgpd"
        execucoes.append({
            "pasta": pasta.name, "cenario": cenario, "semente": c["semente"], "modelo": c["modelo"], "corretor": c["corretor"],
            "resultado": r, "perguntas": por_pergunta(e), "notas": [n["texto"] for n in e["estudo"]["notas"]],
            "custo": round(sum(u["custo"] for u in e["uso"]), 2), "pedidos": len(e["uso"]),
            "bastidores": bastidores(e),
        })  # fmt: skip
    documentos = {
        nome: [{"secao": t.secao, "texto": t.texto} for t in dividir((RAIZ / "documentos" / arquivo).read_text(encoding="utf-8"))]
        for nome, arquivo in {"politica": "politica-3.0.md", "antiga": "politica-2.0.md", "lgpd": "lgpd-capitulos-1-a-3.md"}.items()
    }
    caso = pasta_das_execucoes / "caso.json"
    if portao and caso.exists():
        portao["base"] = json.loads(caso.read_text(encoding="utf-8"))[-1]["base"]
    dados = json.dumps({"execucoes": execucoes, "portao": portao, "documentos": documentos}, ensure_ascii=False).replace("</", "<\\/")
    destino.write_text(f"window.DADOS = {dados};\n", encoding="utf-8", newline="\n")
    print(f"{len(execucoes)} execuções em {destino} ({destino.stat().st_size // 1024} KB)")



def do_pacote() -> dict[str, Path]:
    """O que a pessoa baixa: o projeto inteiro, menos os vídeos e o que é de cada computador."""
    soltos = [RAIZ / n for n in ("README.md", "LICENSE", "requirements.txt", ".gitignore", ".gitattributes", "iniciar.bat", "iniciar.sh")] + list(RAIZ.glob("*.py"))
    pastas = [a for p in ("teste_de_conhecimento", "documentos", "docs", "execucoes") for a in (RAIZ / p).rglob("*")]
    fora = lambda a: "__pycache__" in a.parts or a == PACOTE or any(p.startswith("simulado-") for p in a.parts)  # noqa: E731
    return {f"teste-de-conhecimento-ia/{a.relative_to(RAIZ).as_posix()}": a for a in sorted(soltos + pastas) if a.is_file() and not fora(a)}


def empacotar(destino: Path = PACOTE) -> None:
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nome, arquivo in do_pacote().items():
            if arquivo.suffix in (".py", ".md", ".bat", ".sh", ".txt") and (achado := achar_proibido(arquivo)) and arquivo.name not in ("montar_pagina.py", "testar.py"):
                raise SystemExit(f"{arquivo}: tem dado que não pode ser publicado ({achado[:4]}…)")
            item = zipfile.ZipInfo(nome, (2026, 12, 31, 0, 0, 0))  # data fixa: pacote igual quando nada mudou
            item.compress_type, item.external_attr = zipfile.ZIP_DEFLATED, (0o755 if arquivo.suffix == ".sh" else 0o644) << 16
            z.writestr(item, arquivo.read_bytes())
    print(f"pacote em {destino} ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    montar(RAIZ / "execucoes", RAIZ / "docs" / "dados.js")
    empacotar()
