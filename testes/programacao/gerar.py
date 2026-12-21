"""Coleta as respostas de cada configuração para as tarefas. Não executa o código gerado.

Uso:
  python3 gerar.py                         roda tudo e grava respostas.json
  python3 gerar.py --tarefas t5_agrupar    roda só as tarefas indicadas
  python3 gerar.py --saida outro.json      grava em outro arquivo
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from tarefas import PEDIDOS

RAIZ = Path(__file__).resolve().parents[2]
MENU = RAIZ / "menu" / "codigo.py"
API = "http://127.0.0.1:11434"

# (nome da configuração, como chamar, quantas rodadas)
# O menu usa semente fixa, então uma rodada basta. As chamadas diretas variam, por isso duas.
PLANO = [
    ("menu com revisão", "menu", 1),
    ("menu sem revisão", "menu-sem-revisao", 1),
    ("codigo direto", "qwen3.5-pt-codigo", 2),
    ("pt-preciso", "qwen3.5-pt-preciso", 2),
]


def direto(modelo, pedido):
    corpo = json.dumps({"model": modelo, "stream": False, "think": False, "keep_alive": "2m",
                        "messages": [{"role": "user", "content": pedido}],
                        "options": {"num_predict": 2048}}).encode()
    inicio = time.time()
    req = urllib.request.Request(API + "/api/chat", data=corpo, headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    tps = r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9)
    return dict(resposta=r["message"]["content"], segundos=round(time.time() - inicio, 1),
                tokens=r.get("eval_count"), tps=round(tps, 1))


def menu(pedido, revisar):
    # A revisão vem desligada no menu, então o teste liga ou desliga de forma explícita.
    entrada = f"/revisao {'sim' if revisar else 'não'}\n" + pedido + "\n/sair\n"
    inicio = time.time()
    with tempfile.TemporaryDirectory() as pasta:
        p = subprocess.run([sys.executable, "-IB", str(MENU), "--chat"], input=entrada, text=True,
                           capture_output=True, timeout=900, cwd=pasta)
    m = re.search(r"Qwen › (.*?)\nVocê › ", p.stdout, re.S)
    return dict(resposta=m.group(1) if m else "", segundos=round(time.time() - inicio, 1),
                revisou="Revisando o código" in p.stdout)


def memoria():
    r = json.load(urllib.request.urlopen(API + "/api/ps"))
    return {m["name"]: round(m["size"] / 1e9, 1) for m in r.get("models", [])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tarefas", nargs="*", default=list(PEDIDOS))
    ap.add_argument("--saida", type=Path, default=Path(__file__).with_name("respostas.json"))
    args = ap.parse_args()
    res = []
    for nome, como, rodadas in PLANO:
        for rodada in range(1, rodadas + 1):
            for tid in args.tarefas:
                pedido = PEDIDOS[tid]
                r = menu(pedido, como == "menu") if como.startswith("menu") else direto(como, pedido)
                r.update(config=nome, tarefa=tid, rodada=rodada, memoria_gb=memoria())
                res.append(r)
                print(f"{nome:18} r{rodada} {tid:14} {r['segundos']:>6}s  {r['memoria_gb']}", flush=True)
                args.saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
