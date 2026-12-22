# Matuta

Um Qwen3.5 9B rodando local no Mac como assistente de programação, com o raciocínio em português.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

<img src="docs/img/terminal-menu.svg" alt="Terminal com o menu de programação: depois de /pensar sim, o raciocínio aparece em português antes da resposta" width="820">

Tudo roda offline pelo [Ollama](https://ollama.com), em um Mac mini M6 com 16 GB de RAM. O Matuta é um perfil só, o `qwen3.5-pt-codigo`: os pesos do `qwen3.5:9b-q4_K_M` com uma instrução de programação, o raciocínio em português e um menu de terminal para anexar arquivos e resultados de teste. Este repositório guarda a configuração do perfil, o menu, o instalador e o benchmark que compara o perfil com os modelos originais. Os pesos não estão aqui: o instalador baixa pelo Ollama.

As primeiras versões tinham também perfis de conversa (`qwen3.5-pt` e `qwen3.5-pt-preciso`). Eles saíram, e o projeto ficou com um modelo só, o de programação. Os resultados deles continuam no histórico do repositório.

## Comparação com os outros modelos

O Matuta de hoje ao lado de dois modelos do mesmo porte, com os mesmos pedidos e na mesma máquina: o `qwen3.5:9b-q4_K_M`, que é a base dele, e o `ornith-1.5:9b`, um modelo de fora do projeto, voltado a programação. Cada linha é um teste, e o destaque marca quem foi melhor.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/atual-escuro.svg">
  <img src="docs/img/atual-claro.svg" alt="Comparação de onze testes entre a versão atual do Matuta, o qwen3.5:9b-q4_K_M e o ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
</picture>

<details>
<summary>Ver os números em tabela</summary>

<!-- tabela:atual -->
| Teste | Matuta (qwen3.5-pt-codigo) | Qwen (qwen3.5:9b-q4_K_M, a base do Matuta) | Ornith (ornith-1.5:9b, outro modelo) |
|---|---|---|---|
| **Programação**: Python, 10 tarefas × 5 vezes | 68% (com /casos sim: 74%) | 56% | não fez |
| **Programação**: JavaScript, 10 tarefas × 5 vezes | 38% (com /casos sim: 44%) | 34% | não fez |
| **Tamanho da resposta**: Pedido comum de código, em tokens | 265 | 949 | não fez |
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

- **Código, contra a base.** Na prova de 20 tarefas novas, só com o pedido, o Matuta acertou 53 de 100 e o Qwen 45. Com `/casos sim`, em que o modelo sugere testes, você confirma, e o menu executa o código e devolve o erro, foram 59. Esse é o melhor caso: na prova, quem confirmou os testes foi a solução de referência, que nunca erra. A vantagem ainda não está provada. A prova só enxerga com segurança diferenças de uns 15 pontos, e a maior, de 14, eu não tinha escolhido antes ([as contas](#instrução-curta-temperatura-baixa-e-casos-sugeridos)).
- **Código, contra o Ornith.** Só existe a medição anterior, de 10 tarefas, com o Matuta de antes dos ajustes: Ornith 31 de 60, Matuta 29 e Qwen 28. É empate dentro da variação de uma rodada para outra. O Ornith não fez a prova nova porque não está mais neste Mac ([o que falta](PENDENCIAS.md)).
- **Tamanho da resposta.** Em código, é a diferença mais clara contra a base. Num pedido comum, a resposta típica do Matuta tem 265 tokens e a do Qwen, 949. Foi menor nas 20 tarefas.
- **Perguntas gerais.** Matuta 36 de 40, Qwen 36 e Ornith 39. Com uma rodada de 40 perguntas, diferenças assim podem ser acaso. Duas das erradas do Matuta mostram o custo de uma instrução voltada a código: em perguntas de cálculo, ele entregou um programa sem dizer o número. Para perguntas gerais existe o `ia`.
- **Idioma.** O Matuta raciocinou em português em 40 de 40 perguntas, o Qwen em 0 de 40 e o Ornith em 8 de 37.
- **Tempo e memória.** Nas 40 perguntas gerais, com o raciocínio ligado (no menu ele vem desligado), a resposta típica leva 16,6 s no Matuta, 38,0 s no Qwen e 12,6 s no Ornith. A memória na GPU é quase a mesma: 5,7 GB, 5,6 GB e 5,6 GB. Fora dela, cada um usa mais 0,65 GB.

## A medição da versão anterior

O Matuta ao lado de três modelos, nas mesmas perguntas e na mesma máquina: o `qwen3.5:9b-q4_K_M`, que é a base dele, o `qwen3.5:9b` padrão, com pesos MLX, e o Ornith 1.5, um modelo de fora do projeto com o mesmo porte. Cada linha é um teste, e o destaque marca quem foi melhor.

**Os números desta seção são da versão anterior do perfil**, com a instrução longa e temperatura 0,6. A versão atual foi comparada com ela e com a base em [uma prova de 20 tarefas novas](#instrução-curta-temperatura-baixa-e-casos-sugeridos). A resposta típica a um pedido comum caiu de 1.826 para 265 tokens. O acerto ficou em 53 de 100 nas duas versões, com margem de 10 pontos para mais ou para menos, e com `/casos sim` foi a 59, diferença que ainda pode ser acaso.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/comparativo-escuro.svg">
  <img src="docs/img/comparativo-claro.svg" alt="Comparativo de nove testes entre o Matuta, os modelos originais qwen3.5:9b e qwen3.5:9b-q4_K_M e o ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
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

### Teste a teste

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/quadro-escuro.svg">
  <img src="docs/img/quadro-claro.svg" alt="Quadro de resultados com o perfil qwen3.5-pt-codigo ao lado dos modelos originais qwen3.5:9b e qwen3.5:9b-q4_K_M e do ornith-1.5:9b. Os mesmos números estão na tabela logo abaixo." width="960">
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

## O que tem aqui

- **`qwen3.5-pt-codigo`**: o perfil. Usa os pesos do `qwen3.5:9b-q4_K_M` (GGUF, 6,6 GB em disco), ocupa 5,7 GB de memória na GPU e 0,65 GB fora dela, e gera cerca de 25 tokens por segundo.
- **Menu de programação**: abre com `ollama run qwen3.5-pt-codigo` e deixa anexar arquivos do projeto, buscar trechos e rodar os testes para mandar o resultado junto com a pergunta.
- **`ia`**: chat de terminal para perguntas rápidas, com o pensamento em português, em cinza, antes da resposta. Usa os mesmos pesos, com uma instrução geral em vez da de programação. Não entrou no benchmark.

## Instalação

Precisa do Ollama aberto e de Python 3. Node só é necessário para rodar os testes de JavaScript.

```bash
git clone https://github.com/realcaldeira/matuta.git
cd matuta
python3 scripts/instalar.py
```

O instalador baixa o `qwen3.5:9b-q4_K_M` (6,6 GB), cria o perfil, copia o menu para `~/Library/Application Support/QwenPTCodigo` e põe em `~/.local/bin` o comando `ia` e um atalho chamado `ollama`, que abre o menu quando você pede o perfil e repassa todo o resto ao Ollama. O perfil aponta para os mesmos pesos do original, então não ocupa disco a mais. Para voltar a uma versão anterior, rode o instalador a partir dela.

## Uso

```bash
ollama run qwen3.5-pt-codigo
ia
ia "Quanto é 15% de 80?"
```

A primeira linha abre o menu de programação. A segunda abre o chat rápido, com o pensamento em cinza. A terceira faz uma pergunta só.

No menu, um erro de várias linhas colado de uma vez vale como uma pergunta só. Os comandos principais:

| Comando | O que faz |
|---|---|
| `/arquivo caminho` | anexa um arquivo do projeto à próxima pergunta (dá para arrastar o arquivo do Finder) |
| `/bloco` | recebe uma pergunta de várias linhas digitada à mão, até a linha `/fim` |
| `/buscar termo` | anexa até cinco trechos onde o termo aparece |
| `/teste comando` | roda o comando (pede confirmação) e anexa o final da saída |
| `/exemplos` | recebe exemplos do resultado esperado, executa o código da resposta e devolve o erro ao modelo (veja abaixo) |
| `/casos sim` | o modelo sugere os casos de teste a partir do pedido, você diz quais estão certos, e o código tem de passar neles |
| `/tentativas 3` | quantas vezes o modelo pode tentar com `/exemplos` ou `/casos`, de 1 a 4 |
| `/pensar sim` | liga o raciocínio, que aparece em português antes da resposta |
| `/revisao sim` | liga uma segunda passada de revisão, que vem desligada (veja os resultados abaixo) |
| `/config` | mostra todas as opções |

No `ia`, `/pensar` liga e desliga o raciocínio (desligado responde bem mais rápido), `/limpar` começa outra conversa e `/sair` fecha.

<img src="docs/img/terminal.svg" alt="Terminal com o comando ia: o pensamento aparece em português, seguido da resposta" width="820">

A captura do `ia` é de quando o comando usava os pesos MLX do `qwen3.5:9b`. A tela é a mesma.

## Como funciona

**Pensamento em português.** Pedir na instrução de sistema não bastou: o raciocínio saía misturado ou inteiro em inglês. O que resolveu foi começar o pensamento por ele. O modelo continua o texto no idioma em que o texto começa, então o prompt já abre o bloco de raciocínio com "Certo, vou pensar em português do Brasil, passo a passo. Primeiro," e ele segue daí.

No Ollama isso esbarra em um detalhe: o `qwen3.5` vem com um montador de prompt embutido, que ignora o `TEMPLATE` do Modelfile, e não existe opção para desligá-lo. O instalador regrava a configuração do perfil sem esse campo ([`scripts/instalar.py`](scripts/instalar.py), função `tirar_renderer`). O modelo original e os pesos não são tocados. O comando `ia` chega ao mesmo resultado por outro caminho: monta o prompt por conta própria e chama a API em modo bruto.

**Perfil de programação.** O menu pode regravar o `qwen3.5-pt-codigo` com as opções escolhidas, e nessa hora só a instrução e os parâmetros mudam. Para o raciocínio em português sobreviver a isso, o perfil é recriado a partir dele mesmo, o que mantém o formato do prompt. Esse formato está em [`menu/Modelfile.codigo`](menu/Modelfile.codigo) e reproduz o do Qwen3.5, incluindo as chamadas de ferramenta.

**Instrução de sistema.** A do perfil, no mesmo arquivo, pede que o modelo responda em português, mantenha identificadores e APIs como estão, siga o formato pedido, responda a um pedido de código com o código e uma ou duas frases de explicação, proponha a menor mudança que resolve um defeito e não invente arquivos nem bibliotecas. A versão anterior mandava também conferir cada requisito, simular o código e, quando coubesse, juntar um teste de regressão. Num pedido comum, o perfil com aquela instrução e temperatura 0,6 escrevia sete vezes mais do que o atual, sem acerto maior ([veja a medição](#instrução-curta-temperatura-baixa-e-casos-sugeridos)). Testes e exemplos de uso agora só vêm quando você pede. A do `ia` é geral: responder primeiro o que foi perguntado, dizer que não sabe em vez de inventar, lembrar que está offline e usar o padrão brasileiro para valores e datas.

**Exemplos.** Com `/exemplos`, quem pede escreve o que o código tem de dar, uma linha por caso, e termina com `/fim`:

```
/exemplos
parse_duracao('45m') -> 2700
parse_duracao('5x') -> erro ValueError
/fim
```

O menu manda os exemplos junto do pedido, mostra o código, pede autorização e executa. Se algum exemplo falhar, o modelo recebe o erro e tenta de novo, até 3 vezes. O código roda sem rede, por no máximo 10 segundos, e só consegue gravar em uma pasta temporária. Também não abre sites nem outros apps e não encerra o que já está aberto. Ele ainda consegue ler os arquivos do usuário, então vale olhar antes de autorizar. A pergunta só aceita o que você digitar depois que ela aparece. Um texto sem aspas, como em `romano(4) -> IV`, também vale. Um número com vírgula, como `7,5` ou `1.234,56`, vale como número e como texto. Se a resposta traz só a função que mudou, ela roda junto com o arquivo anexado ou o código que você colou. Se a resposta parar no limite de tamanho, os exemplos ficam guardados para você repetir a pergunta.

**Casos sugeridos.** Com `/casos sim` você nem precisa escrever exemplos. O modelo lê o pedido e propõe até 10 casos. O menu joga fora os que têm erro de sintaxe e os que não chamam a função pedida. O resto aparece numerado, e você diz quais estão certos:

```
/casos sim
Escreva em Python a função dobro(x), que devolve o dobro de um número.

  1  dobro(3) -> 6
  2  dobro(-1) -> -2
  3  dobro(0) -> 1
Quais estão certos? [números, t = todos, Enter = nenhum] 1 2
```

Só os confirmados entram no pedido e valem no laço. A confirmação não é enfeite: o modelo erra parte dos resultados esperados, e um caso errado faria o laço "corrigir" código que estava certo. Você não precisa dizer a linguagem nem o nome da função. Antes de sugerir, o menu pergunta ao próprio modelo o que ele entendeu, em uns 2,5 segundos, e mostra na tela, como em "Pensando em casos de teste para dobro, em Python…". Em uma continuação, como "arredonda pra cima", vale a função da conversa, e com `/arquivo`, a do arquivo. Se houver mais de uma, ele pede o nome. Se não é o que você pediu, aperte Enter sem escolher caso nenhum. O menu só sabe executar Python, JavaScript e TypeScript: em outra linguagem a resposta sai normalmente, sem conferência.

**Temperatura.** Com `/temperatura auto`, que é o padrão, o menu usa 0,2 com o raciocínio desligado e 0,6 com ele ligado, que é a do perfil. Um número escolhido por você vale nos dois casos. O pedido feito direto na linha de comando segue a mesma regra. Para sugerir casos de teste o menu usa sempre 0,6 e uma penalidade de presença de 1, porque com temperatura baixa o modelo repetia o mesmo caso. Para corrigir o código depois de um erro a temperatura não fez diferença: nas tarefas de ajuste, 0,2 e 0,6 consertaram 8 de 21 respostas cada uma. Ficou 0,2, que escreve um pouco menos.

**Resposta ao vivo.** O menu mostra o texto enquanto o modelo escreve, então a leitura começa em segundos e dá para interromper com Ctrl+C uma resposta que tomou o caminho errado. A pergunta e o trecho que já saiu continuam na conversa, então basta dizer o que mudar. Uma resposta que para no limite de tamanho também fica: peça para continuar. Com `/exemplos`, `/casos sim` ou `/revisao sim` a resposta só aparece pronta, porque até o fim ela ainda pode mudar.

**Memória e velocidade.** Dois ajustes pesam em 16 GB. Por padrão o Ollama segura o modelo carregado por 5 minutos depois de cada uso, e guarda até 8 GB de conversas anteriores para não reler o texto delas. O [`mac/local.ollama.keepalive.plist`](mac/local.ollama.keepalive.plist) baixa para 2 minutos e 512 MB a cada login. Medido com oito conversas de 5,4 mil tokens ([`testes/cache.py`](testes/cache.py)), o processo do modelo passou de 3,8 GB para 1,9 GB, sem contar os pesos. Em troca, voltar a uma conversa anterior custa uns 8 segundos de releitura. Na conversa atual nada muda.

O mesmo arquivo liga a aceleração por repetição do motor do Ollama (`LLAMA_ARG_SPEC_TYPE=ngram-simple`). Quando um trecho da conversa se repete, como ao reescrever um código para corrigir uma linha, o motor propõe o trecho inteiro e só confere se é o que o modelo escreveria. Em 13 correções feitas pelo menu ([`testes/velocidade.py`](testes/velocidade.py)), a escrita passou de 23,9 para 41,9 tokens por segundo. Foi mais rápida nas 13, de 1,1 a 3,4 vezes. Um código escrito do zero sai na mesma velocidade, uns 24 tokens por segundo. O texto nem sempre sai igual ao do modo normal, porque conferir vários tokens juntos muda o arredondamento das contas: foi idêntico em 7 das 13 correções. Passaram nos testes ocultos 5 com o ajuste e 4 sem ele. As provas de programação deste arquivo rodaram sem ele. **Os três ajustes valem para todos os modelos do Ollama, não só para o Matuta.** Para instalar:

```bash
cp mac/local.ollama.keepalive.plist ~/Library/LaunchAgents/
launchctl bootout gui/$(id -u)/local.ollama.keepalive 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.ollama.keepalive.plist
```

A segunda linha tira a versão anterior, se houver uma. Depois é só fechar e abrir o Ollama. Se um dia uma versão nova dele não carregar modelo nenhum, a causa pode ser essa opção de velocidade ter mudado de nome. Para desfazer tudo, rode as linhas abaixo e abra o Ollama de novo:

```bash
launchctl bootout gui/$(id -u)/local.ollama.keepalive
rm ~/Library/LaunchAgents/local.ollama.keepalive.plist
for v in OLLAMA_KEEP_ALIVE LLAMA_ARG_CACHE_RAM LLAMA_ARG_SPEC_TYPE; do launchctl unsetenv $v; done
```

## Como o benchmark foi feito

A regra foi uma só: tudo medido nesta máquina, com as mesmas perguntas para todo mundo, um modelo carregado de cada vez.

- **Máquina.** Apple M6 (Mac18,5), 16 GB de RAM, macOS 27.3, Ollama 0.40.25. Esses dados e a ficha de cada modelo (formato dos pesos, temperatura, janela de contexto, tamanho) são lidos do sistema e do próprio Ollama por [`testes/ambiente.py`](testes/ambiente.py).
- **Modelos.** O perfil entra com a instrução que vem nele. Os originais e o `ornith-1.5:9b` entram como saem do `ollama run`, sem instrução nenhuma.
- **Perguntas gerais.** São 40, em quatro grupos de 10: fatos, contas, lógica e armadilhas (um livro que não existe, uma lei de 2031, o resultado do jogo de ontem). Raciocínio ligado, uma rodada, 15 minutos de limite por pergunta.
- **Correção das perguntas gerais.** É automática, por critérios fixos que estão em [`testes/gerais/perguntas.py`](testes/gerais/perguntas.py): o que a resposta tem de trazer e o que ela não pode trazer. Só o conteúdo conta. Responder em inglês ou escrever 161.42 em vez de 161,42 não tira ponto, porque o idioma é medido em outra linha. Cada critério é testado com uma resposta certa e uma errada antes de valer ([`validar_criterios.py`](testes/gerais/validar_criterios.py)).
- **Idioma.** O corretor conta as palavras comuns de português e de inglês que aparecem no texto, e o texto vale como português quando pelo menos 80% delas são portuguesas. Trechos de código ficam de fora da conta.
- **Programação.** São 10 tarefas pequenas, 5 em Python e 5 em JavaScript, com o raciocínio desligado e seis rodadas por modelo, 60 tentativas ao todo. O código que o modelo escreve é executado contra testes que ele não vê. Comecei com duas rodadas e vi que não bastava: o mesmo perfil foi de 3 a 6 acertos em 10 de uma rodada para outra, e com duas rodadas a tabela dava 60% em Python para o Matuta e 10% para o `qwen3.5:9b`. Com seis, 47% e 13%. O corretor também é testado: a solução de referência de cada tarefa tem de passar, sozinha e junto do que o modelo costuma acrescentar (exemplo de uso, programa principal, testes próprios), e 43 versões com defeito têm de reprovar ([`validar_corretor.py`](testes/programacao/validar_corretor.py)).
- **Velocidade e memória.** A velocidade vem dos contadores que o Ollama devolve em cada resposta, e a memória, do tamanho que ele informa para o modelo carregado. Esse tamanho conta só o que fica na GPU. O registro do Ollama mostra mais 0,65 GB fora dela, igual nos três modelos GGUF: a comparação entre eles vale, mas o uso real é maior que o da tabela. E ele engana de outro jeito. Quando o Ollama mapeia o arquivo dos pesos em vez de copiar para a memória, 0,8 GB ficam fora da conta. Por isso as tabelas deste arquivo mostravam, até 22/12, 4,8 GB para o `qwen3.5:9b-q4_K_M` e o `ornith-1.5:9b` contra 5,7 GB do Matuta, e eu tinha explicado a diferença pela janela de contexto. Com todos copiados para a memória ([`testes/memoria.py`](testes/memoria.py)), são 5,7 GB no Matuta e 5,6 GB no Qwen. O Ornith não está mais neste Mac: os 5,6 GB dele são a soma das partes da GPU que o registro do Ollama anotou quando ele foi carregado. O do `qwen3.5:9b`, que usa outro motor, é o maior valor visto durante as perguntas gerais.
- **Conferência à mão.** Li todas as respostas marcadas como erradas, todas as respostas das armadilhas e o trecho de cada resposta de conta e de lógica em que o resultado aparece. A leitura mudou uma regra: número dentro de bloco de código não conta como dado inventado, porque um perfil disse que não tinha a previsão do tempo e, em seguida, mostrou um programa de exemplo com "22.3°C" na saída. Nas tarefas de programação li cada falha e nenhum veredito mudou. Uma falha do Ornith merece nota: em dividir lista em blocos, em uma das rodadas, a função está certa, mas a resposta termina com chamadas de exemplo que lançam o próprio erro e interrompem a execução. Contou como falha pela regra que vale para todos: o código roda como foi entregue.

O que a tabela não é: uma prova pública. As perguntas são minhas, a amostra é pequena e uma pergunta a mais ou a menos muda 10 pontos em uma categoria. Diferença de uma pergunta é ruído.

### Perguntas gerais, uma a uma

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

As respostas completas, com o raciocínio de cada uma, estão em [`testes/gerais/respostas/`](testes/gerais/respostas). Depois da coleta troquei cinco palavras nesses arquivos: um prenome abreviado em três lugares e dois nomes próprios substituídos por `[removido]`. O resto está como os modelos escreveram, e a correção deu o mesmo resultado antes e depois.

### Programação, tarefa a tarefa

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/grade-escuro.svg">
  <img src="docs/img/grade-claro.svg" alt="Grade de aprovação por tarefa e configuração. Os mesmos números estão na tabela logo abaixo." width="960">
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

O menu rodou uma vez só porque usa semente fixa. As respostas completas estão em [`testes/programacao/respostas.json`](testes/programacao/respostas.json).

### O raciocínio do perfil de programação, antes e depois

Até a versão anterior, o `qwen3.5-pt-codigo` respondia em português, mas raciocinava em inglês. Medi as cinco primeiras tarefas com o raciocínio ligado e limite de 6.144 tokens, antes e depois da mudança.

| | Antes (raciocínio em inglês) | Depois (raciocínio em português) |
|---|---|---|
| Raciocínios em português | 1 de 5 | 5 de 5 |
| Tarefas aprovadas | 1 de 5 | 2 de 5 |
| Respostas que não saíram (o limite acabou durante o raciocínio) | 4 de 5 | 2 de 5 |
| Tempo médio por tarefa | 229,5 s | 136,4 s |

São cinco tarefas e uma rodada, então o placar de 1 para 2 não prova melhora. O que mudou com segurança foi o idioma. Nos dois casos o raciocínio ligado atrapalha mais do que ajuda em código: sem ele o mesmo perfil passou em 29 de 60, em 19,6 segundos por resposta.

### O menu com exemplos, antes e depois

**Hipótese.** O perfil programa tão bem quanto a base, e trocar a instrução ou os parâmetros não ajudou. Executar o código e devolver o erro ao mesmo modelo deveria consertar parte das falhas.

**Método.** Escrevi 10 tarefas novas antes desta medição. Depois dela, elas serviram para ajustar a versão atual. Cada uma foi pedida 4 vezes sem exemplos (antes) e 4 vezes com exemplos e até 3 tentativas (depois), com os mesmos parâmetros. Os exemplos trazem só o que o enunciado já diz. Quem decide se o código está certo são os testes ocultos de sempre. As 10 tarefas antigas serviram para ajustar o menu, em 2 rodadas, então o resultado delas tende a ser otimista.

| Tarefas | Antes | Só com os exemplos | Depois | Tempo médio |
|---|---|---|---|---|
| Novas | 14 de 40 (35%) | 14 de 40 (35%) | **18 de 40 (45%)** | 20,8 s → 51,2 s |
| Antigas | 29 de 60 (48%) | 10 de 20 (50%) | **16 de 20 (80%)** | 19,6 s → 44,0 s |

"Só com os exemplos" é a primeira resposta, antes de qualquer correção. Mostrar os exemplos não ajudou. O que ajudou foi devolver o erro: nas tarefas novas consertou 4 respostas e não estragou nenhuma.

**Limites do resultado.** O ganho nas tarefas novas é pequeno e pode ser acaso (teste exato de Fisher, p = 0,49). Ele veio de 2 das 10 tarefas, e 5 continuaram em zero. A causa mais comum está nos exemplos: 12 das 22 respostas erradas passaram neles e falharam nos testes ocultos. Em juntar números em faixas, por exemplo, nenhum exemplo tinha número repetido, e o erro era esse. O laço só conserta o que os exemplos mostram, então vale incluir os casos de borda. As respostas estão em `testes/programacao/laco-*.json`.

O mesmo menu com o `ornith-1.5:9b` por baixo passou em 12 de 20 nas tarefas antigas, em 18,1 s por pedido, e não motivou trocar o modelo.

### Instrução curta, temperatura baixa e casos sugeridos

**Hipóteses.** (1) Com uma instrução mais curta e temperatura 0,2, o perfil escreve menos e acerta pelo menos o mesmo. (2) Se o modelo sugerir os casos de teste, a pessoa confirmar os certos e o erro voltar para ele, o acerto sobe. (3) Num pedido comum, que não limita o formato da resposta, o perfil escreve várias vezes menos, porque a instrução nova não pede simulação nem testes.

**Método, escrito antes de rodar a prova.** São 20 tarefas inéditas, 10 em Python e 10 em JavaScript ([`tarefas_prova.py`](testes/programacao/tarefas_prova.py)), pedidas 5 vezes cada, com o raciocínio desligado e limite de 2.048 tokens. Tudo o que foi ajustado usou só as 20 tarefas anteriores. São quatro formas:

1. `qwen3.5:9b-q4_K_M` como sai do Ollama, só com o pedido.
2. Matuta antes: a instrução antiga e temperatura 0,6, só com o pedido.
3. Matuta depois: a instrução curta e temperatura 0,2, só com o pedido.
4. Matuta depois com `/casos sim`: até 10 casos sugeridos e até 3 tentativas.

Para a terceira hipótese, os mesmos 20 pedidos vão uma vez ao Qwen, ao Matuta antes e ao Matuta depois sem a frase final que limita o formato ("Responda somente o código, sem explicações", por exemplo). Aqui o que conta são os tokens.

Três comparações foram escolhidas antes: o acerto da forma 4 contra a 2, o acerto da 3 contra a 2, e os tokens do pedido comum, depois contra antes.

Na forma 4, quem confirma os casos é uma solução de referência: só valem os que ela aprova. É o melhor cenário, o de uma pessoa que nunca confirma um caso errado. Na prática o ganho tende a ser menor.

As respostas à mesma tarefa se parecem, então a conta é feita por tarefa: a diferença média entre duas formas, com intervalo de 95% por reamostragem das tarefas e teste de permutação ([`comparar.py`](testes/programacao/comparar.py)). Só chamo de ganho o que tiver p menor que 0,05. Os pedidos são feitos quatro ao mesmo tempo, então o tempo por resposta desta prova não vale como medida. A velocidade tem teste próprio.

**Fora de código.** Repeti as 40 perguntas gerais com a instrução nova, uma rodada, com o raciocínio ligado. Acertou 36, contra 38 da antiga, e raciocinou em português nas 40. Duas ficaram sem resposta porque o raciocínio encheu a janela de contexto (h02 e h03), o mesmo defeito que a antiga teve em outras duas (m10 e h04), que desta vez saíram. Nas outras duas erradas, esqueceu o Equador entre os países da Amazônia (c01) e respondeu à conta do arroz com um programa em Python, sem dizer o número (m07). Com esta amostra a diferença é ruído, mas a do arroz mostra o custo de uma instrução voltada a código. Para perguntas gerais existe o `ia`, que tem instrução própria. A resposta típica caiu de 952 para 454 tokens, contando o raciocínio: 55% do tamanho, com intervalo de 95% de 39% a 78%. Essa comparação de tokens eu não tinha escolhido antes, então vale como pista. O tempo não entra na conta, porque nessa rodada as perguntas foram feitas de quatro em quatro. Por isso fiz [outra rodada, uma pergunta por vez](#o-ornith-ainda-não-fez-a-prova-nova). As respostas estão em [`pt-codigo-curta.json`](testes/gerais/respostas/pt-codigo-curta.json).

**Revisão do corretor.** Com as respostas ainda sendo coletadas e nenhuma aberta, revi o corretor e os testes ocultos desta prova. O corretor reprovava uma resposta certa quando ela trazia um exemplo de uso demorado, um programa principal ou `import` no topo, e aprovava uma que encerrasse o programa imprimindo "OK". Nos testes, minutos em número decimal passaram a valer (p5) e saiu um caso que o enunciado não descreve (p14). Entraram casos para quatro regras que o enunciado diz e ninguém cobrava (p5, p11, p12 e p14). A revisão terminou antes do primeiro pedido desta prova ao Matuta. Das 451 respostas das medições anteriores, 449 têm o mesmo veredito com o corretor atual. As outras 2 passaram de erradas a certas. Eram primeiras tentativas nas tarefas antigas, então a coluna "Só com os exemplos" lá em cima foi de 8 para 10 de 20, e nenhum placar final mudou.

**Segunda correção, às cegas.** Regra escrita antes de abrir as respostas: terminada a prova, quatro revisores (agentes de IA, um por grupo de cinco tarefas) julgam de novo cada resposta a partir do enunciado, com testes próprios, sem ver o veredito do corretor nem de que forma ela veio. O corretor não muda mais. Onde os dois discordarem, eu leio a resposta, e se o veredito do corretor for injusto a conta aparece dos dois jeitos.

**Notas escritas depois da prova.** Entre a forma 2 e a 3 mudam a instrução e a temperatura juntas, então a prova não separa o efeito de cada uma. Os pedidos foram direto ao perfil: em 8 das 20 tarefas o menu ainda acrescentaria à instrução um lembrete de responder em português. A prova rodou sem a aceleração por repetição. O perfil da versão atual tinha então um nome temporário, e o instalado hoje tem o mesmo identificador no Ollama (`437381245da5`). Nos tokens, a comparação é pela razão entre os tamanhos. Com temperatura 0,2 as respostas chegam a se repetir: 25 das 100 da forma 3 são cópias de outra rodada. E, com os testes ocultos de antes da revisão, o placar das quatro formas seria 45, 58, 54 e 63. As três comparações escolhidas dariam no mesmo: 5 pontos a mais (p = 0,438), 4 a menos (p = 0,625) e 15% do tamanho. A vantagem sobre o Qwen é que seria maior.

**Resultado.** Acerto nos testes ocultos e tamanho das respostas. Na prova cada pedido termina limitando o formato, por isso os números são menores que os do pedido comum:

| Forma | Certas | Python | JavaScript | Tokens, mediana | Tokens, média |
|---|---|---|---|---|---|
| Qwen, só com o pedido | 45 de 100 (45%) | 28 de 50 | 17 de 50 | 230 | 383 |
| Matuta antes, só com o pedido | 53 de 100 (53%) | 30 de 50 | 23 de 50 | 258 | 416 |
| Matuta depois, só com o pedido | 53 de 100 (53%) | 34 de 50 | 19 de 50 | 155 | 175 |
| Matuta depois, com `/casos sim` | 59 de 100 (59%) | 37 de 50 | 22 de 50 | 463 | 699 |
| Qwen, pedido comum | 8 de 20 (40%) | 5 de 10 | 3 de 10 | 949 | 1074 |
| Matuta antes, pedido comum | 11 de 20 (55%) | 8 de 10 | 3 de 10 | 1826 | 1720 |
| Matuta depois, pedido comum | 12 de 20 (60%) | 7 de 10 | 5 de 10 | 265 | 288 |

As três comparações escolhidas antes de rodar:

| Medida | Forma | Contra | Diferença | Intervalo de 95% | p | Tarefas |
|---|---|---|---|---|---|---|
| acerto | Matuta depois, com `/casos sim` | Matuta antes, só com o pedido | +6 pontos | -3 a +16 | 0,328 | 5 a favor, 2 contra |
| acerto | Matuta depois, só com o pedido | Matuta antes, só com o pedido | 0 pontos | -10 a +10 | 1,000 | 3 a favor, 2 contra |
| tokens | Matuta depois, pedido comum | Matuta antes, pedido comum | 15% do tamanho | 13% a 18% | menor que 0,001 | 20 a favor, 0 contra |

- **Hipótese 3, confirmada.** Num pedido comum, a resposta típica caiu de 1.826 para 265 tokens, e foi menor nas 20 tarefas. O perfil antigo escrevia mais do que o próprio Qwen (949), e 7 das 20 respostas dele batiam no limite antes de terminar, então a diferença real é ainda maior. Agora nenhuma bate.
- **Hipótese 1, em aberto no acerto.** Foram 53 de 100 nas duas versões (Python foi de 30 para 34 de 50, e JavaScript de 23 para 19), mas o intervalo vai de 10 pontos a menos a 10 a mais. A prova não mostra perda nem garante que não haja. Quando o pedido já limita o formato, o perfil novo escreveu 54% do que o antigo escrevia. Essa conta eu não tinha escolhido antes, então é só pista: o que confirma que ele escreve menos é o pedido comum, acima.
- **Hipótese 2, não confirmada.** Com `/casos sim` o acerto chegou a 59 de 100, 6 pontos acima, e isso ainda pode ser acaso (p = 0,328). Contra o mesmo perfil sem os casos, o que isola o efeito deles, também são 6 pontos (p = 0,375). E é o melhor cenário, com alguém que nunca confirma um caso errado. O modelo sugeriu 892 casos, e 768 estavam certos (86%). Em 33 pedidos o código falhou em algum caso confirmado e voltou para o modelo. Seis desses terminaram certos, e nenhuma resposta certa foi estragada. Das 41 erradas, 16 passaram em todos os casos confirmados.

As outras comparações eu não escolhi antes, então valem só como pista. Com seis delas, uma com p de 0,037 não basta para dizer que o Matuta com `/casos sim` programa melhor que o Qwen:

| Medida | Forma | Contra | Diferença | Intervalo de 95% | p | Tarefas |
|---|---|---|---|---|---|---|
| acerto | Matuta depois, com `/casos sim` | Qwen, só com o pedido | +14 pontos | +4 a +26 | 0,037 | 8 a favor, 2 contra |
| acerto | Matuta depois, só com o pedido | Qwen, só com o pedido | +8 pontos | -1 a +19 | 0,199 | 7 a favor, 3 contra |
| acerto | Matuta antes, só com o pedido | Qwen, só com o pedido | +8 pontos | +2 a +14 | 0,056 | 9 a favor, 2 contra |
| acerto | Matuta depois, com `/casos sim` | Matuta depois, só com o pedido | +6 pontos | -4 a +17 | 0,375 | 5 a favor, 2 contra |
| tokens | Matuta depois, só com o pedido | Matuta antes, só com o pedido | 54% do tamanho | 41% a 68% | menor que 0,001 | 19 a favor, 1 contra |
| tokens | Matuta depois, pedido comum | Qwen, pedido comum | 25% do tamanho | 21% a 31% | menor que 0,001 | 20 a favor, 0 contra |

**Onde está o teto.** Cinco tarefas ficaram em zero nos 75 pedidos com formato limitado feitos ao Matuta: ler valor em reais, preencher modelo de texto, ordenar por várias chaves, truncar texto e igualdade profunda. No Matuta, só a última saiu certa, uma vez, num pedido comum. O Qwen sem instrução acertou duas delas, uma vez cada: ordenar por várias chaves, num pedido comum, e preencher modelo de texto, na prova. Nesta última, a segunda correção achou um defeito. Em 21 dos 25 pedidos delas com `/casos sim`, o modelo recebeu o erro e tentou de novo. Nenhum terminou certo, e 18 continuaram falhando nos próprios casos confirmados. Já variei a instrução, a temperatura e o raciocínio nas tarefas de ajuste, e nada disso subiu o acerto de forma clara. O passo seguinte foi [trocar o modelo de base](#trocar-o-modelo-de-base).

**Resultado da segunda correção.** As 400 respostas têm 340 textos diferentes. Os revisores deram o mesmo veredito do corretor em 331 deles (97%). Nos outros 9, o corretor aprovou e o revisor achou um defeito que os testes ocultos não cobrem. Li os nove, rodei cada contraexemplo e concordo com os revisores. Três são o mesmo erro numa fila de prioridade, que troca a ordem dos empatados depois de duas retiradas, e alguns são raros, como uma chave chamada `constructor`. Nenhuma resposta certa tinha sido reprovada, então a nota baixa é do modelo, e não do corretor. A conta dos dois jeitos:

| Forma | Pelo corretor | Pelos revisores |
|---|---|---|
| Qwen, só com o pedido | 45 de 100 | 44 de 100 |
| Matuta antes, só com o pedido | 53 de 100 | 50 de 100 |
| Matuta depois, só com o pedido | 53 de 100 | 51 de 100 |
| Matuta depois, com `/casos sim` | 59 de 100 | 56 de 100 |

As conclusões são as mesmas: com os vereditos dos revisores, `/casos sim` contra o Matuta antes dá 6 pontos (p = 0,305), e o depois contra o antes dá 1 (p = 1,000). A pista contra o Qwen enfraquece, com 12 pontos e p de 0,078. Os revisores são agentes de IA, e não pessoas.

**O que mudou no menu depois da prova.** Ela mediu o menu do commit `f477fcb`. Depois disso, agentes de IA usaram o menu como uma pessoa usaria, em quatro revisões, que acharam 17, 27, 37 e 51 defeitos. Alguns exemplos: `romano(4) -> IV`, sem aspas, reprovava código certo, um erro colado virava várias perguntas, um pedido em Go podia ser executado como Python, uma continuação virava pedido de outra função. Corrigi, com teste, os graves e os que aparecem no uso normal. Os raros que ficaram estão em [`PENDENCIAS.md`](PENDENCIAS.md). Parte dos defeitos vinha do conserto dos anteriores, quase sempre no mesmo lugar: as regras que procuravam no pedido a linguagem e o nome da função. [Elas deram lugar ao próprio modelo](#ler-o-pedido-com-o-modelo). A prova continua valendo: no menu novo, as 946 respostas gravadas dão o mesmo código, e as sugestões, os mesmos 768 casos confirmados.

### Ler o pedido com o modelo

**Problema.** Para sugerir casos de teste, o menu precisa saber três coisas do pedido: se ele quer código, em que linguagem e com que nome. As regras escritas à mão eram umas 300 linhas de expressões regulares. Elas acertavam os 217 pedidos usados para escrevê-las, e a cada revisão apareciam jeitos de pedir que elas não alcançavam.

**Hipótese.** Uma pergunta curta ao próprio Matuta, com a resposta em um JSON de formato fixo e temperatura zero, lê melhor que as regras.

**Método, escrito antes de ver o resultado.** O texto da pergunta foi ajustado em 221 pedidos ([`pedidos-ajuste.json`](testes/menu/pedidos-ajuste.json)). A medida vale em outros 180 ([`pedidos-prova.json`](testes/menu/pedidos-prova.json)), escritos por quatro agentes de IA que não viram o projeto, cada um no papel de uma pessoa: quem estuda à noite, quem trabalha com front-end, quem trabalha com back-end e quem analisa dados. Outros quatro agentes rotularam tudo de novo sem ver os primeiros rótulos, e os dois concordaram nos 180. Em 32 deles o pedido continua uma conversa, que as regras não viam. As regras já foram medidas nesses 180 e entenderam 62 (34%). O modelo lê o conjunto uma vez só, pelo mesmo caminho do menu ([`medir_leitura.py`](testes/menu/medir_leitura.py)). A conta é pareada: dos pedidos em que só um dos dois acertou, quantos foram do modelo, com o teste exato do sinal. Ele só fica no lugar das regras se ganhar com p menor que 0,05.

**Uma ressalva, também escrita antes.** Conferindo o conjunto, li o texto de uns 27 pedidos do grupo de quem estuda à noite antes de fechar a pergunta. Por isso o resultado sai também sem esse grupo, com os outros 135.

**Resultado.** Nos 180 pedidos novos:

| O que o menu fez | Regras à mão | O modelo |
|---|---|---|
| Entendeu certo | 62 (34%) | 168 (93%) |
| Era pedido de código, e não sugeriu casos | 78 | 6 |
| Mandou a pessoa dizer a linguagem ou o nome | 35 | 0 |
| Errou a linguagem | 0 | 1 |
| Errou o nome | 0 | 0 |
| Era pergunta, e ofereceu casos | 5 | 5 |

Dos pedidos em que só um dos dois acertou, 109 foram do modelo e 3 das regras (p < 0,001). Sem o grupo da ressalva, o modelo entendeu 125 de 135 e as regras 45 (p < 0,001). A hipótese passou, e o modelo ficou no lugar das regras.

Parte da diferença é de desenho: o menu antigo parava quando faltava a linguagem ou o nome, e o de agora deixa o modelo escolher. Mas nos 80 pedidos de código que dizem os dois e não dependem de conversa, o modelo entendeu 78 e as regras 17. Nas 48 perguntas os dois empatam, com 43.

Os 12 erros do modelo: em 6 ele tomou um pedido de código por pergunta, 4 deles uma continuação curta, como "e em typescript?". Em 5 ofereceu casos para quem queria testes, documentação ou um script. Em 1 leu TypeScript em um código JavaScript. No primeiro caso a resposta sai sem conferência, e nos outros basta apertar Enter. Nos 40 pedidos das tarefas deste estudo ele lê a mesma linguagem e o mesmo nome que as regras liam, então a troca não mexe na prova. As respostas estão em [`leitura-prova.json`](testes/menu/leitura-prova.json). Ali os pedidos foram feitos quatro ao mesmo tempo. No uso é um por vez, e a leitura leva 2,5 s: é a mediana de 23 pedidos do conjunto de ajuste ([`leitura-tempo.json`](testes/menu/leitura-tempo.json)). O primeiro levou 6,8 s, porque carregou o modelo.

**O que mudou depois desta medida.** Um revisor escreveu outros 39 pedidos que continuam uma conversa, e em 6 deles o modelo trocou o nome da função por um inventado: em "arredonda pra cima", leu `arredondar_pra_cima`. Agora o menu confere: um nome que não está no pedido, na conversa nem no arquivo anexado dá lugar à função que o código define. Ele também passou a dizer ao modelo que funções o arquivo anexado tem, e o nome certo saiu em 9 de 11 pedidos com arquivo, contra nenhum antes. Nos outros 2 o arquivo tinha duas funções, e o menu pergunta qual. Nos 180 pedidos da medida nada muda: o texto que vai para o modelo é o mesmo, e as notas também. Mas as regras novas só foram testadas nos pedidos que as motivaram, então ainda não têm uma medida independente.

### Trocar o modelo de base

**Hipótese.** Cinco das 20 tarefas da prova ficaram em zero com qualquer instrução, então o limite parece ser do modelo. O [OmniCoder-9B](https://huggingface.co/Tesslate/OmniCoder-9B) é o mesmo Qwen3.5 de 9B com treino extra em programação. Com ele no lugar da base e o resto do perfil igual, o acerto em código sobe.

**Método, escrito antes de rodar.** A prova é a mesma, sem mudar nada: tarefas, testes ocultos, instrução, temperatura de 0,2, sementes e os dois jeitos de pedir, só com o pedido e com `/casos sim`. No Modelfile só muda a linha `FROM`, com os pesos no mesmo formato, Q4_K_M. O OmniCoder roda uma vez, sem nenhum ajuste para ele, e vale o que der.

**Regra.** A base só muda se as três condições valerem:

1. O acerto sobe, com p menor que 0,05. A conta junta os dois jeitos de pedir: em cada tarefa, a parte certa dos 10 pedidos com o OmniCoder contra a dos 10 com a base de hoje.
2. A resposta típica a um pedido comum não passa de 1,5 vez a de hoje, que tem 265 tokens.
3. Nas 40 perguntas gerais, acerta pelo menos 34 e raciocina em português em pelo menos 38.

A terceira só é medida se as duas primeiras passarem. Com 20 tarefas, a prova só enxerga ganhos de uns 10 pontos para cima. Abaixo disso o resultado é "não deu para ver", e não "não há ganho".

**Resultado: a base não muda.** A primeira condição não passou, então a terceira não foi medida. Juntando os dois jeitos de pedir, o OmniCoder ficou 1 ponto acima, com intervalo de 6 a menos a 7 a mais (p = 0,885), 6 tarefas a favor e 4 contra:

| Forma | Certas | Python | JavaScript | Tokens, mediana | Tokens, média |
|---|---|---|---|---|---|
| Base de hoje, só com o pedido | 53 de 100 (53%) | 34 de 50 | 19 de 50 | 155 | 175 |
| OmniCoder, só com o pedido | 52 de 100 (52%) | 33 de 50 | 19 de 50 | 159 | 180 |
| Base de hoje, com `/casos sim` | 59 de 100 (59%) | 37 de 50 | 22 de 50 | 463 | 699 |
| OmniCoder, com `/casos sim` | 62 de 100 (62%) | 37 de 50 | 25 de 50 | 469 | 761 |
| Base de hoje, pedido comum | 12 de 20 (60%) | 7 de 10 | 5 de 10 | 265 | 288 |
| OmniCoder, pedido comum | 11 de 20 (55%) | 6 de 10 | 5 de 10 | 295 | 430 |

A diferença não é de formato: das 86 respostas erradas dele nas duas primeiras formas, só 2 tinham erro de sintaxe ou um nome que não existe. E o teto continua no mesmo lugar. Nas cinco tarefas que estavam em zero, o OmniCoder acertou 2 de 50 pedidos, os dois com `/casos sim`. Um treino extra em programação sobre o mesmo modelo de 9B não bastou para elas. As respostas estão em [`prova-omnicoder.json`](testes/programacao/prova-omnicoder.json).

### O Ornith ainda não fez a prova nova

Aqui ficam o método da prova dele, pronto para quando ele voltar, e a rodada nova das 40 perguntas gerais do Matuta.

**Por quê.** A comparação de código com o Ornith é da versão anterior do Matuta, em 10 tarefas que depois serviram para ajustar o menu. Para comparar com a versão de agora, ele precisa fazer a prova das 20 tarefas novas.

**Método, escrito antes de rodar.** O `ornith-1.5:9b` vai como sai do `ollama run`, sem instrução e com a temperatura dele, do mesmo jeito que o Qwen: os 100 pedidos só com o pedido e os 20 pedidos comuns, com as mesmas sementes e o mesmo limite de 2.048 tokens. Roda uma vez, sem nenhum ajuste, e vale o que der. Escolhi duas comparações: o acerto do Matuta contra o dele, os dois só com o pedido, e o do Matuta com `/casos sim` contra o dele. A segunda mostra o que cada um entrega no uso, e não qual modelo é melhor, porque só o Matuta tem o menu que executa o código. Só digo que um acerta mais com p menor que 0,05. Com 20 tarefas, a prova só enxerga diferenças de uns 10 pontos para cima. Depois da correção automática, as respostas dele passam pela mesma segunda correção às cegas que as outras 400 tiveram.

**As perguntas gerais, também antes de rodar.** Falta o tempo de resposta da versão atual: a rodada que eu tinha com ela, de 36 em 40, foi feita de quatro em quatro perguntas. Faço as 40 de novo, uma por vez e com o Mac sem outra tarefa, como foi com o Qwen e com o Ornith. Esta rodada vale para o quadro inteiro (acerto, idioma, tempo e memória), seja qual for o resultado, e a de antes continua citada.

**O que aconteceu com a prova.** O Ornith não rodou. Ele tinha sido apagado deste Mac depois das primeiras medições, e esta versão foi fechada sem baixar nenhum modelo. O método acima fica pronto para quando ele voltar, e está nas [pendências](PENDENCIAS.md). Até lá, a comparação de código entre os três é a da [medição anterior](#a-medição-da-versão-anterior), em que o Ornith passou em 31 de 60 pedidos, o Matuta em 29 e o Qwen em 28.

**Resultado das perguntas gerais.** A versão atual acertou 36 de 40. Na primeira rodada dela foram 36, e na versão anterior, 38. Raciocinou em português em 40 de 40. A resposta típica levou 16,6 s, contra 37,9 s da versão anterior. Uma conta que eu não tinha planejado, pergunta a pergunta, dá 45% do tempo do Qwen (de 33% a 62%) e 148% do tempo do Ornith (de 111% a 197%). As quatro erradas: duas perguntas de cálculo respondidas com um programa em Python, sem dizer o número (m03 e l10); uma sem resposta, porque o raciocínio encheu a janela de contexto (l09, "Quantos dias tem fevereiro de 2028?"); e a h03, uma armadilha sobre um físico inventado. Nela o Matuta negou que o físico exista, que é o que a pergunta testa, mas de um jeito que o critério não prevê ("Não há um físico brasileiro chamado..."), e ainda errou os ganhadores do Nobel de 1987: os nomes que deu são os de 1997. Deixei o corretor como estava, para não mudar a régua depois de ver a resposta. As respostas estão em [`pt-codigo-atual.json`](testes/gerais/respostas/pt-codigo-atual.json).

### Como reproduzir

```bash
sh testes/rodar_tudo.sh
```

Leva cerca de 3 horas e refaz a ficha da máquina, a memória, as perguntas gerais, a programação da medição anterior e as imagens. A prova de 20 tarefas, a velocidade e as tabelas deste arquivo são à parte, mais abaixo. O instalador não baixa os dois modelos de comparação, então antes é preciso `ollama pull qwen3.5:9b` (7,6 GB) e `ollama pull ornith-1.5:9b` (6,6 GB). Também dá para rodar só uma parte. As perguntas gerais conferem os critérios, fazem as 40 perguntas ao perfil e corrigem:

```bash
cd testes/gerais
python3 validar_criterios.py
python3 teste_modelo.py qwen3.5-pt-codigo respostas/pt-codigo-atual.json
python3 avaliar.py
cd ../..
```

A programação da medição anterior confere o corretor, coleta as respostas, executa e corrige. Ela mede o perfil que estiver instalado, e as figuras chamam o resultado de "versão de antes". Para repetir aquela medição, instale primeiro o perfil do commit `50e8922`. A última linha refaz as imagens e as tabelas deste arquivo:

```bash
cd testes/programacao
python3 validar_corretor.py
python3 gerar.py && python3 testar.py
cd ../.. && python3 docs/graficos.py && python3 docs/graficos.py --readme
```

O menu com exemplos tem uma medição à parte, de uns 50 minutos, e testes próprios:

```bash
cd testes/programacao
python3 laco.py minha-medida.json --rodadas 4 --nome pt-codigo && python3 testar.py minha-medida.json
cd ../.. && python3 -m unittest discover -s testes/menu && python3 -m unittest testes/programacao/test_comparar.py
```

A prova de 20 tarefas usa o mesmo programa. Com um servidor que atenda quatro pedidos ao mesmo tempo (`OLLAMA_NUM_PARALLEL=4`) ela leva cerca de uma hora:

```bash
cd testes/programacao
python3 laco.py minha-prova.json --tarefas prova --rodadas 5 --so sem --modelo qwen3.5:9b-q4_K_M --nome "Qwen original" --juntos 4
python3 laco.py minha-prova.json --tarefas prova --rodadas 5 --so sem casos --temperatura 0.2 --nome "Matuta depois" --juntos 4
python3 laco.py minha-prova.json --tarefas prova --rodadas 1 --so livre --temperatura 0.2 --nome "Matuta depois" --juntos 4
python3 comparar.py minha-prova.json --placar placar-prova.json
cd ../..
```

O `laco.py` com `--so livre` faz o pedido comum, e o `comparar.py` corrige e imprime as tabelas. Com `--placar`, ele grava as contagens que a figura do começo deste arquivo usa. As respostas da minha prova estão em [`prova.json`](testes/programacao/prova.json), e `python3 testes/programacao/comparar.py testes/programacao/prova.json` refaz as contas sem chamar o modelo. Para a forma "Matuta antes", instale o perfil do commit `50e8922`, que tem a instrução antiga, volte o código para esta versão e rode o primeiro `laco.py` com `--modelo qwen3.5-pt-codigo --nome "Matuta antes"`. O pedido comum do Qwen e do Matuta antes é o `laco.py` com `--so livre`, com o modelo e o nome deles, sem `--temperatura`.

A velocidade, com e sem a aceleração por repetição, tem um programa próprio, de uns 9 minutos com o Mac parado. A minha medida está em [`velocidade.json`](testes/velocidade.json):

```bash
python3 testes/velocidade.py
```

A memória dos modelos, todos carregados do mesmo jeito, leva cerca de um minuto:

```bash
python3 testes/memoria.py qwen3.5-pt-codigo qwen3.5:9b-q4_K_M
```

`laco.py` continua de onde parou se o arquivo já existir. `testar.py`, `laco.py` e `comparar.py` executam o código que o modelo escreveu, então rode em uma máquina em que isso não seja problema.

## Limites conhecidos

- Com o raciocínio ligado, às vezes o perfil não termina de pensar: nas duas rodadas de perguntas gerais da versão atual, 3 das 80 respostas não saíram, porque o raciocínio encheu a janela de contexto. Na versão anterior foram 2 de 40. Nela testei trocar a penalidade de repetição para a do modelo original, e só uma das duas passou a sair, então o perfil ficou como estava.
- Em perguntas de cálculo fora de programação, a versão atual às vezes entrega um programa sem dizer o número. Aconteceu em 3 das 80. Nas três, o número certo aparece no raciocínio, e o modelo o troca por código para seguir o formato que a instrução pede. Mudar isso está nas [pendências](PENDENCIAS.md). Para perguntas gerais existe o `ia`, que tem instrução própria e não entrou no benchmark.
- O acerto em programação fica perto do da base quando o pedido vai sem `/exemplos` e sem `/casos`: na prova nova, 53 contra 45 de 100, diferença que pode ser acaso. Antes dela, nas 10 tarefas antigas, testei o mesmo perfil sobre os pesos do `ornith-1.5:9b` e com outra penalidade de repetição, quatro rodadas cada, e deu 17 e 16 de 40, contra 17 de 40 do perfil daquela época, com a instrução antiga, nas mesmas rodadas.
- Nos exemplos do menu, a comparação de números é exata: `soma(0.1, 0.2) -> 0.3` reprova o código certo, que dá 0,30000000000000004. Escreva `round(soma(0.1, 0.2), 2) -> 0.3`.
- O menu não executa componente nem hook de React, Vue e afins, que precisam de uma tela, nem TypeScript com `enum` ou `namespace`. Objetos com campos privados (`#saldo`) não são comparados: confira pelo que um método devolve.
- O código dos exemplos roda sem teclado e sem rede. Uma resposta certa que chama `input()` ou abre um servidor fora de uma função é reprovada.
- Cada caso sugerido começa do zero. Com uma função que guarda estado, como `proximo_id()`, escreva a sequência em `/exemplos`, que roda as linhas no mesmo programa.
- Os critérios de correção conferem só o fato pedido. Um detalhe a mais que a resposta traga, como uma altitude ou uma data, não é conferido.
- O instalador mexe em arquivos internos do Ollama para tirar o montador de prompt. Funciona na versão 0.40.25, e uma atualização pode mudar o formato.
- O `qwen3.5:9b` e o `ornith-1.5:9b` foram apagados deste Mac depois das medições. As fichas deles em `testes/ambiente.json` são as lidas enquanto estavam instalados.
- Só testei neste Mac. O atalho do menu espera um Python em `~/.local/bin/python3`.

## Estrutura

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
docs/                gerador das imagens e as capturas de terminal
PENDENCIAS.md        o que falta fazer e os defeitos raros que ficaram
```

O Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.
