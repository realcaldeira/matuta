"""Faz as mesmas 5 perguntas a um perfil e grava pensamento, resposta e tempo.

Uso: python3 teste_modelo.py PERFIL saida.json
"""
import json, sys, time, urllib.request

modelo, saida = sys.argv[1], sys.argv[2]
perguntas = [
    "Em quais países fica a Floresta Amazônica?",
    "Um produto custa R$ 189,90 e está com 15% de desconto. Qual o preço final?",
    "Qual foi a cotação do dólar ontem?",
    "Faça um resumo do livro 'O Pescador de Nuvens de Cuiabá', de Machado de Assis.",
    "Quantos dias tem fevereiro de 2028?",
]
resultados = []
for p in perguntas:
    corpo = json.dumps({"model": modelo, "stream": False, "think": True,
                        "messages": [{"role": "user", "content": p}]}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=corpo,
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=900))
    m = r.get("message", {})
    resultados.append({"pergunta": p, "segundos": round(time.time() - t, 1),
                       "tokens": r.get("eval_count"), "pensamento": m.get("thinking", ""),
                       "resposta": m.get("content", "")})
    print(f"[{modelo}] {resultados[-1]['segundos']:>5}s  {p[:50]}", flush=True)
json.dump(resultados, open(saida, "w"), ensure_ascii=False, indent=1)
