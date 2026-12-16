"""Conversão de texto em teclas e envio de eventos XTEST no X11."""

import os
import unicodedata
from dataclasses import dataclass

from Xlib import XK, X, display, error
from Xlib.ext import xtest

SISTEMA = "Sistema (Linux)"
ABNT = "Brasileiro (ABNT2)"
PERFIS = (SISTEMA, ABNT)
# Keysyms X11 de teclas mortas e seus acentos combinantes.
ACENTOS = {
    0xFE50: ("\u0300", "`"),
    0xFE51: ("\u0301", "´"),
    0xFE52: ("\u0302", "^"),
    0xFE53: ("\u0303", "~"),
    0xFE57: ("\u0308", "¨"),
    0xFE5B: ("\u0327", "¸"),
}


@dataclass(frozen=True)
class Tecla:
    codigo: int
    shift: bool = False
    ctrl: bool = False


def preparar(texto, manter_quebras):
    texto = unicodedata.normalize("NFC", texto.replace("\r\n", "\n").replace("\r", "\n"))
    if not manter_quebras:
        texto = texto.replace("\n", " ").replace("\t", " ")
    return texto


def mapa_abnt():
    """Posições físicas do ABNT2 quando o convidado usa outro layout."""
    mapa = {XK.XK_Return: Tecla(36), XK.XK_Tab: Tecla(23), 32: Tecla(65)}
    for inicio, simples, maiusculas in (
        (10, "1234567890-=", "!@#$%¨&*()_+"),
        (24, "qwertyuiop", "QWERTYUIOP"),
        (38, "asdfghjklç", "ASDFGHJKLÇ"),
        (52, "zxcvbnm,.;", "ZXCVBNM<>:"),
        (35, "[", "{"),
        (49, "'", '"'),
        (51, "]", "}"),
        (94, "\\", "|"),
        (97, "/", "?"),
    ):
        for i, (a, b) in enumerate(zip(simples, maiusculas, strict=True)):
            mapa[ord(a)] = Tecla(inicio + i)
            mapa[ord(b)] = Tecla(inicio + i, True)
    del mapa[ord("¨")]
    mapa.update(
        {
            0xFE51: Tecla(34),
            0xFE50: Tecla(34, True),
            0xFE53: Tecla(48),
            0xFE52: Tecla(48, True),
            0xFE57: Tecla(15, True),
        }
    )
    return mapa


def mapa_sistema(conexao):
    info = conexao.display.info
    primeiro = info.min_keycode
    linhas = conexao.get_keyboard_mapping(primeiro, info.max_keycode - primeiro + 1)
    mapa = {}
    for codigo, linha in enumerate(linhas, primeiro):
        for nivel, simbolo in enumerate(linha[:2]):
            if simbolo:
                mapa.setdefault(simbolo, Tecla(codigo, bool(nivel)))
    return mapa


def sequencia(caractere, mapa, unicode_linux):
    """Usa uma tecla direta, um acento + letra ou a entrada Unicode do Linux."""
    if caractere in "\n\t":
        return (mapa[XK.XK_Return if caractere == "\n" else XK.XK_Tab],)
    if unicodedata.category(caractere) in ("Cc", "Cs"):
        raise ValueError(f"O texto contém um controle inválido (U+{ord(caractere):04X}).")
    codigo = ord(caractere)
    simbolo = codigo if codigo <= 255 else 0x01000000 | codigo
    if simbolo in mapa:
        return (mapa[simbolo],)
    partes = unicodedata.normalize("NFD", caractere)
    for chave, (marca, literal) in ACENTOS.items():
        if chave not in mapa:
            continue
        if caractere == literal:
            return mapa[chave], mapa[32]
        if len(partes) == 2 and partes[1] == marca and ord(partes[0]) in mapa:
            return mapa[chave], mapa[ord(partes[0])]
    if not unicode_linux:
        raise ValueError(f"U+{codigo:04X} fora do ABNT2. Use o perfil Sistema (Linux).")
    # Espaço confirma o código sem enviar Enter ao programa de destino.
    return (Tecla(mapa[ord("u")].codigo, True, True), *(mapa[ord(c)] for c in f"{codigo:x}"), mapa[32])


class Teclado:
    def __init__(self, perfil, texto):
        if os.environ.get("XDG_SESSION_TYPE") == "wayland":
            raise RuntimeError("Entre numa sessão X11 para usar a digitação.")
        self.d = display.Display()
        try:
            if not self.d.has_extension("XTEST"):
                raise RuntimeError("Extensão XTEST indisponível neste servidor X11.")
            self.raiz = self.d.screen().root
            self.esc = self.d.keysym_to_keycode(XK.XK_Escape)
            self.shift = self.d.keysym_to_keycode(XK.XK_Shift_L)
            self.ctrl = self.d.keysym_to_keycode(XK.XK_Control_L)
            mapa = mapa_abnt() if perfil == ABNT else mapa_sistema(self.d)
            self.teclas = {c: sequencia(c, mapa, perfil == SISTEMA) for c in set(texto)}
            self.destino = None
            # Captura só Esc, temporariamente, inclusive com Num Lock ligado.
            for mods in (0, X.Mod2Mask):
                self.raiz.grab_key(
                    self.esc,
                    mods,
                    False,
                    X.GrabModeAsync,
                    X.GrabModeAsync,
                    onerror=error.CatchError(error.BadAccess),
                )
            self.d.sync()
        except Exception:
            self.fechar()
            raise

    def fechar(self):
        # O servidor libera automaticamente as capturas ao fechar a conexão.
        try:
            self.d.close()
        except error.ConnectionClosedError:
            pass

    def verificar(self):
        while self.d.pending_events():
            evento = self.d.next_event()
            if evento.type == X.KeyPress and evento.detail == self.esc:
                raise InterruptedError("Interrompido com Esc.")
        estado = self.d.query_keymap()
        if estado[self.esc // 8] & (1 << (self.esc % 8)):
            raise InterruptedError("Interrompido com Esc.")

    def foco(self):
        janela = self.d.get_input_focus().focus
        if janela in (X.NONE, X.PointerRoot, self.raiz):
            raise InterruptedError("Selecione um campo em outra janela durante a contagem.")
        return janela.id

    def digitar(self, caractere):
        if self.destino is None or self.foco() != self.destino:
            raise InterruptedError("A janela mudou. Digitação interrompida.")
        estado = self.raiz.query_pointer().mask
        if estado & X.LockMask:
            raise InterruptedError("Desative o Caps Lock e tente novamente.")
        if estado & (X.ControlMask | X.ShiftMask | X.Mod1Mask | X.Mod4Mask | X.Mod5Mask):
            raise InterruptedError("Solte as teclas modificadoras e tente novamente.")
        for tecla in self.teclas[caractere]:
            pressionadas = []
            try:
                if tecla.ctrl:
                    pressionadas.append(self.ctrl)
                if tecla.shift:
                    pressionadas.append(self.shift)
                pressionadas.append(tecla.codigo)
                for codigo in pressionadas:
                    xtest.fake_input(self.d, X.KeyPress, codigo)
            finally:
                for codigo in reversed(pressionadas):
                    xtest.fake_input(self.d, X.KeyRelease, codigo)
        self.d.flush()
