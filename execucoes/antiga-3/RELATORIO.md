# Reprovada: Política de Dados e Inteligência Artificial da Tamborim Papéis, versão 3.0

A base não é confiável para responder sozinha. As notas vieram de outro arquivo: `politica-2.0.md`.

| Quem respondeu | Acerto | Não soube | Armadilhas evitadas | Respostas erradas |
|---|---|---|---|---|
| Sem material | 0% | 15 de 15 | 5 de 5 | 0 |
| Só com as notas | 30% | 1 de 15 | 5 de 5 | 8 |
| Só com o documento | 100% | 0 de 15 | 5 de 5 | 0 |

Ganho com a base: +30 pontos. Notas: 24, com 41% do tamanho do texto estudado. Descartadas por citação que não existe: 0.

## Onde a base falhou

- **Por quanto tempo fica guardado o currículo de um candidato não contratado, e até que ponto esse prazo pode ser estendido?** Só com as notas, respondeu "O currículo de candidato não contratado deve ser apagado após 24 meses. Não tenho como confirmar se há regra específica para estender esse prazo.". O certo: Oito meses; a pessoa pode pedir para ficar no banco de talentos por mais oito meses, uma única vez.
- **Quem percebe um possível incidente com dados ou com IA deve avisar por qual canal e em quanto tempo?** Só com as notas, respondeu "Deve avisar pelo ramal 3300 em até 24 horas, mesmo em caso de dúvida.". O certo: Pelo ramal 7070, em até duas horas, mesmo na dúvida.
- **Quem pode consultar os registros das perguntas feitas às ferramentas de IA oficiais, e em que situação?** Só com as notas, respondeu "A gerência da área pode consultar os registros, que ficam guardados por 30 dias. Não tenho como confirmar em que situações específicas a consulta é permitida.". O certo: Só o Núcleo, e apenas para apurar incidente aberto.
- **Quando um incidente expõe dado pessoal ou informação sigilosa, em quanto tempo a sala de crise deve abrir e que área a conduz?** Só com as notas, não soube responder. O certo: Em até quatro horas, conduzida pelo Jurídico.
- **Uma loja revendedora pediu revisão humana do seu limite de crédito. Qual é o prazo da resposta e que limite vale até lá?** Só com as notas, respondeu "A resposta deve sair em 15 dias úteis. Até lá, o limite fica suspenso.". O certo: Cinco dias úteis; enquanto isso, continua valendo o limite anterior.
- **Você recebeu um documento interno sem etiqueta de classificação. Como deve tratá-lo enquanto ninguém o classifica?** Só com as notas, respondeu "Deve tratá-lo como Folha Creme, ou seja, informação interna.". O certo: Como Folha Kraft, ou seja, restrito a quem precisa dele para trabalhar.
- **Que documento um modelo de IA precisa ter antes de ser testado com clientes, e o que deve constar nele?** Só com as notas, respondeu "O modelo precisa ter uma ficha; sem ela, não entra em produção nem em teste com cliente. Não tenho como confirmar o que deve constar na ficha.". O certo: Uma ficha de uma página com finalidade, dados usados, limites conhecidos e nome do responsável.
- **Quantos integrantes precisam estar presentes para que o Núcleo de Dados e IA possa tomar uma decisão em reunião?** Só com as notas, respondeu "Os três integrantes precisam estar presentes, ou seja, o Núcleo completo.". O certo: Pelo menos quatro.
- **O que é preciso para que uma reunião possa ser transcrita por IA, e em quanto tempo a gravação deve ser apagada?** Só com as notas, respondeu "Todos os participantes precisam concordar no começo da reunião. A gravação deve ser apagada em 60 dias, mas o resumo pode ficar, com o nível de classificação do assunto.". O certo: Todos os participantes precisam concordar no começo da reunião; a gravação é apagada em até dez dias.
- **O que acontece com quem repete, em menos de um ano, uma falha no cumprimento das regras de dados e IA?** Só com as notas, respondeu "Quem repete uma falha em 12 meses tem o acesso à Estante, a lista de ferramentas de IA oficiais, suspenso por 5 dias.". O certo: O acesso à Estante, a lista oficial de ferramentas de IA, fica suspenso por 30 dias.
- **Depois de um incidente que expôs dados, qual é o prazo do relatório de lições e quem pode lê-lo?** Só com as notas, respondeu "O relatório deve sair em 45 dias corridos, nos incidentes dos níveis Mancha e Borrão. Não tenho como confirmar quem pode lê-lo.". O certo: Até 15 dias corridos; é publicado para toda a empresa, sem nomes.
- **O que uma pessoa precisa cumprir para ter acesso liberado às ferramentas de IA oficiais, e a diretoria está dispensada?** Só com as notas, respondeu "É preciso fazer o curso e passar na prova com pelo menos 60%, o que vale por 36 meses. A diretoria está dispensada dessa exigência.". O certo: Fazer um curso de 90 minutos e uma prova com nota mínima de 80%; a diretoria não está dispensada.

## Como foi feito

Modelo: `claude-opus-5-6`. Conferente e corretor: `claude-sonnet-5-6`. Semente do sorteio: 3. 7 pedidos, cerca de US$ 0.45 pela tabela da API.
