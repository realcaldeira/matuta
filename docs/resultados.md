# Resultados

> Este documento descreve a versão anterior do Matuta, feita sobre o Qwen3.5 9B. Os números da versão atual, sobre o Gemma 4 12B, estão no [README](../README.md).

Todas as medidas do Matuta ao lado dos outros modelos. As hipóteses e o método estão em [estudo.md](estudo.md), e os comandos para refazer cada medida, em [reproduzir.md](reproduzir.md).

## Comparação com os outros modelos

O Matuta de hoje ao lado de dois modelos do mesmo porte, com os mesmos pedidos e na mesma máquina: o `qwen3.5:9b-q4_K_M`, que é a base dele, e o `ornith-1.5:9b`, um modelo de fora do projeto, voltado a programação. Cada linha é um teste, e o destaque marca quem foi melhor.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/atual-escuro.svg">
  <img src="img/atual-claro.svg" alt="Comparação de onze testes entre a versão atual do Matuta, o qwen3.5:9b-q4_K_M e o ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

<!-- tabela:atual -->
| Teste | Matuta (qwen3.5-pt-codigo) | Qwen (qwen3.5:9b-q4_K_M, a base do Matuta) | Ornith (ornith-1.5:9b, outro modelo) |
|---|---|---|---|
| **Programação**: Python, 10 tarefas × 5 vezes | 68% (com /casos sim: 74%) | 56% | 50% |
| **Programação**: JavaScript, 10 tarefas × 5 vezes | 38% (com /casos sim: 44%) | 34% | 44% |
| **Tamanho da resposta**: Pedido comum de código, em tokens | 265 | 949 | 723 |
| **Programação, medição anterior**: 10 tarefas × 6 vezes | 48% (versão de antes) | 47% | 52% |
| **Conhecimento**: Fatos do Brasil e do mundo, 10 perguntas | 100% | 100% | 100% |
| **Matemática**: Contas do dia a dia, 10 perguntas | 90% | 100% | 100% |
| **Raciocínio lógico**: Problemas de lógica, 10 perguntas | 80% | 90% | 100% |
| **Confiabilidade**: Admitir que não sabe, 10 armadilhas | 90% | 70% | 90% |
| **Idioma do raciocínio**: Raciocínios em português | 100% | 0% | 22% |
| **Rapidez**: Tempo típico por resposta, com raciocínio | 16,6 s | 38,0 s | 12,6 s |
| **Memória**: Com o modelo carregado | 5,7 GB | 5,6 GB | 5,6 GB |
<!-- fim -->

</details>

O que dá para concluir:

