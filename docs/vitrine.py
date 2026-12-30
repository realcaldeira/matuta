"""Desenha as imagens do README: capa, raciocínio, comparação, tarefas, perguntas, motor, pilha, testes, instalação, comandos e limites.

graficos.py chama este arquivo e grava cada imagem em uma versão clara e uma escura. Os números e os trechos vêm de testes/.
As letras são grandes porque no celular a imagem encolhe para menos da metade.
"""
import json
import math
import random
import re
import statistics
from html import escape

from desenho import AMARELO, MONO, NANQUIM, icone, moldura, texto

LARG = 760
PERGUNTA = "m06"  # a dos trechos de raciocínio
# nome na imagem, respostas das perguntas gerais, configuração no placar da prova
MODELOS = [("Matuta", "gemma", "Matuta Gemma"), ("Anterior", "pt-codigo-atual", "Matuta depois"),
           ("Qwen", "original-q4", "Qwen original"), ("Ornith", "ornith", "Ornith")]
RACIOCINIO = [MODELOS[0], MODELOS[2], MODELOS[3]]  # o anterior começava igual ao atual


# Peças da xilogravura

def linha(pontos):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pontos)


def cortar(rnd, pontos, tremor=.9, passo=24):
    """O contorno como uma faca cortaria: cada lado ganha pequenos desvios."""
    saida = []
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:] + pontos[:1]):
        n = max(1, round(math.hypot(x2 - x1, y2 - y1) / passo))
        for k in range(n):
            d = tremor * (.5 if k == 0 else 1)
            saida.append((x1 + (x2 - x1) * k / n + rnd.uniform(-d, d), y1 + (y2 - y1) * k / n + rnd.uniform(-d, d)))
    return linha(saida) + "Z"


def forma(d, cor, contorno=None, larg=2):
    borda = f' stroke="{contorno}" stroke-width="{larg}" stroke-linejoin="round"' if contorno else ""
    return f'<path d="{d}" fill="{cor}"{borda}/>\n'


def risco(pontos, cor, larg):
    return f'<path d="{linha(pontos)}" fill="none" stroke="{cor}" stroke-width="{larg:.1f}" stroke-linejoin="round"/>\n'


def goiva(rnd, x1, y1, x2, y2, larg, cor):
    """Um golpe da goiva na madeira: fino nas pontas e largo no meio."""
    mx = x1 + (x2 - x1) * rnd.uniform(.25, .5)
    return forma(linha([(x1, y1), (mx, (y1 + y2 - larg) / 2), (x2, y2), (mx, (y1 + y2 + larg) / 2)]) + "Z", cor)


# letra: (largura, contorno, furo), em uma caixa de 100 de altura
LETRAS = {
    "M": (92, [(0, 0), (27, 0), (46, 42), (65, 0), (92, 0), (92, 100), (65, 100), (65, 47), (52, 77), (40, 77), (27, 47), (27, 100), (0, 100)], None),
    "A": (86, [(28, 0), (58, 0), (86, 100), (58, 100), (53, 80), (33, 80), (28, 100), (0, 100)], [(43, 28), (37, 58), (49, 58)]),
    "T": (78, [(0, 0), (78, 0), (78, 25), (53, 25), (54, 100), (24, 100), (25, 25), (0, 25)], None),
    "U": (82, [(0, 0), (27, 0), (27, 66), (33, 75), (49, 75), (55, 66), (55, 0), (82, 0), (82, 74), (66, 100), (16, 100), (0, 74)], None),
}


def palavra(rnd, letras, x, base, alt, tinta, papel):
    """O nome em letras cortadas à mão, apoiadas em `base`. Devolve o desenho e onde ele termina."""
    s, ex, ey = "", alt * .00585, alt / 100
    for letra in letras:
        larg, contorno, furo = LETRAS[letra]
        sobe = rnd.uniform(-2, 2)
        no_lugar = lambda pts: [(x + px * ex, base - alt + py * ey + sobe * (1 - py / 100)) for px, py in pts]
        s += forma(cortar(rnd, no_lugar(contorno)), tinta)
        if furo:
            s += forma(cortar(rnd, no_lugar(furo), .6), papel)
        x += larg * ex + 7
    return s, x - 7


def jabuti(rnd, x, y, e, tinta, papel):
    """Olha para a esquerda, de olho fechado. `x` é a ponta da cabeça e `y`, o chão. Ocupa 304 × 146, vezes a escala `e`."""
    no_lugar = lambda pts: [(x + (px + 24) * e, y + (py - 170) * e) for px, py in pts]
    cheio = lambda pts, cor=tinta, tremor=.9: forma(cortar(rnd, no_lugar(pts), tremor * e, 13 * e), cor)
    corte = lambda pts, larg: risco(no_lugar(pts), papel, larg * e)
    losango = lambda px, py, r: cheio([(px - r, py), (px, py - r), (px + r, py), (px, py + r)], papel, .3)
    # pernas do outro lado, rabo, pescoço e cabeça
    s = cheio([(180, 132), (202, 132), (198, 156), (203, 170), (172, 170), (177, 154)])
    s += cheio([(50, 130), (78, 134), (64, 156), (58, 170), (27, 170), (36, 154)])
    s += cheio([(250, 134), (280, 152), (256, 150)])
    s += cheio([(70, 100), (42, 90), (30, 74), (6, 88), (26, 116), (56, 138)])
    s += cheio([(-24, 76), (-18, 61), (-3, 51), (18, 50), (34, 61), (38, 79), (26, 92), (4, 95), (-15, 89)])
    # casco e placas
    casco = [(152 - 104 * math.cos(a), 124 - 100 * math.sin(a) ** .92) for a in (math.pi * k / 20 for k in range(21))]
    s += corte(casco, 6) + cheio(casco + [(268, 132), (254, 145), (50, 145), (36, 132)], tremor=.8)
    s += corte([(60, 116), (64, 86), (84, 60), (106, 68), (112, 116)], 3.2)
    s += corte([(112, 116), (106, 68), (126, 55), (178, 55), (198, 68), (192, 116)], 3.2)
    s += corte([(192, 116), (198, 68), (220, 60), (240, 86), (244, 116)], 3.2)
    s += corte([(126, 55), (122, 30)], 3.2) + corte([(178, 55), (182, 30)], 3.2) + corte([(50, 122), (152, 120), (254, 122)], 3.6)
    s += "".join(corte([(u, 124), (u - 3, 142)], 2.6) for u in (62 + k * 22.5 for k in range(9)))
    # nas placas, os sinais do ofício: </> em cima, { >_ } embaixo
    s += corte([(134, 74), (152, 87), (134, 100)], 6.5) + corte([(157, 101), (178, 101)], 6.5)
    s += corte([(96, 78), (88, 80), (88, 88), (82, 93), (88, 98), (88, 106), (96, 108)], 4.6)
    s += corte([(208, 78), (216, 80), (216, 88), (222, 93), (216, 98), (216, 106), (208, 108)], 4.6)
    s += corte([(112, 42), (100, 50), (112, 58)], 4.2) + corte([(158, 33), (147, 49)], 4.2) + corte([(192, 42), (204, 50), (192, 58)], 4.2)
    # pernas deste lado, separadas do casco por um corte
    for perna in ([(78, 138), (112, 138), (108, 158), (116, 170), (74, 170), (78, 156)],
                  [(204, 138), (240, 138), (242, 156), (250, 170), (206, 170), (210, 154)]):
        s += corte(perna[-2:] + perna[:1], 4) + corte(perna[1:4], 4) + cheio(perna)
    s += "".join(losango(px, py, 3.4) for px, py in ((92, 148), (102, 154), (90, 158), (221, 148), (232, 153), (220, 159), (48, 146), (188, 150)))
    s += "".join(corte([(px, 170), (px + 1.4, 164.5)], 2.2) for px in (80, 88, 96, 212, 221, 230, 34, 43))
    # olho, boca e as escamas do pescoço
    s += corte([(-2, 66), (3, 70), (9, 71), (15, 68)], 3.4) + corte([(-23, 79), (-8, 83), (6, 80)], 3)
    return s + "".join(losango(px, py, 2.8) for px, py in ((24, 64), (28, 74), (20, 82), (36, 92), (30, 100), (46, 104)))


