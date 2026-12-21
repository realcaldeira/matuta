"""Roda as tarefas em um perfil com o raciocínio ligado e grava resposta, raciocínio e tempo.

Uso: python3 pensar.py PERFIL saida.json [nome da configuração] [tarefa ...]
Depois: python3 testar.py saida.json
Sem tarefas indicadas, usa as cinco primeiras (cada uma leva de 2 a 4 minutos).
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

from tarefas import PEDIDOS

perfil, saida = sys.argv[1], Path(sys.argv[2])
nome = sys.argv[3] if len(sys.argv) > 3 else perfil
tarefas = sys.argv[4:] or list(PEDIDOS)[:5]
res = []
for tid in tarefas:
    pedido = PEDIDOS[tid]
    corpo = json.dumps({"model": perfil, "stream": False, "think": True, "keep_alive": "2m",
                        "messages": [{"role": "user", "content": pedido}],
                        "options": {"num_predict": 6144}}).encode()
    inicio = time.time()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=corpo, headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=900))
    m = r["message"]
    res.append(dict(config=nome, tarefa=tid, rodada=1, resposta=m.get("content", ""), raciocinio=m.get("thinking", ""),
                    segundos=round(time.time() - inicio, 1), tokens=r.get("eval_count"), cortada=r.get("done_reason") == "length"))
    print(f"{nome:28} {tid:14} {res[-1]['segundos']:>6}s  {res[-1]['tokens']} tokens", flush=True)
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
