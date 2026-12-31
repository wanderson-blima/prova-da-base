# Teste de Conhecimento da IA

**[Abrir a página](https://wanderson-blima.github.io/teste-de-conhecimento-ia/)** com a arquitetura, as provas gravadas e o chat para testar sem instalar nada.

**A IA aprendeu o documento ou está inventando?** Criei este teste para sabermos isso, e ele é uma prova que fica entre o documento e os agentes que respondem com ele. A base nova só vai para uso depois de passar, e o agente que já está no ar também é testado quando o documento muda.

Quem trabalha com dados já testa uma tabela antes de publicar, e aqui fazemos o mesmo com o conhecimento que a IA usa.

Um modelo estuda o documento, escreve notas e depois faz a mesma prova de 20 perguntas três vezes, sem material nenhum, só com as notas e só com o documento. Cinco dessas perguntas são armadilhas, que parecem normais mas o documento não responde. Outro modelo corrige sem saber de quem é cada resposta, e o veredito sai de uma conta com critérios que definimos antes.

| Veredito | Quer dizer |
|---|---|
| Aprovada | A base é confiável e faz diferença |
| Dispensável | A base é confiável, mas o modelo já sabia quase tudo sem ela |
| Reprovada | A base não é confiável para responder sozinha |
| Inconclusiva | Nem quem tinha o documento foi bem: a prova precisa ser refeita |

## Onde a prova entra numa arquitetura

<a href="https://wanderson-blima.github.io/teste-de-conhecimento-ia/"><img src="docs/arquitetura.jpg" alt="Documento, prova, base e agente em sequência. O documento novo diz 7 dias, a prova aprova as notas com 97%, a versão 3.0 entra em uso na base e a 2.0 vai para o histórico."></a>

| Parte | O que faz | Onde está |
|---|---|---|
| Documento | É a fonte, em PDF, Word ou texto | seu arquivo |
| Prova | É o portão, e só libera o que passa | `rodar.py` |
| Base | Guarda as notas com todas as versões e só uma em uso por assunto | `base.py`, em um arquivo SQLite |
| Agente | Responde lendo a versão em uso | `agente.py`, ou o seu |

### Onde o conhecimento fica guardado

São duas tabelas. A `versoes` diz qual documento foi estudado, qual prova liberou, com quanto de acerto e se está em uso. A `notas` traz cada nota com o trecho e a cópia da frase que a sustenta, então dá para sair de uma resposta do agente e chegar até o documento. Em uma empresa, as mesmas duas tabelas cabem no banco que já existir.

```bash
python rodar.py meu-documento.pdf --publicar   # estuda, faz a prova e guarda só se passar
python base.py ver                             # o que está guardado e o que está em uso
python base.py voltar 1                        # volta para uma versão do histórico
```

### Quem pode consultar

| Porta | Para quem | Como |
|---|---|---|
| HTTP | WhatsApp, Google Chat, portal ou aplicativo | `python agente.py` e um `POST` em `/perguntar`, que devolve a resposta e as notas usadas |
| MCP | Claude, Copilot e outros agentes que falam MCP | `pip install mcp` e `claude mcp add teste-de-conhecimento-ia -- python /caminho/para/servidor_mcp.py` |
| SQL | painel e auditoria | qualquer leitor de SQLite no `base.sqlite` |

As três leem a versão em uso, então quando uma nova é liberada ninguém precisa mexer nos agentes. A ligação com cada canal, como o WhatsApp, fica por conta de quem instala.

### Travar de verdade

O `rodar.py` termina com um número, e é por ele que uma esteira de publicação ou um agendador sabe se segue ou se para.

| Número | Quer dizer |
|---|---|
| 0 | pode ir para uso (aprovada ou dispensável) |
| 1 | ficou de fora (reprovada ou inconclusiva) |
| 2 | a prova não chegou ao fim |

Vale rodar quando o documento muda, quando trocamos o modelo do agente e de tempos em tempos.

### Testar um agente que já existe

O agente não precisa ter sido feito aqui. Ele só precisa receber `{"pergunta": "..."}` e devolver `{"resposta": "..."}`.

```bash
python rodar.py politica.docx --agente http://127.0.0.1:8770/perguntar
```

Se o endereço pedir uma chave, coloque em `TESTE_AGENTE_TOKEN`, que vai no cabeçalho `Authorization`.

## O mesmo agente, antes e depois

Para ver o portão funcionando fizemos um caso com modelo real, o `caso.py`. O agente estava no ar com a base da política 2.0 quando saiu a 3.0, que baixou o prazo de resposta ao titular de 15 para 7 dias.

| Momento | Base em uso | Acerto do agente | Resultado | "Em quanto tempo ela deve ser respondida?" |
|---|---|---|---|---|
| Antes | 2.0, sem prova | 37% | barrado | "em até 15 dias corridos" |
| Depois | 3.0, aprovada com 97% | 97% | liberado | "em até 7 dias corridos" |

As 20 perguntas foram as mesmas e o agente também, só trocamos a versão em uso na base. As duas provas custaram cerca de US$ 0,90 pela tabela da API, e estão em `execucoes/agente-antes` e `execucoes/agente-depois`.

## As nove provas da base

Foram nove provas com modelos reais, gravadas em 31/12/2026: três por caso, com as sementes 1, 2 e 3, todas publicadas. O Claude Opus 5.6 estudou, criou a prova e respondeu. O Claude Sonnet 5.6 conferiu e corrigiu.

| Caso | Veredito | Sem material | Só com as notas | Só com o documento |
|---|---|---|---|---|
| Base em dia (política 3.0 de uma empresa fictícia) | Aprovada, 3 de 3 | 0%, 0%, 0% | 97%, 80%, 80% | 100%, 100%, 100% |
| Base desatualizada (notas da 2.0, prova da 3.0) | Reprovada, 3 de 3 | 0%, 0%, 0% | 37%, 33%, 30% | 100%, 100%, 100% |
| Lei conhecida (LGPD, artigos 1º a 22) | Dispensável, 3 de 3 | 100%, 100%, 100% | 100%, 100%, 100% | 100%, 100%, 100% |

- Sem material, o modelo disse que não sabia nas 45 perguntas, mas com as notas da versão antiga ele deu 20 respostas erradas, 13 delas sem nenhum sinal de dúvida. Nesse caso era melhor não ter base do que ter uma desatualizada.
- A base em dia passou, mas foi apertado, pois duas das três provas ficaram exatamente no mínimo de 80%. O que faltou foi detalhe que saiu para as notas caberem em metade do tamanho, como o que precisa constar na ficha de um modelo.
- Na LGPD o modelo já respondia tudo sem material, então ali a base não fez diferença.

As nove provas somaram 68 pedidos e cerca de US$ 6,10 pela tabela da API, de 1 min 40 s a 5 min 37 s por prova.

## Ver sem instalar

<a href="https://wanderson-blima.github.io/teste-de-conhecimento-ia/conversar.html"><img src="docs/chat.jpg" width="380" alt="Tela do chat: o agente responde 15 dias, a prova mostra que está errada e a nota aponta para o documento antigo."></a>

A [página](https://wanderson-blima.github.io/teste-de-conhecimento-ia/) mostra as execuções gravadas, com cada pergunta, cada resposta e cada correção. No [chat](https://wanderson-blima.github.io/teste-de-conhecimento-ia/conversar.html) dá para conversar com o agente sobre os três documentos de exemplo, e ali ele repete as respostas que ficaram gravadas, então não gasta nada nem precisa de chave. Quem já baixou o projeto pode abrir os mesmos arquivos em `docs/`, sem internet.

## Testar com um documento seu

1. [Baixe o projeto](https://wanderson-blima.github.io/teste-de-conhecimento-ia/teste-de-conhecimento-ia.zip) e descompacte a pasta.
2. No Windows, dê dois cliques em `iniciar.bat`. Ele pode perguntar se você confia no arquivo, porque veio da internet. No Mac ou no Linux, rode `sh iniciar.sh`. Na primeira vez ele prepara um ambiente só deste projeto, em `.venv`.
3. Na tela que abre, mande o documento em PDF, Word, `.md` ou `.txt`. O custo aparece antes de gastar.

O agente estuda, escreve as notas, faz a prova e depois responde o que você perguntar, mostrando de qual nota saiu cada resposta e o trecho do documento que sustenta a nota. Quando a resposta não está nas notas, ele diz que não sabe. Se chegar uma versão nova do documento, dá para mandar também e ver se o que ele estudou da antiga ainda serve.

Precisa de Python 3.10 ou mais novo, e de uma destas duas formas de falar com o modelo:

- API da Anthropic: `ant auth login`, ou defina `ANTHROPIC_API_KEY`. A CLI `ant` está em https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
- Claude Code instalado, que usa o seu plano.

Para ver o caminho sem chave e sem custo, use `python app.py --via simulado`. O aplicativo só atende o próprio computador, nunca pede chave na tela, e guarda os seus arquivos em `minhas-provas/`, que fica fora do Git.

## Usar pelo terminal

O teste não pede chave, internet nem instalação:

```bash
python testar.py
python rodar.py documentos/politica-3.0.md --via simulado
```

Para medir de verdade, é só trocar pelo seu documento.

```bash
pip install -r requirements.txt
ant auth login   # ou defina ANTHROPIC_API_KEY. CLI ant: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python rodar.py meu-documento.pdf
```

O comando mostra o custo estimado e pergunta antes de gastar. `--teto` limita o gasto (padrão: US$ 5). Quem já usa o Claude Code pode trocar a API por `--via claude-code`.

O documento é enviado ao provedor do modelo. O modelo padrão, Claude Opus 5.6, exige retenção dos dados por 30 dias: não use documento sigiloso sem autorização.

Para saber se uma base antiga ainda serve, tire as notas da versão velha e faça a prova da nova:

```bash
python rodar.py documentos/politica-3.0.md --estudar documentos/politica-2.0.md
```

## Como a prova decide

| Etapa | Quem faz | O que impede o erro |
|---|---|---|
| 1. Dividir e sortear trechos | código | quem escolhe o que cai é o sorteio, não o modelo |
| 2. Escrever as notas | modelo | citação que não existe no documento derruba a nota; as notas têm no máximo metade do tamanho |
| 3. Criar a prova | modelo | outro modelo confere, sem saber quais são as armadilhas |
| 4. Responder três vezes | modelo | sessões separadas, instruções iguais, só o material muda |
| 5. Corrigir | outro modelo | respostas com letras que mudam de dono a cada pergunta |
| 6. Decidir | código | critérios fixados antes e gravados junto da execução |

Depois da prova vem a conversa, em que o modelo só recebe as notas e precisa dizer de quais tirou a resposta. O código confere se elas existem, e resposta sem nota é descartada.

A ideia foi deixar com o código tudo o que ele consegue conferir, e com o modelo só o que depende de entender o texto.

Cada etapa vira um arquivo em `execucoes/`, travado com SHA-256. Se um arquivo mudar depois de pronto, a execução é anulada.

Os critérios estão em `teste_de_conhecimento/decidir.py`: 80% de acerto só com as notas, 4 de 5 armadilhas evitadas e 30 pontos acima de quem respondeu sem material.

## O que os pilotos mudaram

Com o modelo simulado os testes passavam, mas nos pilotos com modelo real apareceram dois problemas, que corrigimos antes das nove provas, sem mexer nos critérios do veredito.

- A base velha era reprovada pelo motivo errado, pois o pedido dizia "versão 3.0", as notas diziam "versão 2.0", e o modelo notou a diferença e não respondeu nada. Agora quem responde não é avisado da versão.
- As notas passavam do limite de tamanho, e a segunda chance repetia o pedido sem contar o motivo da recusa. Agora ela conta.

Mesmo assim, a segunda prova da LGPD parou uma vez, com as notas em 53% do documento, e foi retomada com o mesmo comando. As tentativas recusadas estão no `uso.json` dela.

## Limites

- São 20 perguntas por prova. Um resultado perto do limite pode mudar com outro sorteio: rode com mais de uma `--semente`.
- A política tem 26 trechos e cada prova sorteia 20 deles, então as três provas repetem assuntos.
- Nenhum respondente caiu em armadilha: foram 135 evitadas em 135. Só o modelo simulado, feito para inventar, foi reprovado por elas.
- Quem corrige também é um modelo, e cada prova escreve o próprio critério de meio ponto. A mesma resposta incompleta valeu meio ponto em uma prova e zero em outra. As respostas ficam gravadas para uma pessoa conferir.
- O agente de exemplo recebe todas as notas do assunto, sem busca. Com uma base grande seria preciso buscar antes, e a prova pelo `--agente` serve para medir essa busca também.
- O caso do agente foi feito uma vez, com um documento, e as perguntas são as mesmas da prova que liberou as notas. Ele mostra o portão funcionando, e não quanto um agente costuma acertar.
- As portas testadas foram o agente por HTTP, com modelo real, e a leitura pelo MCP, nos testes. Os canais, como WhatsApp e Google Chat, são exemplos de onde ligar.
- A prova mede o que o documento diz, não se o documento está certo.
- Na conversa, o código confere se a nota existe, mas não se ela responde mesmo a pergunta. Por isso a nota aparece junto, para quem quiser conferir.
- A conversa com documento próprio só foi testada com modelo real uma vez, em um documento Word e com três perguntas. O que está medido de verdade são as nove provas.
- Lê PDF, Word e texto. PDF digitalizado e planilha precisam ser convertidos antes.

## Documentos de exemplo

A Tamborim Papéis e as duas versões da política dela foram inventadas para este projeto. O texto da LGPD é o atualizado que a [Câmara dos Deputados](https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-normaatualizada-pl.html) publica, artigos 1º a 22.

## Licença

O código está sob a licença [MIT](LICENSE). A letra Archivo usa a SIL Open Font License e o 3D usa three.js, também MIT, e os textos das duas licenças estão em `docs/base/`.
