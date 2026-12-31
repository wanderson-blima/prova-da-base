"""Onde o conhecimento fica guardado para ser consumido: um arquivo SQLite, com todas as versões e só uma em uso por assunto.

Quem consome lê sempre a versão em uso. A prova decide o que entra, e trocar de versão não mexe em nada de quem consome."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .decidir import LIBERA
from .etapas import sem_versao
from .executar import Execucao
from .relatorio import carregar

ESQUEMA = """
CREATE TABLE IF NOT EXISTS versoes (
  id INTEGER PRIMARY KEY,
  assunto TEXT NOT NULL,              -- o título sem a versão: é o que junta as versões do mesmo documento
  titulo TEXT NOT NULL,
  documento TEXT NOT NULL,            -- de onde saíram as notas
  conferida_com TEXT,                 -- o documento da prova
  sha256 TEXT,                        -- a marca do documento da prova
  veredito TEXT NOT NULL,             -- aprovada, dispensavel ou sem_prova
  acerto REAL,
  prova TEXT,                         -- a pasta com as perguntas, as respostas e a correção
  entrou_em TEXT NOT NULL,
  em_uso INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS uma_em_uso ON versoes(assunto) WHERE em_uso = 1;
CREATE TABLE IF NOT EXISTS notas (
  versao INTEGER NOT NULL REFERENCES versoes(id),
  n INTEGER NOT NULL,
  texto TEXT NOT NULL,
  trecho TEXT,                        -- o pedaço do documento que sustenta a nota
  citacao TEXT,                       -- a cópia literal, conferida por código
  PRIMARY KEY (versao, n)
);
"""


class NaoLiberada(RuntimeError):
    """A base não passou na prova, então não entra."""


class Base:
    def __init__(self, arquivo: str | Path = "base.sqlite"):
        self.arquivo = Path(arquivo)
        with closing(self._abrir()) as banco:
            banco.executescript(ESQUEMA)

    def _abrir(self) -> sqlite3.Connection:
        banco = sqlite3.connect(self.arquivo, timeout=30)
        banco.row_factory = sqlite3.Row
        return banco

    def _entrar(self, versao: dict, notas: list[dict]) -> int:
        """Tudo ou nada: ou a versão nova entra inteira e assume, ou a que estava em uso continua."""
        versao = {**versao, "entrou_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "em_uso": 1}
        with closing(self._abrir()) as banco, banco:
            banco.execute("UPDATE versoes SET em_uso = 0 WHERE assunto = ?", (versao["assunto"],))
            numero = banco.execute(f"INSERT INTO versoes ({', '.join(versao)}) VALUES ({', '.join('?' * len(versao))})", tuple(versao.values())).lastrowid
            banco.executemany("INSERT INTO notas VALUES (?, ?, ?, ?, ?)", [(numero, n, x["texto"], x.get("trecho"), x.get("citacao")) for n, x in enumerate(notas, 1)])
        return numero

    def publicar(self, pasta: str | Path) -> int:
        """Põe em uso as notas de uma execução. Só passa a que foi liberada pela prova e não foi mexida depois."""
        e, pasta = carregar(pasta), Path(pasta)
        Execucao(pasta).conferir_travas()
        c, r = e["combinado"], e["resultado"]
        if r["veredito"] not in LIBERA:
            raise NaoLiberada(f"A prova deu {r['veredito']}, então estas notas não entram e a base em uso continua como estava.")
        if not e["estudo"]["notas"]:
            raise NaoLiberada("Esta prova foi feita com um agente de fora, então não há notas para guardar.")
        return self._entrar({"assunto": sem_versao(c["titulo"]), "titulo": c["titulo"], "documento": c["estudar_de"], "conferida_com": c["documento"],
                             "sha256": c["sha256_documento"], "veredito": r["veredito"], "acerto": r["placar"]["so_notas"]["acerto"], "prova": pasta.name}, e["estudo"]["notas"])  # fmt: skip

    def importar(self, titulo: str, documento: str, notas: list[dict]) -> int:
        """Traz uma base que já existia antes da prova. Ela entra marcada como sem prova."""
        return self._entrar({"assunto": sem_versao(titulo), "titulo": titulo, "documento": documento, "veredito": "sem_prova"}, notas)

    def voltar(self, numero: int) -> None:
        """Põe de novo em uso uma versão que ficou no histórico."""
        with closing(self._abrir()) as banco, banco:
            alvo = banco.execute("SELECT assunto FROM versoes WHERE id = ?", (numero,)).fetchone()
            if not alvo:
                raise ValueError(f"Não existe a versão {numero}.")
            banco.execute("UPDATE versoes SET em_uso = 0 WHERE assunto = ?", (alvo["assunto"],))
            banco.execute("UPDATE versoes SET em_uso = 1 WHERE id = ?", (numero,))

    def versoes(self) -> list[dict]:
        with closing(self._abrir()) as banco:
            return [dict(v) for v in banco.execute("SELECT v.*, (SELECT COUNT(*) FROM notas WHERE versao = v.id) AS notas FROM versoes v ORDER BY assunto, id")]

    def em_uso(self, assunto: str | None = None) -> dict | None:
        """O que um agente lê: a versão em uso e as notas dela. Sem `assunto`, vale a que entrou por último."""
        with closing(self._abrir()) as banco:
            filtro, valores = ("AND assunto = ?", (assunto,)) if assunto else ("", ())
            versao = banco.execute(f"SELECT * FROM versoes WHERE em_uso = 1 {filtro} ORDER BY entrou_em DESC, id DESC", valores).fetchone()
            return versao and {**dict(versao), "notas": [dict(n) for n in banco.execute("SELECT n, texto, trecho, citacao FROM notas WHERE versao = ? ORDER BY n", (versao["id"],))]}
