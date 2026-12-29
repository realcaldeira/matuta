import contextlib
import http.client
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "menu"))
import chat  # noqa: E402
import chat_tools as tools  # noqa: E402
import codigo as menu  # noqa: E402

TREE = "\n".join(('textbox "Nome" [ref_1]', 'textbox "Senha" [ref_2] type="password"', 'button "Salvar" [ref_3]',
                  'button "Enviar pedido" [ref_4]', 'link "Outra" [ref_5] href="http://loja.test/outra"', 'button "" [ref_6]'))


class FakeBrowser:
    def __init__(self, fail=None):
        self.calls, self.fail = [], fail

    def call(self, action, **fields):
        self.calls.append((action, fields))
        if self.fail == action:
            raise tools.ToolError("falhou")
        if action == "open":
            return dict(tabId=7, url=fields["url"])
        if action == "tree":
            return dict(tree=TREE, url="http://loja.test/", title="Loja")
        if action == "text":
            return dict(text="Café custa R$ 32,90")
        return dict(ok=True)

    def ready(self):
        return None

    def screenshot(self, tab):
        return "a.jpg"

    def did(self, action):
        return [fields for name, fields in self.calls if name == action]


def step(action, target="", value=""):
    return dict(thought="porque sim", action=action, target=target, value=value)


class Risk(unittest.TestCase):
    elements = tools.elements(TREE)

    def check(self, *args, url="http://loja.test/", request=""):
        return tools.risk(step(*args), self.elements, url, request)

    def test_sensitive_buttons_always_need_a_yes(self):
        self.assertTrue(self.check("click", "ref_4"))
        self.assertTrue(self.check("click", "ref_6"))
        self.assertTrue(self.check("enter"))
        for label in ("Excluir conta", "Pagar agora", "Finalizar compra", "Publicar", "Delete", "Submit", "CONFIRMAR", "Transferência"):
            with self.subTest(label=label):
                self.assertTrue(tools.risk(step("click", "ref_1"), {"ref_1": f'button "{label}" [ref_1]'}, "http://loja.test/", ""))

    def test_plain_steps_do_not(self):
        self.assertIsNone(self.check("click", "ref_3"))
        self.assertIsNone(self.check("click", "ref_5"))
        self.assertIsNone(self.check("fill", "ref_1", "Ana"))
        self.assertIsNone(self.check("scroll"))

    def test_leaving_for_a_site_nobody_asked_for_needs_a_yes(self):
        self.assertTrue(self.check("open", "", "https://outro.test/?q=segredo"))
        self.assertIsNone(self.check("open", "", "http://loja.test/x"))
        self.assertIsNone(self.check("open", "", "https://outro.test/", request="abre outro.test"))

    def test_passwords_and_cards_are_never_typed(self):
        for line in ('textbox "Senha" [ref_1]', 'textbox "x" [ref_1] type="password"', 'textbox "Número do cartão" [ref_1]', 'textbox "CVV" [ref_1]'):
            with self.subTest(line=line):
                self.assertTrue(tools.is_secret(line))
        self.assertFalse(tools.is_secret('textbox "Nome" [ref_1]'))


