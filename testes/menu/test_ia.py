"""Testes do comando ia: o que ele manda ao Ollama e o que faz quando a resposta é cortada.

Uso: python3 -B -m unittest discover -s testes/menu
"""
import contextlib
import importlib.util
import io
import json
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

CAMINHO = str(Path(__file__).resolve().parents[2] / "bin" / "ia")


def carregar():
    loader = SourceFileLoader("ia", CAMINHO)
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader("ia", loader))
    loader.exec_module(modulo)
    return modulo


class Ia(unittest.TestCase):
    def perguntar(self, partes):
        ia, self.enviado = carregar(), []

        def abrir(req, timeout):
            self.enviado.append(json.loads(req.data))
            return io.BytesIO("\n".join(json.dumps(p) for p in partes).encode())
        saida = io.StringIO()
        with mock.patch.object(ia.urllib.request, "urlopen", abrir), contextlib.redirect_stdout(saida):
            ia.responder("oi")
        return ia, saida.getvalue()

    def test_resposta_tem_teto_para_um_laco_parar_sozinho(self):
        self.perguntar([{"response": "a<channel|>b", "done": True, "done_reason": "stop"}])
        self.assertEqual(self.enviado[0]["options"]["num_predict"], 4096)

    def test_avisa_quando_o_teto_corta_a_resposta(self):
        _, saida = self.perguntar([{"response": "sem fim"}, {"response": "", "done": True, "done_reason": "length"}])
        self.assertIn("cortada", saida)

    def test_resposta_normal_nao_mostra_aviso(self):
        ia, saida = self.perguntar([{"response": "a<channel|>b", "done": True, "done_reason": "stop"}])
        self.assertNotIn("cortada", saida)
        self.assertEqual(ia.historico, [("oi", "b")])

    def test_texto_do_modelo_nao_comanda_o_terminal(self):
        _, saida = self.perguntar([{"response": "a\x1b[2J<channel|>b\x1b]0;x\x07"}, {"response": "", "done": True, "done_reason": "stop"}])
        self.assertNotIn("\x1b", saida)
        self.assertNotIn("\x07", saida)


if __name__ == "__main__":
    unittest.main()
