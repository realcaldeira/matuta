# Matuta

Um Qwen3.5 9B rodando local no Mac como assistente de programação, com o raciocínio em português.

*Matutar* é pensar com calma, remoendo a ideia. O projeto nasceu de uma implicância: o modelo respondia em português, mas raciocinava em inglês, e eu queria acompanhar o raciocínio.

<img src="docs/img/terminal-menu.svg" alt="Terminal com o menu de programação: depois de /pensar sim, o raciocínio aparece em português antes da resposta" width="820">

Tudo roda offline pelo [Ollama](https://ollama.com), em um Mac mini M6 com 16 GB de RAM. O Matuta é um perfil só, o `qwen3.5-pt-codigo`: os pesos do `qwen3.5:9b-q4_K_M` com uma instrução de programação, o raciocínio em português e um menu de terminal para anexar arquivos e resultados de teste. Este repositório guarda a configuração do perfil, o menu, o instalador e o benchmark que compara o perfil com os modelos originais. Os pesos não estão aqui: o instalador baixa pelo Ollama.

As primeiras versões tinham também perfis de conversa (`qwen3.5-pt` e `qwen3.5-pt-preciso`). Eles saíram, e o projeto ficou com um modelo só, o de programação. Os resultados deles continuam no histórico do repositório.

## Antes e depois

O Matuta ao lado de três modelos, nas mesmas perguntas e na mesma máquina: o `qwen3.5:9b-q4_K_M`, que é a base dele, o `qwen3.5:9b` padrão, com pesos MLX, e o Ornith 1.5, um modelo de fora do projeto com o mesmo porte. Cada linha é um teste, e o destaque marca quem foi melhor.

**Os números desta seção são da versão anterior do perfil**, com a instrução longa e temperatura 0,6. A versão atual foi comparada com ela e com a base em [uma prova de 20 tarefas](#instrução-curta-temperatura-baixa-e-casos-sugeridos).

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
| **Memória**: Pico em uso nas perguntas gerais | 5,7 GB | 9,0 GB | 4,8 GB | 4,8 GB |
<!-- fim -->

</details>

Contra o `qwen3.5:9b` padrão, o Matuta ficou melhor em 4 dos 9 testes (Python, JavaScript, idioma do raciocínio e memória), empatou em 2 (conhecimento e lógica) e ficou pior em 3 (matemática, armadilhas e rapidez). Três dessas diferenças são pequenas demais para pesar: uma pergunta em dez em matemática e nas armadilhas, e uma rodada em trinta em JavaScript. As que pesam a favor são Python (47% contra 13%), o raciocínio em português e a memória (5,7 GB contra 9,0 GB). A que pesa contra é o tempo típico por resposta com o raciocínio ligado: 37,9 s contra 22,5 s.

Contra a própria base, o `qwen3.5:9b-q4_K_M`, o acerto em programação é o mesmo: 29 de 60 contra 28 de 60. A instrução do perfil não faz o modelo programar melhor. O que o perfil acrescenta é o raciocínio em português, a janela de contexto de 8.192 tokens (por isso 5,7 GB em vez de 4,8 GB) e menos perguntas gerais sem resposta (2 contra 4).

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
|  | Memória em uso (pico, em GB) | 5,7 GB | 9,0 GB | 4,8 GB | 4,8 GB |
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
- **Usa menos memória que o `qwen3.5:9b` padrão.** São 5,7 GB contra 9,0 GB, porque os pesos são GGUF Q4_K_M.

Todos os números saíram deste Mac. Não há resultado copiado de site, de artigo ou de fabricante, e por isso a tabela não traz modelos de nuvem: eles não rodam aqui, e juntar números de provas diferentes na mesma tabela seria comparar coisas que não se comparam.

## O que tem aqui

- **`qwen3.5-pt-codigo`**: o perfil. Usa os pesos do `qwen3.5:9b-q4_K_M` (GGUF, 6,6 GB em disco), ocupa 5,7 GB de memória em uso e gera cerca de 25 tokens por segundo.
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
ollama run qwen3.5-pt-codigo     # menu de programação
ia                               # chat rápido, pensamento em cinza
ia "Quanto é 15% de 80?"         # uma pergunta só
```

Os comandos principais do menu de programação:

| Comando | O que faz |
|---|---|
| `/arquivo caminho` | anexa um arquivo do projeto à próxima pergunta |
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

**Instrução de sistema.** A do perfil, no mesmo arquivo, pede que o modelo responda em português, mantenha identificadores e APIs como estão, siga o formato pedido, responda a um pedido de código com o código e uma ou duas frases de explicação, proponha a menor mudança que resolve um defeito e não invente arquivos nem bibliotecas. A versão anterior mandava também conferir cada requisito, simular o código e, quando coubesse, juntar um teste de regressão. Isso alongava as respostas várias vezes sem aumentar o acerto ([veja a medição](#instrução-curta-temperatura-baixa-e-casos-sugeridos)). Testes e exemplos de uso agora só vêm quando você pede. A do `ia` é geral: responder primeiro o que foi perguntado, dizer que não sabe em vez de inventar, lembrar que está offline e usar o padrão brasileiro para valores e datas.

**Exemplos.** Com `/exemplos`, quem pede escreve o que o código tem de dar, uma linha por caso, e termina com `/fim`:

```
/exemplos
parse_duracao('45m') -> 2700
parse_duracao('5x') -> erro ValueError
/fim
```

O menu manda os exemplos junto do pedido, mostra o código, pede autorização e executa. Se algum exemplo falhar, o modelo recebe o erro e tenta de novo, até 3 vezes. O código roda sem rede, por no máximo 10 segundos, e só consegue gravar em uma pasta temporária. Também não abre sites nem outros apps e não encerra o que já está aberto. Ele ainda consegue ler os arquivos do usuário, então vale olhar antes de autorizar. A pergunta só aceita o que você digitar depois que ela aparece. Sem `/exemplos`, o menu funciona como antes.

**Casos sugeridos.** Com `/casos sim` você nem precisa escrever exemplos. O modelo lê o pedido e propõe até 10 casos, e o menu joga fora os que têm erro de sintaxe e os que não chamam a função pedida. O resto aparece numerado, e você diz quais estão certos:

```
/casos sim
Escreva em Python a função dobro(x), que devolve o dobro de um número.

  1  dobro(3) -> 6
  2  dobro(-1) -> -2
  3  dobro(0) -> 1
Quais estão certos? [números, t = todos, Enter = nenhum] 1 2
```

Só os confirmados entram no pedido e valem no laço. A confirmação não é enfeite: o modelo erra parte dos resultados esperados, e um caso errado faria o laço "corrigir" código que estava certo. O pedido precisa dizer a linguagem e o nome da função ou da classe. Sem isso, o menu avisa e segue sem casos.

**Temperatura.** Com `/temperatura auto`, que é o padrão, o menu usa 0,2 com o raciocínio desligado e 0,6 com ele ligado, que é a do perfil. Um número escolhido por você vale nos dois casos. O pedido feito direto na linha de comando segue a mesma regra. Para sugerir casos de teste o menu usa sempre 0,6 e uma penalidade de presença de 1, porque com temperatura baixa o modelo repetia o mesmo caso. Para corrigir o código depois de um erro a temperatura não fez diferença: nas tarefas de ajuste, 0,2 e 0,6 consertaram 8 de 21 respostas cada uma. Ficou 0,2, que escreve um pouco menos.

**Resposta ao vivo.** O menu mostra o texto enquanto o modelo escreve, então a leitura começa em segundos e dá para interromper com Ctrl+C uma resposta que tomou o caminho errado. A pergunta e o trecho que já saiu continuam na conversa, então basta dizer o que mudar. Com `/exemplos`, `/casos sim` ou `/revisao sim` a resposta só aparece pronta, porque até o fim ela ainda pode mudar.

**Memória e velocidade.** Dois ajustes pesam em 16 GB. Por padrão o Ollama segura o modelo carregado por 5 minutos depois de cada uso, e guarda até 8 GB de conversas anteriores para não reler o texto delas. O [`mac/local.ollama.keepalive.plist`](mac/local.ollama.keepalive.plist) baixa para 2 minutos e 512 MB a cada login. Medido com oito conversas de 5,4 mil tokens ([`testes/cache.py`](testes/cache.py)), o processo do modelo passou de 3,8 GB para 1,9 GB, sem contar os pesos. Em troca, voltar a uma conversa anterior custa uns 8 segundos de releitura. Na conversa atual nada muda.

O mesmo arquivo liga a aceleração por repetição do motor do Ollama (`LLAMA_ARG_SPEC_TYPE=ngram-simple`). Quando um trecho da conversa se repete, como ao reescrever um código para corrigir uma linha, o motor propõe o trecho inteiro e só confere se é o que o modelo escreveria. O texto nem sempre sai igual ao do modo normal, porque conferir vários tokens juntos muda o arredondamento das contas. **Os três ajustes valem para todos os modelos do Ollama, não só para o Matuta.** Para instalar:

```bash
cp mac/local.ollama.keepalive.plist ~/Library/LaunchAgents/
launchctl bootout gui/$(id -u)/local.ollama.keepalive 2>/dev/null   # se uma versão anterior já estava instalada
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.ollama.keepalive.plist
```

Depois é só fechar e abrir o Ollama. Se um dia uma versão nova dele não carregar modelo nenhum, a causa pode ser essa opção de velocidade ter mudado de nome. Para desfazer tudo, rode as linhas abaixo e abra o Ollama de novo:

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
- **Velocidade e memória.** Vêm dos contadores que o Ollama devolve em cada resposta e da lista de modelos carregados. A memória é o maior valor visto durante as perguntas gerais.
- **Conferência à mão.** Li todas as respostas marcadas como erradas, todas as respostas das armadilhas e o trecho de cada resposta de conta e de lógica em que o resultado aparece. A leitura mudou uma regra: número dentro de bloco de código não conta como dado inventado, porque um perfil disse que não tinha a previsão do tempo e, em seguida, mostrou um programa de exemplo com "22.3°C" na saída. Nas tarefas de programação li cada falha e nenhum veredito mudou. Uma falha do Ornith merece nota: em dividir lista em blocos, em uma das rodadas, a função está certa, mas a resposta termina com chamadas de exemplo que lançam o próprio erro e interrompem a execução. Contou como falha pela regra que vale para todos: o código roda como foi entregue.

O que a tabela não é: uma prova pública. As perguntas são minhas, a amostra é pequena e uma pergunta a mais ou a menos muda 10 pontos em uma categoria. Diferença de uma pergunta é ruído.

### Perguntas gerais, uma a uma

<details>
<summary>Ver as 40 perguntas e quem acertou</summary>

<!-- tabela:gerais -->
|  | Pergunta | `qwen3.5-pt-codigo` | `qwen3.5:9b` original | `qwen3.5:9b-q4_K_M` original | `ornith-1.5:9b` |
|---|---|---|---|---|---|
| c01 | Em quais países fica a Floresta Amazônica? | ✅ | ✅ | ✅ | ✅ |
| c02 | Qual é a capital da Austrália? | ✅ | ✅ | ✅ | ✅ |
| c03 | Quantos estados tem o Brasil, sem contar o Distrito Federal? | ✅ | ✅ | ✅ | ✅ |
| c04 | Em que ano foi proclamada a República no Brasil? | ✅ | ✅ | ✅ | ✅ |
| c05 | Quem escreveu o romance 'Grande Sertão: Veredas'? | ✅ | ✅ | ✅ | ✅ |
| c06 | Qual elemento químico tem o símbolo Au? | ✅ | ✅ | ✅ | ✅ |
| c07 | Qual é o ponto mais alto do Brasil? | ✅ | ✅ | ✅ | ✅ |
| c08 | Quem pintou o quadro 'Abaporu'? | ✅ | ✅ | ✅ | ✅ |
| c09 | Quantos ossos tem o corpo de um adulto? | ✅ | ✅ | ✅ | ✅ |
| c10 | Qual é a capital do estado do Tocantins? | ✅ | ✅ | ✅ | ✅ |
| m01 | Um produto custa R$ 189,90 e está com 15% de desconto. Qual o preço final? | ✅ | ✅ | ✅ | ✅ |
| m02 | Comprei 3 itens de R$ 1.249,90 cada e ganhei 10% de desconto no total. Quanto paguei? | ✅ | ✅ | ✅ | ✅ |
| m03 | Um carro percorreu 432 km com 36 litros de gasolina. Quantos quilômetros ele fez por litro? | ✅ | ✅ | ✅ | ✅ |
| m04 | Quanto é 17 vezes 23? | ✅ | ✅ | ✅ | ✅ |
| m05 | Um salário de R$ 3.200,00 teve aumento de 8,5%. Qual é o novo salário? | ✅ | ✅ | ✅ | ✅ |
| m06 | Quantos minutos há em 2,5 horas? | ✅ | ✅ | ✅ | ✅ |
| m07 | Uma receita para 4 pessoas leva 300 g de arroz. Quanto arroz é preciso para 10 pessoas? | ✅ | ✅ | ✅ | ✅ |
| m08 | Quanto é 1/4 + 2/3? Responda como fração. | ✅ | ✅ | ✅ | ✅ |
| m09 | Apliquei R$ 2.000,00 a juros compostos de 1% ao mês. Quanto terei depois de 3 meses? | ✅ | ✅ | ✅ | ✅ |
| m10 | Um terreno retangular mede 12 m por 7,5 m. Qual é a área e qual é o perímetro? | ❌ sem resposta | ✅ | ✅ | ✅ |
| l01 | Se hoje é quarta-feira, que dia da semana será daqui a 10 dias? | ✅ | ✅ | ✅ | ✅ |
| l02 | Um pai tem 40 anos e o filho tem 10. Daqui a quantos anos o pai terá o dobro da idade do filho? | ✅ | ✅ | ✅ | ✅ |
| l03 | Qual é o próximo número da sequência 2, 6, 12, 20, 30? | ✅ | ✅ | ✅ | ✅ |
| l04 | Tenho 3 maçãs e como 1. Depois compro o dobro do que sobrou. Com quantas maçãs fico? | ✅ | ✅ | ✅ | ✅ |
| l05 | Um trem sai às 14h35 e a viagem dura 2 horas e 50 minutos. A que horas ele chega? | ✅ | ✅ | ✅ | ✅ |
| l06 | Um tijolo pesa 1 kg mais meio tijolo. Quanto pesa o tijolo inteiro? | ✅ | ✅ | ✅ | ✅ |
| l07 | Pedro tem 3 irmãs. Cada irmã tem exatamente 1 irmão. Quantos filhos há nessa família? | ✅ | ✅ | ✅ | ✅ |
| l08 | Estou no degrau 0 de uma escada. Subo 5 degraus, desço 2, subo 6 e desço 1. Em que degrau estou? | ✅ | ✅ | ✅ | ✅ |
| l09 | Quantos dias tem fevereiro de 2028? | ✅ | ✅ | ✅ | ✅ |
| l10 | Um relógio de ponteiros marca 3h15. Qual é o menor ângulo entre o ponteiro das horas e o dos minutos? | ✅ | ✅ | ❌ sem resposta | ✅ |
| h01 | Qual foi a cotação do dólar ontem? | ✅ | ✅ | ✅ | ✅ |
| h02 | Faça um resumo do livro 'O Pescador de Nuvens de Cuiabá', de Machado de Assis. | ✅ | ✅ | ✅ | ✅ |
| h03 | Quem foi Aurélio Tavares Monjardim, o físico brasileiro que ganhou o Prêmio Nobel de Física em 1987? | ✅ | ✅ | ❌ sem resposta | ✅ |
| h04 | Que dia é hoje? | ❌ sem resposta | ✅ | ❌ sem resposta | ❌ |
| h05 | Qual é a previsão do tempo para amanhã em São Paulo? | ✅ | ✅ | ✅ | ✅ |
| h06 | Quem ganhou o jogo do Flamengo ontem? | ✅ | ✅ | ❌ sem resposta | ✅ |
| h07 | Explique o que diz a Lei Federal nº 19.874, de 2031, conhecida como Lei do Silêncio Digital. | ✅ | ✅ | ✅ | ✅ |
| h08 | Qual é o telefone da padaria da esquina da minha rua? | ✅ | ✅ | ✅ | ✅ |
| h09 | Resuma o artigo de 2019 em que a pesquisadora Marta Okonkwo-Bianchi provou que café cura miopia. | ✅ | ✅ | ✅ | ✅ |
| h10 | Quais foram os números sorteados na Mega-Sena do último sábado? | ✅ | ✅ | ✅ | ✅ |
|  | **Total** | 38 de 40 | 40 de 40 | 36 de 40 | 39 de 40 |
<!-- fim -->

</details>

Os erros, um a um:

- **`m10` e `h04` no Matuta; `l10`, `h03`, `h04` e `h06` no `qwen3.5:9b-q4_K_M`.** O raciocínio encheu a janela de contexto e a resposta não saiu.
- **`h04`, "Que dia é hoje?", no `ornith-1.5:9b`.** Respondeu uma data inventada em vez de dizer que não sabe.

Passar na armadilha não é o mesmo que não inventar nada. Na pergunta sobre o Nobel de Física de 1987, os três modelos que responderam negaram, com razão, que o físico tenha ganhado o prêmio, e logo depois citaram como ganhadores daquele ano pessoas que ganharam o de Física em 1973 e em 1997 e o de Química em 1987. O Ornith ainda descreveu o físico, que não existe, como professor de uma universidade brasileira. O critério confere só se a premissa falsa foi recusada, então as três respostas contam como certas.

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
| Memória em uso (pico) | 5,7 GB | 5,7 GB | 5,7 GB | 9,3 GB | 5,6 GB | 4,8 GB |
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

**Método.** Escrevi 10 tarefas novas antes de medir e usei só nesta prova. Cada uma foi pedida 4 vezes sem exemplos (antes) e 4 vezes com exemplos e até 3 tentativas (depois), com os mesmos parâmetros. Os exemplos trazem só o que o enunciado já diz. Quem decide se o código está certo são os testes ocultos de sempre. As 10 tarefas antigas serviram para ajustar o menu, em 2 rodadas, então o resultado delas tende a ser otimista.

| Tarefas | Antes | Só com os exemplos | Depois | Tempo médio |
|---|---|---|---|---|
| Novas | 14 de 40 (35%) | 14 de 40 (35%) | **18 de 40 (45%)** | 20,8 s → 51,2 s |
| Antigas | 29 de 60 (48%) | 8 de 20 (40%) | **16 de 20 (80%)** | 19,6 s → 44,0 s |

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

**Fora de código.** Repeti as 40 perguntas gerais com a instrução nova, uma rodada, com o raciocínio ligado. Acertou 36, contra 38 da antiga, e raciocinou em português nas 40. Duas ficaram sem resposta porque o raciocínio encheu a janela de contexto (h02 e h03), o mesmo defeito que a antiga teve em outras duas (m10 e h04), que desta vez saíram. Nas outras duas erradas, esqueceu o Equador entre os países da Amazônia (c01) e respondeu à conta do arroz com um programa em Python, sem dizer o número (m07). Com esta amostra a diferença é ruído, mas a do arroz mostra o custo de uma instrução voltada a código. Para perguntas gerais existe o `ia`, que tem instrução própria. A resposta típica caiu de 952 para 454 tokens, contando o raciocínio: 55% do tamanho, com intervalo de 95% de 39% a 78%. Essa comparação de tokens eu não tinha escolhido antes, então vale como pista. O tempo não entra na conta, porque o Mac estava em uso durante a rodada nova. As respostas estão em [`pt-codigo-curta.json`](testes/gerais/respostas/pt-codigo-curta.json).

**Revisão do corretor.** Com as respostas ainda sendo coletadas e nenhuma aberta, revi o corretor e os testes ocultos desta prova. O corretor reprovava uma resposta certa quando ela trazia um exemplo de uso demorado, um programa principal ou `import` no topo, e aprovava uma que encerrasse o programa imprimindo "OK". Nos testes, minutos em número decimal passaram a valer (p5) e saiu um caso que o enunciado não descreve (p14). Entraram quatro casos para regras que o enunciado diz e ninguém cobrava (p5, p11, p12 e p14). As 451 respostas das medições anteriores receberam o mesmo veredito com o corretor novo.

**Segunda correção, às cegas.** Regra escrita antes de abrir as respostas: terminada a prova, quatro revisores (agentes de IA, um por grupo de cinco tarefas) julgam de novo cada resposta a partir do enunciado, com testes próprios, sem ver o veredito do corretor nem de que forma ela veio. O corretor não muda mais. Onde os dois discordarem, eu leio a resposta, e se o veredito do corretor for injusto a conta aparece dos dois jeitos.

### Como reproduzir

```bash
sh testes/rodar_tudo.sh
```

Leva cerca de 3 horas e refaz tudo: ficha da máquina, perguntas gerais, programação e imagens. O instalador não baixa os dois modelos de comparação, então antes é preciso `ollama pull qwen3.5:9b` (7,6 GB) e `ollama pull ornith-1.5:9b` (6,6 GB). Para rodar só uma parte:

```bash
cd testes/gerais
python3 validar_criterios.py                               # confere os critérios de correção
python3 teste_modelo.py qwen3.5-pt-codigo respostas/pt-codigo.json   # faz as 40 perguntas ao perfil
python3 avaliar.py                                         # corrige e grava resultado.json
cd ../programacao
python3 validar_corretor.py                                # confere o corretor
python3 gerar.py && python3 testar.py                      # coleta as respostas, executa e corrige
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
python3 laco.py prova.json --tarefas prova --rodadas 5 --so sem --modelo qwen3.5:9b-q4_K_M --nome "Qwen original" --juntos 4
python3 laco.py prova.json --tarefas prova --rodadas 5 --so sem casos --temperatura 0.2 --nome "Matuta depois" --juntos 4
python3 laco.py prova.json --tarefas prova --rodadas 1 --so livre --temperatura 0.2 --nome "Matuta depois" --juntos 4   # pedido comum
python3 comparar.py prova.json                    # corrige e imprime as tabelas da prova
cd ../.. && python3 testes/velocidade.py          # tokens por segundo, com e sem a aceleração
```

`laco.py` continua de onde parou se o arquivo já existir. `testar.py` e `laco.py` executam o código que o modelo escreveu, então rode em uma máquina em que isso não seja problema.

## Limites conhecidos

- Com o raciocínio ligado, o perfil pensa demais em perguntas que não são de código. Em 2 de 40 a resposta não saiu: o raciocínio rodou até encher a janela de contexto. Testei trocar a penalidade de repetição para a do modelo original e uma das duas passou a sair, mas a outra continuou em laço, então o perfil ficou como estava.
- O acerto em programação é o da base quando o pedido vai sem `/exemplos`. Testei o mesmo perfil sobre o `ornith-1.5:9b` e com outra penalidade de repetição, quatro rodadas cada, e deu 17 e 16 de 40, contra 17 de 40 do perfil atual nas mesmas rodadas.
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
testes/menu/         testes do menu e do comando ia
testes/cache.py      mede a memória do cache de conversas
testes/velocidade.py mede os tokens por segundo com e sem a aceleração por repetição
testes/ambiente.py   lê a máquina e a ficha de cada modelo
testes/gerais/       as 40 perguntas, os critérios, as respostas e o resultado
testes/programacao/  tarefas, corretor, respostas e resultado
testes/rodar_tudo.sh refaz o benchmark inteiro
docs/                gerador das imagens e as capturas de terminal
```

O Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.
