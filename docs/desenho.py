"""Cores, letras e peças que todas as imagens de docs/ usam."""
from html import escape

FONTE = 'system-ui, -apple-system, "Segoe UI", sans-serif'
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
AMARELO, NANQUIM = "#f7c948", "#17130a"  # o papel e a tinta da capa; nas outras imagens, o amarelo marca o que é do Matuta

# O fundo é o da página do GitHub em cada tema, para a imagem não parecer uma caixa colada no texto.
TEMAS = {
    "claro": dict(noite=False, fundo="#ffffff", borda="#d1d9e0", tinta="#1f2328", tinta2="#59636e", base="#8c959f", traco=NANQUIM,
                  bom="#1a7f37", parcial="#fbb315", ruim="#cf222e", dest="#fbe4a1", outro="#e6e9ec"),
    "escuro": dict(noite=True, fundo="#0d1117", borda="#3d444d", tinta="#f0f6fc", tinta2="#9198a1", base="#6e7681", traco=AMARELO,
                   bom="#238636", parcial="#fbb315", ruim="#da3633", dest="#43360e", outro="#2a3038"),
}


def moldura(larg, alt, t, corpo, titulo, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" '
            f'role="img" aria-labelledby="t d" font-family=\'{FONTE}\'>\n'
            f'<title id="t">{escape(titulo)}</title>\n<desc id="d">{escape(desc)}</desc>\n'
            f'<rect width="{larg}" height="{alt}" fill="{t["fundo"]}"/>\n{corpo}</svg>\n')


def texto(x, y, s, cor, tam=12, peso=400, ancora="start", extra=""):
    return (f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tam}" font-weight="{peso}" '
            f'text-anchor="{ancora}" {extra}>{escape(s)}</text>\n')


def icone(cx, cy, tipo, cor, larg=2):
    if tipo == "bom":
        d = f"M{cx - 4.5},{cy} l3,3.2 l6,-6.6"
    elif tipo == "ruim":
        d = f"M{cx - 3.8},{cy - 3.8} l7.6,7.6 M{cx + 3.8},{cy - 3.8} l-7.6,7.6"
    else:
        d = f"M{cx - 4.5},{cy} h9"
    return f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>\n'
