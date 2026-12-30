# O app

O mesmo Matuta em Mac, Windows e Linux. O modelo começa desligado, e nada funciona até você clicar em **Ligar o modelo**. Ele fica ligado, ocupando memória, até você clicar em **Desligar o modelo** ou sair do app.

## Instalar

| Sistema | Arquivo | Na primeira abertura |
|:---|:---|:---|
| Mac com chip Apple, macOS 14 ou mais novo | [`Matuta-Mac.dmg`](https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Mac.dmg) | Arraste para Aplicativos e abra. No aviso, clique em **OK**, vá em **Ajustes do Sistema › Privacidade e Segurança** e clique em **Abrir Mesmo Assim**. |
| Windows 10 ou 11, 64 bits | [`Matuta-Windows.exe`](https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Windows.exe) | No aviso do SmartScreen, clique em **Mais informações** e em **Executar assim mesmo**. |
| Ubuntu, Debian e derivados, 64 bits | [`Matuta-Linux.deb`](https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Linux.deb) | `sudo apt install ./Matuta-Linux.deb` |
| Outro Linux, 64 bits | [`Matuta-Linux.AppImage`](https://github.com/realcaldeira/matuta/releases/latest/download/Matuta-Linux.AppImage) | `chmod +x Matuta-Linux.AppImage` e abra o arquivo. Usa o WebKitGTK 4.1 do sistema. Se faltar, o app diz qual pacote instalar. |

Os avisos aparecem porque os instaladores ainda não têm assinatura paga da Apple e da Microsoft. Para conferir o arquivo, compare com o `SHA256SUMS.txt` da mesma [versão](https://github.com/realcaldeira/matuta/releases/latest).

Depois o app mostra o que falta:

1. **Ollama**, o programa gratuito que roda o modelo. O botão abre a página dele.
2. **O modelo**, um download de 7,3 GB, uma vez só. Dá para pausar e continuar.

Recomendado: 16 GB de memória. O app é leve, e o modelo não: ligado, ele ocupa perto de 7 GB de memória. Ao desligar, ela volta para o sistema. Sem placa de vídeo compatível, o modelo responde bem mais devagar.

### O navegador

O [Ghostab](https://github.com/realcaldeira/Ghostab) já vem no app. Falta colocar a extensão no Chrome, uma vez só. Escolha **Navegador** e clique em **Conectar o Chrome** (o botão também está em **Ajustes**):

1. **Abrir o Chrome** copia o endereço `chrome://extensions`. Cole na barra do Chrome e aperte Enter.
2. Ligue o **Modo do desenvolvedor**, no alto da página, à direita.
3. **Mostrar a pasta** abre a pasta do Ghostab. Arraste-a para a página, ou clique em **Carregar sem compactação** e escolha essa pasta.

O Matuta percebe sozinho quando a extensão entra. Se ela já estava no Chrome, pode levar meio minuto para responder.

### Montar a partir do código, no Mac

```bash
python3 scripts/instalar.py --app
```

Usa o perfil que já está no Ollama e o motor em Rust, se estiver instalado. Precisa das ferramentas da Apple (`xcode-select --install`). O instalador procura o Ghostab e o Rasante ao lado deste projeto. O Ghostab é copiado para a pasta de dados do Matuta: rode o instalador de novo para atualizá-lo. Em outro lugar, use `--ghostab pasta` e `--rasante caminho/Rasante.app`.

## Usar

`Ctrl+Alt+M` (`⌃⌥M` no Mac) mostra e esconde a janela com o app aberto. No Mac, fechar a janela não fecha o app: o “M” do Matuta continua na barra de menus. No Windows e no Linux, fechar a janela sai do app e desliga o modelo.

| Modo | O que faz |
|:---|:---|
| **Conversar** | Responde e escreve código no próprio computador. Aceita arquivos de texto e pastas. |
| **Navegador** | Propõe um passo por vez no Chrome, pelo Ghostab, e mostra a página depois de cada um. |
| **Apps do Mac** | Passa o pedido ao [Rasante](https://github.com/realcaldeira/rasante), que age no app escolhido em **Agir em**. Só aparece no Mac, e precisa do Rasante instalado. |

**Ferramentas**, na barra lateral, mostra se o Ghostab e o Rasante estão prontos, abre cada um e leva à página deles no GitHub.

### Esforço e raciocínio

O botão **Esforço**, embaixo do texto, vale para Conversar e Navegador e fica salvo:

| Esforço | Em Conversar | Passos no Navegador |
|:---|:---|---:|
| **Baixo** | Responde direto. | até 15 |
| **Médio** | Raciocina só quando há conta ou dedução. | até 20 |
| **Alto** | Raciocina antes de toda resposta e pode escrever mais. | até 30 |
| **Máximo** | O mesmo do Alto e, no fim, confere a própria resposta e corrige se achar erro. | até 40 |

Quanto maior, mais demorado. No mesmo botão, **Mostrar o raciocínio** deixa aberto em cada resposta o caminho que o modelo fez. Desligado, ele continua lá: clique em **Raciocínio**.

### Conversar com arquivos

No modo Conversar, dá para usar o que está no seu computador:

- **Anexar arquivo** abre a janela do sistema para escolher arquivos de texto. Eles vão só na próxima pergunta.
- **Escolher pasta** abre a mesma janela para escolher uma pasta. Ela fica até você tirá-la, e cada pergunta usa a lista de arquivos e os que combinam com o pedido. Cite o nome de um arquivo para ele ir primeiro. O Matuta só lê: não muda nem apaga nada. Pastas ocultas, dependências, chaves, `.env` e arquivos que não são texto ficam de fora.

No Mac, os ajustes são os mesmos do menu no terminal. Trocar o motor ou a memória liga o modelo de novo na hora. Os comandos `/teste`, `/casos`, `/exemplos` e a revisão continuam só no terminal do Mac, em `ollama run matuta-gemma`.

## O que ele não faz sozinho

- O código da conversa sai sem teste, e pode ter erro. Para o Matuta testar antes de entregar, use `/casos sim` no terminal do Mac.
- No Navegador, cada passo espera um clique. **Fazer e seguir sem perguntar** libera os passos simples daquele pedido. Botões de enviar, apagar, comprar, pagar ou confirmar, a tecla Enter e a ida para um site não citado perguntam, a menos que você libere.
- O seletor **Pergunta antes**, ao lado do esforço, tem três opções: **Perguntar antes**, **Escolher item por item** e **Fazer tudo sem perguntar**. Começa tudo desligado, e a escolha fica salva. Com **Comprar e pagar** ligado, o Matuta pode gastar dinheiro de verdade sem avisar.
- Senhas e cartões nunca são digitados pelo Matuta, mesmo com tudo liberado.
- **Ir para a aba** traz para a frente a aba do Chrome em que o Matuta está mexendo.
- O texto das páginas entra como dado, e não como ordem. A lista de palavras que marca um botão como arriscado pode deixar passar um nome incomum: leia o passo antes de liberar.
- No Mac, os comandos diretos ("abre", "clica em") são resolvidos pelo Rasante sem IA. Os outros usam a IA configurada no Rasante, que pode receber o conteúdo da janela: o app avisa e espera a resposta, a menos que você libere **Usar a IA do Rasante**.
- Quando o Rasante pede confirmação, ele para, e o último clique é seu, mesmo com tudo liberado.

## Por dentro

`mac/Matuta.swift` é a janela do Mac, e `desktop/src/main.rs` a do Windows e do Linux. As duas usam o navegador que já vem no sistema (WebKit no Mac, WebView2 no Windows e WebKitGTK no Linux), e por isso o app é pequeno. Elas abrem `menu/chat.py`, um servidor que só escuta em `127.0.0.1`, em uma porta e com uma chave que mudam a cada abertura, e que termina junto com o app. Outra página não consegue mandar pedidos: o servidor confere a chave, o endereço e a origem. Com o modelo desligado, ele recusa qualquer pedido. `menu/bridge.py` conversa com a extensão do Ghostab no Chrome, sem Node.js. Se a ponte do próprio Ghostab já estiver aberta, o Matuta usa essa. `menu/chat_tools.py` fala com o Ghostab e o Rasante. `menu/model_setup.py` liga o Ollama e baixa o modelo.

As conversas ficam só no seu computador, na pasta `conversas` dos dados do Matuta:

| Sistema | Pasta de dados |
|:---|:---|
| Mac | `~/Library/Application Support/MatutaGemma` |
| Windows | `%LOCALAPPDATA%\Matuta` |
| Linux | `~/.local/share/matuta` |

`scripts/package_app.py` monta o instalador do sistema em que roda. O GitHub testa e monta os três a cada mudança, e publica uma versão a cada tag `v*`.
