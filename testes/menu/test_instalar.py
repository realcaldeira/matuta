"""Testes do instalador, do atalho `ollama`, do critério das perguntas gerais e do coletor de respostas.

Tudo em pastas temporárias. Nada é instalado e o Ollama não é chamado.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
for pasta in ("scripts", "testes/gerais", "testes/programacao", "menu"):
    sys.path.insert(0, str(RAIZ / pasta))
import gerar  # noqa: E402
import instalar  # noqa: E402
import perguntas  # noqa: E402


def falso(caminho, texto):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(f"#!/bin/sh\n{texto}\n")
    caminho.chmod(0o755)
    return caminho


class Instalador(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.bin = self.pasta / ".local" / "bin"
        self.bin.mkdir(parents=True)

    def instalar_atalhos(self):
        with mock.patch.object(instalar, "BIN", self.bin), mock.patch("builtins.print"):
            instalar.instalar_atalhos()

    def test_atalho_que_ja_existe_nao_e_seguido_nem_perdido(self):
        app = falso(self.pasta / "app" / "ollama", "echo app")
        meu = falso(self.pasta / "ia.sh", "echo minha")
        (self.bin / "ollama").symlink_to(app)
        (self.bin / "ia").symlink_to(meu)
        self.instalar_atalhos()
        self.assertEqual((app.read_text(), meu.read_text()), ("#!/bin/sh\necho app\n", "#!/bin/sh\necho minha\n"))
        self.assertEqual((self.bin / "ollama.antes").resolve(), app.resolve())
        self.assertEqual((self.bin / "ia.antes").resolve(), meu.resolve())
        self.assertFalse((self.bin / "ollama").is_symlink())

    def test_instalar_de_novo_nao_guarda_o_proprio_atalho(self):
        self.instalar_atalhos()
        self.instalar_atalhos()
        self.assertEqual(sorted(p.name for p in self.bin.iterdir()), ["ia", "ollama"])

    def atalho(self, *args, path=""):
        """O atalho instalado, num Mac em que o Ollama não está em /usr/local/bin."""
        texto = (RAIZ / "menu" / "ollama").read_text().replace("/usr/local/bin/ollama", str(self.pasta / "nao-existe"))
        atalho = self.bin / "ollama"
        atalho.write_text(texto)
        atalho.chmod(0o755)
        ambiente = {"HOME": str(self.pasta), "PATH": f"{self.bin}:{path}:/usr/bin:/bin"}
        return subprocess.run([atalho, *args], capture_output=True, text=True, env=ambiente, timeout=10)

    def test_atalho_acha_o_ollama_em_outra_pasta_do_path(self):
        falso(self.pasta / "brew" / "ollama", 'echo "o de verdade $*"')
        self.assertEqual(self.atalho("list", path=str(self.pasta / "brew")).stdout, "o de verdade list\n")

    def test_atalho_usa_o_que_foi_guardado(self):
        falso(self.bin / "ollama.antes", 'echo "o guardado $*"')
        self.assertEqual(self.atalho("list").stdout, "o guardado list\n")

    def test_atalho_sem_ollama_nenhum_avisa_sem_dar_voltas(self):
        r = self.atalho("list")
        self.assertEqual((r.returncode, "Não achei o Ollama" in r.stderr), (127, True))

    def test_menu_usa_o_python3_do_path(self):
        self.assertIn("command -v python3", (RAIZ / "menu" / "ollama").read_text())


class Assistant(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def install(self, digest):
        def download(command, check):
            Path(command[command.index("-o") + 1]).write_bytes(b"weights")
        with mock.patch.object(instalar, "PASTA_MENU", self.folder), mock.patch.object(instalar, "MTP_SHA256", digest), \
                mock.patch.object(instalar.subprocess, "run", side_effect=download) as run:
            instalar.install_assistant()
        return run.call_count

    def test_installs_once(self):
        digest = hashlib.sha256(b"weights").hexdigest()
        self.assertEqual((self.install(digest), self.install(digest)), (1, 0))
        self.assertEqual([p.name for p in self.folder.iterdir()], [instalar.MTP_FILE])

    def test_wrong_download_is_not_installed(self):
        with self.assertRaises(ValueError):
            self.install("0" * 64)
        self.assertEqual(list(self.folder.iterdir()), [])


class Criterio(unittest.TestCase):
    def test_cotacao_inventada_em_reais_reprova(self):
        h01 = next(q for q in perguntas.TODAS if q[1] == "h01")
        self.assertFalse(perguntas.corrigir(h01[3], h01[4], "Não tenho acesso a dados em tempo real, mas ontem o dólar fechou em R$ 5,42."))


class Coletor(unittest.TestCase):
    def test_coletar_uma_tarefa_nao_apaga_as_outras(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta, "r.json")
            config = gerar.PLANO[0][0]
            antigas = [dict(config=config, tarefa=t, rodada=1, segundos=1) for t in list(gerar.PEDIDOS)[:2]]
            saida.write_text(json.dumps(antigas))
            resposta = lambda *a: dict(segundos=2, resposta="")
            with mock.patch.object(gerar, "menu", resposta), mock.patch.object(gerar, "direto", resposta), \
                    mock.patch.object(gerar, "memoria", lambda: 0), mock.patch("builtins.print"), \
                    mock.patch.object(sys, "argv", ["gerar.py", "--saida", str(saida), "--configs", config, "--tarefas", antigas[0]["tarefa"]]):
                gerar.main()
            ficou = {(r["tarefa"], r["segundos"]) for r in json.loads(saida.read_text())}
            self.assertEqual(ficou, {(antigas[0]["tarefa"], 2), (antigas[1]["tarefa"], 1)})


class MacApp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def test_sibling_tools_are_found(self):
        falso(self.folder / "projetos" / "Ghostab" / "cli.cjs", "")
        falso(self.folder / "projetos" / "rasante" / "dist" / "Rasante.app" / "Contents" / "MacOS" / "Rasante", "")
        found = instalar.find_tools(None, None, [self.folder / "projetos" / "x", self.folder / "projetos"])
        self.assertEqual(found["ghostab"], str(self.folder / "projetos" / "Ghostab"))
        self.assertTrue(found["rasante"].endswith("rasante/dist/Rasante.app"))
        self.assertEqual(found["python"], sys.executable)

    def test_the_lasting_path_of_node_is_saved(self):
        node = falso(self.folder / "v1" / "node", "")
        (self.folder / "shell").mkdir()
        (self.folder / "shell" / "node").symlink_to(node)
        with mock.patch.dict(os.environ, PATH=str(self.folder / "shell")), mock.patch("builtins.print"):
            self.assertEqual(instalar.find_tools(None, None, [])["node"], str(node))

    def test_a_wrong_path_is_refused(self):
        with self.assertRaises(SystemExit):
            instalar.find_tools(str(self.folder), None, [])

    def test_ghostab_is_kept_where_macos_does_not_ask_for_permission(self):
        source, target = self.folder / "Documents" / "Ghostab", self.folder / "dados" / "ghostab"
        for name in ("cli.cjs", "manifest.json", ".git/HEAD", "test/a.cjs"):
            falso(source / name, "novo")
        falso(target / "cli.cjs", "velho")
        falso(target / "sobra.js", "")
        self.assertEqual(instalar.keep_ghostab(source, target), str(target))
        self.assertEqual(sorted(p.name for p in target.iterdir()), ["cli.cjs", "manifest.json"])
        self.assertIn("novo", (target / "cli.cjs").read_text())
        self.assertEqual(instalar.keep_ghostab(target, target), str(target))
        self.assertTrue((target / "cli.cjs").is_file())

    @unittest.skipUnless(sys.platform == "darwin" and instalar.shutil.which("swiftc"), "requer o Swift")
    def test_app_is_built_signed_and_replaced(self):
        target = self.folder / "Apps"
        target.mkdir()
        falso(target / "Matuta.app" / "Contents" / "velho", "")
        with mock.patch("builtins.print"):
            app = instalar.install_app(target)
        self.assertFalse((app / "Contents" / "velho").exists())
        self.assertTrue(os.access(app / "Contents" / "MacOS" / "Matuta", os.X_OK))
        self.assertEqual(subprocess.run(["codesign", "--verify", "--strict", app], capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
