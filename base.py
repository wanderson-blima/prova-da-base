"""A base de conhecimento, onde os agentes leem.

    python base.py ver                                 o que está guardado e o que está em uso
    python base.py publicar execucoes/politica-1       põe em uso as notas de uma prova que passou
    python base.py importar notas.json --titulo "Política de Dados, versão 2.0"     traz uma base que já existia, sem prova
    python base.py voltar 1                            volta para uma versão do histórico
"""
import argparse
import json
import sys
from pathlib import Path

from teste_de_conhecimento.guardar import Base, NaoLiberada

NOMES = {"aprovada": "aprovada na prova", "dispensavel": "aprovada, mas o modelo já sabia", "sem_prova": "sem prova"}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("acao", choices=["ver", "publicar", "importar", "voltar"])
    p.add_argument("alvo", nargs="?", help="a pasta da prova, o arquivo de notas ou o número da versão")
    p.add_argument("--titulo", help="título do documento, ao importar")
    p.add_argument("--base", default="base.sqlite", help="arquivo da base (padrão: base.sqlite)")
    a = p.parse_args()
    if a.acao != "ver" and not a.alvo or a.acao == "importar" and not a.titulo:
        p.error("faltou dizer o que " + a.acao + (" e o --titulo" if a.acao == "importar" else ""))
    base = Base(a.base)
    try:
        if a.acao == "publicar":
            print(f"Entrou a versão {base.publicar(a.alvo)}.")
        elif a.acao == "importar":
            notas = json.loads(Path(a.alvo).read_text(encoding="utf-8"))
            notas = notas["notas"] if isinstance(notas, dict) else notas
            print(f"Entrou a versão {base.importar(a.titulo, Path(a.alvo).name, [n if isinstance(n, dict) else {'texto': str(n)} for n in notas])}, sem prova.")
        elif a.acao == "voltar":
            base.voltar(int(a.alvo))
    except (NaoLiberada, ValueError, OSError) as erro:
        print(erro)
        return 1
    for v in base.versoes():
        print(f"{'em uso   ' if v['em_uso'] else 'histórico'}  versão {v['id']}  {v['notas']:>3} notas  {NOMES[v['veredito']]}  {v['titulo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
