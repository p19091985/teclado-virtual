"""Interface do Teclado Virtual."""

import math
import time
import tkinter as tk
from tkinter import ttk

from Xlib.error import ConnectionClosedError, DisplayError, XError

from teclado import PERFIS, Teclado, preparar

FUNDO = "#F5F6FA"
TINTA = "#17213C"
CINZA = "#55617A"
ROXO = "#5742CF"
BORDA = "#D4D9E6"
ERRO = "#A52B40"
FONTE = "Noto Sans"


def icone():
    img = tk.PhotoImage(width=48, height=48)
    for y, margem in enumerate((8, 5, 4, 3, 2, 1, 1, 1, 0)):
        img.put(ROXO, to=(margem, y, 48 - margem, 48 - y))
    img.put("white", to=(7, 13, 41, 35))
    img.put(ROXO, to=(9, 15, 39, 33))
    for y in (18, 23):
        for x in range(11, 38, 5):
            img.put("white", to=(x, y, x + 3, y + 3))
    img.put("white", to=(15, 28, 33, 30))
    return img


def estilos():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure(".", font=(FONTE, 10), background=FUNDO, foreground=TINTA)
    s.configure("Titulo.TLabel", font=(FONTE, 18, "bold"))
    s.configure("Secao.TLabel", font=(FONTE, 10, "bold"))
    s.configure("Nota.TLabel", font=(FONTE, 9), foreground=CINZA)
    s.configure(
        "TButton",
        padding=(12, 6),
        background="white",
        bordercolor=BORDA,
        lightcolor="white",
        darkcolor="white",
        focuscolor=ROXO,
    )
    s.map("TButton", background=[("active", "#EAE7FF")])
    for nome, cor, hover in (("Acao", ROXO, "#4330B0"), ("Parar", ERRO, "#891D32")):
        classe = nome + ".TButton"
        s.configure(
            classe, padding=(18, 10), font=(FONTE, 10, "bold"), foreground="white", focuscolor=cor
        )
        for prop in ("background", "bordercolor", "lightcolor", "darkcolor"):
            s.map(classe, **{prop: [("active", hover), ("!active", cor)]})
    s.configure(
        "TCombobox",
        padding=6,
        arrowsize=13,
        bordercolor=BORDA,
        lightcolor="white",
        darkcolor="white",
        arrowcolor=CINZA,
    )
    s.map(
        "TCombobox",
        fieldbackground=[("readonly", "white")],
        selectbackground=[("readonly", "white")],
        selectforeground=[("readonly", TINTA)],
    )
    s.configure("TCheckbutton", indicatorbackground="white")
    s.map("TCheckbutton", background=[("active", FUNDO)])
    s.layout(
        "Fina.Horizontal.TProgressbar",
        [
            (
                "Horizontal.Progressbar.trough",
                {
                    "sticky": "nswe",
                    "children": [("Horizontal.Progressbar.pbar", {"side": "left", "sticky": "ns"})],
                },
            )
        ],
    )
    s.configure(
        "Fina.Horizontal.TProgressbar",
        thickness=5,
        troughcolor="#E2E5F0",
        background=ROXO,
        borderwidth=0,
        bordercolor="#E2E5F0",
        lightcolor=ROXO,
        darkcolor=ROXO,
    )
    s.configure(
        "Vertical.TScrollbar",
        arrowsize=12,
        troughcolor="white",
        background="#DFE3F0",
        bordercolor="white",
        arrowcolor=CINZA,
    )


