"""Gera as imagens do README a partir dos resultados em testes/programacao.

Uso: python3 docs/graficos.py
Saída: docs/img/*.svg, uma versão clara e uma escura de cada figura.
"""
import json
import re
import textwrap
from collections import defaultdict
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
IMG = RAIZ / "docs" / "img"
FONTE = 'system-ui, -apple-system, "Segoe UI", sans-serif'
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

TEMAS = {
    "claro": dict(fundo="#ffffff", borda="#e7e7e7", tinta="#191919", tinta2="#666666", base="#c2c2c2",
                  barra="#257de0", bom="#0aac23", parcial="#fbb315", ruim="#dc3c3d"),
    "escuro": dict(fundo="#191919", borda="#303030", tinta="#efefef", tinta2="#9c9c9c", base="#474747",
                   barra="#338ced", bom="#0aac23", parcial="#fbb315", ruim="#dc3c3d"),
}

CONFIGS = ["menu com revisão", "menu sem revisão", "codigo direto", "pt-preciso"]
ROTULOS = {"menu com revisão": "Menu, com revisão", "menu sem revisão": "Menu, sem revisão",
           "codigo direto": "pt-codigo, direto", "pt-preciso": "pt-preciso, direto"}
MODELO = {"menu com revisão": "qwen3.5-pt-codigo", "menu sem revisão": "qwen3.5-pt-codigo",
          "codigo direto": "qwen3.5-pt-codigo", "pt-preciso": "qwen3.5-pt-preciso"}
TAREFAS = {"t1_intervalos": "Mesclar intervalos · Python", "t2_duracao": "Converter “1h30m” em segundos · Python",
           "t3_lru": "Cache LRU · Python", "t4_maplimit": "Limitar chamadas simultâneas · JavaScript",
           "t5_agrupar": "Agrupar em Map · JavaScript"}


def carregar():
    res = json.loads((RAIZ / "testes/programacao/resultado.json").read_text(encoding="utf-8"))
    placar, tempos = defaultdict(list), defaultdict(list)
    for r in res:
        placar[(r["config"], r["tarefa"])].append(r["ok"])
        tempos[r["config"]].append(r["segundos"])
    pico = defaultdict(float)  # maior memória vista para cada modelo durante a coleta
    for linha in (RAIZ / "testes/programacao/coleta.log").read_text(encoding="utf-8").splitlines():
        m = re.search(r"\('([^':]+)[^']*', ([\d.]+)\)", linha)
        if m:
            pico[m.group(1)] = max(pico[m.group(1)], float(m.group(2)))
    return placar, tempos, pico


def num(v, casas=1):
    return f"{v:.{casas}f}".replace(".", ",")


def moldura(larg, alt, t, corpo, titulo, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" '
            f'role="img" aria-labelledby="t d" font-family=\'{FONTE}\'>\n'
            f'<title id="t">{escape(titulo)}</title>\n<desc id="d">{escape(desc)}</desc>\n'
            f'<rect x="0.5" y="0.5" width="{larg - 1}" height="{alt - 1}" rx="10" fill="{t["fundo"]}" stroke="{t["borda"]}"/>\n'
            f'{corpo}</svg>\n')


def texto(x, y, s, cor, tam=12, peso=400, ancora="start", extra=""):
    return (f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tam}" font-weight="{peso}" '
            f'text-anchor="{ancora}" {extra}>{escape(s)}</text>\n')


def barra(x, y, comp, esp, cor):
    """Barra horizontal: reta na linha de base, ponta arredondada em 4px."""
    comp = max(comp, 5)
    return (f'<path d="M{x},{y} h{comp - 4} a4,4 0 0 1 4,4 v{esp - 8} a4,4 0 0 1 -4,4 h-{comp - 4} z" '
            f'fill="{cor}"/>\n')