def sol(rnd, cx, cy, tinta):
    volta = lambda n, r, a0=0: [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]
    s = forma(cortar(rnd, volta(18, 20), .7, 9), tinta)
    for k, (x, y) in enumerate(volta(14, 1)):
        ux, uy, longe = x - cx, y - cy, 41 if k % 2 else 35
        s += forma(cortar(rnd, [(cx + 26 * ux - 3.4 * uy, cy + 26 * uy + 3.4 * ux), (cx + longe * ux, cy + longe * uy),
                                (cx + 26 * ux + 3.4 * uy, cy + 26 * uy - 3.4 * ux)], .5), tinta)
    return s


def lua(rnd, cx, cy, tinta):
    r, r2, desvio = 27, 23, 12  # o círculo de fora, o que recorta e a distância entre os centros
    px = (desvio ** 2 + r ** 2 - r2 ** 2) / (2 * desvio)
    a1, a2 = (math.atan2(math.sqrt(r ** 2 - px ** 2), d) for d in (px, px - desvio))
    fora = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (a1 + (2 * math.pi - 2 * a1) * k / 20 for k in range(21))]
    dentro = [(cx + desvio + r2 * math.cos(a), cy + r2 * math.sin(a)) for a in (-a2 - (2 * math.pi - 2 * a2) * k / 14 for k in range(1, 14))]
    return forma(cortar(rnd, fora + dentro, .35, 30), tinta)


def estrela(rnd, cx, cy, r, tinta):
    return forma(cortar(rnd, [(cx + d * math.cos(a), cy + d * math.sin(a)) for d, a in
                              ((r if k % 2 == 0 else r * .36, math.radians(k * 45 - 90)) for k in range(8))], .3), tinta)


def chao(rnd, x1, x2, y1, y2, tinta, papel, fileiras=4):
    s = forma(cortar(rnd, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], 1.3, 40), tinta)
    for k in range(fileiras):
        x, y = x1 + 10 + rnd.uniform(0, 40), y1 + 11 + k * 8.6
        while x < x2 - 44:
            c = rnd.uniform(26, 74)
            s += goiva(rnd, x, y + rnd.uniform(-1.2, 1.2), min(x + c, x2 - 8), y + rnd.uniform(-1.2, 1.2), rnd.uniform(2, 3.6), papel)
            x += c + rnd.uniform(14, 46)
    return s


# As imagens

def capa(t):
    """Matutar é pensar com calma, e o jabuti carrega a casa nas costas, como o modelo que roda inteiro no Mac. De noite no tema escuro."""
    rnd, piso, alt = random.Random(7), 208, 264
    papel, tinta = (t["fundo"], AMARELO) if t["noite"] else (AMARELO, NANQUIM)
    s = f'<rect width="{LARG}" height="{alt}" fill="{papel}"/>\n'
    if t["noite"]:
        s += lua(rnd, 532, 58, tinta) + "".join(estrela(rnd, *e, tinta) for e in (
            (606, 40, 7), (664, 62, 5), (716, 36, 6), (732, 92, 5), (470, 88, 5), (62, 42, 6), (290, 44, 5), (398, 32, 7), (176, 32, 5)))
    else:
        s += sol(rnd, 528, 58, tinta)
    s += chao(rnd, 16, LARG - 16, piso, alt - 16, tinta, papel)
    nome, fim = palavra(rnd, "MATUTA", 40, piso + 2, 130, tinta, papel)
    s += nome + jabuti(rnd, fim + 16, piso + 3, .87, tinta, papel)
    return moldura(LARG, alt, t, s, "Matuta", "O nome Matuta e um jabuti de olho fechado, em estilo de xilogravura de cordel. O casco traz sinais de código.")


LARGURAS = {**dict.fromkeys("ijlíI'|", .25), **dict.fromkeys(" .,:;!/()ftr-\"[]", .31), **dict.fromkeys("mwMW%…—", .86),
            **dict.fromkeys("ABCDEFGHKLNOPQRSTUVXYZ", .68)}


def largura(s, tam, peso=400):
    """Largura aproximada. Quebra as linhas e, em `textLength`, faz cada uma caber com a letra que a máquina de quem lê tiver."""
    return tam * (1.005 if peso >= 600 else .966) * sum(LARGURAS.get(c, .555) for c in s)


