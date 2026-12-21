"""Grava em ambiente.json a máquina do teste e a ficha de cada modelo, como o sistema e o Ollama informam.

Uso: python3 ambiente.py
Carrega um modelo de cada vez para ler a janela de contexto em uso, então rode com o Ollama parado.
"""
import json
import subprocess
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:11434"
MODELOS = ["qwen3.5-pt", "qwen3.5-pt-preciso", "qwen3.5-pt-codigo", "qwen3.5:9b", "qwen3.5:9b-q4_K_M", "ornith-1.5:9b"]


def cmd(*args):
    return subprocess.run(args, capture_output=True, text=True).stdout.strip()


def contexto_em_uso(nome):
    """Carrega o modelo, sem gerar nada, e lê a janela de contexto que o Ollama reservou para ele."""
    req = urllib.request.Request(API + "/api/generate", data=json.dumps({"model": nome, "keep_alive": "5s"}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=300).read()
    carregados = json.load(urllib.request.urlopen(API + "/api/ps")).get("models", [])
    atual = max(carregados, key=lambda c: c.get("expires_at", ""), default={})
    return atual.get("context_length")


def ficha(nome, tags):
    req = urllib.request.Request(API + "/api/show", data=json.dumps({"model": nome}).encode(),
                                 headers={"Content-Type": "application/json"})
    s = json.load(urllib.request.urlopen(req))
    t = tags.get(nome) or tags.get(nome + ":latest") or {}
    params = dict(l.split(None, 1) for l in s.get("parameters", "").splitlines() if not l.startswith("stop"))
    d = s.get("details", {})
    return dict(formato=d.get("format"), quantizacao=d.get("quantization_level"), executor=d.get("runner"),
                parametros=d.get("parameter_size"), tamanho_gb=round(t.get("size", 0) / 1e9, 1), id=(t.get("digest") or "")[:12],
                temperatura=float(params["temperature"]) if "temperature" in params else None,
                num_ctx=int(params["num_ctx"]) if "num_ctx" in params else None, contexto_em_uso=contexto_em_uso(nome))


if __name__ == "__main__":
    tags = {m["name"]: m for m in json.load(urllib.request.urlopen(API + "/api/tags"))["models"]}
    dados = dict(
        maquina=dict(chip=cmd("sysctl", "-n", "machdep.cpu.brand_string"), modelo=cmd("sysctl", "-n", "hw.model"),
                     memoria_gb=round(int(cmd("sysctl", "-n", "hw.memsize")) / 2**30), nucleos=int(cmd("sysctl", "-n", "hw.ncpu")),
                     macos=cmd("sw_vers", "-productVersion"),
                     ollama=json.load(urllib.request.urlopen(API + "/api/version"))["version"]),
        modelos={nome: ficha(nome, tags) for nome in MODELOS})
    Path(__file__).with_name("ambiente.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(dados, ensure_ascii=False, indent=1))
