# Pendências

> Este documento descreve a versão anterior do Matuta, feita sobre o Qwen3.5 9B. Os números da versão atual, sobre o Gemma 4 12B, estão no [README](README.md).

Atualizado em 27/12/2026.

## No Mac

- [ ] Fechar e abrir o Ollama. O ajuste de velocidade e o limite de memória só passam a valer depois disso.

## Quando voltar ao projeto

1. **Código em inglês, conversa em português.** O código pode ficar todo em inglês. As respostas e o pensamento continuam em português. Hoje a instrução manda manter o idioma do código, e na maioria dos pedidos o menu ainda pede comentários em português (`instrucoes`, em `menu/codigo.py`). Mudar esses textos muda o que o modelo recebe, então a prova precisa rodar de novo com a versão nova. Dá para fazer junto com o item 2, que também muda a instrução.
2. **Melhorar a lógica.** Nos 10 problemas de lógica, o Matuta acertou 8, contra 9 do Qwen e 10 do Ornith. Na primeira rodada da mesma versão foram 10 de 10, então parte disso pode ser acaso. A pista: nas duas que ele errou, a resposta certa já estava no raciocínio, e ele se perdeu tentando encaixar a resposta no formato de código que a instrução pede. Isso também aconteceu em duas contas. Em "Quantos dias tem fevereiro de 2028?", ele repetiu o mesmo código até encher a janela. Vale testar uma frase na instrução (`menu/Modelfile.codigo`) para que pergunta que não é de código receba a resposta direta, e um corte para raciocínio que se repete. Para medir, faltam perguntas novas de lógica, porque estas já foram lidas, e a prova de programação precisa rodar de novo.
3. **Página de resultados na internet.** Ela ainda diz que o Ornith não fez a prova das 20 tarefas. Ele fez em 27/12/2026, e o resultado está [no estudo](docs/estudo.md#o-ornith-na-prova-nova).
4. **Testar `/casos sim` com pessoas.** Na prova, quem confirma os casos sugeridos é a solução de referência, que nunca erra. O ganho medido é o melhor caso possível.
5. **Aumentar a prova.** Com 20 tarefas, uma diferença real de 10 pontos aparece em menos da metade das vezes, e só as de uns 15 aparecem com 80% de chance. O ganho de 6 pontos com `/casos sim` pode ser real ou acaso, e esta prova não consegue dizer qual dos dois. Para enxergar 6 pontos com 80% de chance seriam de 100 a 130 tarefas, com 5 pedidos cada. A conta é (2,8 × desvio ÷ diferença)², com o desvio entre tarefas medido na prova, de 22 a 24 pontos.
6. **Medir de novo a leitura do pedido em conversas.** As regras para continuação ("arredonda pra cima") e para arquivo anexado foram testadas só nos pedidos que as motivaram. Falta um conjunto novo, escrito por quem não viu o projeto.
7. **Tentar as cinco tarefas que ficam em zero.** Nem a instrução, nem o laço, nem o OmniCoder resolveram. O caminho que falta testar é um modelo maior, e 16 GB de memória limitam a escolha.
8. **Raciocínio que não termina.** Com o raciocínio ligado, 3 das 80 perguntas gerais ficaram sem resposta, cada uma uma vez só, porque o pensamento encheu a janela de contexto.

## Achados de 27/12/2026 que ficaram

- **Respostas que inventam detalhes contam como certas.** O critério confere só o fato perguntado. Nas armadilhas, o Qwen cita obras que Machado de Assis não escreveu (h02), e o Ornith afirma que a pesquisadora inventada é professora da USP (h09) e que o físico inventado foi professor lá (h03). Um critério que reprove isso precisa ser aplicado aos três modelos e muda o placar publicado. Decidir antes de mexer em `testes/gerais/perguntas.py`.
- **A primeira pergunta com um texto grande colado é mais lenta no motor em Rust**, porque o modelo auxiliar também o lê: 11,7 s, contra 8,3 s sem o auxiliar, em 5.555 tokens. As perguntas seguintes não pagam isso.

## Da prova de 16 pedidos

- **Média inteira em Java nos extremos.** O modelo erra com e sem exemplos. Uma dica na instrução com a fórmula resolve, mas entrega a resposta da própria prova e foi retirada.
- **Conta com duas porcentagens.** "15% de desconto e depois 10% de acréscimo" sobre R$ 240 sai 218,4 no lugar de 224,4, sem aviso. O `/pensar auto` não foi medido nesse pedido.
- **Perguntas novas.** Só 4 dos 16 pedidos ficaram de fora das regras. Para medir se as instruções por área ajudam de verdade, faltam pedidos escritos por quem não as viu.

## Defeitos raros que ficaram

Vieram da quarta revisão do menu. Os que tinham conserto no código foram corrigidos em 27/12/2026. Nenhum aparece no uso comum, e todos têm um jeito de contornar.

| O que acontece | O que fazer |
|---|---|
| O pedido fala de SQL, a resposta vem em Python com um exemplo de SQL, e o menu diz que não sabe conferir | Escreva "em Python" no pedido |
| Cada caso sugerido começa do zero, então uma função que guarda estado, como `proximo_id()`, reprova | Escreva a sequência em `/exemplos`, que roda as linhas no mesmo programa |
| A conexão com o Ollama cai na leitura do pedido, e o menu diz que não entendeu | Repita o pedido |
| Uma colagem de mais de 1 KB durante a resposta atrasa o Ctrl+C até a resposta acabar. É limite do terminal do macOS | Cole depois que a resposta terminar |