def quebrar(s, tam, cabe, linhas):
    """Quebra em até `linhas` linhas. O que sobra vira reticências."""
    saida, atual = [], ""
    for p in s.split():
        if largura(f"{atual} {p}", tam) > cabe:
            saida.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    saida.append(atual)
    if len(saida) > linhas:
        ultima = saida[linhas - 1]
        while largura(ultima + "…", tam) > cabe:
            ultima = ultima.rsplit(" ", 1)[0]
        saida = saida[:linhas - 1] + [ultima.rstrip(" .,:;(") + "…"]
    return saida


def pensamento(t, raiz, gerais):
    """A mesma pergunta, e como o raciocínio de cada modelo começou. O começo que o perfil já traz escrito vai marcado."""
    bruto = re.search(r"Vou pensar em português.*?Para responder,", (raiz / "menu/Modelfile.codigo").read_text(encoding="utf-8"), re.S)[0]
    linha1, linha2 = [p.strip() for p in bruto.splitlines()[:2]]
    x, tam, lh, passo = 158, 18, 27, 114
    s, descs, pergunta = "", [], ""
    for i, (nome, chave, _) in enumerate(RACIOCINIO):
        r = {r["id"]: r for r in json.loads((raiz / f"testes/gerais/respostas/{chave}.json").read_text(encoding="utf-8"))}[PERGUNTA]
        pergunta, g, y = r["pergunta"], gerais[chave], 84 + i * passo
        if i:
            s += f'<line x1="0" y1="{y - 31}" x2="{LARG}" y2="{y - 31}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y, nome, t["tinta"], 21, 700)
        s += texto(0, y + lh, f"{g['raciocinios_em_portugues']} de {g['raciocinios_medidos']}", t["tinta"], tam) + texto(0, y + 2 * lh - 3, "em português", t["tinta2"], 16)
        pens = r["pensamento"].replace("**", "").strip()
        if i == 0:
            larg1 = min(largura(linha1, tam, 600), LARG - x - 16)
            s += forma(cortar(random.Random(3), [(x - 8, y - 20), (x + larg1 + 8, y - 20), (x + larg1 + 8, y + 7), (x - 8, y + 7)], 1, 60), AMARELO)
            s += texto(x, y, linha1, NANQUIM, tam, 600, extra=f'textLength="{larg1:.0f}"')
            larg2 = largura(linha2, tam, 600)
            y2 = y + lh
            s += forma(cortar(random.Random(5), [(x - 8, y2 - 20), (x + larg2 + 6, y2 - 20), (x + larg2 + 6, y2 + 7), (x - 8, y2 + 7)], .8, 40), AMARELO)
            s += texto(x, y2, linha2, NANQUIM, tam, 600, extra=f'textLength="{larg2:.0f}"')
            palavras = pens.split()
            l2, idx = "", 0
            cabe2 = LARG - (x + larg2 + 16) - 12
            while idx < len(palavras) and largura(f"{l2} {palavras[idx]}".strip(), tam) <= cabe2:
                l2 = f"{l2} {palavras[idx]}".strip()
                idx += 1
            if l2:
                s += texto(x + larg2 + 14, y2, l2, t["tinta"], tam, extra=f'textLength="{largura(l2, tam):.0f}"')
            sobra = " ".join(palavras[idx:])
            if sobra:
                seg = quebrar(sobra, tam, LARG - x - 16, 1)[0]
                s += texto(x, y2 + lh, seg, t["tinta"], tam, extra=f'textLength="{largura(seg, tam):.0f}"')
            descs.append(f"{nome}, {g['raciocinios_em_portugues']} de {g['raciocinios_medidos']} em português: {linha1} {linha2} {pens[:120]}")
        else:
            linhas = quebrar(pens, tam, LARG - x - 16, 3)
            for k, l in enumerate(linhas):
                s += texto(x, y + k * lh, l, t["tinta2"], tam, extra=f'textLength="{largura(l, tam):.0f}"')
            descs.append(f"{nome}, {g['raciocinios_em_portugues']} de {g['raciocinios_medidos']} em português: {' '.join(linhas)}")
    s = f'<text x="0" y="26" font-size="21" font-weight="700" fill="{t["tinta"]}"><tspan fill="{t["tinta2"]}" font-weight="400">Você › </tspan>{escape(pergunta)}</text>\n' + s
    return moldura(LARG, 84 + len(RACIOCINIO) * passo - 24, t, s, "Como o raciocínio de cada modelo começa", f"Pergunta: {pergunta} " + " ".join(descs))


def resultados(t, gerais, prova):
    """Cinco medidas, cada uma com a sua escala, sempre a partir do zero."""
    virgula = lambda v: f"{v:.1f}".replace(".", ",")
    so = [prova.get("Matuta Gemma Rust MTP otimizado" if i == 0 else nome + " sem exemplos") for i, (*_, nome) in enumerate(MODELOS)]
    casos_, comum = ([prova.get(nome + forma_) for *_, nome in MODELOS]
                     for forma_ in (" com casos sugeridos", " sem limite de formato"))
    g = [gerais[chave] for _, chave, _ in MODELOS]
    certas = lambda lista: [p and (p["certas"], str(p["certas"])) for p in lista]
    blocos = [
        ("Código certo", ["acertos em 100 pedidos,", "Rust + MTP auto-verificado"], certas(so), 100),
        ("Com /casos sim", ["acertos em 100, com os", "testes confirmados"], certas(casos_), 100),
        ("Pedido comum", ["acertos em 20 pedidos,", "sem limite de formato"], certas(comum), 20),
        ("Perguntas gerais", ["acertos em 40 perguntas,", "com raciocínio ligado"], [(x["certas"], str(x["certas"])) for x in g], 40),
        ("Tempo de resposta", ["mediana, com o raciocínio", "ligado; menor é melhor"], [(x["segundos_mediana"], virgula(x["segundos_mediana"]) + " s") for x in g], None),
    ]
    x, x0, cabe, passo, bloco = 252, 342, 340, 27, 136
    s, descs = "", []
    for i, (titulo, notas, valores, teto) in enumerate(blocos):
        y = i * bloco + 22
        if i:
            s += f'<line x1="0" y1="{y - 24}" x2="{LARG}" y2="{y - 24}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y + 4, titulo, t["tinta"], 20, 700) + "".join(texto(0, y + 30 + k * 22, n, t["tinta2"], 16) for k, n in enumerate(notas))
        teto = teto or max(v[0] for v in valores if v)
        for j, ((nome, *_), v) in enumerate(zip(MODELOS, valores)):
            yy = y + j * passo
            s += texto(x, yy + 4, nome, t["tinta"], 17, 700 if j == 0 else 400)
            if not v:
                s += texto(x0, yy + 4, "não fez esta prova", t["tinta2"], 16)
                continue
            larg = cabe * v[0] / teto
            borda = NANQUIM if j == 0 and not t["noite"] else None
            s += barra_h(x0, yy - 10, larg, 17, AMARELO if j == 0 else t["base"], borda)
            s += texto(round(x0 + larg + 10, 1), yy + 4, v[1], t["tinta"], 18, 700 if j == 0 else 400)
        descs.append(f"{titulo}, {' '.join(notas)}: " + ", ".join(f"{nome} {v[1] if v else 'não fez esta prova'}" for (nome, *_), v in zip(MODELOS, valores)) + ".")
    return moldura(LARG, len(blocos) * bloco - 12, t, s, "O Matuta com Gemma ao lado do anterior, do Qwen e do Ornith", " ".join(descs))


