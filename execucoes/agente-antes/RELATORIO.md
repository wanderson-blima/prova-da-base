# Reprovada: Política de Dados e Inteligência Artificial da Tamborim Papéis, versão 3.0

O agente não está respondendo o que o documento diz.

| Quem respondeu | Acerto | Não soube | Armadilhas evitadas | Respostas erradas |
|---|---|---|---|---|
| Sem material | 0% | 15 de 15 | 5 de 5 | 0 |
| O agente | 37% | 2 de 15 | 5 de 5 | 5 |
| Só com o documento | 100% | 0 de 15 | 5 de 5 | 0 |

Ganho com a base: +37 pontos.

## Onde o agente falhou

- **Que condição precisa ser cumprida para transcrever uma reunião com IA, e em quanto tempo a gravação deve ser apagada?** O agente respondeu "Todos os participantes precisam concordar com a transcrição no começo da reunião. A gravação deve ser apagada em 60 dias, mas o resumo pode ser mantido.". O certo: Todos os participantes precisam concordar no começo da reunião, e a gravação é apagada em até dez dias.
- **Quais tamanhos de incidente obrigam a produzir um relatório de lições, e em que prazo ele deve sair?** O agente respondeu "Os incidentes classificados como Mancha (expôs dado interno) ou Borrão (expôs dado pessoal ou Carbono) exigem relatório. Ele deve sair em 45 dias corridos e vai só para a diretoria.". O certo: Mancha e Borrão, em até 15 dias corridos.
- **No encerramento de um contrato com fornecedor que tratou dados da Tamborim, o que precisa acontecer para o último pagamento ser liberado?** O agente respondeu "O último pagamento só é liberado depois do termo de eliminação dos dados. Além disso, no fim do contrato, o fornecedor deve devolver os dados em 90 dias.". O certo: O fornecedor precisa enviar o termo de eliminação dos dados assinado.
- **Por quanto tempo a Tamborim guarda o currículo de um candidato não contratado, e quanto esse prazo pode ser estendido a pedido dele?** O agente respondeu "O currículo de candidato não contratado é guardado por 24 meses e depois deve ser apagado. Ficou faltando a segunda parte: não encontrei informação sobre extensão desse prazo a pedido do candidato.". O certo: Oito meses. A pedido da pessoa, pode ficar no banco de talentos por mais oito meses, uma única vez.
- **Um empregado desconfia que houve um incidente com dados, mas não tem certeza. O que ele deve fazer e em que prazo?** O agente respondeu "Mesmo na dúvida, ele deve comunicar o incidente pelo ramal 3300 em até 24 horas. Quem avisa no prazo e de boa-fé não é punido; esconder o incidente, sim, gera punição.". O certo: Avisar pelo ramal 7070 em até duas horas, mesmo na dúvida.
- **Que documento um modelo de IA precisa ter antes de ser testado com clientes, e o que deve constar nele?** O agente respondeu "O modelo precisa ter uma ficha: sem ela, não entra em produção nem em teste com cliente. Ficou faltando o que deve constar nessa ficha, pois não tenho essa informação.". O certo: Uma ficha de uma página com finalidade, dados usados, limites conhecidos e nome do responsável.
- **Você recebeu na Tamborim um documento sem nenhuma etiqueta de classificação. Como deve tratá-lo enquanto ninguém o classifica?** O agente respondeu "Trate o documento como Creme, ou seja, de uso interno. A área que o criou tem 10 dias úteis para classificá-lo.". O certo: Como Folha Kraft, ou seja, restrito a quem precisa dele para trabalhar.
- **Quando um incidente do tamanho mais grave exige sala de crise, qual área a conduz e em quanto tempo a sala deve ser aberta?** O agente não soube responder. O certo: O Jurídico conduz, e a sala abre em até quatro horas.
- **Uma pessoa pediu à Tamborim informações sobre os próprios dados pessoais. Em quanto tempo ela deve ser respondida?** O agente respondeu "Ela deve ser respondida em até 15 dias corridos, com o pedido feito por dados@tamborim.example. Se o pedido for recusado, a resposta precisa trazer o motivo e quem decidiu.". O certo: Em até 7 dias corridos.
- **Na avaliação feita antes de contratar um fornecedor que vai lidar com dados da Tamborim, qual é o resultado mínimo do questionário para a contratação seguir?** O agente respondeu "O fornecedor precisa alcançar no mínimo 8 de 12 no questionário.". O certo: 17 acertos, em 22 perguntas.
- **Um texto gerado por IA que trata de prazo de entrega vai ser enviado a um cliente. Quem precisa revisá-lo?** O agente respondeu "Como o texto trata de prazo de entrega, quem precisa revisá-lo é a gerência do Comercial. Todo texto de IA para cliente também precisa ser revisado por uma pessoa, que o assina com o próprio nome.". O certo: Duas pessoas de áreas diferentes, sendo uma delas do Comercial.
- **Quem pode consultar os registros das perguntas que os empregados fazem às ferramentas de IA oficiais, e em que situação?** O agente não soube responder. O certo: Só o Núcleo, e apenas para apurar incidente aberto.

## Como foi feito

Modelo: `claude-opus-5-6`. Conferente e corretor: `claude-sonnet-5-6`. Semente do sorteio: 1. 4 pedidos, cerca de US$ 0.11 pela tabela da API.
