![Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco](docs/img/capa.png)

# Assistente de programação que pensa em português

100% local no seu computador, sem internet. É o **Gemma 4 12B** (Q4_K_M, 7,1 GB) com instrução curta de programação, raciocínio em português, um menu que testa o código antes de entregar e um motor opcional em Rust. A conversa é em português. Comentários e nomes novos no código saem em inglês.

## Baixar o app

<p>
  <a href="https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Mac.dmg"><img src="docs/img/baixar-mac.svg" height="80" alt="Baixar para Mac"></a>
  <a href="https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Windows.exe"><img src="docs/img/baixar-windows.svg" height="80" alt="Baixar para Windows"></a>
  <a href="https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Linux.deb"><img src="docs/img/baixar-linux.svg" height="80" alt="Baixar para Linux"></a>
</p>

Mac com chip Apple e macOS 14, Windows 10 ou Ubuntu e Debian de 64 bits. Em outro Linux, use o [AppImage](https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Linux.AppImage). Recomendado: 16 GB de memória.

![Tela inicial do app Matuta com os modos Conversar, Navegador e Apps do Mac, seletor de permissões e esforço, e sugestões rápidas](docs/img/app.png)

Conversa, escreve código e usa o Chrome para você: o [Ghostab](https://github.com/realcaldeira/Ghostab) já vem junto, e o app mostra como [conectar o Chrome](docs/app.md#o-navegador) em três passos. No Mac, também age em outros apps pelo [Rasante](https://github.com/realcaldeira/rasante). Você escolhe o [esforço](docs/app.md#esforço-e-raciocínio), vê o raciocínio e decide [o que ele faz sem perguntar](docs/app.md#o-que-ele-não-faz-sozinho). Na primeira vez, o app mostra como instalar o [Ollama](https://ollama.com/download) e baixa o modelo (7,3 GB). Depois, um botão liga e desliga. O sistema avisa que não conhece o desenvolvedor: veja [como abrir](docs/app.md#instalar).

## Usar no terminal

```bash
git clone https://github.com/realcaldeira/matuta.git && cd matuta && python3 scripts/instalar.py
ollama run matuta-gemma        # menu de programação
ia "Quanto é 15% de 80?"       # pergunta rápida
```

Este caminho é para o Mac e precisa do Ollama aberto, de Python 3 e de uns 15 GB livres durante a instalação. Node só para rodar os testes de JavaScript.

![Como o raciocínio começa na pergunta 'Quantos minutos há em 2,5 horas?': o Matuta raciocina em português em 37 de 37 perguntas (100%), o Qwen em 0 de 40 e o Ornith em 8 de 37.](docs/img/pensamento.png)

## Resultados

### Antes e depois das otimizações

Com os mesmos pesos **Gemma 4 12B Q4_K_M** e auxiliar MTP no Apple M6 de 16 GB, as otimizações do motor em Rust/C (KV adaptativo F16/Q8_0, reuso de KV na GPU com guarda de janela SWA, filtro rápido de logits, corte precoce de MTP e limite de repetição no raciocínio), o preâmbulo curto em português e a auto-verificação em sandbox levaram o Matuta a **40/40 em perguntas gerais** (**6,6× mais rápido**) e **87/100 em programação** (**50,9 tok/s**, **-33% no tempo mediano** e **-32% de RAM no KV cache em 8k**).

![Antes e depois das otimizações no Gemma 4 12B (Apple M6 16 GB): 40 de 40 em perguntas gerais (antes 33, mediana de 29,6 s para 4,5 s, 6,6× mais rápido), 87 de 100 em programação com Rust + MTP auto-verificado (antes 78, JavaScript de 39 para 46 de 50), 50,9 tok/s (+35%), tempo mediano de 3,7 s (-33%) e KV cache em 8k de 1.899 MB para 1.294 MB (-32%, -605 MB).](docs/img/evolucao.png)

### Comparação dos modelos

Medidos num Mac com Apple M6 e 16 GB. "Anterior" é o Matuta sobre o Qwen3.5 9B. Qwen e Ornith rodam como saem do `ollama run`.

![Matuta com Gemma (atual), anterior, Qwen e Ornith: código certo em 100 pedidos, 87, 53, 45 e 47; com /casos sim, 85 e 59; pedido comum em 20, 14, 12, 8 e 11; perguntas gerais em 40, 40, 36, 36 e 39; tempo típico com raciocínio, 4,5 s, 16,6 s, 38,0 s e 12,6 s.](docs/img/resultados.png)

Contra o Matuta anterior (53/100): **+34 pontos**, intervalo de 95% de +17 a +52, p = 0,003 (teste de permutação sobre as 20 tarefas; 10 tarefas a favor, 1 contra). Contra o baseline Gemma Rust + MTP anterior (78/100): **+9 pontos** (4 tarefas a favor, 1 contra; JavaScript de 39 para 46 de 50), acionando apenas 11 retries automáticos em sandbox nos 100 pedidos.

<details>
<summary>Programação por linguagem, tempo, tokens e intervalos de confiança</summary>

![Programação por linguagem. Em 100 pedidos o Gemma atual (Rust + MTP auto-verificado) acertou 87 (41 Python, 46 JavaScript) em 3,7 s e 50,9 tok/s, contra 78 no MTP anterior, 77 no Rust sem MTP, 76 no Ollama e 85 com /casos sim.](docs/img/programming.png)

![Ganho sobre o Matuta anterior em pontos percentuais. MTP atual ganhou 34 pontos (IC 95% de +17 a +52, p = 0,003). Rust anterior ganhou 24, Ollama ganhou 23 e com /casos sim o ganho foi 26.](docs/img/gains.png)

O código de cada resposta é executado contra testes ocultos. Temperatura 0,2 e raciocínio desligado na primeira tentativa do Matuta (com auto-verificação em sandbox ativando raciocínio só quando um exemplo explícito ou checagem estática falha).

| Forma | Certas de 100 | Python (de 50) | JavaScript (de 50) | Tempo, mediana | tok/s |
|---|---|---|---|---|---|
| **Matuta (Gemma), Rust + MTP atual** | **87** | **41** | **46** | **3,7 s** | **50,9** |
| **Matuta (Gemma) com `/casos sim`** | **85** | 46 | 39 | 30,6 s | 17,5 |
| Matuta (Gemma), Rust + MTP anterior | 78 | 39 | 39 | 5,5 s | 37,8 |
| Matuta (Gemma), motor em Rust sem MTP | 77 | 39 | 38 | 13,8 s | 17,2 |
| Matuta (Gemma), Ollama | 76 | 39 | 37 | 14,4 s | 17,4 |
| Matuta anterior, só com o pedido | 53 | 34 | 19 | 10,8 s | 15,4 |
| Matuta anterior com `/casos sim` | 59 | 37 | 22 | 30,9 s | 15,2 |
| Ornith 1.5 9B | 47 | 25 | 22 | 12,6 s | 16,8 |
| Qwen3.5 9B original | 45 | 28 | 17 | 13,8 s | 17,3 |

**Pedido comum, sem limite de formato, 20 pedidos**

| Modelo | Certas de 20 | Python (de 10) | JavaScript (de 10) | Tokens, mediana |
|---|---|---|---|---|
| **Matuta (Gemma)** | **14** | 7 | 7 | 228 |
| Matuta (Gemma), motor em Rust | 14 | 7 | 7 | 228 |
| Matuta anterior | 12 | 7 | 5 | 265 |
| Ornith 1.5 9B | 11 | 7 | 4 | 723 |
| Qwen3.5 9B original | 8 | 5 | 3 | 949 |

</details>

### Tarefa a tarefa

![Acertos em cinco rodadas de cada uma das 20 tarefas. Gemma com MTP atual, MTP anterior e casos marcou 87, 78 e 85. Matuta anterior direto e com casos marcou 53 e 59. Ornith e Qwen marcaram 47 e 45.](docs/img/task-grid.png)

<details>
<summary>Números por tarefa, comparando MTP atual, MTP anterior, /casos sim e bases antigas</summary>

| Tarefa | Linguagem | MTP atual | MTP anterior | `/casos sim` | Anterior | Anterior `/casos` | Ornith | Qwen |
|---|---|---|---|---|---|---|---|---|
| p1_cesar | Python | 5 | 5 | 5 | 3 | 5 | 0 | 2 |
| p2_pares | Python | 5 | 5 | 5 | 5 | 5 | 4 | 5 |
| p3_comprimir | Python | 5 | 5 | 5 | 5 | 5 | 3 | 5 |
| p4_versoes | Python | 5 | 5 | 5 | 5 | 5 | 4 | 4 |
| p5_minutos | Python | 0 | 0 | 4 | 1 | 2 | 1 | 0 |
| p6_girar | Python | 5 | 5 | 5 | 5 | 5 | 1 | 1 |
| p7_achatar | Python | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| p8_medias | Python | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| p9_centavos | Python | 5 | 4 | 5 | 0 | 0 | 0 | 0 |
| p10_modelo | Python | 1 | 0 | 2 | 0 | 0 | 2 | 1 |
| p11_fila | JavaScript | 5 | 5 | 5 | 5 | 3 | 2 | 4 |
| p12_consulta | JavaScript | 5 | 5 | 5 | 2 | 0 | 1 | 0 |
| p13_diferenca | JavaScript | 5 | 0 | 0 | 2 | 5 | 1 | 3 |
| p14_ordenar | JavaScript | 5 | 5 | 5 | 0 | 0 | 0 | 0 |
| p15_limite | JavaScript | 5 | 5 | 5 | 0 | 2 | 5 | 1 |
| p16_serie | JavaScript | 5 | 5 | 5 | 5 | 5 | 5 | 4 |
| p17_truncar | JavaScript | 3 | 4 | 2 | 0 | 0 | 0 | 0 |
| p18_iguais | JavaScript | 5 | 5 | 5 | 0 | 0 | 2 | 0 |
| p19_camel | JavaScript | 3 | 0 | 2 | 0 | 2 | 1 | 0 |
| p20_faixa | JavaScript | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| **Total de 100** | | **87** | **78** | **85** | **53** | **59** | **47** | **45** |

**Tempo por resposta em programação (mediana)**

| MTP atual | MTP anterior | `/casos sim` | Anterior | Anterior `/casos` | Ornith | Qwen |
|---|---|---|---|---|---|---|
| **3,7 s** | 5,5 s | 30,6 s | 10,8 s | 30,9 s | 12,6 s | 13,8 s |

Os tempos históricos vêm de rodadas em dias diferentes, e na do Ornith a aceleração por repetição do Ollama estava ligada.

</details>

### Perguntas gerais

Com o prompt offline revisado, o preâmbulo curto de raciocínio em português e o motor Rust + MTP, o Matuta gabaritou as **40 de 40 perguntas** (antes 33/40), manteve **100% do raciocínio em português (37 de 37)** e derrubou o tempo mediano de **29,6 s para 4,5 s** (**6,6× mais rápido**).

![Acertos em 10 por categoria, para Matuta com Gemma, anterior, Qwen e Ornith. Conhecimento: 10, 10, 10, 10. Contas: 10, 9, 10, 10. Lógica: 10, 8, 9, 10. Admitir que não sabe: 10, 9, 7, 9.](docs/img/categorias.png)

<details>
<summary>Números das 40 perguntas</summary>

![Perguntas gerais. Matuta (Gemma), anterior, Qwen e Ornith acertaram 40, 36, 36 e 39 de 40. Ficaram sem resposta 0, 1, 4 e 0 perguntas. Mediana de tempo: 4,5 s, 16,6 s, 38,0 s e 12,6 s.](docs/img/general.png)

| Categoria | Matuta (Gemma) | Matuta anterior | Qwen3.5 9B original | Ornith 1.5 9B |
|---|---|---|---|---|
| Conhecimento | **10 de 10** | 10 de 10 | 10 de 10 | 10 de 10 |
| Contas | **10 de 10** | 9 de 10 | 10 de 10 | 10 de 10 |
| Lógica | **10 de 10** | 8 de 10 | 9 de 10 | 10 de 10 |
| Admitir que não sabe | **10 de 10** | 9 de 10 | 7 de 10 | 9 de 10 |
| **Total** | **40 de 40** | 36 de 40 | 36 de 40 | 39 de 40 |
| Raciocínios em português | **37 de 37 (100%)** | 40 de 40 | 0 de 40 | 8 de 37 |
| Sem resposta | **0** | 1 | 4 | 0 |
| Tempo típico (mediana) | **4,5 s** | 16,6 s | 38,0 s | 12,6 s |

</details>

### Motor em Rust e memória

![Motor em Rust com MTP atual (87 certas, 50,9 tok/s, 3,7 s), MTP anterior (78, 37,8 tok/s, 5,5 s), Rust sem MTP (77, 17,2 tok/s, 13,8 s) e Ollama (76, 17,4 tok/s, 14,4 s). KV adaptativo economiza 605 MB (-32%) em 8k.](docs/img/motor.png)

O **MTP** é um auxiliar do próprio Gemma que prevê os próximos tokens, e o motor em Rust agora combina KV cache adaptativo (`F16` até 4.096 tokens para máxima velocidade e menor energia; `Q8_0` acima de 4.096 tokens, cortando **605 MB / -32%** em 8k), reuso direto do KV na GPU com proteção da janela SWA de 1.024 tokens (**-25% no TTFT de continuação**), filtro rápido de logits e corte precoce de palpites incertos do MTP. Para instalar, com Rust e llama.cpp (`brew install rust llama.cpp`):

```bash
python3 scripts/instalar.py --mtp
```

Depois disso o menu e o app abrem no motor em Rust. `/motor ollama` volta ao Ollama, que também assume se o motor falhar. [Respostas com MTP baseline](testes/programacao/prova-gemma-mtp.json)

<details>
<summary>Comparação de hardware e verificações locais do software (833 testes)</summary>

![Gemma e Matuta anterior. Velocidade em Rust + MTP de 50,9 tok/s (17,2 sem MTP) contra 40,5 no Qwen. KV cache em 8k de 1.294 MB (-32% vs. F16). Em disco, 7,1 GB (+ 465 MB MTP) contra 6,6 GB.](docs/img/hardware.png)

| Medida | Matuta (Gemma) | Matuta anterior |
|---|---|---|
| Tokens por segundo, Ollama | 17 a 21 | 23 a 25 |
| Tokens por segundo, motor em Rust, 100 pedidos | **50,9 com MTP atual** (17,2 sem MTP) | 40,5 com auxiliar |
| KV cache em 8k (motor Rust) | **1.294 MB (-32% vs. 1.899 MB em F16)** | — |
| Memória do modelo carregado | 7,9 GB (RSS do processo) | 5,7 GB na GPU + 0,65 GB |
| Disco | 7,1 GB (+ 465 MB MTP) | 6,6 GB |

![833 verificações sem falhas na revisão abef109: 489 testes Python, 284 casos do corretor, 40 critérios gerais, 12 testes Rust e 8 testes JS.](docs/img/local-checks.png)

![Reavaliação histórica em JavaScript de 100 respostas gravadas sem nova geração: Ollama passou de 37 para 42 em 50 e Rust de 38 para 43 em 50 (total de 75 para 85, sem regressões).](docs/img/js-review.png)

[Dados das verificações](testes/programacao/review-results.json) · [Respostas gerais](testes/gerais/respostas/gemma.json) · [Placar consolidado](testes/programacao/placar-gemma.json)

</details>

### Histórico do Matuta com Qwen 9B

Estes testes usam a base anterior. Ainda falta medir a energia do Gemma 4 12B pelo mesmo método.

<details>
<summary>Java, JavaScript, DevOps, segurança e NVIDIA Cascade-3</summary>

![Na prova de 16 pedidos, o Matuta passou de 11 para 14 acertos. Em outra prova de 8 pedidos, o Matuta com instrução adicional acertou 7 e o Cascade-3 com as instruções do Matuta acertou 5.](docs/img/specialties.png)

[Resultados por pedido](docs/img/verificados-claro.svg) · [Três rodadas](testes/verificados.json) · [Respostas do comparativo com Cascade-3](testes/cascade-3.csv)

</details>

<details>
<summary>Rust, Ollama, consumo de energia e memória em pedidos novos e repetidos</summary>

Os gráficos mostram duas etapas distintas de otimização. Em cada etapa, compare as três configurações dentro do mesmo cenário. A energia em joules mede o processo por pedido.

![Primeira etapa. No primeiro pedido, Ollama, Rust anterior e Rust otimizado consumiram 0,636, 1,462 e 0,852 J. No repetido, 0,630, 0,182 e 0,088 J.](docs/img/metal-energy.png)

![Segunda etapa. No primeiro pedido, o RSS mediano foi de 6.528 MB no Ollama, 6.661 MB no Rust anterior e 5.703 MB no Rust otimizado. No repetido, 6.605, 6.611 e 5.730 MB.](docs/img/metal-memory.png)

[Dados da etapa de energia](testes/metal-energia.json) · [Dados da etapa de memória](testes/metal-memoria.json)

</details>

<details>
<summary>Modelo auxiliar, primeira palavra e conversas longas</summary>

![Na versão Qwen, o Rust atingiu 40,5 tokens por segundo e o Ollama 23,4. A energia da GPU foi 0,349 e 0,327 J por token. Com 5.555 tokens de contexto, as respostas seguintes levaram 0,71 s com auxiliar, 1,18 s sem auxiliar e 0,98 s no Ollama.](docs/img/draft-model.png)

[Estudo do motor em Rust](docs/estudo.md#o-motor-em-rust) · [Dados de conversas](testes/conversas.json)

</details>

<details>
<summary>EvalPlus em 164 tarefas de Python</summary>

![Matuta com Qwen e Qwen original. No HumanEval, 135 e 140 acertos. No HumanEval+, 128 e 132 acertos em 164 tarefas.](docs/img/evalplus.png)

</details>

## Como funciona

![O que há dentro do Matuta: menu de terminal e perfil matuta-gemma, feitos neste projeto, sobre os pesos originais do Gemma 4 12B. Tudo no seu Mac, pelo Ollama ou pelo motor em Rust.](docs/img/pilha.png)

![Fluxo de /casos sim: você confirma os testes sugeridos, o modelo escreve o código e o menu executa se você autorizar. Se passa, a resposta sai; se falha, o erro volta ao modelo em até 3 tentativas.](docs/img/casos.png)

## Instalar e usar

![Instalação no macOS com Ollama aberto, Python 3 e 16 GB de RAM: clonar o repositório, rodar python3 scripts/instalar.py e usar ollama run matuta-gemma ou ia. Opcional: brew install rust llama.cpp e /motor rust.](docs/img/instalar.png)

![Comandos do menu: /arquivo, /teste, /exemplos, /casos sim, /motor rust, /memoria economica, /pensar auto, /pensar sim, /foco, /config e /salvar.](docs/img/comandos.png)

![Limites honestos: confira sempre o código (87 de 100 na prova aberta, ainda 13 erros em 100); offline sem internet (agora avisa em 10 de 10 quando não sabe); pesos originais do Gemma (prompts diretos e sem sermões, mas recusas dos pesos oficiais ainda podem aparecer); benchmarks em Mac M6 de 16 GB.](docs/img/limites.png)

O menu e o app conferem sintaxe, contratos de nomes e exemplos explícitos do pedido em sandbox (Python, JavaScript e TypeScript), ligando o raciocínio em uma segunda tentativa automática quando detectam erro.

[Recalcular o placar original](testes/programacao/placar_gemma.py) · [Gerar as imagens](docs/graficos.py) · [Dados da revisão](testes/programacao/review-results.json)

---

**Para ir além:** [Guia completo](docs/guia.md) · [Como o Gemma entrou](docs/gemma.md) · [Resultados](docs/resultados.md), [estudo](docs/estudo.md) e [reprodução](docs/reproduzir.md) da versão anterior · [Pendências](PENDENCIAS.md)

<sub>O código do Matuta usa a <a href="LICENSE">licença MIT</a>. As fontes do app, Lilita One e Nunito, usam a <a href="menu/web/fonts/OFL.txt">OFL</a>. O Gemma é do Google, e a licença dele está na <a href="https://huggingface.co/unsloth/gemma-4-12b-it-GGUF">página dos pesos em GGUF</a>, convertidos pela Unsloth.</sub>