class Browse(unittest.TestCase):
    def run_steps(self, steps, choices=(), browser=None, tab=None):
        browser, events, steps, choices = browser or FakeBrowser(), [], iter(steps), iter(choices)
        asked = []

        def decide(number):
            asked.append(number)
            return next(choices)
        answer, tab = tools.browse("abre loja.test e salva", [], tab, browser, lambda messages: next(steps),
                                   events.append, decide)
        return browser, answer, tab, asked, events

    def test_each_step_waits_for_approval(self):
        browser, answer, tab, asked, _ = self.run_steps(
            [step("open", "", "loja.test"), step("click", "ref_3"), step("finish", "", "Pronto")], ["yes", "yes"])
        self.assertEqual((answer, tab, len(asked)), ("Pronto", 7, 2))
        self.assertEqual(browser.did("open")[0]["url"], "https://loja.test")
        self.assertEqual(browser.did("click")[0]["ref"], "ref_3")

    def test_refusing_stops_before_acting(self):
        browser, answer, *_ = self.run_steps([step("click", "ref_3")], ["no"], tab=7)
        self.assertEqual(browser.did("click"), [])
        self.assertIn("não foi feito", answer)

    def test_approving_all_still_asks_for_sensitive_steps(self):
        browser, _, _, asked, _ = self.run_steps(
            [step("fill", "ref_1", "Ana"), step("click", "ref_3"), step("click", "ref_4"), step("finish", "", "ok")], ["all", "no"], tab=7)
        self.assertEqual(len(asked), 2)
        self.assertEqual([c["ref"] for c in browser.did("click")], ["ref_3"])

    def test_password_field_is_left_to_the_person(self):
        browser, _, _, _, events = self.run_steps([step("fill", "ref_2", "123"), step("finish", "", "ok")], ["yes"], tab=7)
        self.assertEqual(browser.did("fill"), [])
        self.assertTrue(any(e.get("manual") for e in events))

    def test_unknown_targets_and_addresses_never_reach_the_browser(self):
        browser, answer, *_ = self.run_steps(
            [step("click", "ref_99"), step("open", "", "javascript:alert(1)"), step("open", "", "file:///etc/passwd")], tab=7)
        self.assertEqual((browser.did("click"), browser.did("open")), ([], []))
        self.assertIn("não consegui", answer.lower())

    def test_failed_action_is_told_to_the_model(self):
        _, answer, _, _, events = self.run_steps([step("click", "ref_3"), step("finish", "", "não deu")], ["yes"], FakeBrowser("click"), 7)
        self.assertEqual(answer, "não deu")
        self.assertTrue(any(e.get("status") == "failed" for e in events))

    def test_it_gives_up_after_the_limit(self):
        _, answer, *_ = self.run_steps([step("scroll")] * 50, ["yes"] * 50, tab=7)
        self.assertIn(str(tools.MAX_STEPS), answer)


class Rasante(unittest.TestCase):
    def test_result_is_told_in_plain_words(self):
        for output, ok, text in (('done("Abri a Calculadora.") · 80 ms', True, "Abri a Calculadora."), ("ignored · 3 ms", False, "não entendeu"),
                                 ('precisa de confirmação: Enviar?\ndeclined · 9 ms', False, "Enviar?"),
                                 ("Falta a permissão de Acessibilidade em Ajustes.", False, "Acessibilidade"), ("", False, "não respondeu")):
            with self.subTest(output=output):
                done, message = tools.rasante_result(output)
                self.assertEqual(done, ok)
                self.assertIn(text, message)

    def test_plan_says_when_the_request_needs_a_cloud_model(self):
        rasante = tools.Rasante(Path("/x/Rasante.app"))
        for output, local in (('Abre a Calculadora → openApp("Calculadora")\n', True), ("Vê isso → vai para o modelo\n", False)):
            with mock.patch.object(tools.subprocess, "run", return_value=mock.Mock(stdout=output, returncode=0)):
                self.assertEqual(rasante.plan("x")["local"], local)

    def test_apps_come_from_the_foreground_list(self):
        listing = ' 1) "Dock" ASN:0x0:\n    pid = 1 type="UIElement"\n 2) "Notas" ASN:0x0:\n    bundleID="com.apple.Notes"\n    pid = 2 type="Foreground"\n 3) "Google Chrome" ASN:0x0:\n    bundleID="com.google.Chrome"\n    pid = 3 type="Foreground"\n'
        self.assertEqual(tools.foreground_apps(listing), [dict(name="Notas", id="com.apple.Notes")])


