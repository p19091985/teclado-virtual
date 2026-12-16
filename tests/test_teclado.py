import unittest

from teclado import Tecla, mapa_abnt, preparar, sequencia


class Conversao(unittest.TestCase):
    def test_preserva_espacos_e_normaliza_quebras_e_acentos(self):
        self.assertEqual(preparar("  a\u0303\r\n\tB\r ", True), "  ã\n\tB\n ")

    def test_sem_enter_ou_tab(self):
        self.assertEqual(preparar("linha\r\n2\t3\n", False), "linha 2 3 ")

    def test_abnt2(self):
        mapa = mapa_abnt()
        for c, teclas in {
            "ã": (Tecla(48), Tecla(38)),
            "Ç": (Tecla(47, True),),
            "É": (Tecla(34), Tecla(26, True)),
            "?": (Tecla(97, True),),
            "^": (Tecla(48, True), Tecla(65)),
            "\n": (Tecla(36),),
            "\t": (Tecla(23),),
        }.items():
            with self.subTest(caractere=c):
                self.assertEqual(sequencia(c, mapa, False), teclas)

    def test_sem_atalhos_unicode_em_abnt2(self):
        with self.assertRaises(ValueError):
            sequencia("☀", mapa_abnt(), False)

    def test_unicode_linux(self):
        mapa = mapa_abnt()
        self.assertEqual(
            sequencia("€", mapa, True), (Tecla(30, True, True), *(mapa[ord(c)] for c in "20ac "))
        )

    def test_rejeita_controles(self):
        for c in ("\x00", "\x1b", "\x7f"):
            with self.assertRaises(ValueError):
                sequencia(c, mapa_abnt(), True)
