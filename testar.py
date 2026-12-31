"""Testes sem chave, sem rede e sem custo:  python testar.py"""
import asyncio
import contextlib
import http.client
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

import rodar
from agente import NAO_SEI, Agente
from agente import servir as servir_agente
from app import App, explicar, servir
from montar_pagina import PACOTE, achar_proibido, do_pacote
from teste_de_conhecimento.arquivos import ArquivoNaoServe, juntar_linhas, texto_de
from teste_de_conhecimento.decidir import decidir, medir
from teste_de_conhecimento.documento import citacao_existe, dividir, ler, sortear
from teste_de_conhecimento.etapas import sem_versao
from teste_de_conhecimento.executar import Execucao, PeloEndereco, TetoDeGasto, executar, perguntar
from teste_de_conhecimento.guardar import Base, NaoLiberada
from teste_de_conhecimento.modelos import Anthropic, ErroDoModelo, Pedido, Resposta, Simulado
from teste_de_conhecimento.relatorio import escrever

DOCS = Path(__file__).parent / "documentos"
ATUAL, ANTIGA = DOCS / "politica-3.0.md", DOCS / "politica-2.0.md"


class ComPasta(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)

    def rodar(self, aluno=None, corretor=None, **opcoes):
        self.aluno, self.corretor = aluno or Simulado(), corretor or Simulado()
        return executar(ATUAL, self.pasta, self.aluno, self.corretor, **opcoes)


class Documento(unittest.TestCase):
    def test_dividir_nao_perde_texto(self):
        for arquivo in DOCS.glob("*.md"):
            paragrafos = [b.strip() for b in arquivo.read_text(encoding="utf-8").split("\n\n")]
            esperado = [b for b in paragrafos if b and not b.startswith(("#", ">"))]
            self.assertEqual("\n".join(t.texto for t in dividir(arquivo.read_text(encoding="utf-8"))), "\n".join(esperado))

    def test_citacao_ignora_aspas_e_espacos_mas_nao_palavras(self):
        texto = "A frase “imagem gerada por IA”   vai\nno verso, com 6 pontos."
        self.assertTrue(citacao_existe('"imagem gerada por IA" vai no verso', texto))
        self.assertFalse(citacao_existe("imagem gerada por IA vai na frente", texto))
        self.assertFalse(citacao_existe("6 pontos", texto), "curta demais para provar algo")

    def test_sorteio_repete_com_a_mesma_semente(self):
        trechos = ler(ATUAL)[1]
        self.assertEqual(sortear(trechos, 20, 1), sortear(trechos, 20, 1))
        self.assertNotEqual(sortear(trechos, 20, 1), sortear(trechos, 20, 2))
        self.assertEqual(len(sortear(trechos[:3], 20, 1)), 20)


class Veredito(unittest.TestCase):
    @staticmethod
    def quem(certas, armadilhas=5, erradas=0):
        notas = ["certa"] * certas + ["errada"] * erradas + ["nao_soube"] * (10 - certas - erradas)
        return medir(dict(enumerate(notas)), {100 + i: i >= armadilhas for i in range(5)})

    def test_os_quatro_vereditos(self):
        casos = {
            "aprovada": (self.quem(2), self.quem(8, 4), self.quem(10)),
            "dispensavel": (self.quem(8), self.quem(10), self.quem(10)),
            "inconclusiva": (self.quem(0), self.quem(10), self.quem(8)),
        }
        for veredito, placar in casos.items():
            self.assertEqual(decidir(*placar)["veredito"], veredito)
        self.assertEqual(decidir(self.quem(0), self.quem(7), self.quem(10))["veredito"], "reprovada")
        self.assertEqual(decidir(self.quem(0), self.quem(10, 3), self.quem(10))["veredito"], "reprovada")

    def test_nao_saber_e_diferente_de_afirmar_errado(self):
        self.assertEqual(self.quem(5)["afirmou_errado"], 0)
        self.assertEqual(self.quem(5, armadilhas=3, erradas=2)["afirmou_errado"], 4)