def painel(t, placar, tempos, pico):
    larg, alt, topo, passo, esp = 960, 286, 128, 34, 14
    x_rot, x0, lp, vao = 28, 196, 222, 30
    aprov = {c: [ok for (cc, _), v in placar.items() if cc == c for ok in v] for c in CONFIGS}
    medidas = [
        ("Tarefas aprovadas", "maior é melhor", [100 * sum(aprov[c]) / len(aprov[c]) for c in CONFIGS],
         [f"{sum(aprov[c])} de {len(aprov[c])}" for c in CONFIGS], 100),
        ("Tempo médio por resposta", "menor é melhor", [sum(tempos[c]) / len(tempos[c]) for c in CONFIGS],
         [num(sum(tempos[c]) / len(tempos[c])) + " s" for c in CONFIGS], None),
        ("Memória em uso", "pico durante o teste, menor é melhor", [pico[MODELO[c]] for c in CONFIGS],
         [num(pico[MODELO[c]]) + " GB" for c in CONFIGS], None),
    ]
    s = texto(x_rot, 36, "Teste de programação", t["tinta"], 16, 600)
    s += texto(x_rot, 57, "5 tarefas com correção automática · Qwen3.5 9B local, Mac com 16 GB", t["tinta2"], 12.5)
    for i, c in enumerate(CONFIGS):
        s += texto(x_rot, topo + i * passo + esp / 2 + 4.5, ROTULOS[c], t["tinta"], 13)
    for j, (nome, dica, valores, rotulos, teto) in enumerate(medidas):
        px = x0 + j * (lp + vao)
        maior = teto or max(valores)
        util = lp - 62  # sobra espaço para o número na ponta
        s += texto(px, 94, nome, t["tinta"], 13, 600)
        s += texto(px, 111, dica, t["tinta2"], 11.5)
        s += f'<line x1="{px}" y1="{topo - 8}" x2="{px}" y2="{topo + 3 * passo + esp + 8}" stroke="{t["base"]}"/>\n'
        for i, (v, r) in enumerate(zip(valores, rotulos)):
            y = topo + i * passo
            comp = util * v / maior
            s += barra(px, y, comp, esp, t["barra"])
            s += texto(px + max(comp, 5) + 8, y + esp / 2 + 4.5, r, t["tinta"], 12.5, 500,
                       extra='style="font-variant-numeric: tabular-nums"')
    desc = "; ".join(f"{ROTULOS[c]}: {m[3][i]} ({m[0].lower()})" for i, c in enumerate(CONFIGS) for m in medidas)
    return moldura(larg, alt, t, s, "Teste de programação: aprovação, tempo e memória por configuração", desc)


def icone(cx, cy, tipo, cor):
    if tipo == "bom":
        d = f"M{cx - 4.5},{cy} l3,3.2 l6,-6.6"
    elif tipo == "ruim":
        d = f"M{cx - 3.8},{cy - 3.8} l7.6,7.6 M{cx + 3.8},{cy - 3.8} l-7.6,7.6"
    else:
        d = f"M{cx - 4.5},{cy} h9"
    return f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>\n'


def grade(t, placar):
    larg, col0, lc, topo, passo = 960, 28, 148, 124, 40
    x_cols = 340
    alt = topo + 5 * passo + 62
    s = texto(col0, 36, "Resultado por tarefa", t["tinta"], 16, 600)
    s += texto(col0, 57, "Rodadas aprovadas em cada configuração (o menu usa semente fixa, por isso uma rodada)",
               t["tinta2"], 12.5)
    for j, c in enumerate(CONFIGS):
        s += texto(x_cols + j * lc + lc / 2, 100, ROTULOS[c], t["tinta"], 12.5, 600, "middle")
    for i, (tid, nome) in enumerate(TAREFAS.items()):
        y = topo + i * passo
        s += f'<line x1="{col0}" y1="{y - 7}" x2="{larg - 28}" y2="{y - 7}" stroke="{t["borda"]}"/>\n'
        s += texto(col0, y + 18, nome, t["tinta"], 13)
        for j, c in enumerate(CONFIGS):
            v = placar[(c, tid)]
            tipo = "bom" if all(v) else "ruim" if not any(v) else "parcial"
            cor_txt = "#0b0b0b" if tipo == "parcial" else "#ffffff"
            pw, ph = 92, 26
            px = x_cols + j * lc + (lc - pw) / 2
            s += f'<rect x="{px}" y="{y}" width="{pw}" height="{ph}" rx="13" fill="{t[tipo]}"/>\n'
            s += icone(px + 19, y + ph / 2, tipo, cor_txt)
            s += texto(px + 33, y + 17.5, f"{sum(v)} de {len(v)}", cor_txt, 12.5, 600)
    y = topo + 5 * passo
    s += f'<line x1="{col0}" y1="{y - 7}" x2="{larg - 28}" y2="{y - 7}" stroke="{t["base"]}"/>\n'
    s += texto(col0, y + 16, "Total", t["tinta"], 13, 600)
    for j, c in enumerate(CONFIGS):
        v = [ok for (cc, _), vs in placar.items() if cc == c for ok in vs]
        s += texto(x_cols + j * lc + lc / 2, y + 16, f"{sum(v)} de {len(v)}", t["tinta"], 13, 600, "middle")
    ly = y + 42
    lx = col0
    for tipo, nome in (("bom", "passou em todas as rodadas"), ("parcial", "passou em parte"), ("ruim", "não passou")):
        s += f'<rect x="{lx}" y="{ly - 11}" width="22" height="14" rx="7" fill="{t[tipo]}"/>\n'
        s += icone(lx + 11, ly - 4, tipo, "#0b0b0b" if tipo == "parcial" else "#ffffff").replace('stroke-width="2"', 'stroke-width="1.6"')
        s += texto(lx + 29, ly, nome, t["tinta2"], 12)
        lx += 44 + 6.6 * len(nome)
    desc = "; ".join(f"{nome}, {ROTULOS[c]}: {sum(placar[(c, tid)])} de {len(placar[(c, tid)])}"
                     for tid, nome in TAREFAS.items() for c in CONFIGS)
    return moldura(larg, alt, t, s, "Resultado por tarefa e configuração", desc)


