"""Um agente de exemplo, que responde com a base em uso. É ele que o WhatsApp, o Google Chat ou o seu portal chamariam.

    python agente.py                     API da Anthropic
    python agente.py --via claude-code   Claude Code instalado

    curl -H "Content-Type: application/json" -d '{"pergunta": "Em quantos dias a pessoa é respondida?"}' http://127.0.0.1:8770/perguntar

Ele lê a base a cada pergunta, então uma versão nova passa a valer na hora, sem reiniciar nem mudar nada aqui.
"""
import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from teste_de_conhecimento.executar import Execucao, perguntar
from teste_de_conhecimento.guardar import Base
from teste_de_conhecimento.modelos import criar

NAO_SEI = "Não achei isso nas minhas notas, então prefiro não responder."


class Agente:
    def __init__(self, base: Base, modelo, pasta="minhas-provas/agente", assunto: str | None = None, teto: float = 5.0):
        self.base, self.modelo, self.assunto, self.uso = base, modelo, assunto, Execucao(pasta, teto)

    def responder(self, pergunta: str) -> dict:
        v = self.base.em_uso(self.assunto)
        if not v:
            return {"resposta": "Ainda não tenho nenhuma base em uso.", "versao": None, "titulo": "", "notas": []}
        r = perguntar(self.uso, v["titulo"], v["notas"], pergunta[:1000], [], self.modelo)
        return {"resposta": r["resposta"] or NAO_SEI, "versao": v["id"], "titulo": v["titulo"], "notas": [n["n"] for n in r["notas"]]}


def servir(agente: Agente, porta: int) -> ThreadingHTTPServer:
    class Porta(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            corpo = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20_000))
            # Só este computador, e só quem manda JSON: assim outro site aberto no navegador não gasta o seu crédito.
            local = self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")
            if not local or self.path != "/perguntar" or self.headers.get_content_type() != "application/json":
                return self.send_error(404)
            try:
                pergunta = json.loads(corpo)["pergunta"]
                codigo, dados = 200, agente.responder(str(pergunta))
            except (ValueError, KeyError, TypeError):
                codigo, dados = 400, {"erro": 'Mande {"pergunta": "..."}.'}
            except Exception as erro:
                codigo, dados = 502, {"erro": type(erro).__name__}
            corpo = json.dumps(dados, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

    return ThreadingHTTPServer(("127.0.0.1", porta), Porta)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--via", choices=["api", "claude-code", "simulado"], default="api")
    p.add_argument("--modelo", default="claude-opus-5-6")
    p.add_argument("--base", default="base.sqlite")
    p.add_argument("--assunto", help="qual documento, quando a base guarda mais de um")
    p.add_argument("--teto", type=float, default=5.0, help="gasto máximo em US$ (padrão: 5)")
    p.add_argument("--porta", type=int, default=8770)
    a = p.parse_args()
    base = Base(a.base)
    v = base.em_uso(a.assunto)
    print(f"Respondendo em http://127.0.0.1:{a.porta}/perguntar com: {v['titulo'] if v else 'nenhuma base ainda, veja python base.py'}\nCtrl+C para parar.")
    try:
        servir(Agente(base, criar(a.via, a.modelo), assunto=a.assunto, teto=a.teto), a.porta).serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
