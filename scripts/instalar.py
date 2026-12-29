#!/usr/bin/env python3
"""Cria o perfil do Matuta no Ollama e instala os comandos.

Uso:
  python3 scripts/instalar.py          tudo
  python3 scripts/instalar.py --app    só o app do Mac, sem mexer no modelo

Baixa o Gemma 4 12B em GGUF Q4_K_M (7,1 GB) do Hugging Face, se ainda não estiver no Ollama.
Durante a criação do modelo o disco precisa de cerca de 15 GB livres. O arquivo baixado é apagado no fim.

Com o Rust e o llama.cpp do Homebrew instalados, compila também o motor do /motor rust.

Precisa do Ollama aberto. Testado no Ollama 0.40.25, no macOS.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "menu"))
from codigo import MODELOS, MTP_FILE, MTP_SHA256, achar_manifesto, tirar_renderer
OLLAMA = "/usr/local/bin/ollama" if Path("/usr/local/bin/ollama").exists() else "ollama"
PASTA_MENU = Path.home() / "Library" / "Application Support" / "MatutaGemma"
BIN = Path.home() / ".local" / "bin"
BASE = "gemma4-gguf:12b-q4_K_M"
PERFIL = "matuta-gemma"
PESOS = "gemma-4-12b-it-Q4_K_M.gguf"
ENDERECO = "https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/resolve/main/" + PESOS
SHA256 = "0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42"


def ollama(*args, **kw):
    return subprocess.run([OLLAMA, *args], text=True, **kw)


def existe(modelo):
    return ollama("show", modelo, capture_output=True).returncode == 0


def assinatura(arquivo):
    conta = hashlib.sha256()
    with open(arquivo, "rb") as f:
        while pedaco := f.read(1 << 22):
            conta.update(pedaco)
    return conta.hexdigest()


def baixar(modelo):
    """Baixa os pesos, confere a assinatura e cria o modelo base no Ollama. Um download parado continua de onde estava."""
    if existe(modelo):
        print(f"• {modelo} já está no Ollama")
        return
    pasta = Path.home() / ".cache" / "matuta"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / PESOS
    if not (arquivo.exists() and assinatura(arquivo) == SHA256):
        print(f"• baixando {PESOS} (7,1 GB)…")
        subprocess.run(["curl", "-fL", "--retry", "4", "-C", "-", "-o", str(arquivo), ENDERECO], check=True)
        if assinatura(arquivo) != SHA256:
            arquivo.unlink()
            sys.exit("O arquivo baixado não confere com o esperado. Ele foi apagado. Rode o instalador de novo.")
    modelfile = pasta / "Modelfile.base"
    modelfile.write_text(f"FROM {arquivo}\n", encoding="utf-8")
    criar(modelo, modelfile)
    arquivo.unlink()
    modelfile.unlink()


def criar(nome, modelfile):
    print(f"• criando {nome}")
    ollama("create", nome, "-f", str(modelfile), check=True, capture_output=True)


def copiar(origem, destino, modo=0o644):
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.unlink(missing_ok=True)  # um atalho seria seguido, e o macOS encerra um executável assinado sobrescrito
    shutil.copyfile(origem, destino)
    destino.chmod(modo)
    print(f"• instalado {destino}")


def nosso(arquivo, marca):
    try:
        with open(arquivo, "rb") as f:
            return marca.encode() in f.read(4096)
    except OSError:
        return False


def instalar_atalhos():
    """Instala `ollama` e `ia`. O que já estava no lugar e não é daqui fica guardado, com .antes no nome."""
    for origem, modo, marca in ((RAIZ / "menu" / "ollama", 0o700, "# Menu local somente para a conversa interativa"),
                                (RAIZ / "bin" / "ia", 0o755, '"""ia: conversa com o')):
        destino = BIN / origem.name
        if (destino.exists() or destino.is_symlink()) and not nosso(destino, marca):
            guardado, n = destino.with_name(destino.name + ".antes"), 1
            while guardado.exists() or guardado.is_symlink():
                n += 1
                guardado = destino.with_name(f"{destino.name}.antes{n}")
            destino.rename(guardado)
            print(f"• o {destino.name} que já existia ficou em {guardado}")
        copiar(origem, destino, modo)


def instalar_motor():
    """Compila o motor Rust. Sem ele o menu funciona do mesmo jeito, só pelo Ollama."""
    llama = Path(os.environ.get("LLAMA_PREFIX", "/opt/homebrew/opt/llama.cpp"))
    if not shutil.which("rustc") or not (llama / "include" / "llama.h").exists():
        print("• motor Rust não instalado: faltam o Rust ou o llama.cpp (brew install rust llama.cpp)")
        return
    with tempfile.TemporaryDirectory() as pasta:
        binario = Path(pasta, "matuta")
        proc = subprocess.run(["bash", RAIZ / "prototipo" / "build.sh", binario], text=True, capture_output=True)
        if proc.returncode:
            print("• motor Rust não instalado: a compilação falhou\n" + proc.stderr[-600:])
            return
        copiar(binario, PASTA_MENU / "matuta", 0o700)
        return True


def find_tools(ghostab, rasante, folders):
    """Onde estão as ferramentas que o app usa. Sem caminho informado, procura ao lado deste projeto."""
    marks = dict(ghostab="cli.cjs", rasante="Contents/MacOS/Rasante")
    places = dict(ghostab=[Path(ghostab)] if ghostab else [f / "Ghostab" for f in folders],
                  rasante=[Path(rasante)] if rasante else [Path("/Applications/Rasante.app"), *(f / "rasante" / "dist" / "Rasante.app" for f in folders)])
    node = shutil.which("node")
    found = dict(python=sys.executable, node=str(Path(node).resolve()) if node else None)
    for name, mark in marks.items():
        place = next((p.expanduser().resolve() for p in places[name] if (p.expanduser() / mark).is_file()), None)
        if place:
            found[name] = str(place)
        elif dict(ghostab=ghostab, rasante=rasante)[name]:
            sys.exit(f"Não achei o {name.capitalize()} em {places[name][0]}.")
        else:
            print(f"• {name.capitalize()} não encontrado: o app abre sem ele. Informe o caminho com --{name}.")
    return found