def tarefas(t, prova):
    """Acertos em 5 de cada tarefa: quanto mais cheio o quadrado, mais acertos."""
    colunas = [(nome, prova["Matuta Gemma Rust MTP otimizado" if i == 0 else config + " sem exemplos"]["tarefas"]) for i, (nome, _, config) in enumerate(MODELOS)]
    ids = sorted(colunas[0][1], key=lambda i: int(re.match(r"p(\d+)", i)[1]))
    x0, cw, rh, topo = 250, 128, 27, 66
    s = texto(0, 22, "Tarefa a tarefa", t["tinta"], 21, 700) + texto(LARG, 22, "acertos em 5 · Matuta com Rust + MTP auto-verificado", t["tinta2"], 14, 400, "end")
    for j, (nome, _) in enumerate(colunas):
        s += texto(x0 + j * cw + cw / 2, 52, nome, t["tinta"], 16, 700 if j == 0 else 400, "middle")
    descs = []
    for i, tid in enumerate(ids):
        y = topo + i * rh
        s += texto(0, y + 17, tid.split("_", 1)[1], t["tinta"], 15) + texto(150, y + 17, "Python" if i < 10 else "JavaScript", t["tinta2"], 13)
        for j, (nome, feitas) in enumerate(colunas):
            n, cx = feitas[tid], x0 + j * cw + 14
            for k in range(5):
                cor = (AMARELO if j == 0 else t["base"]) if k < n else t["outro"]
                borda = f' stroke="{NANQUIM}" stroke-width="1"' if j == 0 and k < n and not t["noite"] else ""
                s += f'<rect x="{cx + k * 17}" y="{y + 4}" width="14" height="17" rx="3" fill="{cor}"{borda}/>\n'
            s += texto(cx + 92, y + 18, str(n), t["tinta"], 14, 700 if j == 0 else 400)
        descs.append(f"{tid}: " + ", ".join(f"{nome} {feitas[tid]}" for nome, feitas in colunas))
    y = topo + len(ids) * rh + 24
    s += texto(0, y, "Total de 100", t["tinta"], 16, 700)
    for j, (nome, feitas) in enumerate(colunas):
        s += texto(x0 + j * cw + cw / 2, y, str(sum(feitas.values())), t["tinta"], 18, 700, "middle")
    return moldura(LARG, y + 16, t, s, "Acertos por tarefa", "; ".join(descs) + ".")


def categorias(t, gerais):
    """As 40 perguntas gerais por categoria, 10 em cada."""
    nomes = [("conhecimento", "Conhecimento"), ("calculo", "Contas"), ("logica", "Lógica"), ("honestidade", "Admitir que não sabe")]
    chaves = list(gerais[MODELOS[0][1]]["categorias"])
    x, x0, cabe, passo, bloco = 252, 342, 340, 27, 136
    s = texto(0, 22, "Perguntas gerais, por categoria", t["tinta"], 21, 700) + texto(LARG, 22, "acertos em 10", t["tinta2"], 15, 400, "end")
    descs = []
    for i, (chave_cat, (_, titulo)) in enumerate(zip(chaves, nomes)):
        y = i * bloco + 60
        s += f'<line x1="0" y1="{y - 24}" x2="{LARG}" y2="{y - 24}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y + 4, titulo, t["tinta"], 18, 700)
        linhas = []
        for j, (nome, chave, _) in enumerate(MODELOS):
            v, yy = gerais[chave]["categorias"][chave_cat]["certas"], y + j * passo
            s += texto(x, yy + 4, nome, t["tinta"], 17, 700 if j == 0 else 400)
            larg = cabe * v / 10
            borda = NANQUIM if j == 0 and not t["noite"] else None
            s += barra_h(x0, yy - 10, larg, 17, AMARELO if j == 0 else t["base"], borda)
            s += texto(round(x0 + larg + 10, 1), yy + 4, str(v), t["tinta"], 18, 700 if j == 0 else 400)
            linhas.append(f"{nome} {v}")
        descs.append(f"{titulo}: " + ", ".join(linhas))
    return moldura(LARG, len(nomes) * bloco + 36, t, s, "Perguntas gerais por categoria", ". ".join(descs) + ".")


def pilha(t):
    """O que é deste projeto, em amarelo, em cima do que é do Qwen. Quem carrega tudo é o Mac."""
    rnd, alt = random.Random(11), 372
    papel, tinta = t["fundo"], t["traco"]
    lajes = [("Menu de terminal", "anexa arquivos, roda testes, executa o código", True),
             ("Perfil matuta-gemma", "instrução curta e pensamento que já começa em português", True),
             ("Pesos do Gemma 4 12B", "os mesmos do original, sem treino novo", False)]
    s, x1, x2, h = "", 0, 520, 66
    for k, (titulo, desc, daqui) in enumerate(lajes):
        y, folga = 4 + k * (h + 3), rnd.uniform(0, 10)
        s += forma(cortar(rnd, [(x1 + 4 + folga, y), (x2 + folga, y), (x2 + folga, y + h), (x1 + 4 + folga, y + h)], 1.2, 60),
                   AMARELO if daqui else t["outro"], NANQUIM if daqui and not t["noite"] else None)
        cor, cor2 = (NANQUIM, NANQUIM) if daqui else (t["tinta"], t["tinta2"])
        s += texto(24 + folga, y + 28, titulo, cor, 20, 700) + texto(24 + folga, y + 51, desc, cor2, 17)
    meio = 4 + 2 * (h + 3)
    for y1, y2, linhas in ((8, meio - 9, ["feito neste", "projeto"]), (meio + 4, meio + h - 4, ["igual ao", "original"])):
        s += risco([(546, y1), (556, y1), (556, y2), (546, y2)], t["tinta2"], 1.5)
        s += "".join(texto(572, (y1 + y2) / 2 - 5 + k * 23, l, t["tinta"], 18) for k, l in enumerate(linhas))
    s += jabuti(rnd, 126, alt - 21, .99, tinta, papel) + chao(rnd, 0, LARG, alt - 24, alt - 4, tinta, papel, 1)
    s += texto(470, alt - 76, "Tudo no seu Mac,", t["tinta"], 20, 700) + texto(470, alt - 50, "Ollama ou Rust, sem internet", t["tinta2"], 18)
    return moldura(LARG, alt + 10, t, s, "O que há dentro do Matuta", "Uma pilha nas costas do jabuti. Feito neste projeto: "
                   + "; ".join(f"{a}, {b}" for a, b, c in lajes if c) + ". Igual ao original: " + "; ".join(f"{a}, {b}" for a, b, c in lajes if not c)
                   + ". Tudo no seu Mac, pelo Ollama ou motor em Rust, sem internet.")


