"""Gera as imagens do README e de docs/ a partir dos resultados em testes/.

Uso: python3 docs/graficos.py               grava docs/img/*.svg, uma versão clara e uma escura de cada figura
     python3 docs/graficos.py --tabelas     mostra os mesmos números em tabelas Markdown
     python3 docs/graficos.py --resultados  atualiza essas tabelas dentro de docs/resultados.md
"""
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from collections import defaultdict
from html import escape
from pathlib import Path

import vitrine
from comparisons import comparison_charts
from desenho import FONTE, MONO, TEMAS, icone, moldura, texto

RAIZ = Path(__file__).resolve().parents[1]
IMG = RAIZ / "docs" / "img"

# Perfis comparados no "antes × agora" e a configuração de programação que corresponde a cada um.
# perfil: (modelo no Ollama, linha 1 do cabeçalho, linha 2, configuração de programação correspondente)
PERFIS = {"pt-codigo": ("qwen3.5-pt-codigo", "pt-codigo", "programação", "codigo direto"),
          "original": ("qwen3.5:9b", "original", "qwen3.5:9b", "original"),
          "original-q4": ("qwen3.5:9b-q4_K_M", "original Q4", "9b-q4_K_M", "original q4"),
          "ornith": ("ornith-1.5:9b", "Ornith 1.5", "ornith-1.5:9b", "ornith")}
DO_PROJETO = 1  # a primeira coluna é o perfil deste repositório
# configuração de programação: (rótulo longo, linha 1 do cabeçalho, linha 2, modelo no Ollama)
CONFIGS = {"codigo direto": ("qwen3.5-pt-codigo", "pt-codigo", "direto", "qwen3.5-pt-codigo"),
           "menu sem revisão": ("Menu, sem revisão", "pt-codigo", "menu", "qwen3.5-pt-codigo"),
           "menu com revisão": ("Menu, com revisão", "pt-codigo", "menu + revisão", "qwen3.5-pt-codigo"),
           "original": ("qwen3.5:9b original", "original", "direto", "qwen3.5:9b"),
           "original q4": ("qwen3.5:9b-q4_K_M original", "original Q4", "direto", "qwen3.5:9b-q4_K_M"),
           "ornith": ("ornith-1.5:9b", "Ornith 1.5", "direto", "ornith-1.5:9b")}
TAREFAS = {"t1_intervalos": "Mesclar intervalos · Python", "t2_duracao": "Converter “1h30m” em segundos · Python",
           "t3_lru": "Cache LRU · Python", "t4_maplimit": "Limitar chamadas simultâneas · JavaScript",
           "t5_agrupar": "Agrupar em Map · JavaScript", "t6_slug": "Gerar slug sem acentos · Python",
           "t7_reais": "Formatar valor em reais · Python", "t8_debounce": "Debounce com cancelar · JavaScript",
           "t9_blocos": "Dividir lista em blocos · JavaScript", "t10_palavras": "Contar palavras com acento · JavaScript"}


def carregar():
    gerais = json.loads((RAIZ / "testes/gerais/resultado.json").read_text(encoding="utf-8"))
    ambiente = json.loads((RAIZ / "testes/ambiente.json").read_text(encoding="utf-8"))
    prog = json.loads((RAIZ / "testes/programacao/resultado.json").read_text(encoding="utf-8"))
    placar, tempos, pico = defaultdict(list), defaultdict(list), {}
    for r in prog:
        c = r["config"]
        placar[(c, r["tarefa"])].append(r["ok"])
        tempos[c].append(r["segundos"])
        if r.get("memoria_gb"):
            pico[c] = max(pico.get(c, 0), r["memoria_gb"])
    prova = json.loads((RAIZ / "testes/programacao/placar-prova.json").read_text(encoding="utf-8"))
    # A memória vista durante as perguntas deixa parte dos pesos de fora quando o Ollama mapeia o arquivo.
    # Vale a de testes/memoria.py, com os modelos carregados do mesmo jeito, para os que foram medidos lá.
    memoria = json.loads((RAIZ / "testes/memoria.json").read_text(encoding="utf-8"))
    for g in gerais.values():
        g["memoria_gb"] = memoria.get(g["perfil"], g)["memoria_gb"]
    for c in pico:
        pico[c] = memoria.get(CONFIGS[c][3], {"memoria_gb": pico[c]})["memoria_gb"]
    return gerais, placar, tempos, pico, ambiente, prova


def rodadas(placar):
    """Quantas rodadas tiveram as chamadas diretas (o menu roda uma só)."""
    return max(len(v) for (c, _), v in placar.items() if c == "codigo direto")


def num(v, casas=1, sufixo=""):
    return "—" if v is None else f"{v:.{casas}f}".replace(".", ",") + sufixo


