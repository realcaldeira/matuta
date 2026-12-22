"""Compara as formas da prova de 20 tarefas e imprime as tabelas que estão no README.

Uso: python3 comparar.py prova.json

As respostas à mesma tarefa se parecem, então a unidade da conta é a tarefa, e não a resposta. Para cada par de formas:
  diferença  a média, entre as tarefas, da diferença de acerto. Nos tokens é a razão entre os tamanhos (média geométrica)
  intervalo  de 95%, sorteando as tarefas de novo, com reposição, 10 mil vezes
  p          teste de permutação: se as duas formas fossem iguais, o sinal da diferença em cada tarefa seria um cara ou
             coroa. O p é a parte das combinações de sinais que dá uma diferença pelo menos tão grande quanto a medida
"""
import json
import math
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QWEN, ANTES, DEPOIS = "Qwen original", "Matuta antes", "Matuta depois"
SO, LIVRE, CASOS = " sem exemplos", " sem limite de formato", DEPOIS + " com casos sugeridos"
NOMES = {QWEN + SO: "Qwen, só com o pedido", ANTES + SO: "Matuta antes, só com o pedido",
         DEPOIS + SO: "Matuta depois, só com o pedido", CASOS: "Matuta depois, com `/casos sim`",
         QWEN + LIVRE: "Qwen, pedido comum", ANTES + LIVRE: "Matuta antes, pedido comum", DEPOIS + LIVRE: "Matuta depois, pedido comum"}
# (o que se compara, forma, contra qual). As três primeiras foram escolhidas antes de a prova rodar.
ESCOLHIDAS = [("acerto", CASOS, ANTES + SO), ("acerto", DEPOIS + SO, ANTES + SO), ("tokens", DEPOIS + LIVRE, ANTES + LIVRE)]
OUTRAS = [("acerto", CASOS, QWEN + SO), ("acerto", DEPOIS + SO, QWEN + SO), ("acerto", ANTES + SO, QWEN + SO), ("acerto", CASOS, DEPOIS + SO),
          ("tokens", DEPOIS + SO, ANTES + SO), ("tokens", DEPOIS + LIVRE, QWEN + LIVRE)]


def permutacao(diferencas, limite=20):
    """O p do teste de permutação, dos dois lados. Exato até `limite` tarefas, e com 100 mil sorteios acima disso."""
    medida = abs(sum(diferencas)) - 1e-9  # a folga evita que o arredondamento separe somas iguais
    if len(diferencas) <= limite:
        somas = [0.0]
        for d in diferencas:
            somas = [s + d for s in somas] + [s - d for s in somas]
    else:
        sorteio = random.Random(1)
        somas = [sum(d if sorteio.random() < 0.5 else -d for d in diferencas) for _ in range(100_000)]
    return sum(abs(s) >= medida for s in somas) / len(somas)


def intervalo(diferencas, vezes=10_000):
    """As pontas do intervalo de 95% da média, sorteando as tarefas de novo com reposição."""
    sorteio = random.Random(1)
    medias = sorted(st.fmean(sorteio.choices(diferencas, k=len(diferencas))) for _ in range(vezes))
    return medias[int(vezes * 0.025)], medias[int(vezes * 0.975) - 1]


def por_tarefa(linhas, forma, campo):
    grupos = defaultdict(list)
    for x in linhas:
        if x["config"] == forma:
            grupos[x["tarefa"]].append(x[campo])
    return {t: st.fmean(v) for t, v in grupos.items()}


def pares(linhas, forma, base, campo):
    a, b = por_tarefa(linhas, forma, campo), por_tarefa(linhas, base, campo)
    if set(a) != set(b) or not a:
        raise ValueError(f"{forma} e {base} não têm as mesmas tarefas")
    return [(a[t], b[t]) for t in sorted(a)]


def diferencas(linhas, forma, base):
    """Diferença de acerto em cada tarefa, de -1 a 1."""
    return [a - b for a, b in pares(linhas, forma, base, "passou")]


def razoes(linhas, forma, base):
    """Logaritmo da razão de tokens em cada tarefa. Zero quer dizer o mesmo tamanho."""
    return [math.log(a / b) for a, b in pares(linhas, forma, base, "tokens")]


