# Guia do Matuta

Tudo o que o Matuta faz, como funciona por dentro e o que ele não faz bem.

## O que tem aqui

- **`matuta-gemma`**: o perfil. Usa o Gemma 4 12B em GGUF Q4_K_M (7,1 GB em disco), na conversão da Unsloth, e gera cerca de 18 tokens por segundo num Mac M6 de 16 GB.
- **Menu de programação**: abre com `ollama run matuta-gemma` e deixa anexar arquivos do projeto, buscar trechos e rodar os testes para mandar o resultado junto com a pergunta.
- **App**: a janela do Matuta em Mac, Windows e Linux, com os modos Conversar, Navegador e, no Mac, Mac. Veja [o app](app.md).
- **`ia`**: chat de terminal para perguntas rápidas, com o pensamento em português, em cinza, antes da resposta. Usa os mesmos pesos, com uma instrução geral em vez da de programação. Não entrou no benchmark.

## Instalação

Precisa do Ollama aberto e de Python 3. Node só é necessário para rodar os testes de JavaScript.

```bash
git clone https://github.com/realcaldeira/matuta.git
cd matuta
python3 scripts/instalar.py
```

O instalador baixa o Gemma 4 12B (7,1 GB) do Hugging Face, confere a assinatura do arquivo, cria o perfil, copia o menu para `~/Library/Application Support/MatutaGemma` e põe em `~/.local/bin` o comando `ia` e um atalho chamado `ollama`, que abre o menu quando você pede o perfil e repassa todo o resto ao Ollama. Se já houver um `ia` ou um `ollama` de outra origem nessa pasta, ele fica guardado com `.antes` no nome. Durante a instalação o disco precisa de uns 15 GB livres. O arquivo baixado é apagado no fim. Para voltar a uma versão anterior, rode o instalador a partir dela.

## Uso