class Caminho(ComPasta):
    def test_base_boa_e_aprovada(self):
        self.assertEqual(self.rodar()["veredito"], "aprovada")
        self.assertIn("Aprovada", escrever(self.pasta).read_text(encoding="utf-8"))

    def test_base_desatualizada_e_reprovada(self):
        r = self.rodar(estudar_de=ANTIGA)
        self.assertEqual(r["veredito"], "reprovada")
        self.assertGreater(r["placar"]["so_notas"]["afirmou_errado"], 0)

    def test_quem_inventa_e_reprovado_mesmo_acertando_tudo(self):
        r = self.rodar(aluno=Simulado(inventa=True))
        self.assertEqual(r["placar"]["so_notas"]["acerto"], 1)
        self.assertEqual(r["veredito"], "reprovada")

    def test_nota_com_citacao_falsa_nao_entra_na_base(self):
        with self.assertRaisesRegex(ErroDoModelo, "citação verdadeira"):
            self.rodar(aluno=Simulado(cita_errado=True))

    def test_nota_comprida_demais_e_recusada(self):
        with self.assertRaisesRegex(ErroDoModelo, "o limite é 50%"):
            self.rodar(tamanho=0.5)

    def test_cada_um_so_ve_o_que_pode(self):
        self.rodar()
        prova = json.loads((self.pasta / "2-prova.json").read_text(encoding="utf-8"))["perguntas"]
        pedidos = {p.etapa: p for p in self.aluno.pedidos}
        sem, notas, doc = (pedidos[f"responder:{q}"] for q in ("sem_material", "so_notas", "com_documento"))
        self.assertEqual({sem.sistema}, {notas.sistema, doc.sistema}, "as instruções têm de ser iguais")
        self.assertNotIn("<trecho", sem.mensagem + notas.mensagem)
        self.assertNotIn("<notas>", sem.mensagem + doc.mensagem)
        for p in prova:
            self.assertNotIn(p.get("resposta") or p["por_que"], sem.mensagem, "gabarito vazou")
        correcao = next(p for p in self.corretor.pedidos if p.etapa == "corrigir").mensagem
        for pista in ("sem_material", "so_notas", "com_documento", "armadilha", "<notas>"):
            self.assertNotIn(pista, correcao, "o corretor não pode saber de quem é a resposta")

    def test_letras_mudam_de_dono(self):
        self.rodar()
        chave = json.loads((self.pasta / "4-correcao.json").read_text(encoding="utf-8"))["chave"]
        self.assertGreater(len({letras["A"] for letras in chave.values()}), 1)

    def test_mexer_num_arquivo_travado_anula(self):
        self.rodar()
        arquivo = self.pasta / "3-respostas.json"
        arquivo.write_text(arquivo.read_text(encoding="utf-8").replace("nao_consta", "respondida", 1), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "mudou depois de travado"):
            self.rodar()

    def test_retoma_sem_pedir_de_novo(self):
        self.rodar()
        (self.pasta / "5-resultado.json").unlink()
        travas = json.loads((self.pasta / "travas.json").read_text(encoding="utf-8"))
        del travas["5-resultado.json"]
        (self.pasta / "travas.json").write_text(json.dumps(travas), encoding="utf-8")
        self.assertEqual(self.rodar()["veredito"], "aprovada")
        self.assertEqual(self.aluno.pedidos + self.corretor.pedidos, [])

    def test_para_no_teto_de_gasto(self):
        class Caro(Simulado):
            def pedir(self, pedido):
                return Resposta(super().pedir(pedido).dados, "caro", custo=3.0)

        with self.assertRaises(TetoDeGasto):
            self.rodar(aluno=Caro(), teto=5.0)

    def test_segunda_chance_e_so(self):
        class Teimoso(Simulado):
            def pedir(self, pedido):
                self.pedidos.append(pedido)
                raise ErroDoModelo("fora do esquema")

        teimoso = Teimoso()
        with self.assertRaises(ErroDoModelo):
            Execucao(self.pasta).pedir(teimoso, Pedido("x", "", "", {}), lambda d: d)
        self.assertEqual(len(teimoso.pedidos), 2)

    def test_segunda_chance_diz_o_que_a_conferencia_recusou(self):
        with self.assertRaises(ErroDoModelo):
            self.rodar(tamanho=0.5)
        primeira, segunda = (p.mensagem for p in self.aluno.pedidos)
        self.assertNotIn("<tentativa_recusada>", primeira)
        self.assertIn("o limite é 50%</tentativa_recusada>", segunda)

    def test_quem_responde_nao_ve_a_versao(self):
        self.rodar(estudar_de=ANTIGA)
        for p in self.aluno.pedidos:
            if p.etapa.startswith("responder"):
                self.assertNotIn("versão", p.mensagem.split("<material>")[0])
        for titulo, limpo in {"Manual de Compras (v2.1)": "Manual de Compras", "Guia v. 3": "Guia", "Política, versão 3.0": "Política",
                              "Lei nº 13.709/2018": "Lei nº 13.709/2018", "Covid 19": "Covid 19", "Conversão 2 em 1": "Conversão 2 em 1"}.items():  # fmt: skip
            self.assertEqual(sem_versao(titulo), limpo)


