#!/usr/bin/env python3
"""Builds the download for this system in dist/. Needs PyInstaller, git and, outside the Mac, Node.js and Rust."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD, DIST = ROOT / "build", ROOT / "dist"
GHOSTAB = "https://github.com/realcaldeira/Ghostab.git"
GHOSTAB_COMMIT = "4387993"
RUNTIME = "https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64"
RUNTIME_SHA256 = "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d"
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
        run("hdiutil", "create", "-quiet", "-ov", "-volname", "Matuta", "-srcfolder", folder, "-format", "ULMO", DIST / "Matuta-Mac.dmg")


def build_desktop():
    npm, npx = shutil.which("npm"), shutil.which("npx")
    if not npm or not npx or not shutil.which("cargo"):
        sys.exit("Instale o Node.js e o Rust para montar o app.")
    kind = "nsis" if sys.platform == "win32" else "deb"
    run(npm, "ci", "--no-audit", "--no-fund", cwd=ROOT / "desktop")
    run(npx, "--no-install", "tauri", "build", "--ci", "--bundles", kind, cwd=ROOT / "desktop", env={**os.environ, "CARGO_TARGET_DIR": str(BUILD / "window")})
    made = max((BUILD / "window" / "release" / "bundle" / kind).glob("*.exe" if kind == "nsis" else "*.deb"), key=lambda file: file.stat().st_mtime)
    if kind == "nsis":
        shutil.copy(made, DIST / "Matuta-Windows.exe")
    else:
        shutil.copy(made, DIST / "Matuta-Linux.deb")
        build_appimage(made)


def build_appimage(package):
    """One file for any Linux. It uses the WebKitGTK of the system, which is what keeps it small."""
    with urllib.request.urlopen(RUNTIME, timeout=60) as answer:
        runtime = answer.read()
    if hashlib.sha256(runtime).hexdigest() != RUNTIME_SHA256:
        sys.exit("O arquivo de partida do AppImage não é o esperado.")
    with tempfile.TemporaryDirectory() as folder:
        inside, image = Path(folder, "Matuta"), Path(folder, "image")
        run("dpkg-deb", "-x", package, inside)
        shutil.copy(ROOT / "desktop" / "AppRun", inside / "AppRun")
        shutil.copy(inside / "usr" / "share" / "applications" / "Matuta.desktop", inside / "Matuta.desktop")
        shutil.copy(ROOT / "desktop" / "icon.png", inside / "matuta.png")
        run("mksquashfs", inside, image, "-root-owned", "-noappend", "-quiet", "-no-progress", "-comp", "zstd")
        target = DIST / "Matuta-Linux.AppImage"
        target.write_bytes(runtime + image.read_bytes())
        target.chmod(0o755)


def main():
    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    build_server()
    fetch_ghostab()
    build_mac() if sys.platform == "darwin" else build_desktop()
    print(json.dumps(sorted(p.name for p in DIST.glob("Matuta-*"))))


if __name__ == "__main__":
    main()
