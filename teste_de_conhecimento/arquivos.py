"""Tirar o texto de um arquivo: .md, .txt, .docx e .pdf. O resto do projeto só conhece texto."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

TIPOS = (".md", ".txt", ".docx", ".pdf")
MAX_LETRAS = 400_000  # perto de 130 mil tokens; acima disso a prova fica cara e o sorteio de 20 trechos cobre pouco
MAX_XML = 40_000_000
ITEM = re.compile(r"\d+(\.\d+)+\.? [A-ZÀ-Ý]|\d+[.)] [A-ZÀ-Ý]|Art\. \d|§|•")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ArquivoNaoServe(ValueError):
    """O arquivo não pode ser usado. A mensagem é para quem enviou."""


def texto_de(caminho: str | Path) -> str:
    caminho = Path(caminho)
    tipo = caminho.suffix.lower()
    if tipo in (".md", ".txt"):
        texto = _texto_puro(caminho.read_bytes())
    elif tipo == ".docx":
        texto = _docx(caminho)
    elif tipo == ".pdf":
        texto = _pdf(caminho)
    else:
        raise ArquivoNaoServe(f"Só leio {', '.join(TIPOS)}.")
    if len(texto.split()) < 60:
        raise ArquivoNaoServe("O arquivo tem pouco texto para uma prova. Se for um PDF digitalizado, ele precisa passar por um leitor de imagem antes.")
    if len(texto) > MAX_LETRAS:
        raise ArquivoNaoServe(f"O texto tem {len(texto) // 1000} mil letras e o limite é {MAX_LETRAS // 1000} mil. Vale mandar uma parte dele.")
    return texto


def _texto_puro(dados: bytes) -> str:
    try:
        return dados.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        return dados.decode("cp1252", errors="replace").replace("\r\n", "\n")


def _docx(caminho: Path) -> str:
    """Um .docx é um zip com XML. Título vira "##", e cada linha de tabela vira uma linha de texto."""
    try:
        with zipfile.ZipFile(caminho) as z:
            if z.getinfo("word/document.xml").file_size > MAX_XML:
                raise ArquivoNaoServe("O documento é grande demais.")
            corpo = ElementTree.fromstring(z.read("word/document.xml")).find(f"{W}body")
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as erro:
        raise ArquivoNaoServe("Não consegui abrir este .docx.") from erro

    def escrito(no) -> str:
        return "".join(t.text or "" if t.tag == f"{W}t" else " " for t in no.iter() if t.tag in (f"{W}t", f"{W}tab", f"{W}br")).strip()

    blocos = []
    for no in corpo if corpo is not None else []:
        if no.tag == f"{W}tbl":
            linhas = [" | ".join(filter(None, map(escrito, linha.iter(f"{W}tc")))) for linha in no.iter(f"{W}tr")]
            blocos.append("\n".join(filter(None, linhas)))
        elif no.tag == f"{W}p" and (texto := escrito(no)):
            estilo = no.find(f"{W}pPr/{W}pStyle")
            nome = (estilo.get(f"{W}val") or "") if estilo is not None else ""
            titulo = re.match(r"(?:Heading|T[ií]tulo|Ttulo)(\d)?$", nome, re.I)
            # o primeiro título é o nome do documento; os outros abrem seção
            blocos.append(f"{'#' if titulo and not blocos else '##'} {texto}" if titulo else texto)
    return "\n\n".join(filter(None, blocos))


def _pdf(caminho: Path) -> str:
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as erro:
        raise ArquivoNaoServe("Para ler PDF falta uma biblioteca: pip install -r requirements.txt") from erro
    try:
        leitor = PdfReader(caminho)
        if leitor.is_encrypted and not leitor.decrypt(""):
            raise ArquivoNaoServe("Este PDF tem senha.")
        texto = juntar_linhas("\n".join(p.extract_text() or "" for p in leitor.pages))
        titulo = " ".join(str((leitor.metadata or {}).get("/Title") or "").split())
        # muito programa grava o nome do arquivo ou "Microsoft Word - ..." no título; aí ele não serve
        return texto if not titulo or re.search(r"\.\w{2,4}$|^Microsoft|^about:|^untitled", titulo, re.I) else f"# {titulo}\n\n{texto}"
    except PyPdfError as erro:
        raise ArquivoNaoServe("Não consegui abrir este PDF.") from erro


def juntar_linhas(texto: str) -> str:
    """O PDF quebra a linha na margem. Aqui o parágrafo volta a ser um só: ele acaba em linha vazia, ou quando a linha
    termina em pontuação e a seguinte começa como começo de frase, ou quando a seguinte começa com número de item."""
    paragrafos, atual = [], ""
    for linha in (li.strip() for li in texto.splitlines()):
        if not linha:
            paragrafos, atual = paragrafos + [atual], ""
        elif atual and (ITEM.match(linha) or atual[-1] in ".:;!?" and re.match(r"[A-ZÀ-Ý0-9•\-§“\"(]", linha)):
            paragrafos, atual = paragrafos + [atual], linha
        else:
            # hífen no fim da linha é palavra partida
            atual = atual[:-1] + linha if re.search(r"[a-zà-ÿ]-$", atual) else f"{atual} {linha}".strip()
    return "\n\n".join(p for p in paragrafos + [atual] if p)