class Answer(unittest.TestCase):
    def ask(self, request, history=(), pieces=(("content", "Olá"),), stopped=lambda: False, **prefs):
        events, seen = [], []

        def fake(messages, thinking, options, limite=300, ao_vivo=None, formato=None):
            seen.append((messages, thinking, options))
            text = dict(thinking="", content="")
            for kind, piece in pieces:
                ao_vivo(kind, piece)
                text[kind] += piece
            return dict(message=text, done_reason="stop")
        with mock.patch.object(menu, "consultar", fake):
            result = chat.answer(list(history), request, dict(menu.PADRAO, **prefs), events.append, stopped)
        return result, events, seen

    def test_text_is_streamed(self):
        result, events, _ = self.ask("me conta uma história", pieces=(("content", "Era "), ("content", "uma vez")))
        self.assertEqual(result["content"], "Era uma vez")
        self.assertEqual([e["text"] for e in events if e["type"] == "content"], ["Era ", "uma vez"])

    def test_chained_percentages_use_reasoning_like_the_menu(self):
        _, _, seen = self.ask("R$ 50 caiu 30% e depois subiu 30%. Quanto vale?")
        self.assertTrue(seen[0][1])

    def test_stop_keeps_what_was_written(self):
        count = iter((False, True, True))
        result, _, _ = self.ask("conta", pieces=(("content", "um "), ("content", "dois")), stopped=lambda: next(count))
        self.assertEqual((result["content"], result["stopped"]), ("um ", True))

    def test_long_conversation_drops_the_oldest_turns(self):
        history = [dict(role=r, content="x" * 4000) for _ in range(20) for r in ("user", "assistant")]
        _, events, seen = self.ask("e agora?", history)
        self.assertLess(sum(len(m["content"]) for m in seen[0][0]), menu.PADRAO["contexto"] * 3)
        self.assertTrue(any(e["type"] == "trimmed" for e in events))


