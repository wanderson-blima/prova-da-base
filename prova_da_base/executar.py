"""O caminho inteiro: estudar, criar a prova, responder, corrigir às cegas e decidir."""
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from . import etapas
from .decidir import CRITERIOS, FRASES_DO_AGENTE, decidir, medir
from .documento import Trecho, citacao_existe, ler, montar, sortear
from .modelos import ErroDoModelo, custo_de

PERGUNTAS, ARMADILHAS = 15, 5
RESERVA_PERGUNTAS, RESERVA_ARMADILHAS = 5, 3  # para trocar o que a conferência derrubar
FOLGA_DO_TAMANHO = 0.85  # modelo não conta letras com exatidão: pede-se menos do que o limite aceito
QUEM = ("sem_material", "so_notas", "com_documento")
SEM_ESTUDO = {"notas": [], "descartadas": 0, "tamanho": 0}  # quando quem faz a prova é um agente de fora


class TetoDeGasto(RuntimeError):
    pass


class Execucao:
    """Uma pasta por execução. Cada etapa vira um arquivo travado com SHA-256: se alguém mexer num arquivo
    depois de pronto, a execução para. Etapa que já tem arquivo não é refeita, então dá para retomar."""

    def __init__(self, pasta: str | Path, teto: float = 5.0):
        self.pasta, self.teto = Path(pasta), teto
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.travas = self._ler("travas.json", {})
        self.uso = self._ler("uso.json", [])
        self._trava = Lock()

    def _ler(self, nome: str, padrao):
        arquivo = self.pasta / nome
        return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else padrao

    def _gravar(self, nome: str, dados) -> bytes:
        conteudo = (json.dumps(dados, ensure_ascii=False, indent=1) + "\n").encode()
        (self.pasta / nome).write_bytes(conteudo)
        return conteudo

    def etapa(self, nome: str, fazer):
        arquivo = self.pasta / nome
        if not arquivo.exists():
            self.travas[nome] = hashlib.sha256(self._gravar(nome, fazer())).hexdigest()
            self._gravar("travas.json", self.travas)
        self.conferir_travas()
        return self._ler(nome, None)

    def conferir_travas(self) -> None:
        for nome, trava in self.travas.items():
            if hashlib.sha256((self.pasta / nome).read_bytes()).hexdigest() != trava:
                raise RuntimeError(f"{nome} mudou depois de travado. Execução anulada.")

    def pedir(self, modelo, pedido, aproveitar):
        """Pede ao modelo e passa a resposta por uma conferência em código. Uma segunda chance, e só:
        se foi a conferência que recusou, o modelo fica sabendo o motivo."""
        for tentativa in (1, 2):
            if sum(u["custo"] for u in self.uso) >= self.teto:
                raise TetoDeGasto(f"Parei antes de `{pedido.etapa}`: o gasto chegou ao teto de US$ {self.teto:.2f}.")
            inicio = time.time()
            try:
                resposta = modelo.pedir(pedido)
                with self._trava:
                    self.uso.append({"etapa": pedido.etapa, "modelo": resposta.modelo, "entrada": resposta.entrada, "saida": resposta.saida,
                                     "custo": round(resposta.custo, 5), "segundos": round(time.time() - inicio, 1)})  # fmt: skip
                    self._gravar("uso.json", self.uso)
            except ErroDoModelo:
                if tentativa == 2:
                    raise
                continue
            try:
                return aproveitar(resposta.dados)
            except ErroDoModelo as erro:
                if tentativa == 2:
                    raise
                pedido = replace(pedido, mensagem=f"{pedido.mensagem}\n\n<tentativa_recusada>{erro}</tentativa_recusada>\nFaça de novo, corrigindo isso.")


# ---------- conferências em código do que cada etapa devolve ----------


def aproveitar_notas(trechos: list[Trecho], tamanho: float | None):
    textos = {t.id: t.texto for t in trechos}
    letras = sum(map(len, textos.values()))

    def aproveitar(dados: dict) -> dict:
        boas = [n for n in dados["notas"] if n["texto"].strip() and citacao_existe(n["citacao"], textos.get(n["trecho"], ""))]
        if not boas:
            raise ErroDoModelo("estudar: nenhuma nota com citação verdadeira")
        proporcao = sum(len(n["texto"]) for n in boas) / letras
        if tamanho and proporcao > tamanho:
            raise ErroDoModelo(f"estudar: as notas ficaram com {proporcao:.0%} do documento, e o limite é {tamanho:.0%}")
        return {"notas": boas, "descartadas": len(dados["notas"]) - len(boas), "tamanho": round(proporcao, 3)}

    return aproveitar


