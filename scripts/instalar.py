#!/usr/bin/env python3
"""Cria os perfis do Matuta no Ollama e instala os comandos.

Uso:
  python3 scripts/instalar.py               tudo: perfis gerais, perfil de programação e comandos
  python3 scripts/instalar.py --sem-codigo  pula os perfis leve e de programação (economiza 6,6 GB de download)

Precisa do Ollama aberto. Testado no Ollama 0.40.25, no macOS.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
OLLAMA = "/usr/local/bin/ollama" if Path("/usr/local/bin/ollama").exists() else "ollama"
MODELOS = Path(os.environ.get("OLLAMA_MODELS", Path.home() / ".ollama" / "models"))
PASTA_MENU = Path.home() / "Library" / "Application Support" / "QwenPTCodigo"
BIN = Path.home() / ".local" / "bin"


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
    shutil.copyfile(origem, destino)
    destino.chmod(modo)
    print(f"• instalado {destino}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sem-codigo", action="store_true", help="não baixa nem cria os perfis leve e de programação")
    args = ap.parse_args()

    if ollama("list", capture_output=True).returncode:
        sys.exit("Não consegui falar com o Ollama. Abra o app e tente de novo.")

    baixar("qwen3.5:9b")
    criar("qwen3.5-pt", RAIZ / "modelos" / "Modelfile.pt")
    tirar_renderer("qwen3.5-pt")
    if "RENDERER" in ollama("show", "--modelfile", "qwen3.5-pt", capture_output=True).stdout:
        sys.exit("O perfil qwen3.5-pt ainda usa o montador interno. O pensamento sairia em inglês.")
    criar("qwen3.5-pt-preciso", RAIZ / "modelos" / "Modelfile.pt-preciso")
    copiar(RAIZ / "bin" / "ia", BIN / "ia", 0o755)

    if not args.sem_codigo:
        baixar("qwen3.5:9b-q4_K_M")
        criar("qwen3.5-pt-leve", RAIZ / "modelos" / "Modelfile.pt-leve")
        tirar_renderer("qwen3.5-pt-leve")
        criar("qwen3.5-pt-codigo", RAIZ / "menu" / "Modelfile.codigo")  # herda o template do pt-leve
        for perfil in ("qwen3.5-pt-leve", "qwen3.5-pt-codigo"):
            if "RENDERER" in ollama("show", "--modelfile", perfil, capture_output=True).stdout:
                sys.exit(f"O perfil {perfil} ainda usa o montador interno. O pensamento sairia em inglês.")
        copiar(RAIZ / "menu" / "codigo.py", PASTA_MENU / "codigo.py", 0o600)
        copiar(RAIZ / "menu" / "Modelfile.codigo", PASTA_MENU / "Modelfile.codigo", 0o600)
        copiar(RAIZ / "menu" / "ollama", BIN / "ollama", 0o700)

    print("\nPronto. Experimente:  ollama run qwen3.5-pt")
    if str(BIN) not in os.environ.get("PATH", ""):
        print(f"Atenção: {BIN} não está no PATH. Adicione para usar os comandos ia e o menu.")


if __name__ == "__main__":
    main()
