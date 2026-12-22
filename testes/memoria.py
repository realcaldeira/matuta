"""Mede a memória de cada modelo no Ollama, com todos carregados do mesmo jeito.

O Ollama informa o tamanho do modelo carregado em /api/ps, e conta só o que fica na GPU. Quando ele mapeia
o arquivo dos pesos em vez de copiar para a memória, esse número deixa uma parte dos pesos de fora. O mesmo
perfil aparecia ora com 5,7 GB, ora com 4,9 GB. Aqui cada modelo é carregado dos dois jeitos, e o que vale é
o copiado, que conta tudo o que está na GPU. O resto, 0,65 GB nestes modelos, só aparece no registro do
Ollama, nas linhas "CPU ... buffer size".

Uso: python3 memoria.py modelo [modelo ...] [--porta 11434]
Grava memoria.json. Cada modelo usa a janela de contexto que tem no dia a dia.
"""
import argparse
import json
import urllib.request
from pathlib import Path

SAIDA = Path(__file__).with_name("memoria.json")


def chamar(api, rota, corpo=None):
    dados = None if corpo is None else json.dumps(corpo).encode()
    pedido = urllib.request.Request(api + rota, data=dados, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=300) as r:
        return json.load(r)


def soltar(api):
    for m in chamar(api, "/api/ps")["models"]:
        chamar(api, "/api/generate", {"model": m["name"], "keep_alive": 0})


def medir(api, modelo, mapeado):
    soltar(api)
    chamar(api, "/api/generate", {"model": modelo, "prompt": "Diga oi.", "stream": False, "keep_alive": "2m",
                                  "options": {"use_mmap": mapeado, "num_predict": 16}})
    carregado, = chamar(api, "/api/ps")["models"]
    return round(carregado["size"] / 1e9, 2), carregado["context_length"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modelos", nargs="+")
    ap.add_argument("--porta", type=int, default=11434)
    args = ap.parse_args()
    api = f"http://127.0.0.1:{args.porta}"
    resultado = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {}
    for modelo in args.modelos:
        gb, contexto = medir(api, modelo, False)
        resultado[modelo] = {"memoria_gb": gb, "mapeado_gb": medir(api, modelo, True)[0], "contexto": contexto}
        print(modelo, resultado[modelo], flush=True)
        SAIDA.write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    soltar(api)
