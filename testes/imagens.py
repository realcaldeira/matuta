"""Desenha as imagens do README a partir dos arquivos de medição: python3 testes/imagens.py"""
import csv
import json
from pathlib import Path
import statistics
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
TEMAS = dict(
    claro=dict(fundo="#f8f7f1", texto="#1c2726", apoio="#445659", linha="#75848b", trilho="#e6e7df",
               antes="#75848b", depois="#087968", auto="#f7c948", contorno="#a47904", erro="#b3261e", faixa="#efeee6"),
    escuro=dict(fundo="#101820", texto="#f0f6fc", apoio="#bac6d0", linha="#8b9bab", trilho="#293740",
                antes="#8b9bab", depois="#52d4b8", auto="#f7c948", contorno="#f7c948", erro="#ff8a80", faixa="#18242e"),
)


def numero(valor, casas=2):
    return f"{valor:.{casas}f}".replace(".", ",")


def texto(x, y, conteudo, cor, tamanho, peso=600, ancora="start"):
    return (f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tamanho}" font-weight="{peso}" '
            f'text-anchor="{ancora}">{escape(conteudo)}</text>')


def pagina(tema, altura, titulo, descricao, corpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{altura}" viewBox="0 0 960 {altura}" role="img" '
            f'aria-labelledby="t d" font-family="system-ui, -apple-system, sans-serif">\n'
            f'<title id="t">{escape(titulo)}</title>\n<desc id="d">{escape(descricao)}</desc>\n'
            f'<rect width="960" height="{altura}" rx="22" fill="{tema["fundo"]}"/>\n' + "\n".join(corpo) + "\n</svg>\n")


def barra(tema, x, y, largura, parte, cor, contorno=False):
    borda = f' stroke="{tema["contorno"]}"' if contorno else ""
    return [f'<rect x="{x}" y="{y}" width="{largura}" height="16" rx="5" fill="{tema["trilho"]}"/>',
            f'<rect x="{x}" y="{y}" width="{largura * parte:.1f}" height="16" rx="5" fill="{cor}"{borda}/>']


def resumo(dados):
    """Mediana das rodadas, por versão: acertos, tempo total, pico de memória em GB e cada pedido."""
    saida = {}
    for nome, voltas in dados["rodadas"].items():
        pedidos = []
        for indice in range(len(dados["pedidos"])):
            medidas = [volta["pedidos"][indice] for volta in voltas]
            pedidos.append(dict(medidas[0], segundos=statistics.median(m["segundos"] for m in medidas),
                                certo=not any(m["motivo"] for m in medidas)))
        saida[nome] = dict(pedidos=pedidos, certos=sum(p["certo"] for p in pedidos),
                           segundos=statistics.median(sum(p["segundos"] for p in v["pedidos"]) for v in voltas),
                           memoria=statistics.median(v["pico_de_memoria"] for v in voltas) / 1e9)
    return saida


def comparacao(tema, titulo, subtitulo, descricao, total, linhas, rodape, colunas):
    """Uma linha por configuração e uma barra por medida. `linhas` é (nome, cor, [(valor, rótulo, parte da barra)])."""
    corpo = [texto(32, 40, "MATUTA    /    RUST   +   METAL", tema["apoio"], 15, 700),
             texto(928, 40, subtitulo, tema["apoio"], 15, 600, "end"),
             texto(32, 90, titulo, tema["texto"], 32),
             f'<path d="M32 116H928" stroke="{tema["linha"]}" stroke-opacity=".45"/>',
             texto(32, 150, "Configuração", tema["apoio"], 17)]
    inicio, passo = 300, 628 // len(colunas)
    for i, coluna in enumerate(colunas):
        corpo.append(texto(inicio + i * passo, 150, coluna, tema["apoio"], 17))
    for n, (nome, cor, medidas) in enumerate(linhas):
        y = 192 + n * 48
        corpo.append(texto(32, y, nome, tema["texto"], 19))
        for i, (rotulo, parte) in enumerate(medidas):
            x = inicio + i * passo
            corpo += barra(tema, x, y - 14, passo - 110, parte, tema[cor], cor == "auto")
            corpo.append(texto(x + passo - 24, y, rotulo, tema["texto"], 18, 700, "end"))
    altura = 192 + len(linhas) * 48 + 20 * len(rodape) + 8
    for n, frase in enumerate(rodape):
        corpo.append(texto(32, 192 + len(linhas) * 48 + 20 * n - 2, frase, tema["apoio"], 14, 400))
    return pagina(tema, altura, titulo, descricao, corpo)


def memoria(tema, medidas):
    nomes = dict(antes=("Antes", "antes"), depois=("Depois · econômico", "depois"), automatico=("Depois · automático", "auto"))
    total = len(medidas["antes"]["pedidos"])
    maior_tempo = max(m["segundos"] for m in medidas.values())
    maior_memoria = max(m["memoria"] for m in medidas.values())
    linhas = [(rotulo, cor, [(f'{medidas[v]["certos"]} de {total}', medidas[v]["certos"] / total),
                             (f'{numero(medidas[v]["segundos"], 1)} s', medidas[v]["segundos"] / maior_tempo),
                             (f'{numero(medidas[v]["memoria"])} GB', medidas[v]["memoria"] / maior_memoria)])
              for v, (rotulo, cor) in nomes.items()]
    descricao = "; ".join(f"{rotulo}: " + ", ".join(r for r, _ in m) for rotulo, _, m in linhas) + "."
    return comparacao(tema, "Matuta em um Mac de 16 GB", "9B  •  Apple M6  •  16 pedidos", descricao, total, linhas,
                      ["Mediana de 3 rodadas. Memória: pico residente do motor. Dados em testes/verificados.json."],
                      ["Acertos", "Tempo total", "Pico de memória"])