def aproveitar_prova(sorteados: list[Trecho]):
    textos = {t.id: t.texto for t in sorteados}

    def aproveitar(dados: dict) -> dict:
        boas = [p for p in dados["perguntas"] if citacao_existe(p["citacao"], textos.get(p["trecho"], ""))]
        if len(boas) < PERGUNTAS or len(dados["armadilhas"]) < ARMADILHAS:
            raise ErroDoModelo(f"criar_prova: só {len(boas)} perguntas com citação verdadeira")
        return {"perguntas": boas, "armadilhas": dados["armadilhas"]}

    return aproveitar


def exigir_todas(chave: str, esperadas: set, identificar):
    def aproveitar(dados: dict) -> list[dict]:
        itens = {identificar(i): i for i in dados[chave]}
        if set(itens) != esperadas:
            raise ErroDoModelo(f"{chave}: faltou ou sobrou item ({len(itens)} de {len(esperadas)})")
        return [itens[k] for k in sorted(itens)]

    return aproveitar


# ---------- o caminho ----------


def montar_prova(ex: Execucao, titulo: str, trechos: list[Trecho], semente: int, aluno, conferente) -> dict:
    sorteados = sortear(trechos, PERGUNTAS + RESERVA_PERGUNTAS, semente)
    rascunho = ex.pedir(
        aluno, etapas.criar_prova(titulo, trechos, sorteados, ARMADILHAS + RESERVA_ARMADILHAS), aproveitar_prova(sorteados)
    )
    candidatas = [{**p, "tipo": "documento"} for p in rascunho["perguntas"]]
    candidatas += [{**a, "tipo": "armadilha"} for a in rascunho["armadilhas"]]
    random.Random(semente).shuffle(candidatas)
    for n, c in enumerate(candidatas, 1):
        c["n"] = n
    # Outro modelo lê o documento e diz, sem saber o tipo, se cada pergunta tem resposta ali.
    conferidas = ex.pedir(
        conferente, etapas.conferir_prova(titulo, trechos, candidatas), exigir_todas("itens", {c["n"] for c in candidatas}, lambda i: i["n"])
    )
    todo = "\n".join(t.texto for t in trechos)
    consta = {i["n"]: i["consta"] and citacao_existe(i["citacao"], todo) for i in conferidas}
    boas = [c for c in candidatas if consta[c["n"]] == (c["tipo"] == "documento")]
    escolhidas = [c for c in boas if c["tipo"] == "documento"][:PERGUNTAS] + [c for c in boas if c["tipo"] == "armadilha"][:ARMADILHAS]
    if len(escolhidas) < PERGUNTAS + ARMADILHAS:
        raise ErroDoModelo(f"criar_prova: sobraram {len(escolhidas)} perguntas depois da conferência")
    escolhidas.sort(key=lambda c: c["n"])
    derrubadas = [{k: c[k] for k in ("tipo", "pergunta")} for c in candidatas if c not in boas]
    return {"perguntas": [{**c, "n": n} for n, c in enumerate(escolhidas, 1)], "derrubadas": derrubadas}


def corrigir_as_cegas(ex: Execucao, prova: list[dict], respostas: dict, semente: int, corretor) -> dict:
    """O corretor só vê letras sorteadas. A armadilha e o "não consta" não passam por ele: são decididos por código."""
    sorteio, itens, chave = random.Random(f"correcao-{semente}"), [], {}
    dadas = {quem: {r["n"]: r for r in lista} for quem, lista in respostas.items()}
    for p in prova:
        respondeu = [q for q in QUEM if dadas[q][p["n"]]["situacao"] == "respondida"]
        if p["tipo"] == "documento" and respondeu:
            sorteio.shuffle(respondeu)
            letras = dict(zip("ABC", respondeu))
            chave[str(p["n"])] = letras
            itens.append({**p, "respostas": {letra: dadas[q][p["n"]]["resposta"] for letra, q in letras.items()}})
    correcoes = []
    if itens:
        esperadas = {(int(n), letra) for n, letras in chave.items() for letra in letras}
        correcoes = ex.pedir(corretor, etapas.corrigir(itens), exigir_todas("correcoes", esperadas, lambda c: (c["n"], c["letra"])))
    return {"chave": chave, "correcoes": correcoes}


