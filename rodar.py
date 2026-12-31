"""Aplica a prova a um documento seu, ou a um agente que já existe.

    python rodar.py documentos/politica-3.0.md --via simulado          sem chave e sem custo
    python rodar.py meu-documento.md                                   API da Anthropic
    python rodar.py meu-documento.md --via claude-code                 Claude Code instalado
    python rodar.py documentos/politica-3.0.md --estudar documentos/politica-2.0.md
    python rodar.py meu-documento.md --publicar                        se passar, as notas vão para a base em uso
    python rodar.py meu-documento.md --agente http://127.0.0.1:8770/perguntar      a prova é feita pelo seu agente

O comando termina com 0 quando a base pode ir para uso, 1 quando não pode e 2 quando a prova não chegou ao fim.
É por esse número que outro sistema sabe se segue ou se para.
"""
import argparse
import sys
from pathlib import Path

from teste_de_conhecimento.arquivos import ArquivoNaoServe
from teste_de_conhecimento.documento import ler
from teste_de_conhecimento.decidir import LIBERA
from teste_de_conhecimento.executar import PeloEndereco, TetoDeGasto, estimar, executar
from teste_de_conhecimento.guardar import Base
from teste_de_conhecimento.modelos import PRECOS, ErroDoModelo, criar
from teste_de_conhecimento.relatorio import NOMES, TITULOS, escrever, pct


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("documento", help="arquivo .md, .txt, .docx ou .pdf")
    p.add_argument("--estudar", metavar="ARQUIVO", help="tira as notas de outro arquivo, por exemplo uma versão antiga")
    p.add_argument("--via", choices=["api", "claude-code", "simulado"], default="api")
    p.add_argument("--modelo", default="claude-opus-5-6", help="quem estuda, cria a prova e responde")
    p.add_argument("--corretor", default="claude-sonnet-5-6", help="quem confere a prova e corrige às cegas")
    p.add_argument("--tamanho", type=float, default=0.5, help="limite das notas em relação ao texto (padrão: 0.5, metade)")
    p.add_argument("--semente", type=int, default=1, help="muda o sorteio dos trechos")
    p.add_argument("--saida", help="pasta da execução; se já existir, continua de onde parou")
    p.add_argument("--teto", type=float, default=5.0, help="gasto máximo em US$ (padrão: 5)")
    p.add_argument("--agente", metavar="ENDERECO", help="faz a prova com um agente que atende por HTTP, em vez de estudar o documento")
    p.add_argument("--prova-de", metavar="PASTA", help="usa as mesmas perguntas de outra execução deste documento")
    p.add_argument("--publicar", action="store_true", help="se a base for liberada, põe as notas em uso")
    p.add_argument("--base", default="base.sqlite", help="arquivo onde as notas em uso ficam (padrão: base.sqlite)")
    p.add_argument("--sim", action="store_true", help="não pergunta antes de gastar")
    a = p.parse_args()
    if a.agente and (a.estudar or a.publicar):
        p.error("com --agente não há notas para estudar nem para publicar, porque a base é a dele")
    try:
        ler(a.documento), a.estudar and ler(a.estudar)
        agente = PeloEndereco(a.agente) if a.agente else None
    except (ArquivoNaoServe, ErroDoModelo, OSError) as erro:
        print(erro)
        return 2

    if a.via == "simulado":
        print("Modelo simulado: testa o caminho, não mede nada de verdade.")
    else:
        conhecido = a.modelo in PRECOS and a.corretor in PRECOS
        print(f"Custo estimado: até US$ {estimar(ler(a.documento)[1], a.modelo, a.corretor, 'prova' if agente else 'tudo'):.2f}{', sem contar o que o seu agente gasta' if agente else ''}" if conhecido else "Sem preço cadastrado para este modelo.")
        if a.via == "claude-code":
            print("Pelo Claude Code, o uso sai do seu plano; o valor é só a comparação com a API.")
        if not a.sim and input("Continuar? [s/N] ").strip().lower() != "s":
            return 2

    nome = Path(a.documento).stem + (f"-estudando-{Path(a.estudar).stem}" if a.estudar else "-agente" if agente else "")
    pasta = Path(a.saida or f"execucoes/{a.via}-{nome}-{a.semente}")
    try:
        r = executar(a.documento, pasta, criar(a.via, a.modelo), criar(a.via, a.corretor), a.semente, a.estudar,
                     None if a.via == "simulado" else a.tamanho, a.teto, print, agente=agente, prova_de=a.prova_de)  # fmt: skip
    except (ErroDoModelo, TetoDeGasto) as erro:
        print(f"\nParei: {erro}\nO que já foi feito está em {pasta}. Rode o mesmo comando para continuar.")
        return 2
    print(f"\n{TITULOS[r['veredito']].upper()}. {r['frase']}")
    for quem, m in r["placar"].items():
        print(f"  {'O agente' if agente and quem == 'so_notas' else NOMES[quem]:<20} acerto {pct(m['acerto']):>4}   armadilhas evitadas {m['armadilhas_evitadas']} de {m['armadilhas']}   respostas erradas {m['afirmou_errado']}")
    print(f"\nRelatório: {escrever(pasta)}")
    liberada = r["veredito"] in LIBERA
    if a.publicar:
        print(f"Em uso: versão {Base(a.base).publicar(pasta)} em {a.base}" if liberada else "Nada mudou na base: a versão que estava em uso continua.")
    return 0 if liberada else 1


if __name__ == "__main__":
    raise SystemExit(main())
