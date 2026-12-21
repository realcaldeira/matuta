"""Mede o laço de exemplos do menu: a mesma tarefa pedida sem exemplos e com exemplos.

Uso: python3 laco.py saida.json --rodadas 4 [--tarefas n1_romano ...] [--so com|sem]
                              [--modelo qwen3.5-pt-codigo] [--nome "pt-codigo"]
Depois: python3 testar.py saida.json
As duas formas usam o mesmo perfil, os mesmos parâmetros e a mesma semente na primeira tentativa.
Atenção: executa o código que o modelo escreveu, sem perguntar.
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

import tarefas
import tarefas_novas
import tarefas_prova
from exemplos import EXEMPLOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu  # noqa: E402

PEDIDOS = {**tarefas.PEDIDOS, **tarefas_novas.PEDIDOS, **tarefas_prova.PEDIDOS}


def pedir(mensagens, semente):
    return menu.solicitar(mensagens, False, dict(temperature=0.6, num_ctx=8192, num_predict=2048, seed=semente))


def medir(nome, forma, tid, rodada, tentativas):
    base, textos, inicio = 1000 * rodada, [], time.time()
    if forma == "sem":
        resposta, _ = pedir([dict(role="user", content=PEDIDOS[tid])], base + 1)
        r = dict(resposta=resposta, tentativas=1)
    else:
        def tentar(mensagens, n):
            resposta, cortada = pedir(mensagens, base + n)
            textos.append(resposta)
            return resposta, cortada
        r = menu.resolver_com_exemplos(tentar, PEDIDOS[tid], EXEMPLOS[tid], "geral", tentativas, lambda codigo: True)
        r.update(todas=textos)
    return dict(r, config=nome + " " + forma + " exemplos", tarefa=tid, rodada=rodada, segundos=round(time.time() - inicio, 1))


def descarregar():
    """Solta o modelo entre as rodadas, porque o cache de prompts do Ollama cresce a cada pedido."""
    corpo = json.dumps(dict(model=menu.MODELO, keep_alive=0)).encode()
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", corpo), timeout=60).read()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", type=Path)
    ap.add_argument("--rodadas", type=int, default=4)
    ap.add_argument("--tentativas", type=int, default=3)
    ap.add_argument("--tarefas", nargs="*", default=list(tarefas_novas.PEDIDOS))
    ap.add_argument("--so", choices=["com", "sem"])
    ap.add_argument("--modelo", default=menu.MODELO)
    ap.add_argument("--nome", help="nome da configuração no resultado (padrão: o do modelo)")
    args = ap.parse_args()
    menu.MODELO = args.modelo
    nome = args.nome or args.modelo
    res = json.loads(args.saida.read_text(encoding="utf-8")) if args.saida.exists() else []
    feitas = {(r["config"], r["tarefa"], r["rodada"]) for r in res}
    for rodada in range(1, args.rodadas + 1):
        for tid in args.tarefas:
            for forma in [args.so] if args.so else ["sem", "com"]:
                if (f"{nome} {forma} exemplos", tid, rodada) in feitas:
                    continue
                r = medir(nome, forma, tid, rodada, args.tentativas)
                res.append(r)
                args.saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"r{rodada} {tid:14} {r['config']:28} {r['segundos']:>6}s  {r['tentativas']} tentativa(s)  "
                      f"{'' if forma == 'sem' else 'passou nos exemplos' if r['falhas'] == [] else 'não passou'}", flush=True)
        descarregar()


if __name__ == "__main__":
    main()
