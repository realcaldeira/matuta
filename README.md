![Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco](docs/img/capa.png)

# Assistente de programação que pensa em português

100% local no seu Mac, sem internet. É o **Gemma 4 12B** (Q4_K_M, 7,1 GB) com instrução curta de programação, raciocínio em português, um menu que testa o código antes de entregar e um motor opcional em Rust. A conversa é em português. Comentários e nomes novos no código saem em inglês.

```bash
git clone https://github.com/realcaldeira/matuta.git && cd matuta && python3 scripts/instalar.py
ollama run matuta-gemma        # menu de programação
ia "Quanto é 15% de 80?"       # pergunta rápida
```

Precisa do Ollama aberto, de Python 3 e de uns 15 GB livres durante a instalação. Node só para rodar os testes de JavaScript.

## Resultados

Medidos num Mac com Apple M6 e 16 GB. "Matuta anterior" é a versão feita sobre o Qwen3.5 9B.

### Programação: 20 tarefas, 5 pedidos cada

O código de cada resposta é executado contra testes ocultos. Temperatura 0,2 e raciocínio desligado no Matuta. Qwen e Ornith rodam como saem do `ollama run`.

| Forma | Certas de 100 | Python (de 50) | JavaScript (de 50) | Tokens, mediana |
|---|---|---|---|---|
| **Matuta (Gemma), só com o pedido** | **76** | 39 | 37 | 236 |
| **Matuta (Gemma), motor em Rust** | **77** | 39 | 38 | 240 |
| **Matuta (Gemma) com `/casos sim`** | **85** | 46 | 39 | 518 |
| Matuta anterior, só com o pedido | 53 | 34 | 19 | 155 |
| Matuta anterior com `/casos sim` | 59 | 37 | 22 | 463 |
| Ornith 1.5 9B | 47 | 25 | 22 | 227 |
| Qwen3.5 9B original | 45 | 28 | 17 | 230 |

Contra o Matuta anterior, só com o pedido: **+23 pontos**, intervalo de 95% de +6 a +42, p = 0,035 (teste de permutação sobre as 20 tarefas). No motor em Rust, +24 pontos, de +6 a +43, p = 0,031. Com `/casos sim` nos dois, +26 pontos, de +4 a +47, p = 0,041. Nessa prova, quem confirma os casos sugeridos é a solução de referência, que nunca erra, então 85 é o melhor caso possível.

Os 76 não são totalmente às cegas. A primeira rodada deu **72**. Depois dela a instrução ganhou uma frase sobre não traduzir nomes, e a prova rodou de novo.

### Pedido comum, sem limite de formato: 20 pedidos

| Modelo | Certas de 20 | Python (de 10) | JavaScript (de 10) | Tokens, mediana |
|---|---|---|---|---|
| **Matuta (Gemma)** | **14** | 7 | 7 | 228 |
| Matuta anterior | 12 | 7 | 5 | 265 |
| Ornith 1.5 9B | 11 | 7 | 4 | 723 |
| Qwen3.5 9B original | 8 | 5 | 3 | 949 |

### Tarefa a tarefa (acertos em 5)

"Anterior" é o Matuta sobre o Qwen.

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

### Tempo por resposta em programação (mediana)

| Gemma | Gemma `/casos sim` | Gemma no Rust | Anterior | Anterior `/casos sim` | Ornith | Qwen original |
|---|---|---|---|---|---|---|
| 14,4 s | 30,6 s | 13,8 s | 10,8 s | 30,9 s | 12,6 s | 13,8 s |

Os tempos vêm de rodadas em dias diferentes, e na do Ornith a aceleração por repetição do Ollama estava ligada. Compare com folga.

### Perguntas gerais: 40 perguntas, com raciocínio

Aqui o Gemma **ficou atrás**.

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

Em "Que dia é hoje?" o Gemma inventou uma data, e sobre um físico que não existe ele aceitou a premissa. **Confira fatos, datas e nomes.**

### Velocidade, memória e motor

| Medida | Matuta (Gemma) | Matuta anterior |
|---|---|---|
| Tokens por segundo, Ollama | 17 a 21 | 23 a 25 |
| Tokens por segundo, motor em Rust, 100 pedidos | 17 | 40,5 |
| Memória do modelo carregado | 7,9 GB (RSS do processo) | 5,7 GB na GPU + 0,65 GB |
| Disco | 7,1 GB | 6,6 GB |

As duas memórias foram medidas de formas diferentes, então a comparação é aproximada. Com o Gemma, o motor em Rust escreve na mesma velocidade do Ollama, por isso **o padrão do menu é o Ollama**. O motor continua em `/motor rust`.

## O menu

| Comando | O que faz |
|---|---|
| `/arquivo caminho` | anexa um arquivo do projeto |
| `/teste comando` | roda o comando e anexa a saída |
| `/exemplos` | executa o código com os seus exemplos e devolve o erro ao modelo |
| `/casos sim` | o modelo sugere casos de teste, você confirma e o código tem de passar |
| `/pensar auto` ou `sim` | liga o raciocínio em português |
| `/motor rust` | responde pelo motor em Rust |
| `/config` | mostra todas as opções |

## Limites

- Confira sempre o código: 76 de 100 ainda são 24 erros em cada 100.
- `paraCamel` sai como `forCamel`. O Gemma puro faz o mesmo.
- Em contas fora de código, a resposta pode vir como programa. Para isso existe o `ia`.
- Sem chamada de ferramentas.
- Testado só num Mac M6 de 16 GB, com Ollama 0.40.26.

---

**Para ir além:** [Guia completo](docs/guia.md) · [Como o Gemma entrou](docs/gemma.md) · [Resultados](docs/resultados.md), [estudo](docs/estudo.md) e [reprodução](docs/reproduzir.md) da versão anterior · [Pendências](PENDENCIAS.md)

<sub>O Gemma é do Google. A licença está na <a href="https://huggingface.co/unsloth/gemma-4-12b-it-GGUF">página dos pesos em GGUF</a>, convertidos pela Unsloth.</sub>
