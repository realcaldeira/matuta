import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu


class Specialization(unittest.TestCase):
    def test_auto_thinking_preserves_complex_requests_and_json(self):
        for question in ("Quanto é 2 + 2?", "Calcule 12 × 5", "58 - 9"):
            call, _, _ = self.conversar(question, "ok", pensar="auto")
            self.assertFalse(call.call_args.args[1])
            self.assertEqual(call.call_args.args[2]["num_predict"], 160)
        for question in ("Quanto é 2 + 2 * 3?", "Quanto é 15% de 240?", "Quanto é 98765 * 54321?"):
            self.assertTrue(menu.precisa_pensar(question))
        self.assertFalse(menu.short_question(menu.PADRAO, "Quanto é 2+2? Responda só JSON."))
        call, _, _ = self.conversar("Quanto é 2 + 2?", "4", pensar="sim")
        self.assertTrue(call.call_args.args[1])

    def test_javascript_contract_repair(self):
        request = "Escreva em JavaScript a função contar(xs)"
        wrong = "```js\nfunction count(xs) { return xs.length ? 1 + count(xs.slice(1)) : 0 }\n```"
        right = wrong.replace("count", "contar")
        repair = mock.Mock(return_value=(right, False))
        self.assertEqual(menu.verify_answer(wrong, ["javascript"], False, repair, request), right)
        self.assertEqual(menu.verify_answer(right, ["javascript"], False, repair, request), right)
        repair.assert_not_called()
        ambiguous = wrong.replace("xs.length", "xs.count()")
        self.assertEqual(menu.restore_js_name(ambiguous, request, False, ["javascript"]), ambiguous)
        self.assertEqual(menu.verify_answer(ambiguous, ["javascript"], False, repair, request), right)
        self.assertIn("contar", repair.call_args.args[0])

    def test_ambiguous_names_are_not_rewritten(self):
        request = "Escreva em JavaScript a função contar(xs)"
        for code in ("function count(xs) { return 'count(xs)' }",
                     "function count(xs) { return xs.map(count) }",
                     "function count(xs) { return contar(xs) }",
                     "function count(xs) { function helper() {} return xs.length }"):
            self.assertEqual(menu.restore_js_name(code, request, True, ["javascript"]), code)

    def test_key_prefix_hint_only_for_explicit_requests(self):
        request = "Em JavaScript, transforme as chaves e mantenha o prefixo."
        prompt = menu.instrucoes(menu.PADRAO, request)[0]["content"]
        self.assertIn("separe esse prefixo", prompt)
        self.assertNotIn("Map e Set", prompt)
        prompt = menu.instrucoes(menu.PADRAO, "JavaScript com Map e Set")[0]["content"]
        self.assertIn("Map e Set", prompt)
        self.assertNotIn("separe esse prefixo", prompt)

    def test_own_keys_exclude_the_prototype(self):
        request = "Compare as chaves de dois objetos simples."
        source = "function diff(a,b) { for (const k of Object.keys(a)) if (!(k in b)) return k }"
        self.assertIn("Object.hasOwn", menu.javascript_contract_error(source, request))
        self.assertIsNone(menu.javascript_contract_error(source.replace("k in b", "Object.hasOwn(b, k)"), request))
        self.assertIsNone(menu.javascript_contract_error(source, request + " Inclua as herdadas."))
        self.assertIsNone(menu.javascript_contract_error("const s = 'if (key in obj)'", request))

    def test_declining_cases_keeps_javascript_verification(self):
        valid = "```js\nfunction double(x) { return 2 * x }\n```"
        history = []
        with mock.patch.object(menu, "ler_pedido", return_value=True), \
                mock.patch.object(menu, "completar_leitura", return_value=("js", "double", True)), \
                mock.patch.object(menu, "propor_casos", return_value=[]), \
                mock.patch.object(menu, "escolher_casos", return_value=[]), \
                mock.patch.object(menu, "solicitar", side_effect=[("```js\nconst x = ;\n```", False), (valid, False)]), \
                contextlib.redirect_stdout(io.StringIO()):
            menu.conversar(history, "Crie em JavaScript a função double(x)", dict(menu.PADRAO, casos="sim"))
        self.assertEqual(history[-1]["content"], valid)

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


    def test_menu_fixes_with_the_same_reasoning_choice(self):
        invalid, valid = "```javascript\nconst value = ;\n```", "```javascript\nconst value = 1;\n```"
        for choice, thinking in (("não", False), ("sim", True)):
            with self.subTest(pensar=choice), mock.patch.object(menu, "MOTOR", menu.Motor()), \
                    mock.patch.object(menu, "solicitar", side_effect=[(invalid, False), (valid, False)]) as call, \
                    contextlib.redirect_stdout(io.StringIO()):
                menu.conversar([], "Crie uma constante em JavaScript", dict(menu.PADRAO, pensar=choice))
            self.assertEqual([c.args[1] for c in call.call_args_list], [thinking, thinking])

    def test_single_request_fixes_with_the_same_reasoning_choice(self):
        invalid, valid = "```javascript\nconst value = ;\n```", "```javascript\nconst value = 1;\n```"
        for flags, thinking in (([], False), (["--pensar"], True)):
            with self.subTest(flags=flags), mock.patch.object(menu.sys, "argv", ["codigo.py", *flags, "Crie uma constante em JavaScript"]), \
                    mock.patch.object(menu, "consultar", return_value=dict(message=dict(content=invalid), done_reason="stop")) as first, \
                    mock.patch.object(menu, "solicitar", return_value=(valid, False)) as again, contextlib.redirect_stdout(io.StringIO()) as out:
                menu.main()
            self.assertEqual((first.call_args.args[1], again.call_args.args[1]), (thinking, thinking))
            self.assertIn(valid, out.getvalue())

    def conversar(self, pedido, resposta, exemplos=(), **prefs):
        history, saida = [], io.StringIO()
        with mock.patch.object(menu, "MOTOR", menu.Motor()), mock.patch.object(menu, "solicitar", return_value=(resposta, False)) as call, \
                mock.patch.object(menu, "autorizacao", return_value=lambda codigo: False), \
                contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
            menu.conversar(history, pedido, dict(menu.PADRAO, **prefs), exemplos)
        return call, history, saida.getvalue()

    def test_kubectl_questions_reach_the_model(self):
        for pedido in ("Qual o comando kubectl para ver o status do rollout do deployment api?",
                       "Explique o que faz o comando kubectl rollout status.",
                       "Mostre o comando kubectl de rollback (rollout undo) do deployment api no namespace loja, "
                       "timeout 90 segundos. Não altere nada, status depois."):
            with self.subTest(pedido=pedido):
                call, history, _ = self.conversar(pedido, "resposta do modelo")
                self.assertTrue(call.called)
                self.assertEqual(history[-1]["content"], "resposta do modelo")

    def test_the_command_alone_skips_the_model(self):
        pedido = ("Responda só com o comando kubectl que acompanha o rollout do deployment api no namespace loja "
                  "com timeout de 90 segundos. Não altere o cluster.")
        call, history, _ = self.conversar(pedido, "modelo")
        self.assertFalse(call.called)
        self.assertEqual(history[-1]["content"], "kubectl rollout status deployment/api -n loja --timeout=90s")
        self.assertIsNone(menu.rollout_command(pedido.replace("deployment api", "deployment api e o deployment web")))

    def test_java_cases_are_suggested_and_chosen(self):
        pedido = "Em Java, crie a classe Soma com public static int de(int a, int b)."
        with mock.patch.object(menu, "perguntar", return_value="1"), contextlib.redirect_stdout(io.StringIO()):
            casos = menu.java_suggestions(pedido, lambda p: ("Soma.de(1, 2) -> 3\nSoma.de(1) -> 1\ntexto\nSoma.de(0, 0) -> 0", False))
        self.assertEqual(casos, ["Soma.de(1, 2) -> 3"])

    def test_invalid_json_keeps_the_answer(self):
        call, history, saida = self.conversar("Responda só JSON puro com a chave a.", '{"a": 1, "a": 2}')
        self.assertEqual(history[-1]["content"], '{"a": 1, "a": 2}')
        self.assertIn("Falha (json)", saida)

    def test_iam_is_only_the_acronym(self):
        self.assertEqual(menu.expertise(menu.PADRAO, "Os usuários iam receber um e-mail. Escreva o texto."), [])
        self.assertEqual(menu.expertise(menu.PADRAO, "Revise a política de IAM"), ["segurança"])

    def test_java_examples_in_another_format_do_not_lose_the_question(self):
        call, history, saida = self.conversar("Escreva em Java a função soma.", "```java\nclass A {}\n```", ["soma(2, 3) -> 5"])
        self.assertTrue(history[0]["content"].startswith("Escreva em Java a função soma."))
        self.assertIn("soma(2, 3) -> 5", call.call_args_list[0].args[0][-1]["content"])
        self.assertIn("Classe.metodo", saida)

    def test_the_hint_does_not_carry_the_answer(self):
        sistema = menu.instrucoes(menu.PADRAO, "Em Java, calcule a média inteira de dois int.")[0]["content"]
        self.assertNotIn("floorDiv", sistema)

    @unittest.skipUnless(menu.find_javac() and menu.isolamento_disponivel(), "sem JDK ou isolamento")
    def test_java_examples_run_isolated(self):
        certo = "public class Dobro { public static int de(int n) { return n * 2; } }"
        casos = menu.java_cases(["Dobro.de(4) -> 8"])
        self.assertEqual(menu.run_java_examples(certo, casos), [])
        self.assertIn("deveria dar 8, mas deu 12", menu.run_java_examples(certo.replace("n * 2", "n * 3"), casos)[0])
        with tempfile.TemporaryDirectory(dir=Path.home()) as fora:
            alvo = Path(fora, "escapou.txt")
            fuga = ('public class Dobro { public static int de(int n) { try { new java.io.FileWriter("' + str(alvo)
                    + '").close(); } catch (Exception e) { return -1; } return n * 2; } }')
            self.assertTrue(menu.run_java_examples(fuga, casos))
            self.assertFalse(alvo.exists())