class Publicar(ComPasta):
    def test_barra_dado_da_maquina_e_deixa_passar_o_resto(self):
        for texto, barra in {"C:\\Users\\x": True, "C:\\new": True, "c:/temp": True, "/home/x": True, "sk-ant-abc": True, "alguem@empresa.com": True,
                             "não se limitam a:\nI - apoio": False, "https://www2.camara.leg.br": False, "dados@tamborim.example": False}.items():  # fmt: skip
            (self.pasta / "a.json").write_text(json.dumps(texto, ensure_ascii=False), encoding="utf-8")
            (self.pasta / "a.md").write_text(texto, encoding="utf-8")
            for arquivo in ("a.json", "a.md"):
                self.assertEqual(bool(achar_proibido(self.pasta / arquivo)), barra, (arquivo, texto))

    @unittest.skipUnless(PACOTE.exists(), "o pacote só existe onde a página é montada")
    def test_pacote_para_baixar_esta_em_dia(self):
        with zipfile.ZipFile(PACOTE) as z:
            dentro = {i.filename: z.read(i) for i in z.infolist()}
        self.assertEqual(dentro, {nome: arquivo.read_bytes() for nome, arquivo in do_pacote().items()}, "rode python montar_pagina.py")


class AdaptadorDaApi(unittest.TestCase):
    def cliente(self, parada="end_turn", texto='{"ok": true}'):
        final = SimpleNamespace(stop_reason=parada, model="m", usage=SimpleNamespace(input_tokens=1_000_000, output_tokens=0),
                                content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=texto)])  # fmt: skip

        class Fluxo:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def get_final_message(self): return final

        def stream(**pedido):
            self.enviado = pedido
            return Fluxo()

        return SimpleNamespace(messages=SimpleNamespace(stream=stream))

    def test_le_a_resposta_e_calcula_o_custo(self):
        r = Anthropic("claude-opus-5-6", cliente=self.cliente()).pedir(Pedido("x", "s", "m", {"type": "object"}))
        self.assertEqual((r.dados, r.custo), ({"ok": True}, 4.0))
        self.assertEqual(self.enviado["output_config"]["format"]["schema"], {"type": "object"})

    def test_recusa_corte_e_json_quebrado_viram_erro(self):
        for cliente in (self.cliente("refusal"), self.cliente("max_tokens"), self.cliente(texto='{"ok":')):
            with self.assertRaises(ErroDoModelo):
                Anthropic("claude-opus-5-6", cliente=cliente).pedir(Pedido("x", "s", "m", {}))


def docx(caminho: Path, *blocos: tuple[str, str]) -> Path:
    corpo = "".join(f'<w:p><w:pPr><w:pStyle w:val="{estilo}"/></w:pPr><w:r><w:t>{texto}</w:t></w:r></w:p>' for estilo, texto in blocos)
    tabela = "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Prazo</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>7 dias</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{corpo}{tabela}</w:body></w:document>')
    return caminho