def de(acertos):
    return f"{sum(acertos)} de {len(acertos)}"


def grade(t, titulo, sub, colunas, linhas, celulas, x_cols):
    """Grade de acertos. colunas: [(chave, linha 1, linha 2)], linhas: [(chave, nome)], celulas[(coluna, linha)]: [bool]."""
    larg, col0, passo = 960, 28, 40
    lc = (larg - 28 - x_cols) / len(colunas)
    duas = any(c[2] for c in colunas)
    topo = 138 if duas else 124
    alt = topo + len(linhas) * passo + 62
    s = texto(col0, 36, titulo, t["tinta"], 16, 600) + texto(col0, 57, sub, t["tinta2"], 12.5)
    for j, (_, l1, l2) in enumerate(colunas):
        cx = x_cols + j * lc + lc / 2
        s += texto(cx, 98 if duas else 100, l1, t["tinta"], 12.5, 600, "middle")
        if l2:
            s += texto(cx, 114, l2, t["tinta2"], 11.5, 400, "middle")
    for i, (lid, nome) in enumerate(linhas):
        y = topo + i * passo
        s += f'<line x1="{col0}" y1="{y - 7}" x2="{larg - 28}" y2="{y - 7}" stroke="{t["borda"]}"/>\n'
        s += texto(col0, y + 18, nome, t["tinta"], 13)
        for j, (cid, _, _) in enumerate(colunas):
            v = celulas[(cid, lid)]
            tipo = "bom" if all(v) else "ruim" if not any(v) else "parcial"
            cor_txt = "#0b0b0b" if tipo == "parcial" else "#ffffff"
            pw, ph = min(88, lc - 10), 26
            px = x_cols + j * lc + (lc - pw) / 2
            s += f'<rect x="{px}" y="{y}" width="{pw}" height="{ph}" rx="13" fill="{t[tipo]}"/>\n'
            s += icone(px + 16, y + ph / 2, tipo, cor_txt)
            s += texto(px + 28, y + 17.5, de(v), cor_txt, 12.5, 600)
    y = topo + len(linhas) * passo
    s += f'<line x1="{col0}" y1="{y - 7}" x2="{larg - 28}" y2="{y - 7}" stroke="{t["base"]}"/>\n'
    s += texto(col0, y + 16, "Total", t["tinta"], 13, 600)
    for j, (cid, _, _) in enumerate(colunas):
        v = [ok for lid, _ in linhas for ok in celulas[(cid, lid)]]
        s += texto(x_cols + j * lc + lc / 2, y + 16, de(v), t["tinta"], 13, 600, "middle")
    ly, lx = y + 42, col0
    for tipo, nome in (("bom", "passou em todas as rodadas"), ("parcial", "passou em parte"), ("ruim", "não passou")):
        s += f'<rect x="{lx}" y="{ly - 11}" width="22" height="14" rx="7" fill="{t[tipo]}"/>\n'
        s += icone(lx + 11, ly - 4, tipo, "#0b0b0b" if tipo == "parcial" else "#ffffff", 1.6)
        s += texto(lx + 29, ly, nome, t["tinta2"], 12)
        lx += 44 + 6.6 * len(nome)
    desc = "; ".join(f"{nome}, {' '.join(filter(None, (l1, l2)))}: {de(celulas[(cid, lid)])}"
                     for lid, nome in linhas for cid, l1, l2 in colunas)
    return moldura(larg, alt, t, s, titulo, desc)


