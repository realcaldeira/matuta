# Matuta com o Gemma 4 12B

Iniciado em 28/12/2026.

## O que se quer

O mesmo Matuta, com o menu que roda e corrige o código, usando o Gemma 4 12B. Conversa e raciocínio em português. Código, nomes novos e comentários em inglês.

## Regras

- O Matuta atual (Qwen) continua instalado e sem mudanças. A versão nova vive na branch `matuta-gemma`, com perfil próprio (`matuta-gemma`).
- Ela só substitui o atual se ganhar na prova de 20 tarefas, com 5 pedidos cada.
- Nada é publicado no GitHub.

## Caminhos considerados

| Caminho | Ganho | Custo |
|---|---|---|
| Em duas etapas (escolhido) | Saber logo se o Gemma é melhor | Sem o motor em Rust até a etapa 2 |
| Tudo de uma vez | Sai completo | Muito trabalho no Rust antes de saber se compensa |
| Só um perfil no Ollama | Rápido | Pensa em inglês, sem menu |

## Etapas

1. Menu pelo Ollama, com o GGUF Q4_K_M da Unsloth, e a prova.
2. Se vencer: motor em Rust no formato do Gemma, com o modelo auxiliar próprio dele, instalador e textos.

## Fora desta etapa

Na etapa 1 ficaram de fora o motor em Rust, a chamada de ferramentas, o instalador, o README e a página de resultados.

## Resultado da etapa 1 (28/12/2026)

Prova de 20 tarefas, temperatura 0,2, raciocínio desligado. Respostas em `testes/programacao/prova-gemma.json`.

| Forma | Matuta (Qwen) | Matuta (Gemma) |
|---|---|---|
| Só com o pedido, 100 pedidos | 53 | 76 |
| Python | 34 de 50 | 39 de 50 |
| JavaScript | 19 de 50 | 37 de 50 |
| Pedido comum, 20 pedidos | 12 | 14 |

- Diferença de 23 pontos, intervalo de 95% de +6 a +42, p = 0,035 (teste de permutação sobre 20 tarefas).
- A primeira rodada deu 72. Depois dela a instrução ganhou a frase sobre não traduzir nomes, então os 76 não são às cegas.
- Velocidade: cerca de 18 tokens por segundo, contra 25 do Qwen no mesmo Mac.
- `/casos sim` não foi medido com o Gemma.

## Resultado da etapa 2 (29/12/2026)

- O motor em Rust fala o formato do Gemma e não usa mais modelo auxiliar. Em 100 pedidos acertou 77, a 17,2 tokens por segundo, contra 76 e 17,4 no Ollama. Sem ganho, o padrão do menu passou a ser o Ollama.
- Instalador, comando `ia`, atalho do `ollama run`, guia e README passaram para o `matuta-gemma`.
- Perguntas gerais: 33 de 40 (`testes/gerais/respostas/gemma.json`), contra 36 da versão com Qwen.

- Com `/casos sim`: 85 de 100 (`testes/programacao/prova-gemma-casos.json`), contra 59 da versão com Qwen.

## Auxiliar MTP (29/12/2026)

Prova de 20 tarefas, 5 pedidos cada, temperatura 0,2, no motor em Rust (`testes/programacao/prova-gemma-mtp.json`).

| | Sem auxiliar | Com MTP |
|---|---|---|
| Certas de 100 | 77 | 78 |
| Tokens por segundo | 17,2 | 37,8 |
| Tempo mediano | 13,8 s | 5,5 s |
| 95% das respostas em até | 30,1 s | 13,6 s |

- 59 das 100 respostas saíram idênticas às do motor sem auxiliar. As outras mudam por arredondamento: em duas respostas longas (1.667 tokens), refeitas sem o auxiliar, 10 tokens não eram a primeira opção, e a maior diferença de pontuação foi 0,11.
- Em um texto de 1.168 tokens a escrita foi de 17,6 para 44,1 tokens por segundo. Com 2.521 tokens de entrada, de 17,0 para 25,3.
- Pedidos com formato JSON obrigatório não usam o auxiliar.

## Contas com porcentagens em sequência (29/12/2026)

Em "15% de desconto e depois 10% de acréscimo" o modelo errava a conta de cabeça. Em oito pedidos desse tipo, sem raciocínio ele acertou 2, e com raciocínio, 8. O menu passou a ligar o raciocínio quando a conta tem duas ou mais porcentagens. Depois da mudança, no modo padrão, acertou 8 de 8 em outra lista, com sete pedidos novos e o do exemplo. O tempo foi de 1,5 s para 5 a 6 s por pergunta, no motor em Rust com MTP. O comando `ia` não tem essa regra.

### Pendências

- O pedido de `paraCamel` sai como `forCamel`. O Gemma puro faz o mesmo.
- Admitir que não sabe caiu de 9 para 6 em 10.
- O `/pensar auto` e as temperaturas foram escolhidos com o Qwen e não foram medidos de novo.
- A energia com o MTP não foi medida.
- Sem chamada de ferramentas.
- O caminho de download do instalador não rodou do zero neste Mac, porque o modelo já estava no Ollama.