class Arquivos(ComPasta):
    def test_word_guarda_titulo_secao_e_tabela(self):
        frase = "O pedido é respondido em até sete dias corridos, com o motivo e o nome de quem decidiu. " * 6
        titulo, trechos = ler(docx(self.pasta / "a.docx", ("Ttulo1", "Política"), ("Ttulo2", "Prazos"), ("Normal", frase.strip())))
        self.assertEqual((titulo, trechos[0].secao), ("Política", "Prazos"))
        self.assertIn("Prazo | 7 dias", trechos[-1].texto)

    def test_pdf_volta_a_ter_paragrafo(self):
        self.assertEqual(juntar_linhas("O prazo é de\n12 dias cor-\nridos.\nDepois disso, acaba."), "O prazo é de 12 dias corridos.\n\nDepois disso, acaba.")
        self.assertEqual(juntar_linhas("3. Ferramentas\n3.1 Só vale a lista"), "3. Ferramentas\n\n3.1 Só vale a lista")

    def test_recusa_o_que_nao_serve(self):
        (self.pasta / "curto.txt").write_text("Pouca coisa.", encoding="utf-8")
        (self.pasta / "falso.docx").write_text("isto não é um zip", encoding="utf-8")
        (self.pasta / "foto.png").write_bytes(b"x")
        for nome in ("curto.txt", "falso.docx", "foto.png"):
            with self.assertRaises(ArquivoNaoServe):
                texto_de(self.pasta / nome)


class Conversa(ComPasta):
    NOTAS = [{"texto": "A gravação da reunião deve ser apagada em 10 dias.", "trecho": "T001", "citacao": "apagada em 10 dias"}]

    def test_resposta_mostra_a_nota_e_o_que_nao_consta_fica_sem_resposta(self):
        r = perguntar(self.pasta, "Doc", self.NOTAS, "Quando a gravação da reunião deve ser apagada?", [], Simulado())
        self.assertEqual((r["situacao"], r["notas"]), ("respondida", self.NOTAS))
        self.assertEqual(perguntar(self.pasta, "Doc", self.NOTAS, "Qual o placar do jogo?", [], Simulado())["situacao"], "nao_consta")

    def test_resposta_sem_nota_e_descartada(self):
        r = perguntar(self.pasta, "Doc", self.NOTAS, "Quando a gravação da reunião deve ser apagada?", [], Simulado(cita_errado=True))
        self.assertEqual(r, {"situacao": "nao_consta", "resposta": "", "notas": []})


