<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/capa-escuro.svg">
  <img src="docs/img/capa-claro.svg" alt="Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco" width="100%">
</picture>

# Assistente de programação que pensa em português

O Matuta roda inteiro no seu Mac, sem internet. É o Qwen3.5 de 9B no [Ollama](https://ollama.com), com uma instrução curta de programação, o raciocínio em português e um menu de terminal que pode testar o código antes de entregar.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

## O Matuta em um Mac de 16 GB

O modo **econômico** usou 940 MB a menos que o **automático**. Com o auxiliar ligado, o automático terminou os oito pedidos 2,49 s antes. Os dois usam o mesmo Qwen3.5 de 9B.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/memoria-escuro.svg">
  <img src="docs/img/memoria-claro.svg" alt="Tempo total e pico de memória residente em oito pedidos. Versão anterior, 29,97 s e 7,18 GB. Automático, 10,87 s e 7,38 GB. Econômico, 13,36 s e 6,44 GB." width="100%">
</picture>

Para deixar mais memória livre, use `/memoria economica`. O motor Rust dispensa o auxiliar e limita o contexto a 4.096 tokens. Para priorizar velocidade, use `/memoria auto`. Digite `/salvar` para lembrar a escolha.

<details>
<summary><strong>Veja os oito pedidos e o tempo de cada resposta</strong></summary>

| Pedido | Rust anterior | Automático | Econômico |
|:--|--:|--:|--:|
| Somar 18 e 24 | 0,64 s | 0,41 s | **0,35 s** |
| Calcular a chegada de um trem | 4,65 s | 0,48 s | **0,43 s** |
| Ajustar uma receita de 4 para 10 pessoas | 2,30 s | 0,39 s | **0,37 s** |
| Calcular um aumento de 8,5% | 2,86 s | 0,68 s | **0,64 s** |
| Java · detectar estouro na soma de inteiros | 4,41 s | **2,63 s** | 3,35 s |
| JavaScript · remover duplicados e preservar identidade | 9,63 s | **1,97 s** | 3,12 s |
| DevOps · validar uma implantação no Kubernetes | 2,68 s | **1,93 s** | 2,23 s |
| Segurança · proteger segredos na integração contínua | 2,80 s | **2,38 s** | 2,87 s |
| **Total** | **29,97 s** | **10,87 s** | **13,36 s** |

Uma rodada por configuração no mesmo Mac, com o motor já aberto e sem histórico entre pedidos. A memória é o pico residente (RSS) dos processos filhos, em GB decimais. O tempo inclui a verificação local quando aplicável.

Nas quatro perguntas simples, o total gerado caiu de 381 para 26 tokens. Para o trem, por exemplo, o Matuta respondeu **17h25** em vez de escrever um programa. O tamanho das respostas influencia os tempos. Esta amostra não mede ganho geral de precisão nem consumo de energia.

</details>

## Como ele pensa

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pensamento-escuro.svg">
  <img src="docs/img/pensamento-claro.svg" alt="O começo do raciocínio dos três modelos para a pergunta 'Quantos minutos há em 2,5 horas?'. O Matuta raciocina em português, e o Qwen e o Ornith, em inglês. Nas 40 perguntas da medição, o raciocínio saiu em português em 40 de 40 no Matuta, 0 de 40 no Qwen e 8 de 37 no Ornith." width="100%">
</picture>

O trecho em amarelo já vai escrito no prompt. O modelo continua no idioma em que o texto começa, e o resto sai em português.

## Como ele se compara

As provas abaixo comparam o perfil anterior aos outros modelos. Elas foram feitas antes dos novos focos e do modo econômico.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/resultados-escuro.svg">
  <img src="docs/img/resultados-claro.svg" alt="Código certo em 100 pedidos: Matuta 53, Qwen 45, Ornith 47. Tamanho da resposta em tokens: Matuta 265, Qwen 949, Ornith 723. Perguntas gerais certas, de 40: Matuta 36, Qwen 36, Ornith 39. Tempo de resposta: Matuta 16,6 s, Qwen 38,0 s, Ornith 12,6 s." width="100%">
</picture>

O Qwen é a base do Matuta (`qwen3.5:9b-q4_K_M`). O Ornith é um modelo de fora, voltado a programação (`ornith-1.5:9b`). Os três têm 9B com pesos Q4_K_M e foram medidos no mesmo Mac: Apple M6 com 16 GB, macOS 27.3, Ollama 0.40.25 e 0.40.26, entre 21 e 27 de dezembro de 2026.

### Programação

20 tarefas, 10 em Python e 10 em JavaScript, separadas das usadas para ajustar o menu. Quem decide o acerto são testes que o modelo não vê.

| | Matuta | Qwen | Ornith |
|---|---|---|---|
| Certas em 100 pedidos (20 tarefas, 5 vezes cada) | **53** | 45 | 47 |
| Python, de 50 | 34 | 28 | 25 |
| JavaScript, de 50 | 19 | 17 | 22 |
| Com `/casos sim`, de 100 | 59 | não medido | não medido |
| Certas em 20 pedidos comuns, um por tarefa | 12 | 8 | 11 |
| Tokens da resposta típica nesses 20 | **265** | 949 | 723 |

Os 100 pedidos terminam com uma frase que limita o formato da resposta. Os 20 comuns vão sem ela.

- **O que está claro:** para o mesmo pedido, o Matuta escreve bem menos que o Qwen. Foi assim nas 20 tarefas.
- **O que não está:** se ele programa melhor. Com 100 pedidos, a prova só enxerga com segurança diferenças de uns 15 pontos. A de 8 pontos para o Qwen e a de 6 para o Ornith podem ser acaso.

### Perguntas gerais

40 perguntas, uma rodada, com o raciocínio ligado. No menu ele vem desligado.

| | Matuta | Qwen | Ornith |
|---|---|---|---|
| Certas, de 40 | 36 | 36 | **39** |
| Fatos, de 10 | 10 | 10 | 10 |
| Contas, de 10 | 9 | 10 | 10 |
| Lógica, de 10 | 8 | 9 | 10 |
| Armadilhas, em que o certo é admitir que não sabe, de 10 | 9 | 7 | 9 |
| Sem resposta | 1 | 4 | 0 |
| Raciocínio em português | 40 de 40 | 0 de 40 | 8 de 37 |
| Tempo típico por resposta | 16,6 s | 38,0 s | 12,6 s |
| Memória de GPU com o modelo carregado | 5,7 GB | 5,6 GB | 5,6 GB |

Cada modelo usa mais 0,65 GB fora da GPU. O Matuta foi medido com janela de contexto de 8.192 tokens, e os outros dois, com 4.096.

**A correção confere só o fato perguntado.** Detalhe inventado a mais não tira ponto, e há respostas contadas como certas que inventam: o Qwen cita obras que Machado de Assis não escreveu, e o Ornith afirma que uma pesquisadora inventada na pergunta é professora da USP. Não confie nos detalhes sem conferir.

[Ver todos os resultados](docs/resultados.md)

## Motor em Rust

O menu tem um motor próprio, sobre o llama.cpp, que usa os mesmos pesos e um modelo auxiliar de 0,8B para adivinhar as próximas palavras. Medido em 27/12/2026, com o Ollama 0.40.26:

| 100 pedidos de código | Motor em Rust | Ollama |
|---|---|---|
| Certas | 54 | 53 |
| Tokens por segundo | 40,5 | 23,4 |
| Tempo por resposta, média | 4,1 s | 7,2 s |
| Primeira palavra, mediana | 0,24 s | 0,39 s |
| Energia da GPU por token | 0,349 J | 0,327 J |

As certas do Ollama são as das cinco rodadas da prova acima, e o tempo dele, de três rodadas refeitas no mesmo dia. Em 13 pedidos de correção de código, o motor escreveu 57,9 tokens por segundo, contra 44,5 do Ollama com a aceleração por repetição.

Em uma conversa, o ganho aparece a partir da segunda pergunta ([`testes/conversas.py`](testes/conversas.py), uma rodada, respostas de 18 a 20 tokens):

| Tokens no contexto | Pergunta | Rust | Rust sem o auxiliar | Ollama |
|---|---|---|---|---|
| 811 | a primeira | 4,4 s | 2,2 s | 4,7 s |
| 811 | as seguintes | 0,57 s | 1,07 s | 0,99 s |
| 2.778 | a primeira | 7,2 s | 4,6 s | 7,2 s |
| 2.778 | as seguintes | 0,68 s | 1,10 s | 0,98 s |
| 5.555 | a primeira | 11,7 s | 8,3 s | 10,9 s |
| 5.555 | as seguintes | 0,71 s | 1,18 s | 0,98 s |

Os 100 pedidos da primeira tabela foram medidos antes da última revisão do motor. Depois dela, refiz os 100: 54 certas, 99 textos idênticos e 4,2 s de média. Os dados estão em [`prova-rust.json`](testes/programacao/prova-rust.json) e [`prova-rust-revisao.json`](testes/programacao/prova-rust-revisao.json).

A memória total do motor em Rust não foi comparada com a do Ollama.

## Como funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pilha-escuro.svg">
  <img src="docs/img/pilha-claro.svg" alt="Um jabuti carrega três camadas. Feitas neste projeto: o menu de terminal, que anexa arquivos, roda testes e executa o código, e o perfil qwen3.5-pt-codigo, com instrução curta e pensamento que já começa em português. Igual ao original: os pesos do Qwen3.5 9B, sem treino novo. Tudo no seu Mac, pelo Ollama, sem internet." width="100%">
</picture>

Com o motor em Rust instalado, quem responde no menu é ele, no lugar do Ollama. O `ia` e os outros apps continuam no Ollama.

Com `/casos sim`, o código passa por testes antes de chegar a você:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/casos-escuro.svg">
  <img src="docs/img/casos-claro.svg" alt="Você confirma os testes que o modelo sugeriu, o modelo escreve o código e o menu executa, se você autorizar. Se passa, a resposta sai. Se falha, o erro volta para o modelo, até 3 tentativas." width="100%">
</picture>

Quem confirma é você porque um em cada sete testes sugeridos vem errado. Na prova, o acerto foi de 53 para 59 de 100. É o melhor caso, porque ali ninguém confirmou teste errado, e a diferença ainda pode ser acaso.

## Instalar

Precisa de macOS, do Ollama aberto e de Python 3. O instalador baixa os pesos (6,6 GB), e em uso o modelo ocupa uns 6,4 GB de memória pelo Ollama.

```bash
git clone https://github.com/realcaldeira/matuta.git
cd matuta
python3 scripts/instalar.py
```

O [motor em Rust](docs/guia.md#motor-em-rust) é opcional e precisa de duas coisas:

1. `brew install rust llama.cpp` antes de rodar o instalador, que então compila o motor.
2. O modelo auxiliar, de 533 MB, em `~/.cache/matuta/Qwen3.5-0.8B-Q4_K_M.gguf`. É o Qwen3.5-0.8B em Q4_K_M, na conversão da Unsloth. **O instalador não baixa esse arquivo.**

Sem um dos dois, o menu usa o Ollama.

Ele cria o perfil no Ollama e dois comandos em `~/.local/bin`: o `ia` e um atalho chamado `ollama`, que abre o menu quando você pede o Matuta e repassa todo o resto ao Ollama. O guia mostra [o que muda no seu Mac](docs/guia.md#instalação) e um [ajuste opcional de memória e velocidade](docs/guia.md#memória-e-velocidade).

## Usar

```bash
# o menu de programação
ollama run qwen3.5-pt-codigo

# uma pergunta rápida, fora de programação
ia "Quanto é 15% de 80?"
```

| No menu | O que faz |
|---|---|
| `/arquivo caminho` | anexa um arquivo do projeto à pergunta |
| `/teste comando` | roda um comando, como os seus testes, e anexa o resultado |
| `/exemplos` | executa o código contra os exemplos que você escrever |
| `/casos sim` | o modelo sugere os testes e você confirma |
| `/pensar sim` | liga o raciocínio, que aparece antes da resposta |
| `/pensar auto` | liga o raciocínio só em conta e dedução, e responde o resto direto |
| `/motor rust` | responde pelo motor próprio; já vem ligado se estiver instalado |
| `/foco java` · `/foco javascript` | prioriza a linguagem escolhida |
| `/foco devops` · `/foco segurança` | orienta as respostas sobre infraestrutura ou segurança defensiva |
| `/foco geral` | identifica os assuntos de cada pedido |
| `/config` | lista todas as opções |

[Ver todos os comandos](docs/guia.md#uso)

## Limites

- Teste o código antes de usar. Na prova, o melhor resultado do Matuta foi 59 de 100.
- Em conta fora de programação, às vezes ele entrega um programa em vez do número. Para essas perguntas existe o `ia`.
- Com o raciocínio ligado, 3 de 80 respostas não saíram, porque o pensamento encheu a janela de contexto.
- O motor em Rust gasta 7% mais energia de GPU por token, e a primeira pergunta com um texto grande pode demorar mais que no Ollama.
- Só foi testado em um Mac M6 com 16 GB de RAM.

[Ver a lista completa](docs/guia.md#limites-conhecidos)

## O estudo por trás

| Página | O que tem |
|---|---|
| [Resultados](docs/resultados.md) | todas as medidas, pergunta a pergunta e tarefa a tarefa |
| [Estudo](docs/estudo.md) | as hipóteses, o método escrito antes de medir e o que deu |
| [Como reproduzir](docs/reproduzir.md) | os comandos para refazer cada medida |
| [Guia](docs/guia.md) | instalação, comandos, como funciona por dentro e limites |
| [Pendências](PENDENCIAS.md) | o que falta fazer e os defeitos conhecidos |

## Testes

```bash
python3 -m unittest discover -s testes/menu
python3 -m unittest testes/programacao/test_comparar.py   # 18 testes das contas
python3 testes/programacao/validar_corretor.py     # 284 conferências do corretor de código
python3 testes/gerais/validar_criterios.py         # 40 critérios das perguntas gerais
```

Os testes de verificação local precisam de Node, Bash e um JDK com `javac`. Os 8 testes do motor em Rust não têm um comando próprio no repositório.

<details>
<summary>O que tem em cada pasta</summary>

```
menu/                menu de programação, o Modelfile do perfil e o atalho do ollama run
bin/ia               chat de terminal com pensamento em português
prototipo/           o motor em Rust e o build.sh
scripts/instalar.py  cria o perfil e instala os comandos
mac/                 ajuste de login que libera a memória em 2 minutos, limita o cache e acelera as repetições
testes/menu/         testes do menu e do comando ia, e a medida da leitura do pedido
testes/cache.py      mede a memória do cache de conversas
testes/velocidade.py mede os tokens por segundo com e sem a aceleração por repetição (a medida está em velocidade.json)
testes/memoria.py    mede a memória de cada modelo carregado (a medida está em memoria.json)
testes/conversas.py  mede conversas no motor em Rust e no Ollama (a medida está em conversas.json)
testes/metal*        medições do motor durante o desenvolvimento
testes/ambiente.py   lê a máquina e a ficha de cada modelo
testes/gerais/       as 40 perguntas, os critérios, as respostas e o resultado
testes/programacao/  tarefas, corretor, respostas e resultado
testes/rodar_tudo.sh refaz as perguntas gerais, a programação da medição anterior e as imagens
docs/                guia, resultados, estudo, como reproduzir e o gerador das imagens
PENDENCIAS.md        o que falta fazer e os defeitos raros que ficaram
```

</details>

O Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.