class Local(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(menu, "PREFS", self.folder / "preferencias.json")
        patch.start()
        self.addCleanup(patch.stop)
        self.app = chat.App(self.folder)
        self.app.power = True
        self.server = chat.serve(self.app, 0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.app.close)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(connection.close)
        sent = {"Cookie": f"matuta={self.app.key}", "Origin": f"http://127.0.0.1:{self.port}", "Content-Type": "application/json"}
        sent.update({k.replace("_", "-"): v for k, v in headers.items()})
        connection.request(method, path, None if body is None else json.dumps(body), {k: v for k, v in sent.items() if v is not None})
        response = connection.getresponse()
        return response, response.read()

    def talk(self, text="oi", **body):
        def fake(history, request, prefs, emit, stopped):
            emit(dict(type="content", text="Olá"))
            self.history = history
            return dict(content="Olá", thinking="", cut=False, stopped=False)
        with mock.patch.object(chat, "answer", fake):
            response, data = self.request("POST", "/api/chat", dict(text=text, **body))
        return response, [json.loads(line) for line in data.splitlines()]


class Server(Local):
    def test_without_the_key_nothing_answers(self):
        for path in ("/", "/api/state"):
            self.assertEqual(self.request("GET", path, Cookie=None)[0].status, 403)
        self.assertEqual(self.request("POST", "/api/chat", dict(text="oi"), Cookie="matuta=errada")[0].status, 403)

    def test_the_link_with_the_key_opens_the_page(self):
        response, _ = self.request("GET", f"/?key={self.app.key}", Cookie=None)
        self.assertEqual((response.status, response.getheader("Location")), (303, "/"))
        self.assertIn("HttpOnly", response.getheader("Set-Cookie"))
        self.assertIn("SameSite=Strict", response.getheader("Set-Cookie"))

    def test_other_sites_cannot_give_orders(self):
        for headers in (dict(Origin="https://malicioso.test"), dict(Origin="http://127.0.0.1:1"), dict(Origin=None), dict(Host="malicioso.test"),
                        dict(Content_Type="text/plain")):
            with self.subTest(headers=headers):
                self.assertEqual(self.request("POST", "/api/chat", dict(text="oi"), **headers)[0].status, 403)
        self.assertIn("frame-ancestors 'none'", self.request("GET", "/")[0].getheader("Content-Security-Policy"))

    def test_conversation_is_saved_continued_and_deleted(self):
        _, events = self.talk("Qual é a capital?")
        conversation = events[0]["conversation"]
        self.talk("e a população?", conversation=conversation)
        self.assertEqual([m["content"] for m in self.history], ["Qual é a capital?", "Olá"])
        saved = json.loads(self.request("GET", f"/api/conversations/{conversation}")[1])
        self.assertEqual((saved["title"], len(saved["messages"])), ("Qual é a capital?", 4))
        file = self.folder / "conversas" / f"{conversation}.json"
        if os.name == "posix":
            self.assertEqual(os.stat(file).st_mode & 0o777, 0o600)
        self.assertEqual(self.request("DELETE", f"/api/conversations/{conversation}")[0].status, 200)
        self.assertFalse(file.exists())

    def test_names_cannot_leave_the_folder(self):
        (self.folder / "segredo.json").write_text("{}")
        for path in ("/api/conversations/..%2Fsegredo", "/api/conversations/../segredo", "/api/shots/../chat.key", "/../chat.py", "/codigo.py"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path)[0].status, 404)

    def test_one_answer_at_a_time(self):
        self.app.generation.acquire()
        self.addCleanup(self.app.generation.release)
        self.assertEqual(self.request("POST", "/api/chat", dict(text="oi"))[0].status, 409)

    def test_bad_requests_are_refused(self):
        self.assertEqual(self.request("POST", "/api/chat", dict(text="  "))[0].status, 400)
        self.assertEqual(self.request("POST", "/api/chat", [1])[0].status, 400)
        self.assertEqual(self.request("POST", "/api/prefs", dict(name="foco", value="culinária"))[0].status, 400)

    def test_preferences_are_kept(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.request("POST", "/api/prefs", dict(name="foco", value="java"))[0].status, 200)
        self.assertEqual(json.loads(menu.PREFS.read_text())["foco"], "java")

    def test_attachments_go_to_the_model_as_data(self):
        self.talk("resuma", files=[dict(name="a.txt", text="conteúdo")])
        saved = json.loads(next((self.folder / "conversas").iterdir()).read_text())["messages"][0]
        self.assertEqual((saved["text"], saved["files"]), ("resuma", ["a.txt"]))
        self.assertIn(menu.AVISO_DOS_ANEXOS, saved["content"])
        self.assertEqual(self.request("POST", "/api/chat", dict(text="x", files=[dict(name="b", text="y" * 20000)]))[0].status, 400)

    def test_mac_request_needs_consent_for_cloud_and_an_app(self):
        rasante = mock.Mock()
        self.app.rasante = rasante
        rasante.plan.return_value = dict(local=False, plan="", opens=False)
        self.assertEqual(self.request("POST", "/api/mac", dict(text="vê isso", app="Notas"))[0].status, 428)
        rasante.plan.return_value = dict(local=True, plan='click("Salvar")', opens=False)
        self.assertEqual(self.request("POST", "/api/mac", dict(text="clica em Salvar"))[0].status, 428)
        rasante.run.assert_not_called()
        rasante.plan.return_value = dict(local=True, plan='openApp("Notas")', opens=True)
        rasante.run.return_value = (True, "Abri.")
        self.assertEqual(self.request("POST", "/api/mac", dict(text="abre as Notas"))[0].status, 200)
        rasante.run.assert_called_once()

    def test_stale_approval_is_ignored(self):
        run = self.app.start_run()
        run.waiting = 3
        self.assertEqual(self.request("POST", "/api/decision", dict(run=run.id, step=2, choice="yes"))[0].status, 409)
        self.assertEqual(self.request("POST", "/api/decision", dict(run=run.id, step=3, choice="yes"))[0].status, 200)
        self.assertEqual(run.choices.get_nowait(), "yes")