def comparacao(linhas, tipo, forma, base):
    d = (diferencas if tipo == "acerto" else razoes)(linhas, forma, base)
    media, (a, b), p = st.fmean(d), intervalo(d), permutacao(d)
    if tipo == "acerto":
        valor, faixa = f"{100 * media:+.0f} pontos", f"{100 * a:+.0f} a {100 * b:+.0f}"
    else:
        valor, faixa = f"{100 * math.exp(media):.0f}% do tamanho", f"{100 * math.exp(a):.0f}% a {100 * math.exp(b):.0f}%"
    favor, contra = sum(x > 0 for x in d), sum(x < 0 for x in d)
    if tipo == "tokens":
        favor, contra = contra, favor  # escrever menos é o que se quer
    p = "menor que 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")
    return f"| {tipo} | {NOMES[forma]} | {NOMES[base]} | {valor} | {faixa} | {p} | {favor} a favor, {contra} contra |"


def main():
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from testar import TESTES, rodar
    linhas = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    with ThreadPoolExecutor(5) as ex:
        vereditos = list(ex.map(lambda x: rodar(x["tarefa"], x["resposta"])[0], linhas))
        primeiras = list(ex.map(lambda x: rodar(x["tarefa"], x["todas"][0])[0] if x.get("todas") else None, linhas))
    linhas = [dict(x, passou=ok, passou_primeira=pri) for x, ok, pri in zip(linhas, vereditos, primeiras)]

    print("| Forma | Certas | Python | JavaScript | Tokens, pedido típico | Tokens, média |\n|---|---|---|---|---|---|")
    for forma, nome in NOMES.items():
        r = [x for x in linhas if x["config"] == forma]
        if not r:
            continue
        conta = {ling: [x["passou"] for x in r if TESTES[x["tarefa"]][0] == ling] for ling in ("py", "js")}
        print(f"| {nome} | {sum(x['passou'] for x in r)} de {len(r)} ({100 * st.fmean(x['passou'] for x in r):.0f}%)"
              + "".join(f" | {sum(v)} de {len(v)}" for v in conta.values())
              + f" | {st.median(x['tokens'] for x in r):.0f} | {st.fmean(x['tokens'] for x in r):.0f} |")
    presentes = {x["config"] for x in linhas}
    for titulo, lista in (("Escolhidas antes da prova", ESCOLHIDAS), ("As outras, só como pista", OUTRAS)):
        print(f"\n{titulo}:\n\n| Medida | Forma | Contra | Diferença | Intervalo de 95% | p | Tarefas |\n|---|---|---|---|---|---|---|")
        for tipo, forma, base in lista:
            if {forma, base} <= presentes:
                print(comparacao(linhas, tipo, forma, base))
    r = [x for x in linhas if x["config"] == CASOS]
    if r:
        sugeridos, certos = sum(len(x["sugeridos"]) for x in r), sum(len(x["casos"]) for x in r)
        erradas = [x for x in r if not x["passou"]]
        print(f"\nCasos sugeridos: {certos} certos de {sugeridos}. Pedidos sem nenhum caso certo: {sum(not x['casos'] for x in r)}."
              f"\nCertas de primeira: {sum(x['passou_primeira'] for x in r)}. No fim: {sum(x['passou'] for x in r)}."
              f" O laço consertou {sum(x['passou'] and not x['passou_primeira'] for x in r)}"
              f" e estragou {sum(x['passou_primeira'] and not x['passou'] for x in r)}."
              f"\nErradas que passaram em todos os casos confirmados: {sum(bool(x['casos']) and x['falhas'] == [] for x in erradas)} de {len(erradas)}."
              f"\nTentativas: {dict(sorted(Counter(x['tentativas'] for x in r).items()))}")
    for forma, n in Counter(x["config"] for x in linhas if not x["resposta"].strip()).items():
        print(f"\nAtenção: {n} respostas vazias em {forma}. Os tokens delas são o limite, e não uma medida.")


if __name__ == "__main__":
    main()
