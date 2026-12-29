import csv
import json
import statistics

from desenho import AMARELO as GOLD, NANQUIM as INK, moldura as frame, texto as text

WIDTH = 760
MODES = [
    ("Gemma · Ollama", "Matuta Gemma sem exemplos"),
    ("Gemma · Rust", "Matuta Gemma Rust sem exemplos"),
    ("Gemma · casos", "Matuta Gemma com casos sugeridos"),
    ("Anterior", "Matuta depois sem exemplos"),
    ("Anterior · casos", "Matuta depois com casos sugeridos"),
    ("Ornith", "Ornith sem exemplos"),
    ("Qwen original", "Qwen original sem exemplos"),
]


def number(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


class Panel:
    def __init__(self, theme, title, tag, subtitle):
        self.theme = theme
        self.title = title
        self.body = ""
        self.labels = []
        self.box(0, 1, 7, 27, GOLD, 2)
        self.label(17, 23, title, 24, 750)
        self.label(WIDTH, 21, tag, 14, 650, "end", "tinta2")
        self.label(0, 54, subtitle, 16, 450, color="tinta2")
        self.rule(73)

    def label(self, x, y, value, size=16, weight=500, anchor="start", color="tinta"):
        self.labels.append(str(value))
        self.body += text(x, y, str(value), self.theme.get(color, color), size, weight, anchor,
                          'style="font-variant-numeric:tabular-nums"')

    def box(self, x, y, width, height, color, radius=4):
        fill = self.theme.get(color, color)
        self.body += f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>\n'

    def rule(self, y):
        self.box(0, y, WIDTH, 1, "borda", 0)

    def section(self, y, title, note=""):
        self.label(0, y, title, 18, 700)
        self.label(WIDTH, y, note, 14, 500, "end", "tinta2")

    def rows(self, y, headings, positions, rows, highlight=(), step=37):
        for i, (title, x) in enumerate(zip(headings, positions)):
            self.label(x, y, title, 14, 650, "middle" if i else "start", "tinta2")
        self.rule(y + 10)
        for index, row in enumerate(rows):
            y += step
            active = index in highlight
            if active:
                self.box(0, y - step + 12, WIDTH, step - 3, "dest")
            for i, (value, x) in enumerate(zip(row, positions, strict=True)):
                self.label(x, y, value, 16, 700 if active or not i else 480, "middle" if i else "start")
        return y

    def finish(self, y, *notes):
        self.rule(y + 20)
        for i, note in enumerate(notes):
            self.label(0, y + 46 + i * 21, note, 14.5, 450, color="tinta2")
        return frame(WIDTH, y + 26 + len(notes) * 21 + 9, self.theme, self.body, self.title,
                     " · ".join(v for v in self.labels if v))


def review(theme, data):
    rows = data["replay"]
    total = sum(row["total"] for row in rows.values())
    before, after, flagged, lost = [sum(row[key] for row in rows.values())
                                   for key in ("before", "after", "flagged_errors", "regressions")]
    panel = Panel(theme, "JavaScript antes e depois", "GEMMA 4 12B  /  REAVALIAÇÃO",
                  f"{total} respostas gravadas · 10 tarefas × 5 rodadas × 2 motores · sem nova geração")
    panel.box(0, 95, WIDTH, 87, "dest", 8)
    panel.label(19, 133, f"{before} → {after}", 35, 780)
    panel.label(20, 161, "acertos em 100", 16, 600)
    panel.label(275, 133, f"+{after - before}", 35, 780)
    panel.label(276, 161, "respostas corrigidas", 16, 600)
    panel.label(563, 133, lost, 35, 780)
    panel.label(564, 161, "regressões", 16, 600)
    for i, (engine, row) in enumerate(rows.items()):
        y = 223 + i * 105
        panel.label(0, y + 27, engine, 20, 700)
        for j, (key, title) in enumerate([("before", "Antes"), ("after", "Depois")]):
            top = y + j * 35
            n = row[key]
            panel.label(112, top + 9, title, 16, 650 if j else 450)
            panel.box(180, top - 8, 413, 21, "outro")
            panel.box(180, top - 8, round(413 * n / row["total"], 1), 21, GOLD if j else "base")
            panel.label(612, top + 9, f"{n}/{row['total']}", 16, 650)
            panel.label(WIDTH, top + 10, f"{n / row['total']:.0%}", 19, 750, "end")
    return panel.finish(396, f"O ajuste de nomes recuperou {after - before} respostas. Outras {flagged} foram sinalizadas e continuam incorretas.",
                        "O resultado mede a revisão das mesmas respostas. O ganho em pedidos inéditos ainda é desconhecido.")


def validation(theme, data):
    panel = Panel(theme, "Respostas e testes locais", "APPLE M6  /  16 GB",
                  "Gemma 4 12B no Ollama · uma execução por pedido · raciocínio automático")
    rows = []
    for title, row in zip(("Quanto é 2 + 2?", "Comparação de objetos", "Conversão de chaves"), data["live_ollama"], strict=True):
        rows.append((title, len(row["tokens"]), sum(row["tokens"]), number(row["seconds"], 2) + " s",
                     "Correta" if row["passed"] else "Falhou"))
    y = panel.rows(105, ("Pedido", "Gerações", "Tokens", "Tempo", "Resposta"),
                   (10, 326, 449, 563, 695), rows, step=40)
    panel.label(0, y + 36, "Modelo carregado na soma. O tempo da comparação de objetos inclui a segunda tentativa.", 15, 450, color="tinta2")
    panel.rule(y + 60)
    checks = data["checks"]
    panel.section(y + 98, f"{sum(checks.values())} verificações sem falhas", "Versão " + data["revision"])
    for i, (key, title) in enumerate([("python", "Testes Python"), ("grading", "Corretor de código"),
                                       ("criteria", "Critérios gerais"), ("rust", "Testes Rust")]):
        x = i * 193
        panel.box(x, y + 118, 181, 80, "dest", 6)
        panel.label(x + 90, y + 155, checks[key], 30, 750, "middle")
        panel.label(x + 90, y + 181, title, 15, 600, "middle")
    return panel.finish(y + 205, "As verificações avaliam o software. Os três pedidos acima são uma amostra do comportamento do modelo.")


def programming(theme, scores):
    panel = Panel(theme, "Programação por linguagem", "PROVA ORIGINAL",
                  "20 tarefas · acertos em testes ocultos · tokens e tempo por resposta em medianas")
    headers = ("Configuração", "Acertos", "Python", "JavaScript", "Tokens", "Tempo", "tok/s")
    columns = (9, 231, 326, 435, 539, 634, 722)
    y = 110
    for title, modes in [("Com formato definido", MODES),
                         ("Pedido livre", [(name, key.replace("sem exemplos", "sem limite de formato"))
                                            for name, key in MODES if key.endswith("sem exemplos")])]:
        rows = []
        for label, key in modes:
            item = scores[key]
            n = item["total"]
            rows.append((label, f"{item['certas']}/{n}", f"{item['py']}/{n//2}", f"{item['js']}/{n//2}",
                         int(item["tokens"] + .5), number(item["segundos"]) + " s", number(item["tokens_por_segundo"])))
        panel.section(y, title, f"{n} pedidos por configuração")
        y = panel.rows(y + 32, headers, columns, rows, (0, 1, 2) if n == 100 else (0, 1)) + 54
    return panel.finish(y - 49, "Em “casos”, a solução de referência escolheu os exemplos. Isso favorece o resultado.",
                        "Rodadas em dias diferentes. O Ollama usou aceleração por repetição no teste do Ornith.")


def task_grid(theme, scores):
    panel = Panel(theme, "Acertos por tarefa", "PROVA ORIGINAL  /  5 RODADAS",
                  "Cada célula mostra de 0 a 5 acertos. A cor mais forte indica mais respostas corretas.")
    groups = (("Gemma 4 12B", 3), ("Matuta anterior", 2), ("Originais", 2))
    start, step = 179, 83
    x = start
    for i, (name, span) in enumerate(groups):
        panel.box(x, 89, span * step - 4, 32, "dest" if i == 0 else "outro")
        panel.label(x + span * step / 2 - 2, 111, name, 15, 700, "middle")
        x += step * span
    values = [scores[key] for _, key in MODES]
    centers = [start + 39 + step * i for i in range(7)]
    for x, label in zip(centers, ("Ollama", "Rust", "Casos", "Direto", "Casos", "Ornith", "Qwen")):
        panel.label(x, 145, label, 14, 650, "middle")
    palette = ("outro", "#f9efd7", "#f8e8bd", "#f9df96", "#f9d66a", GOLD)
    keys = sorted(values[0]["tarefas"], key=lambda v: int(v[1:].split("_")[0]))
    y = 146
    for i, key in enumerate(keys):
        if i in (0, 10):
            y += 29
            panel.label(0, y, "PYTHON" if not i else "JAVASCRIPT", 14, 700, color="tinta2")
        y += 30
        panel.label(0, y, f"{i + 1:02d}   {key.split('_')[1]}", 15)
        for x, item in zip(centers, values):
            value = item["tarefas"][key]
            panel.box(x - 39, y - 18, 78, 26, palette[value])
            panel.label(x, y + 1, value, 16, 700, "middle", INK if value else "tinta2")
    y += 44
    panel.label(0, y, "Total em 100", 17, 700)
    for x, item in zip(centers, values):
        panel.label(x, y, item["certas"], 19, 750, "middle")
    return panel.finish(y, "Casos confirmados pela solução de referência. A prova original precede a revisão de JavaScript.")


def general(theme, results):
    panel = Panel(theme, "Perguntas gerais", "40 PERGUNTAS  /  MODELO",
                  "Raciocínio ligado · quatro categorias de 10 perguntas · tempo mediano por resposta")
    models = [results[k] for k in ("gemma", "pt-codigo-atual", "original-q4", "ornith")]
    rows = [(title, *[r["categorias"][key]["certas"] for r in models]) for key, title in (
        ("conhecimento", "Conhecimento"), ("contas", "Contas"), ("logica", "Lógica"), ("honestidade", "Admitir que não sabe"))]
    rows.extend([("Acertos em 40", *[r["certas"] for r in models]),
                 ("Raciocínio em português", *[f"{r['raciocinios_em_portugues']}/{r['raciocinios_medidos']}" for r in models]),
                 ("Sem resposta", *[r["sem_resposta"] for r in models]),
                 ("Tempo", *[number(r["segundos_mediana"]) + " s" for r in models])])
    y = panel.rows(108, ("Medida", "Gemma", "Anterior", "Qwen", "Ornith"), (9, 318, 444, 571, 699), rows, (4,), 39)
    return panel.finish(y, "A proporção em português considera apenas os raciocínios que puderam ser medidos.")


def gains(theme, scores):
    panel = Panel(theme, "Quanto o Gemma avançou?", "PROGRAMAÇÃO  /  20 TAREFAS",
                  "Ganho sobre o Matuta anterior em pontos percentuais · barras mostram intervalos de 95%")
    comparisons = [(0, 3, "Ollama", 6, 42, .035), (1, 3, "Rust", 6, 43, .031), (2, 4, "Com casos", 4, 47, .041)]
    for i, label in enumerate(("Forma", "Acertos", "Ganho", "IC 95%", "p")):
        panel.label((0, 151, 271, 531, 702)[i], 107, label, 15, 650, color="tinta2")
    for i, (new, old, label, lower, upper, p) in enumerate(comparisons):
        y = 153 + i * 58
        before, after = [scores[MODES[k][1]]["certas"] for k in (old, new)]
        gain = after - before
        panel.label(0, y, label, 17, 650)
        panel.label(143, y, f"{before} → {after}", 17)
        panel.label(261, y, f"+{gain} pp", 17, 750)
        panel.box(356, y - 8, 228, 5, "outro")
        panel.box(356 + lower * 4.56, y - 9, (upper - lower) * 4.56, 7, "tinta")
        panel.box(348 + gain * 4.56, y - 14, 16, 17, GOLD, 8)
        panel.label(600, y, f"+{lower} a +{upper}", 15)
        panel.label(WIDTH, y, number(p, 3), 16, 500, "end")
    return panel.finish(279, "O primeiro resultado foi 72/100. A instrução sobre manter nomes mudou antes da rodada com 76/100.",
                        "Na comparação com casos, as duas versões receberam exemplos validados pela solução de referência.")


def hardware(theme, scores):
    panel = Panel(theme, "Velocidade, memória e disco", "APPLE M6  /  16 GB",
                  "Medições históricas com os dois modelos de base · velocidade em tokens por segundo")
    rows = [("Ollama · faixa observada", "17 a 21", "23 a 25"),
            ("Rust · 100 pedidos", number(scores[MODES[1][1]]["tokens_por_segundo"]), "40,5"),
            ("Modelo carregado", "7,9 GB de RSS", "5,7 GB na GPU + 0,65 GB"),
            ("Em disco", "7,1 GB", "6,6 GB")]
    y = panel.rows(110, ("Medida", "Gemma 4 12B", "Anterior · Qwen 9B"), (10, 383, 626), rows, (1,), 46)
    return panel.finish(y, "A medição do Gemma usa a memória residente do processo. A do Qwen separa GPU e memória adicional.",
                        "Esses métodos não permitem calcular uma economia direta de RAM.")


def metal(theme, data, memory):
    panel = Panel(theme, "Memória e energia" if memory else "Energia e velocidade",
                  "HISTÓRICO  /  QWEN 9B", "Medições do protótipo Metal · contexto de 8.192 tokens · medianas por cenário")
    y = 110
    for scenario, label in [("first", "Primeiro pedido"), ("repeat", "Pedido repetido")]:
        rows = []
        for key, name in [("ollama", "Ollama"), ("previous", "Rust anterior"), ("optimized", "Rust otimizado")]:
            item = data["medians"][scenario][key] if memory else data[key][scenario]
            rows.append((name, number(item["seconds"], 2), number(item["tokens_s"]), number(item["rss_mb"], 0),
                         number(item["footprint_mb"], 0), number(item["process_j"], 3)))
        panel.section(y, label, "Ajuste de memória" if memory else "Ajuste de energia")
        y = panel.rows(y + 33, ("Motor", "Tempo (s)", "tok/s", "RSS (MB)", "Footprint (MB)", "J / processo"),
                       (9, 217, 314, 418, 561, 702), rows, (2,), 40) + 57
    return panel.finish(y - 49, "A energia é a do processo por pedido. Ela não representa o consumo total do Mac nem só o da GPU.",
                        "RSS é a memória residente. Footprint é a memória atribuída ao processo pelo sistema.")


def previous_engine(theme, conversations):
    panel = Panel(theme, "Motor com modelo auxiliar", "HISTÓRICO  /  QWEN 9B",
                  "Ollama e Rust na versão anterior · Apple M6 · 16 GB · dados do estudo de 27/12/2026")
    y = panel.rows(109, ("Programação", "Ollama", "Rust"), (8, 486, 664), [
        ("Acertos", "53/100", "54/100"), ("Tokens por segundo", "23,4", "40,5"),
        ("Resposta · média", "7,2 s", "4,1 s"), ("Primeira palavra · mediana", "0,39 s", "0,24 s"),
        ("Primeira palavra · modelo frio", "1,7 a 2,5 s", "1,3 a 1,6 s"),
        ("Energia da GPU por token", "0,327 J", "0,349 J"),
        ("Correção de código · tokens/s", "44,5", "57,9"), ("Correções aprovadas", "5/13", "6/13"),
        ("Perguntas gerais · acertos", "36/40", "35/40"), ("Perguntas gerais · mediana", "16,6 s", "11,4 s")], (1, 5))
    panel.section(y + 56, "Conversas longas", "Tempo das respostas seguintes")
    samples = {}
    for row in conversations:
        context = row["perguntas"][0]["tokens_do_contexto"]
        samples.setdefault(context, {})[row["motor"]] = number(row["seguintes_s"], 2) + " s"
    rows = [(f"{n:,}".replace(",", "."), row["ollama"], row["rust sem auxiliar"], row["rust"]) for n, row in sorted(samples.items())]
    y = panel.rows(y + 88, ("Contexto em tokens", "Ollama", "Rust sem auxiliar", "Rust com auxiliar"),
                   (8, 292, 475, 665), rows)
    return panel.finish(y, "O Rust foi mais rápido nos 60 pares de pedidos e consumiu cerca de 7% mais energia da GPU por token.",
                        "O modelo auxiliar ocupava 533 MB. As respostas seguintes tinham de 18 a 20 tokens.")


def specialties(theme, root):
    panel = Panel(theme, "Testes por especialidade", "HISTÓRICO  /  QWEN 9B",
                  "16 pedidos · um acerto exige aprovação nas três rodadas · critérios da época")
    data = json.loads((root / "testes/verificados.json").read_text())
    runs = [data["rodadas"][k] for k in ("antes", "depois", "automatico")]
    groups = [("Java", [3, 7, 9, 13]), ("JavaScript", [4, 8, 10, 14]), ("DevOps", [5, 11, 16]),
              ("Segurança · JSON", [6, 12]), ("Cálculos", [1, 2, 15]), ("Total", range(1, 17))]
    rows = []
    for title, ids in groups:
        counts = [sum(all(not r["pedidos"][i - 1]["motivo"] for r in series) for i in ids) for series in runs]
        rows.append((title, *[f"{count}/{len(ids)}" for count in counts]))
    rows.append(("Tempo total", *[number(statistics.median(sum(p["segundos"] for p in r["pedidos"]) for r in series)) + " s" for series in runs]))
    rows.append(("Pico de memória", *[number(statistics.median(r["pico_de_memoria"] for r in series) / 1e9, 2) + " GB" for series in runs]))
    y = panel.rows(108, ("Área", "Antes", "Econômico", "Automático"), (9, 298, 477, 661), rows, (5,))
    panel.section(y + 57, "Matuta e NVIDIA Cascade-3", "8 pedidos por configuração")
    with (root / "testes/cascade-3.csv").open(encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream, delimiter=";"))
    rows = []
    for name in ("Matuta econômico", "Matuta com instrução adicional", "Cascade MLX TCQ 1,75 bit", "Cascade com instruções Matuta"):
        selected = [row for row in records if row["Configuração"] == name]
        correct = sum(row["Conteúdo e formato"] == "Passou" for row in selected)
        seconds = sum(float(row["Tempo em segundos"].replace(",", ".")) for row in selected)
        rows.append((name, f"{correct}/{len(selected)}", number(seconds) + " s"))
    y = panel.rows(y + 90, ("Configuração", "Acertos", "Tempo total"), (9, 486, 661), rows)
    return panel.finish(y, "Na prova de 16 pedidos, tempo e pico residente são medianas de três rodadas.",
                        "O comparativo com Cascade-3 é um ensaio separado, anterior às mudanças de verificação.")


def comparison_charts(theme, root, results, scores):
    def load(path):
        return json.loads((root / "testes" / path).read_text(encoding="utf-8"))

    data = load("programacao/review-results.json")
    return {
        "js-review": review(theme, data),
        "local-checks": validation(theme, data),
        "programming": programming(theme, scores),
        "gains": gains(theme, scores),
        "task-grid": task_grid(theme, scores),
        "general": general(theme, results),
        "hardware": hardware(theme, scores),
        "metal-energy": metal(theme, load("metal-energia.json"), False),
        "metal-memory": metal(theme, load("metal-memoria.json"), True),
        "draft-model": previous_engine(theme, load("conversas.json")),
        "specialties": specialties(theme, root),
    }
