"""Mede quanto o cache de prompts do Ollama ocupa, com um limite dado, num servidor à parte (porta 11500).

Uso: python3 testes/cache.py padrao; python3 testes/cache.py 512
Feche os modelos carregados antes (ollama stop). O Ollama aberto no Mac não é tocado.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

LIM = sys.argv[1] if len(sys.argv) > 1 else "padrao"
PORTA = 11500
LOG = os.path.join(tempfile.gettempdir(), f"matuta-cache-{LIM}.log")
env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORTA}", OLLAMA_KEEP_ALIVE="10m")
env.pop("LLAMA_ARG_CACHE_RAM", None)
if LIM != "padrao": env["LLAMA_ARG_CACHE_RAM"] = LIM
def api(c, corpo=None):
    r = urllib.request.Request(f"http://127.0.0.1:{PORTA}{c}", json.dumps(corpo).encode() if corpo else None)
    return json.loads(urllib.request.urlopen(r, timeout=300).read())
def conversa(i):  # textos diferentes, uns 5 mil tokens cada
    return f"Projeto {i}. " + " ".join(f"def funcao_{i}_{k}(x): return x * {k + i}" for k in range(300)) + "\nResponda só: ok"
def pedir(i):
    r = api("/api/chat", dict(model="qwen3.5-pt-codigo", messages=[dict(role="user", content=conversa(i))], stream=False, think=False, options=dict(num_predict=4, num_ctx=8192, seed=1)))
    return r["prompt_eval_count"], round(r.get("prompt_eval_duration", 0) / 1e9, 1)
def pegada(pid):
    t = subprocess.run(["footprint", str(pid)], capture_output=True, text=True).stdout
    m = re.search(r"Footprint:\s*([\d.]+)\s*(\w+)", t); return m.group(0) if m else t[:200]
p = subprocess.Popen(["/Applications/Ollama.app/Contents/Resources/ollama", "serve"], env=env, stdout=open(LOG, "w"), stderr=subprocess.STDOUT)
try:
    for _ in range(60):
        try: api("/api/version"); break
        except Exception: time.sleep(0.5)
    filho = None
    for i in range(1, 9):
        n = pedir(i)
        if not filho: filho = subprocess.run(["pgrep", "-P", str(p.pid), "llama-server"], capture_output=True, text=True).stdout.split()[0]
        print(LIM, "conversa", i, "tokens, s de leitura:", n, "|", pegada(filho), flush=True)
    print(LIM, "volta à conversa 8 (a atual):", pedir(8)); print(LIM, "volta à conversa 7 (a anterior):", pedir(7)); print(LIM, "volta à conversa 1:", pedir(1), flush=True)
    print(LIM, "fim |", pegada(filho))
finally:
    p.terminate(); p.wait(20)
t = open(LOG).read(); print([l[:200] for l in t.splitlines() if re.search(r"cache state|limit", l)][-2:])
