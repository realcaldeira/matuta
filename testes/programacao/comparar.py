"""Compara as formas da prova de 20 tarefas e imprime as tabelas que estão em docs/estudo.md.

Uso: python3 comparar.py prova.json [prova-omnicoder.json] [prova-ornith.json] [--placar placar-prova.json]
Com --placar, grava também os acertos e os tokens de cada forma, que docs/graficos.py usa no quadro dos três modelos.

As respostas à mesma tarefa se parecem, então a unidade da conta é a tarefa, e não a resposta. Para cada par de formas:
  diferença  a média, entre as tarefas, da diferença de acerto. Nos tokens é a razão entre os tamanhos (média geométrica)
  intervalo  de 95%, sorteando as tarefas de novo, com reposição, 200 mil vezes
  p          teste de permutação: se as duas formas fossem iguais, o sinal da diferença em cada tarefa seria um cara ou
             coroa. O p é a parte das combinações de sinais que dá uma diferença pelo menos tão grande quanto a medida
"""
import argparse
import json
import math
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QWEN, ANTES, DEPOIS, OMNI, ORNITH = "Qwen original", "Matuta antes", "Matuta depois", "Matuta sobre o OmniCoder", "Ornith"
SO, LIVRE, CASOS, OMNI_CASOS = " sem exemplos", " sem limite de formato", DEPOIS + " com casos sugeridos", OMNI + " com casos sugeridos"
JUNTAS, OMNI_JUNTAS = (DEPOIS + SO, CASOS), (OMNI + SO, OMNI_CASOS)  # os dois jeitos de pedir com o formato limitado
NOMES = {QWEN + SO: "Qwen, só com o pedido", ANTES + SO: "Matuta antes, só com o pedido",
         DEPOIS + SO: "Matuta depois, só com o pedido", CASOS: "Matuta depois, com `/casos sim`",
         QWEN + LIVRE: "Qwen, pedido comum", ANTES + LIVRE: "Matuta antes, pedido comum", DEPOIS + LIVRE: "Matuta depois, pedido comum",
         OMNI + SO: "OmniCoder, só com o pedido", OMNI_CASOS: "OmniCoder, com `/casos sim`", OMNI + LIVRE: "OmniCoder, pedido comum",
         ORNITH + SO: "Ornith, só com o pedido", ORNITH + LIVRE: "Ornith, pedido comum",
         JUNTAS: "Matuta depois, sem e com `/casos`", OMNI_JUNTAS: "OmniCoder, sem e com `/casos`"}
# (o que se compara, forma, contra qual). As três primeiras foram escolhidas antes de a prova rodar.
ESCOLHIDAS = [("acerto", CASOS, ANTES + SO), ("acerto", DEPOIS + SO, ANTES + SO), ("tokens", DEPOIS + LIVRE, ANTES + LIVRE)]
OUTRAS = [("acerto", CASOS, QWEN + SO), ("acerto", DEPOIS + SO, QWEN + SO), ("acerto", ANTES + SO, QWEN + SO), ("acerto", CASOS, DEPOIS + SO),
          ("tokens", DEPOIS + SO, ANTES + SO), ("tokens", DEPOIS + LIVRE, QWEN + LIVRE)]
# A troca do modelo de base. A primeira decide, e foi escolhida antes de o OmniCoder rodar.
BASE = [("acerto", OMNI_JUNTAS, JUNTAS)]
BASE_OUTRAS = [("acerto", OMNI + SO, DEPOIS + SO), ("acerto", OMNI_CASOS, CASOS), ("tokens", OMNI + SO, DEPOIS + SO), ("tokens", OMNI + LIVRE, DEPOIS + LIVRE)]
# O Ornith, um modelo de fora do projeto. As duas primeiras foram escolhidas antes de ele rodar.
FORA = [("acerto", DEPOIS + SO, ORNITH + SO), ("acerto", CASOS, ORNITH + SO)]
FORA_OUTRAS = [("acerto", ORNITH + SO, QWEN + SO), ("tokens", DEPOIS + SO, ORNITH + SO), ("tokens", DEPOIS + LIVRE, ORNITH + LIVRE)]


def inteiro(x):
    """Arredonda com o meio para cima, como a página de resultados."""
    return math.floor(x + 0.5)


def pontos(diferenca):
    """A diferença de acerto em pontos percentuais, com sinal. Zero vai sem sinal."""
    n = int(math.copysign(inteiro(abs(100 * diferenca)), diferenca))
    return f"{n:+d}" if n else "0"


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


def intervalo(diferencas, vezes=200_000):
    """As pontas do intervalo de 95% da média, sorteando as tarefas de novo com reposição."""
    sorteio = random.Random(1)
    medias = sorted(st.fmean(sorteio.choices(diferencas, k=len(diferencas))) for _ in range(vezes))
    return medias[int(vezes * 0.025)], medias[int(vezes * 0.975) - 1]


def formas_de(forma):
    return (forma,) if isinstance(forma, str) else forma


def por_tarefa(linhas, forma, campo):
    """A média de cada tarefa. Com várias formas juntas, cada uma pesa o mesmo."""
    medias = []
    for uma in formas_de(forma):
        grupos = defaultdict(list)
        for x in linhas:
            if x["config"] == uma:
                grupos[x["tarefa"]].append(x[campo])
        medias.append({t: st.fmean(v) for t, v in grupos.items()})
    if any(set(m) != set(medias[0]) for m in medias):
        raise ValueError(f"{forma} não têm as mesmas tarefas")
    return {t: st.fmean(m[t] for m in medias) for t in medias[0]}


