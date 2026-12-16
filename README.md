# Teclado Virtual

Aplicativo em Python com Tkinter e ttk para digitar texto na janela escolhida. Envia eventos de pressionar e soltar teclas pelo XTEST do X11, sem usar a área de transferência para colar no destino.

![Interface do Teclado Virtual com o texto, a contagem e o controle de velocidade](docs/interface.png)

## Como usar

1. Copie o texto e clique em **Colar texto** ou escreva diretamente na caixa.
2. A opção **Aguardar** vem marcada com **5 s**. Ajuste o tempo, a velocidade e o teclado de destino se desejar.
3. Confira as quebras de linha. Com a opção **Enviar Enter** marcada, cada quebra pressiona Enter e cada tabulação pressiona Tab. Em chats e terminais isso pode enviar mensagens ou executar comandos. Desmarque a opção para substituir ambos por espaços.
4. Clique em **Enviar em 5 s** e selecione o campo de destino. A contagem começa no clique em Enviar. Se desmarcar **Aguardar**, a digitação começa assim que outra janela receber o foco. Nesse modo, o envio é cancelado se você permanecer no Teclado Virtual por 15 segundos.
5. Use **Esc** ou **Parar** para interromper. O aplicativo mantém o texto disponível para edição.

A cada caractere o programa confere se o foco do X11 continua na mesma janela. Campos diferentes dentro de uma mesma janela podem compartilhar o foco do X11. Evite mudar de campo, aba ou janela durante a digitação. Desative o Caps Lock e solte as teclas modificadoras antes de começar.

## Teclado de destino

- **Sistema (Linux)** usa os dois primeiros níveis do mapa de teclado do X11. Para caracteres sem tecla direta ou combinação de acento disponível, envia Ctrl+Shift+U, o código Unicode e espaço. O programa de destino precisa aceitar essa sequência. Alguns aplicativos e consoles podem interpretar o atalho de outra forma.
- **Brasileiro (ABNT2)** envia as posições das teclas de um teclado brasileiro, mesmo quando o computador de origem usa teclado americano. É uma opção para uma máquina virtual configurada com ABNT2. Caracteres sem combinação prevista interrompem a preparação antes da primeira tecla.

Teste primeiro com uma frase curta em um editor. Aplicativos que capturam o teclado, incluindo algumas máquinas virtuais, podem interceptar Esc. Nesse caso, mantenha Esc pressionado ou use **Parar**. O aplicativo não grava o conteúdo em arquivo.

## Executar no Linux

Requer Python 3.10 ou superior com Tk, ambiente gráfico X11 e extensão XTEST. Não há suporte a Wayland. No Ubuntu, os pacotes de sistema necessários são `python3-tk` e `python3-venv`.

Na primeira execução após clonar o projeto, prepare o ambiente na pasta do repositório.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Para abrir o programa, execute `./iniciar.sh` ou `.venv/bin/python app.py`. Não é preciso ativar a virtualenv.

## Testes

```sh
.venv/bin/python -m unittest -v
```

Os testes de interface enviam teclas e rodam somente com ativação explícita num servidor Xvfb isolado. Para incluir esses testes, instale `xvfb` e `xauth` e execute o comando abaixo.

```sh
xvfb-run -a env TESTE_XVFB=1 XDG_SESSION_TYPE=x11 .venv/bin/python -m unittest -v
```