def tabela(t, colunas, destaque, grupos, rodape, titulo):
    """Quadro de resultados: uma linha por teste, uma coluna por modelo, o melhor valor de cada linha marcado.

    colunas: [(linha 1, linha 2)]. As `destaque` primeiras são os perfis do projeto e ficam dentro da moldura.
    grupos: [(categoria, [(teste, detalhe, valores, rótulos, "max" ou "min")])].
    O melhor valor é marcado em amarelo quando é de um perfil do projeto e em cinza quando é de outro modelo.
    Linha em que todos empatam fica sem marca.
    """
    larg, x_cat, x_nome, x_cols, alt_cab, passo = 960, 24, 128, 424, 86, 44
    lc = (larg - 24 - x_cols) / len(colunas)
    fundos, s, descs, y = "", "", [], alt_cab
    s += texto(x_nome, 60, "Teste", t["tinta"], 14, 600)
    s += texto(x_cols + destaque * lc / 2, 25, "MATUTA", t["tinta2"], 10.5, 700, "middle", 'letter-spacing="1.5"')
    for j, (l1, l2) in enumerate(colunas):
        cx = x_cols + j * lc + lc / 2
        s += texto(cx, 58, l1, t["tinta"], 14, 600, "middle") + texto(cx, 74, l2, t["tinta2"], 10, 400, "middle")
    for cat, linhas in grupos:
        for i, (nome, detalhe, valores, rotulos, sentido) in enumerate(linhas):
            s += (f'<line x1="{20 if i == 0 else x_nome - 10}" y1="{y}" x2="{larg - 20}" y2="{y}" '
                  f'stroke="{t["base"] if i == 0 else t["borda"]}"/>\n')
            if i == 0:
                for k, parte in enumerate(textwrap.wrap(cat, 14)):
                    s += texto(x_cat, y + 19 + k * 15, parte, t["tinta2"], 12)
            s += texto(x_nome, y + 27, nome, t["tinta"], 14, 500)
            s += texto(x_cols - 14, y + 27, detalhe, t["tinta2"], 11.5, 400, "end")
            validos = [v for v in valores if v is not None]
            melhor = (max if sentido == "max" else min)(validos) if sentido and len(set(validos)) > 1 else None
            tam = 15 if max(map(len, rotulos)) <= 8 else (12.5 if len(colunas) <= 5 else 11)
            for j, (v, r) in enumerate(zip(valores, rotulos)):
                eh = melhor is not None and v == melhor
                if eh:
                    fundos += (f'<rect x="{x_cols + j * lc}" y="{y}" width="{lc}" height="{passo}" '
                               f'fill="{t["dest"] if j < destaque else t["outro"]}"/>\n')
                s += texto(x_cols + j * lc + lc / 2, y + 28, r, t["tinta"], tam, 700 if eh else 400, "middle",
                           'style="font-variant-numeric: tabular-nums"')
            descs.append(f"{nome}: " + ", ".join(f"{c[0]} {r}" for c, r in zip(colunas, rotulos)))
            y += passo
    s += f'<line x1="20" y1="{y}" x2="{larg - 20}" y2="{y}" stroke="{t["base"]}"/>\n'
    moldura_dest = (f'<rect x="{x_cols}" y="35" width="{destaque * lc}" height="{y - 35}" fill="none" '
                    f'stroke="{t["traco"]}" stroke-width="2"/>\n')
    for k, linha in enumerate(rodape):
        s += texto(20, y + 26 + k * 17, linha, t["tinta2"], 11.5)
    return moldura(larg, y + 22 + 17 * len(rodape), t, fundos + s + moldura_dest, titulo, "; ".join(descs))


def pct(certas, total):
    return (100 * certas / total, f"{100 * certas / total:.0f}%") if total else (None, "—")


def quadro(gerais, placar, ambiente):
    """Monta as linhas do quadro: os perfis do projeto ao lado dos modelos originais."""
    perfis = [p for p in PERFIS if p in gerais]
    g = [gerais[p] for p in perfis]

    def linha(nome, detalhe, pares, sentido="max"):
        return (nome, detalhe, [v for v, _ in pares], [r for _, r in pares], sentido)

    def prog(filtro):
        pares = []
        for p in perfis:
            v = [ok for (c, tid), oks in placar.items() if c == PERFIS[p][3] and filtro(tid) for ok in oks]
            pares.append(pct(sum(v), len(v)))
        return pares

    def medida(chave, casas, sufixo):
        return [(x[chave], num(x[chave], casas, sufixo)) for x in g]

    cat = lambda c: [pct(x["categorias"][c]["certas"], x["categorias"][c]["total"]) if c in x["categorias"] else (None, "—") for x in g]
    ntar, rod = len(TAREFAS), rodadas(placar)
    grupos = [
        ("Resumo", [
            linha("Perguntas gerais", f"{g[0]['total']} perguntas", [pct(x["certas"], x["total"]) for x in g]),
            linha("Programação", f"{ntar} tarefas × {rod} rodadas", prog(lambda tid: True))]),
        ("Idioma", [
            linha("Raciocínio em português", "dos raciocínios", [pct(x["raciocinios_em_portugues"], x["raciocinios_medidos"]) for x in g]),
            linha("Resposta em português", "das respostas", [pct(x["respostas_em_portugues"], x["respostas_medidas"]) for x in g])]),
        ("Conhecimento", [linha("Fatos do Brasil e do mundo", "10 perguntas", cat("conhecimento"))]),
        ("Matemática", [linha("Contas do dia a dia", "10 perguntas", cat("contas"))]),
        ("Raciocínio", [linha("Problemas de lógica", "10 perguntas", cat("logica"))]),
        ("Confiabilidade", [
            linha("Admitir que não sabe", "10 armadilhas", cat("honestidade")),
            linha("Ficou sem responder", f"perguntas, de {g[0]['total']}", [(x["sem_resposta"], str(x["sem_resposta"])) for x in g], "min")]),
        ("Programação", [
            linha("Tarefas em Python", f"5 tarefas × {rod} rodadas", prog(lambda tid: TAREFAS[tid].endswith("Python"))),
            linha("Tarefas em JavaScript", f"5 tarefas × {rod} rodadas", prog(lambda tid: TAREFAS[tid].endswith("JavaScript")))]),
        ("Eficiência", [
            linha("Velocidade", "tokens por segundo", medida("tokens_por_segundo", 1, "")),
            linha("Tempo típico", "mediana por resposta", medida("segundos_mediana", 1, " s"), "min"),
            linha("Tempo médio", "média por resposta", medida("segundos_por_pergunta", 1, " s"), "min"),
            linha("Memória", "modelo carregado, em GB", medida("memoria_gb", 1, " GB"), "min")]),
    ]
    fichas = [ambiente["modelos"][PERFIS[p][0]] for p in perfis]
    grupos.append(("Ficha do modelo", [
        (nome, detalhe, [None] * len(perfis), rotulos, None) for nome, detalhe, rotulos in [
            ("Pesos", "formato e quantização", [("MLX " if f["executor"] == "mlx" else "GGUF ") + f["quantizacao"] for f in fichas]),
            ("Temperatura", "configurada no perfil", [num(f["temperatura"], 1) for f in fichas]),
            ("Janela de contexto", "tokens em uso", [f"{f['contexto_em_uso']:,}".replace(",", ".") if f.get("contexto_em_uso") else "—" for f in fichas]),
            ("Tamanho em disco", "informado pelo Ollama", [num(f["tamanho_gb"], 1, " GB") for f in fichas])]]))
    return [(PERFIS[p][1], PERFIS[p][2]) for p in perfis], sum(p in list(PERFIS)[:DO_PROJETO] for p in perfis), grupos


