# Como reproduzir

> Este documento descreve a versão anterior do Matuta, feita sobre o Qwen3.5 9B. Os números da versão atual, sobre o Gemma 4 12B, estão no [README](../README.md).

Os comandos para refazer cada medida, na pasta do projeto.

```bash
sh testes/rodar_tudo.sh
```

Leva cerca de 3 horas e refaz a ficha da máquina, a memória, as perguntas gerais, a programação da medição anterior e as imagens. A prova de 20 tarefas, a velocidade e as tabelas de [resultados.md](resultados.md) são à parte, mais abaixo. O instalador não baixa os dois modelos de comparação, então antes é preciso `ollama pull qwen3.5:9b` (7,6 GB) e `ollama pull ornith-1.5:9b` (6,6 GB). Também dá para rodar só uma parte. As perguntas gerais conferem os critérios, fazem as 40 perguntas ao perfil e corrigem:

```bash
cd testes/gerais
python3 validar_criterios.py
python3 teste_modelo.py qwen3.5-pt-codigo respostas/pt-codigo-atual.json
python3 avaliar.py
cd ../..
```

A programação da medição anterior confere o corretor, coleta as respostas, executa e corrige. Ela mede o perfil que estiver instalado, e as figuras chamam o resultado de "versão de antes". Para repetir aquela medição, instale primeiro o perfil do commit `50e8922`. A última linha refaz as imagens e as tabelas de [resultados.md](resultados.md):

```bash
cd testes/programacao
python3 validar_corretor.py
python3 gerar.py && python3 testar.py
cd ../.. && python3 docs/graficos.py && python3 docs/graficos.py --resultados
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

O `laco.py` com `--so livre` faz o pedido comum, e o `comparar.py` corrige e imprime as tabelas. Com `--placar`, ele grava as contagens que as figuras da comparação usam. As respostas da minha prova estão em [`prova.json`](../testes/programacao/prova.json), e `python3 testes/programacao/comparar.py testes/programacao/prova.json` refaz as contas sem chamar o modelo. Para a forma "Matuta antes", instale o perfil do commit `50e8922`, que tem a instrução antiga, volte o código para esta versão e rode o primeiro `laco.py` com `--modelo qwen3.5-pt-codigo --nome "Matuta antes"`. O pedido comum do Qwen e do Matuta antes é o `laco.py` com `--so livre`, com o modelo e o nome deles, sem `--temperatura`. O Ornith é igual ao Qwen, com `--modelo ornith-1.5:9b --nome Ornith`. As respostas dele estão em [`prova-ornith.json`](../testes/programacao/prova-ornith.json), e o `comparar.py` aceita os arquivos juntos: `comparar.py prova.json prova-omnicoder.json prova-ornith.json`.

A velocidade, com e sem a aceleração por repetição, tem um programa próprio, de uns 9 minutos com o Mac parado. A minha medida está em [`velocidade.json`](../testes/velocidade.json):

```bash
python3 testes/velocidade.py
```

O [motor em Rust](guia.md#motor-em-rust) se mede com os mesmos programas, depois de compilado em `menu/matuta`:

```bash
bash prototipo/build.sh "$PWD/menu/matuta"
python3 testes/velocidade.py minha-velocidade.json --modos ngram-simple rust
cd testes/programacao && python3 laco.py minha-prova-rust.json --rust --tarefas prova --rodadas 5 --so sem --temperatura 0.2 --nome "Matuta no motor Rust" && python3 testar.py minha-prova-rust.json; cd ../..
```

O tempo das perguntas de uma conversa, no motor e no Ollama, leva uns 3 minutos:

```bash
python3 testes/conversas.py minhas-conversas.json
```

A memória dos modelos, todos carregados do mesmo jeito, leva cerca de um minuto:

```bash
python3 testes/memoria.py qwen3.5-pt-codigo qwen3.5:9b-q4_K_M
```

`laco.py` continua de onde parou se o arquivo já existir. `testar.py`, `laco.py` e `comparar.py` executam o código que o modelo escreveu, então rode em uma máquina em que isso não seja problema.