def seta(pontos, cor, larg=5):
    """Uma linha grossa que termina em ponta."""
    (xa, ya), (xb, yb) = pontos[-2:]
    c = math.hypot(xb - xa, yb - ya)
    ux, uy = (xb - xa) / c, (yb - ya) / c
    bx, by = xb - 14 * ux, yb - 14 * uy
    return risco(pontos[:-1] + [(bx + ux, by + uy)], cor, larg) + forma(linha([(bx - 10 * uy, by + 10 * ux), (xb, yb), (bx + 10 * uy, by - 10 * ux)]) + "Z", cor)


def casos(t):
    """O caminho de um pedido com /casos sim: o que passa sai, o que falha volta. O exemplo é o do guia."""
    cx, alt, ym = (0, 270, 552), 270, 104
    mono = lambda x, y, s, cor, extra="": texto(x, y, s, cor, 16.5, extra=f"font-family='{MONO}' xml:space=\"preserve\" {extra}")
    s = ""
    for x, titulo, sub in zip(cx, ("Você confirma", "O modelo escreve", "O menu executa"),
                              ("os testes que ele sugeriu", "o código, com os testes", "se você autorizar")):
        s += texto(x, 24, titulo, t["tinta"], 21, 700) + texto(x, 50, sub, t["tinta2"], 17)
    s += seta([(174, 17), (252, 17)], t["traco"]) + seta([(460, 17), (538, 17)], t["traco"])
    for x, linhas in ((cx[0], (("dobro(3) -> 6", True), ("dobro(-1) -> -2", True), ("dobro(0) -> 1", False))),
                      (cx[2], (("dobro(3) -> 6", True), ("dobro(-1) -> -2", True)))):
        for k, (caso, vale) in enumerate(linhas):
            y = ym + k * 31
            s += f'<circle cx="{x + 11}" cy="{y - 6}" r="11" fill="{AMARELO if vale else t["outro"]}"/>\n'
            s += icone(x + 11, y - 6, "bom" if vale else "ruim", NANQUIM if vale else t["tinta2"], 2.4)
            s += mono(x + 32, y, caso, t["tinta"] if vale else t["tinta2"], "" if vale else 'text-decoration="line-through"')
    s += mono(cx[1], ym, "def dobro(x):", t["tinta"]) + mono(cx[1], ym + 31, "    return x * 2", t["tinta"])
    s += seta([(cx[2] + 11, 158), (cx[2] + 11, 200), (cx[1] + 62, 200), (cx[1] + 62, 156)], t["traco"])
    s += seta([(cx[2] + 92, 158), (cx[2] + 92, 204)], t["traco"])
    for x, titulo, sub in ((cx[1] + 62, "Falhou", "o erro volta, até 3 tentativas"), (cx[2] + 82, "Passou", "a resposta sai")):
        s += texto(x, 230, titulo, t["tinta"], 18, 700) + texto(x, 253, sub, t["tinta2"], 17)
    return moldura(LARG, alt, t, s, "O caminho de um pedido com /casos sim",
                   "Você confirma os testes que o modelo sugeriu: dobro(3) -> 6 e dobro(-1) -> -2 estão certos, dobro(0) -> 1 não. O modelo escreve o código. "
                   "O menu executa, se você autorizar. Se passa, a resposta sai. Se falha, o erro volta para o modelo, até 3 tentativas.")


def barra_h(x, y, larg, alt, cor, borda=None):
    stroke = f' stroke="{borda}" stroke-width="1.5"' if borda else ""
    r = min(4.0, larg / 2)
    return f'<path d="M{x} {y}h{max(0.0, larg - r):.1f}a{r:.1f} {r:.1f} 0 0 1 {r:.1f} {r:.1f}v{alt - 2 * r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}h-{max(0.0, larg - r):.1f}z" fill="{cor}"{stroke}/>\n'


