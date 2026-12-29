"""Corrige as respostas da prova de 20 tarefas e grava placar-gemma.json, que as imagens do README leem.

Uso: python3 placar_gemma.py
Executa o código das respostas guardadas. Rode só com arquivos que você conhece.
"""
import json
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from testar import TESTES, rodar

AQUI = Path(__file__).parent
ARQUIVOS = ("prova.json", "prova-gemma.json", "prova-gemma-rust.json", "prova-gemma-mtp.json", "prova-gemma-casos.json", "prova-ornith.json")


def placar(linhas, acertos):
    saida = {}
    for config in dict.fromkeys(x["config"] for x in linhas):
        meus = [(x, ok) for x, ok in zip(linhas, acertos) if x["config"] == config]
        tarefas = {}
        for x, ok in meus:
            tarefas[x["tarefa"]] = tarefas.get(x["tarefa"], 0) + ok
        saida[config] = dict(
            total=len(meus), certas=sum(ok for _, ok in meus),
            py=sum(ok for x, ok in meus if TESTES[x["tarefa"]][0] == "py"),
            js=sum(ok for x, ok in meus if TESTES[x["tarefa"]][0] == "js"),
            tokens=statistics.median(x["tokens"] for x, _ in meus),
            segundos=round(statistics.median(x["segundos"] for x, _ in meus), 1),
            tokens_por_segundo=round(sum(x["tokens"] for x, _ in meus) / sum(x["segundos"] for x, _ in meus), 1),
            tarefas=tarefas)
    return saida


if __name__ == "__main__":
    linhas = [x for a in ARQUIVOS for x in json.loads((AQUI / a).read_text(encoding="utf-8"))]
    with ThreadPoolExecutor(5) as juntos:
        acertos = list(juntos.map(lambda x: rodar(x["tarefa"], x["resposta"])[0], linhas))
    resultado = placar(linhas, acertos)
    (AQUI / "placar-gemma.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for config, v in resultado.items():
        print(f"{config}: {v['certas']} de {v['total']}")