class Power(Local):
    def setUp(self):
        super().setUp()
        self.app.power = False
        self.engine = mock.Mock(compact=False, falha=None, ligado=False, processo=None)

        def start():
            self.engine.processo = mock.Mock(poll=lambda: None)

        def end():
            self.engine.processo = None
        self.engine.abrir.side_effect, self.engine.fechar.side_effect = start, end
        for place, name, value in ((menu, "MOTOR", self.engine), (menu, "hold_ollama", mock.Mock()), (menu, "liberar_ollama", mock.Mock()),
                                   (chat.setup, "start", mock.Mock(return_value=True)), (chat.setup, "need", mock.Mock(return_value=None))):
            patch = mock.patch.object(place, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.app.prefs = dict(self.app.prefs, motor="rust", memoria="auto")

    def turn(self, on):
        response, data = self.request("POST", "/api/power", dict(on=on))
        return response.status, json.loads(data)

    def is_on(self):
        return json.loads(self.request("GET", "/api/state")[1])["on"]

    def test_nothing_works_while_the_model_is_off(self):
        self.assertFalse(self.is_on())
        for method, path, body in (("POST", "/api/chat", dict(text="oi")), ("POST", "/api/browse", dict(text="oi")), ("POST", "/api/mac", dict(text="oi")),
                                   ("POST", "/api/prefs", dict(name="foco", value="java")), ("GET", "/api/conversations/" + "a" * 16, None),
                                   ("DELETE", "/api/conversations/" + "a" * 16, None)):
            with self.subTest(path=path, method=method):
                response, data = self.request(method, path, body)
                self.assertEqual((response.status, json.loads(data)["need"]), (409, "power"))
        self.engine.abrir.assert_not_called()

    def test_the_button_turns_it_on_and_off(self):
        self.assertEqual(self.turn(True), (200, dict(on=True)))
        self.assertTrue(self.is_on())
        self.assertEqual(self.talk()[0].status, 200)
        self.assertEqual(self.turn(False), (200, dict(on=False)))
        self.assertFalse(self.is_on())
        self.assertIsNone(self.engine.processo)

    def test_a_model_that_stopped_counts_as_off(self):
        self.turn(True)
        self.engine.processo = mock.Mock(poll=lambda: 1)
        self.assertFalse(self.is_on())
        self.turn(True)
        self.assertTrue(self.is_on())

    def test_ollama_takes_over_when_the_engine_does_not_open(self):
        def fail():
            self.engine.falha = "não abriu"
            raise menu.MotorFalhou("não abriu")
        self.engine.abrir.side_effect = fail
        self.assertEqual(self.turn(True)[0], 200)
        menu.hold_ollama.assert_called_once()
        self.assertTrue(self.is_on())
        self.turn(False)
        menu.liberar_ollama.assert_called_once()

    def test_it_stays_off_when_nothing_opens(self):
        self.app.prefs = dict(self.app.prefs, motor="ollama")
        menu.hold_ollama.side_effect = OSError("sem Ollama")
        status, body = self.turn(True)
        self.assertEqual(status, 502)
        self.assertIn("Ollama", body["error"])
        self.assertFalse(self.is_on())

    def test_what_is_missing_is_told(self):
        self.engine.abrir.side_effect = menu.MotorFalhou("não foi instalado")
        chat.setup.need.return_value = "model"
        patch = mock.patch.object(menu, "BINARIO", self.folder / "nenhum")
        patch.start()
        self.addCleanup(patch.stop)
        self.assertEqual(json.loads(self.request("GET", "/api/state")[1])["need"], "model")
        status, body = self.turn(True)
        self.assertEqual((status, body["need"]), (409, "model"))
        self.assertFalse(self.is_on())

    def test_the_model_can_be_downloaded_while_it_is_off(self):
        def fake(emit, stopped):
            emit(dict(type="progress", done=5, total=10))
        with mock.patch.object(chat.setup, "download", fake):
            events = [json.loads(line) for line in self.request("POST", "/api/setup", {})[1].splitlines()]
        self.assertEqual([event["type"] for event in events], ["start", "progress", "done"])
        self.assertFalse(self.is_on())

    def test_it_is_not_turned_off_in_the_middle_of_an_answer(self):
        self.turn(True)
        self.app.generation.acquire()
        self.addCleanup(self.app.generation.release)
        self.assertEqual(self.turn(False)[0], 409)
        self.assertTrue(self.is_on())

    def test_changing_the_engine_loads_the_model_again(self):
        self.turn(True)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.request("POST", "/api/prefs", dict(name="motor", value="ollama"))[0].status, 200)
        menu.hold_ollama.assert_called_once()
        self.assertIsNone(self.engine.processo)
        self.assertTrue(self.is_on())

    def test_closing_the_app_frees_the_memory(self):
        self.app.prefs = dict(self.app.prefs, motor="ollama")
        self.turn(True)
        self.app.close()
        menu.liberar_ollama.assert_called_once()


