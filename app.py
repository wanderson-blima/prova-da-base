"""Abre a conversa no navegador, para testar com um documento seu.

    python app.py                       usa a API da Anthropic ou o Claude Code, o que estiver pronto
    python app.py --via claude-code     escolhe por onde
    python app.py --via simulado        sem chave e sem custo, só para ver o caminho

Só biblioteca padrão. O servidor atende apenas este computador, e os arquivos ficam em minhas-provas/.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import secrets
import shutil
import sys
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from montar_pagina import bastidores
from teste_de_conhecimento.arquivos import TIPOS, ArquivoNaoServe
from teste_de_conhecimento.documento import ler
from teste_de_conhecimento.executar import TetoDeGasto, estimar, executar, perguntar
from teste_de_conhecimento.modelos import PRECOS, ErroDoModelo, criar
from teste_de_conhecimento.relatorio import carregar, escrever, por_pergunta

RAIZ = Path(__file__).parent
MAX_ARQUIVO = 25_000_000
EXEMPLOS = ("politica-3.0.md", "politica-2.0.md", "lgpd-capitulos-1-a-3.md")
NOMES = {"api": "API da Anthropic", "claude-code": "Claude Code", "simulado": "Modelo simulado"}


def ha_credencial() -> bool:
    """Só vê se existe; nunca abre nem mostra."""
    if any(os.environ.get(v) for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
        return True
    padrao = Path(os.environ.get("APPDATA", ""), "Anthropic") if os.name == "nt" else Path.home() / ".config/anthropic"
    return any((Path(os.environ.get("ANTHROPIC_CONFIG_DIR") or padrao) / "credentials").glob("*.json"))


def vias(pedida: str | None) -> list[dict]:
    falta_sdk = importlib.util.find_spec("anthropic") is None
    como = "fechar e abrir pelo iniciar.bat ou iniciar.sh, que instala o que falta" if falta_sdk else "entrar na conta com ant auth login, ou definir ANTHROPIC_API_KEY antes de abrir"
    todas = [
        {"id": "api", "nome": NOMES["api"], "pronta": not falta_sdk and ha_credencial(), "como": como,
         "link": "https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart"},
        {"id": "claude-code", "nome": NOMES["claude-code"], "pronta": bool(shutil.which("claude")), "como": "instalar e entrar na sua conta",
         "link": "https://claude.com/claude-code"},
    ]
    if pedida == "simulado":
        todas.append({"id": "simulado", "nome": NOMES["simulado"], "pronta": True, "como": "", "link": ""})
    return sorted(todas, key=lambda v: (v["id"] != pedida, not v["pronta"]))


def explicar(erro: BaseException) -> str:
    """O que dizer a quem está na tela. Nada que pareça chave passa daqui."""
    texto, nome = str(erro), type(erro).__name__
    if isinstance(erro, (ArquivoNaoServe, ErroDoModelo, TetoDeGasto, SystemExit)):
        frase = texto
    elif nome == "AuthenticationError" or "authentication" in texto.lower():
        frase = "A credencial da API não foi aceita. No terminal, rode: ant auth login, ou defina ANTHROPIC_API_KEY e abra o aplicativo de novo."
    elif "credit balance" in texto.lower():
        frase = "A conta da API está sem crédito."
    elif nome == "RateLimitError":
        frase = "A API pediu para esperar um pouco. O que já foi feito está guardado, então dá para continuar daqui."
    elif nome in ("APIConnectionError", "APITimeoutError", "TimeoutExpired"):
        frase = "Não consegui falar com o modelo. O que já foi feito está guardado, então dá para continuar daqui."
    else:
        frase = f"{nome}: {texto}"
    return re.sub(r"sk-" r"ant-[\w-]+", "(chave)", frase)[:400]


class Documento:
    """Um documento enviado e as provas feitas com ele. Fica em minhas-provas/<id>/."""

    def __init__(self, pasta: Path, arquivo: Path):
        self.pasta, self.arquivo = pasta, arquivo
        self.titulo, self.trechos = ler(arquivo)
        self.via, self.estudo, self.provas = None, None, 0

    def ficha(self, app: "App") -> dict:
        com_preco = app.modelo in PRECOS and app.corretor in PRECOS
        custo = {p: round(estimar(self.trechos, app.modelo, app.corretor, p), 2) if com_preco else None for p in ("estudo", "prova")}
        return {"id": self.pasta.name, "arquivo": self.arquivo.name, "titulo": self.titulo, "trechos": len(self.trechos), "custo": custo}


class App:
    def __init__(self, via=None, modelo="claude-opus-5-6", corretor="claude-sonnet-5-6", teto=5.0, pasta=RAIZ / "minhas-provas", criar=criar):
        self.pedida, self.modelo, self.corretor, self.teto, self.pasta, self.criar = via, modelo, corretor, teto, Path(pasta), criar
        self.documentos: dict[str, Documento] = {}
        self.ocupado = threading.Lock()  # uma prova por vez: ninguém gasta duas vezes por clicar duas vezes

    def estado(self) -> dict:
        return {"vias": vias(self.pedida), "modelo": self.modelo, "corretor": self.corretor, "teto": self.teto, "tipos": TIPOS}

    def receber(self, nome: str, dados: bytes) -> dict:
        nome = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", Path(nome.replace("\\", "/")).name).strip(". ")[-80:] or "documento.txt"
        if Path(nome).suffix.lower() not in TIPOS:
            raise ArquivoNaoServe(f"Só leio {', '.join(TIPOS)}.")
        pasta = self.pasta / secrets.token_hex(6)
        pasta.mkdir(parents=True)
        (pasta / nome).write_bytes(dados)
        try:
            doc = Documento(pasta, pasta / nome)
        except Exception:
            shutil.rmtree(pasta)  # acabou de ser criada, só com o arquivo que não serviu
            raise
        self.documentos[pasta.name] = doc
        return doc.ficha(self)

    def _modelos(self, doc: Documento, via: str):
        doc.via = doc.via or via  # a prova inteira sai do mesmo lugar, mesmo que troquem a escolha no meio
        return self.criar(doc.via, self.modelo), self.criar(doc.via, self.corretor)

    def estudar(self, doc: Documento, via: str, mandar) -> None:
        aluno, corretor = self._modelos(doc, via)
        doc.estudo = executar(doc.arquivo, doc.pasta / "prova-1", aluno, corretor, tamanho=self._tamanho(doc), teto=self.teto, so_estudar=True)
        mandar({"tipo": "notas", **doc.estudo})

    def provar(self, doc: Documento, via: str, nova: Documento | None, mandar) -> None:
        """`nova`: outra versão do documento. As notas continuam as mesmas, e a prova sai dela."""
        aluno, corretor = self._modelos(doc, via)
        n = doc.provas + 1
        pasta = doc.pasta / (f"prova-{n}" if not nova else f"prova-{n}-{nova.pasta.name}")
        r = executar((nova or doc).arquivo, pasta, aluno, corretor, semente=n, estudar_de=doc.arquivo if nova else None, tamanho=self._tamanho(doc),
                     teto=self.teto, estudo=doc.estudo, avisar=lambda texto: mandar({"tipo": "etapa", "n": int(texto[0])}),
                     ao_terminar=lambda etapa, dados: mandar({"tipo": etapa, **({"quem": dados["quem"]} if etapa == "respondeu" else {})}))  # fmt: skip
        doc.provas = n
        escrever(pasta)
        e = carregar(pasta)
        mandar({"tipo": "resultado", "execucao": {
            "resultado": r, "perguntas": por_pergunta(e), "bastidores": bastidores(e), "modelo": self.modelo, "corretor": self.corretor,
            "custo": round(sum(u["custo"] for u in e["uso"]), 2), "relatorio": f"/api/relatorio?id={doc.pasta.name}&prova={pasta.name}"}})  # fmt: skip

    def perguntar(self, doc: Documento, via: str, pergunta: str, antes: list[dict]) -> dict:
        if not doc.estudo:
            raise ArquivoNaoServe("Ainda não estudei este documento.")
        antes = [{"pergunta": str(a.get("pergunta", ""))[:1000], "resposta": str(a.get("resposta", ""))[:2000]} for a in antes[-3:]]
        return perguntar(doc.pasta / "conversa", doc.titulo, doc.estudo["notas"], pergunta[:1000], antes, self._modelos(doc, via)[0], self.teto)

    @staticmethod
    def _tamanho(doc: Documento) -> float | None:
        return None if doc.via == "simulado" else 0.5


class Porta(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # a resposta em partes termina quando a conexão fecha
    extensions_map = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml",
                      ".woff2": "font/woff2", ".jpg": "image/jpeg", ".zip": "application/zip", "": "application/octet-stream"}  # fmt: skip

    def __init__(self, *a, app: App, **k):
        self.app = app
        super().__init__(*a, directory=str(RAIZ / "docs"), **k)

    def log_message(self, *a):
        pass

    def list_directory(self, _):
        self.send_error(404)

    def _desta_maquina(self) -> bool:
        """Outro site aberto no navegador não pode gastar o crédito de ninguém: o endereço tem de ser o local, e os
        pedidos que gastam levam um cabeçalho que só esta página consegue mandar."""
        porta = self.server.server_address[1]
        donos = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
        origem = self.headers.get("Origin")
        return self.headers.get("Host") in donos and (origem is None or urlparse(origem).netloc in donos)

    def _json(self, dados, codigo=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if not self._desta_maquina():
            return self.send_error(403)
        url = urlparse(self.path)
        if url.path == "/":
            self.send_response(302)
            self.send_header("Location", "/conversar.html")
            return self.end_headers()
        if url.path == "/api/estado":
            return self._json(self.app.estado())
        if url.path == "/api/relatorio":
            q = parse_qs(url.query)
            doc, nome = self.app.documentos.get(q.get("id", [""])[0]), q.get("prova", [""])[0]
            arquivo = doc and re.fullmatch(r"prova-[\w-]+", nome) and doc.pasta / nome / "RELATORIO.md"
            if not arquivo or not arquivo.exists():
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="relatorio-da-prova.md"')
            self.end_headers()
            return self.wfile.write(arquivo.read_bytes())
        return super().do_GET()

    def do_POST(self):
        tamanho, caminho = int(self.headers.get("Content-Length") or 0), urlparse(self.path)
        if not self._desta_maquina() or self.headers.get("X-Prova") != "1":
            self.rfile.read(min(tamanho, 1_000_000))  # sem ler, a conexão cai antes de a recusa chegar
            return self.send_error(403)
        if tamanho > MAX_ARQUIVO:
            self.close_connection = True
            return self._json({"erro": f"O arquivo passa de {MAX_ARQUIVO // 1_000_000} MB."}, 413)
        corpo = self.rfile.read(tamanho)
        try:
            if caminho.path == "/api/documento":
                return self._json(self.app.receber(unquote(parse_qs(caminho.query)["nome"][0]), corpo))
            pedido = json.loads(corpo)
            if caminho.path == "/api/exemplo" and pedido["nome"] in EXEMPLOS:
                return self._json(self.app.receber(pedido["nome"], (RAIZ / "documentos" / pedido["nome"]).read_bytes()))
            doc, via = self.app.documentos[pedido["id"]], pedido["via"]
            if via not in {v["id"] for v in self.app.estado()["vias"]}:
                raise KeyError(via)
        except ArquivoNaoServe as erro:
            return self._json({"erro": str(erro)}, 400)
        except (KeyError, ValueError, TypeError):
            return self._json({"erro": "Pedido sem sentido. Vale recarregar a página."}, 400)
        if caminho.path == "/api/perguntar":
            try:
                return self._json(self.app.perguntar(doc, via, str(pedido.get("pergunta", "")), pedido.get("antes") or []))
            except (Exception, SystemExit) as erro:
                return self._json({"erro": explicar(erro)}, 502)
        fazer = {"/api/estudar": lambda m: self.app.estudar(doc, via, m),
                 "/api/provar": lambda m: self.app.provar(doc, via, self.app.documentos.get(pedido.get("nova")), m)}.get(caminho.path)  # fmt: skip
        if not fazer:
            return self.send_error(404)
        if not self.app.ocupado.acquire(blocking=False):
            return self._json({"erro": "Já tem uma prova andando. Quando ela acabar, dá para começar outra."}, 409)
        try:
            self._em_partes(fazer)
        finally:
            self.app.ocupado.release()

    def _em_partes(self, fazer):
        """Uma linha de JSON por acontecimento. Se a página fechar, o próximo aviso falha e a prova para ali."""
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        trava = threading.Lock()

        def mandar(dados: dict) -> None:
            with trava:
                self.wfile.write(json.dumps(dados, ensure_ascii=False).encode() + b"\n")
                self.wfile.flush()

        try:
            fazer(mandar)
        except ConnectionError:
            pass
        except (Exception, SystemExit) as erro:
            try:
                mandar({"tipo": "erro", "mensagem": explicar(erro)})
            except ConnectionError:
                pass


def servir(app: App, porta: int = 8765) -> ThreadingHTTPServer:
    for tentativa in (porta, 0):  # porta ocupada: pega qualquer uma livre
        try:
            return ThreadingHTTPServer(("127.0.0.1", tentativa), partial(Porta, app=app))
        except OSError:
            continue
    raise SystemExit("Não consegui abrir uma porta neste computador.")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--via", choices=["api", "claude-code", "simulado"])
    p.add_argument("--modelo", default="claude-opus-5-6", help="quem estuda, cria a prova e responde")
    p.add_argument("--corretor", default="claude-sonnet-5-6", help="quem confere a prova e corrige às cegas")
    p.add_argument("--teto", type=float, default=5.0, help="gasto máximo por prova, em US$ (padrão: 5)")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--nao-abrir", action="store_true", help="não abre o navegador")
    a = p.parse_args()
    servidor = servir(App(a.via, a.modelo, a.corretor, a.teto), a.porta)
    endereco = f"http://127.0.0.1:{servidor.server_address[1]}/"
    print(f"Conversa aberta em {endereco}\nPara fechar, Ctrl+C nesta janela.", flush=True)
    if not a.nao_abrir:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Fechado.")


if __name__ == "__main__":
    main()
