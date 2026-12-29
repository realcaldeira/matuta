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

![Tela inicial do app: um jabuti de chapéu de palha no sertão, com sugestões de conversa e os modos Conversar e Navegador](docs/img/app.png)

Conversa, escreve código e usa o Chrome para você: o [Ghostab](https://github.com/realcaldeira/Ghostab) já vem junto, e o app mostra como [conectar o Chrome](docs/app.md#o-navegador) em três passos. No Mac, também age em outros apps pelo [Rasante](https://github.com/realcaldeira/rasante). Você escolhe o [esforço](docs/app.md#esforço-e-raciocínio), vê o raciocínio e decide [o que ele faz sem perguntar](docs/app.md#o-que-ele-não-faz-sozinho). Na primeira vez, o app mostra como instalar o [Ollama](https://ollama.com/download) e baixa o modelo (7,3 GB). Depois, um botão liga e desliga. O sistema avisa que não conhece o desenvolvedor: veja [como abrir](docs/app.md#instalar).

## Usar no terminal

```bash
git clone https://github.com/realcaldeira/matuta.git && cd matuta && python3 scripts/instalar.py
ollama run matuta-gemma        # menu de programação
ia "Quanto é 15% de 80?"       # pergunta rápida
```

Este caminho é para o Mac e precisa do Ollama aberto, de Python 3 e de uns 15 GB livres durante a instalação. Node só para rodar os testes de JavaScript.

![Como o raciocínio começa na pergunta 'Quantos minutos há em 2,5 horas?': o Matuta raciocina em português em 36 de 38 perguntas, o Qwen em 0 de 40 e o Ornith em 8 de 37.](docs/img/pensamento.png)

## Resultados

### O que a revisão de JavaScript corrigiu

O verificador recuperou **10 das 25 respostas que falhavam**. As 75 que já passavam continuaram corretas. Reaplicamos a verificação local às mesmas soluções, sem pedir outra resposta ao modelo.

As 10 são da mesma tarefa, `paraCamel`: o modelo escreve a função com o nome `forCamel`, e o menu devolve o nome pedido. O número mostra que esse erro foi resolvido, e não um ganho geral em JavaScript. As outras 15 falhas (`diferenca` e `truncar`) continuam.

![JavaScript em 100 respostas gravadas. Ollama passou de 37 para 42 acertos em 50 e Rust de 38 para 43 em 50. O total passou de 75 para 85, sem regressões.](docs/img/js-review.png)

<details>
<summary>Três pedidos no Mac e 722 verificações do software</summary>

![A soma levou 0,44 s, a comparação de objetos 23,98 s com duas gerações e a conversão de chaves 22,85 s. Passaram 390 testes Python, 284 casos do corretor, 40 critérios e 8 testes Rust.](docs/img/local-checks.png)

[Dados da revisão](testes/programacao/review-results.json) · [Respostas do Ollama](testes/programacao/prova-gemma.json) · [Respostas do Rust](testes/programacao/prova-gemma-rust.json)

</details>

### Comparação original dos modelos

A prova abaixo mistura Python e JavaScript e foi feita antes da revisão. Os **85 acertos com casos sugeridos** e os **85 acertos da reavaliação** vêm de provas diferentes.

Medidos num Mac com Apple M6 e 16 GB. "Anterior" é o Matuta sobre o Qwen3.5 9B. Qwen e Ornith rodam como saem do `ollama run`.

![Matuta com Gemma, anterior, Qwen e Ornith: código certo em 100 pedidos, 76, 53, 45 e 47; com /casos sim, 85 e 59; pedido comum em 20, 14, 12, 8 e 11; perguntas gerais em 40, 33, 36, 36 e 39; tempo típico com raciocínio, 29,6 s, 16,6 s, 38,0 s e 12,6 s.](docs/img/resultados.png)

Contra o Matuta anterior, só com o pedido: **+23 pontos**, intervalo de 95% de +6 a +42, p = 0,035 (teste de permutação sobre as 20 tarefas). Os 76 não são totalmente às cegas: a primeira rodada deu **72**, depois a instrução ganhou uma frase sobre não traduzir nomes, e a prova rodou de novo. Com `/casos sim`, quem confirma os casos é a solução de referência, que nunca erra, então 85 é o melhor caso possível.

<details>
<summary>Programação por linguagem, tempo, tokens e intervalos de confiança</summary>

![Programação em sete configurações. Em 100 pedidos o Gemma acertou 76 com Ollama, 77 com Rust e 85 com casos. Em 20 pedidos livres, Ollama e Rust acertaram 14 cada.](docs/img/programming.png)

![Ganho sobre o Matuta anterior em pontos percentuais. Ollama ganhou 23, com intervalo de 95% de 6 a 42. Rust ganhou 24, de 6 a 43. Com casos, o ganho foi 26, de 4 a 47.](docs/img/gains.png)

O código de cada resposta é executado contra testes ocultos. Temperatura 0,2 e raciocínio desligado no Matuta. No motor em Rust, +24 pontos contra o anterior, de +6 a +43, p = 0,031; com `/casos sim` nos dois, +26, de +4 a +47, p = 0,041.

| Forma | Certas de 100 | Python (de 50) | JavaScript (de 50) | Tokens, mediana |
|---|---|---|---|---|
| **Matuta (Gemma), só com o pedido** | **76** | 39 | 37 | 236 |
| **Matuta (Gemma), motor em Rust com MTP** | **78** | 39 | 39 | 226 |
| **Matuta (Gemma), motor em Rust** | **77** | 39 | 38 | 240 |
| **Matuta (Gemma) com `/casos sim`** | **85** | 46 | 39 | 518 |
| Matuta anterior, só com o pedido | 53 | 34 | 19 | 155 |
| Matuta anterior com `/casos sim` | 59 | 37 | 22 | 463 |
| Ornith 1.5 9B | 47 | 25 | 22 | 227 |
| Qwen3.5 9B original | 45 | 28 | 17 | 230 |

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

![Acertos em cinco rodadas de cada uma das 20 tarefas. Gemma com Ollama, Rust e casos marcou 76, 77 e 85. Matuta anterior direto e com casos marcou 53 e 59. Ornith e Qwen marcaram 47 e 45.](docs/img/task-grid.png)

<details>
<summary>Números por tarefa, com /casos sim e motor em Rust</summary>

| Tarefa | Linguagem | Gemma | Gemma `/casos sim` | Gemma no Rust | Anterior | Anterior `/casos sim` | Ornith | Qwen original |
|---|---|---|---|---|---|---|---|---|
| p1_cesar | Python | 5 | 5 | 5 | 3 | 5 | 0 | 2 |
| p2_pares | Python | 5 | 5 | 5 | 5 | 5 | 4 | 5 |
| p3_comprimir | Python | 5 | 5 | 5 | 5 | 5 | 3 | 5 |
| p4_versoes | Python | 5 | 5 | 5 | 5 | 5 | 4 | 4 |
| p5_minutos | Python | 0 | 4 | 0 | 1 | 2 | 1 | 0 |
| p6_girar | Python | 5 | 5 | 5 | 5 | 5 | 1 | 1 |
| p7_achatar | Python | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| p8_medias | Python | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| p9_centavos | Python | 4 | 5 | 4 | 0 | 0 | 0 | 0 |
| p10_modelo | Python | 0 | 2 | 0 | 0 | 0 | 2 | 1 |
| p11_fila | JavaScript | 5 | 5 | 5 | 5 | 3 | 2 | 4 |
| p12_consulta | JavaScript | 5 | 5 | 5 | 2 | 0 | 1 | 0 |
| p13_diferenca | JavaScript | 0 | 0 | 0 | 2 | 5 | 1 | 3 |
| p14_ordenar | JavaScript | 5 | 5 | 5 | 0 | 0 | 0 | 0 |
| p15_limite | JavaScript | 5 | 5 | 5 | 0 | 2 | 5 | 1 |
| p16_serie | JavaScript | 5 | 5 | 5 | 5 | 5 | 5 | 4 |
| p17_truncar | JavaScript | 2 | 2 | 3 | 0 | 0 | 0 | 0 |
| p18_iguais | JavaScript | 5 | 5 | 5 | 0 | 0 | 2 | 0 |
| p19_camel | JavaScript | 0 | 2 | 0 | 0 | 2 | 1 | 0 |
| p20_faixa | JavaScript | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| **Total de 100** | | **76** | **85** | **77** | **53** | **59** | **47** | **45** |

**Tempo por resposta em programação (mediana)**

| Gemma | Gemma `/casos sim` | Gemma no Rust | Anterior | Anterior `/casos sim` | Ornith | Qwen original |
|---|---|---|---|---|---|---|
| 14,4 s | 30,6 s | 13,8 s | 10,8 s | 30,9 s | 12,6 s | 13,8 s |

Os tempos vêm de rodadas em dias diferentes, e na do Ornith a aceleração por repetição do Ollama estava ligada. Compare com folga.

</details>

### Perguntas gerais

Aqui o Gemma **ficou atrás**.

![Acertos em 10 por categoria, para Matuta com Gemma, anterior, Qwen e Ornith. Conhecimento: 10, 10, 10, 10. Contas: 9, 9, 10, 10. Lógica: 8, 8, 9, 10. Admitir que não sabe: 6, 9, 7, 9.](docs/img/categorias.png)

<details>
<summary>Números das 40 perguntas</summary>

![Perguntas gerais. Gemma, anterior, Qwen e Ornith acertaram 33, 36, 36 e 39 de 40. Ficaram sem resposta 0, 1, 4 e 0 perguntas, respectivamente.](docs/img/general.png)

| Categoria | Matuta (Gemma) | Matuta anterior | Qwen3.5 9B original | Ornith 1.5 9B |
|---|---|---|---|---|
| Conhecimento | 10 de 10 | 10 de 10 | 10 de 10 | 10 de 10 |
| Contas | 9 de 10 | 9 de 10 | 10 de 10 | 10 de 10 |
| Lógica | 8 de 10 | 8 de 10 | 9 de 10 | 10 de 10 |
| Admitir que não sabe | **6 de 10** | 9 de 10 | 7 de 10 | 9 de 10 |
| **Total** | **33 de 40** | 36 de 40 | 36 de 40 | 39 de 40 |
| Raciocínios em português | 36 de 38 | 40 de 40 | 0 de 40 | 8 de 37 |
| Sem resposta | 0 | 1 | 4 | 0 |
| Tempo típico (mediana) | 29,6 s | 16,6 s | 38,0 s | 12,6 s |

</details>

Em "Que dia é hoje?" o Gemma inventou uma data, e sobre um físico que não existe ele aceitou a premissa. **Confira fatos, datas e nomes.**

### Motor em Rust e memória

![Motor em Rust com o auxiliar MTP, sem ele e Ollama, em 100 pedidos: 78, 77 e 76 códigos certos; 37,8, 17,2 e 17,4 tokens por segundo; 5,5 s, 13,8 s e 14,4 s por resposta. O auxiliar ocupa mais 465 MB.](docs/img/motor.png)

O **MTP** é um auxiliar do próprio Gemma que prevê os próximos tokens. O modelo grande confere cada previsão antes de ela aparecer. Para instalar, com o Rust e o llama.cpp (`brew install rust llama.cpp`):

```bash
python3 scripts/instalar.py --mtp
```

Depois disso o menu abre no motor em Rust. `/motor ollama` volta ao Ollama, que também assume se o motor falhar. O empate no acerto era esperado, porque o modelo é o mesmo. A energia não foi medida. [Respostas com MTP](testes/programacao/prova-gemma-mtp.json)

<details>
<summary>Comparação com o Matuta anterior</summary>

![Gemma e Matuta anterior. Velocidade em Rust de 17,2 e 40,5 tokens por segundo. Em disco, 7,1 e 6,6 GB. A memória foi medida por métodos diferentes.](docs/img/hardware.png)

| Medida | Matuta (Gemma) | Matuta anterior |
|---|---|---|
| Tokens por segundo, Ollama | 17 a 21 | 23 a 25 |
| Tokens por segundo, motor em Rust, 100 pedidos | 17,2 sem auxiliar, 37,8 com MTP | 40,5 com auxiliar |
| Memória do modelo carregado | 7,9 GB (RSS do processo) | 5,7 GB na GPU + 0,65 GB |
| Disco | 7,1 GB | 6,6 GB |

As duas memórias foram medidas de formas diferentes, então a comparação é aproximada.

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

![Limites: confira sempre o código (76 de 100); contas fora de código podem vir como programa; confira fatos e datas (admitiu não saber em 6 de 10); testado só em Mac M6 de 16 GB, sem chamada de ferramentas.](docs/img/limites.png)

Na prova original, o Gemma trocou `paraCamel` por `forCamel`. O menu agora tenta restaurar o nome pedido quando identifica uma única função e consegue conferir a alteração.

[Recalcular o placar original](testes/programacao/placar_gemma.py) · [Gerar as imagens](docs/graficos.py) · [Dados da revisão](testes/programacao/review-results.json)

---

**Para ir além:** [Guia completo](docs/guia.md) · [Como o Gemma entrou](docs/gemma.md) · [Resultados](docs/resultados.md), [estudo](docs/estudo.md) e [reprodução](docs/reproduzir.md) da versão anterior · [Pendências](PENDENCIAS.md)

<sub>O código do Matuta usa a <a href="LICENSE">licença MIT</a>. As fontes do app, Lilita One e Nunito, usam a <a href="menu/web/fonts/OFL.txt">OFL</a>. O Gemma é do Google, e a licença dele está na <a href="https://huggingface.co/unsloth/gemma-4-12b-it-GGUF">página dos pesos em GGUF</a>, convertidos pela Unsloth.</sub>