```bash
ollama run matuta-gemma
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
| `/memoria economica` | no motor Rust, limita o contexto a 4.096 tokens; `/memoria auto` volta ao padrão |
| `/exemplos` | recebe exemplos do resultado esperado, executa o código da resposta e devolve o erro ao modelo (veja abaixo) |
| `/casos sim` | o modelo sugere os casos de teste a partir do pedido, você diz quais estão certos, e o código tem de passar neles |
| `/tentativas 3` | quantas vezes o modelo pode tentar com `/exemplos` ou `/casos`, de 1 a 4 |
| `/pensar sim` | liga o raciocínio, que aparece em português antes da resposta |
| `/pensar auto` | liga o raciocínio só em conta e dedução, e responde o resto direto. Conta com duas ou mais porcentagens usa o raciocínio em qualquer modo |
| `/revisao sim` | liga uma segunda passada de revisão, que vem desligada ([veja por quê](resultados.md#programação-tarefa-a-tarefa), medido na versão anterior) |
| `/motor rust` | responde pelo motor em Rust, e `/motor ollama`, pelo Ollama ([veja abaixo](#motor-em-rust)) |
| `/config` | mostra todas as opções |

<img src="img/terminal-menu.svg" alt="Terminal com o menu de programação: depois de /pensar sim, o raciocínio aparece em português antes da resposta" width="820">

No `ia`, `/pensar` liga e desliga o raciocínio (desligado responde bem mais rápido), `/limpar` começa outra conversa e `/sair` fecha.

<img src="img/terminal.svg" alt="Terminal com o comando ia: o pensamento aparece em português, seguido da resposta" width="820">

As duas capturas são da versão anterior, com o Qwen. A tela é a mesma.

## Como funciona

O menu e o perfil são deste projeto. Os pesos são os do Gemma 4 12B, sem treino novo. Tudo roda no seu Mac, sem internet.

### Pensamento em português

Pedir na instrução de sistema não bastou: o raciocínio saía misturado ou inteiro em inglês. O que resolveu foi começar o pensamento por ele. O modelo continua o texto no idioma em que o texto começa, então o prompt já abre o bloco de raciocínio com "Certo, vou pensar em português do Brasil, passo a passo. Primeiro," e ele segue daí. Como o perfil abre o bloco, o Ollama não separa o raciocínio da resposta: o menu e o `ia` fazem essa separação na marca `<channel|>`.

No Ollama isso esbarra em um detalhe: o `gemma4` vem com um montador de prompt embutido, que ignora o `TEMPLATE` do Modelfile, e não existe opção para desligá-lo. O instalador regrava a configuração do perfil sem esse campo ([`menu/codigo.py`](../menu/codigo.py), função `tirar_renderer`, usada pelo instalador e pelo `/aplicar`). O modelo original e os pesos não são tocados. O comando `ia` chega ao mesmo resultado por outro caminho: monta o prompt por conta própria e chama a API em modo bruto.

### Perfil de programação

O menu pode regravar o `matuta-gemma` com as opções escolhidas, e nessa hora só a instrução e os parâmetros mudam. Para o raciocínio em português sobreviver a isso, o perfil é recriado a partir dele mesmo, o que mantém o formato do prompt. Esse formato está em [`menu/Modelfile.codigo`](../menu/Modelfile.codigo) e reproduz o do Gemma 4, com as chamadas de ferramenta.

### Instrução de sistema

A do perfil, no mesmo arquivo, pede que o modelo responda em português, escreva comentários e nomes novos em inglês, copie sem traduzir os nomes que o pedido já traz, mantenha as APIs do projeto, siga o formato pedido, responda a um pedido de código com o código e uma ou duas frases de explicação, proponha a menor mudança que resolve um defeito e não invente arquivos nem bibliotecas. Uma versão antiga, ainda com o Qwen, mandava também conferir cada requisito, simular o código e, quando coubesse, juntar um teste de regressão. Num pedido comum, o perfil com aquela instrução e temperatura 0,6 escrevia sete vezes mais do que o atual, sem acerto maior ([veja a medição](estudo.md#instrução-curta-temperatura-baixa-e-casos-sugeridos)). Testes e exemplos de uso agora só vêm quando você pede. A do `ia` é geral: responder primeiro o que foi perguntado, dizer que não sabe em vez de inventar, lembrar que está offline e usar o padrão brasileiro para valores e datas.

### Exemplos

Com `/exemplos`, quem pede escreve o que o código tem de dar, uma linha por caso, e termina com `/fim`:

```
/exemplos
parse_duracao('45m') -> 2700
parse_duracao('5x') -> erro ValueError
/fim
```

Em Java, o exemplo é uma chamada de método `static` com argumentos `int`, como `Gcd.of(12, 18) -> 6`, com resultado `int`, `true`, `false` ou `erro ArithmeticException`. É preciso um JDK. Exemplos em outro formato vão para o modelo, mas não são executados.

O menu manda os exemplos junto do pedido, mostra o código, pede autorização e executa. Se algum exemplo falhar, o modelo recebe o erro e tenta de novo, até 3 vezes. O código roda sem rede, por no máximo 10 segundos, e só consegue gravar em uma pasta temporária. Também não abre sites nem outros apps e não encerra o que já está aberto. Ele ainda consegue ler os arquivos do usuário, então vale olhar antes de autorizar. A pergunta só aceita o que você digitar depois que ela aparece. Um texto sem aspas, como em `romano(4) -> IV`, também vale. Um número com vírgula, como `7,5` ou `1.234,56`, vale como número e como texto. Se a resposta traz só a função que mudou, ela roda junto com o arquivo anexado ou o código que você colou. Se a resposta parar no limite de tamanho, os exemplos ficam guardados para você repetir a pergunta.

### Casos sugeridos

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/casos-escuro.svg">
  <img src="img/casos-claro.svg" alt="Você confirma os testes que o modelo sugeriu, o modelo escreve o código e o menu executa, se você autorizar. Se passa, a resposta sai. Se falha, o erro volta para o modelo, até 3 tentativas." width="100%">
</picture>

Com `/casos sim` você nem precisa escrever exemplos. O modelo lê o pedido e propõe até 10 casos. O menu joga fora os que têm erro de sintaxe e os que não chamam a função pedida. O resto aparece numerado, e você diz quais estão certos:

```
/casos sim
Escreva em Python a função dobro(x), que devolve o dobro de um número.

  1  dobro(3) -> 6
  2  dobro(-1) -> -2
  3  dobro(0) -> 1
