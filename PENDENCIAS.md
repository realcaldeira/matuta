# Pendências

Atualizado em 22/12/2026.

## No Mac

- [ ] Fechar e abrir o Ollama. O ajuste de velocidade e o limite de memória só passam a valer depois disso.

## Quando voltar ao projeto

1. **Código em inglês, conversa em português.** O código pode ficar todo em inglês. As respostas e o pensamento continuam em português. Hoje a instrução manda manter o idioma do código, e na maioria dos pedidos o menu ainda pede comentários em português (`instrucoes`, em `menu/codigo.py`). Mudar esses textos muda o que o modelo recebe, então a prova precisa rodar de novo com a versão nova. Dá para fazer junto com o item 2, que também muda a instrução.
2. **Melhorar a lógica.** Nos 10 problemas de lógica, o Matuta acertou 8, contra 9 do Qwen e 10 do Ornith. Na primeira rodada da mesma versão foram 10 de 10, então parte disso pode ser acaso. A pista: nas duas que ele errou, a resposta certa já estava no raciocínio, e ele se perdeu tentando encaixar a resposta no formato de código que a instrução pede. Isso também aconteceu em duas contas. Em "Quantos dias tem fevereiro de 2028?", ele repetiu o mesmo código até encher a janela. Vale testar uma frase na instrução (`menu/Modelfile.codigo`) para que pergunta que não é de código receba a resposta direta, e um corte para raciocínio que se repete. Para medir, faltam perguntas novas de lógica, porque estas já foram lidas, e a prova de programação precisa rodar de novo.
3. **Rodar o Ornith na prova das 20 tarefas.** Ele não está mais neste Mac, e esta versão foi fechada sem baixar nenhum modelo. O método está escrito [no estudo](docs/estudo.md#o-ornith-ainda-não-fez-a-prova-nova). Os comandos estão no fim deste arquivo.
4. **Testar `/casos sim` com pessoas.** Na prova, quem confirma os casos sugeridos é a solução de referência, que nunca erra. O ganho medido é o melhor caso possível.
5. **Aumentar a prova.** Com 20 tarefas, uma diferença real de 10 pontos aparece em menos da metade das vezes, e só as de uns 15 aparecem com 80% de chance. O ganho de 6 pontos com `/casos sim` pode ser real ou acaso, e esta prova não consegue dizer qual dos dois. Para enxergar 6 pontos com 80% de chance seriam de 100 a 130 tarefas, com 5 pedidos cada. A conta é (2,8 × desvio ÷ diferença)², com o desvio entre tarefas medido na prova, de 22 a 24 pontos.
6. **Medir de novo a leitura do pedido em conversas.** As regras para continuação ("arredonda pra cima") e para arquivo anexado foram testadas só nos pedidos que as motivaram. Falta um conjunto novo, escrito por quem não viu o projeto.
7. **Tentar as cinco tarefas que ficam em zero.** Nem a instrução, nem o laço, nem o OmniCoder resolveram. O caminho que falta testar é um modelo maior, e 16 GB de memória limitam a escolha.
8. **Raciocínio que não termina.** Com o raciocínio ligado, 3 das 80 perguntas gerais ficaram sem resposta, cada uma uma vez só, porque o pensamento encheu a janela de contexto.

## Defeitos raros que ficaram

Vieram da quarta revisão do menu. Nenhum aparece no uso comum, e todos têm um jeito de contornar.

| O que acontece | O que fazer |
|---|---|
| O pedido fala de SQL, a resposta vem em Python com um exemplo de SQL, e o menu diz que não sabe conferir | Escreva "em Python" no pedido |
| O modelo entrega duas funções em blocos separados, e só um dos blocos é executado | Peça as duas "em um bloco só" |
| Cada caso sugerido começa do zero, então uma função que guarda estado, como `proximo_id()`, reprova | Escreva a sequência em `/exemplos`, que roda as linhas no mesmo programa |
| A conexão com o Ollama cai na leitura do pedido, e o menu diz que não entendeu | Repita o pedido |
| Ctrl+C na pergunta "Executar para conferir?" tira a pergunta e o código da conversa | Responda `n` |
| Código certo é reprovado se lê do teclado com `input()`, chama `unittest.main()` ou abre um servidor | Peça só a função |
| Falta uma biblioteca que se instala com um nome e se importa com outro, como BeautifulSoup (`bs4`) ou Pillow (`PIL`), e o menu gasta as três tentativas em vez de avisar | Instale a biblioteca, ou peça sem exemplos |
| Exemplo escrito com `print(...)` em volta, com numeração `1 - ` na frente ou com `date(...)` reprova código certo | Escreva só a chamada, como `soma(2, 3) -> 5` |
| Um objeto Python de classe sem `__eq__` nunca é igual ao esperado | Compare o que um método devolve |
| Uma colagem de mais de 1 KB durante a resposta atrasa o Ctrl+C até a resposta acabar. É limite do terminal do macOS | Cole depois que a resposta terminar |

## Comandos para o Ornith

O download é de 6,6 GB. Com um servidor que atenda quatro pedidos ao mesmo tempo (`OLLAMA_NUM_PARALLEL=4`):

```bash
ollama pull ornith-1.5:9b
cd testes/programacao
python3 laco.py prova-ornith.json --tarefas prova --rodadas 5 --so sem --modelo ornith-1.5:9b --nome Ornith --juntos 4
python3 laco.py prova-ornith.json --tarefas prova --rodadas 1 --so livre --modelo ornith-1.5:9b --nome Ornith --juntos 4
python3 comparar.py prova.json prova-omnicoder.json prova-ornith.json --placar placar-prova.json
cd ../.. && python3 docs/graficos.py && python3 docs/graficos.py --resultados
```

As comparações com ele já estão no `comparar.py` e aparecem quando o arquivo existe. Depois faltam duas coisas: a segunda correção às cegas, como no método, e trocar à mão os textos que dizem que ele não fez a prova. São o rodapé da figura (`rodape_atual`, em `docs/graficos.py`), o README, `docs/resultados.md`, `docs/estudo.md` e a página de resultados na internet. A figura do README se acerta sozinha.
