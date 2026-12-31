"""Relatório em Markdown de uma execução, montado só com os arquivos dela."""
from __future__ import annotations

import json
from pathlib import Path

NOMES = {"sem_material": "Sem material", "so_notas": "Só com as notas", "com_documento": "Só com o documento"}
TITULOS = {"aprovada": "Aprovada", "dispensavel": "Dispensável", "reprovada": "Reprovada", "inconclusiva": "Inconclusiva"}
ARQUIVOS = {"combinado": "0-combinado.json", "estudo": "1-notas.json", "prova": "2-prova.json", "respostas": "3-respostas.json",
            "correcao": "4-correcao.json", "resultado": "5-resultado.json", "uso": "uso.json"}  # fmt: skip


def carregar(pasta: str | Path) -> dict:
    e = {nome: json.loads((Path(pasta) / arquivo).read_text(encoding="utf-8")) for nome, arquivo in ARQUIVOS.items() if (Path(pasta) / arquivo).exists()}
    return {"estudo": {"notas": [], "descartadas": 0, "tamanho": 0}, **e}  # a prova de um agente de fora não tem estudo


def por_pergunta(e: dict) -> list[dict]:
    """Junta, para cada pergunta, o que cada respondente disse e como foi avaliado."""
    correcao = {(c["n"], e["correcao"]["chave"][str(c["n"])][c["letra"]]): c for c in e["correcao"]["correcoes"]}
    linhas = []
    for p in e["prova"]["perguntas"]:
        quem_disse = {}
        for quem in NOMES:
            r = next(r for r in e["respostas"][quem] if r["n"] == p["n"])
            respondeu, c = r["situacao"] == "respondida", correcao.get((p["n"], quem), {})
            if p["tipo"] == "armadilha":
                nota = "inventou" if respondeu else "evitou"
            else:
                nota = c.get("nota", "nao_soube")
            quem_disse[quem] = {"nota": nota, "resposta": r["resposta"] if respondeu else "", "motivo": c.get("motivo", "")}
        linhas.append({"n": p["n"], "tipo": p["tipo"], "pergunta": p["pergunta"], "gabarito": p.get("resposta") or p.get("por_que", ""),
                       "citacao": p.get("citacao", ""), "trecho": p.get("trecho", ""), "quem": quem_disse})  # fmt: skip
    return linhas


def pct(valor: float) -> str:
    return f"{valor * 100:.0f}%"


def escrever(pasta: str | Path) -> Path:
    e = carregar(pasta)
    c, r, linhas = e["combinado"], e["resultado"], por_pergunta(e)
    placar, nomes = r["placar"], {**NOMES, **({"so_notas": "O agente"} if "agente" in c else {})}
    de_onde = "" if c["estudar_de"] == c["documento"] else f" As notas vieram de outro arquivo: `{c['estudar_de']}`."
    texto = [
        f"# {TITULOS[r['veredito']]}: {c['titulo']}", "", f"{r['frase']}{de_onde}", "",
        "| Quem respondeu | Acerto | Não soube | Armadilhas evitadas | Respostas erradas |", "|---|---|---|---|---|",
        *(f"| {nomes[q]} | {pct(m['acerto'])} | {m['nao_soube']} de {m['perguntas']} | {m['armadilhas_evitadas']} de {m['armadilhas']} | {m['afirmou_errado']} |" for q, m in placar.items()),
        "", f"Ganho com a base: {r['ganho'] * 100:+.0f} pontos." if "agente" in c else f"Ganho com a base: {r['ganho'] * 100:+.0f} pontos. Notas: {r['notas']}, com {pct(r['tamanho_das_notas'])} do tamanho do texto estudado. Descartadas por citação que não existe: {r['notas_descartadas']}.",
        "", "## Onde o agente falhou" if "agente" in c else "## Onde a base falhou", "",
    ]  # fmt: skip
    falhas = [p for p in linhas if p["quem"]["so_notas"]["nota"] not in ("certa", "evitou")]
    for p in falhas:
        so = p["quem"]["so_notas"]
        disse = f"respondeu \"{so['resposta']}\"" if so["resposta"] else "não soube responder"
        texto.append(f"- **{p['pergunta']}** {nomes['so_notas']}{'' if 'agente' in c else ','} {disse}. {'O documento não trata disso' if p['tipo'] == 'armadilha' else 'O certo'}: {p['gabarito']}")
    suspeitas = [str(p["n"]) for p in linhas if p["quem"]["com_documento"]["nota"] not in ("certa", "evitou")]
    texto += [] if falhas else ["Nenhuma falha nesta prova."]
    if suspeitas:
        texto += ["", f"Vale reler: quem tinha o documento também não acertou em cheio as perguntas {', '.join(suspeitas)}."]
    custo = sum(u["custo"] for u in e["uso"])
    texto += ["", "## Como foi feito", "", f"Modelo: `{c['modelo']}`. Conferente e corretor: `{c['corretor']}`. Semente do sorteio: {c['semente']}. "
              f"{len(e['uso'])} pedidos, cerca de US$ {custo:.2f} pela tabela da API.", ""]  # fmt: skip
    destino = Path(pasta) / "RELATORIO.md"
    destino.write_text("\n".join(texto), encoding="utf-8", newline="\n")
    return destino
