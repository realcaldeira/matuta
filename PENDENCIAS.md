# Pendências

Atualizado em 22/12/2026.

## Para terminar esta versão

- [ ] Medir a velocidade com e sem o ajuste de repetição, e decidir se ele fica ligado.
- [ ] Rodar o Ornith na prova das 20 tarefas.
- [ ] Atualizar o README com esses dois resultados.
- [ ] Instalar no Mac e testar com o modelo de verdade.
- [ ] Atualizar a página de resultados.
- [ ] Apagar do Ollama os modelos usados só nos testes.
- [ ] Enviar para o GitHub.

## Próximos passos do estudo

1. **Testar `/casos sim` com pessoas.** Na prova, quem confirma os casos sugeridos é a solução de referência, que nunca erra. O ganho medido é o melhor caso possível.
2. **Aumentar a prova.** Com 20 tarefas, só aparecem diferenças de uns 10 pontos para cima. O ganho de 6 pontos com `/casos sim` pode ser real ou acaso, e esta prova não consegue dizer qual dos dois.
3. **Medir de novo a leitura do pedido em conversas.** As regras para continuação ("arredonda pra cima") e para arquivo anexado foram testadas só nos pedidos que as motivaram. Falta um conjunto novo, escrito por quem não viu o projeto.
4. **Tentar as cinco tarefas que ficam em zero.** Nem a instrução, nem o laço, nem o OmniCoder resolveram. O caminho que falta testar é um modelo maior, e 16 GB de memória limitam a escolha.
5. **Raciocínio que não termina.** Em 2 das 40 perguntas gerais, com o raciocínio ligado, a resposta não sai.

## Defeitos raros que ficaram

Vieram da quarta revisão do menu. Nenhum aparece no uso comum, e todos têm um jeito de contornar.

| O que acontece | O que fazer |
|---|---|
| O pedido fala de SQL, a resposta vem em Python com um exemplo de SQL, e o menu diz que não sabe conferir | Escreva "em Python" no pedido |
| O modelo entrega duas funções em blocos separados, e só o primeiro bloco é executado | Peça as duas "em um bloco só" |
| Cada caso sugerido começa do zero, então uma função que guarda estado, como `proximo_id()`, reprova | Escreva a sequência em `/exemplos`, que roda as linhas no mesmo programa |
| A conexão com o Ollama cai na leitura do pedido, e o menu diz que não entendeu | Repita o pedido |
| Ctrl+C na pergunta "Executar para conferir?" tira a pergunta e o código da conversa | Responda `n` |
| Código certo é reprovado se lê do teclado com `input()`, chama `unittest.main()` ou abre um servidor | Peça só a função |
| Falta uma biblioteca que se instala com um nome e se importa com outro, como BeautifulSoup (`bs4`) ou Pillow (`PIL`), e o menu gasta as três tentativas em vez de avisar | Instale a biblioteca, ou peça sem exemplos |
| Exemplo escrito com `print(...)` em volta, com numeração `1 - ` na frente ou com `date(...)` reprova código certo | Escreva só a chamada, como `soma(2, 3) -> 5` |
| Um objeto Python de classe sem `__eq__` nunca é igual ao esperado | Compare o que um método devolve |
| Uma colagem de mais de 1 KB durante a resposta atrasa o Ctrl+C até a resposta acabar. É limite do terminal do macOS | Cole depois que a resposta terminar |