def install_app(target, resources=()):
    app = target / "Matuta.app"
    with tempfile.TemporaryDirectory(dir=target) as folder:
        contents = Path(folder, "Matuta.app", "Contents")
        (contents / "MacOS").mkdir(parents=True)
        (contents / "Resources").mkdir()
        shutil.copyfile(RAIZ / "mac" / "Info.plist", contents / "Info.plist")
        shutil.copyfile(RAIZ / "mac" / "Matuta.icns", contents / "Resources" / "Matuta.icns")
        for resource in resources:
            shutil.copytree(resource, contents / "Resources" / resource.name, symlinks=True)
        built = subprocess.run(["swiftc", "-O", "-parse-as-library", "-swift-version", "6", "-target", f"{os.uname().machine}-apple-macosx14.0", "-o", contents / "MacOS" / "Matuta",
                                RAIZ / "mac" / "Matuta.swift"], text=True, capture_output=True)
        if built.returncode:
            sys.exit("O app não compilou.\n" + built.stderr[-1500:])
        subprocess.run(["codesign", "--force", "--deep", "--sign", "-", contents.parent], check=True, capture_output=True)
        if app.exists():
            app.rename(Path(folder, "old.app"))
        contents.parent.rename(app)
    print(f"• instalado {app}")
    return app


def keep_ghostab(source, target):
    """macOS asks before an app reads Documents, Desktop or Downloads, so the app uses its own copy."""
    source, target = Path(source), Path(target)
    if source.resolve() != target.resolve():
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(source, target, ignore=shutil.ignore_patterns(".*", "docs", "e2e", "test", "node_modules"))
    return str(target)


def install_chat(ghostab, rasante):
    if not shutil.which("swiftc"):
        print("• app do Mac não instalado: faltam as ferramentas da Apple (xcode-select --install)")
        return
    found = find_tools(ghostab, rasante, RAIZ.parents[:2])
    for name in ("codigo.py", "Modelfile.codigo", "chat.py", "chat_tools.py", "model_setup.py"):
        copiar(RAIZ / "menu" / name, PASTA_MENU / name, 0o600)
    web = RAIZ / "menu" / "web"
    for file in sorted(p for p in web.rglob("*") if p.is_file()):
        copiar(file, PASTA_MENU / "web" / file.relative_to(web), 0o600)
    if found.get("ghostab"):
        found["ghostab"] = keep_ghostab(found["ghostab"], PASTA_MENU / "ghostab")
    (PASTA_MENU / "tools.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
    target = Path("/Applications") if os.access("/Applications", os.W_OK) else Path.home() / "Applications"
    target.mkdir(exist_ok=True)
    install_app(target)
    return True


def install_assistant():
    destination = PASTA_MENU / MTP_FILE
    if destination.is_file() and assinatura(destination) == MTP_SHA256:
        return
    url = ENDERECO.rsplit("/", 1)[0] + "/MTP/" + MTP_FILE
    with tempfile.TemporaryDirectory(dir=PASTA_MENU) as folder:
        path = Path(folder) / MTP_FILE
        subprocess.run(["curl", "-fL", "--retry", "3", "--max-time", "900", "-o", str(path), url], check=True)
        if assinatura(path) != MTP_SHA256:
            raise ValueError("O arquivo do auxiliar MTP não confere com a assinatura esperada.")
        path.chmod(0o600)
        path.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mtp", action="store_true", help="Instala o auxiliar Gemma MTP de 465 MB para o motor Rust.")
    parser.add_argument("--app", action="store_true", help="Instala só o app do Mac, com o modelo que já está no Ollama.")
    parser.add_argument("--ghostab", help="Pasta do Ghostab, se não estiver ao lado deste projeto.")
    parser.add_argument("--rasante", help="Caminho do Rasante.app, se não estiver em Aplicativos nem ao lado deste projeto.")
    args = parser.parse_args()

    if args.app:
        if install_chat(args.ghostab, args.rasante):
            print("\nPronto. Abra o Matuta em Aplicativos, ou aperte Control+Option+M com ele aberto.")
        return

    if ollama("list", capture_output=True).returncode:
        sys.exit("Não consegui falar com o Ollama. Abra o app e tente de novo.")

    baixar(BASE)
    criar(PERFIL, RAIZ / "menu" / "Modelfile.codigo")
    tirar_renderer(PERFIL)
    if "RENDERER" in ollama("show", "--modelfile", PERFIL, capture_output=True).stdout:
        sys.exit(f"O perfil {PERFIL} ainda usa o montador interno. O pensamento sairia em inglês.")
    copiar(RAIZ / "menu" / "codigo.py", PASTA_MENU / "codigo.py", 0o600)
    copiar(RAIZ / "menu" / "Modelfile.codigo", PASTA_MENU / "Modelfile.codigo", 0o600)
    installed = instalar_motor()
    instalar_atalhos()
    install_chat(args.ghostab, args.rasante)
    if args.mtp:
        if not installed:
            sys.exit("O auxiliar MTP requer a compilação do motor Rust.")
        install_assistant()

    print(f"\nPronto. Experimente:  ollama run {PERFIL}")
    if str(BIN) not in os.environ.get("PATH", ""):
        print(f"Atenção: {BIN} não está no PATH. Adicione para usar o menu e o comando ia.")


if __name__ == "__main__":
    main()
