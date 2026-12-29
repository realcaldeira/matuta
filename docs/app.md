# O app do Mac

O Matuta também abre como aplicativo. O modelo começa desligado, e nada funciona até você clicar em **Ligar o modelo**. Ele fica ligado, ocupando memória, até você clicar em **Desligar o modelo** ou sair do app (`⌘Q`).

## Instalar

```bash
python3 scripts/instalar.py --app
```

Monta o `Matuta.app` em Aplicativos com o perfil que já está no Ollama. Precisa das ferramentas da Apple (`xcode-select --install`). O instalador completo faz o mesmo no fim.

O Ghostab e o Rasante são opcionais. O instalador procura os dois ao lado deste projeto, e o Rasante também em Aplicativos. Em outro lugar, use `--ghostab pasta` e `--rasante caminho/Rasante.app`.

## Usar

`⌃⌥M` mostra e esconde a janela com o app aberto. Fechar a janela não fecha o app: o jabuti continua na barra de menus.

| Modo | O que faz |
|:---|:---|
| **Conversar** | Responde e escreve código no próprio Mac. Aceita arquivos de texto. |
| **Navegador** | Propõe um passo por vez no Chrome, pelo Ghostab, e mostra a página depois de cada um. |
| **Mac** | Passa o pedido ao Rasante, que age no app escolhido. |

Os ajustes são os mesmos do menu no terminal. Trocar o motor ou a memória liga o modelo de novo na hora. Os comandos `/teste`, `/casos`, `/exemplos` e a revisão continuam só no terminal, em `ollama run matuta-gemma`.

## O que ele não faz sozinho

- O código da conversa sai sem teste, e pode ter erro. Para o Matuta testar antes de entregar, use `/casos sim` no terminal.
- No Navegador, cada passo espera um clique. **Fazer e seguir sem perguntar** libera os passos simples, mas botões de enviar, apagar, comprar, pagar ou confirmar, a tecla Enter e a ida para um site não citado sempre perguntam.
- Senhas e cartões nunca são digitados pelo Matuta.
- O texto das páginas entra como dado, e não como ordem. A lista de palavras que marca um botão como arriscado pode deixar passar um nome incomum: leia o passo antes de liberar.
- No Mac, os comandos diretos ("abre", "clica em") são resolvidos pelo Rasante sem IA. Os outros usam a IA configurada no Rasante, que pode receber o conteúdo da janela: o app avisa e espera a resposta.
- Quando o Rasante pede confirmação, ele para, e o último clique é seu.

## Por dentro

`mac/Matuta.swift` é a janela. Ela abre `menu/chat.py`, um servidor que só escuta em `127.0.0.1`, em uma porta e com uma chave que mudam a cada abertura, e que termina junto com o app. Outra página não consegue mandar pedidos: o servidor confere a chave, o endereço e a origem. Com o modelo desligado, ele recusa qualquer pedido. `menu/chat_tools.py` fala com o Ghostab e o Rasante. As conversas ficam em `~/Library/Application Support/MatutaGemma/conversas`, legíveis só pelo seu usuário.
