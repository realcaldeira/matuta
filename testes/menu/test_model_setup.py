import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "menu"), str(ROOT / "testes" / "app")]
import codigo as menu  # noqa: E402
import model_setup as setup  # noqa: E402
from fake_ollama import ANSWER, PROFILE, SOURCE, Fake  # noqa: E402


class Setup(unittest.TestCase):
    def ollama(self, **options):
        fake = Fake(**options).start()
        self.addCleanup(fake.server_close)
        self.addCleanup(fake.shutdown)
        for name, value in (("OLLAMA", fake.url), ("RAW", False)):
            patch = mock.patch.object(menu, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        return fake

    def download(self, stopped=lambda: False):
        events = []
        setup.download(events.append, stopped)
        return events

    def test_it_knows_what_is_missing(self):
        self.ollama()
        self.assertEqual(setup.need(), "model")
        self.ollama(models=[PROFILE])
        self.assertIsNone(setup.need())

    def test_without_ollama_it_depends_on_being_installed(self):
        with mock.patch.object(menu, "OLLAMA", "http://127.0.0.1:9"):
            with mock.patch.object(setup, "launcher", return_value=None):
                self.assertEqual(setup.need(), "ollama")
            with mock.patch.object(setup, "launcher", return_value=["ollama", "serve"]):
                self.assertIsNone(setup.need())

    def test_the_download_ends_with_the_profile_ready(self):
        fake = self.ollama()
        events = self.download()
        self.assertEqual(fake.models, {PROFILE})
        progress = [event["done"] for event in events if event["type"] == "progress"]
        self.assertEqual(progress, sorted(progress))
        self.assertEqual(progress[-1], 7_121_861_440 + 175_115_840)
        created = fake.did("/api/create")[0]
        self.assertEqual(list(created["files"].values()), [setup.WEIGHTS])
        self.assertIn("engenheiro de software", created["system"])
        self.assertEqual(created["parameters"]["num_ctx"], 8192)
        self.assertEqual(created["parameters"]["stop"], ["<turn|>", "<|turn>"])
        self.assertIsNone(setup.need())

    def test_weights_already_here_are_not_downloaded_again(self):
        fake = self.ollama(models=["gemma4-gguf:12b-q4_K_M"])
        self.download()
        self.assertEqual(fake.did("/api/pull"), [])
        self.assertIn(PROFILE, fake.models)

    def test_a_model_the_person_already_had_is_kept(self):
        fake = self.ollama(models=[SOURCE])
        fake.weights = False
        self.download()
        self.assertEqual(fake.models, {SOURCE, PROFILE})

    def test_pausing_drops_the_connection_and_creates_nothing(self):
        fake = self.ollama(delay=0.01)
        seen = []
        with self.assertRaises(KeyboardInterrupt):
            setup.download(seen.append, lambda: len(seen) > 3)
        self.assertEqual(fake.models, set())
        self.assertEqual(fake.did("/api/create"), [])

    def test_the_reason_of_a_failure_is_told(self):
        self.ollama(fail="no space left on device")
        with self.assertRaisesRegex(ValueError, "no space left"):
            self.download()

    def test_a_profile_made_by_the_app_uses_the_portuguese_format(self):
        fake = self.ollama(models=[PROFILE])
        setup.need()
        self.assertTrue(menu.RAW)
        said = []
        with mock.patch.object(menu.MOTOR, "ligado", False):
            answer = menu.consultar([dict(role="user", content="O que é cordel?")], False, dict(num_ctx=8192),
                                    ao_vivo=lambda kind, part: said.append(part))
        self.assertEqual(answer["message"]["content"].strip(), ANSWER)
        self.assertEqual("".join(said).strip(), ANSWER)
        sent = fake.did("/api/generate")[-1]
        self.assertTrue(sent["raw"])
        self.assertTrue(sent["prompt"].startswith("<|turn>system\nVocê é um engenheiro"))
        self.assertTrue(sent["prompt"].endswith("<|turn>user\nO que é cordel?<turn|>\n<|turn>model\n" + menu.PENSAR_DESLIGADO))

    def test_a_profile_made_by_the_installer_keeps_the_old_path(self):
        self.ollama(models=[PROFILE], renderer=False)
        menu.RAW = True
        setup.need()
        self.assertFalse(menu.RAW)


class Portable(unittest.TestCase):
    def test_the_menu_loads_where_unix_modules_do_not_exist(self):
        import subprocess
        code = ("import sys; sys.modules.update(termios=None, resource=None, readline=None);"
                f"sys.path.insert(0, {str(ROOT / 'menu')!r}); import chat; print(chat.menu.PREFS.name)")
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.stdout.strip(), "preferencias.json", result.stderr)

    def test_each_system_has_its_folder(self):
        home = Path("casa")
        self.assertEqual(menu.data_folder("darwin", {}, home), home / "Library" / "Application Support" / "MatutaGemma")
        self.assertEqual(menu.data_folder("win32", dict(LOCALAPPDATA="dados"), home), Path("dados") / "Matuta")
        self.assertEqual(menu.data_folder("linux", {}, home), home / ".local" / "share" / "matuta")
        self.assertEqual(menu.data_folder("linux", dict(XDG_DATA_HOME="/dados"), home), Path("/dados/matuta"))


if __name__ == "__main__":
    unittest.main()
