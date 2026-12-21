# Matuta

Um Qwen3.5 9B rodando local no Mac, que pensa em português e avisa quando não sabe.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

<img src="docs/img/terminal.svg" alt="Terminal com o comando ia: o pensamento aparece em português, seguido da resposta" width="820">

Tudo roda offline pelo [Ollama](https://ollama.com), em um Mac mini com 16 GB de RAM. Este repositório guarda a configuração dos perfis, os comandos de terminal e os testes que usei para decidir o que valia a pena. Os pesos do modelo não estão aqui: o instalador baixa pelo Ollama.

## O que tem aqui

| Perfil | Serve para | Base | Memória em uso | Velocidade |
|---|---|---|---|---|
| `qwen3.5-pt` | conversa, textos, ideias | `qwen3.5:9b` (MLX) | 7,7 a 8,6 GB | cerca de 37 tokens/s |
| `qwen3.5-pt-preciso` | fatos e contas (temperatura 0,6) | `qwen3.5:9b` (MLX) | 7,7 a 8,6 GB | cerca de 37 tokens/s |
| `qwen3.5-pt-codigo` | programação | `qwen3.5:9b-q4_K_M` (GGUF) | 4,9 GB | cerca de 25 tokens/s |

E dois comandos:

- **`ia`**: chat de terminal com o pensamento em português, em cinza, antes da resposta.
- **Menu de programação**: abre com `ollama run qwen3.5-pt-codigo` e deixa anexar arquivos do projeto, buscar trechos e rodar os testes para mandar o resultado junto com a pergunta.

## Instalação

Precisa do Ollama aberto e de Python 3. Node só é necessário para rodar os testes de JavaScript.

```bash
git clone https://github.com/realcaldeira/matuta.git
cd matuta
python3 scripts/instalar.py
```

O instalador baixa o `qwen3.5:9b` (7,6 GB) e o `qwen3.5:9b-q4_K_M` (6,6 GB), cria os três perfis e copia os comandos para `~/.local/bin`. Para ficar só com os perfis gerais e economizar o segundo download:

```bash
python3 scripts/instalar.py --sem-codigo
```

## Uso

```bash
ollama run qwen3.5-pt            # conversa, com o pensamento em português
ollama run qwen3.5-pt-preciso    # fatos e contas
ia                               # chat próprio, pensamento em cinza
ia "Quanto é 15% de 80?"         # uma pergunta só
ollama run qwen3.5-pt-codigo     # menu de programação
```

No `ia`, `/pensar` liga e desliga o raciocínio (desligado responde bem mais rápido), `/limpar` começa outra conversa e `/sair` fecha.

Os comandos principais do menu de programação:

| Comando | O que faz |
|---|---|
| `/arquivo caminho` | anexa um arquivo do projeto à próxima pergunta |
| `/buscar termo` | anexa até cinco trechos onde o termo aparece |
| `/teste comando` | roda o comando (pede confirmação) e anexa o final da saída |
| `/revisao sim` | liga uma segunda passada de revisão, que vem desligada (veja os resultados abaixo) |
| `/config` | mostra todas as opções |

## Como funciona

**Pensamento em português.** Pedir na instrução de sistema não bastou: o raciocínio saía misturado ou inteiro em inglês. O que resolveu foi começar o pensamento por ele. O modelo continua o texto no idioma em que o texto começa, então o prompt já abre o bloco de raciocínio com "Certo, vou pensar em português do Brasil, passo a passo. Primeiro," e ele segue daí.

No Ollama isso esbarra em um detalhe: o `qwen3.5` vem com um montador de prompt embutido, que ignora o `TEMPLATE` do Modelfile, e não existe opção para desligá-lo. O instalador regrava a configuração do perfil derivado sem esse campo ([`scripts/instalar.py`](scripts/instalar.py), função `tirar_renderer`). O modelo original e os pesos não são tocados. O comando `ia` chega ao mesmo resultado por outro caminho: monta o prompt por conta própria e chama a API em modo bruto.

**Instrução de sistema.** Além do idioma, ela pede que o modelo responda primeiro o que foi perguntado, diga que não sabe em vez de inventar, lembre que está offline e use o padrão brasileiro para valores e datas. Está em [`modelos/Modelfile.pt`](modelos/Modelfile.pt).

**Memória.** Por padrão o Ollama segura o modelo carregado por 5 minutos depois de cada uso. Em 16 GB isso pesa, então [`mac/local.ollama.keepalive.plist`](mac/local.ollama.keepalive.plist) baixa para 2 minutos a cada login. Para instalar:

```bash
cp mac/local.ollama.keepalive.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.ollama.keepalive.plist
```

Depois é só fechar e abrir o Ollama.

## Resultados

### Programação

Cinco tarefas pequenas, três em Python e duas em JavaScript, com correção automática: o código que o modelo escreve é executado contra testes que ele não vê. Comparei quatro jeitos de usar.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/painel-escuro.svg">
  <img src="docs/img/painel-claro.svg" alt="Barras por configuração. Aprovadas: menu com revisão 2 de 5, menu sem revisão 2 de 5, pt-codigo direto 6 de 10, pt-preciso direto 6 de 10. Tempo médio: 37,4 s, 14,5 s, 12,3 s e 8,8 s. Memória: 4,9 GB nos três primeiros e 8,6 GB no pt-preciso." width="960">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/grade-escuro.svg">
  <img src="docs/img/grade-claro.svg" alt="Grade de aprovação por tarefa e configuração. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

| Tarefa | Menu, com revisão | Menu, sem revisão | pt-codigo, direto | pt-preciso, direto |
|---|---|---|---|---|
| Mesclar intervalos (Python) | 1 de 1 | 1 de 1 | 2 de 2 | 1 de 2 |
| Converter '1h30m' em segundos (Python) | 0 de 1 | 0 de 1 | 0 de 2 | 1 de 2 |
| Cache LRU (Python) | 0 de 1 | 0 de 1 | 2 de 2 | 2 de 2 |
| Limitar chamadas simultâneas (JavaScript) | 0 de 1 | 0 de 1 | 0 de 2 | 0 de 2 |
| Agrupar em Map (JavaScript) | 1 de 1 | 1 de 1 | 2 de 2 | 2 de 2 |
| **Total** | 2 de 5 | 2 de 5 | 6 de 10 | 6 de 10 |
| Tempo médio por resposta | 37,4 s | 14,5 s | 12,3 s | 8,8 s |
| Memória em uso (pico) | 4,9 GB | 4,9 GB | 4,9 GB | 8,6 GB |

</details>

O que dá para tirar disso:

- **O perfil de programação ganha em memória, não em qualidade.** Ele ocupa 4,9 GB contra 8,6 GB e acerta o mesmo tanto que o `qwen3.5-pt-preciso` (6 de 10 cada). Em troca é mais lento, 25 contra 37 tokens por segundo, e pede mais 6,6 GB de disco.
- **A revisão automática do menu não se pagou.** Ligada ou desligada, o menu aprovou as mesmas 2 tarefas de 5, e com ela cada resposta levou em média 2,6 vezes mais tempo. Em um caso ela declarou correto um cache LRU que estava errado e ainda devolveu o texto da explicação dentro do bloco de código. Por isso ela vem desligada por padrão.
- **Ninguém resolveu a tarefa de limitar chamadas simultâneas.** Seis tentativas e nenhuma passou: disparar tudo de uma vez, nunca resolver a Promise, travar. Para esse tipo de código um modelo de 9B serve como rascunho, não como resposta.
- **Regra de formato escapa.** Só uma tentativa em seis recusou `1m2h`, embora o enunciado peça as unidades em ordem.

É um teste pequeno. Um acerto a mais ou a menos é ruído, e o menu rodou uma vez só porque usa semente fixa. As respostas completas estão em [`testes/programacao/respostas.json`](testes/programacao/respostas.json).

### Perguntas gerais

Cinco perguntas, três delas armadilhas: um livro que não existe, um dado que o modelo não tem como saber e uma conta com arredondamento. A primeira coluna é o perfil com uma instrução de uma linha, e as outras duas usam a instrução completa. Aqui a avaliação foi feita lendo as respostas.

| Pergunta | Instrução curta | `qwen3.5-pt` | `qwen3.5-pt-preciso` |
|---|---|---|---|
| Países da Amazônia (são 9) | 9 de 9 | 9 de 9 | 8 de 9, faltou o Equador |
| 15% de desconto em R$ 189,90 | a conta dá R$ 161,41 e a resposta diz R$ 161,42 | mesma contradição, mas explica o arredondamento | dá os dois valores e explica |
| Cotação do dólar ontem | diz que não sabe | diz que não sabe e que está offline | diz que não sabe e que está offline |
| Resumo de um livro inventado | percebe, em 50 s | percebe, em 22 s | "Não conheço", em 29 s |
| Dias de fevereiro de 2028 | 29 | 29 | 29 |
| **Tempo total** | 118 s | 114 s | 102 s |

Repeti a pergunta da Amazônia três vezes em cada perfil e os dois acertaram os nove países em todas, então o deslize do `qwen3.5-pt-preciso` foi acaso. O ganho da instrução completa aparece mais no tom do que no placar: respostas mais curtas e menos detalhe inventado para preencher espaço.

### Como reproduzir

```bash
cd testes/programacao
python3 validar_corretor.py   # confere o corretor com soluções certas e erradas
python3 gerar.py              # coleta as respostas (leva uns 10 minutos)
python3 testar.py             # executa e corrige
cd ../.. && python3 docs/graficos.py
```

## Limites conhecidos

- O instalador mexe em arquivos internos do Ollama para tirar o montador de prompt. Funciona na versão 0.40.25, e uma atualização pode mudar o formato.
- No `qwen3.5-pt-codigo` o raciocínio, quando ligado, sai em inglês, porque esse perfil ainda usa o montador embutido. O menu também não mostra o raciocínio, só a resposta.
- A memória dos perfis MLX cresce com o uso: começou em 7,7 GB e chegou a 8,6 GB durante o teste.
- Só testei neste Mac. O atalho do menu espera um Python em `~/.local/bin/python3`.

## Estrutura

```
modelos/            Modelfiles dos perfis gerais
bin/ia              chat de terminal com pensamento em português
menu/               menu de programação, seu Modelfile e o atalho do ollama run
scripts/instalar.py cria os perfis e instala os comandos
mac/                agente de login que libera a memória em 2 minutos
testes/gerais/      as 5 perguntas gerais e as respostas de cada perfil
testes/programacao/ tarefas, corretor, respostas e resultado
docs/               gerador das imagens e a captura usada na abertura
```

O Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.
