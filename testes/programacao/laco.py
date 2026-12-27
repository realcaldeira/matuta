"""Mede o menu: a mesma tarefa pedida sem ajuda, com exemplos da pessoa e com casos sugeridos pelo modelo.

Uso: python3 laco.py saida.json --rodadas 4 [--tarefas prova | novas | antigas | n1_romano ...] [--so sem livre com casos]
                              [--modelo qwen3.5-pt-codigo] [--nome "pt-codigo"] [--temperatura 0.2]
                              [--juntos 4] [--porta 11434]
Depois: python3 testar.py saida.json
  sem    só o pedido
  livre  só o pedido, sem a frase final que limita o formato, para medir o tamanho da resposta no uso comum
  com    o pedido e os exemplos da pessoa, com até 3 tentativas
  casos  o modelo sugere os casos, valem os que o gabarito aprova (imita a pessoa que confirma só os certos)
         e o código tem até 3 tentativas para passar neles
Sem --temperatura vale a do próprio modelo. O menu usa 0.2 com o raciocínio desligado, que é o caso daqui.
As penalidades são as do modelo. A primeira tentativa usa a mesma semente em todas as formas.
Com --juntos maior que 1 o tempo de cada resposta sobe, então o arquivo só serve para comparar acerto e tokens.
Atenção: executa o código que o modelo escreveu, sem perguntar.
"""
import argparse
import json
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import tarefas
import tarefas_novas
import tarefas_prova
from exemplos import EXEMPLOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu  # noqa: E402

GRUPOS = dict(antigas=list(tarefas.PEDIDOS), novas=list(tarefas_novas.PEDIDOS), prova=list(tarefas_prova.PEDIDOS))
PEDIDOS = {**tarefas.PEDIDOS, **tarefas_novas.PEDIDOS, **tarefas_prova.PEDIDOS}
GABARITO = {**tarefas.GABARITO, **tarefas_novas.GABARITO, **tarefas_prova.GABARITO}
FORMATO = re.compile(r"\s*(Responda somente o código, sem explicações|Explique em uma frase e mostre o código)\.$")
FORMAS = {"sem": "sem exemplos", "livre": "sem limite de formato", "com": "com exemplos", "casos": "com casos sugeridos"}


def so_os_certos(tid, casos):
    codigo, marca = menu.extrair_codigo(GABARITO[tid])
    ling = menu.descobrir_linguagem(marca, PEDIDOS[tid], "geral")
    return [caso for caso in casos if not menu.executar_exemplos(codigo, caso, ling)]


def medir(nome, forma, tid, rodada, tentativas, opcoes):
    base, textos, tokens, inicio = 1000 * rodada, [], [], time.time()

    def pedir(mensagens, semente, **extra):
        opc = dict(dict(opcoes, num_ctx=8192, num_predict=2048, seed=semente), **extra)
        r = menu.consultar(mensagens, False, opc, 900)
        if menu.MOTOR.ligado and menu.MOTOR.avisado:
            raise SystemExit("O motor Rust falhou: " + menu.MOTOR.avisado)
        tokens.append(r.get("eval_count") or opc["num_predict"])  # interrompida por repetição: o Ollama não conta, vale o limite
        return menu.texto_seguro(r["message"]["content"]), r.get("done_reason") == "length"

    def tentar(mensagens, n):
        resposta, cortada = pedir(mensagens, base + n)
        textos.append(resposta)
        return resposta, cortada
    if forma in ("sem", "livre"):
        pedido = PEDIDOS[tid] if forma == "sem" else FORMATO.sub("", PEDIDOS[tid])
        resposta, _ = pedir([dict(role="user", content=pedido)], base + 1)
        r = dict(resposta=resposta, tentativas=1)
    else:
        exemplos, extra = EXEMPLOS[tid] if forma == "com" else [], {}
        if forma == "casos":
            sugeridos = menu.propor_casos(lambda m: pedir(m, base, **menu.OPCOES_DOS_CASOS), PEDIDOS[tid], exemplos, "geral")
            extra = dict(sugeridos=sugeridos, casos=so_os_certos(tid, sugeridos))
        r = menu.resolver_com_exemplos(tentar, PEDIDOS[tid], exemplos, "geral", tentativas, lambda codigo: True, extra.get("casos", ()))
        r.update(extra, todas=textos)
    return dict(r, config=f"{nome} {FORMAS[forma]}", tarefa=tid, rodada=rodada, tokens=sum(tokens), segundos=round(time.time() - inicio, 1))


def descarregar():
    menu.MOTOR.fechar()
    """Solta o modelo entre as rodadas, porque o cache de prompts do Ollama cresce a cada pedido."""
    corpo = json.dumps(dict(model=menu.MODELO, keep_alive=0)).encode()
    urllib.request.urlopen(urllib.request.Request(menu.OLLAMA + "/api/generate", corpo), timeout=60).read()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", type=Path)
    ap.add_argument("--rodadas", type=int, default=4)
    ap.add_argument("--tentativas", type=int, default=3)
    ap.add_argument("--tarefas", nargs="*", choices=[*GRUPOS, *PEDIDOS], metavar="TAREFA", default=["novas"],
                    help="nomes de tarefas ou grupos inteiros: antigas, novas, prova")
    ap.add_argument("--so", nargs="*", choices=list(FORMAS), default=["sem", "com"])
    ap.add_argument("--modelo", default=menu.MODELO)
    ap.add_argument("--nome", help="nome da configuração no resultado (padrão: o do modelo)")
    ap.add_argument("--temperatura", type=float)
    ap.add_argument("--juntos", type=int, default=1, help="pedidos ao mesmo tempo (o servidor precisa de OLLAMA_NUM_PARALLEL)")
    ap.add_argument("--porta", type=int, default=11434)
    ap.add_argument("--rust", action="store_true", help="usa o motor do /motor rust, um pedido por vez, no lugar do Ollama")
    args = ap.parse_args()
    if args.rust and args.juntos > 1:
        ap.error("o motor Rust atende um pedido por vez")
    menu.MOTOR.ligado = args.rust
    menu.MODELO, menu.OLLAMA = args.modelo, f"http://127.0.0.1:{args.porta}"
    nome, opcoes = args.nome or args.modelo, {} if args.temperatura is None else dict(temperature=args.temperatura)
    escolhidas = [tid for item in args.tarefas for tid in GRUPOS.get(item, [item])]
    res = json.loads(args.saida.read_text(encoding="utf-8")) if args.saida.exists() else []
    feitas, trava = {(r["config"], r["tarefa"], r["rodada"]) for r in res}, threading.Lock()

    def uma(item):
        tid, forma, rodada = item
        r = medir(nome, forma, tid, rodada, args.tentativas, opcoes)
        with trava:
            res.append(r)
            nova = args.saida.with_name(args.saida.name + ".nova")  # troca no fim, para uma falha não apagar o que já foi medido
            nova.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8", errors="replace")
            nova.replace(args.saida)
            print(f"r{rodada} {tid:14} {r['config']:34} {r['segundos']:>6}s {r['tokens']:>5} tokens  {r['tentativas']} tentativa(s)  "
                  f"{'' if 'falhas' not in r else 'passou no que via' if r['falhas'] == [] else 'não passou'}", flush=True)
    for rodada in range(1, args.rodadas + 1):
        faltam = [(tid, forma, rodada) for tid in escolhidas for forma in args.so
                  if (f"{nome} {FORMAS[forma]}", tid, rodada) not in feitas]
        if faltam:
            with ThreadPoolExecutor(args.juntos) as fila:
                list(fila.map(uma, faltam))
            descarregar()


if __name__ == "__main__":
    main()