Quais estão certos? [números, t = todos, Enter = nenhum] 1 2
```

Só os confirmados entram no pedido e valem no laço. A confirmação não é enfeite: o modelo erra parte dos resultados esperados, e um caso errado faria o laço "corrigir" código que estava certo. Você não precisa dizer a linguagem nem o nome da função. Antes de sugerir, o menu pergunta ao próprio modelo o que ele entendeu, em uns 2,5 segundos, e mostra na tela, como em "Pensando em casos de teste para dobro, em Python…". Em uma continuação, como "arredonda pra cima", vale a função da conversa, e com `/arquivo`, a do arquivo. Se houver mais de uma, ele pede o nome. Se não é o que você pediu, aperte Enter sem escolher caso nenhum. O menu sabe executar Python, JavaScript, TypeScript e, em Java, métodos `static` com argumentos `int`: nos outros casos a resposta sai normalmente, sem conferência.

### Temperatura

Com `/temperatura auto`, que é o padrão, o menu usa 0,2 com o raciocínio desligado e 0,6 com ele ligado, que é a do perfil. Os dois valores foram escolhidos em medições com o Qwen. Um número escolhido por você vale nos dois casos. O pedido feito direto na linha de comando segue a mesma regra. Para sugerir casos de teste o menu usa sempre 0,6 e uma penalidade de presença de 1, porque com temperatura baixa o modelo repetia o mesmo caso. Para corrigir o código depois de um erro a temperatura não fez diferença: nas tarefas de ajuste, 0,2 e 0,6 consertaram 8 de 21 respostas cada uma. Ficou 0,2, que escreve um pouco menos.

### Resposta ao vivo

O menu mostra o texto enquanto o modelo escreve, então a leitura começa em segundos e dá para interromper com Ctrl+C uma resposta que tomou o caminho errado. A pergunta e o trecho que já saiu continuam na conversa, então basta dizer o que mudar. Uma resposta que para no limite de tamanho também fica: peça para continuar. Com `/exemplos`, `/casos sim` ou `/revisao sim` a resposta só aparece pronta, porque até o fim ela ainda pode mudar.

### Motor em Rust

O menu pode responder por um motor próprio, escrito em Rust sobre o llama.cpp ([`prototipo/`](../prototipo)), no lugar do Ollama. Os pesos, a instrução e o formato do prompt são os mesmos. Sozinho, ele empata com o Ollama (17,2 contra 17,4 tokens por segundo em 100 pedidos). Com o auxiliar MTP do Gemma, um arquivo de 465 MB, ele chega a 37,8 e acerta o mesmo (78 contra 77 em 100). O auxiliar propõe tokens e o Gemma confere cada um. Às vezes o texto sai um pouco diferente, porque conferir vários tokens juntos muda o arredondamento quando duas palavras estão quase empatadas.

Para usar, instale o Rust e o llama.cpp (`brew install rust llama.cpp`), rode `python3 scripts/instalar.py --mtp`. Com o auxiliar instalado o menu já abre no motor em Rust, a não ser que você tenha salvado outro motor. Sem o `--mtp`, ele fica em `/motor rust`. Se o motor falhar antes da primeira palavra, o menu avisa e o Ollama responde aquele pedido.

- **Depois de atualizar o llama.cpp**, rode o instalador de novo. O motor se recusa a abrir com uma versão diferente daquela em que foi compilado, e o menu volta ao Ollama.
- **Memória econômica.** Com `/memoria economica` o auxiliar não é carregado.
- **Memória.** Além dos pesos, o motor usa cerca de 2,2 GB em uma conversa de 6 mil tokens. Ele sai depois de 2 minutos parado. Ao abrir, ele tira o Matuta da memória do Ollama, porque os dois juntos não cabem em 16 GB.
- **O que continua no Ollama:** o `ia`, a pergunta feita direto na linha de comando e os outros apps que usam o perfil.

### Memória e velocidade

Dois ajustes pesam em 16 GB. Por padrão o Ollama segura o modelo carregado por 5 minutos depois de cada uso, e guarda até 8 GB de conversas anteriores para não reler o texto delas. O [`mac/local.ollama.keepalive.plist`](../mac/local.ollama.keepalive.plist) baixa para 2 minutos e 512 MB a cada login. Os números desta parte foram medidos com o Qwen. Medido com oito conversas de 5,4 mil tokens ([`testes/cache.py`](../testes/cache.py)), o processo do modelo passou de 3,8 GB para 1,9 GB, sem contar os pesos. Em troca, voltar a uma conversa anterior custa uns 8 segundos de releitura. Na conversa atual nada muda.

O mesmo arquivo liga a aceleração por repetição do motor do Ollama (`LLAMA_ARG_SPEC_TYPE=ngram-simple`). Quando um trecho da conversa se repete, como ao reescrever um código para corrigir uma linha, o motor propõe o trecho inteiro e só confere se é o que o modelo escreveria. Em 13 correções feitas pelo menu ([`testes/velocidade.py`](../testes/velocidade.py)), a escrita passou de 23,9 para 41,9 tokens por segundo. Foi mais rápida nas 13, de 1,1 a 3,4 vezes. Um código escrito do zero sai na mesma velocidade, uns 24 tokens por segundo. O texto nem sempre sai igual ao do modo normal, porque conferir vários tokens juntos muda o arredondamento das contas: foi idêntico em 7 das 13 correções. Passaram nos testes ocultos 5 com o ajuste e 4 sem ele. As provas de programação [do estudo](estudo.md) rodaram sem ele. **Os três ajustes valem para todos os modelos do Ollama, não só para o Matuta.** Para instalar:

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

## Limites conhecidos

- O pedido de uma função `paraCamel` sai como `forCamel`. O Gemma puro faz o mesmo, e a instrução de não traduzir nomes não resolveu. Confira os nomes.
- Outros apps podem usar o perfil com ferramentas, pela API do Ollama. Prefira o raciocínio desligado (`think: false`): ligado, o pensamento vem no texto da resposta, junto da chamada.
- Chamado fora do menu e do `ia`, com raciocínio, o perfil devolve o pensamento junto da resposta, separado por `<channel|>`.
- Cinco das 20 tarefas da prova continuam abaixo da metade dos acertos: `p5_minutos`, `p10_modelo`, `p13_diferenca`, `p17_truncar` e `p19_camel`.
- Nos exemplos do menu, a comparação de números é exata: `soma(0.1, 0.2) -> 0.3` reprova o código certo, que dá 0,30000000000000004. Escreva `round(soma(0.1, 0.2), 2) -> 0.3`.
- O menu não executa componente nem hook de React, Vue e afins, que precisam de uma tela, nem TypeScript com `enum` ou `namespace`. Objetos com campos privados (`#saldo`) não são comparados: confira pelo que um método devolve.
- O código dos exemplos roda sem teclado e sem rede. Uma resposta certa que chama `input()` ou abre um servidor fora de uma função é reprovada.
- Cada caso sugerido começa do zero. Com uma função que guarda estado, como `proximo_id()`, escreva a sequência em `/exemplos`, que roda as linhas no mesmo programa.
- Os critérios de correção conferem só o fato pedido. Um detalhe a mais que a resposta traga, como uma altitude ou uma data, não é conferido.
- O instalador mexe em arquivos internos do Ollama para tirar o montador de prompt. Testado na versão 0.40.26, e uma atualização pode mudar o formato.
- Só testei neste Mac. O atalho do menu usa o Python em `~/.local/bin/python3` ou, sem ele, o `python3` do `PATH`.