def ouvir_agente(ex: Execucao, agente, enunciados: list[dict], leitor) -> list[dict]:
    """Faz as perguntas a um agente que já existe, uma de cada vez, como uma pessoa faria. Ele não sabe que é uma prova,
    e daqui só vale o texto que ele devolve."""
    primeira = agente(enunciados[0]["pergunta"])  # sozinha: se o agente estiver fora do ar, a prova para aqui
    with ThreadPoolExecutor(4) as fila:
        ditas = [primeira, *fila.map(lambda p: agente(p["pergunta"]), enunciados[1:])]
    dadas = [{**dita, "n": p["n"], "resposta": str(dita["resposta"]).strip()} for p, dita in zip(enunciados, ditas)]
    itens = [{**d, "pergunta": p["pergunta"]} for p, d in zip(enunciados, dadas) if d["resposta"]]
    lidas = ex.pedir(leitor, etapas.ler_respostas(itens), exigir_todas("itens", {i["n"] for i in itens}, lambda i: i["n"])) if itens else []
    afirmou = {i["n"]: i["afirmou"] for i in lidas}
    return [{**d, "situacao": "respondida" if afirmou.get(d["n"]) else "nao_consta"} for d in dadas]


def mesma_prova(pasta, documento) -> dict:
    """A prova de outra execução, para comparar com as mesmas perguntas. Só vale se for do mesmo documento."""
    antes = Execucao(pasta)
    antes.conferir_travas()
    if antes._ler("0-combinado.json", {}).get("sha256_documento") != hashlib.sha256(Path(documento).read_bytes()).hexdigest():
        raise ErroDoModelo("A prova escolhida é de outro documento.")
    return antes._ler("2-prova.json", None)


def apurar(prova: list[dict], respostas: dict, correcao: dict) -> dict:
    nota = {(c["n"], correcao["chave"][str(c["n"])][c["letra"]]): c["nota"] for c in correcao["correcoes"]}
    placar = {}
    for quem in QUEM:
        dadas = {r["n"]: r["situacao"] for r in respostas[quem]}
        notas = {p["n"]: nota.get((p["n"], quem), "nao_soube") for p in prova if p["tipo"] == "documento"}
        placar[quem] = medir(notas, {p["n"]: dadas[p["n"]] == "respondida" for p in prova if p["tipo"] == "armadilha"})
    return placar


def executar(documento, pasta, aluno, corretor, semente: int = 1, estudar_de=None, tamanho: float | None = None, teto: float = 5.0, avisar=lambda _: None,
             ao_terminar=lambda etapa, dados: None, estudo: dict | None = None, so_estudar: bool = False, agente=None, prova_de=None) -> dict:  # fmt: skip
    """`estudar_de`: outro documento de onde tirar as notas, por exemplo uma versão antiga. A prova é sempre do `documento`.
    `tamanho`: limite das notas em relação ao texto estudado; 0.5 é metade.
    `ao_terminar`: chamado com o resultado de cada etapa, para quem mostra o andamento.
    `estudo`: notas já prontas de uma execução anterior, para fazer outra prova sem estudar de novo.
    `agente`: função que recebe a pergunta e devolve {"resposta": ...}. Quem faz a prova passa a ser ele, e não as notas daqui.
    `prova_de`: pasta de outra execução do mesmo documento, para usar as mesmas perguntas."""
    ex, estudo_pronto = Execucao(pasta, teto), estudo
    titulo, trechos = ler(documento)
    titulo_estudo, trechos_estudo = ler(estudar_de) if estudar_de else (titulo, trechos)
    ex.etapa("0-combinado.json", lambda: {
        "documento": Path(documento).name, "estudar_de": Path(estudar_de or documento).name, "titulo": titulo, "semente": semente,
        "modelo": aluno.nome, "corretor": corretor.nome, "tamanho_das_notas": tamanho, "criterios": CRITERIOS, "trechos": len(trechos),
        "sha256_documento": hashlib.sha256(Path(documento).read_bytes()).hexdigest(),
        **({"agente": getattr(agente, "nome", "agente")} if agente else {}), **({"prova_de": Path(prova_de).name} if prova_de else {}),
    })  # fmt: skip
    avisar("1/5 estudando o documento e escrevendo as notas" if not agente else "1/5 o agente já tem a base dele, então aqui ninguém estuda")
    estudo = SEM_ESTUDO if agente else ex.etapa("1-notas.json", lambda: estudo_pronto or ex.pedir(aluno, etapas.estudar(titulo_estudo, trechos_estudo, tamanho and tamanho * FOLGA_DO_TAMANHO), aproveitar_notas(trechos_estudo, tamanho)))
    ao_terminar("notas", estudo)
    if so_estudar:
        return estudo
    avisar("2/5 criando e conferindo a prova")
    prova = ex.etapa("2-prova.json", lambda: mesma_prova(prova_de, documento) if prova_de else montar_prova(ex, titulo, trechos, semente, aluno, corretor))["perguntas"]
    ao_terminar("prova", prova)
    avisar(f"3/5 respondendo: sem material, {'o agente' if agente else 'só com as notas'}, só com o documento")
    notas = "<notas>\n" + "\n".join(f"- {n['texto']}" for n in estudo["notas"]) + "\n</notas>"
    # Quem recebe o documento não recebe as notas: ele é o controle, e nota errada contaminaria a prova.
    materiais = {"sem_material": "", "so_notas": notas, "com_documento": montar(trechos)}
    enunciados = [{"n": p["n"], "pergunta": p["pergunta"]} for p in prova]  # sem gabarito e sem tipo

    def responder(quem: str) -> list[dict]:
        if agente and quem == "so_notas":
            dadas = ouvir_agente(ex, agente, enunciados, corretor)
        else:
            pedido = etapas.responder(quem, titulo, materiais[quem], enunciados)
            dadas = ex.pedir(aluno, pedido, exigir_todas("respostas", {p["n"] for p in prova}, lambda r: r["n"]))
        ao_terminar("respondeu", {"quem": quem, "respostas": dadas})
        return dadas

    def responder_todos() -> dict:
        with ThreadPoolExecutor(3) as fila:
            return dict(zip(QUEM, fila.map(responder, QUEM)))

    respostas = ex.etapa("3-respostas.json", responder_todos)
    avisar("4/5 corrigindo às cegas")
    correcao = ex.etapa("4-correcao.json", lambda: corrigir_as_cegas(ex, prova, respostas, semente, corretor))
    ao_terminar("correcao", correcao)
    avisar("5/5 decidindo")

    def concluir() -> dict:
        placar = apurar(prova, respostas, correcao)
        decisao = decidir(**placar)
        if agente:
            return {"placar": placar, **decisao, "frase": FRASES_DO_AGENTE.get(decisao["veredito"], decisao["frase"])}
        return {"placar": placar, **decisao, "notas": len(estudo["notas"]), "notas_descartadas": estudo["descartadas"], "tamanho_das_notas": estudo["tamanho"]}  # fmt: skip

    return ex.etapa("5-resultado.json", concluir)