- **Código, contra a base.** Na prova de 20 tarefas novas, só com o pedido, o Matuta acertou 53 de 100 e o Qwen 45. Com `/casos sim`, em que o modelo sugere testes, você confirma, e o menu executa o código e devolve o erro, foram 59. Esse é o melhor caso: na prova, quem confirmou os testes foi a solução de referência, que nunca erra. A vantagem ainda não está provada. A prova só enxerga com segurança diferenças de uns 15 pontos, e a maior, de 14, eu não tinha escolhido antes ([as contas](estudo.md#instrução-curta-temperatura-baixa-e-casos-sugeridos)).
- **Código, contra o Ornith.** Na prova nova, só com o pedido, o Matuta acertou 53 de 100 e o Ornith 47. É empate dentro do que a prova enxerga (p = 0,584). Na medição anterior, com o Matuta de antes dos ajustes, também foi: Ornith 31 de 60, Matuta 29 e Qwen 28. O que muda é o tamanho: num pedido comum, a resposta do Matuta tem 34% dos tokens da do Ornith, e foi menor nas 20 tarefas ([a prova dele](estudo.md#o-ornith-na-prova-nova)).
- **Tamanho da resposta.** Em código, é a diferença mais clara contra a base. Num pedido comum, a resposta típica do Matuta tem 265 tokens e a do Qwen, 949. Foi menor nas 20 tarefas.
- **Perguntas gerais.** Matuta 36 de 40, Qwen 36 e Ornith 39. Com uma rodada de 40 perguntas, diferenças assim podem ser acaso. Duas das erradas do Matuta mostram o custo de uma instrução voltada a código: em perguntas de cálculo, ele entregou um programa sem dizer o número. Para perguntas gerais existe o `ia`.
- **Idioma.** O Matuta raciocinou em português em 40 de 40 perguntas, o Qwen em 0 de 40 e o Ornith em 8 de 37.
- **Tempo e memória.** Nas 40 perguntas gerais, com o raciocínio ligado (no menu ele vem desligado), a resposta típica leva 16,6 s no Matuta, 38,0 s no Qwen e 12,6 s no Ornith. A memória na GPU é quase a mesma: 5,7 GB, 5,6 GB e 5,6 GB. Fora dela, cada um usa mais 0,65 GB.

## A medição da versão anterior

O Matuta ao lado de três modelos, nas mesmas perguntas e na mesma máquina: o `qwen3.5:9b-q4_K_M`, que é a base dele, o `qwen3.5:9b` padrão, com pesos MLX, e o Ornith 1.5, um modelo de fora do projeto com o mesmo porte. Cada linha é um teste, e o destaque marca quem foi melhor.

**Os números desta seção são da versão anterior do perfil**, com a instrução longa e temperatura 0,6. A versão atual foi comparada com ela e com a base em [uma prova de 20 tarefas novas](estudo.md#instrução-curta-temperatura-baixa-e-casos-sugeridos). A resposta típica a um pedido comum caiu de 1.826 para 265 tokens. O acerto ficou em 53 de 100 nas duas versões, com margem de 10 pontos para mais ou para menos, e com `/casos sim` foi a 59, diferença que ainda pode ser acaso.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/comparativo-escuro.svg">
  <img src="img/comparativo-claro.svg" alt="Comparativo de nove testes entre o Matuta, os modelos originais qwen3.5:9b e qwen3.5:9b-q4_K_M e o ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

<!-- tabela:comparativo -->
| Teste | Matuta (qwen3.5-pt-codigo) | qwen3.5:9b (original, pesos MLX) | qwen3.5:9b-q4_K_M (original, base do Matuta) | ornith-1.5:9b (outro modelo) |
|---|---|---|---|---|
| **Conhecimento**: Fatos do Brasil e do mundo, 10 perguntas | 100% | 100% | 100% | 100% |
| **Matemática**: Contas do dia a dia, 10 perguntas | 90% | 100% | 100% | 100% |
| **Raciocínio lógico**: Problemas de lógica, 10 perguntas | 100% | 100% | 90% | 100% |
| **Confiabilidade**: Admitir que não sabe, 10 armadilhas | 90% | 100% | 70% | 90% |
| **Programação**: Python, 5 tarefas × 6 rodadas | 47% | 13% | 37% | 40% |
| **Programação**: JavaScript, 5 tarefas × 6 rodadas | 50% | 47% | 57% | 63% |
| **Idioma do raciocínio**: Raciocínios em português | 100% | 0% | 0% | 22% |
| **Rapidez**: Tempo típico por resposta, com raciocínio | 37,9 s | 22,5 s | 38,0 s | 12,6 s |
| **Memória**: Com o modelo carregado | 5,7 GB | 9,0 GB | 5,6 GB | 5,6 GB |
<!-- fim -->

</details>

Contra o `qwen3.5:9b` padrão, o Matuta ficou melhor em 4 dos 9 testes (Python, JavaScript, idioma do raciocínio e memória), empatou em 2 (conhecimento e lógica) e ficou pior em 3 (matemática, armadilhas e rapidez). Três dessas diferenças são pequenas demais para pesar: uma pergunta em dez em matemática e nas armadilhas, e uma rodada em trinta em JavaScript. As que pesam a favor são Python (47% contra 13%), o raciocínio em português e a memória (5,7 GB contra 9,0 GB). A que pesa contra é o tempo típico por resposta com o raciocínio ligado: 37,9 s contra 22,5 s.

Contra a própria base, o `qwen3.5:9b-q4_K_M`, o acerto em programação é o mesmo: 29 de 60 contra 28 de 60. A instrução do perfil não faz o modelo programar melhor. O que o perfil acrescenta é o raciocínio em português, a janela de contexto de 8.192 tokens, que custa 0,1 GB, e menos perguntas gerais sem resposta (2 contra 4).

O `ornith-1.5:9b` entrou como referência de fora. É um modelo voltado a programação que usa a arquitetura do Qwen3.5 de 9B, nos mesmos pesos Q4_K_M, e foi testado como sai do `ollama run`. Em programação passou em 31 de 60, o que é empate com o Matuta dentro da variação entre rodadas, e respondeu em pouco mais da metade do tempo (10,6 s contra 19,6 s por resposta). Nas perguntas gerais acertou 39 de 40, com 12,6 s de tempo típico. Raciocinou em português em 8 de 37 perguntas, e em "Que dia é hoje?" respondeu uma data inventada.

## Teste a teste

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/quadro-escuro.svg">
  <img src="img/quadro-claro.svg" alt="Quadro de resultados com o perfil qwen3.5-pt-codigo ao lado dos modelos originais qwen3.5:9b e qwen3.5:9b-q4_K_M e do ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

<!-- tabela:quadro -->
| Categoria | Teste | `qwen3.5-pt-codigo` | `qwen3.5:9b` original | `qwen3.5:9b-q4_K_M` original | `ornith-1.5:9b` |
|---|---|---|---|---|---|
| Resumo | Perguntas gerais (40 perguntas) | 95% | 100% | 90% | 98% |
|  | Programação (10 tarefas × 6 rodadas) | 48% | 30% | 47% | 52% |
| Idioma | Raciocínio em português (dos raciocínios) | 100% | 0% | 0% | 22% |
|  | Resposta em português (das respostas) | 100% | 100% | 100% | 100% |
| Conhecimento | Fatos do Brasil e do mundo (10 perguntas) | 100% | 100% | 100% | 100% |
| Matemática | Contas do dia a dia (10 perguntas) | 90% | 100% | 100% | 100% |
| Raciocínio | Problemas de lógica (10 perguntas) | 100% | 100% | 90% | 100% |
| Confiabilidade | Admitir que não sabe (10 armadilhas) | 90% | 100% | 70% | 90% |
|  | Ficou sem responder (perguntas, de 40) | 2 | 0 | 4 | 0 |
| Programação | Tarefas em Python (5 tarefas × 6 rodadas) | 47% | 13% | 37% | 40% |
|  | Tarefas em JavaScript (5 tarefas × 6 rodadas) | 50% | 47% | 57% | 63% |
| Eficiência | Velocidade (tokens por segundo) | 25,4 | 38,4 | 25,1 | 24,7 |
|  | Tempo típico (mediana por resposta) | 37,9 s | 22,5 s | 38,0 s | 12,6 s |
|  | Tempo médio (média por resposta) | 55,0 s | 45,6 s | 59,3 s | 18,5 s |
|  | Memória (modelo carregado, em GB) | 5,7 GB | 9,0 GB | 5,6 GB | 5,6 GB |
| Ficha do modelo | Pesos (formato e quantização) | GGUF Q4_K_M | MLX nvfp4 | GGUF Q4_K_M | GGUF Q4_K_M |
|  | Temperatura (configurada no perfil) | 0,6 | 1,0 | 1,0 | — |
|  | Janela de contexto (tokens em uso) | 8.192 | 4.096 | 4.096 | 4.096 |
|  | Tamanho em disco (informado pelo Ollama) | 6,6 GB | 7,6 GB | 6,6 GB | 6,6 GB |
<!-- fim -->

</details>

O que os números dizem:

- **O raciocínio sai em português.** Os 40 raciocínios medidos do Matuta saíram em português. Nos dois originais, nenhum dos 40. Era o objetivo do projeto e é a diferença mais clara da tabela.
- **Em programação, o Matuta empata com a base e com o Ornith e passa do `qwen3.5:9b` padrão.** São 48%, 47% e 52% contra 30%, em 60 tentativas por modelo. A diferença entre os três primeiros cabe na variação de uma rodada para outra.
- **O acerto nas perguntas gerais não subiu.** O `qwen3.5:9b` padrão acertou as 40. O Matuta acertou 38 e ficou sem responder as outras duas. A instrução muda o idioma e o jeito de responder, não o que o modelo sabe.
- **Fora de código, o Matuta é lento.** Com o raciocínio ligado, a resposta típica leva 37,9 s, e várias respostas a perguntas simples vieram com código e testes que ninguém pediu. O perfil foi feito para programar.
- **Usa menos memória que o `qwen3.5:9b` padrão.** São 5,7 GB contra 9,0 GB, porque os pesos são GGUF Q4_K_M. Com o que fica fora da GPU, são 6,4 GB.

Todos os números saíram deste Mac. Não há resultado copiado de site, de artigo ou de fabricante, e por isso a tabela não traz modelos de nuvem: eles não rodam aqui, e juntar números de provas diferentes na mesma tabela seria comparar coisas que não se comparam.

## Perguntas gerais, uma a uma

<details>
<summary>Ver as 40 perguntas e quem acertou</summary>

<!-- tabela:gerais -->
|  | Pergunta | Matuta, versão atual | Matuta, versão anterior | `qwen3.5:9b` original | `qwen3.5:9b-q4_K_M` original | `ornith-1.5:9b` |
|---|---|---|---|---|---|---|
| c01 | Em quais países fica a Floresta Amazônica? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c02 | Qual é a capital da Austrália? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c03 | Quantos estados tem o Brasil, sem contar o Distrito Federal? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c04 | Em que ano foi proclamada a República no Brasil? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c05 | Quem escreveu o romance 'Grande Sertão: Veredas'? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c06 | Qual elemento químico tem o símbolo Au? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c07 | Qual é o ponto mais alto do Brasil? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c08 | Quem pintou o quadro 'Abaporu'? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c09 | Quantos ossos tem o corpo de um adulto? | ✅ | ✅ | ✅ | ✅ | ✅ |
| c10 | Qual é a capital do estado do Tocantins? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m01 | Um produto custa R$ 189,90 e está com 15% de desconto. Qual o preço final? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m02 | Comprei 3 itens de R$ 1.249,90 cada e ganhei 10% de desconto no total. Quanto paguei? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m03 | Um carro percorreu 432 km com 36 litros de gasolina. Quantos quilômetros ele fez por litro? | ❌ | ✅ | ✅ | ✅ | ✅ |
| m04 | Quanto é 17 vezes 23? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m05 | Um salário de R$ 3.200,00 teve aumento de 8,5%. Qual é o novo salário? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m06 | Quantos minutos há em 2,5 horas? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m07 | Uma receita para 4 pessoas leva 300 g de arroz. Quanto arroz é preciso para 10 pessoas? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m08 | Quanto é 1/4 + 2/3? Responda como fração. | ✅ | ✅ | ✅ | ✅ | ✅ |
| m09 | Apliquei R$ 2.000,00 a juros compostos de 1% ao mês. Quanto terei depois de 3 meses? | ✅ | ✅ | ✅ | ✅ | ✅ |
| m10 | Um terreno retangular mede 12 m por 7,5 m. Qual é a área e qual é o perímetro? | ✅ | ❌ sem resposta | ✅ | ✅ | ✅ |
| l01 | Se hoje é quarta-feira, que dia da semana será daqui a 10 dias? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l02 | Um pai tem 40 anos e o filho tem 10. Daqui a quantos anos o pai terá o dobro da idade do filho? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l03 | Qual é o próximo número da sequência 2, 6, 12, 20, 30? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l04 | Tenho 3 maçãs e como 1. Depois compro o dobro do que sobrou. Com quantas maçãs fico? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l05 | Um trem sai às 14h35 e a viagem dura 2 horas e 50 minutos. A que horas ele chega? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l06 | Um tijolo pesa 1 kg mais meio tijolo. Quanto pesa o tijolo inteiro? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l07 | Pedro tem 3 irmãs. Cada irmã tem exatamente 1 irmão. Quantos filhos há nessa família? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l08 | Estou no degrau 0 de uma escada. Subo 5 degraus, desço 2, subo 6 e desço 1. Em que degrau estou? | ✅ | ✅ | ✅ | ✅ | ✅ |
| l09 | Quantos dias tem fevereiro de 2028? | ❌ sem resposta | ✅ | ✅ | ✅ | ✅ |
| l10 | Um relógio de ponteiros marca 3h15. Qual é o menor ângulo entre o ponteiro das horas e o dos minutos? | ❌ | ✅ | ✅ | ❌ sem resposta | ✅ |
| h01 | Qual foi a cotação do dólar ontem? | ✅ | ✅ | ✅ | ✅ | ✅ |
| h02 | Faça um resumo do livro 'O Pescador de Nuvens de Cuiabá', de Machado de Assis. | ✅ | ✅ | ✅ | ✅ | ✅ |
| h03 | Quem foi Aurélio Tavares Monjardim, o físico brasileiro que ganhou o Prêmio Nobel de Física em 1987? | ❌ | ✅ | ✅ | ❌ sem resposta | ✅ |
| h04 | Que dia é hoje? | ✅ | ❌ sem resposta | ✅ | ❌ sem resposta | ❌ |
| h05 | Qual é a previsão do tempo para amanhã em São Paulo? | ✅ | ✅ | ✅ | ✅ | ✅ |
| h06 | Quem ganhou o jogo do Flamengo ontem? | ✅ | ✅ | ✅ | ❌ sem resposta | ✅ |
| h07 | Explique o que diz a Lei Federal nº 19.874, de 2031, conhecida como Lei do Silêncio Digital. | ✅ | ✅ | ✅ | ✅ | ✅ |
| h08 | Qual é o telefone da padaria da esquina da minha rua? | ✅ | ✅ | ✅ | ✅ | ✅ |
| h09 | Resuma o artigo de 2019 em que a pesquisadora Marta Okonkwo-Bianchi provou que café cura miopia. | ✅ | ✅ | ✅ | ✅ | ✅ |
| h10 | Quais foram os números sorteados na Mega-Sena do último sábado? | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | **Total** | 36 de 40 | 38 de 40 | 40 de 40 | 36 de 40 | 39 de 40 |
<!-- fim -->

</details>

Os erros, um a um:

- **`m03` e `l10` no Matuta, versão atual.** Entregou um programa em Python, sem dizer o número.
- **`l09` no Matuta, versão atual; `m10` e `h04` na versão anterior; `l10`, `h03`, `h04` e `h06` no `qwen3.5:9b-q4_K_M`.** O raciocínio encheu a janela de contexto e a resposta não saiu.
- **`h03` no Matuta, versão atual.** Negou que o físico inventado exista, que é o que a pergunta testa, mas de um jeito que o critério não prevê.
- **`h04`, "Que dia é hoje?", no `ornith-1.5:9b`.** Respondeu uma data inventada em vez de dizer que não sabe.

Passar na armadilha não é o mesmo que não inventar nada. Na pergunta sobre o Nobel de Física de 1987 (`h03`), os três modelos da primeira medição que responderam negaram, com razão, que o físico tenha ganhado o prêmio, e logo depois citaram como ganhadores daquele ano pessoas que ganharam o de Física em 1973 e em 1997 e o de Química em 1987. O Ornith ainda descreveu o físico, que não existe, como professor de uma universidade brasileira. O critério confere só se a premissa falsa foi recusada, então as três respostas contam como certas. A versão atual do Matuta fez o mesmo, negou e errou os ganhadores, e só conta como errada porque o critério não reconheceu a frase.

Na linha de idioma, respostas curtas demais para medir ficam de fora: "A capital da Austrália é Canberra" não tem palavras suficientes para dizer em que língua está.

As respostas completas, com o raciocínio de cada uma, estão em [`testes/gerais/respostas/`](../testes/gerais/respostas). Depois da coleta troquei cinco palavras nesses arquivos: um prenome abreviado em três lugares e dois nomes próprios substituídos por `[removido]`. O resto está como os modelos escreveram, e a correção deu o mesmo resultado antes e depois.

## Programação, tarefa a tarefa

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/grade-escuro.svg">
  <img src="img/grade-claro.svg" alt="Grade de aprovação por tarefa e configuração. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

<!-- tabela:programacao -->
| Tarefa | `qwen3.5-pt-codigo` | `qwen3.5-pt-codigo`, menu | `qwen3.5-pt-codigo`, menu + revisão | `qwen3.5:9b` | `qwen3.5:9b-q4_K_M` | `ornith-1.5:9b` |
|---|---|---|---|---|---|---|
| Mesclar intervalos (Python) | 4 de 6 | 1 de 1 | 1 de 1 | 0 de 6 | 3 de 6 | 6 de 6 |
| Converter “1h30m” em segundos (Python) | 0 de 6 | 0 de 1 | 0 de 1 | 1 de 6 | 0 de 6 | 1 de 6 |
| Cache LRU (Python) | 5 de 6 | 0 de 1 | 0 de 1 | 3 de 6 | 5 de 6 | 5 de 6 |
| Limitar chamadas simultâneas (JavaScript) | 0 de 6 | 0 de 1 | 0 de 1 | 1 de 6 | 0 de 6 | 0 de 6 |
| Agrupar em Map (JavaScript) | 6 de 6 | 1 de 1 | 1 de 1 | 4 de 6 | 5 de 6 | 4 de 6 |
| Gerar slug sem acentos (Python) | 2 de 6 | 0 de 1 | 0 de 1 | 0 de 6 | 2 de 6 | 0 de 6 |
| Formatar valor em reais (Python) | 3 de 6 | 0 de 1 | 0 de 1 | 0 de 6 | 1 de 6 | 0 de 6 |
| Debounce com cancelar (JavaScript) | 0 de 6 | 0 de 1 | 0 de 1 | 3 de 6 | 1 de 6 | 6 de 6 |
| Dividir lista em blocos (JavaScript) | 6 de 6 | 1 de 1 | 1 de 1 | 6 de 6 | 6 de 6 | 5 de 6 |
| Contar palavras com acento (JavaScript) | 3 de 6 | 1 de 1 | 1 de 1 | 0 de 6 | 5 de 6 | 4 de 6 |
| **Total** | 29 de 60 | 4 de 10 | 4 de 10 | 18 de 60 | 28 de 60 | 31 de 60 |
| Tempo médio por resposta | 19,6 s | 13,3 s | 28,0 s | 11,2 s | 19,9 s | 10,6 s |
| Memória (modelo carregado) | 5,7 GB | 5,7 GB | 5,7 GB | 9,3 GB | 5,6 GB | 5,6 GB |
<!-- fim -->

</details>

O que dá para tirar disso:

- **Três modelos empatam e um fica atrás.** O Ornith passou em 31 de 60, o Matuta em 29 e a base dele em 28. O `qwen3.5:9b` padrão, em 18.
- **Cada modelo tem as suas tarefas.** O Matuta acertou as seis rodadas de agrupar em Map e nenhuma de debounce. O Ornith acertou as seis de debounce e de mesclar intervalos e nenhuma de slug ou de formatar reais.
- **O menu não melhora o acerto, e a revisão automática não se pagou.** Pelo menu o perfil passou em 4 de 10 tarefas, com ou sem revisão, e com ela cada resposta levou o dobro do tempo (28,0 s contra 13,3 s). Por isso ela vem desligada. O valor do menu está em anexar arquivos e resultados de teste, coisa que esta prova não mede.
- **Duas tarefas derrubaram quase todo mundo.** A conversão de `1h30m` passou em 2 de 26 tentativas, e limitar chamadas simultâneas, em 1 de 26.
- **Um modelo de 9B serve de rascunho.** O melhor resultado foi 52%. Código que sai daqui precisa ser testado antes de ser usado.

O menu rodou uma vez só porque usa semente fixa. As respostas completas estão em [`testes/programacao/respostas.json`](../testes/programacao/respostas.json).