def pedidos(tema, dados, medidas):
    antes, depois = medidas["antes"], medidas["depois"]
    total = len(dados["pedidos"])
    corpo = [texto(32, 40, "MATUTA    /    PROVA COM EXECUÇÃO", tema["apoio"], 15, 700),
             texto(928, 40, "modo econômico  •  mediana de 3 rodadas", tema["apoio"], 15, 600, "end"),
             texto(32, 90, f'De {antes["certos"]} para {depois["certos"]} acertos em {total}', tema["texto"], 32),
             f'<path d="M32 116H928" stroke="{tema["linha"]}" stroke-opacity=".45"/>',
             texto(32, 148, "Pedido", tema["apoio"], 17), texto(360, 148, "Antes", tema["apoio"], 17),
             texto(590, 148, "Depois", tema["apoio"], 17)]
    y = 180
    for indice, nome in enumerate(dados["nomes"]):
        if indice + 1 == dados["novos_a_partir_de"]:
            corpo.append(texto(32, y + 2, "Pedidos novos, sem regra escrita para eles", tema["apoio"], 14, 700))
            y += 30
        if indice % 2 == 0:
            corpo.append(f'<rect x="24" y="{y - 21}" width="912" height="31" rx="6" fill="{tema["faixa"]}"/>')
        corpo.append(texto(32, y, nome, tema["texto"], 17, 500))
        for x, versao in ((360, antes), (590, depois)):
            p = versao["pedidos"][indice]
            corpo.append(texto(x, y, "✓ certo" if p["certo"] else "✗ errou", tema["depois" if p["certo"] else "erro"], 17, 700))
            corpo.append(texto(x + 150, y, f'{numero(p["segundos"])} s', tema["texto"], 16, 500, "end"))
            nota = "sem o modelo" if not p["chamadas"] else "avisou" if not p["certo"] and p["avisou"] else ""
            if nota:
                corpo.append(texto(x + 164, y, nota, tema["apoio"], 14, 400))
        y += 31
    corpo += [f'<path d="M32 {y - 8}H928" stroke="{tema["linha"]}" stroke-opacity=".45"/>',
              texto(32, y + 24, "Total", tema["texto"], 19, 700)]
    for x, versao in ((360, antes), (590, depois)):
        corpo.append(texto(x, y + 24, f'{versao["certos"]} de {total}', tema["texto"], 19, 700))
        corpo.append(texto(x + 150, y + 24, f'{numero(versao["segundos"], 1)} s', tema["texto"], 17, 700, "end"))
    corpo.append(texto(32, y + 54, "Certo é conteúdo e formato. O código em Java e JavaScript foi executado contra casos de teste.",
                       tema["apoio"], 14, 400))
    descricao = "; ".join(f'{nome}: antes {"certo" if a["certo"] else "errou"}, depois {"certo" if d["certo"] else "errou"}'
                          for nome, a, d in zip(dados["nomes"], antes["pedidos"], depois["pedidos"])) + "."
    return pagina(tema, y + 74, f'Antes e depois em {total} pedidos', descricao, corpo)


def cascade(tema):
    with open(RAIZ / "testes" / "cascade-3.csv", encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    nomes = {"Matuta econômico": ("Matuta", "antes"), "Matuta com instrução adicional": ("Matuta + instrução", "depois"),
             "Cascade MLX TCQ 1,75 bit": ("Cascade-3", "auto"), "Cascade com instruções Matuta": ("Cascade-3 + instr.", "auto")}
    medidas = []
    for original, (rotulo, cor) in nomes.items():
        grupo = [l for l in linhas if l["Configuração"] == original]
        medidas.append((rotulo, cor, sum(l["Conteúdo e formato"] == "Passou" for l in grupo), len(grupo),
                        sum(float(l["Tempo em segundos"].replace(",", ".")) for l in grupo)))
    maior = max(m[4] for m in medidas)
    barras = [(r, c, [(f"{a} de {n}", a / n), (f"{numero(s, 1)} s", s / maior)]) for r, c, a, n, s in medidas]
    descricao = "; ".join(f"{r}: {a} de {n} acertos em {numero(s, 1)} segundos" for r, _, a, n, s in medidas) + "."
    return comparacao(tema, "Matuta e o Cascade-3 da NVIDIA", "Apple M6 16 GB  •  8 pedidos  •  1 rodada", descricao, 8, barras,
                      ["Medido em 27/12/2026 com o ChatGPT (Codex), antes das mudanças acima. Os roteiros dessa medição",
                       "não ficaram no repositório; as respostas estão em testes/cascade-3.csv."], ["Acertos", "Tempo total"])


def main():
    dados = json.loads((RAIZ / "testes" / "verificados.json").read_text(encoding="utf-8"))
    medidas = resumo(dados)
    for nome, tema in TEMAS.items():
        for arquivo, desenho in (("memoria", memoria(tema, medidas)), ("verificados", pedidos(tema, dados, medidas)),
                                 ("cascade", cascade(tema))):
            (RAIZ / "docs" / "img" / f"{arquivo}-{nome}.svg").write_text(desenho, encoding="utf-8")


if __name__ == "__main__":
    main()