def rodape(ambiente, placar):
    m = ambiente["maquina"]
    return [f"Tudo medido nesta máquina: {m['chip']} ({m['modelo']}), {m['memoria_gb']} GB de RAM, macOS {m['macos']}, Ollama {m['ollama']}. "
            "O destaque marca o melhor valor de cada linha.",
            f"Perguntas gerais: raciocínio ligado, uma rodada, correção por critério fixo. Programação: sem raciocínio, {rodadas(placar)} rodadas, "
            "código executado contra testes ocultos."]


# Comparativo: o perfil do projeto na primeira coluna, em todas as linhas.
INDICADO = {"gerais": "pt-codigo", "programacao": "pt-codigo"}
# Outros modelos do comparativo: (chave em resultado.json, cabeçalho, linha de baixo do cabeçalho)
COMPARADOS = [("original", "qwen3.5:9b", "original, pesos MLX"),
              ("original-q4", "qwen3.5:9b-q4_K_M", "original, base do Matuta"),
              ("ornith", "ornith-1.5:9b", "outro modelo")]


def confronto(gerais, placar):
    """Linhas do comparativo: [(categoria, teste, [(valor, rótulo, nota)], "max" ou "min")]."""
    ger, cod = INDICADO["gerais"], INDICADO["programacao"]
    outros = [c for c in COMPARADOS if c[0] in gerais]
    nota_ger, nota_cod, rod = "", "", rodadas(placar)

    def gerais_de(p, f):
        return f(gerais[p])

    def linha(cat, teste, f, sentido="max", nota=nota_ger, perfil=ger):
        return (cat, teste, [(*gerais_de(perfil, f), nota)] + [(*gerais_de(c[0], f), "") for c in outros], sentido)

    def categoria(c):
        return lambda x: pct(x["categorias"][c]["certas"], x["categorias"][c]["total"]) if c in x["categorias"] else (None, "—")

    def prog(lingua):
        def de_um(p):
            v = [ok for (c, tid), oks in placar.items() if c == PERFIS[p][3] and TAREFAS[tid].endswith(lingua) for ok in oks]
            return pct(sum(v), len(v))
        return [(*de_um(cod), nota_cod)] + [(*de_um(c[0]), "") for c in outros]

    medida = lambda chave, casas, sufixo: (lambda x: (x[chave], num(x[chave], casas, sufixo)))
    linhas = [
        linha("Conhecimento", "Fatos do Brasil e do mundo, 10 perguntas", categoria("conhecimento")),
        linha("Matemática", "Contas do dia a dia, 10 perguntas", categoria("contas")),
        linha("Raciocínio lógico", "Problemas de lógica, 10 perguntas", categoria("logica")),
        linha("Confiabilidade", "Admitir que não sabe, 10 armadilhas", categoria("honestidade")),
        ("Programação", f"Python, 5 tarefas × {rod} rodadas", prog("Python"), "max"),
        ("Programação", f"JavaScript, 5 tarefas × {rod} rodadas", prog("JavaScript"), "max"),
        linha("Idioma do raciocínio", "Raciocínios em português",
              lambda x: pct(x["raciocinios_em_portugues"], x["raciocinios_medidos"])),
        linha("Rapidez", "Tempo típico por resposta, com raciocínio", medida("segundos_mediana", 1, " s"), "min"),
        linha("Memória", "Com o modelo carregado", medida("memoria_gb", 1, " GB"), "min"),
    ]
    return [("Matuta", PERFIS[cod][0])] + [(c[1], c[2]) for c in outros], linhas


