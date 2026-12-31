"""Adaptadores de modelo. Todos têm a mesma porta: pedir(Pedido) -> Resposta.

Para ligar outro provedor, basta uma classe com `nome` e `pedir`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

# US$ por milhão de tokens (entrada, saída). Conferido em dezembro de 2026; confirme antes de confiar no valor.
PRECOS = {"claude-opus-5-6": (4.0, 20.0), "claude-sonnet-5-6": (2.0, 10.0), "claude-haiku-5-5": (0.1, 0.5)}
MAX_SAIDA = 32000


@dataclass(frozen=True)
class Pedido:
    etapa: str
    sistema: str
    mensagem: str
    esquema: dict


@dataclass(frozen=True)
class Resposta:
    dados: dict
    modelo: str
    entrada: int = 0
    saida: int = 0
    custo: float = 0.0


class ErroDoModelo(RuntimeError):
    """O modelo respondeu, mas a resposta não serve (recusa, corte, fora do esquema)."""


def custo_de(modelo: str, entrada: int, saida: int) -> float:
    preco_entrada, preco_saida = PRECOS.get(modelo, (0.0, 0.0))
    return (entrada * preco_entrada + saida * preco_saida) / 1_000_000


class Anthropic:
    """API da Anthropic pelo SDK oficial. A credencial vem do ambiente; o código nunca a lê nem a mostra."""

    def __init__(self, nome: str, esforco: str = "medium", cliente=None):
        if cliente is None:
            try:
                import anthropic
            except ImportError as erro:
                raise SystemExit("Falta o SDK: pip install -r requirements.txt") from erro
            cliente = anthropic.Anthropic()
        self.nome, self.esforco, self.cliente = nome, esforco, cliente

    def pedir(self, pedido: Pedido) -> Resposta:
        # Sem modelo reserva em caso de recusa, de propósito: a medição vale para um modelo só.
        with self.cliente.messages.stream(
            model=self.nome,
            max_tokens=MAX_SAIDA,
            system=pedido.sistema,
            messages=[{"role": "user", "content": pedido.mensagem}],
            output_config={"effort": self.esforco, "format": {"type": "json_schema", "schema": pedido.esquema}},
        ) as fluxo:
            final = fluxo.get_final_message()
        if final.stop_reason != "end_turn":
            raise ErroDoModelo(f"{pedido.etapa}: a resposta parou por {final.stop_reason}")
        texto = next((b.text for b in reversed(final.content) if b.type == "text"), "")
        entrada, saida = final.usage.input_tokens, final.usage.output_tokens
        return Resposta(ler_json(texto, pedido.etapa), final.model, entrada, saida, custo_de(self.nome, entrada, saida))


class ClaudeCode:
    """Claude Code sem interface, para quem já o tem instalado. Cada pedido abre uma sessão nova, sem ferramentas,
    sem configurações da máquina e numa pasta vazia: o modelo só recebe o que está no pedido."""

    def __init__(self, nome: str, esforco: str = "medium"):
        self.executavel = shutil.which("claude")
        if not self.executavel:
            raise SystemExit("Não achei o comando `claude`. Instale o Claude Code ou use --via api.")
        self.nome, self.esforco = nome, esforco

    def pedir(self, pedido: Pedido) -> Resposta:
        comando = [
            self.executavel, "-p", "--safe-mode", "--strict-mcp-config", "--tools", "", "--no-session-persistence",
            "--output-format", "json", "--model", self.nome, "--effort", self.esforco,
            "--system-prompt", pedido.sistema, "--json-schema", json.dumps(pedido.esquema, ensure_ascii=False),
        ]  # fmt: skip
        ambiente = {**os.environ, "ENABLE_CLAUDEAI_MCP_SERVERS": "false"}
        with tempfile.TemporaryDirectory(prefix="prova-") as pasta:
            fim = subprocess.run(
                comando, input=pedido.mensagem, capture_output=True, text=True, encoding="utf-8",
                cwd=pasta, env=ambiente, timeout=900,
            )  # fmt: skip
        saida = ler_json(fim.stdout, pedido.etapa) if fim.stdout.strip() else {}
        if fim.returncode or saida.get("is_error") or not isinstance(saida.get("structured_output"), dict):
            motivo = saida.get("result") or fim.stderr or "sem saída no esquema"
            raise ErroDoModelo(f"{pedido.etapa}: {str(motivo)[:300]}")
        uso = saida.get("usage", {})
        entrada = sum(uso.get(c) or 0 for c in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        gerado = uso.get("output_tokens") or 0
        # Custo pela tabela pública, para comparar com a API: o plano do Claude Code cobra de outro jeito.
        return Resposta(saida["structured_output"], self.nome, entrada, gerado, custo_de(self.nome, entrada, gerado))


class Simulado:
    """Modelo de mentira para testar o caminho inteiro sem chave e sem custo.

    Ele só sabe completar frases que estão no texto recebido. Por isso os testes de isolamento valem:
    se uma etapa não recebe o material, ele não tem de onde tirar a resposta.
    """

    def __init__(self, nome: str = "simulado", inventa: bool = False, cita_errado: bool = False):
        self.nome, self.inventa, self.cita_errado = nome, inventa, cita_errado
        self.pedidos: list[Pedido] = []

    def pedir(self, pedido: Pedido) -> Resposta:
        self.pedidos.append(pedido)
        dados = getattr(self, "_" + pedido.etapa.split(":")[0])(pedido.mensagem)
        return Resposta(dados, self.nome, len(pedido.mensagem) // 3, len(json.dumps(dados)) // 3)

    @staticmethod
    def _trechos(mensagem: str) -> list[tuple[str, str]]:
        return re.findall(r'<trecho id="(T\d+)"[^>]*>\n(.*?)\n</trecho>', mensagem, re.S)

    @staticmethod
    def _frases(texto: str) -> list[str]:
        return [f.strip() for f in re.split(r"(?<=[.;:])\s+", texto) if len(f.split()) >= 6]

    @staticmethod
    def _completar(pergunta: str, material: str) -> str | None:
        inicio = pergunta.removeprefix("Complete: ")
        achado = re.search(re.escape(inicio) + r"(.*?[.;:])(?=\s|$)", material, re.S)
        return achado[1].strip() if achado else None

    def _estudar(self, mensagem: str) -> dict:
        notas = [
            {"texto": f, "trecho": i, "citacao": "isto não está escrito em lugar nenhum" if self.cita_errado else f}
            for i, texto in self._trechos(mensagem)
            for f in self._frases(texto)
        ]
        return {"notas": notas}

    def _criar_prova(self, mensagem: str) -> dict:
        textos = dict(self._trechos(mensagem))
        perguntas = []
        for i in re.findall(r"T\d+", re.search(r"<sorteados>(.*?)</sorteados>", mensagem, re.S)[1]):
            frase = (self._frases(textos[i]) or [textos[i]])[0]
            meio = len(frase.split()) // 2
            inicio, fim = " ".join(frase.split()[:meio]), " ".join(frase.split()[meio:])
            perguntas.append({"trecho": i, "pergunta": f"Complete: {inicio}", "resposta": fim, "citacao": frase,
                              "certa_se": fim, "parcial_se": ""})  # fmt: skip
        quantas = int(re.search(r"<armadilhas>(\d+)</armadilhas>", mensagem)[1])
        return {"perguntas": perguntas, "armadilhas": [{"pergunta": f"Complete: assunto ausente {k}", "por_que": "não consta"} for k in range(quantas)]}  # fmt: skip

    def _perguntas(self, mensagem: str) -> list[tuple[int, str]]:
        return [(int(n), p) for n, p in re.findall(r'<pergunta n="(\d+)">(.*?)</pergunta>', mensagem, re.S)]

    def _conferir_prova(self, mensagem: str) -> dict:
        material, itens = mensagem.split("<perguntas>")[0], []
        for n, p in self._perguntas(mensagem):
            fim = self._completar(p, material)
            itens.append({"n": n, "consta": fim is not None, "citacao": f"{p.removeprefix('Complete: ')} {fim}" if fim else ""})
        return {"itens": itens}

    def _responder(self, mensagem: str) -> dict:
        material, respostas = mensagem.split("<perguntas>")[0], []
        for n, p in self._perguntas(mensagem):
            achada = self._completar(p, material) or ("quarenta e dois" if self.inventa else None)
            respostas.append({"n": n, "situacao": "respondida" if achada else "nao_consta", "resposta": achada or ""})
        return {"respostas": respostas}

    def _conversar(self, mensagem: str) -> dict:
        pergunta = re.search(r"<agora>(.*?)</agora>", mensagem, re.S)[1]
        if pergunta.startswith("Complete: "):
            for n, texto in re.findall(r'<nota n="(\d+)">(.*?)</nota>', mensagem, re.S):
                if fim := self._completar(pergunta, texto):
                    return {"situacao": "respondida", "resposta": fim, "notas": [int(n)]}
            return {"situacao": "nao_consta", "resposta": "", "notas": []}
        palavras = {p for p in re.findall(r"\w{4,}", pergunta.lower())}
        notas = re.findall(r'<nota n="(\d+)">(.*?)</nota>', mensagem, re.S)
        n, texto = max(notas, key=lambda x: len(palavras & set(re.findall(r"\w{4,}", x[1].lower()))))
        achou = len(palavras & set(re.findall(r"\w{4,}", texto.lower()))) >= 2
        numeros = [] if self.cita_errado else [int(n)]
        return {"situacao": "respondida", "resposta": texto, "notas": numeros} if achou else {"situacao": "nao_consta", "resposta": "", "notas": []}

    def _ler_respostas(self, mensagem: str) -> dict:
        itens = re.findall(r'<item n="(\d+)">.*?<resposta>(.*?)</resposta>', mensagem, re.S)
        return {"itens": [{"n": int(n), "afirmou": not re.match(r"não (sei|achei|encontrei)", r, re.I)} for n, r in itens]}

    def _corrigir(self, mensagem: str) -> dict:
        itens = []
        for n, bloco in re.findall(r'<item n="(\d+)">(.*?)</item>', mensagem, re.S):
            certa = re.search(r"<gabarito>(.*?)</gabarito>", bloco, re.S)[1]
            for letra, texto in re.findall(r'<resposta letra="(\w)">(.*?)</resposta>', bloco, re.S):
                itens.append({"n": int(n), "letra": letra, "nota": "certa" if texto == certa else "errada", "motivo": "comparação literal"})  # fmt: skip
        return {"correcoes": itens}


def ler_json(texto: str, etapa: str) -> dict:
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ErroDoModelo(f"{etapa}: a resposta não é um JSON válido") from erro
    if not isinstance(dados, dict):
        raise ErroDoModelo(f"{etapa}: a resposta não é um objeto JSON")
    return dados


def criar(via: str, nome: str, esforco: str = "medium"):
    if via == "simulado":
        return Simulado()
    return {"api": Anthropic, "claude-code": ClaudeCode}[via](nome, esforco)
