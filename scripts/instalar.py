#!/usr/bin/env python3
"""Cria o perfil do Matuta no Ollama e instala os comandos.

Uso:
  python3 scripts/instalar.py

Baixa o qwen3.5:9b-q4_K_M (6,6 GB) se ainda não estiver no Ollama.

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
OLLAMA = "/usr/local/bin/ollama" if Path("/usr/local/bin/ollama").exists() else "ollama"
MODELOS = Path(os.environ.get("OLLAMA_MODELS", Path.home() / ".ollama" / "models"))
PASTA_MENU = Path.home() / "Library" / "Application Support" / "QwenPTCodigo"
BIN = Path.home() / ".local" / "bin"
BASE = "qwen3.5:9b-q4_K_M"
PERFIL = "qwen3.5-pt-codigo"
AUXILIAR = Path.home() / ".cache" / "matuta" / "Qwen3.5-0.8B-Q4_K_M.gguf"


def ollama(*args, **kw):
    return subprocess.run([OLLAMA, *args], text=True, **kw)


def existe(modelo):
    return ollama("show", modelo, capture_output=True).returncode == 0


def baixar(modelo):
    if existe(modelo):
        print(f"• {modelo} já está baixado")
    else:
        print(f"• baixando {modelo}…")
        ollama("pull", modelo, check=True)


def criar(nome, modelfile):
    print(f"• criando {nome}")
    ollama("create", nome, "-f", str(modelfile), check=True, capture_output=True)


def achar_manifesto(nome):
    """Devolve o caminho do manifesto do modelo, no formato novo ou no antigo."""
    nome, _, tag = nome.partition(":")
    tag = tag or "latest"
    for base in ("manifests-v2/ollama.com/library", "manifests/registry.ollama.ai/library"):
        caminho = MODELOS / base / nome / tag
        if caminho.exists():
            return caminho
    raise FileNotFoundError(f"manifesto de {nome}:{tag} não encontrado em {MODELOS}")


def tirar_renderer(nome):
    """Remove o montador de prompt interno do perfil, para o TEMPLATE do Modelfile valer.

    O qwen3.5 vem com "renderer": "qwen3.5" na configuração. Enquanto esse campo existe, o Ollama
    monta o prompt em código e ignora o TEMPLATE, e o Modelfile não tem como desligar isso
    (RENDERER none é recusado). Por isso a configuração é regravada sem o campo. Só o perfil
    derivado muda. O modelo original e os pesos ficam como estão.
    """
    blobs = MODELOS / "blobs"
    link = achar_manifesto(nome)
    manifesto = json.loads(link.read_text())
    config = json.loads((blobs / manifesto["config"]["digest"].replace(":", "-")).read_text())
    if "renderer" not in config:
        return False
    del config["renderer"]

    def gravar(dados):
        bruto = json.dumps(dados).encode()
        digest = hashlib.sha256(bruto).hexdigest()
        (blobs / f"sha256-{digest}").write_bytes(bruto)
        return digest, len(bruto)

    digest, tamanho = gravar(config)
    manifesto["config"]["digest"], manifesto["config"]["size"] = "sha256:" + digest, tamanho
    if link.is_symlink():  # formato novo: o nome aponta para um manifesto guardado como blob
        digest, _ = gravar(manifesto)
        link.unlink()
        link.symlink_to(Path("../../../../blobs") / f"sha256-{digest}")
    else:
        link.write_text(json.dumps(manifesto))
    return True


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
                                (RAIZ / "bin" / "ia", 0o755, '"""ia: conversa com o Qwen3.5 9B local')):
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
    if not AUXILIAR.exists():
        print(f"  Para usar /motor rust, falta o modelo auxiliar em {AUXILIAR}")


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

    if ollama("list", capture_output=True).returncode:
        sys.exit("Não consegui falar com o Ollama. Abra o app e tente de novo.")

    baixar(BASE)
    criar(PERFIL, RAIZ / "menu" / "Modelfile.codigo")
    tirar_renderer(PERFIL)
    if "RENDERER" in ollama("show", "--modelfile", PERFIL, capture_output=True).stdout:
        sys.exit(f"O perfil {PERFIL} ainda usa o montador interno. O pensamento sairia em inglês.")
    copiar(RAIZ / "menu" / "codigo.py", PASTA_MENU / "codigo.py", 0o600)
    copiar(RAIZ / "menu" / "Modelfile.codigo", PASTA_MENU / "Modelfile.codigo", 0o600)
    instalar_motor()
    instalar_atalhos()

    print(f"\nPronto. Experimente:  ollama run {PERFIL}")
    if str(BIN) not in os.environ.get("PATH", ""):
        print(f"Atenção: {BIN} não está no PATH. Adicione para usar o menu e o comando ia.")


if __name__ == "__main__":
    main()
