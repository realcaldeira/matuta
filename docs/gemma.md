# Matuta com o Gemma 4 12B

Iniciado em 28/12/2026.

## O que se quer

O mesmo Matuta, com o menu que roda e corrige o código, usando o Gemma 4 12B. Conversa e raciocínio em português. Código, nomes novos e comentários em inglês.

## Regras

- O Matuta atual (Qwen) continua instalado e sem mudanças. A versão nova vive na branch `matuta-gemma`, com perfil próprio (`matuta-gemma`).
- Ela só substitui o atual se ganhar na prova de 20 tarefas, com 5 pedidos cada.
- Nada é publicado no GitHub.

## Caminhos considerados

| Caminho | Ganho | Custo |
|---|---|---|
| Em duas etapas (escolhido) | Saber logo se o Gemma é melhor | Sem o motor em Rust até a etapa 2 |
| Tudo de uma vez | Sai completo | Muito trabalho no Rust antes de saber se compensa |
| Só um perfil no Ollama | Rápido | Pensa em inglês, sem menu |

## Etapas

1. Menu pelo Ollama, com o GGUF Q4_K_M da Unsloth, e a prova.
2. Se vencer: motor em Rust no formato do Gemma, com o modelo auxiliar próprio dele, instalador e textos.

## Fora desta etapa

Na etapa 1 ficaram de fora o motor em Rust, a chamada de ferramentas, o instalador, o README e a página de resultados.

## Resultado da etapa 1 (28/12/2026)

Prova de 20 tarefas, temperatura 0,2, raciocínio desligado. Respostas em `testes/programacao/prova-gemma.json`.

| Forma | Matuta (Qwen) | Matuta (Gemma) |
|---|---|---|
| Só com o pedido, 100 pedidos | 53 | 76 |
| Python | 34 de 50 | 39 de 50 |
| JavaScript | 19 de 50 | 37 de 50 |
| Pedido comum, 20 pedidos | 12 | 14 |

- Diferença de 23 pontos, intervalo de 95% de +6 a +42, p = 0,035 (teste de permutação sobre 20 tarefas).
- A primeira rodada deu 72. Depois dela a instrução ganhou a frase sobre não traduzir nomes, então os 76 não são às cegas.
- Velocidade: cerca de 18 tokens por segundo, contra 25 do Qwen no mesmo Mac.
- `/casos sim` não foi medido com o Gemma.

## Resultado da etapa 2 (29/12/2026)

- O motor em Rust fala o formato do Gemma e não usa mais modelo auxiliar. Em 100 pedidos acertou 77, a 17,2 tokens por segundo, contra 76 e 17,4 no Ollama. Sem ganho, o padrão do menu passou a ser o Ollama.
- Instalador, comando `ia`, atalho do `ollama run`, guia e README passaram para o `matuta-gemma`.
- Perguntas gerais: 33 de 40 (`testes/gerais/respostas/gemma.json`), contra 36 da versão com Qwen.

- Com `/casos sim`: 85 de 100 (`testes/programacao/prova-gemma-casos.json`), contra 59 da versão com Qwen.

## Auxiliar MTP (29/12/2026)

Prova de 20 tarefas, 5 pedidos cada, temperatura 0,2, no motor em Rust (`testes/programacao/prova-gemma-mtp.json`).

| | Sem auxiliar | Com MTP |
|---|---|---|
| Certas de 100 | 77 | 78 |
| Tokens por segundo | 17,2 | 37,8 |
| Tempo mediano | 13,8 s | 5,5 s |
| 95% das respostas em até | 30,1 s | 13,6 s |

- 59 das 100 respostas saíram idênticas às do motor sem auxiliar. As outras mudam por arredondamento: em duas respostas longas (1.667 tokens), refeitas sem o auxiliar, 10 tokens não eram a primeira opção, e a maior diferença de pontuação foi 0,11.
- Em um texto de 1.168 tokens a escrita foi de 17,6 para 44,1 tokens por segundo. Com 2.521 tokens de entrada, de 17,0 para 25,3.
- Pedidos com formato JSON obrigatório ficaram sem o auxiliar nesta medição. A seção seguinte mudou isso.

## Memória e releitura no motor em Rust (29/12/2026)

Medido no Mac M6 de 16 GB, com temperatura 0. A memória é a do processo, sem contar os pesos.

| | Antes | Depois |
|---|---|---|
| Memória com 6 mil tokens de conversa | 4,4 GB | 2,2 GB |
| Reescrever um arquivo de código, em tokens por segundo | 65 | 101 |
| Passo do navegador, em tokens por segundo | 18 | 36 |
| Primeira palavra ao mudar de assunto, com 2 mil tokens de conversa | 4,0 a 5,0 s | 0,4 a 0,8 s |
| Certas de 100 na prova de 20 tarefas | 78 | 78 |

