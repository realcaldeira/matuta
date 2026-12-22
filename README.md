<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/capa-escuro.svg">
  <img src="docs/img/capa-claro.svg" alt="Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco" width="100%">
</picture>

# Assistente de programação que pensa em português

O Matuta roda inteiro no seu Mac, sem internet. É o Qwen3.5 de 9B no [Ollama](https://ollama.com), com uma instrução curta de programação, o raciocínio em português e um menu de terminal que pode testar o código antes de entregar.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

## Como ele pensa

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pensamento-escuro.svg">
  <img src="docs/img/pensamento-claro.svg" alt="O começo do raciocínio dos três modelos para a pergunta 'Quantos minutos há em 2,5 horas?'. O Matuta raciocina em português, e o Qwen e o Ornith, em inglês. Nas 40 perguntas da medição, o raciocínio saiu em português em 40 de 40 no Matuta, 0 de 40 no Qwen e 8 de 37 no Ornith." width="100%">
</picture>

O trecho em amarelo já vai escrito no prompt. O modelo continua no idioma em que o texto começa, e o resto sai em português.

## Como ele se compara

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/resultados-escuro.svg">
  <img src="docs/img/resultados-claro.svg" alt="Código certo em 100 pedidos: Matuta 53, Qwen 45, Ornith não fez a prova. Tamanho da resposta em tokens: Matuta 265, Qwen 949, Ornith não fez a prova. Perguntas gerais certas, de 40: Matuta 36, Qwen 36, Ornith 39. Tempo de resposta: Matuta 16,6 s, Qwen 38,0 s, Ornith 12,6 s." width="100%">
</picture>

O Qwen é a base do Matuta (`qwen3.5:9b-q4_K_M`). O Ornith é um modelo de fora, voltado a programação (`ornith-1.5:9b`). Os três rodaram no mesmo Mac.

- **O que está claro:** para o mesmo pedido de código, o Matuta escreve bem menos que o Qwen. Foi assim nas 20 tarefas da prova.
- **O que não está:** se ele programa melhor. Os 8 pontos a mais que o Qwen podem ser acaso.
- **O que falta:** o Ornith saiu deste Mac antes da prova nova de código. Na medição anterior, com o Matuta de antes dos ajustes, os três empataram: Ornith 31 de 60, Matuta 29 e Qwen 28.

[Ver todos os resultados](docs/resultados.md)

## Como funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pilha-escuro.svg">
  <img src="docs/img/pilha-claro.svg" alt="Um jabuti carrega três camadas. Feitas neste projeto: o menu de terminal, que anexa arquivos, roda testes e executa o código, e o perfil qwen3.5-pt-codigo, com instrução curta e pensamento que já começa em português. Igual ao original: os pesos do Qwen3.5 9B, sem treino novo. Tudo no seu Mac, pelo Ollama, sem internet." width="100%">
</picture>

Com `/casos sim`, o código passa por testes antes de chegar a você:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/casos-escuro.svg">
  <img src="docs/img/casos-claro.svg" alt="Você confirma os testes que o modelo sugeriu, o modelo escreve o código e o menu executa, se você autorizar. Se passa, a resposta sai. Se falha, o erro volta para o modelo, até 3 tentativas." width="100%">
</picture>

Quem confirma é você porque um em cada sete testes sugeridos vem errado. Na prova, o acerto foi de 53 para 59 de 100. É o melhor caso, porque ali ninguém confirmou teste errado, e a diferença ainda pode ser acaso.

## Instalar

Precisa do Ollama aberto e de Python 3. O instalador baixa os pesos (6,6 GB), e em uso o modelo ocupa uns 6,4 GB de memória.

```bash
git clone https://github.com/realcaldeira/matuta.git
cd matuta
python3 scripts/instalar.py
```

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
| `/config` | lista todas as opções |

[Ver todos os comandos](docs/guia.md#uso)

## Limites

- Teste o código antes de usar. Na prova, o melhor resultado foi 59 de 100.
- Em conta fora de programação, às vezes ele entrega um programa em vez do número. Para essas perguntas existe o `ia`.
- Com o raciocínio ligado, 3 de 80 respostas não saíram, porque o pensamento encheu a janela de contexto.
- Só foi testado em um Mac M6 com 16 GB de RAM.

[Ver a lista completa](docs/guia.md#limites-conhecidos)

## O estudo por trás

| Página | O que tem |
|---|---|
| [Resultados](docs/resultados.md) | todas as medidas, pergunta a pergunta e tarefa a tarefa |
| [Estudo](docs/estudo.md) | as hipóteses, o método escrito antes de medir e o que deu |
| [Como reproduzir](docs/reproduzir.md) | os comandos para refazer cada medida |
| [Guia](docs/guia.md) | instalação, comandos, como funciona por dentro e limites |
| [Pendências](PENDENCIAS.md) | o que falta fazer |

<details>
<summary>O que tem em cada pasta</summary>

```
menu/                menu de programação, o Modelfile do perfil e o atalho do ollama run
bin/ia               chat de terminal com pensamento em português
scripts/instalar.py  cria o perfil e instala os comandos
mac/                 ajuste de login que libera a memória em 2 minutos, limita o cache e acelera as repetições
testes/menu/         testes do menu e do comando ia, e a medida da leitura do pedido
testes/cache.py      mede a memória do cache de conversas
testes/velocidade.py mede os tokens por segundo com e sem a aceleração por repetição (a medida está em velocidade.json)
testes/memoria.py    mede a memória de cada modelo carregado (a medida está em memoria.json)
testes/ambiente.py   lê a máquina e a ficha de cada modelo
testes/gerais/       as 40 perguntas, os critérios, as respostas e o resultado
testes/programacao/  tarefas, corretor, respostas e resultado
testes/rodar_tudo.sh refaz as perguntas gerais, a programação da medição anterior e as imagens
docs/                guia, resultados, estudo, como reproduzir e o gerador das imagens
PENDENCIAS.md        o que falta fazer e os defeitos raros que ficaram
```

</details>

O Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.
