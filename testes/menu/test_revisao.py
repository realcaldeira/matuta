"""Um teste para cada defeito achado na revisão de 27/12/2026. Não usa o Ollama nem o motor de verdade."""
import contextlib
import io
import json
import signal
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu  # noqa: E402

menu.PADRAO["motor"] = "ollama"


def rodar(codigo, *exemplos, ling="py"):
    return menu.executar_exemplos(codigo, list(exemplos), ling)


class Listados(unittest.TestCase):
    def test_print_em_volta_do_exemplo(self):
        self.assertEqual(rodar("def dobro(x):\n    return x * 2\n", "print(dobro(2)) -> 4"), [])
        self.assertEqual(rodar("const dobro = x => x * 2;\n", "console.log(dobro(2)) -> 4", ling="js"), [])
        self.assertTrue(rodar("def dobro(x):\n    return x + 3\n", "print(dobro(2)) -> 4"))
    def test_exemplos_numerados_com_traco(self):
        cod = "def dobro(x):\n    return x * 2\n"
        self.assertEqual(rodar(cod, "1 - dobro(2) -> 4", "2 - dobro(3) -> 6"), [])
        self.assertEqual(rodar("def f(x):\n    return x\n", "1 - f(3) -> -2"), [])  # sozinho, é uma conta
    def test_date_sem_o_import(self):
        cod = "import datetime as dt\ndef natal():\n    return dt.date(2026, 12, 25)\n"
        self.assertEqual(rodar(cod, "natal() -> date(2026, 12, 25)"), [])
        self.assertEqual(rodar(cod, "natal() -> datetime.date(2026, 12, 25)"), [])
        self.assertTrue(rodar(cod, "natal() -> date(2026, 12, 24)"))
    def test_classe_sem_eq(self):
        cod = "class Ponto:\n    def __init__(self, x, y):\n        self.x, self.y = x, y\ndef meio():\n    return Ponto(1, 2)\n"
        self.assertEqual(rodar(cod, "meio() -> Ponto(1, 2)"), [])
        self.assertEqual(rodar(cod, "[meio()] -> [Ponto(1, 2)]"), [])
        self.assertTrue(rodar(cod, "meio() -> Ponto(1, 3)"))
        vazio = "class A:\n    __slots__ = ('n',)\n    def __init__(self, n):\n        self.n = n\ndef f():\n    return A(1)\n"
        self.assertTrue(rodar(vazio, "f() -> A(2)"))
    def test_duas_funcoes_em_blocos_separados(self):
        r = "```python\ndef soma(a, b):\n    return a + b\n```\ne\n```python\ndef sub(a, b):\n    return a - b\n```"
        cod, ling = menu.extrair_codigo(r, ["soma", "sub"], "py")
        self.assertEqual((rodar(cod, "soma(2, 1) -> 3", "sub(2, 1) -> 1"), ling), ([], "py"))
    def test_ctrl_c_na_pergunta_de_executar_vale_como_nao(self):
        with mock.patch.object(menu, "perguntar", side_effect=KeyboardInterrupt), contextlib.redirect_stdout(io.StringIO()):
            try:
                self.assertIs(menu.autorizacao()("x = 1"), False)
            except KeyboardInterrupt:
                self.fail("o Ctrl+C subiu")
    def test_biblioteca_com_outro_nome(self):
        for pedido, modulo in (("use BeautifulSoup para ler o HTML", "bs4"), ("redimensione com Pillow", "PIL"), ("treine com scikit-learn", "sklearn"), ("leia o YAML com PyYAML", "yaml")):
            self.assertIn("não está instalado", menu.sem_como_conferir([f"ao carregar, o código lançou ModuleNotFoundError: No module named '{modulo}'"], pedido, "") or "", modulo)
    def test_codigo_que_le_do_teclado_nao_e_reprovado(self):
        cod = "def dobro(x):\n    return x * 2\nn = input('n? ')\nprint(dobro(int(n)))\n"
        falhas = rodar(cod, "dobro(2) -> 4")
        self.assertTrue(not falhas or menu.sem_como_conferir(falhas, "dobro", cod), falhas)
    def test_unittest_main_nao_reprova(self):
        cod = "import unittest\ndef dobro(x):\n    return x * 2\nclass T(unittest.TestCase):\n    def test(self):\n        self.assertEqual(dobro(1), 2)\nunittest.main()\n"
        falhas = rodar(cod, "dobro(2) -> 4")
        self.assertTrue(not falhas or menu.sem_como_conferir(falhas, "dobro", cod), falhas)