# O quadro da versão atual: (cabeçalho, linha de baixo, chave em resultado.json, nome na prova de 20 tarefas)
ATUAIS = [("Matuta", "qwen3.5-pt-codigo", "pt-codigo-atual", "Matuta depois"),
          ("Qwen", "qwen3.5:9b-q4_K_M, a base do Matuta", "original-q4", "Qwen original"),
          ("Ornith", "ornith-1.5:9b, outro modelo", "ornith", "Ornith")]
FALTA = (None, "não fez")  # para um modelo que não está no placar-prova.json


def confronto_atual(gerais, prova, placar):
    """Linhas do quadro da versão atual, no mesmo formato de confronto().

    A linha da medição anterior é a única de código com os três modelos, e nela o Matuta é o de antes dos ajustes.
    """
    g = [gerais[chave] for _, _, chave, _ in ATUAIS]
    so, livre = ([prova.get(nome + forma) for *_, nome in ATUAIS] for forma in (" sem exemplos", " sem limite de formato"))
    casos = prova["Matuta depois com casos sugeridos"]

    def linha(cat, teste, pares, sentido="max", nota=""):
        return (cat, teste, [(*par, nota if i == 0 else "") for i, par in enumerate(pares)], sentido)

    def categoria(c):
        return [pct(x["categorias"][c]["certas"], x["categorias"][c]["total"]) for x in g]

    def medida(chave, casas, sufixo):
        return [(x[chave], num(x[chave], casas, sufixo)) for x in g]

    def prog(nome, chave):
        return linha("Programação", f"{nome}, 10 tarefas × 5 vezes", [pct(*x[chave]) if x else FALTA for x in so], nota="com /casos sim: " + pct(*casos[chave])[1])

    def anterior(perfil):
        v = [ok for (c, _), oks in placar.items() if c == PERFIS[perfil][3] for ok in oks]
        return pct(sum(v), len(v))
    return [(l1, l2) for l1, l2, *_ in ATUAIS], [
        prog("Python", "python"),
        prog("JavaScript", "javascript"),
        linha("Tamanho da resposta", "Pedido comum de código, em tokens", [(x["tokens_mediana"], f"{x['tokens_mediana']:,}".replace(",", ".")) if x else FALTA for x in livre], "min"),
        linha("Programação, medição anterior", f"{len(TAREFAS)} tarefas × {rodadas(placar)} vezes", [anterior(p) for p in ("pt-codigo", "original-q4", "ornith")], nota="versão de antes"),
        linha("Conhecimento", "Fatos do Brasil e do mundo, 10 perguntas", categoria("conhecimento")),
        linha("Matemática", "Contas do dia a dia, 10 perguntas", categoria("contas")),
        linha("Raciocínio lógico", "Problemas de lógica, 10 perguntas", categoria("logica")),
        linha("Confiabilidade", "Admitir que não sabe, 10 armadilhas", categoria("honestidade")),
        linha("Idioma do raciocínio", "Raciocínios em português", [pct(x["raciocinios_em_portugues"], x["raciocinios_medidos"]) for x in g]),
        linha("Rapidez", "Tempo típico por resposta, com raciocínio", medida("segundos_mediana", 1, " s"), "min"),
        linha("Memória", "Com o modelo carregado", medida("memoria_gb", 1, " GB"), "min"),
    ]


