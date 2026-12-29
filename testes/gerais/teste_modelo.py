"""Faz as 40 perguntas gerais a um perfil, com o raciocínio ligado, e grava tudo.

Uso: python3 teste_modelo.py PERFIL saida.json [--rodadas 1] [--so c02 h04] [--acrescentar] [--porta 11434]
Cada pergunta tem 15 minutos; a que passar disso fica registrada como sem resposta.
Depois: python3 avaliar.py
"""
import argparse
import json
import time
import urllib.request

from perguntas import TODAS

API = "http://127.0.0.1:11434"
LIMITE = 900  # segundos por pergunta


def perguntar(perfil, pergunta):
    corpo = json.dumps({"model": perfil, "stream": False, "think": True, "keep_alive": "2m",
                        "messages": [{"role": "user", "content": pergunta}]}).encode()
    req = urllib.request.Request(API + "/api/chat", data=corpo, headers={"Content-Type": "application/json"})
    inicio = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=LIMITE))
    m = r.get("message", {})
    # No Matuta com Gemma o raciocínio chega junto da resposta, até a marca <channel|> (ver menu/codigo.py).
    antes, marca, depois = m.get("content", "").partition("<channel|>")
    if marca and not m.get("thinking"):
        m = dict(thinking=antes.rstrip(), content=depois.lstrip())
    # Perfis com os mesmos pesos dividem um processo, e o Ollama o lista com o nome de quem carregou
    # primeiro. Por isso a memória é a do modelo usado por último, não a do nome pedido.
    carregados = json.load(urllib.request.urlopen(API + "/api/ps")).get("models", [])
    atual = max(carregados, key=lambda c: c.get("expires_at", ""), default=None)
    return {"segundos": round(time.time() - inicio, 1), "tokens": r.get("eval_count"),
            "tps": round(r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1),
            "memoria_gb": round(atual["size"] / 1e9, 1) if atual else None,
            "cortada": r.get("done_reason") == "length",
            "pensamento": m.get("thinking", ""), "resposta": m.get("content", "")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("perfil")
    ap.add_argument("saida")
    ap.add_argument("--rodadas", type=int, default=1)
    ap.add_argument("--so", nargs="*", help="roda só as perguntas com estes ids")
    ap.add_argument("--acrescentar", action="store_true", help="mantém o que já está no arquivo de saída")
    ap.add_argument("--porta", type=int, default=11434)
    args = ap.parse_args()
    API = f"http://127.0.0.1:{args.porta}"
    resultados = json.load(open(args.saida, encoding="utf-8")) if args.acrescentar else []
    for rodada in range(1, args.rodadas + 1):
        for cat, qid, texto, *_ in TODAS:
            if args.so and qid not in args.so:
                continue
            inicio = time.time()
            try:
                r = perguntar(args.perfil, texto)
            except OSError as e:  # segue para a próxima pergunta e deixa o erro registrado
                r = {"segundos": round(time.time() - inicio, 1), "pensamento": "", "resposta": "", "erro": str(e)}
            resultados.append({"perfil": args.perfil, "rodada": rodada, "id": qid, "categoria": cat, "pergunta": texto, **r})
            print(f"[{args.perfil}] r{rodada} {qid} {r['segundos']:>6}s  {texto[:50]}", flush=True)
            json.dump(resultados, open(args.saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