class Execucao(unittest.TestCase):
    def test_pedido_novo_nao_herda_o_nome_da_funcao_anterior(self):
        historico = [dict(role="assistant", content="```python\ndef fatorial(n):\n    return n\n```")]
        for pedido in ("agora verifique se um número é primo", "me faz um verificador de número primo"):
            self.assertEqual(menu.completar_leitura(("py", "eh_primo", True), pedido, historico, "geral")[1], "eh_primo", pedido)
        self.assertEqual(menu.completar_leitura(("py", "arredondar", True), "arredonda pra cima", historico, "geral")[1], "fatorial")

    def test_pergunta_de_senha_nao_e_segredo(self):
        for texto in ('senha = getpass.getpass("Password: ")\nif not verificar_credenciais(usuario, senha):\n',
                      'token = input("Token: ")\nresultado = autenticar_no_servidor(token)\n'):
            self.assertIsNone(menu.SEGREDO.search(texto), texto)
        self.assertTrue(menu.SEGREDO.search('password = "abcdef123456789"'))

    def test_assert_rejects_sem_await_nao_passa(self):
        cod = "async function sacar(v) { return v; }\n"
        self.assertTrue(rodar(cod, "assert.rejects(sacar(-1))", ling="js"))
        self.assertTrue(rodar(cod, "await assert.rejects(sacar(-1))", ling="js"))
        self.assertEqual(menu.conferir_escrita(["await assert.rejects(sacar(-1))"], "js"), "js")

    def test_traceback_colado_nao_e_codigo_da_pessoa(self):
        pedido = "Conserte:\n```python\nTAXA = 2\n```\n```\nTraceback (most recent call last):\n  File \"a.py\", line 1\nKeyError: 'x'\n```"
        self.assertEqual(menu.codigo_da_pessoa(pedido, "py"), "TAXA = 2\n")

    def test_cerca_dentro_da_docstring_nao_corta_o_codigo(self):
        codigo = 'def f():\n    """Saída:\n\n    ```\n    1\n    ```\n    """\n    return 1\n'
        self.assertEqual(menu.blocos(f"```python\n{codigo}```\nPronto."), [("python", codigo)])
        self.assertEqual(menu.blocos("1. Veja:\n\n   ```js\n   f()\n   ```\nfim"), [("js", "   f()\n")])

    def test_crases_na_mesma_linha_nao_engolem_o_bloco(self):
        resposta = "Chame assim: ```dobro(2)```\n\n```python\ndef dobro(x):\n    return x * 2\n```\nPronto."
        self.assertEqual(menu.extrair_codigo(resposta, ["dobro"], "py"), ("def dobro(x):\n    return x * 2\n", "py"))

    def test_texto_que_comeca_com_erro_continua_texto(self):
        self.assertEqual(menu.arrumar_caso(['status(500) -> "erro grave"'], "status", "py"), ['status(500) -> "erro grave"'])
        self.assertEqual(menu.arrumar_caso(['f(1) -> "erro ValueError"'], "f", "py"), ["f(1) -> erro ValueError"])

    def test_export_dentro_de_texto_continua_la(self):
        cod = "export const f = o => `\nexport PATH=${o}`;\n"
        self.assertEqual(rodar(cod, 'f("/x") -> "\\nexport PATH=/x"', ling="js"), [])


def motor_de_mentira(pasta, roteiro):
    binario = Path(pasta, "motor")
    binario.write_text(f"#!{sys.executable}\nimport os, sys, time\nfrom pathlib import Path\n"
                       f"v = Path({str(pasta)!r}, 'vezes'); n = int(v.read_text()) if v.exists() else 0; v.write_text(str(n + 1))\n{roteiro}")
    binario.chmod(0o755)
    return binario