def comparativo(t, colunas, linhas, rodape, titulo):
    """Tabela de uma linha por teste, com a primeira coluna (o projeto) em destaque.

    O melhor valor de cada linha fica em negrito sobre fundo amarelo, se for do projeto, ou cinza, se for
    de outro modelo. Quando todos empatam, ninguém é marcado.
    """
    larg, x0, larg_rot, alt_cab, passo = 960, 20, 262, 58, 62
    lc = (larg - 2 * x0 - larg_rot) / len(colunas)
    xc = lambda j: x0 + larg_rot + j * lc
    alt = alt_cab + passo * len(linhas)
    fundos = f'<rect x="{xc(0)}" y="{x0}" width="{lc}" height="{alt_cab}" fill="{t["dest"]}"/>\n'
    s, descs = "", []
    for j, (l1, l2) in enumerate(colunas):
        tam = 14 if len(l1) <= 14 else 12.5
        s += texto(xc(j) + 14, x0 + 25, l1, t["tinta"], tam, 700) + texto(xc(j) + 14, x0 + 43, l2, t["tinta2"], 10.5)
    for i, (cat, teste, celulas, sentido) in enumerate(linhas):
        y = x0 + alt_cab + i * passo
        s += texto(x0 + 14, y + 26, cat, t["tinta"], 14, 700) + texto(x0 + 14, y + 45, teste, t["tinta2"], 12)
        validos = [v for v, _, _ in celulas if v is not None]
        melhor = (max if sentido == "max" else min)(validos) if len(set(validos)) > 1 else None
        for j, (v, rotulo, nota) in enumerate(celulas):
            eh = melhor is not None and v == melhor
            if eh:
                fundos += f'<rect x="{xc(j)}" y="{y}" width="{lc}" height="{passo}" fill="{t["dest"] if j == 0 else t["outro"]}"/>\n'
            s += texto(xc(j) + 14, y + 26, rotulo, t["tinta"], 15, 700 if eh else 400, extra='style="font-variant-numeric: tabular-nums"')
            if nota:
                s += texto(xc(j) + 14, y + 45, nota, t["tinta2"], 10.5)
        descs.append(f"{cat}, {teste}: " + ", ".join(f"{c[0]} {r}" for c, (_, r, _) in zip(colunas, celulas)))
    grade_ = "".join(f'<line x1="{x0}" y1="{x0 + alt_cab + i * passo}" x2="{larg - x0}" y2="{x0 + alt_cab + i * passo}" stroke="{t["borda"]}"/>\n'
                     for i in range(len(linhas)))
    grade_ += "".join(f'<line x1="{xc(j)}" y1="{x0}" x2="{xc(j)}" y2="{x0 + alt}" stroke="{t["borda"]}"/>\n' for j in range(len(colunas)))
    grade_ += f'<rect x="{x0}" y="{x0}" width="{larg - 2 * x0}" height="{alt}" fill="none" stroke="{t["base"]}"/>\n'
    for k, l in enumerate(rodape):
        s += texto(x0, x0 + alt + 24 + k * 17, l, t["tinta2"], 11.5)
    return moldura(larg, x0 + alt + 20 + 17 * len(rodape), t, fundos + grade_ + s, titulo, "; ".join(descs))


def rodape_comparativo(ambiente, placar):
    m = ambiente["maquina"]
    return [f"Tudo medido nesta máquina: {m['chip']} ({m['modelo']}), {m['memoria_gb']} GB de RAM, macOS {m['macos']}, Ollama {m['ollama']}. "
            "O destaque marca o melhor valor de cada linha.",
            f"Perguntas gerais com o raciocínio ligado, uma rodada. Programação sem raciocínio, {rodadas(placar)} rodadas por modelo."]


def rodape_atual(ambiente, placar):
    return [rodape_comparativo(ambiente, placar)[0], "Prova nova de programação sem raciocínio, em tarefas que não serviram para ajustar nada. "
            "Perguntas gerais com o raciocínio ligado, uma rodada.",
            "Na linha da medição anterior, o Matuta é o de antes dos ajustes."]


def figuras(t, gerais, placar, tempos, pico, ambiente, prova):
    cfgs = [c for c in CONFIGS if any(cc == c for cc, _ in placar)]
    return {
        "atual": comparativo(t, *confronto_atual(gerais, prova, placar), rodape_atual(ambiente, placar), "A versão atual do Matuta ao lado do Qwen e do Ornith"),
        "comparativo": comparativo(t, *confronto(gerais, placar), rodape_comparativo(ambiente, placar), "Matuta ao lado dos modelos originais e do Ornith"),
        "quadro": tabela(t, *quadro(gerais, placar, ambiente), rodape(ambiente, placar), "Matuta, os modelos originais e o Ornith, teste a teste"),
        "grade": grade(t, "Programação, tarefa a tarefa", "Rodadas aprovadas, sem raciocínio (o menu usa semente fixa, por isso uma rodada)",
                       [(c, CONFIGS[c][1], CONFIGS[c][2]) for c in cfgs], list(TAREFAS.items()), placar, 300),
    }