class Launch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name in ("codigo.py", "chat.py", "chat_tools.py", "model_setup.py"):
            shutil.copy(ROOT / "menu" / name, self.folder)
        shutil.copytree(ROOT / "menu" / "web", self.folder / "web")
        self.process = subprocess.Popen([sys.executable, "-IB", self.folder / "chat.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, env={**os.environ, "HOME": folder.name})
        self.addCleanup(self.process.stdout.close)
        self.addCleanup(self.process.wait)
        self.addCleanup(self.process.kill)
        self.addCleanup(self.process.stdin.close)

    def test_the_app_gets_a_working_link_and_closing_it_ends_everything(self):
        link = json.loads(self.process.stdout.readline())["url"]
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor())
        with opener.open(link, timeout=5) as page:
            self.assertIn("Matuta", page.read().decode())
        self.process.stdin.close()
        self.assertEqual(self.process.wait(timeout=5), 0)

    def test_node_saved_by_the_installer_is_used(self):
        node = Path(self.folder, "lugar", "node")
        (self.folder / "tools.json").write_text(json.dumps(dict(node=str(node))))
        with mock.patch.dict(os.environ, PATH="antes"):
            chat.App(self.folder).close()
            self.assertEqual(os.environ["PATH"].split(os.pathsep)[:2], [str(node.parent), "antes"])


class Bundled(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.bundle = Path(folder.name, "dados"), Path(folder.name, "app", "ghostab")
        self.bundle.mkdir(parents=True)
        self.pack("1.0.0")

    def pack(self, version):
        (self.bundle / "manifest.json").write_text(json.dumps(dict(version=version)))
        (self.bundle / "cli.cjs").write_text("console.log(JSON.stringify({ connected: true, node: Boolean(process.env.ELECTRON_RUN_AS_NODE) }))")

    def open(self):
        with mock.patch.object(chat, "BUNDLED_GHOSTAB", self.bundle):
            app = chat.App(self.folder)
        self.addCleanup(app.close)
        return app

    def test_the_ghostab_that_comes_with_the_app_gets_a_fixed_folder(self):
        self.assertEqual(self.open().ghostab.cli, self.folder / "ghostab" / "cli.cjs")
        self.assertTrue((self.folder / "ghostab" / "cli.cjs").is_file())

    def test_a_new_version_replaces_the_old_one(self):
        self.open()
        self.pack("1.1.0")
        self.open()
        self.assertEqual(json.loads((self.folder / "ghostab" / "manifest.json").read_text())["version"], "1.1.0")

    def test_the_one_chosen_by_the_installer_wins(self):
        mine = self.folder / "meu"
        shutil.copytree(self.bundle, mine)
        (self.folder / "tools.json").write_text(json.dumps(dict(ghostab=str(mine))))
        self.assertEqual(self.open().ghostab.cli, mine / "cli.cjs")

    @unittest.skipUnless(shutil.which("node"), "requer o Node")
    def test_the_window_can_lend_its_own_node(self):
        with mock.patch.dict(os.environ, MATUTA_NODE=shutil.which("node")):
            self.assertTrue(self.open().ghostab._run("status")["node"])

    def test_the_bridge_ends_with_the_app_only_if_the_app_started_it(self):
        for answer, expected in ((dict(ready=True, bridge="started"), 1), (dict(ready=True, bridge="running"), 0)):
            with self.subTest(answer=answer):
                browser = tools.Ghostab(self.bundle, self.folder)
                browser._run = mock.Mock(side_effect=lambda *args, **_: answer if args[0] == "start" else dict(connected=False))
                browser.ready()
                browser.close()
                self.assertEqual(sum(call.args[0] == "stop" for call in browser._run.mock_calls), expected)

    def test_an_extension_that_left_chrome_points_to_the_guide(self):
        browser = tools.Ghostab(self.bundle, self.folder)
        browser._run = mock.Mock(side_effect=lambda *args, **_: dict(ready=False, error="extension-disconnected") if args[0] == "start" else {})
        with self.assertRaisesRegex(tools.ToolError, "Conectar o Chrome"):
            browser.ready()


class Connect(Local):
    def setUp(self):
        super().setUp()
        folder = self.folder / "ghostab"
        folder.mkdir()
        (folder / "cli.cjs").touch()
        self.answer = dict(error="bridge-not-running", connected=False)
        self.app.ghostab = self.browser = tools.Ghostab(folder, self.folder)
        self.browser._run = mock.Mock(side_effect=lambda *args, **_: self.answer)
        self.browser._command = lambda *args: dict(args=[sys.executable, "-c", "import time; time.sleep(60)"])

    def ask(self, **body):
        response, data = self.request("POST", "/api/ghostab", body)
        return response.status, json.loads(data)

    def tools(self):
        return json.loads(self.request("GET", "/api/tools")[1])

    def test_waiting_for_the_extension_does_not_hold_the_page(self):
        self.assertEqual(self.ask(do="start"), (200, dict(ok=True)))
        first = self.browser.starting
        self.assertIsNone(first.poll())
        self.ask(do="start")
        self.assertIs(self.browser.starting, first)
        self.assertEqual(self.ask(do="stop")[0], 200)
        self.assertIsNotNone(first.poll())
        self.assertEqual(self.browser._run.mock_calls[-1].args, ("stop",))

    def test_a_bridge_of_someone_else_is_never_stopped(self):
        self.answer = dict(connected=False)
        self.ask(do="start")
        self.ask(do="stop")
        self.assertNotIn(mock.call("stop"), [mock.call(*call.args) for call in self.browser._run.mock_calls])

    def test_once_connected_the_app_remembers(self):
        self.assertEqual(self.tools(), dict(ghostab=False, linked=False, problem=None, apps=[]))
        self.answer = dict(connected=True)
        self.assertTrue(self.tools()["linked"])
        self.answer = dict(connected=False)
        self.assertEqual((self.tools()["ghostab"], self.tools()["linked"]), (False, True))
        self.assertTrue(json.loads(self.request("GET", "/api/state")[1])["linked"])

    def test_an_extension_that_left_is_forgotten(self):
        self.app.link(True)
        self.answer = dict(ready=False, error="extension-disconnected")
        self.assertEqual(self.request("POST", "/api/browse", dict(text="abre example.com"))[0].status, 200)
        self.assertFalse(self.app.linked)

    def test_a_taken_port_is_told(self):
        self.answer = dict(error="port-in-use")
        self.assertIn("3939", self.tools()["problem"])

    def test_buttons_open_chrome_and_the_folder(self):
        for system in ("mac", "windows", "linux"):
            with self.subTest(system=system), mock.patch.object(chat, "SYSTEM", system), mock.patch.object(tools, "launch", return_value=True) as launch, \
                    mock.patch.object(tools, "windows_chrome", return_value="chrome.exe"), mock.patch.object(tools.shutil, "which", return_value="/usr/bin/chrome"):
                self.assertEqual(self.ask(do="chrome"), (200, dict(ok=True)))
                self.assertEqual(self.ask(do="folder"), (200, dict(ok=True)))
                self.assertIn("hrome", str(launch.mock_calls[0].args))
                command = launch.mock_calls[1].args[0]
                self.assertIn(str(self.folder), command if isinstance(command, str) else command[-1])

    def test_a_missing_chrome_is_told(self):
        with mock.patch.object(chat, "SYSTEM", "linux"), mock.patch.object(tools.shutil, "which", return_value=None):
            self.assertEqual(self.ask(do="chrome"), (200, dict(ok=False)))
        self.assertFalse(tools.launch(["/nao/existe"]))

    def test_nothing_happens_while_the_model_is_off(self):
        self.app.power = False
        self.assertEqual(self.ask(do="start")[0], 409)
        self.browser._run.assert_not_called()

    def test_unknown_orders_are_refused(self):
        self.assertEqual(self.ask(do="rm")[0], 400)

    def test_the_packaged_libraries_stay_inside_the_app(self):
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.dict(os.environ, LD_LIBRARY_PATH="/app", LD_LIBRARY_PATH_ORIG="/fora"), \
                mock.patch.object(tools.subprocess, "Popen") as popen:
            popen.return_value.wait.return_value = 0
            self.assertTrue(tools.launch(["x"]))
        self.assertEqual(popen.call_args.kwargs["env"]["LD_LIBRARY_PATH"], "/fora")


if __name__ == "__main__":
    unittest.main()