class Aplicativo:
    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title("Teclado Virtual")
        raiz.configure(bg=FUNDO)
        raiz.minsize(660, 550)
        self.imagem = icone()
        raiz.iconphoto(True, self.imagem)
        estilos()
        self.motor = None
        self.pendente = None
        self.controles = []
        painel = ttk.Frame(raiz, padding=(26, 22))
        painel.pack(fill="both", expand=True)
        painel.columnconfigure(0, weight=1)
        painel.rowconfigure(2, weight=1)

        topo = ttk.Frame(painel)
        topo.grid(row=0, sticky="ew", pady=(0, 19))
        ttk.Label(topo, image=self.imagem).pack(side="left", padx=(0, 14))
        ttk.Label(topo, text="Teclado Virtual", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(
            topo, text="Clique em Enviar e depois no campo que vai receber o texto.", foreground=CINZA
        ).pack(anchor="w")

        barra = ttk.Frame(painel)
        barra.grid(row=1, sticky="ew", pady=(0, 8))
        ttk.Label(barra, text="Texto para digitar", style="Secao.TLabel").pack(side="left")
        for nome, comando in (("Limpar", self.limpar), ("Colar texto", self.colar)):
            botao = ttk.Button(barra, text=nome, command=comando, cursor="hand2")
            botao.pack(side="right", padx=(8, 0))
            self.controles.append(botao)
        quadro = tk.Frame(
            painel, bg="white", highlightthickness=1, highlightbackground=BORDA, highlightcolor=ROXO
        )
        quadro.grid(row=2, sticky="nsew")
        self.editor = tk.Text(
            quadro,
            width=70,
            height=10,
            font=(FONTE, 11),
            padx=14,
            pady=12,
            wrap="word",
            undo=True,
            borderwidth=0,
            highlightthickness=0,
            background="white",
            foreground=TINTA,
            insertbackground=ROXO,
            selectbackground="#DCD7FF",
            selectforeground=TINTA,
            spacing2=2,
            spacing3=3,
        )
        rolagem = ttk.Scrollbar(quadro, command=self.editor.yview)
        self.editor.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<<Modified>>", self.atualizar)
        self.editor.bind("<FocusIn>", lambda e: quadro.configure(highlightbackground=ROXO))
        self.editor.bind("<FocusOut>", lambda e: quadro.configure(highlightbackground=BORDA))
        self.editor.bind("<Control-a>", self.selecionar)
        self.resumo = ttk.Label(painel, style="Nota.TLabel")
        self.resumo.grid(row=3, sticky="e", pady=(5, 15))

        opcoes = ttk.Frame(painel)
        opcoes.grid(row=4, sticky="ew")
        self.usar_atraso = tk.BooleanVar(raiz, value=True)
        self.flag_atraso = ttk.Checkbutton(
            opcoes, text="Aguardar", variable=self.usar_atraso, command=self.atualizar
        )
        self.flag_atraso.grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.controles.append(self.flag_atraso)
        self.atraso = self.opcao(opcoes, 0, None, ("2 s", "3 s", "5 s", "8 s", "10 s", "15 s"), 2)
        self.ritmo = self.opcao(
            opcoes, 1, "Velocidade", tuple(f"{n} carac./s" for n in (2, 5, 10, 15, 25, 40, 60)), 2
        )
        self.perfil = self.opcao(opcoes, 2, "Teclado de destino", PERFIS, 0)
        self.manter = tk.BooleanVar(value=True)
        quebras = ttk.Checkbutton(
            painel,
            text="Enviar Enter nas quebras de linha e Tab nas tabulações",
            variable=self.manter,
            command=self.atualizar,
        )
        quebras.grid(row=5, sticky="w", pady=(14, 3))
        self.controles.append(quebras)
        self.aviso = ttk.Label(painel, style="Nota.TLabel")
        self.aviso.grid(row=6, sticky="w")
        self.progresso = ttk.Progressbar(painel, length=200, style="Fina.Horizontal.TProgressbar")
        self.progresso.grid(row=7, sticky="ew", pady=(18, 15), ipady=0)
        rodape = ttk.Frame(painel)
        rodape.grid(row=8, sticky="ew")
        rodape.columnconfigure(0, weight=1)
        self.estado = ttk.Label(rodape, style="Secao.TLabel", wraplength=405)
        self.estado.grid(row=0, column=0, sticky="w")
        ttk.Label(rodape, text="Esc interrompe a contagem ou a digitação.", style="Nota.TLabel").grid(
            row=1, column=0, sticky="w"
        )
        self.acao = ttk.Button(
            rodape, text="Enviar", style="Acao.TButton", command=self.alternar, cursor="hand2"
        )
        self.acao.grid(row=0, column=1, rowspan=2, sticky="e")
        raiz.bind("<Escape>", lambda e: self.parar() if self.motor else None)
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        self.atualizar()
        self.editor.focus_set()

    def opcao(self, pai, coluna, nome, valores, indice):
        pai.columnconfigure(coluna, weight=1)
        margem = (0, 14 if coluna < 2 else 0)
        if nome:
            ttk.Label(pai, text=nome, style="Secao.TLabel").grid(
                row=0, column=coluna, sticky="w", padx=margem, pady=(0, 6)
            )
        caixa = ttk.Combobox(pai, values=valores, state="readonly", width=(9, 13, 19)[coluna])
        caixa.grid(row=1, column=coluna, sticky="ew", padx=margem)
        caixa.current(indice)
        caixa.bind("<<ComboboxSelected>>", self.atualizar)
        self.controles.append(caixa)
        return caixa

    def selecionar(self, evento):
        self.editor.tag_add("sel", "1.0", "end-1c")
        return "break"

    def limpar(self):
        self.editor.delete("1.0", "end")
        self.editor.focus_set()

    def colar(self):
        try:
            conteudo = self.raiz.clipboard_get()
        except tk.TclError:
            self.estado.configure(text="Não há texto na área de transferência.", foreground=ERRO)
            return
        self.editor.focus_set()
        if self.editor.tag_ranges("sel"):
            self.editor.delete("sel.first", "sel.last")
        self.editor.insert("insert", conteudo)
        self.editor.see("insert")

    def texto(self):
        return preparar(self.editor.get("1.0", "end-1c"), self.manter.get())

    def velocidade(self):
        return int(self.ritmo.get().split()[0])

    def configurar_atraso(self):
        ativo = self.usar_atraso.get()
        self.atraso.state(["!disabled" if ativo else "disabled"])
        self.acao.configure(text=f"Enviar em {self.atraso.get()}" if ativo else "Enviar")

    def atualizar(self, evento=None):
        if evento and evento.widget is self.editor:
            if not self.editor.edit_modified():
                return
            self.editor.edit_modified(False)
        if self.motor:
            return
        self.configurar_atraso()
        texto = self.texto()
        n = len(texto)
        tempo = math.ceil(n / self.velocidade())
        self.resumo.configure(
            text=f"{n} {'caractere' if n == 1 else 'caracteres'}   ·   cerca de {tempo} s"
        )
        if not self.manter.get():
            dica = "Quebras de linha e tabulações serão trocadas por espaços."
        elif "\n" in texto or "\t" in texto:
            dica = "Atenção! Enter pode enviar mensagens ou executar comandos. Tab pode mudar de campo."
        else:
            dica = "O texto será digitado tecla por tecla, sem colar no destino."
            if self.perfil.current() == 1:
                dica = (
                    "Use este perfil se o teclado do destino estiver configurado em português do Brasil."
                )
            elif not texto.isascii():
                dica = "Para acentos fora do teclado, o destino precisa aceitar Ctrl+Shift+U."
        self.aviso.configure(text=dica, foreground=ERRO if dica.startswith("Atenção") else CINZA)
        self.estado.configure(
            text="Pronto para iniciar" if n else "Cole ou digite um texto acima.", foreground=TINTA
        )
        self.progresso["value"] = 0

    def alternar(self):
        if self.motor:
            self.parar()
            return
        clique = time.monotonic()
        self.conteudo = self.texto()
        if not self.conteudo:
            self.editor.focus_set()
            self.estado.configure(text="Digite ou cole o texto primeiro.", foreground=ERRO)
            return
        try:
            self.motor = Teclado(self.perfil.get(), self.conteudo)
        except (
            ConnectionClosedError,
            DisplayError,
            XError,
            RuntimeError,
            ValueError,
            KeyError,
            OSError,
        ) as exc:
            self.estado.configure(text=f"Não foi possível iniciar. {exc}", foreground=ERRO)
            return
        self.editor.configure(state="disabled")
        for item in self.controles:
            item.state(["disabled"])
        self.acao.configure(text="Parar  (Esc)", style="Parar.TButton")
        self.indice = 0
        self.progresso.configure(value=0, maximum=len(self.conteudo))
        espera = int(self.atraso.get().split()[0]) if self.usar_atraso.get() else 0
        self.proxima = clique + espera
        self.limite_destino = clique + 15
        self.passo()

    def passo(self):
        self.pendente = None
        try:
            self.motor.verificar()
            falta = self.proxima - time.monotonic()
            if falta > 0:
                if self.motor.destino is None:
                    self.estado.configure(
                        text=f"Começa em {math.ceil(falta)} s. Clique no destino.", foreground=ROXO
                    )
                self.pendente = self.raiz.after(min(30, math.ceil(falta * 1000)), self.passo)
                return
            if self.motor.destino is None:
                if self.raiz.focus_displayof() is not None:
                    if not self.usar_atraso.get() and time.monotonic() < self.limite_destino:
                        self.estado.configure(text="Clique no destino para começar.", foreground=ROXO)
                        self.pendente = self.raiz.after(30, self.passo)
                        return
                    raise InterruptedError("Tempo esgotado. Escolha outra janela após clicar em Enviar.")
                self.motor.destino = self.motor.foco()
            self.proxima = time.monotonic() + 1 / self.velocidade()
            self.motor.digitar(self.conteudo[self.indice])
            self.indice += 1
            self.progresso["value"] = self.indice
            total = len(self.conteudo)
            if self.indice == total:
                self.parar("Digitação concluída.", sucesso=True)
                return
            self.estado.configure(text=f"Digitando…  {self.indice} de {total}", foreground=ROXO)
            self.pendente = self.raiz.after(
                min(30, max(1, int((self.proxima - time.monotonic()) * 1000))), self.passo
            )
        except InterruptedError as exc:
            self.parar(str(exc))
        except (ConnectionClosedError, DisplayError, XError, tk.TclError, KeyError, OSError) as exc:
            self.parar(f"Erro durante a digitação. {exc}")

    def parar(self, motivo="Digitação interrompida.", sucesso=False):
        if self.pendente:
            self.raiz.after_cancel(self.pendente)
            self.pendente = None
        if self.motor:
            self.motor.fechar()
            self.motor = None
        self.conteudo = ""
        for item in self.controles:
            item.state(["!disabled"])
        self.editor.configure(state="normal")
        self.acao.configure(style="Acao.TButton")
        self.configurar_atraso()
        self.estado.configure(text=motivo, foreground="#06735D" if sucesso else ERRO)

    def fechar(self):
        if self.motor:
            self.parar()
        self.raiz.destroy()


if __name__ == "__main__":
    janela = tk.Tk()
    Aplicativo(janela)
    janela.mainloop()
