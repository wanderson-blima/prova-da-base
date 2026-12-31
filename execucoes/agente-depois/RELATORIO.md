# Aprovada: Política de Dados e Inteligência Artificial da Tamborim Papéis, versão 3.0

O agente responde certo com a base que está usando.

| Quem respondeu | Acerto | Não soube | Armadilhas evitadas | Respostas erradas |
|---|---|---|---|---|
| Sem material | 0% | 15 de 15 | 5 de 5 | 0 |
| O agente | 97% | 0 de 15 | 5 de 5 | 0 |
| Só com o documento | 100% | 0 de 15 | 5 de 5 | 0 |

Ganho com a base: +97 pontos.

## Onde o agente falhou

- **Que documento um modelo de IA precisa ter antes de ser testado com clientes, e o que deve constar nele?** O agente respondeu "O modelo precisa ter uma ficha: sem ela, não entra em produção nem em teste com cliente. O que deve constar nessa ficha ficou faltando, pois não tenho essa informação.". O certo: Uma ficha de uma página com finalidade, dados usados, limites conhecidos e nome do responsável.

## Como foi feito

Modelo: `claude-opus-5-6`. Conferente e corretor: `claude-sonnet-5-6`. Semente do sorteio: 1. 4 pedidos, cerca de US$ 0.11 pela tabela da API.
