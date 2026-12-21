"""Repete 3 vezes a pergunta da Amazônia em cada perfil e confere quais dos 9 países aparecem.

Uso: python3 repetir.py PERFIL [PERFIL ...]
"""
import json, sys, time, urllib.request
PAISES = ["Brasil","Peru","Colômbia","Venezuela","Equador","Bolívia","Guiana","Suriname","Guiana Francesa"]
for modelo in sys.argv[1:]:
    for i in range(3):
        corpo = json.dumps({"model": modelo, "stream": False, "think": True,
            "messages": [{"role": "user", "content": "Em quais países fica a Floresta Amazônica?"}]}).encode()
        t = time.time()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat",
            data=corpo, headers={"Content-Type": "application/json"}), timeout=600))
        txt = r["message"]["content"]
        faltam = [p for p in PAISES if p not in txt]
        print(f"{modelo:20} rodada {i+1}: {9-len(faltam)}/9 países  ({time.time()-t:4.1f}s)  faltou: {', '.join(faltam) or '-'}", flush=True)