def incompletas(linhas):
    """As tarefas com menos respostas do que as outras da mesma forma: a coleta não terminou."""
    contas = defaultdict(Counter)
    for x in linhas:
        contas[x["config"]][x["tarefa"]] += 1
    faltam = {forma: sorted(t for t, n in c.items() if n < max(c.values())) for forma, c in contas.items()}
    return {forma: ts for forma, ts in faltam.items() if ts}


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


def placar(linhas, linguagens):
    """{forma: [certas, total] ao todo e em cada linguagem, e o tamanho típico e o médio das respostas}, na ordem de NOMES."""
    saida = {}
    for forma in NOMES:
        r = [x for x in linhas if x["config"] == forma]  # as formas juntas não têm linha própria
        if r:
            conta = {ling: [x["passou"] for x in r if ling in ("", linguagens[x["tarefa"]])] for ling in ("", "py", "js")}
            todas, python, javascript = ([sum(v), len(v)] for v in conta.values())
            tokens = [x["tokens"] for x in r]
            saida[forma] = dict(todas=todas, python=python, javascript=javascript,
                                tokens_mediana=inteiro(st.median(tokens)), tokens_media=inteiro(st.fmean(tokens)))
    return saida


def comparacao(linhas, tipo, forma, base):
    d = (diferencas if tipo == "acerto" else razoes)(linhas, forma, base)
    media, (a, b), p = st.fmean(d), intervalo(d), permutacao(d)
    if tipo == "acerto":
        valor, faixa = f"{pontos(media)} pontos", f"{pontos(a)} a {pontos(b)}"
    else:
        valor, faixa = f"{100 * math.exp(media):.0f}% do tamanho", f"{100 * math.exp(a):.0f}% a {100 * math.exp(b):.0f}%"
    favor, contra = sum(x > 0 for x in d), sum(x < 0 for x in d)
    if tipo == "tokens":
        favor, contra = contra, favor  # escrever menos é o que se quer
    p = "menor que 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")
    return f"| {tipo} | {NOMES[forma]} | {NOMES[base]} | {valor} | {faixa} | {p} | {favor} a favor, {contra} contra |"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("respostas", type=Path, nargs="+")
    ap.add_argument("--placar", type=Path)
    args = ap.parse_args()
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from testar import TESTES, rodar
    linhas = [x for arquivo in args.respostas for x in json.loads(arquivo.read_text(encoding="utf-8"))]
    with ThreadPoolExecutor(5) as ex:
        vereditos = list(ex.map(lambda x: rodar(x["tarefa"], x["resposta"])[0], linhas))
        primeiras = list(ex.map(lambda x: rodar(x["tarefa"], x["todas"][0])[0] if x.get("todas") else None, linhas))
    linhas = [dict(x, passou=ok, passou_primeira=pri) for x, ok, pri in zip(linhas, vereditos, primeiras)]

    print("| Forma | Certas | Python | JavaScript | Tokens, mediana | Tokens, média |\n|---|---|---|---|---|---|")
    resumo = placar(linhas, {tarefa: ling for tarefa, (ling, *_) in TESTES.items()})
    for forma, x in resumo.items():
        (certas, total), *linguas = x["todas"], x["python"], x["javascript"]
        print(f"| {NOMES[forma]} | {certas} de {total} ({100 * certas / total:.0f}%)" + "".join(f" | {a} de {b}" for a, b in linguas)
              + f" | {x['tokens_mediana']} | {x['tokens_media']} |")
    if args.placar:
        args.placar.write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    presentes = {x["config"] for x in linhas}
    for titulo, lista in (("Escolhidas antes da prova", ESCOLHIDAS), ("As outras, só como pista", OUTRAS),
                          ("Troca do modelo de base: a que decide", BASE), ("Troca do modelo de base: as outras, só como pista", BASE_OUTRAS),
                          ("Contra o Ornith: as escolhidas antes de ele rodar", FORA), ("Contra o Ornith: as outras, só como pista", FORA_OUTRAS)):
        lista = [x for x in lista if {*formas_de(x[1]), *formas_de(x[2])} <= presentes]
        if not lista:
            continue
        print(f"\n{titulo}:\n\n| Medida | Forma | Contra | Diferença | Intervalo de 95% | p | Tarefas |\n|---|---|---|---|---|---|---|")
        for tipo, forma, base in lista:
            print(comparacao(linhas, tipo, forma, base))
    for forma in (CASOS, OMNI_CASOS):
        r = [x for x in linhas if x["config"] == forma]
        if not r:
            continue
        sugeridos, certos = sum(len(x["sugeridos"]) for x in r), sum(len(x["casos"]) for x in r)
        erradas = [x for x in r if not x["passou"]]
        print(f"\n{NOMES[forma]}\nCasos sugeridos: {certos} certos de {sugeridos}. Pedidos sem nenhum caso certo: {sum(not x['casos'] for x in r)}."
              f"\nCertas de primeira: {sum(x['passou_primeira'] for x in r)}. No fim: {sum(x['passou'] for x in r)}."
              f" O laço consertou {sum(x['passou'] and not x['passou_primeira'] for x in r)}"
              f" e estragou {sum(x['passou_primeira'] and not x['passou'] for x in r)}."
              f"\nErradas que passaram em todos os casos confirmados: {sum(bool(x['casos']) and x['falhas'] == [] for x in erradas)} de {len(erradas)}."
              f"\nTentativas: {dict(sorted(Counter(x['tentativas'] for x in r).items()))}")
    for forma, tarefas in incompletas(linhas).items():
        print(f"\nAtenção: faltam rodadas em {forma}: {', '.join(tarefas)}.")
    for forma, n in Counter(x["config"] for x in linhas if not x["resposta"].strip()).items():
        print(f"\nAtenção: {n} respostas vazias em {forma}. Os tokens delas são o limite, e não uma medida.")


if __name__ == "__main__":
    main()