def motor(t, prova):
    """Ollama e motor em Rust (atual otimizado, MTP anterior e sem MTP), nos mesmos 100 pedidos."""
    virg = lambda v: f"{v:.1f}".replace(".", ",")
    engines = [
        ("Rust + MTP atual", prova["Matuta Gemma Rust MTP otimizado"]),
        ("Rust + MTP antes", prova["Matuta Gemma Rust MTP sem exemplos"]),
        ("Rust sem MTP", prova["Matuta Gemma Rust sem exemplos"]),
        ("Ollama", prova["Matuta Gemma sem exemplos"]),
    ]
    s = texto(0, 22, "Motor em Rust e Ollama", t["tinta"], 21, 700)
    s += texto(LARG, 22, "Apple M6 · 16 GB · mesmos pesos, 100 pedidos", t["tinta2"], 15, 400, "end")
    blocos = [
        ("Código certo", ["de 100 pedidos"], "certas", lambda v: str(v), 100),
        ("Velocidade", ["tokens por segundo"], "tokens_por_segundo", lambda v: f"{virg(v)} tok/s", None),
        ("Tempo por resposta", ["mediana; menor é melhor"], "segundos", lambda v: f"{virg(v)} s", None),
    ]
    descs = []
    for i, (titulo, notas, campo, formato, teto) in enumerate(blocos):
        y = 62 + i * 134
        s += f'<line x1="0" y1="{y - 22}" x2="{LARG}" y2="{y - 22}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y + 6, titulo, t["tinta"], 18, 700) + texto(0, y + 28, notas[0], t["tinta2"], 14.5)
        teto = teto or max(dados[campo] for _, dados in engines)
        for j, (rotulo, dados) in enumerate(engines):
            yy = y + 4 + j * 27
            s += texto(196, yy + 4, rotulo, t["tinta"], 15.5, 700 if j == 0 else 400)
            larg = 295 * dados[campo] / teto
            borda = NANQUIM if j == 0 and not t["noite"] else None
            s += barra_h(348, yy - 10, larg, 17, AMARELO if j == 0 else t["base"], borda)
            s += texto(round(348 + larg + 10, 1), yy + 4, formato(dados[campo]), t["tinta"], 16, 700 if j == 0 else 400)
        descs.append(f"{titulo}: " + ", ".join(f"{rotulo} {formato(dados[campo])}" for rotulo, dados in engines))
    y = 62 + len(blocos) * 134
    gain = virg(engines[0][1]["tokens_por_segundo"] / engines[2][1]["tokens_por_segundo"])
    s += forma(cortar(random.Random(19), [(2, y - 16), (LARG - 2, y - 16), (LARG - 2, y + 42), (2, y + 42)], 1.0, 70),
               t["dest"], AMARELO if t["noite"] else NANQUIM, 1.4)
    s += texto(18, y + 8, f"Rust + MTP atual: {gain}× a velocidade do Rust sem auxiliar e 87/100 acertos.", t["tinta"], 16.5, 700)
    s += texto(18, y + 30, "KV adaptativo (F16 ≤ 4k, Q8_0 > 4k): -605 MB (-32%) em 8k e -25% no TTFT de continuação.", t["tinta"], 14)
    return moldura(LARG, y + 54, t, s, "Motor em Rust e Ollama", ". ".join(descs) + ". KV adaptativo economiza 605 MB (-32%) em 8k.")


def instalar(t):
    """Requisitos, instalação em 2 passos e opção do motor em Rust."""
    rnd = random.Random(23)
    mono = lambda x, y, s_, cor, tam=14, peso=400: texto(x, y, s_, cor, tam, peso, extra=f"font-family='{MONO}' xml:space=\"preserve\"")

    s = texto(0, 22, "Instalar e rodar", t["tinta"], 21, 700)
    # Pílulas de requisitos à direita
    reqs = ["macOS", "Ollama aberto", "Python 3", "16 GB de RAM"]
    rx = LARG
    for r in reversed(reqs):
        pw = round(largura(r, 13.5, 600) + 22)
        rx -= pw
        s += f'<rect x="{rx}" y="4" width="{pw}" height="26" rx="13" fill="{t["outro"]}" stroke="{t["borda"]}"/>\n'
        s += texto(rx + pw / 2, 21.5, r, t["tinta"], 13.5, 600, "middle")
        rx -= 8

    # Dois cards principais lado a lado
    cw, ch, gap, cy = 368, 174, 24, 48
    blocos = [
        ("1", "Instalar", [
            ("# baixa os pesos (7,1 GB) e instala", "#8b949e"),
            ("git clone github.com/realcaldeira/matuta", "#f0f6fc"),
            ("cd matuta", "#f0f6fc"),
            ("python3 scripts/instalar.py", AMARELO),
        ], "Cria o menu e os comandos em ~/.local/bin"),
        ("2", "Usar no terminal", [
            ("# abrir o menu de programação", "#8b949e"),
            ("ollama run matuta-gemma", AMARELO),
            ("# pergunta rápida, fora de código", "#8b949e"),
            ('ia "Quanto é 15% de 80?"', "#f0f6fc"),
        ], "Roda 100% local, sem conta e sem internet"),
    ]
    for idx, (num, tit, linhas, nota) in enumerate(blocos):
        cx = idx * (cw + gap)
        s += f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="12" fill="{t["outro"]}" stroke="{t["borda"]}"/>\n'
        s += f'<circle cx="{cx + 26}" cy="{cy + 26}" r="13" fill="{AMARELO}"' + (f' stroke="{NANQUIM}" stroke-width="1.4"' if not t["noite"] else "") + '/>\n'
        s += texto(cx + 26, cy + 31, num, NANQUIM, 15, 700, "middle")
        s += texto(cx + 48, cy + 31, tit, t["tinta"], 18, 700)
        # Caixa de terminal escura dentro do card
        tx, ty, tw, th = cx + 14, cy + 48, cw - 28, 92
        s += f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="8" fill="#161b22"/>\n'
        for k, (txt, cor) in enumerate(linhas):
            s += mono(tx + 12, ty + 21 + k * 20, txt, cor, 13.0, 600 if cor == AMARELO else 400)
        s += texto(cx + 16, cy + 160, nota, t["tinta2"], 14, 400)

    # Faixa inferior: motor em Rust opcional
    oy, oh = cy + ch + 18, 98
    s += forma(cortar(rnd, [(2, oy), (LARG - 2, oy), (LARG - 2, oy + oh), (2, oy + oh)], 1.0, 70),
               t["dest"], AMARELO if t["noite"] else NANQUIM, 1.4)
    # Tag OPCIONAL
    s += f'<rect x="16" y="{oy + 14}" width="88" height="22" rx="11" fill="{AMARELO}"/>\n'
    s += texto(60, oy + 29, "OPCIONAL", NANQUIM, 12, 700, "middle")
    s += texto(116, oy + 30, "Motor em Rust com MTP (50,9 tok/s · 3,0× mais rápido)", t["tinta"], 17, 700)
    s += mono(16, oy + 58, "1. brew install rust llama.cpp", t["tinta"], 14, 600)
    s += texto(316, oy + 58, "antes de rodar o instalador", t["tinta2"], 14.5)
    s += mono(16, oy + 82, "2. python3 scripts/instalar.py --mtp", t["tinta"], 14, 600)
    s += texto(352, oy + 82, "baixa mais 465 MB; sem isso, usa o Ollama", t["tinta2"], 14.5)

    alt = oy + oh + 10
    return moldura(LARG, alt, t, s, "Como instalar e rodar o Matuta",
                   "Requisitos: macOS, Ollama aberto, Python 3, 16 GB de RAM e 15 GB livres na instalação. "
                   "Passo 1: clonar o repositório e rodar python3 scripts/instalar.py. "
                   "Passo 2: usar ollama run matuta-gemma ou ia. "
                   "Opcional: instalar rust e llama.cpp via Homebrew e rodar python3 scripts/instalar.py --mtp, que baixa mais 465 MB.")


