"""Preparar o documento: dividir em trechos, sortear e conferir citações. Tudo aqui é código, sem modelo."""
from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path

from .arquivos import texto_de

MIN_TRECHO = 200  # abaixo disto, junta com o parágrafo seguinte da mesma seção
MAX_TRECHO = 1200
MIN_CITACAO = 15  # citação menor que isto não prova nada


@dataclass(frozen=True)
class Trecho:
    id: str
    secao: str
    texto: str


def ler(caminho: str | Path) -> tuple[str, list[Trecho]]:
    """Lê o arquivo e devolve (título, trechos)."""
    caminho = Path(caminho)
    texto = texto_de(caminho)
    titulo = re.search(r"^# (.+)$", texto, re.M)
    return (titulo[1].strip() if titulo else caminho.stem), dividir(texto)


def dividir(texto: str) -> list[Trecho]:
    """Um trecho é um parágrafo inteiro, ou vários quando são curtos ou formam uma lista."""
    trechos: list[Trecho] = []
    secao, juntando = "", []

    def fechar() -> None:
        if juntando:
            trechos.append(Trecho(f"T{len(trechos) + 1:03d}", secao, "\n".join(juntando)))
            juntando.clear()

    for bloco in re.split(r"\n\s*\n", texto.replace("\r\n", "\n")):
        bloco = bloco.strip()
        if not bloco or bloco.startswith(">"):  # linhas com ">" são aviso ao leitor, não conteúdo
            continue
        cabecalho = re.match(r"^(#+) (.+)$", bloco)
        if cabecalho:
            fechar()
            secao = "" if len(cabecalho[1]) == 1 else cabecalho[2].strip()
            continue
        if juntando and sum(map(len, juntando)) + len(bloco) > MAX_TRECHO:
            fechar()
        juntando.append(bloco)
        if bloco.endswith(".") and sum(map(len, juntando)) >= MIN_TRECHO:
            fechar()
    fechar()
    return trechos


def sortear(trechos: list[Trecho], quantos: int, semente: int) -> list[Trecho]:
    """Quem escolhe o que cai na prova é o sorteio, não o modelo. Documento curto repete trecho."""
    sorteio = random.Random(semente)
    escolhidos: list[Trecho] = []
    while len(escolhidos) < quantos:
        escolhidos += sorteio.sample(trechos, min(len(trechos), quantos - len(escolhidos)))
    return escolhidos


def normalizar(texto: str) -> str:
    texto = re.sub(r"[“”\"‘’'*_`]", "", texto).replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", texto).strip().lower()


def citacao_existe(citacao: str, texto: str) -> bool:
    procurada = normalizar(citacao)
    return len(procurada) >= MIN_CITACAO and procurada in normalizar(texto)


def montar(trechos: list[Trecho]) -> str:
    """O documento no formato em que os modelos o recebem."""
    return "\n".join(f'<trecho id="{t.id}" secao="{t.secao}">\n{t.texto}\n</trecho>' for t in trechos)