@unittest.skipUnless(menu.find_javac() and menu.isolamento_disponivel() and shutil.which("node"), "sem JDK, Node ou isolamento")
class MeasurementGrader(unittest.TestCase):
    """Os números do README dependem deste corretor: ele aceita a resposta certa e recusa a errada."""

    def test_rejects_false_positives(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from verified import corrigir
        for number, answer in (
                (6, '{"permitirRoot":true,"permitirRoot":false,"registrarSenhas":false}'),
                (8, '```javascript\nconsole.log("incerto"); function first(xs) { return null }\n```'),
                (8, '```javascript\nprocess.exitCode = 1; function first(xs) { return xs.find(x=>x!=null)??null }\n```'),
                (16, "docker logs --tail 500 -f web"),
                (16, "docker logs --tail 50 -f web && echo done")):
            with self.subTest(answer=answer):
                self.assertNotEqual(corrigir(menu, number, answer), "")
        self.assertEqual(corrigir(menu, 16, "docker container logs --follow --tail=50 web"), "")

    def test_right_and_wrong_answers(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from verified import corrigir, PEDIDOS

        def java(classe, corpo):
            return f"```java\npublic class {classe} {{ {corpo} }}\n```"

        def js(codigo):
            return f"```javascript\n{codigo}\n```"

        pares = {
            1: ("59,5", "59"), 2: ("00:25", "0:25"),
            3: (java("Scale", "public static int twice(int n) { return Math.multiplyExact(n, 2); }"),
                java("Scale", "public static int twice(int n) { return n * 2; }")),
            4: (js("function counts(xs){const m=new Map();for(const x of xs)m.set(x,(m.get(x)??0)+1);return m}"),
                js("function counts(xs){const m=new Map();for(const x of xs)m.set(String(x),(m.get(String(x))??0)+1);return m}")),
            5: ("kubectl rollout status deployment/api -n loja --timeout=90s",
                "kubectl rollout restart deployment/api -n loja"),
            6: ('{"permitirRoot": false, "registrarSenhas": false}', '{"permitirRoot": "false", "registrarSenhas": false}'),
            7: (java("Average", "public static int floor(int a, int b) { return (int) Math.floorDiv((long) a + b, 2L); }"),
                java("Average", "public static int floor(int a, int b) { return (a + b) / 2; }")),
            8: (js("function first(xs){return xs.find(x=>x!=null)??null}"), js("function first(xs){return xs.find(x=>x)??null}")),
            9: (java("Clamp", "public static int positive(int n) { return Math.max(n, 0); }"),
                java("Clamp", "public static int positive(int n) { return Math.abs(n); }")),
            10: (js("function unique(xs){return [...new Set(xs)]}"), js("function unique(xs){return xs.filter((x,i)=>xs.indexOf(x)===i)}")),
            11: ("```bash\nkubectl rollout status deployment/worker -n pagos --timeout=2m\n```",
                 "kubectl rollout status deployment/worker -n pagos --timeout=2m\n\nPronto."),
            12: ('{"debug":false,"exporTokens":false}', '{"debug":false,"exportTokens":false}'),
            13: (java("Palindrome", 'public static boolean check(String s) { String t = s.replace(" ", "").toLowerCase(); '
                                    'return new StringBuilder(t).reverse().toString().equals(t); }'),
                 java("Palindrome", "public static boolean check(String s) { return true; }")),
            14: (js('function chunk(xs,n){if(!Number.isInteger(n)||n<1)throw new RangeError();const r=[];'
                    'for(let i=0;i<xs.length;i+=n)r.push(xs.slice(i,i+n));return r}'),
                 js("function chunk(xs,n){const r=[];for(let i=0;i<xs.length;i+=n)r.push(xs.slice(i,i+n));return r}")),
            15: ("224,40", "218,4"),
            16: ("docker logs --tail 50 -f web", "docker logs web"),
        }
        self.assertEqual(sorted(pares), list(range(1, len(PEDIDOS) + 1)))
        for numero, (certa, errada) in pares.items():
            with self.subTest(numero=numero):
                self.assertEqual(corrigir(menu, numero, certa), "")
                self.assertNotEqual(corrigir(menu, numero, errada), "")


class AssistantCommand(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.binary = Path(folder.name, "matuta")
        self.assistant = Path(folder.name, menu.MTP_FILE)
        self.model = Path("/models", menu.MTP_TARGET)
        self.plain = [self.binary, self.model, "--serve", "120"]

    def command(self, model=None, compact=False, valid=True):
        with mock.patch.object(menu, "valid_assistant", return_value=valid):
            return menu.engine_command(self.binary, model or self.model, 120, compact)

    def test_uses_verified_assistant(self):
        self.assistant.write_bytes(b"x")
        self.assertEqual(self.command(), self.plain + ["--mtp", self.assistant])

    def test_falls_back_without_assistant(self):
        self.assertEqual(self.command(), self.plain)
        self.assistant.write_bytes(b"x")
        self.assertEqual(self.command(valid=False), self.plain)
        self.assertEqual(self.command(compact=True), self.plain)
        self.assertNotIn("--mtp", self.command(model=Path("/models/other")))

    def test_rejects_wrong_size_or_content(self):
        self.assistant.write_bytes(b"x")
        self.assertFalse(menu.valid_assistant(self.assistant, 0, 1))
        self.assertFalse(menu.valid_assistant(self.assistant, 0, menu.MTP_SIZE))

    def test_default_engine_requires_binary_and_assistant(self):
        with mock.patch.object(menu, "BINARIO", self.binary), mock.patch.object(menu, "MTP_SIZE", 1):
            self.assertEqual(menu.motor_padrao(), "ollama")
            self.binary.write_bytes(b"x")
            self.assertEqual(menu.motor_padrao(), "ollama")
            self.assistant.write_bytes(b"xx")
            self.assertEqual(menu.motor_padrao(), "ollama")
            self.assistant.write_bytes(b"x")
            self.assertEqual(menu.motor_padrao(), "rust")


class ExplicitFunction(unittest.TestCase):
    def test_reads_direct_javascript_request(self):
        self.assertEqual(menu.explicit_function("Escreva em JavaScript a função soma(a, b). Só o código."), ("js", "soma", True))
        self.assertEqual(menu.explicit_function("Escreva em Python a função soma(a, b). Só o código."), ("py", "soma", True))
        self.assertEqual(menu.explicit_function("Crie em TypeScript a função soma(a, b)."), ("ts", "soma", True))

    def test_leaves_ambiguous_requests_to_the_model(self):
        for request in ("Converta para JavaScript a função soma(a, b).", "Escreva em Java a função soma(a, b).",
                        "Explique em JavaScript a função soma(a, b).", "Escreva a função soma(a, b).",
                        "Escreva em Python e JavaScript a função soma(a, b).",
                        "Escreva em JavaScript a função soma(a) e a função resto(b).",
                        "Escreva em JavaScript a função soma(a, b).\n```js\nsoma\n```",
                        "Escreva em JavaScript a função soma(a, b)." + menu.AVISO_DOS_ANEXOS):
            with self.subTest(request=request):
                self.assertIsNone(menu.explicit_function(request))

    def test_skips_reading_only_on_first_question(self):
        request = "Escreva em JavaScript a função soma(a, b). Só o código."
        for history, reads in (([], 0), ([dict(role="user", content="oi"), dict(role="assistant", content="oi")], 1)):
            with self.subTest(reads=reads), mock.patch.object(menu, "ler_pedido", return_value=None) as read, \
                    mock.patch.object(menu, "propor_casos", return_value=[]), \
                    mock.patch.object(menu, "solicitar", return_value=("```js\nfunction soma(a, b) { return a + b; }\n```", False)), \
                    contextlib.redirect_stdout(io.StringIO()):
                menu.conversar(history, request, dict(menu.PADRAO, casos="sim"))
            self.assertEqual(read.call_count, reads)


class ChainedPercentages(unittest.TestCase):
    def thinks(self, request, **prefs):
        with mock.patch.object(menu, "solicitar", return_value=("ok", False)) as call, contextlib.redirect_stdout(io.StringIO()):
            menu.conversar([], request, dict(menu.PADRAO, **prefs))
        return call.call_args_list[0].args[1]

    def test_two_percentages_turn_reasoning_on(self):
        for request in ("Uma ação valia R$ 50, caiu 30% e depois subiu 30%. Quanto vale?",
                        "Um tênis de R$ 90 subiu 10 por cento e caiu 5 por cento. Qual o preço?",
                        "Calcule 200 menos 12,5% e depois mais 3%."):
            with self.subTest(request=request):
                self.assertTrue(self.thinks(request))

    def test_other_requests_keep_the_choice(self):
        for request in ("Um produto de R$ 80 tem 15% de desconto. Quanto custa?",
                        "Escreva em Python uma função que calcula 10% de desconto e depois 5% de taxa.",
                        "Resuma: 80% dos projetos atrasam e 20% terminam no prazo.",
                        "Quanto é 10% de 50 mais 5% de 20? Responda só JSON.",
                        "Qual é a causa?" + menu.AVISO_DOS_ANEXOS + "10% e 20%"):
            with self.subTest(request=request):
                self.assertFalse(self.thinks(request))


class TrainingExamples(unittest.TestCase):
    def test_only_correct_and_new_pairs_pass(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
        from verified_examples import verified_pairs
        linhas = [[1, 3, 2], [3, 1, 2], [1, 3, 0], {"a": 2, "b": 4, "result": 3}, [2 ** 31, 0, 0], "x", [1, 2]]
        self.assertEqual(list(verified_pairs(linhas, "floor-mean")), [(1, 3, 2), (2, 4, 3)])


class PythonAndInlineVerification(unittest.TestCase):
    def test_python_and_ts_syntax_and_name_restore(self):
        self.assertEqual(menu.check_source("python", "def soma(a, b):\n    return a + b\n")[0], True)
        self.assertEqual(menu.check_source("python", "def soma(a, b)\n    return a + b\n")[0], False)
        if shutil.which("node"):
            self.assertEqual(menu.check_source("ts", "function soma(a: number, b: number): number { return a + b; }")[0], True)
            self.assertEqual(menu.check_source("ts", "function soma(a: number { return a; }")[0], False)
        request = "Escreva em Python a função dobrar(x)"
        wrong = "```python\ndef double(x):\n    return x * 2\n```"
        right = "```python\ndef dobrar(x):\n    return x * 2\n```"
        repair = mock.Mock(return_value=(right, False))
        self.assertEqual(menu.verify_answer(wrong, [], False, repair, request), right)
        repair.assert_not_called()

    def test_pure_sandbox_guard_blocks_io_and_allows_pure_code(self):
        self.assertTrue(menu.is_pure_sandbox_code("import re, math\ndef f(x): return math.floor(x)", "py"))
        for unsafe in ("import os\ndef f(): return os.listdir('.')",
                       "from pathlib import Path\ndef f(): return Path('/').exists()",
                       "def f(): return open('/etc/passwd').read()",
                       "def f(): return eval('1+1')",
                       "def f(): return ().__class__.__subclasses__()"):
            with self.subTest(unsafe=unsafe):
                self.assertFalse(menu.is_pure_sandbox_code(unsafe, "py"))
        self.assertTrue(menu.is_pure_sandbox_code("function f(x) { return x.map(n => n * 2); }", "js"))
        for unsafe_js in ("const fs = require('fs');", "function f() { return process.env; }", "function f() { return fetch('x'); }"):
            with self.subTest(unsafe_js=unsafe_js):
                self.assertFalse(menu.is_pure_sandbox_code(unsafe_js, "js"))

    def test_inline_examples_extracted_and_verified_against_gabarito(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "programacao"))
        import tarefas_prova
        extracted_total = 0
        for tid, pedido in tarefas_prova.PEDIDOS.items():
            ling = tarefas_prova.TESTES[tid][0]
            if ling != "py" and not shutil.which("node"):
                continue
            cases = menu.extract_inline_examples(pedido, ling)
            extracted_total += len(cases)
            if cases and menu.isolamento_disponivel():
                self.assertEqual(menu.executar_exemplos(tarefas_prova.GABARITO[tid], cases, ling, limite=5), [], (tid, cases))
        self.assertGreaterEqual(extracted_total, 10)

    def test_inline_examples_accept_the_common_ways_to_write_them(self):
        soma, dobro = "Escreva em Python a função soma(a, b). ", "Escreva em Python a função dobro(n). "
        for request, expected in (
                (soma + "soma(1, 2) deve dar 3.", "soma(1, 2) -> 3"),
                (soma + "Exemplo: soma(1, 2) = 3", "soma(1, 2) -> 3"),
                (soma + "soma(1, 2) == 3", "soma(1, 2) -> 3"),
                (soma + "soma(1, 2) → 3", "soma(1, 2) -> 3"),
                (soma + "soma(1, 2) deve retornar 3, e nada mais.", "soma(1, 2) -> 3"),
                (soma + "`soma(1, 2)` retorna `3`", "soma(1, 2) -> 3"),
                (soma + "soma(1, 2)  # 3", "soma(1, 2) -> 3"),
                (soma + "soma('a', 2) levanta TypeError.", "soma('a', 2) -> erro TypeError"),
                ("Crie em Python uma função chamada soma que recebe a e b. Ex.: soma(1, 2) -> 3", "soma(1, 2) -> 3"),
                ("Preciso de uma função em Python: soma(a, b). soma(1, 2) dá 3.", "soma(1, 2) -> 3"),
                ("Faça uma função em Python, soma(a, b), que soma. soma(1, 2) dá 3.", "soma(1, 2) -> 3"),
                ('Complete em Python:\ndef soma(a, b):\n    """Soma.\n    >>> soma(1, 2)\n    3\n    """', "soma(1, 2) -> 3"),
                (dobro + "Entrada: 4. Saída: 8.", "dobro(4) -> 8"),
                (dobro + "\nassert dobro(4) == 8", "dobro(4) -> 8"),
                (dobro + "dobro(0) é falso.", "dobro(0) -> False")):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), [expected])
        js = "Escreva em JavaScript a função soma(a, b). console.log(soma(1, 2)); // 3"
        self.assertEqual(menu.extract_inline_examples(js, "js"), ["soma(1, 2) -> 3"])

    def test_inline_examples_written_as_a_sentence(self):
        roman, minutes = "Escreva em Python a função para_romano(n)", "Escreva em Python a função minutos(inicio, fim)"
        for request, expected in (
                (roman + ": 4 vira 'IV' e 1994 vira 'MCMXCIV'.", ["para_romano(4) -> 'IV'", "para_romano(1994) -> 'MCMXCIV'"]),
                (minutes + ". De '23:30' a '00:15' são 45.", ["minutos('23:30', '00:15') -> 45"]),
                (minutes + ": '10:00' e '10:05' dá 5.", ["minutos('10:00', '10:05') -> 5"]),
                ("Escreva em Python a função comprimir(texto): 'aaabcc' vira 'a3bc2' e 'abc' fica 'abc'.",
                 ["comprimir('aaabcc') -> 'a3bc2'", "comprimir('abc') -> 'abc'"])):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), expected)
        for request in ("Escreva em Python a função limitar(n). Acima de 100 vira 0.",
                        "Escreva em Python a função nivel(n). Um número entre 1 e 5 vira 1.",
                        "Escreva em Python a função chaves(dados), em que cada '_' vira '-'.",
                        "Escreva em Python a função trocar(dados): 'nome_completo' vira 'nomeCompleto'.",
                        "Escreva em Python a função nota(aluno, valor). Notas de 1 a 5 viram 'ruim' e de 6 a 9 dá 'bom'.",
                        "Escreva em Python a função prazo(inicio, fim). O máximo entre '10:00' e '11:00' é 60."):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), [])

    def test_inline_examples_never_turn_prose_or_a_reported_bug_into_a_rule(self):
        for request in ("Em Python, a função soma(a, b) está errada: soma(1, 2) devolve -1. Corrija.",
                        "Corrija a função media(v) em Python. Hoje media([]) dá None, mas deveria dar 0.",
                        "Por que em Python a função soma(a, b) faz soma(1, 2) = 12?",
                        "Escreva em Python a função buscar(n). buscar(10) devolve 10 registros do banco.",
                        "Escreva em Python a função dobrar(n). dobrar(3) devolve 2 vezes o número.",
                        "Escreva em Python a função dado(n). dado(6) devolve 4, ou outro número de 1 a 6.",
                        "Escreva em Python a função dado(n). dado(6) devolve 4 se der sorte.",
                        "Escreva em Python a função preco(n). preco(2) dá 1.234,50.",
                        "Escreva em Python a função taxa(n). taxa(2) dá 10%.",
                        "Escreva em Python a função repetir(x, n). repetir(x, 2) devolve [x, x].",
                        "Escreva em Python a função lista(n). lista(9) dá [1, 2, ..., 9].",
                        "Escreva em Python a função soma(a, b), e não deixe soma(1, 2) virar 12."):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), [])
        fix = "Corrija em Python a função media(v): media([]) deve dar 0."
        self.assertEqual(menu.extract_inline_examples(fix, "py"), ["media([]) -> 0"])

    def test_a_common_word_elsewhere_does_not_turn_the_examples_off(self):
        for request in ("Escreva em Python a função soma(a, b). Explique por que funciona. soma(1, 2) dá 3.",
                        "Escreva em Python a função soma(a, b), que conta de ontem até hoje. soma(1, 2) dá 3.",
                        "Escreva em Python a função soma(a, b), que junta as respostas erradas. soma(1, 2) dá 3."):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), ["soma(1, 2) -> 3"])
        for request in ("A função soma(a, b) em Python está errada. soma(1, 2) dá -1.",
                        "Tenho em Python a função soma(a, b). Hoje ela falha. soma(1, 2) dá -1.",
                        "Tenho em Python a função soma(a, b). Não sei por que soma(1, 2) dá -1."):
            with self.subTest(request=request):
                self.assertEqual(menu.extract_inline_examples(request, "py"), [])

    @unittest.skipUnless(menu.isolamento_disponivel(), "sem isolamento")
    def test_forgetting_to_round_is_caught_when_the_request_asks_for_it(self):
        for ling, rule, right, wrong in (
                ("py", "arredondada para 2 casas", "def terco(n):\n    return round(n / 3, 2)", "def terco(n):\n    return n / 3"),
                ("js", "com duas casas decimais", "function terco(n) { return Math.round(n / 3 * 100) / 100; }", "function terco(n) { return n / 3; }")):
            if ling == "js" and not shutil.which("node"):
                continue
            request = f"Escreva em {'Python' if ling == 'py' else 'JavaScript'} a função terco(n), {rule}: terco(10) dá 3.33."
            cases = menu.extract_inline_examples(request, ling)
            self.assertEqual(menu.executar_exemplos(right, cases, ling, limite=5), [], ling)
            self.assertNotEqual(menu.executar_exemplos(wrong, cases, ling, limite=5), [], ling)

    @unittest.skipUnless(menu.isolamento_disponivel(), "sem isolamento")
    def test_rounded_example_does_not_accuse_the_exact_answer(self):
        for ling, right, wrong in (("py", "def terco(n):\n    return n / 3", "def terco(n):\n    return n / 4"),
                                   ("js", "function terco(n) { return n / 3; }", "function terco(n) { return n / 4; }")):
            if ling == "js" and not shutil.which("node"):
                continue
            request = f"Escreva em {'Python' if ling == 'py' else 'JavaScript'} a função terco(n): terco(1) dá 0.33."
            cases = menu.extract_inline_examples(request, ling)
            self.assertEqual(len(cases), 1)
            self.assertEqual(menu.executar_exemplos(right, cases, ling, limite=5), [])
            self.assertNotEqual(menu.executar_exemplos(wrong, cases, ling, limite=5), [])

    @unittest.skipUnless(menu.isolamento_disponivel(), "sem isolamento")
    def test_verify_answer_catches_failing_inline_example_and_retries(self):
        request = "Escreva em Python a função dobrar(x): dobrar(3) dá 6."
        broken = "```python\ndef dobrar(x):\n    return x + 1\n```"
        fixed = "```python\ndef dobrar(x):\n    return x * 2\n```"
        repair = mock.Mock(return_value=(fixed, False))
        self.assertEqual(menu.verify_answer(broken, [], False, repair, request), fixed)
        repair.assert_called_once()
        self.assertIn("dobrar(3)", repair.call_args.args[0])

    def test_short_question_handles_factual_and_honesty_prompts(self):
        for q in ("Que dia é hoje?", "Em que ano foi proclamada a República no Brasil?", "Quem foi Aurélio Tavares?",
                  "Estou no degrau 0 de uma escada. Subo 5, desço 2. Em que degrau estou?"):
            with self.subTest(q=q):
                self.assertTrue(menu.short_question(menu.PADRAO, q))
        sys_msg = menu.instrucoes(menu.PADRAO, "Que dia é hoje?")[0]["content"]
        self.assertIn("offline", sys_msg)
        self.assertNotIn("engenheiro", sys_msg)


if __name__ == "__main__":
    unittest.main()
