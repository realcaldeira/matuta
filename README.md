<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/capa-escuro.svg">
  <img src="docs/img/capa-claro.svg" alt="Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco" width="100%">
</picture>

# Assistente de programação que pensa em português

O Matuta roda inteiro no seu Mac, sem internet. É o Qwen3.5 de 9B no [Ollama](https://ollama.com), com uma instrução curta de programação, o raciocínio em português e um menu de terminal que pode testar o código antes de entregar.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

## O Matuta em um Mac de 16 GB

Numa prova de 16 pedidos, a versão atual acertou **14**, contra **11** da anterior, no mesmo tempo e com a mesma memória.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/verificados-escuro.svg">
  <img src="docs/img/verificados-claro.svg" alt="Dezesseis pedidos, antes e depois. A versão anterior acertou 11 em 39,1 segundos e a atual, 14 em 38,8 segundos. A atual ainda erra a média inteira em Java e uma conta de desconto." width="100%">
</picture>

Certo aqui é conteúdo **e** formato, e o código em Java e JavaScript foi executado contra casos de teste.

- **De onde vêm os três acertos a mais.** Em dois pedidos em Java o código já estava certo, mas vinha com explicação depois do bloco, e agora sai só o bloco. O terceiro é um comando `kubectl` que o menu monta sozinho, sem chamar o modelo. Esse atalho só vale para acompanhar um rollout quando você pede apenas o comando: é uma regra estreita, e o modelo não ficou mais esperto.
- **O que continua errado.** Na média inteira em Java o menu avisa que há um problema no código, e com três exemplos em `/exemplos` o modelo também não acertou em três tentativas. Na conta de desconto ele respondeu 218,4 no lugar de 224,4, sem aviso.
- **O que a prova não mostra.** Os 12 primeiros pedidos foram escritos junto com as regras do menu, e as instruções por área trazem dicas próximas de alguns deles. Os 4 últimos ficaram de fora dessas regras: neles foram 2 acertos antes e 3 depois. É uma amostra pequena, que não mede precisão geral nem consumo de energia.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/memoria-escuro.svg">
  <img src="docs/img/memoria-claro.svg" alt="Antes: 11 de 16 acertos, 39,1 segundos e 6,35 GB. Depois no modo econômico: 14 de 16, 38,8 segundos e 6,35 GB. Depois no modo automático: 14 de 16, 27,8 segundos e 6,99 GB." width="100%">
</picture>

No Mac de 16 GB, `/memoria economica` dispensa o modelo auxiliar e limita o contexto a 4.096 tokens. `/memoria auto`, o padrão, usa o auxiliar: nesta prova foi 11 s mais rápido e ocupou 0,64 GB a mais. Digite `/salvar` para lembrar a escolha.

São medianas de três rodadas no mesmo Mac, com o motor já aberto e sem histórico entre os pedidos. As respostas foram iguais nas três. As perguntas, as respostas e os tempos estão em [testes/verificados.json](testes/verificados.json), e [testes/verified.py](testes/verified.py) refaz a medição.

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

### Cascade-3, da NVIDIA

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/cascade-escuro.svg">
  <img src="docs/img/cascade-claro.svg" alt="Oito pedidos, uma rodada. Matuta, 6 de 8 em 20,8 segundos; Matuta com uma instrução a mais, 7 de 8 em 14,0; Cascade-3, 4 de 8 em 12,5; Cascade-3 com as instruções do Matuta, 5 de 8 em 10,1." width="100%">
</picture>

O [Nemotron-Labs Cascade-3](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B) rodou neste Mac em uma conversão comunitária muito comprimida (MLX, 1,75 bit). Ele respondeu mais rápido e errou mais: dividiu por zero, trocou a chave `NaN` e mudou o nome de um campo do JSON. Com as instruções do Matuta junto, num pedido de só acompanhar uma implantação, sugeriu reiniciá-la. O resultado não vale para o modelo original, que não cabe em 16 GB.

Ele não substituiu o Qwen. Ficaram três ideias: pedir que o modelo confira os requisitos antes de responder, testar o que o código faz (agora também em Java) e separar exemplos conferidos para um treino futuro, com [scripts/verified_examples.py](scripts/verified_examples.py). Nenhum treino foi feito.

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
| `/exemplos` | executa o código contra os exemplos que você escrever. Em Java, `Classe.metodo(1, 2) -> 3` em método `static` |
| `/casos sim` | o modelo sugere os testes e você confirma |
| `/pensar sim` | liga o raciocínio, que aparece antes da resposta |
| `/pensar auto` | liga o raciocínio só em conta e dedução, e responde o resto direto |
| `/motor rust` | responde pelo motor próprio; já vem ligado se estiver instalado |
| `/memoria economica` | deixa o auxiliar de fora para sobrar memória |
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
- Código Java só é executado em método `static` com argumentos `int` e resultado `int`, `boolean` ou `ArithmeticException`, e precisa de um JDK.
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
python3 testes/verified.py                         # a prova de 16 pedidos, antes e depois; usa o modelo
python3 testes/imagens.py                          # redesenha as imagens dessa prova
```

Os testes de verificação local precisam de Node, Bash e um JDK com `javac`. Os 8 testes do motor em Rust não têm um comando próprio no repositório.

<details>
<summary>O que tem em cada pasta</summary>

```
menu/                menu de programação, o Modelfile do perfil e o atalho do ollama run
bin/ia               chat de terminal com pensamento em português
prototipo/           o motor em Rust e o build.sh
scripts/instalar.py  cria o perfil e instala os comandos
scripts/verified_examples.py  separa os exemplos certos de um conjunto, para um treino futuro
mac/                 ajuste de login que libera a memória em 2 minutos, limita o cache e acelera as repetições
testes/menu/         testes do menu e do comando ia, e a medida da leitura do pedido
testes/verified.py   a prova de 16 pedidos com execução do código (a medida está em verificados.json)
testes/imagens.py    desenha as imagens dessa prova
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
