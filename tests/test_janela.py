"""Testes com teclas reais, apenas em uma sessão descartável do Xvfb."""

import os
import time
import tkinter as tk
import unittest

from Xlib import XK, X, display
from Xlib.ext import xtest

from app import Aplicativo


@unittest.skipUnless(
    os.getenv("TESTE_XVFB") == "1" and "xvfb-run" in os.getenv("XAUTHORITY", ""), "requer xvfb-run"
)
class TesteJanela(unittest.TestCase):
    def setUp(self):
        self.raiz = tk.Tk()
        self.app = Aplicativo(self.raiz)
        self.addCleanup(self.app.fechar)
        self.app.atraso.current(0)
        self.app.ritmo.current(5)
        self.raiz.update()
        self.app.editor.focus_force()
        self.raiz.update()

    def iniciar(self, texto):
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self.app.colar()
        self.raiz.update()
        self.app.acao.invoke()
        self.assertIsNotNone(self.app.motor)
        self.assertTrue(self.app.perfil.instate(["disabled"]))

    def aguardar(self, condicao):
        prazo = time.monotonic() + 4
        while time.monotonic() < prazo:
            self.raiz.update()
            if condicao():
                return
            time.sleep(0.005)
        self.fail(self.app.estado["text"])

    def destino(self):
        # Outro interpretador Tcl/Tk, com foco independente da janela do aplicativo.
        outra = tk.Tk()
        self.addCleanup(outra.destroy)
        campo = tk.Text(outra)
        campo.pack()
        outra.update()
        campo.focus_force()
        outra.update()
        return campo

    def escape(self):
        d = display.Display()
        try:
            codigo = d.keysym_to_keycode(XK.XK_Escape)
            for tipo in (X.KeyPress, X.KeyRelease):
                xtest.fake_input(d, tipo, codigo)
            d.sync()
        finally:
            d.close()

    def test_nao_digita_em_si_mesmo(self):
        self.iniciar("abc")
        self.app.proxima = 0
        self.aguardar(lambda: self.app.motor is None)
        self.assertEqual(self.app.indice, 0)
        self.assertEqual(self.app.texto(), "abc")

    def test_cancelar_contagem(self):
        self.iniciar("abc")
        self.escape()
        self.aguardar(lambda: self.app.motor is None)
        self.assertIn("Esc", self.app.estado["text"])
        self.assertEqual(self.app.indice, 0)

    def test_digitar(self):
        msg = "Texto 123?!\nMais uma linha."
        self.iniciar(msg)
        campo = self.destino()
        self.app.proxima = 0
        self.aguardar(lambda: self.app.motor is None)
        self.aguardar(lambda: campo.get("1.0", "end-1c") == msg)
        self.assertEqual(self.raiz.clipboard_get(), msg)
        self.assertTrue(self.app.perfil.instate(["readonly", "!disabled"]))

    def test_interromper_com_esc(self):
        self.iniciar("abcdefghij")
        campo = self.destino()
        self.app.proxima = 0
        self.aguardar(lambda: self.app.indice >= 2)
        self.escape()
        self.aguardar(lambda: self.app.motor is None)
        self.assertIn("Esc", self.app.estado["text"])
        self.assertLess(len(campo.get("1.0", "end-1c")), 10)

    def test_troca_de_janela(self):
        self.iniciar("abcdefghij")
        self.destino()
        self.app.proxima = 0
        self.aguardar(lambda: self.app.indice >= 2)
        self.app.editor.focus_force()
        self.aguardar(lambda: self.app.motor is None)
        self.assertIn("janela mudou", self.app.estado["text"])
        self.assertLess(self.app.indice, 10)