def comandos(t):
    """Os comandos essenciais do menu, em dois cartões limpos sem colisão."""
    mono = lambda x, y, s_, cor, tam=13.5, peso=600: texto(x, y, s_, cor, tam, peso, extra=f"font-family='{MONO}' xml:space=\"preserve\"")

    s = texto(0, 22, "No menu de programação", t["tinta"], 21, 700)
    s += texto(LARG, 22, "ollama run matuta-gemma", t["tinta2"], 14.5, 400, "end", extra=f"font-family='{MONO}'")

    grupos = [
        ("Contexto, testes e motor", [
            ("/arquivo caminho", "Anexa um arquivo do projeto à pergunta", True),
            ("/teste comando", "Roda seus testes e anexa o resultado", False),
            ("/exemplos", "Executa o código contra os seus exemplos", False),
            ("/casos sim", "Sugere testes e valida em até 3 tentativas", True),
            ("/motor rust", "Responde pelo motor em Rust", False),
            ("/memoria economica", "Contexto menor no motor em Rust", False),
        ]),
        ("Raciocínio, foco e opções", [
            ("/pensar auto", "Liga o raciocínio só em conta e dedução", True),
            ("/pensar sim", "Mostra o raciocínio em português antes", False),
            ("/foco geral", "Identifica o assunto de cada pedido", False),
            ("/foco java · javascript", "Prioriza a linguagem escolhida", False),
            ("/foco devops · segurança", "Orienta infra ou segurança técnica", False),
            ("/config · /salvar", "Lista todas as opções e grava sua escolha", False),
        ]),
    ]

    cw, gap, cy, row_h = 368, 24, 44, 58
    ch = 50 + 6 * row_h + 6
    for c_idx, (titulo, itens) in enumerate(grupos):
        cx = c_idx * (cw + gap)
        s += f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="12" fill="{t["outro"]}" stroke="{t["borda"]}"/>\n'
        s += texto(cx + 18, cy + 30, titulo, t["tinta"], 16.5, 700)
        s += f'<line x1="{cx + 18}" y1="{cy + 42}" x2="{cx + cw - 18}" y2="{cy + 42}" stroke="{t["borda"]}"/>\n'
        for r_idx, (cmd, desc, dest) in enumerate(itens):
            ry = cy + 54 + r_idx * row_h
            if r_idx:
                s += f'<line x1="{cx + 18}" y1="{ry - 7}" x2="{cx + cw - 18}" y2="{ry - 7}" stroke="{t["borda"]}" stroke-opacity="0.55"/>\n'
            pill_w = round(len(cmd) * 8.4 + 20)
            fill = AMARELO if dest else t["fundo"]
            borda = f' stroke="{NANQUIM}" stroke-width="1.2"' if dest and not t["noite"] else f' stroke="{t["borda"]}"' if not dest else ""
            s += f'<rect x="{cx + 18}" y="{ry}" width="{pill_w}" height="24" rx="6" fill="{fill}"{borda}/>\n'
            s += mono(cx + 28, ry + 16.5, cmd, NANQUIM if dest else t["tinta"], 13.5, 600)
            s += texto(cx + 18, ry + 43, desc, t["tinta2"], 14, 400)

    alt = cy + ch + 10
    itens_desc = "; ".join(f"{c}: {d}" for _, itens in grupos for c, d, _ in itens)
    return moldura(LARG, alt, t, s, "Comandos essenciais do menu", itens_desc + ".")


def limites(t):
    """Quatro limites reais, sem esconder o que ainda falha."""
    s = texto(0, 22, "Limites honestos", t["tinta"], 21, 700)
    s += texto(LARG, 22, "o que vale saber antes de usar", t["tinta2"], 15, 400, "end")

    cards = [
        ("Confira sempre o código", "87 de 100 na prova aberta: ainda são", "13 erros em cada 100 (p5 e p10)."),
        ("Offline, sem internet", "Não consulta cotações, notícias nem relógio;", "quando não sabe, agora avisa (10 de 10)."),
        ("Pesos originais do Gemma", "Prompts diretos e sem sermões, mas recusas", "nos pesos oficiais ainda podem aparecer."),
        ("Ambiente medido", "Benchmarks em Mac M6 de 16 GB. Chrome", "(Ghostab) e Mac (Rasante) são opcionais."),
    ]
    cw, ch, gx, gy = 368, 94, 24, 16
    for i, (tit, l1, l2) in enumerate(cards):
        col, row = i % 2, i // 2
        cx, cy = col * (cw + gx), 44 + row * (ch + gy)
        s += f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="10" fill="{t["outro"]}" stroke="{t["borda"]}"/>\n'
        # Marcador circular com exclamação
        icx, icy = cx + 24, cy + 28
        s += f'<circle cx="{icx}" cy="{icy}" r="11" fill="{AMARELO}"' + (f' stroke="{NANQUIM}" stroke-width="1.2"' if not t["noite"] else "") + '/>\n'
        s += texto(icx, icy + 5, "!", NANQUIM, 15, 700, "middle")
        s += texto(cx + 46, cy + 33, tit, t["tinta"], 17, 700)
        s += texto(cx + 46, cy + 58, l1, t["tinta2"], 14.5)
        s += texto(cx + 46, cy + 78, l2, t["tinta2"], 14.5)

    alt = 44 + 2 * ch + gy + 10
    desc = " ".join(f"{tit}: {l1} {l2}" for tit, l1, l2 in cards)
    return moldura(LARG, alt, t, s, "Limites conhecidos do Matuta", desc)


