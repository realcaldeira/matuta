"""Desenha as imagens do README: a capa, o raciocínio, a comparação, o que há dentro e o laço dos testes.

graficos.py chama este arquivo e grava cada imagem em uma versão clara e uma escura. Os números e os trechos vêm de testes/.
As letras são grandes porque no celular a imagem encolhe para menos da metade.
"""
import json
import math
import random
import re
from html import escape

from desenho import AMARELO, MONO, NANQUIM, icone, moldura, texto

LARG = 760
PERGUNTA = "m06"  # a dos trechos de raciocínio
MODELOS = [("Matuta", "pt-codigo-atual", "Matuta depois"), ("Qwen", "original-q4", "Qwen original"), ("Ornith", "ornith", "Ornith")]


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
    inicio = " ".join(re.search(r"Certo, vou pensar.*?Primeiro,", (raiz / "menu/Modelfile.codigo").read_text(encoding="utf-8"), re.S)[0].split())
    x, tam, lh, passo = 158, 18, 27, 112
    s, descs, pergunta = "", [], ""
    for i, (nome, chave, _) in enumerate(MODELOS):
        r = {r["id"]: r for r in json.loads((raiz / f"testes/gerais/respostas/{chave}.json").read_text(encoding="utf-8"))}[PERGUNTA]
        pergunta, g, y = r["pergunta"], gerais[chave], 84 + i * passo
        if i:
            s += f'<line x1="0" y1="{y - 31}" x2="{LARG}" y2="{y - 31}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y, nome, t["tinta"], 21, 700)
        s += texto(0, y + lh, f"{g['raciocinios_em_portugues']} de {g['raciocinios_medidos']}", t["tinta"], tam) + texto(0, y + 2 * lh - 3, "em português", t["tinta2"], 16)
        linhas = quebrar(r["pensamento"].replace("**", ""), tam, LARG - x - 16, 2 if i == 0 else 3)
        if i == 0:
            larg = largura(inicio, tam, 600)
            s += forma(cortar(random.Random(3), [(x - 8, y - 20), (x + larg + 8, y - 20), (x + larg + 8, y + 7), (x - 8, y + 7)], 1, 60), AMARELO)
            s += texto(x, y, inicio, NANQUIM, tam, 600, extra=f'textLength="{larg:.0f}"')
            y += lh
        for k, l in enumerate(linhas):
            s += texto(x, y + k * lh, l, t["tinta"] if i == 0 else t["tinta2"], tam, extra=f'textLength="{largura(l, tam):.0f}"')
        descs.append(f"{nome}, {g['raciocinios_em_portugues']} de {g['raciocinios_medidos']} em português: {inicio + ' ' if i == 0 else ''}{' '.join(linhas)}")
    s = f'<text x="0" y="26" font-size="21" font-weight="700" fill="{t["tinta"]}"><tspan fill="{t["tinta2"]}" font-weight="400">Você › </tspan>{escape(pergunta)}</text>\n' + s
    return moldura(LARG, 84 + 3 * passo - 26, t, s, "Como o raciocínio de cada modelo começa", f"Pergunta: {pergunta} " + " ".join(descs))


def resultados(t, gerais, prova):
    """Quatro medidas, cada uma com a sua escala, sempre a partir do zero."""
    virgula = lambda v: f"{v:.1f}".replace(".", ",")
    so, comum = ([prova.get(nome + forma_) for *_, nome in MODELOS] for forma_ in (" sem exemplos", " sem limite de formato"))
    g = [gerais[chave] for _, chave, _ in MODELOS]
    blocos = [
        ("Código certo", ["acertos em 100 pedidos;", "a diferença pode ser acaso"], [p and (p["todas"][0], str(p["todas"][0])) for p in so], 100),
        ("Tamanho da resposta", ["tokens num pedido comum;", "menor é melhor"], [p and (p["tokens_mediana"], str(p["tokens_mediana"])) for p in comum], None),
        ("Perguntas gerais", ["acertos em 40 perguntas;", "a diferença pode ser acaso"], [(x["certas"], str(x["certas"])) for x in g], 40),
        ("Tempo de resposta", ["mediana, com o raciocínio", "ligado; menor é melhor"], [(x["segundos_mediana"], virgula(x["segundos_mediana"]) + " s") for x in g], None),
    ]
    x, x0, cabe, passo, bloco = 252, 326, 360, 30, 122
    s, descs = "", []
    for i, (titulo, notas, valores, teto) in enumerate(blocos):
        y = i * bloco + 22
        if i:
            s += f'<line x1="0" y1="{y - 26}" x2="{LARG}" y2="{y - 26}" stroke="{t["borda"]}"/>\n'
        s += texto(0, y + 4, titulo, t["tinta"], 20, 700) + "".join(texto(0, y + 30 + k * 22, n, t["tinta2"], 16) for k, n in enumerate(notas))
        teto = teto or max(v[0] for v in valores if v)
        for j, ((nome, *_), v) in enumerate(zip(MODELOS, valores)):
            yy = y + j * passo
            s += texto(x, yy + 4, nome, t["tinta"], 17, 700 if j == 0 else 400)
            if not v:
                s += texto(x0, yy + 4, "não fez esta prova", t["tinta2"], 16)
                continue
            larg = cabe * v[0] / teto
            borda = f' stroke="{NANQUIM}" stroke-width="1.5"' if j == 0 and not t["noite"] else ""
            s += f'<path d="M{x0} {yy - 10}h{larg - 4:.1f}a4 4 0 0 1 4 4v9a4 4 0 0 1 -4 4h-{larg - 4:.1f}z" fill="{AMARELO if j == 0 else t["base"]}"{borda}/>\n'
            s += texto(round(x0 + larg + 10, 1), yy + 4, v[1], t["tinta"], 18, 700 if j == 0 else 400)
        descs.append(f"{titulo}, {' '.join(notas)}: " + ", ".join(f"{nome} {v[1] if v else 'não fez esta prova'}" for (nome, *_), v in zip(MODELOS, valores)) + ".")
    return moldura(LARG, len(blocos) * bloco - 12, t, s, "O Matuta ao lado do Qwen e do Ornith", " ".join(descs))


def pilha(t):
    """O que é deste projeto, em amarelo, em cima do que é do Qwen. Quem carrega tudo é o Mac."""
    rnd, alt = random.Random(11), 372
    papel, tinta = t["fundo"], t["traco"]
    lajes = [("Menu de terminal", "anexa arquivos, roda testes, executa o código", True),
             ("Perfil qwen3.5-pt-codigo", "instrução curta e pensamento que já começa em português", True),
             ("Pesos do Qwen3.5 9B", "os mesmos do original, sem treino novo", False)]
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
    s += texto(470, alt - 76, "Tudo no seu Mac,", t["tinta"], 20, 700) + texto(470, alt - 50, "pelo Ollama, sem internet", t["tinta2"], 18)
    return moldura(LARG, alt + 10, t, s, "O que há dentro do Matuta", "Uma pilha nas costas do jabuti. Feito neste projeto: "
                   + "; ".join(f"{a}, {b}" for a, b, c in lajes if c) + ". Igual ao original: " + "; ".join(f"{a}, {b}" for a, b, c in lajes if not c)
                   + ". Tudo no seu Mac, pelo Ollama, sem internet.")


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


def figuras(t, raiz, gerais, prova):
    return {"capa": capa(t), "pensamento": pensamento(t, raiz, gerais), "resultados": resultados(t, gerais, prova), "pilha": pilha(t), "casos": casos(t)}