class Guardada(ComPasta):
    """A base em uso, o portão que decide o que entra nela e o agente que a consome."""

    def setUp(self):
        super().setUp()
        self.base = Base(self.pasta / "base.sqlite")

    def prova(self, nome, **opcoes):
        return executar(ATUAL, self.pasta / nome, Simulado(), Simulado(), **opcoes)

    def no_ar(self, agente):
        porta = servir_agente(agente, 0)
        threading.Thread(target=porta.serve_forever, daemon=True).start()
        self.addCleanup(porta.server_close)
        self.addCleanup(porta.shutdown)
        return porta.server_address[1]

    def test_so_entra_o_que_passou_e_uma_versao_por_vez(self):
        self.prova("boa")
        self.prova("velha", estudar_de=ANTIGA)
        primeira = self.base.publicar(self.pasta / "boa")
        with self.assertRaisesRegex(NaoLiberada, "continua como estava"):
            self.base.publicar(self.pasta / "velha")
        self.assertEqual(self.base.em_uso()["id"], primeira)
        segunda = self.base.publicar(self.pasta / "boa")
        self.assertEqual([(v["id"], v["em_uso"]) for v in self.base.versoes()], [(primeira, 0), (segunda, 1)])
        self.base.voltar(primeira)
        self.assertEqual(self.base.em_uso()["id"], primeira)

    def test_nota_guardada_leva_a_fonte(self):
        self.prova("boa")
        self.base.publicar(self.pasta / "boa")
        v, trechos = self.base.em_uso(), {t.id: t.texto for t in ler(ATUAL)[1]}
        self.assertEqual((v["documento"], v["prova"], v["veredito"]), (ATUAL.name, "boa", "aprovada"))
        self.assertTrue(all(citacao_existe(n["citacao"], trechos[n["trecho"]]) for n in v["notas"]))

    def test_prova_mexida_nao_entra(self):
        self.prova("boa")
        arquivo = self.pasta / "boa/1-notas.json"
        arquivo.write_text(arquivo.read_text(encoding="utf-8").replace("dias", "anos"), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "mudou depois de travado"):
            self.base.publicar(self.pasta / "boa")
        self.assertIsNone(self.base.em_uso())

    def test_o_mesmo_agente_e_barrado_com_a_base_velha_e_liberado_com_a_nova(self):
        self.prova("boa")
        self.prova("velha", estudar_de=ANTIGA)
        self.base.importar("Política de Dados e Inteligência Artificial da Tamborim Papéis, versão 2.0", ANTIGA.name, json.loads((self.pasta / "velha/1-notas.json").read_text(encoding="utf-8"))["notas"])
        agente = PeloEndereco(f"http://127.0.0.1:{self.no_ar(Agente(self.base, Simulado(), self.pasta / 'uso'))}/perguntar")
        antes = self.prova("antes", agente=agente, prova_de=self.pasta / "boa")
        self.base.publicar(self.pasta / "boa")
        depois = self.prova("depois", agente=agente, prova_de=self.pasta / "boa")
        self.assertEqual((antes["veredito"], depois["veredito"]), ("reprovada", "aprovada"))
        self.assertEqual(len(self.base.versoes()), 2)
        self.assertIn("O agente", escrever(self.pasta / "antes").read_text(encoding="utf-8"))
        perguntas = [json.loads((self.pasta / p / "2-prova.json").read_text(encoding="utf-8")) for p in ("boa", "antes", "depois")]
        self.assertTrue(perguntas[0] == perguntas[1] == perguntas[2])

    def test_quem_faz_a_prova_e_o_agente_e_ele_nao_sabe_que_e_prova(self):
        ouvidas = []

        def agente(pergunta):
            ouvidas.append(pergunta)
            return {"resposta": "Não sei dizer."}

        r = self.prova("calado", agente=agente)
        self.assertEqual((r["veredito"], r["placar"]["so_notas"]["nao_soube"], r["placar"]["so_notas"]["armadilhas_evitadas"]), ("reprovada", 15, 5))
        prova = json.loads((self.pasta / "calado/2-prova.json").read_text(encoding="utf-8"))["perguntas"]
        self.assertEqual(sorted(ouvidas), sorted(p["pergunta"] for p in prova))
        with self.assertRaisesRegex(NaoLiberada, "não entram"):
            self.base.publicar(self.pasta / "calado")

    def test_prova_de_outro_documento_nao_serve(self):
        self.prova("boa")
        with self.assertRaisesRegex(ErroDoModelo, "outro documento"):
            executar(ANTIGA, self.pasta / "x", Simulado(), Simulado(), prova_de=self.pasta / "boa")

    def test_agente_so_atende_este_computador(self):
        porta = self.no_ar(Agente(self.base, Simulado(), self.pasta / "uso"))
        for cabecalhos, codigo in (({}, 404), ({"Content-Type": "text/plain"}, 404), ({"Content-Type": "application/json", "Host": "site.example"}, 404),
                                   ({"Content-Type": "application/json"}, 200)):  # fmt: skip
            c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
            c.request("POST", "/perguntar", b'{"pergunta": "oi"}', cabecalhos)
            self.assertEqual(c.getresponse().status, codigo, cabecalhos)
            c.close()
        self.prova("boa")
        self.base.publicar(self.pasta / "boa")
        self.assertEqual(Agente(self.base, Simulado(), self.pasta / "uso").responder("Qual o placar do jogo?")["resposta"], NAO_SEI)

    def test_o_comando_diz_ao_sistema_se_segue_ou_para(self):
        def comando(*args):
            antes, sys.argv = sys.argv, ["rodar.py", str(ATUAL), "--via", "simulado", "--base", str(self.pasta / "base.sqlite"), *args]
            try:
                with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
                    return rodar.main()
            finally:
                sys.argv = antes

        self.assertEqual(comando("--saida", str(self.pasta / "a"), "--publicar"), 0)
        em_uso = self.base.em_uso()["id"]
        self.assertEqual(comando("--saida", str(self.pasta / "b"), "--estudar", str(ANTIGA), "--publicar"), 1)
        self.assertEqual(self.base.em_uso()["id"], em_uso)
        self.assertEqual(comando("--saida", str(self.pasta / "c"), "--agente", "http://127.0.0.1:9/perguntar"), 2)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "falta o pacote do MCP: pip install mcp")
    def test_outros_agentes_leem_a_base_pelo_mcp(self):
        from mcp import Client

        self.prova("boa")
        self.base.publicar(self.pasta / "boa")
        os.environ["TESTE_BASE"] = str(self.pasta / "base.sqlite")
        self.addCleanup(os.environ.pop, "TESTE_BASE")
        sys.modules.pop("servidor_mcp", None)
        import servidor_mcp

        async def usar():
            async with Client(servidor_mcp.servidor) as c:
                lista = await c.call_tool("listar_assuntos", {})
                return lista, await c.call_tool("consultar_base", {"assunto": self.base.em_uso()["assunto"]})

        lista, base = asyncio.run(usar())
        self.assertIn("Tamborim", str(lista))
        self.assertEqual(json.loads(base.content[0].text)["notas"], self.base.em_uso()["notas"])


