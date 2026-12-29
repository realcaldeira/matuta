# O estudo

> Este documento descreve a versão anterior do Matuta, feita sobre o Qwen3.5 9B. Os números da versão atual, sobre o Gemma 4 12B, estão no [README](../README.md).

O que testei e o que deu. Cada linha leva ao método e aos números.

| O que testei | O que deu |
|---|---|
| [Raciocinar em português](#o-raciocínio-do-perfil-de-programação-antes-e-depois) | O idioma mudou: de 1 em 5 para 5 em 5. Com cinco tarefas, não dá para falar do acerto. |
| [Executar o código e devolver o erro](#o-menu-com-exemplos-antes-e-depois) | De 35% para 45% de acerto nas tarefas novas. Pode ser acaso. |
| [Instrução curta e temperatura baixa](#instrução-curta-temperatura-baixa-e-casos-sugeridos) | A resposta típica caiu de 1.826 para 265 tokens. O acerto não mudou: 53 de 100. |
| [Casos de teste sugeridos pelo modelo](#instrução-curta-temperatura-baixa-e-casos-sugeridos) | De 53 para 59 de 100, no melhor caso. Pode ser acaso. |
| [Ler o pedido com o modelo, e não com regras](#ler-o-pedido-com-o-modelo) | Pedidos entendidos: de 34% para 93%. |
| [Trocar o modelo de base](#trocar-o-modelo-de-base) | 1 ponto de diferença. A base ficou a mesma. |
| [Trocar o Ollama por um motor em Rust](#o-motor-em-rust) | De 23,4 para 40,5 tokens por segundo, com o mesmo acerto. |
| [Comparar com o Ornith na prova nova](#o-ornith-na-prova-nova) | 53 a 47 de 100. Pode ser acaso. O Matuta escreve um terço. |

As primeiras versões tinham também perfis de conversa (`qwen3.5-pt` e `qwen3.5-pt-preciso`). Eles saíram, e o projeto ficou com um modelo só, o de programação. Os resultados deles continuam no histórico do repositório.

## Como o benchmark foi feito

A regra foi uma só: tudo medido nesta máquina, com as mesmas perguntas para todo mundo, um modelo carregado de cada vez.

- **Máquina.** Apple M6 (Mac18,5), 16 GB de RAM, macOS 27.3, Ollama 0.40.25. Esses dados e a ficha de cada modelo (formato dos pesos, temperatura, janela de contexto, tamanho) são lidos do sistema e do próprio Ollama por [`testes/ambiente.py`](../testes/ambiente.py).
- **Modelos.** O perfil entra com a instrução que vem nele. Os originais e o `ornith-1.5:9b` entram como saem do `ollama run`, sem instrução nenhuma.
- **Perguntas gerais.** São 40, em quatro grupos de 10: fatos, contas, lógica e armadilhas (um livro que não existe, uma lei de 2031, o resultado do jogo de ontem). Raciocínio ligado, uma rodada, 15 minutos de limite por pergunta.
- **Correção das perguntas gerais.** É automática, por critérios fixos que estão em [`testes/gerais/perguntas.py`](../testes/gerais/perguntas.py): o que a resposta tem de trazer e o que ela não pode trazer. Só o conteúdo conta. Responder em inglês ou escrever 161.42 em vez de 161,42 não tira ponto, porque o idioma é medido em outra linha. Cada critério é testado com uma resposta certa e uma errada antes de valer ([`validar_criterios.py`](../testes/gerais/validar_criterios.py)).
- **Idioma.** O corretor conta as palavras comuns de português e de inglês que aparecem no texto, e o texto vale como português quando pelo menos 80% delas são portuguesas. Trechos de código ficam de fora da conta.
- **Programação.** São 10 tarefas pequenas, 5 em Python e 5 em JavaScript, com o raciocínio desligado e seis rodadas por modelo, 60 tentativas ao todo. O código que o modelo escreve é executado contra testes que ele não vê. Comecei com duas rodadas e vi que não bastava: o mesmo perfil foi de 3 a 6 acertos em 10 de uma rodada para outra, e com duas rodadas a tabela dava 60% em Python para o Matuta e 10% para o `qwen3.5:9b`. Com seis, 47% e 13%. O corretor também é testado: a solução de referência de cada tarefa tem de passar, sozinha e junto do que o modelo costuma acrescentar (exemplo de uso, programa principal, testes próprios), e 43 versões com defeito têm de reprovar ([`validar_corretor.py`](../testes/programacao/validar_corretor.py)).
- **Velocidade e memória.** A velocidade vem dos contadores que o Ollama devolve em cada resposta, e a memória, do tamanho que ele informa para o modelo carregado. Esse tamanho conta só o que fica na GPU. O registro do Ollama mostra mais 0,65 GB fora dela, igual nos três modelos GGUF: a comparação entre eles vale, mas o uso real é maior que o da tabela. E ele engana de outro jeito. Quando o Ollama mapeia o arquivo dos pesos em vez de copiar para a memória, 0,8 GB ficam fora da conta. Por isso as tabelas [de resultados](resultados.md) mostravam, até 22/12, 4,8 GB para o `qwen3.5:9b-q4_K_M` e o `ornith-1.5:9b` contra 5,7 GB do Matuta, e eu tinha explicado a diferença pela janela de contexto. Com todos copiados para a memória ([`testes/memoria.py`](../testes/memoria.py)), são 5,7 GB no Matuta e 5,6 GB no Qwen. O Ornith não está mais neste Mac: os 5,6 GB dele são a soma das partes da GPU que o registro do Ollama anotou quando ele foi carregado. O do `qwen3.5:9b`, que usa outro motor, é o maior valor visto durante as perguntas gerais.
- **Conferência à mão.** Li todas as respostas marcadas como erradas, todas as respostas das armadilhas e o trecho de cada resposta de conta e de lógica em que o resultado aparece. A leitura mudou uma regra: número dentro de bloco de código não conta como dado inventado, porque um perfil disse que não tinha a previsão do tempo e, em seguida, mostrou um programa de exemplo com "22.3°C" na saída. Nas tarefas de programação li cada falha e nenhum veredito mudou. Uma falha do Ornith merece nota: em dividir lista em blocos, em uma das rodadas, a função está certa, mas a resposta termina com chamadas de exemplo que lançam o próprio erro e interrompem a execução. Contou como falha pela regra que vale para todos: o código roda como foi entregue.

O que a tabela não é: uma prova pública. As perguntas são minhas, a amostra é pequena e uma pergunta a mais ou a menos muda 10 pontos em uma categoria. Diferença de uma pergunta é ruído.

## O raciocínio do perfil de programação, antes e depois

Até a versão anterior, o `qwen3.5-pt-codigo` respondia em português, mas raciocinava em inglês. Medi as cinco primeiras tarefas com o raciocínio ligado e limite de 6.144 tokens, antes e depois da mudança.

| | Antes (raciocínio em inglês) | Depois (raciocínio em português) |
|---|---|---|
| Raciocínios em português | 1 de 5 | 5 de 5 |
| Tarefas aprovadas | 1 de 5 | 2 de 5 |
| Respostas que não saíram (o limite acabou durante o raciocínio) | 4 de 5 | 2 de 5 |
| Tempo médio por tarefa | 229,5 s | 136,4 s |

São cinco tarefas e uma rodada, então o placar de 1 para 2 não prova melhora. O que mudou com segurança foi o idioma. Nos dois casos o raciocínio ligado atrapalha mais do que ajuda em código: sem ele o mesmo perfil passou em 29 de 60, em 19,6 segundos por resposta.

## O menu com exemplos, antes e depois

**Hipótese.** O perfil programa tão bem quanto a base, e trocar a instrução ou os parâmetros não ajudou. Executar o código e devolver o erro ao mesmo modelo deveria consertar parte das falhas.

**Método.** Escrevi 10 tarefas novas antes desta medição. Depois dela, elas serviram para ajustar a versão atual. Cada uma foi pedida 4 vezes sem exemplos (antes) e 4 vezes com exemplos e até 3 tentativas (depois), com os mesmos parâmetros. Os exemplos trazem só o que o enunciado já diz. Quem decide se o código está certo são os testes ocultos de sempre. As 10 tarefas antigas serviram para ajustar o menu, em 2 rodadas, então o resultado delas tende a ser otimista.

| Tarefas | Antes | Só com os exemplos | Depois | Tempo médio |
|---|---|---|---|---|
| Novas | 14 de 40 (35%) | 14 de 40 (35%) | **18 de 40 (45%)** | 20,8 s → 51,2 s |
| Antigas | 29 de 60 (48%) | 10 de 20 (50%) | **16 de 20 (80%)** | 19,6 s → 44,0 s |

"Só com os exemplos" é a primeira resposta, antes de qualquer correção. Mostrar os exemplos não ajudou. O que ajudou foi devolver o erro: nas tarefas novas consertou 4 respostas e não estragou nenhuma.

**Limites do resultado.** O ganho nas tarefas novas é pequeno e pode ser acaso (teste exato de Fisher, p = 0,49). Ele veio de 2 das 10 tarefas, e 5 continuaram em zero. A causa mais comum está nos exemplos: 12 das 22 respostas erradas passaram neles e falharam nos testes ocultos. Em juntar números em faixas, por exemplo, nenhum exemplo tinha número repetido, e o erro era esse. O laço só conserta o que os exemplos mostram, então vale incluir os casos de borda. As respostas estão em `testes/programacao/laco-*.json`.

O mesmo menu com o `ornith-1.5:9b` por baixo passou em 12 de 20 nas tarefas antigas, em 18,1 s por pedido, e não motivou trocar o modelo.

## Instrução curta, temperatura baixa e casos sugeridos

**Hipóteses.** (1) Com uma instrução mais curta e temperatura 0,2, o perfil escreve menos e acerta pelo menos o mesmo. (2) Se o modelo sugerir os casos de teste, a pessoa confirmar os certos e o erro voltar para ele, o acerto sobe. (3) Num pedido comum, que não limita o formato da resposta, o perfil escreve várias vezes menos, porque a instrução nova não pede simulação nem testes.

**Método, escrito antes de rodar a prova.** São 20 tarefas inéditas, 10 em Python e 10 em JavaScript ([`tarefas_prova.py`](../testes/programacao/tarefas_prova.py)), pedidas 5 vezes cada, com o raciocínio desligado e limite de 2.048 tokens. Tudo o que foi ajustado usou só as 20 tarefas anteriores. São quatro formas:

1. `qwen3.5:9b-q4_K_M` como sai do Ollama, só com o pedido.
2. Matuta antes: a instrução antiga e temperatura 0,6, só com o pedido.
3. Matuta depois: a instrução curta e temperatura 0,2, só com o pedido.
4. Matuta depois com `/casos sim`: até 10 casos sugeridos e até 3 tentativas.

Para a terceira hipótese, os mesmos 20 pedidos vão uma vez ao Qwen, ao Matuta antes e ao Matuta depois sem a frase final que limita o formato ("Responda somente o código, sem explicações", por exemplo). Aqui o que conta são os tokens.

Três comparações foram escolhidas antes: o acerto da forma 4 contra a 2, o acerto da 3 contra a 2, e os tokens do pedido comum, depois contra antes.

Na forma 4, quem confirma os casos é uma solução de referência: só valem os que ela aprova. É o melhor cenário, o de uma pessoa que nunca confirma um caso errado. Na prática o ganho tende a ser menor.

As respostas à mesma tarefa se parecem, então a conta é feita por tarefa: a diferença média entre duas formas, com intervalo de 95% por reamostragem das tarefas e teste de permutação ([`comparar.py`](../testes/programacao/comparar.py)). Só chamo de ganho o que tiver p menor que 0,05. Os pedidos são feitos quatro ao mesmo tempo, então o tempo por resposta desta prova não vale como medida. A velocidade tem teste próprio.

**Fora de código.** Repeti as 40 perguntas gerais com a instrução nova, uma rodada, com o raciocínio ligado. Acertou 36, contra 38 da antiga, e raciocinou em português nas 40. Duas ficaram sem resposta porque o raciocínio encheu a janela de contexto (h02 e h03), o mesmo defeito que a antiga teve em outras duas (m10 e h04), que desta vez saíram. Nas outras duas erradas, esqueceu o Equador entre os países da Amazônia (c01) e respondeu à conta do arroz com um programa em Python, sem dizer o número (m07). Com esta amostra a diferença é ruído, mas a do arroz mostra o custo de uma instrução voltada a código. Para perguntas gerais existe o `ia`, que tem instrução própria. A resposta típica caiu de 952 para 454 tokens, contando o raciocínio: 55% do tamanho, com intervalo de 95% de 39% a 78%. Essa comparação de tokens eu não tinha escolhido antes, então vale como pista. O tempo não entra na conta, porque nessa rodada as perguntas foram feitas de quatro em quatro. Por isso fiz [outra rodada, uma pergunta por vez](#o-ornith-na-prova-nova). As respostas estão em [`pt-codigo-curta.json`](../testes/gerais/respostas/pt-codigo-curta.json).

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

**O que mudou no menu depois da prova.** Ela mediu o menu do commit `f477fcb`. Depois disso, agentes de IA usaram o menu como uma pessoa usaria, em quatro revisões, que acharam 17, 27, 37 e 51 defeitos. Alguns exemplos: `romano(4) -> IV`, sem aspas, reprovava código certo, um erro colado virava várias perguntas, um pedido em Go podia ser executado como Python, uma continuação virava pedido de outra função. Corrigi, com teste, os graves e os que aparecem no uso normal. Os raros que ficaram estão em [`PENDENCIAS.md`](../PENDENCIAS.md). Parte dos defeitos vinha do conserto dos anteriores, quase sempre no mesmo lugar: as regras que procuravam no pedido a linguagem e o nome da função. [Elas deram lugar ao próprio modelo](#ler-o-pedido-com-o-modelo). A prova continua valendo: no menu novo, as 946 respostas gravadas dão o mesmo código, e as sugestões, os mesmos 768 casos confirmados.

## Ler o pedido com o modelo

**Problema.** Para sugerir casos de teste, o menu precisa saber três coisas do pedido: se ele quer código, em que linguagem e com que nome. As regras escritas à mão eram umas 300 linhas de expressões regulares. Elas acertavam os 217 pedidos usados para escrevê-las, e a cada revisão apareciam jeitos de pedir que elas não alcançavam.

**Hipótese.** Uma pergunta curta ao próprio Matuta, com a resposta em um JSON de formato fixo e temperatura zero, lê melhor que as regras.

**Método, escrito antes de ver o resultado.** O texto da pergunta foi ajustado em 221 pedidos ([`pedidos-ajuste.json`](../testes/menu/pedidos-ajuste.json)). A medida vale em outros 180 ([`pedidos-prova.json`](../testes/menu/pedidos-prova.json)), escritos por quatro agentes de IA que não viram o projeto, cada um no papel de uma pessoa: quem estuda à noite, quem trabalha com front-end, quem trabalha com back-end e quem analisa dados. Outros quatro agentes rotularam tudo de novo sem ver os primeiros rótulos, e os dois concordaram nos 180. Em 32 deles o pedido continua uma conversa, que as regras não viam. As regras já foram medidas nesses 180 e entenderam 62 (34%). O modelo lê o conjunto uma vez só, pelo mesmo caminho do menu ([`medir_leitura.py`](../testes/menu/medir_leitura.py)). A conta é pareada: dos pedidos em que só um dos dois acertou, quantos foram do modelo, com o teste exato do sinal. Ele só fica no lugar das regras se ganhar com p menor que 0,05.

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

Os 12 erros do modelo: em 6 ele tomou um pedido de código por pergunta, 4 deles uma continuação curta, como "e em typescript?". Em 5 ofereceu casos para quem queria testes, documentação ou um script. Em 1 leu TypeScript em um código JavaScript. No primeiro caso a resposta sai sem conferência, e nos outros basta apertar Enter. Nos 40 pedidos das tarefas deste estudo ele lê a mesma linguagem e o mesmo nome que as regras liam, então a troca não mexe na prova. As respostas estão em [`leitura-prova.json`](../testes/menu/leitura-prova.json). Ali os pedidos foram feitos quatro ao mesmo tempo. No uso é um por vez, e a leitura leva 2,5 s: é a mediana de 23 pedidos do conjunto de ajuste ([`leitura-tempo.json`](../testes/menu/leitura-tempo.json)). O primeiro levou 6,8 s, porque carregou o modelo.

**O que mudou depois desta medida.** Um revisor escreveu outros 39 pedidos que continuam uma conversa, e em 6 deles o modelo trocou o nome da função por um inventado: em "arredonda pra cima", leu `arredondar_pra_cima`. Agora o menu confere: um nome que não está no pedido, na conversa nem no arquivo anexado dá lugar à função que o código define. Ele também passou a dizer ao modelo que funções o arquivo anexado tem, e o nome certo saiu em 9 de 11 pedidos com arquivo, contra nenhum antes. Nos outros 2 o arquivo tinha duas funções, e o menu pergunta qual. Nos 180 pedidos da medida nada muda: o texto que vai para o modelo é o mesmo, e as notas também. Mas as regras novas só foram testadas nos pedidos que as motivaram, então ainda não têm uma medida independente.

## Trocar o modelo de base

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

A diferença não é de formato: das 86 respostas erradas dele nas duas primeiras formas, só 2 tinham erro de sintaxe ou um nome que não existe. E o teto continua no mesmo lugar. Nas cinco tarefas que estavam em zero, o OmniCoder acertou 2 de 50 pedidos, os dois com `/casos sim`. Um treino extra em programação sobre o mesmo modelo de 9B não bastou para elas. As respostas estão em [`prova-omnicoder.json`](../testes/programacao/prova-omnicoder.json).

## O Ornith na prova nova

Aqui ficam o método e o resultado da prova dele, e a rodada nova das 40 perguntas gerais do Matuta.

**Por quê.** A comparação de código com o Ornith é da versão anterior do Matuta, em 10 tarefas que depois serviram para ajustar o menu. Para comparar com a versão de agora, ele precisa fazer a prova das 20 tarefas novas.

**Método, escrito antes de rodar.** O `ornith-1.5:9b` vai como sai do `ollama run`, sem instrução e com a temperatura dele, do mesmo jeito que o Qwen: os 100 pedidos só com o pedido e os 20 pedidos comuns, com as mesmas sementes e o mesmo limite de 2.048 tokens. Roda uma vez, sem nenhum ajuste, e vale o que der. Escolhi duas comparações: o acerto do Matuta contra o dele, os dois só com o pedido, e o do Matuta com `/casos sim` contra o dele. A segunda mostra o que cada um entrega no uso, e não qual modelo é melhor, porque só o Matuta tem o menu que executa o código. Só digo que um acerta mais com p menor que 0,05. Com 20 tarefas, a prova só enxerga diferenças de uns 10 pontos para cima. Depois da correção automática, as respostas dele passam pela mesma segunda correção às cegas que as outras 400 tiveram.

**As perguntas gerais, também antes de rodar.** Falta o tempo de resposta da versão atual: a rodada que eu tinha com ela, de 36 em 40, foi feita de quatro em quatro perguntas. Faço as 40 de novo, uma por vez e com o Mac sem outra tarefa, como foi com o Qwen e com o Ornith. Esta rodada vale para o quadro inteiro (acerto, idioma, tempo e memória), seja qual for o resultado, e a de antes continua citada.

**O que aconteceu com a prova.** O Ornith tinha sido apagado deste Mac depois das primeiras medições, então a prova só rodou em 27/12/2026, com ele baixado de novo. Uma coisa saiu diferente das outras formas: a aceleração por repetição estava ligada no servidor dele, e a prova do Matuta e a do Qwen rodaram sem ela. Ela não muda a regra de sorteio, mas muda o arredondamento, e o texto pode sair outro. O efeito no acerto não foi medido.

**Resultado da prova.**

| Forma | Certas | Python | JavaScript | Tokens, mediana | Tokens, média |
|---|---|---|---|---|---|
| Ornith, só com o pedido | 47 de 100 (47%) | 25 de 50 | 22 de 50 | 227 | 277 |
| Ornith, pedido comum | 11 de 20 (55%) | 7 de 10 | 4 de 10 | 723 | 755 |

As duas primeiras linhas são as comparações escolhidas antes de rodar. As outras valem só como pista:

| Medida | Forma | Contra | Diferença | Intervalo de 95% | p | Tarefas |
|---|---|---|---|---|---|---|
| acerto | Matuta depois, só com o pedido | Ornith, só com o pedido | +6 pontos | -11 a +22 | 0,584 | 8 a favor, 4 contra |
| acerto | Matuta depois, com `/casos sim` | Ornith, só com o pedido | +12 pontos | -5 a +30 | 0,242 | 9 a favor, 4 contra |
| acerto | Ornith, só com o pedido | Qwen, só com o pedido | +2 pontos | -10 a +15 | 0,885 | 7 a favor, 5 contra |
| tokens | Matuta depois, só com o pedido | Ornith, só com o pedido | 72% do tamanho | 58% a 87% | 0,003 | 14 a favor, 5 contra |
| tokens | Matuta depois, pedido comum | Ornith, pedido comum | 34% do tamanho | 29% a 41% | menor que 0,001 | 20 a favor, 0 contra |

Nenhuma das duas escolhidas chega a p menor que 0,05, então não digo que um acerta mais que o outro.

**Segunda correção do Ornith.** As 100 respostas só com o pedido têm 96 textos diferentes, e os quatro revisores deram o mesmo veredito do corretor em 88 (92%). Rodei o contraexemplo dos outros 8. Em cinco o corretor aprovou e o revisor achou um defeito que os testes ocultos não cobrem: uma fila que se perde com valores repetidos, o `+` que não vira espaço no nome da chave, `iguais(NaN, 1)` que dá verdadeiro, um erro ao comparar dois `undefined` e uma data que vira `{}`, este discutível, porque o enunciado só fala em objetos simples. Nos outros três, da mesma tarefa, o corretor reprovou e o revisor aprovou: `diferenca({}, {toString: 1})` põe a chave em `alteradas`, porque `in` enxerga chaves herdadas. O enunciado não cita esse caso, mas pela letra dele a chave é nova, e o corretor não é injusto. A conta dos dois jeitos: 47 de 100 pelo corretor e 45 pelos revisores. O Matuta, nas mesmas contas, tem 53 e 51, então a diferença é de 6 pontos nas duas. Os revisores são agentes de IA, e não pessoas.

**Resultado das perguntas gerais.** A versão atual acertou 36 de 40. Na primeira rodada dela foram 36, e na versão anterior, 38. Raciocinou em português em 40 de 40. A resposta típica levou 16,6 s, contra 37,9 s da versão anterior. Uma conta que eu não tinha planejado, pergunta a pergunta, dá 45% do tempo do Qwen (de 33% a 62%) e 148% do tempo do Ornith (de 111% a 197%). As quatro erradas: duas perguntas de cálculo respondidas com um programa em Python, sem dizer o número (m03 e l10); uma sem resposta, porque o raciocínio encheu a janela de contexto (l09, "Quantos dias tem fevereiro de 2028?"); e a h03, uma armadilha sobre um físico inventado. Nela o Matuta negou que o físico exista, que é o que a pergunta testa, mas de um jeito que o critério não prevê ("Não há um físico brasileiro chamado..."), e ainda errou os ganhadores do Nobel de 1987: os nomes que deu são os de 1997. Deixei o corretor como estava, para não mudar a régua depois de ver a resposta. As respostas estão em [`pt-codigo-atual.json`](../testes/gerais/respostas/pt-codigo-atual.json).

## O motor em Rust

**Pergunta.** Dá para responder mais rápido com os mesmos pesos, sem acertar menos? A regra foi escrita antes: o Rust só vira o padrão do menu com ganho medido e sem perda.

**Método.** Os 100 pedidos da prova, só com o pedido, na temperatura do menu (0,2) e com as mesmas sementes da prova gravada, um por vez. No Ollama refiz três das cinco rodadas, intercaladas com as do Rust, para comparar o tempo na mesma máquina e no mesmo dia. O acerto do Rust é comparado com as cinco rodadas gravadas. Medido em 27/12/2026, com o Ollama 0.40.26.

| Medida | Rust | Ollama |
|---|---|---|
| Certas | 54 de 100 | 53 de 100 |
| Velocidade, em tokens por segundo | 40,5 | 23,4 |
| Tempo por resposta, média | 4,1 s | 7,2 s |
| Primeira palavra, mediana | 0,24 s | 0,39 s |
| Primeira palavra com o modelo fora da memória, 4 vezes | 1,3 a 1,6 s | 1,7 a 2,5 s |
| Energia da GPU por token | 0,349 J | 0,327 J |

A diferença no acerto é de 1 ponto (intervalo de 95% de -3 a +6, p = 1,000), e o Rust foi mais rápido nos 60 pares de pedidos. O texto nem sempre sai igual, pelo mesmo motivo da aceleração por repetição: conferir vários tokens juntos muda o arredondamento.

**Corrigir código.** Nas 13 correções de [`velocidade.py`](../testes/velocidade.py), contra o Ollama com a aceleração por repetição, a primeira versão do motor empatava: mais rápida em 7 de 13. Faltava copiar trechos longos da conversa. Com isso ela passou a ser mais rápida nas 13, com 57,9 tokens por segundo contra 44,5. O gatilho (12 tokens repetidos) e a largura da cópia (15) foram escolhidos em quatro dessas mesmas correções, então esse ganho pode ser um pouco otimista. Passaram nos testes ocultos 6 no Rust e 5 no Ollama. Depois dessa mudança refiz os 100 pedidos, e os textos saíram iguais aos de antes.

**Com o raciocínio ligado.** Nas 40 perguntas gerais, uma rodada, antes da cópia de trechos: 35 certas, contra 36 do Ollama, o que cabe no acaso. A resposta típica levou 11,4 s, contra 16,6 s, e as 40 raciocinaram em português. A rodada do Ollama é a gravada antes, sem semente fixa, então a comparação do tempo é aproximada.

**Conversas longas.** Na primeira versão o auxiliar relia a conversa inteira a cada pergunta. Em uma conversa de 5.600 tokens, uma resposta curta levava 1,72 s, contra 1,17 s sem o auxiliar (medição feita antes do ajuste, sem arquivo salvo). Agora ele guarda o que leu, como o modelo principal. A medida é do [`conversas.py`](../testes/conversas.py), e os dados estão em [`conversas.json`](../testes/conversas.json):

| Contexto, em tokens | Rust | Rust sem o auxiliar | Ollama |
|---|---|---|---|
| 811 | 0,57 s | 1,07 s | 0,99 s |
| 2.778 | 0,68 s | 1,10 s | 0,98 s |
| 5.555 | 0,71 s | 1,18 s | 0,98 s |

São respostas de 18 a 20 tokens, a segunda e a terceira pergunta de cada conversa, uma rodada. A primeira pergunta, que lê o texto colado, leva 11,7 s no maior contexto, contra 8,3 s sem o auxiliar e 10,9 s no Ollama.

Depois da revisão que trouxe esse ajuste, refiz os 100 pedidos: 54 certas, 99 textos idênticos aos de antes e 4,2 s por resposta ([`prova-rust-revisao.json`](../testes/programacao/prova-rust-revisao.json)).

**Decisão.** O Rust virou o padrão quando está instalado, com o Ollama de reserva. O custo é 7% a mais de energia da GPU por token e um modelo auxiliar de 533 MB.

As respostas estão em [`prova-rust.json`](../testes/programacao/prova-rust.json), [`velocidade-rust.json`](../testes/velocidade-rust.json) e [`motor-rust.json`](../testes/gerais/motor-rust.json).