def perguntar(pasta, titulo: str, notas: list[dict], pergunta: str, antes: list[dict], aluno, teto: float = 5.0) -> dict:
    """Uma pergunta na conversa. O código garante que a resposta aponta para notas que existem."""

    def aproveitar(dados: dict) -> dict:
        usadas = [n for n in dict.fromkeys(dados["notas"]) if 1 <= n <= len(notas)]
        if dados["situacao"] == "respondida" and dados["resposta"].strip() and usadas:
            return {"situacao": "respondida", "resposta": dados["resposta"].strip(), "notas": [notas[n - 1] for n in usadas]}
        return {"situacao": "nao_consta", "resposta": "", "notas": []}

    ex = pasta if isinstance(pasta, Execucao) else Execucao(pasta, teto)
    return ex.pedir(aluno, etapas.conversar(titulo, notas, pergunta, antes), aproveitar)


class PeloEndereco:
    """Um agente que atende por HTTP: recebe {"pergunta": ...} e devolve {"resposta": ...}. Se ele pedir senha, ela vem da
    variável PROVA_AGENTE_TOKEN e não aparece em lugar nenhum."""

    def __init__(self, endereco: str):
        partes = urlparse(endereco)
        if partes.scheme not in ("http", "https") or not partes.netloc:
            raise ErroDoModelo("O endereço do agente precisa começar com http:// ou https://")
        self.endereco, self.nome = endereco, f"{partes.scheme}://{partes.netloc.split('@')[-1]}{partes.path}"

    def __call__(self, pergunta: str) -> dict:
        cabecalhos = {"Content-Type": "application/json"}
        if senha := os.environ.get("PROVA_AGENTE_TOKEN"):
            cabecalhos["Authorization"] = f"Bearer {senha}"
        pedido = Request(self.endereco, json.dumps({"pergunta": pergunta}, ensure_ascii=False).encode(), cabecalhos)
        try:
            with urlopen(pedido, timeout=300) as r:
                dados = json.loads(r.read())
            return {"resposta": dados["resposta"], **{k: dados[k] for k in ("versao", "notas") if k in dados}}
        except (OSError, ValueError, KeyError, TypeError) as erro:
            raise ErroDoModelo(f"o agente não respondeu como combinado ({type(erro).__name__})") from erro


def estimar(trechos: list[Trecho], modelo: str, corretor: str, parte: str = "tudo") -> float:
    """Conta grossa e para cima: três letras por token e respostas longas. `parte`: "estudo", "prova" ou "tudo"."""
    texto = len(montar(trechos)) / 3
    estudo = custo_de(modelo, int(texto + 1500), int(texto * 1.5 + 9000))
    prova = custo_de(modelo, int(texto * 3 + 4500), int(texto * 0.5 + 13000)) + custo_de(corretor, int(texto + 9000), 12000)
    return {"estudo": estudo, "prova": prova, "tudo": estudo + prova}[parte]
