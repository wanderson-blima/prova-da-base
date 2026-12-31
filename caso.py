"""O caso completo, do agente desatualizado ao agente em dia, com modelo real. São duas provas, as duas com as mesmas perguntas.

    python caso.py --via claude-code

1. A base em uso saiu da política 2.0 e nunca passou por prova.
2. Chega a política 3.0, e o agente em uso faz a prova dela.
3. As notas da 3.0, que já passaram na prova (execucoes/politica-1), entram na base.
4. O mesmo agente, sem mudar nada nele, faz a mesma prova de novo.
"""
import argparse
import json
import sys
import tempfile
import threading
from pathlib import Path

from agente import Agente, servir
from teste_de_conhecimento.documento import ler
from teste_de_conhecimento.executar import PeloEndereco, executar
from teste_de_conhecimento.guardar import Base
from teste_de_conhecimento.modelos import criar
from teste_de_conhecimento.relatorio import escrever

RAIZ = Path(__file__).parent
NOVA, VELHA, EXECUCOES = RAIZ / "documentos/politica-3.0.md", RAIZ / "documentos/politica-2.0.md", RAIZ / "execucoes"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--via", choices=["api", "claude-code"], default="api")
    a = p.parse_args()
    aluno, corretor = criar(a.via, "claude-opus-5-6"), criar(a.via, "claude-sonnet-5-6")
    with tempfile.TemporaryDirectory() as pasta:
        base, historia = Base(Path(pasta) / "base.sqlite"), []

        def prova(nome: str) -> None:
            agente = Agente(base, aluno, EXECUCOES / nome / "agente")
            porta = servir(agente, 0)  # porta livre
            threading.Thread(target=porta.serve_forever, daemon=True).start()
            endereco = PeloEndereco(f"http://127.0.0.1:{porta.server_address[1]}/perguntar")
            endereco.nome = "agente de exemplo (agente.py)"
            print(f"\n{nome}: agente com {base.em_uso()['titulo']}")
            r = executar(NOVA, EXECUCOES / nome, aluno, corretor, avisar=print, agente=endereco, prova_de=EXECUCOES / "politica-1", teto=2.0)
            porta.shutdown()
            escrever(EXECUCOES / nome)
            print(r["veredito"], {q: m["acerto"] for q, m in r["placar"].items()})
            historia.append({"prova": nome, "veredito": r["veredito"], "base": [{k: v[k] for k in ("id", "titulo", "veredito", "notas", "em_uso")} for v in base.versoes()]})

        base.importar(ler(VELHA)[0], VELHA.name, json.loads((EXECUCOES / "antiga-1/1-notas.json").read_text(encoding="utf-8"))["notas"])
        prova("agente-antes")
        base.publicar(EXECUCOES / "politica-1")
        prova("agente-depois")
        (EXECUCOES / "caso.json").write_text(json.dumps(historia, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
