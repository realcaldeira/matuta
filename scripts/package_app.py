#!/usr/bin/env python3
"""Builds the download for this system in dist/. Needs PyInstaller, git and, outside the Mac, Node.js."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD, DIST = ROOT / "build", ROOT / "dist"
GHOSTAB = "https://github.com/realcaldeira/Ghostab.git"
GHOSTAB_COMMIT = "b23e9f6"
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


def build_mac():
    sys.path.insert(0, str(ROOT / "scripts"))
    from instalar import install_app
    with tempfile.TemporaryDirectory() as folder:
        install_app(Path(folder), [BUILD / "server", BUILD / "ghostab"])
        Path(folder, "Applications").symlink_to("/Applications")
        run("hdiutil", "create", "-quiet", "-ov", "-volname", "Matuta", "-srcfolder", folder, "-format", "UDZO", DIST / "Matuta-Mac.dmg")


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
