"""Mede os tokens por segundo do perfil com e sem a aceleração por repetição, num servidor à parte (porta 11501).

Uso: python3 testes/velocidade.py [saida.json] [--modos normal ngram-simple] [--modelo qwen3.5-pt-codigo]
O motor do Ollama sabe propor de uma vez um trecho que já apareceu na conversa e só conferir se é o que o modelo
escreveria. O texto sai igual, mais depressa quando há repetição. São dois usos, com pedidos de verdade do menu:
  do zero    escrever uma função nova
  corrigir   o menu devolve o erro e o modelo reescreve o código com a correção
Feche os modelos carregados antes (ollama stop). O Ollama aberto no Mac não é tocado.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI / "programacao"), str(AQUI.parent / "menu")]
import codigo as menu  # noqa: E402
import tarefas_novas  # noqa: E402
from exemplos import EXEMPLOS  # noqa: E402

PORTA = 11501
OLLAMA = "/Applications/Ollama.app/Contents/Resources/ollama"
DO_ZERO = ["n3_faixas", "n7_mesclar"]


def primeiras_erradas():
    """Uma resposta gravada por tarefa que falhou nos exemplos, para o menu montar o pedido de correção.

    As muito longas ficam de fora: bateram no limite, e nesse caso o menu recomeça em vez de corrigir.
    """
    achadas = {}
    for r in json.loads((AQUI / "programacao" / "laco-novas.json").read_text(encoding="utf-8")):
        if len(r.get("todas") or []) > 1 and 300 < len(r["todas"][0]) < 4500:
            achadas.setdefault(r["tarefa"], r["todas"][0])
    return achadas


def medir(modo, modelo, erradas):
    amb = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORTA}", OLLAMA_KEEP_ALIVE="2m", LLAMA_ARG_CACHE_RAM="512")
    for nome in ("LLAMA_ARG_SPEC_TYPE", "LLAMA_ARG_SPEC_DRAFT_N_MAX"):
        amb.pop(nome, None)
    if modo != "normal":
        amb.update(LLAMA_ARG_SPEC_TYPE=modo, LLAMA_ARG_SPEC_DRAFT_N_MAX="64")
    menu.MODELO, menu.OLLAMA = modelo, f"http://127.0.0.1:{PORTA}"
    medidas, atual = [], {}

    def pedir(mensagens, n):
        if n == 1:
            return atual["errada"], False
        r = menu.consultar(mensagens, False, dict(num_ctx=8192, num_predict=1500, seed=n))
        medidas.append(dict(uso=atual["uso"], tarefa=atual["tarefa"], tokens=r["eval_count"],
                            segundos=r["eval_duration"] / 1e9, texto=r["message"]["content"]))
        return r["message"]["content"], False
    with open(os.path.join(tempfile.gettempdir(), f"matuta-velocidade-{modo}.log"), "w") as log:
        servidor = subprocess.Popen([OLLAMA, "serve"], env=amb, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(menu.OLLAMA + "/api/version", timeout=5).read()
                    break
                except OSError:
                    time.sleep(0.5)
            menu.consultar([dict(role="user", content="oi")], False, dict(num_ctx=8192, num_predict=4))
            for tid in DO_ZERO:
                atual.update(uso="do zero", tarefa=tid)
                pedir([dict(role="user", content=tarefas_novas.PEDIDOS[tid])], 2)
            for tid, errada in erradas.items():
                atual.update(uso="corrigir", tarefa=tid, errada=errada)
                menu.resolver_com_exemplos(pedir, tarefas_novas.PEDIDOS[tid], EXEMPLOS[tid], "geral", 2, lambda codigo: True)
        finally:
            servidor.terminate()
            servidor.wait(20)
    return medidas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", nargs="?", type=Path)
    ap.add_argument("--modos", nargs="+", default=["normal", "ngram-simple"])
    ap.add_argument("--modelo", default=menu.MODELO)
    args = ap.parse_args()
    erradas, res = primeiras_erradas(), {}
    for modo in args.modos:
        res[modo] = medir(modo, args.modelo, erradas)
        for uso in ("do zero", "corrigir"):
            m = [x for x in res[modo] if x["uso"] == uso]
            iguais = sum(x["texto"] == y["texto"] for x, y in zip(res[modo], res[args.modos[0]]) if x["uso"] == uso)
            print(f"{modo:14} {uso:9} {sum(x['tokens'] for x in m) / sum(x['segundos'] for x in m):6.1f} tokens/s em {len(m)} respostas"
                  f"  (texto igual ao modo {args.modos[0]} em {iguais})", flush=True)
        if args.saida:
            args.saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
