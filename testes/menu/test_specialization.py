import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu


class Specialization(unittest.TestCase):
    def test_topics(self):
        for request, expected in [
            ("JavaScript", ["javascript"]), ("Java Script", ["javascript"]),
            ("Spring Boot com JWT", ["java", "segurança"]),
            ("Kubernetes com RBAC", ["devops", "segurança"]),
            ("Java e JavaScript", ["java", "javascript"]),
            ("oi" + menu.AVISO_DOS_ANEXOS + "x.java", []),
        ]:
            with self.subTest(request=request):
                self.assertEqual(menu.expertise(menu.PADRAO, request), expected)
        for focus in ("java", "javascript", "devops", "segurança"):
            self.assertEqual(menu.validar("foco", focus), focus)
            self.assertIn(menu.EXPERTS[focus][1], menu.instrucoes(dict(menu.PADRAO, foco=focus), "Revise")[0]["content"])

    def test_quick_answer(self):
        for question in ("Quanto é 18 + 24?", "Um trem sai às 14h35 e leva 2h50. A que horas chega?"):
            self.assertEqual(menu.response_budget(menu.PADRAO, question, False), 160)
            self.assertNotIn("engenheiro", menu.instrucoes(menu.PADRAO, question)[0]["content"])
            self.assertEqual(menu.response_budget(menu.PADRAO, question, True), 2048)

    def test_full_answer(self):
        for question in ("Quanto é 1+2 em Java?", "Explique a conta passo a passo", "Qual é a causa?" + menu.AVISO_DOS_ANEXOS):
            self.assertEqual(menu.response_budget(menu.PADRAO, question, False), 2048)

    def test_compact(self):
        engine = menu.Motor()
        with mock.patch.object(menu, "MOTOR", engine), mock.patch.object(menu, "solicitar", return_value=("ok", False)) as call, contextlib.redirect_stdout(io.StringIO()):
            menu.conversar([], "oi", dict(menu.PADRAO, memoria="economica"))
            self.assertTrue(engine.compact)
            self.assertEqual(call.call_args.args[2]["num_ctx"], 4096)
            menu.conversar([], "oi", menu.PADRAO)
            self.assertFalse(engine.compact)

    def test_parse_without_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "marker")
            for lang, source in [
                ("java", 'public class A { static { System.exit(1); } }'),
                ("js", f'require("fs").writeFileSync("{path}", "value")'),
                ("bash", f'touch "{path}"'),
                ("mjs", "export const x = 1;")
            ]:
                status, detail = menu.check_source(lang, source)
                self.assertTrue(status, detail)
                self.assertFalse(path.exists())

    def test_reject_broken_code(self):
        for lang, source in [("java", "public class X { int n = ; }"), ("js", "const n = ;"), ("bash", "if then")]:
            with self.subTest(lang=lang):
                self.assertIs(menu.check_source(lang, source)[0], False)

    def test_repair_only_on_failure(self):
        broken = "```js\nconst n = ;\n```"
        valid = "```js\nconst n = 1;\n```"
        repair = mock.Mock(return_value=(valid, False))
        for answer in (valid, broken):
            self.assertEqual(menu.verify_answer(answer, ["javascript"], False, repair, "JavaScript"), valid)
        repair.assert_called_once()

    def test_failed_repair_keeps_original(self):
        broken = "```js\nconst n = ;\n```"
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            result = menu.verify_answer(broken, ["javascript"], False, lambda _: ("ok", False), "JavaScript")
        self.assertEqual(result, broken)
        self.assertIn("Falha", errors.getvalue())

    def test_contract_checks(self):
        self.assertTrue(menu.contract_error("js", "new Set(xs.map(x => JSON.stringify(x)))", "identidade"))
        self.assertTrue(menu.contract_error("java", "return (int) sum;", "overflow"))
        self.assertTrue(menu.contract_error("js", "new WeakSet()", "NaN"))
        self.assertFalse(menu.contract_error("js", "new Set()", "NaN"))

    def test_chat_checks_the_replacement(self):
        invalid = "```javascript\nconst value = ;\n```"
        valid = "```javascript\nconst value = 1;\n```"
        history = []
        with mock.patch.object(menu, "MOTOR", menu.Motor()), mock.patch.object(menu, "solicitar", side_effect=[(invalid, False), (valid, False)]) as call, contextlib.redirect_stdout(io.StringIO()):
            menu.conversar(history, "Crie uma constante em JavaScript", menu.PADRAO)
        self.assertEqual(call.call_count, 2)
        self.assertEqual(history[-1]["content"], valid)
        self.assertIn("SyntaxError", call.call_args.args[0][-1]["content"])


if __name__ == "__main__":
    unittest.main()
