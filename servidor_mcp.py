"""Entrega a base em uso para qualquer agente que fale MCP, como o Claude Code, o Claude Desktop ou o Copilot.

    pip install mcp
    claude mcp add teste-de-conhecimento-ia -- python /caminho/para/servidor_mcp.py
"""
import os
from pathlib import Path

try:
    from mcp.server import MCPServer
except ImportError as erro:
    raise SystemExit("Falta o pacote do MCP: pip install mcp") from erro

from teste_de_conhecimento.guardar import Base

base = Base(os.environ.get("TESTE_BASE") or Path(__file__).parent / "base.sqlite")
servidor = MCPServer("teste-de-conhecimento-ia")


@servidor.tool()
def listar_assuntos() -> list[dict]:
    """Lista os documentos que têm uma versão em uso, com o resultado da prova de cada um."""
    return [{k: v[k] for k in ("assunto", "titulo", "veredito", "acerto", "entrou_em", "notas")} for v in base.versoes() if v["em_uso"]]


@servidor.tool()
def consultar_base(assunto: str) -> dict:
    """Devolve as notas em uso de um assunto, cada uma com a cópia do documento que a sustenta.
    Responda só com o que está nelas e diga quando a resposta não estiver lá."""
    v = base.em_uso(assunto)
    if not v:
        return {"erro": "Não há versão em uso deste assunto. Veja listar_assuntos."}
    return {"titulo": v["titulo"], "veredito": v["veredito"], "entrou_em": v["entrou_em"], "notas": v["notas"]}


if __name__ == "__main__":
    servidor.run()