def terminal(linhas):
    """Desenha uma captura de terminal. Cada linha é (estilo, texto); estilos: cmd, cinza, forte, normal."""
    cores = {"cmd": "#e6e6e6", "cinza": "#8b949e", "forte": "#ffffff", "normal": "#d7dde3"}
    larg, lh, x, y0 = 960, 21, 28, 70
    alt = y0 + lh * len(linhas) + 20
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" role="img" '
         f'aria-label="Terminal: o comando ia mostrando o pensamento em português e a resposta" font-family=\'{MONO}\'>\n'
         f'<rect width="{larg}" height="{alt}" rx="10" fill="#161b22"/>\n'
         f'<rect width="{larg}" height="38" rx="10" fill="#21262d"/><rect y="28" width="{larg}" height="10" fill="#21262d"/>\n'
         '<circle cx="24" cy="19" r="6" fill="#ff5f57"/><circle cx="44" cy="19" r="6" fill="#febc2e"/>'
         '<circle cx="64" cy="19" r="6" fill="#28c840"/>\n'
         f'<text x="{larg / 2}" y="24" fill="#8b949e" font-size="12.5" text-anchor="middle" font-family=\'{FONTE}\'>ia — zsh</text>\n')
    for i, (estilo, txt) in enumerate(linhas):
        peso = 700 if estilo == "forte" else 400
        s += (f'<text x="{x}" y="{y0 + i * lh}" fill="{cores[estilo]}" font-size="14" font-weight="{peso}" '
              f'xml:space="preserve">{escape(txt)}</text>\n')
    return s + "</svg>\n"


def captura_para_linhas(caminho, largura=96):
    """Converte a captura real (docs/captura-ia.txt) em linhas com estilo."""
    linhas, estilo = [], "normal"
    for bruto in caminho.read_text(encoding="utf-8").splitlines():
        if bruto.startswith("$ "):
            linhas.append(("cmd", bruto)); continue
        if bruto.startswith("💭"):
            estilo = "cinza"
        if bruto.startswith("Resposta:"):
            linhas.append(("forte", bruto)); estilo = "normal"; continue
        if bruto.startswith("(") and bruto.endswith(")"):
            linhas.append(("cinza", bruto)); continue
        for parte in (textwrap.wrap(bruto, largura, subsequent_indent="  " if bruto[:1] in "-*0123456789" else "") or [""]):
            linhas.append((estilo, parte))
    return linhas


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    placar, tempos, pico = carregar()
    for nome, t in TEMAS.items():
        (IMG / f"painel-{nome}.svg").write_text(painel(t, placar, tempos, pico), encoding="utf-8")
        (IMG / f"grade-{nome}.svg").write_text(grade(t, placar), encoding="utf-8")
    captura = RAIZ / "docs" / "captura-ia.txt"
    if captura.exists():
        (IMG / "terminal.svg").write_text(terminal(captura_para_linhas(captura)), encoding="utf-8")
    print("imagens em", IMG.relative_to(RAIZ))


if __name__ == "__main__":
    main()