def tabelas(gerais, placar, tempos, pico, ambiente, prova):
    """Os mesmos números das figuras, em Markdown: {nome: tabela}."""
    def tabela_md(cab, linhas):
        return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(l) + " |" for l in linhas])

    colunas, _, grupos = quadro(gerais, placar, ambiente)
    perfis = [p for p in PERFIS if p in gerais]
    nomes = [f"`{PERFIS[p][0]}`" + (" original" if p.startswith("original") else "") for p in perfis]
    saida = {"quadro": tabela_md(["Categoria", "Teste", *nomes],
                                 [[cat if i == 0 else "", f"{nome} ({det})", *rot] for cat, linhas in grupos
                                  for i, (nome, det, _, rot, _) in enumerate(linhas)])}
    for nome, (cols, linhas_c) in (("atual", confronto_atual(gerais, prova, placar)), ("comparativo", confronto(gerais, placar))):
        saida[nome] = tabela_md(["Teste", *[f"{l1} ({l2})" for l1, l2 in cols]],
                                [[f"**{cat}**: {teste}", *[r + (f" ({nota})" if nota else "") for _, r, nota in cel]]
                                 for cat, teste, cel, _ in linhas_c])
    textos = {}
    for bruto in sorted((RAIZ / "testes/gerais/respostas").glob("*.json")):
        textos.update({r["id"]: r["pergunta"] for r in json.loads(bruto.read_text(encoding="utf-8"))})
    um_a_um = {"pt-codigo-atual": "Matuta, versão atual", "pt-codigo": "Matuta, versão anterior",
               **{p: nome for p, nome in zip(perfis, nomes) if p != "pt-codigo"}}
    q = {p: {x["id"]: x for x in gerais[p]["perguntas"]} for p in um_a_um}
    marca = lambda x: "—" if x is None else "✅" if x["ok"] else "❌ sem resposta" if x["sem_resposta"] else "❌"
    saida["gerais"] = tabela_md(["", "Pergunta", *um_a_um.values()],
          [[qid, textos.get(qid, ""), *[marca(q[p].get(qid)) for p in um_a_um]] for qid in q["pt-codigo"]]
          + [["", "**Total**", *[f"{gerais[p]['certas']} de {gerais[p]['total']}" for p in um_a_um]]])
    cfgs = [c for c in CONFIGS if any(cc == c for cc, _ in placar)]
    aprov = {c: [ok for (cc, _), v in placar.items() if cc == c for ok in v] for c in cfgs}
    cab = [f"`{CONFIGS[c][3]}`" + ("" if CONFIGS[c][2] == "direto" else ", " + CONFIGS[c][2]) for c in cfgs]
    saida["programacao"] = tabela_md(["Tarefa", *cab],
          [[nome.replace(" · ", " (") + ")", *[de(placar[(c, tid)]) for c in cfgs]] for tid, nome in TAREFAS.items()]
          + [["**Total**", *[de(aprov[c]) for c in cfgs]],
             ["Tempo médio por resposta", *[num(sum(tempos[c]) / len(tempos[c]), 1, " s") for c in cfgs]],
             ["Memória (modelo carregado)", *[num(pico.get(c), 1, " GB") for c in cfgs]]])
    return saida


def atualizar_resultados(tabs):
    """Troca, em docs/resultados.md, o que está entre <!-- tabela:NOME --> e <!-- fim --> pela tabela de mesmo nome."""
    caminho = RAIZ / "docs" / "resultados.md"
    texto = caminho.read_text(encoding="utf-8")
    for nome, tab in tabs.items():
        bloco = f"<!-- tabela:{nome} -->\n{tab}\n<!-- fim -->"
        texto, n = re.subn(rf"<!-- tabela:{nome} -->\n.*?<!-- fim -->", lambda m: bloco, texto, flags=re.S)
        print(f"resultados.md: tabela {nome}", "atualizada" if n else "sem marcador")
    caminho.write_text(texto, encoding="utf-8")


def terminal(linhas, titulo="ia — zsh", rotulo="Terminal: o comando ia mostrando o pensamento em português e a resposta"):
    """Desenha uma captura de terminal. Cada linha é (estilo, texto); estilos: cmd, cinza, forte, normal."""
    cores = {"cmd": "#e6e6e6", "cinza": "#8b949e", "forte": "#ffffff", "normal": "#d7dde3"}
    larg, lh, x, y0 = 960, 21, 28, 70
    alt = y0 + lh * len(linhas) + 20
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" role="img" '
         f'aria-label="{escape(rotulo)}" font-family=\'{MONO}\'>\n'
         f'<rect width="{larg}" height="{alt}" rx="10" fill="#161b22"/>\n'
         f'<rect width="{larg}" height="38" rx="10" fill="#21262d"/><rect y="28" width="{larg}" height="10" fill="#21262d"/>\n'
         '<circle cx="24" cy="19" r="6" fill="#ff5f57"/><circle cx="44" cy="19" r="6" fill="#febc2e"/>'
         '<circle cx="64" cy="19" r="6" fill="#28c840"/>\n'
         f'<text x="{larg / 2}" y="24" fill="#8b949e" font-size="12.5" text-anchor="middle" font-family=\'{FONTE}\'>{escape(titulo)}</text>\n')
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
            linhas.append(("cmd", bruto)); estilo = "normal"; continue
        if bruto.startswith("Você › "):
            linhas.append(("forte", bruto)); estilo = "normal"; continue
        if bruto.startswith(("💭", "Raciocínio › ")):
            estilo = "cinza"
        if bruto.startswith("Qwen › "):
            estilo = "normal"
        if bruto.startswith("Resposta:"):
            linhas.append(("forte", bruto)); estilo = "normal"; continue
        if bruto.startswith("(") and bruto.endswith(")"):
            linhas.append(("cinza", bruto)); continue
        for parte in (textwrap.wrap(bruto, largura, subsequent_indent="  " if bruto[:1] in "-*0123456789" else "") or [""]):
            linhas.append((estilo, parte))
    return linhas


CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def emoldurar_png(nome, svg):
    """Dá margem e papel suave para o PNG funcionar bem nos temas claro e escuro do GitHub (inclusive no celular)."""
    m = re.search(r'width="(\d+)" height="(\d+)"', svg)
    w, h = int(m.group(1)), int(m.group(2))
    if nome == "capa":
        return svg, w, h
    papel, borda, px, py = "#fcfbf7", "#e0dac8", 28, 24
    # troca o fundo branco interno pelo mesmo tom do cartão e remove o wrapper externo <svg>...</svg>
    corpo = re.sub(r'^<svg[^>]*>\n?', "", svg).removesuffix("</svg>\n").removesuffix("</svg>")
    corpo = corpo.replace(f'<rect width="{w}" height="{h}" fill="#ffffff"/>', "", 1)
    nw, nh = w + 2 * px, h + 2 * py
    novo = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {nw} {nh}" width="{nw}" height="{nh}" '
            f'font-family=\'{FONTE}\'>\n'
            f'<rect width="{nw}" height="{nh}" fill="{papel}"/>\n'
            f'<rect x="0.75" y="0.75" width="{nw - 1.5}" height="{nh - 1.5}" fill="none" stroke="{borda}" stroke-width="1.5"/>\n'
            f'<g transform="translate({px},{py})">\n{corpo}\n</g>\n</svg>\n')
    return novo, nw, nh


def exportar_pngs(figuras_claras):
    """Renderiza os painéis do README em PNG 2x (Retina) para compatibilidade total no app GitHub Mobile."""
    if not CHROME.is_file():
        print("aviso: Chrome não encontrado, pulando geração de PNGs")
        return
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        for nome, svg in figuras_claras.items():
            svg_png, w, h = emoldurar_png(nome, svg)
            arq_svg = pasta / f"{nome}.svg"
            arq_svg.write_text(svg_png, encoding="utf-8")
            subprocess.run([
                str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", f"--window-size={w},{h}",
                f"--screenshot={IMG / f'{nome}.png'}", arq_svg.as_uri(),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    resultados = carregar()
    if "--tabelas" in sys.argv:
        return print("\n\n".join(f"{nome.upper()}\n{tab}" for nome, tab in tabelas(*resultados).items()))
    if "--resultados" in sys.argv:
        return atualizar_resultados(tabelas(*resultados))
    IMG.mkdir(parents=True, exist_ok=True)
    vitrine_clara = None
    for nome, t in TEMAS.items():
        scores = json.loads((RAIZ / "testes/programacao/placar-gemma.json").read_text(encoding="utf-8"))
        v = vitrine.figuras(t, RAIZ, resultados[0], scores)
        v.update(comparison_charts(t, RAIZ, resultados[0], scores))
        if nome == "claro":
            vitrine_clara = v
        for figura, svg in (figuras(t, *resultados) | v).items():
            (IMG / f"{figura}-{nome}.svg").write_text(svg, encoding="utf-8")
    if vitrine_clara:
        exportar_pngs(vitrine_clara)
    captura = RAIZ / "docs" / "captura-ia.txt"
    if captura.exists():
        (IMG / "terminal.svg").write_text(terminal(captura_para_linhas(captura)), encoding="utf-8")
    captura = RAIZ / "docs" / "captura-menu.txt"
    if captura.exists():
        svg = terminal(captura_para_linhas(captura), "ollama run qwen3.5-pt-codigo",
                       "Terminal: o menu de programação mostrando o raciocínio em português antes da resposta")
        (IMG / "terminal-menu.svg").write_text(svg, encoding="utf-8")
    print("imagens em", IMG.relative_to(RAIZ))


if __name__ == "__main__":
    main()