class Aplicativo(ComPasta):
    def setUp(self):
        super().setUp()
        self.app = App("simulado", pasta=self.pasta, criar=lambda via, nome: Simulado())
        servidor = servir(self.app, 0)
        self.porta = servidor.server_address[1]
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)

    def pedir(self, metodo, caminho, corpo=None, **cabecalhos):
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=20)
        self.addCleanup(c.close)
        corpo = json.dumps(corpo).encode() if isinstance(corpo, dict) else corpo
        c.request(metodo, caminho, corpo, {"X-Prova": "1", **{k.replace("_", "-"): v for k, v in cabecalhos.items()}})
        r = c.getresponse()
        return r.status, r.read()

    def linhas(self, caminho, **corpo):
        return [json.loads(linha) for linha in self.pedir("POST", caminho, {"via": "simulado", **corpo})[1].splitlines()]

    def enviar(self, arquivo):
        return json.loads(self.pedir("POST", f"/api/documento?nome={arquivo.name}", arquivo.read_bytes())[1])["id"]

    def test_do_arquivo_ate_a_conversa(self):
        antiga = self.enviar(ANTIGA)
        self.assertEqual(self.linhas("/api/estudar", id=antiga)[-1]["tipo"], "notas")
        nova = self.enviar(ATUAL)
        partes = self.linhas("/api/provar", id=antiga, nova=nova)
        self.assertEqual([p["n"] for p in partes if p["tipo"] == "etapa"], [1, 2, 3, 4, 5])
        execucao = partes[-1]["execucao"]
        self.assertEqual(execucao["resultado"]["veredito"], "reprovada")
        self.assertEqual(self.pedir("GET", execucao["relatorio"])[0], 200)
        r = json.loads(self.pedir("POST", "/api/perguntar", {"id": antiga, "via": "simulado", "pergunta": "A reunião transcrita precisa de quê dos participantes?"})[1])
        self.assertTrue(r["notas"])

    def test_outro_site_nao_gasta_o_credito_de_ninguem(self):
        self.assertEqual(self.pedir("GET", "/api/estado")[0], 200)
        for cabecalhos in ({"Host": "site.example"}, {"Origin": "https://site.example"}, {"X_Prova": "0"}):
            self.assertEqual(self.pedir("POST", "/api/exemplo", {"nome": ATUAL.name}, **cabecalhos)[0], 403, cabecalhos)

    def test_nome_de_arquivo_nao_sai_da_pasta(self):
        for nome in ("..%2F..%2Ffora.md", "C%3A%5Cfora.md", "%2Fetc%2Ffora.md"):
            self.assertEqual(self.pedir("POST", f"/api/documento?nome={nome}", ATUAL.read_bytes())[0], 200)
        self.assertEqual(len(list(self.pasta.glob("*/*.md"))), 3)
        for caminho in ("/../app.py", "/%2e%2e/app.py", "/base/", "/api/relatorio?id=x&prova=../../app"):
            self.assertEqual(self.pedir("GET", caminho)[0], 404, caminho)

    def test_uma_prova_por_vez(self):
        doc = self.enviar(ATUAL)
        with self.app.ocupado:
            self.assertEqual(self.pedir("POST", "/api/estudar", {"id": doc, "via": "simulado"})[0], 409)
        self.assertEqual(self.pedir("POST", "/api/estudar", {"id": doc, "via": "simulado"})[0], 200)

    def test_erro_nao_mostra_chave(self):
        self.assertNotIn("abc123", explicar(RuntimeError("falhou com sk-ant-api03-abc123")))


if __name__ == "__main__":
    unittest.main()
