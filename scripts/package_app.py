#!/usr/bin/env python3
"""Builds the download for this system in dist/. Needs PyInstaller, git and, outside the Mac, Node.js."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD, DIST = ROOT / "build", ROOT / "dist"
GHOSTAB = "https://github.com/realcaldeira/Ghostab.git"
GHOSTAB_COMMIT = "b23e9f6"
NODE = "node-v26.15.1-darwin-arm64"
NODE_SHA256 = "6c0bb15defe2f5ce840456c1fbb47a9e53a5783ae6a6da0014b73bb81f0d2d20"
LEFT_OUT = ("docs", "e2e", "test", ".git", ".github", ".gitignore")


def run(*command, **options):
    subprocess.run([str(part) for part in command], check=True, **options)


def build_server():
    menu = ROOT / "menu"
    with tempfile.TemporaryDirectory() as folder:
        run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--name", "matuta-server", "--python-option", "X utf8_mode=1",
            "--paths", menu, "--add-data", f"{menu / 'web'}{os.pathsep}web", "--add-data", f"{menu / 'Modelfile.codigo'}{os.pathsep}.",
            "--distpath", Path(folder, "out"), "--workpath", Path(folder, "work"), "--specpath", folder, menu / "chat.py")
        shutil.rmtree(BUILD / "server", ignore_errors=True)
        shutil.copytree(Path(folder, "out", "matuta-server"), BUILD / "server", symlinks=True)


def fetch_ghostab():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        run("git", "clone", "--quiet", GHOSTAB, folder)
        run("git", "-C", folder, "checkout", "--quiet", GHOSTAB_COMMIT)
        shutil.rmtree(BUILD / "ghostab", ignore_errors=True)
        shutil.copytree(folder, BUILD / "ghostab", ignore=lambda place, names: [n for n in names if n in LEFT_OUT and Path(place) == Path(folder)])


def fetch_node():
    """Outside the Mac, Electron already brings Node.js."""
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder, "node.tar.xz")
        run("curl", "-fsSL", "--retry", "3", "-o", archive, f"https://nodejs.org/dist/{NODE.split('-')[1]}/{NODE}.tar.xz")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != NODE_SHA256:
            sys.exit("O Node.js baixado não confere com a assinatura esperada.")
        shutil.rmtree(BUILD / "node", ignore_errors=True)
        (BUILD / "node").mkdir()
        with tarfile.open(archive) as content:
            for name in ("bin/node", "LICENSE"):
                with open(BUILD / "node" / Path(name).name, "wb") as target:
                    shutil.copyfileobj(content.extractfile(f"{NODE}/{name}"), target)
        (BUILD / "node" / "node").chmod(0o755)


def build_mac():
    fetch_node()
    sys.path.insert(0, str(ROOT / "scripts"))
    from instalar import install_app
    with tempfile.TemporaryDirectory() as folder:
        install_app(Path(folder), [BUILD / "server", BUILD / "ghostab", BUILD / "node"])
        Path(folder, "Applications").symlink_to("/Applications")
        run("hdiutil", "create", "-quiet", "-ov", "-volname", "Matuta", "-srcfolder", folder, "-format", "ULMO", DIST / "Matuta-Mac.dmg")


def build_desktop():
    npm, npx = shutil.which("npm"), shutil.which("npx")
    if not npm or not npx:
        sys.exit("Instale o Node.js para montar o app.")
    run(npm, "ci", "--no-audit", "--no-fund", cwd=ROOT / "desktop")
    run(npx, "--no-install", "electron-builder", "--publish", "never", cwd=ROOT / "desktop")


def main():
    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    build_server()
    fetch_ghostab()
    build_mac() if sys.platform == "darwin" else build_desktop()
    print(json.dumps(sorted(p.name for p in DIST.glob("Matuta-*"))))


if __name__ == "__main__":
    main()
