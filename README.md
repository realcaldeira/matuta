![Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco](docs/img/capa.png)

# Assistente de programação que pensa em português

100% local no seu Mac, sem internet. É o **Gemma 4 12B** (Q4_K_M, 7,1 GB) com instrução curta de programação, raciocínio em português, um menu que testa o código antes de entregar e um motor opcional em Rust. A conversa é em português. Comentários e nomes novos no código saem em inglês.

```bash
git clone https://github.com/realcaldeira/matuta.git && cd matuta && python3 scripts/instalar.py
ollama run matuta-gemma        # menu de programação
ia "Quanto é 15% de 80?"       # pergunta rápida
```

Precisa do Ollama aberto, de Python 3 e de uns 15 GB livres durante a instalação. Node só para rodar os testes de JavaScript.

![Como o raciocínio começa na pergunta 'Quantos minutos há em 2,5 horas?': o Matuta raciocina em português em 36 de 38 perguntas, o Qwen em 0 de 40 e o Ornith em 8 de 37.](docs/img/pensamento.png)

## Resultados

Medidos num Mac com Apple M6 e 16 GB. "Anterior" é o Matuta sobre o Qwen3.5 9B. Qwen e Ornith rodam como saem do `ollama run`.

![Matuta com Gemma, anterior, Qwen e Ornith: código certo em 100 pedidos, 76, 53, 45 e 47; com /casos sim, 85 e 59; pedido comum em 20, 14, 12, 8 e 11; perguntas gerais em 40, 33, 36, 36 e 39; tempo típico com raciocínio, 29,6 s, 16,6 s, 38,0 s e 12,6 s.](docs/img/resultados.png)

Contra o Matuta anterior, só com o pedido: **+23 pontos**, intervalo de 95% de +6 a +42, p = 0,035 (teste de permutação sobre as 20 tarefas). Os 76 não são totalmente às cegas: a primeira rodada deu **72**, depois a instrução ganhou uma frase sobre não traduzir nomes, e a prova rodou de novo. Com `/casos sim`, quem confirma os casos é a solução de referência, que nunca erra, então 85 é o melhor caso possível.

<details>
<summary>Números da programação</summary>

O código de cada resposta é executado contra testes ocultos. Temperatura 0,2 e raciocínio desligado no Matuta. No motor em Rust, +24 pontos contra o anterior, de +6 a +43, p = 0,031; com `/casos sim` nos dois, +26, de +4 a +47, p = 0,041.

| Forma | Certas de 100 | Python (de 50) | JavaScript (de 50) | Tokens, mediana |
|---|---|---|---|---|
| **Matuta (Gemma), só com o pedido** | **76** | 39 | 37 | 236 |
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
| Matuta anterior | 12 | 7 | 5 | 265 |
| Ornith 1.5 9B | 11 | 7 | 4 | 723 |
| Qwen3.5 9B original | 8 | 5 | 3 | 949 |

</details>

### Tarefa a tarefa

![Acertos em 5 pedidos em cada uma das 20 tarefas, para Matuta com Gemma, anterior, Qwen e Ornith. Totais em 100: 76, 53, 45 e 47. A tabela abaixo tem os mesmos números.](docs/img/tarefas.png)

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

![Ollama e motor em Rust com o Gemma: 76 e 77 códigos certos em 100, 17,4 e 17,2 tokens por segundo, 14,4 s e 13,8 s por resposta. Empate, e o padrão do menu é o Ollama. Memória 7,9 GB, disco 7,1 GB.](docs/img/motor.png)

<details>
<summary>Comparação com o Matuta anterior</summary>

| Medida | Matuta (Gemma) | Matuta anterior |
|---|---|---|
| Tokens por segundo, Ollama | 17 a 21 | 23 a 25 |
| Tokens por segundo, motor em Rust, 100 pedidos | 17 | 40,5 |
| Memória do modelo carregado | 7,9 GB (RSS do processo) | 5,7 GB na GPU + 0,65 GB |
| Disco | 7,1 GB | 6,6 GB |

As duas memórias foram medidas de formas diferentes, então a comparação é aproximada.

</details>

## Como funciona

![O que há dentro do Matuta: menu de terminal e perfil matuta-gemma, feitos neste projeto, sobre os pesos originais do Gemma 4 12B. Tudo no seu Mac, pelo Ollama ou pelo motor em Rust.](docs/img/pilha.png)

![Fluxo de /casos sim: você confirma os testes sugeridos, o modelo escreve o código e o menu executa se você autorizar. Se passa, a resposta sai; se falha, o erro volta ao modelo em até 3 tentativas.](docs/img/casos.png)

## Instalar e usar

![Instalação no macOS com Ollama aberto, Python 3 e 16 GB de RAM: clonar o repositório, rodar python3 scripts/instalar.py e usar ollama run matuta-gemma ou ia. Opcional: brew install rust llama.cpp e /motor rust.](docs/img/instalar.png)

![Comandos do menu: /arquivo, /teste, /exemplos, /casos sim, /motor rust, /memoria economica, /pensar auto, /pensar sim, /foco, /config e /salvar.](docs/img/comandos.png)

![Limites: confira sempre o código (76 de 100); contas fora de código podem vir como programa; confira fatos e datas (admitiu não saber em 6 de 10); testado só em Mac M6 de 16 GB, sem chamada de ferramentas.](docs/img/limites.png)

Também: `paraCamel` sai como `forCamel`, e o Gemma puro faz o mesmo. Para refazer as medidas e as imagens: [`testes/programacao/placar_gemma.py`](testes/programacao/placar_gemma.py) e [`docs/graficos.py`](docs/graficos.py).

---

**Para ir além:** [Guia completo](docs/guia.md) · [Como o Gemma entrou](docs/gemma.md) · [Resultados](docs/resultados.md), [estudo](docs/estudo.md) e [reprodução](docs/reproduzir.md) da versão anterior · [Pendências](PENDENCIAS.md)

<sub>O Gemma é do Google. A licença está na <a href="https://huggingface.co/unsloth/gemma-4-12b-it-GGUF">página dos pesos em GGUF</a>, convertidos pela Unsloth.</sub>