class Conversa(unittest.TestCase):
    def test_trocar_para_o_ollama_fecha_o_motor(self):
        opener = mock.Mock()
        opener.open.return_value = contextlib.nullcontext(io.BytesIO(json.dumps(dict(message=dict(content="oi"))).encode()))
        with mock.patch.object(menu.MOTOR, "ligado", False), mock.patch.object(menu.MOTOR, "fechar") as fechar, \
                mock.patch("urllib.request.build_opener", return_value=opener):
            menu.consultar([], False, {})
        fechar.assert_called()

    def test_ctrl_c_na_revisao_nao_perde_a_resposta(self):
        historico = []
        respostas = iter([("```python\nx = 1\n```", False)])

        def solicitar(*a, **k):
            for r in respostas:
                return r
            raise KeyboardInterrupt
        with mock.patch.object(menu, "solicitar", solicitar), contextlib.redirect_stdout(io.StringIO()):
            try:
                menu.conversar(historico, "escreva um código python", dict(menu.PADRAO, revisao="sim"))
            except KeyboardInterrupt:
                self.fail("o Ctrl+C perdeu a resposta pronta")
        self.assertEqual(len(historico), 2)

    def test_motor_que_nao_abre_nao_descarrega_o_ollama_a_cada_pergunta(self):
        with tempfile.TemporaryDirectory() as pasta:
            motor = menu.Motor()
            binario = motor_de_mentira(pasta, "sys.exit(101)\n")
            with mock.patch.object(menu, "BINARIO", binario), mock.patch.object(menu, "AUXILIAR", binario), \
                    mock.patch.object(menu, "ler_perfil", lambda: ("p", "", {})), mock.patch.object(menu, "liberar_ollama") as liberar:
                for _ in range(3):
                    with self.assertRaises(menu.MotorFalhou):
                        motor.gerar([], False, {}, print)
                    motor.fechar()
            self.assertEqual(liberar.call_count, 1)

    def test_perfil_quebrado_cai_no_ollama(self):
        with tempfile.TemporaryDirectory() as pasta:
            manifesto = Path(pasta, "manifests/registry.ollama.ai/library", menu.MODELO, "latest")
            manifesto.parent.mkdir(parents=True)
            for texto in ("{}", '{"layers"', '{"layers":[{"mediaType":"a.model","digest":"sha256:0"}]}'):
                manifesto.write_text(texto)
                with mock.patch.object(menu, "MODELOS", Path(pasta)), self.assertRaises(menu.MotorFalhou, msg=texto):
                    menu.ler_perfil()

    def test_motor_saindo_por_ficar_parado_e_reaberto(self):
        with tempfile.TemporaryDirectory() as pasta:
            motor = menu.Motor()
            binario = motor_de_mentira(pasta, "print('P', flush=True)\nsys.stdin.readline()\nif n == 0:\n    os.close(1); time.sleep(0.5)\nelse:\n    print('F ok', flush=True); time.sleep(5)\n")
            with mock.patch.object(menu, "BINARIO", binario), mock.patch.object(menu, "AUXILIAR", binario), \
                    mock.patch.object(menu, "ler_perfil", lambda: ("p", "", {})), mock.patch.object(menu, "liberar_ollama"):
                motor.abrir()
                try:
                    self.assertEqual(motor._enviar(b"x\n")[0], ["F", "ok"])
                finally:
                    motor.fechar()

    def motor_que_responde_aos_pedacos(self, pasta, roteiro):
        motor = menu.Motor()
        binario = motor_de_mentira(pasta, "import signal\nsignal.signal(signal.SIGUSR1, lambda *a: None)\nprint('P', flush=True)\n" + roteiro)
        for nome, valor in (("BINARIO", binario), ("AUXILIAR", binario), ("ler_perfil", lambda: ("p", "", {})), ("liberar_ollama", lambda: None)):
            troca = mock.patch.object(menu, nome, valor)
            troca.start()
            self.addCleanup(troca.stop)
        self.addCleanup(motor.fechar)
        return motor

    def test_ctrl_c_entre_o_cabecalho_e_o_texto_nao_desencontra_o_motor(self):
        roteiro = ("sys.stdin.buffer.read1(); sys.stdout.write('T 3\\n'); sys.stdout.flush(); time.sleep(0.6)\n"
                   "sys.stdout.write('a\\nbF cancel 0 0 0 0 0 0 0\\n'); sys.stdout.flush()\n"
                   "sys.stdin.buffer.read1(); print('F stop 1 0 0.1 0 0.1 0 0', flush=True); time.sleep(5)\n")

        def interromper(*a):
            raise KeyboardInterrupt
        with tempfile.TemporaryDirectory() as pasta:
            motor = self.motor_que_responde_aos_pedacos(pasta, roteiro)
            anterior = signal.signal(signal.SIGALRM, interromper)
            self.addCleanup(signal.signal, signal.SIGALRM, anterior)
            motor.abrir()
            signal.setitimer(signal.ITIMER_REAL, 0.3)
            with self.assertRaises(KeyboardInterrupt):
                motor.gerar([], False, {}, lambda *a: None)
            self.assertEqual(motor.gerar([], False, {}, lambda *a: None)["done_reason"], "stop")

    def test_erro_ao_mostrar_o_texto_fecha_o_motor(self):
        roteiro = "sys.stdin.buffer.read1(); sys.stdout.write('T 2\\noi'); sys.stdout.flush(); time.sleep(5)\n"

        def quebrar(*a):
            raise BrokenPipeError
        with tempfile.TemporaryDirectory() as pasta:
            motor = self.motor_que_responde_aos_pedacos(pasta, roteiro)
            with self.assertRaises(BrokenPipeError):
                motor.gerar([], False, {}, quebrar)
            self.assertIsNone(motor.processo)


if __name__ == "__main__":
    unittest.main()