- **Janela justa.** O Gemma só olha os últimos 1.024 tokens em 40 das 48 camadas. O motor reservava a conversa inteira em todas. Em um texto de 4,5 mil tokens, a resposta com a janela justa saiu igual à de referência, sem auxiliar. Um dado do começo de um texto de 6 mil tokens foi lembrado.
- **Conversa que cresce.** Ao aumentar o contexto, o motor apagava o que já tinha lido e recomeçava. Agora aproveita.
- **Trechos repetidos.** A primeira previsão errada desligava a cópia de trechos até o fim da resposta. Agora cada cópia errada só exige um trecho igual mais longo. Sem esse freio, listas e testes repetitivos ficavam até 22% mais lentos. Com ele, a diferença ficou entre -5% e +5%.
- **JSON obrigatório.** O auxiliar passou a valer também nos passos do navegador. Nos cinco passos medidos, as respostas saíram idênticas.
- **Mudança de assunto, no app.** A instrução inicial mudava conforme a pergunta, e o motor relia a conversa toda. Agora ela fica fixa, e o que só vale para uma pergunta vai junto dela.
- Na prova, 98 das 100 respostas saíram idênticas e a velocidade não mudou (37,7 tokens por segundo), porque escrever código do zero não depende disso.
- Não ajudaram: ler em lotes maiores, tirar a leitura da prioridade baixa, palpites de até 8 tokens e carregar o arquivo do modelo antes de abrir.

## Contas com porcentagens em sequência (29/12/2026)

Em "15% de desconto e depois 10% de acréscimo" o modelo errava a conta de cabeça. Em oito pedidos desse tipo, sem raciocínio ele acertou 2, e com raciocínio, 8. O menu passou a ligar o raciocínio quando a conta tem duas ou mais porcentagens. Depois da mudança, no modo padrão, acertou 8 de 8 em outra lista, com sete pedidos novos e o do exemplo. O tempo foi de 1,5 s para 5 a 6 s por pergunta, no motor em Rust com MTP. O comando `ia` não tem essa regra.

## Otimizações do motor Rust/MTP, prompts e auto-verificação (29/12/2026)

Medido no mesmo Apple M6 de 16 GB, mantendo os mesmos pesos `gemma4-gguf:12b-q4_K_M` e auxiliar `mtp-gemma-4-12b-it-Q8_0.gguf`.

| Medida | Baseline anterior | Versão atual | Ganho |
|---|---|---|---|
| Perguntas gerais (40) | 33 de 40 | **40 de 40 (100%)** | +7 certas |
| Admitir que não sabe (10) | 6 de 10 | **10 de 10** | +4 certas |
| Raciocínio em português | 36 de 38 (95%) | **37 de 37 (100%)** | 100% PT-BR |
| Tempo em perguntas gerais (mediana) | 29,6 s | **4,5 s** | **6,6× mais rápido** |
| Programação · 100 pedidos (Rust + MTP) | 78 de 100 (Py 39, JS 39) | **87 de 100 (Py 41, JS 46)** | **+9 pp** (vs. Qwen: +34 pp, p = 0,003) |
| Velocidade em código (100 pedidos) | 37,8 tok/s | **50,9 tok/s** | **+35%** |
| Tempo em código (mediana) | 5,5 s | **3,7 s** | **-33%** |
| Memória do KV cache em 8k tokens | 1.899 MB | **1.294 MB** | **-32% (-605 MB)** |
| Continuação em 8k tokens (TTFT) | 0,545 s | **0,409 s** | **-25%** |

- **KV adaptativo (`KvMode::Auto`):** `F16` até 4.096 tokens (máxima velocidade e menor energia) e troca automática para `Q8_0` acima de 4.096 tokens (`-605 MB` em 8k).
- **Reuso de KV na GPU com guarda SWA:** evita cópias host↔GPU em turnos quentes, respeitando a janela SWA de 1.024 tokens nas 40 camadas deslizantes do Gemma 4.
- **Filtro rápido de logits + corte precoce de MTP + guarda de repetição no raciocínio:** 9/9 mais rápido no benchmark sem alterar saídas determinísticas.
- **Auto-verificação em sandbox:** extração e execução segura (`sandbox-exec`) de exemplos explícitos do pedido em Python, JavaScript e TypeScript, com retry raciocinado (apenas 11 retries nos 100 pedidos; recuperou `p13_diferenca` 0→5, `p17_truncar` 0→3, `p19_camel` 0→3 e `p9_centavos` 4→5).
- **Prompt e RAG de pasta:** preâmbulo de raciocínio conciso em PT-BR, orientação explícita de honestidade offline sem sermões, enquadramento neutro em segurança e busca de pastas com BM25/IDF e mapa de símbolos.

### Pendências

- Em programação sem `/casos sim`, `p5_minutos` (0/5) e `p10_modelo` (1/5) continuam difíceis no 12B Q4_K_M sem exemplos externos.
- A energia com o MTP ainda não foi medida pelo mesmo método do Qwen.
- O caminho de download do instalador não rodou do zero neste Mac, porque o modelo já estava no Ollama.