def evalplus(t, raiz):
    """Placar oficial do EvalPlus (HumanEval e HumanEval+, 164 tarefas Python) lido de testes/programacao/evalplus-humaneval.json."""
    virg = lambda v, c=1: f"{v:.{c}f}".replace(".", ",")
    d = json.loads((raiz / "testes/programacao/evalplus-humaneval.json").read_text(encoding="utf-8"))
    m = d["modelos"]["matuta"]["resumo"]
    q = d["modelos"]["qwen"]["resumo"]
    c = d["comparacao_plus"]
    n_tot = m["tarefas"]
    a, b = c["so_matuta"], c["so_qwen"]
    n_disc = a + b
    p_val = min(1.0, 2 * sum(math.comb(n_disc, i) for i in range(min(a, b) + 1)) / (2 ** n_disc)) if n_disc else 1.0

    s = texto(0, 22, f"Benchmark público · EvalPlus ({n_tot} tarefas)", t["tinta"], 21, 700)
    s += texto(LARG, 22, "pass@1 · temp=0 · pesos Q4_K_M", t["tinta2"], 15, 400, "end")

    blocos = [
        ("HumanEval+", ["testes originais + 80×", "casos de borda extras"],
         [("Matuta", m["humaneval_plus_pct"], f"{virg(m['humaneval_plus_pct'])}%  ({m['humaneval_plus_certas']}/{n_tot})"),
          ("Qwen 9B", q["humaneval_plus_pct"], f"{virg(q['humaneval_plus_pct'])}%  ({q['humaneval_plus_certas']}/{n_tot})")]),
        ("HumanEval", ["testes originais em", "Python, sem exemplos"],
         [("Matuta", m["humaneval_pct"], f"{virg(m['humaneval_pct'])}%  ({m['humaneval_certas']}/{n_tot})"),
          ("Qwen 9B", q["humaneval_pct"], f"{virg(q['humaneval_pct'])}%  ({q['humaneval_certas']}/{n_tot})")]),
    ]
    x_lbl, x0, cabe, passo, bloco_h = 228, 316, 290, 30, 88
    for i, (titulo, notas, vals) in enumerate(blocos):
        y = 58 + i * bloco_h
        s += f'<line x1="0" y1="{y - 18}" x2="{LARG}" y2="{y - 18}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y + 8, titulo, t["tinta"], 18.5, 700)
        for k, nota in enumerate(notas):
            s += texto(0, y + 30 + k * 19, nota, t["tinta2"], 14.5)
        for j, (rot, pct, txt) in enumerate(vals):
            yy = y + 6 + j * passo
            s += texto(x_lbl, yy + 4, rot, t["tinta"], 16, 700 if j == 0 else 400)
            larg = cabe * pct / 100.0
            borda = NANQUIM if j == 0 and not t["noite"] else None
            s += barra_h(x0, yy - 10, larg, 17, AMARELO if j == 0 else t["base"], borda)
            s += texto(round(x0 + larg + 10, 1), yy + 4, txt, t["tinta"], 16, 700 if j == 0 else 400)

    y_sep = 58 + len(blocos) * bloco_h - 4
    s += f'<line x1="0" y1="{y_sep}" x2="{LARG}" y2="{y_sep}" stroke="{t["borda"]}"/>\n'
    s += texto(0, y_sep + 28, "Tarefa a tarefa no HumanEval+", t["tinta"], 18.5, 700)
    s += texto(LARG, y_sep + 28, f"Matuta {virg(m['tokens_por_segundo'])} tok/s · Qwen {virg(q['tokens_por_segundo'])} tok/s", t["tinta2"], 14.5, 400, "end")

    rnd = random.Random(29)
    cards = [
        (str(c["ambos_certos"]), "Ambos acertam", f"{virg(100 * c['ambos_certos'] / n_tot)}% das tarefas", False),
        (str(c["so_matuta"]), "Só o Matuta", "ganho da instrução", True),
        (str(c["so_qwen"]), "Só o Qwen 9B", "sem instrução", False),
        (str(c["ambos_errados"]), "Ambos erram", "limite do 9B Q4", False),
    ]
    cw, ch, gap, cy = 178, 92, 16, y_sep + 44
    for idx, (num, tit, sub, dest) in enumerate(cards):
        cx = idx * (cw + gap)
        if dest:
            s += forma(cortar(rnd, [(cx + 2, cy), (cx + cw - 2, cy), (cx + cw - 2, cy + ch), (cx + 2, cy + ch)], 1.0, 45),
                       AMARELO, NANQUIM if not t["noite"] else None, 1.4)
            c1, c2 = NANQUIM, NANQUIM
        else:
            s += f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="10" fill="{t["outro"]}" stroke="{t["borda"]}"/>\n'
            c1, c2 = t["tinta"], t["tinta2"]
        s += texto(cx + 16, cy + 36, num, c1, 28, 700)
        s += texto(cx + 16, cy + 60, tit, c1, 15, 700)
        s += texto(cx + 16, cy + 79, sub, c2, 13.5, 400)

    y_rod = cy + ch + 26
    s += texto(0, y_rod,
               f"Diferença de {abs(a - b)} tarefas ({a} vs. {b}, p = {virg(p_val, 3)}) — empate estatístico. Dados em testes/programacao/evalplus-humaneval.json.",
               t["tinta2"], 13.5, 400)

    alt = y_rod + 10
    desc = (f"EvalPlus ({n_tot} tarefas Python, pass@1, temp=0): HumanEval+ Matuta {virg(m['humaneval_plus_pct'])}% ({m['humaneval_plus_certas']}/{n_tot}) "
            f"vs. Qwen3.5 9B {virg(q['humaneval_plus_pct'])}% ({q['humaneval_plus_certas']}/{n_tot}); "
            f"HumanEval Matuta {virg(m['humaneval_pct'])}% ({m['humaneval_certas']}/{n_tot}) vs. Qwen3.5 9B {virg(q['humaneval_pct'])}% ({q['humaneval_certas']}/{n_tot}). "
            f"Empate estatístico: {c['ambos_certos']} ambos certos, {a} só Matuta, {b} só Qwen, {c['ambos_errados']} ambos errados (p = {virg(p_val, 3)}).")
    return moldura(LARG, alt, t, s, "Matuta e Qwen3.5 9B no EvalPlus (HumanEval+)", desc)


def figuras(t, raiz, gerais, prova):
    """`prova` é o placar de testes/programacao/placar-gemma.json, e `gerais`, o de testes/gerais/resultado.json."""
    saida = {
        "capa": capa(t),
        "pensamento": pensamento(t, raiz, gerais),
        "resultados": resultados(t, gerais, prova),
        "tarefas": tarefas(t, prova),
        "categorias": categorias(t, gerais),
        "motor": motor(t, prova),
        "pilha": pilha(t),
        "casos": casos(t),
        "instalar": instalar(t),
        "comandos": comandos(t),
        "limites": limites(t),
    }
    if (raiz / "testes/programacao/evalplus-humaneval.json").is_file():
        saida["evalplus"] = evalplus(t, raiz)
    return saida
