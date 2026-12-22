"""Roda cada resposta contra os testes ocultos e mostra quem passou.

Uso: python3 testar.py [respostas.json]
O código gerado roda em um processo separado, com limite de 20 segundos.
"""
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from collections import defaultdict
from pathlib import Path

import tarefas
import tarefas_novas
import tarefas_prova

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
from codigo import define, nome_pedido  # noqa: E402

TESTES = {**tarefas.TESTES, **tarefas_novas.TESTES, **tarefas_prova.TESTES}
PASSOU = "todos os testes ocultos passaram"  # frase própria, porque os testes que o modelo escreve também imprimem OK
NOMES = {tid: nome_pedido(p) for tid, p in {**tarefas.PEDIDOS, **tarefas_novas.PEDIDOS, **tarefas_prova.PEDIDOS}.items()}


def extrair(texto, ling, nome=None):
    """Pega o maior bloco entre cercas ``` que define `nome` ou, se nenhum define, o maior. Sem cercas, a resposta inteira."""
    blocos = re.findall(r"```[a-zA-Z+]*\n(.*?)```", texto, re.S)
    if texto.count("```") % 2:  # cerca aberta e nunca fechada: o bloco vai até o fim da resposta
        blocos.append(re.split(r"```[a-zA-Z+]*\n?", texto)[-1])
    blocos = [b for b in blocos if nome and define(b, nome)] or blocos
    codigo = max(blocos, key=len) if blocos and max(map(len, blocos)) else texto
    if codigo[:1].isspace():  # bloco dentro de uma lista vem recuado
        codigo = textwrap.dedent(codigo)
    if ling == "js":
        codigo = re.sub(r"(?m)^\s*export\s+(default\s+)?", "", codigo)
    return codigo


def rodar(tid, resposta):
    ling, teste = TESTES[tid]
    if not resposta.strip():
        return False, "sem resposta"
    with tempfile.TemporaryDirectory() as pasta:
        arq = Path(pasta, "x." + ling)
        if ling == "js":
            # Em bloco próprio, para não colidir com nomes que a resposta declarou, como assert. Com import ou await na
            # resposta, o Node a trata como módulo ES, que não tem require. O processo termina quando os testes passam:
            # um exemplo de uso que ainda vai imprimir não muda o resultado.
            teste = "\n;{const require = m => process.getBuiltinModule(m);" + \
                teste.replace("console.log('OK')", f"console.log('{PASSOU}'), process.exit(0)") + "}\n"
        teste = teste.replace('print("OK")', f'print("{PASSOU}")')
        arq.write_text(extrair(resposta, ling, NOMES[tid]) + "\n" + teste, encoding="utf-8")
        # Com nome próprio, o `if __name__ == "__main__"` da resposta não roda, e unittest.main() não encerra os testes.
        cmd = [sys.executable, "-I", "-c", "import runpy, sys; runpy.run_path(sys.argv[1], run_name='solucao')", str(arq)] \
            if ling == "py" else ["node", str(arq)]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=20, cwd=pasta)
        except subprocess.TimeoutExpired:
            return False, "travou (tempo esgotado)"
    if p.returncode == 0 and PASSOU in p.stdout:
        return True, ""
    linhas = (p.stdout + p.stderr).strip().splitlines()
    falha = [l for l in linhas if l.startswith("FALHA")]
    if falha:
        return False, falha[0][6:150]
    if not linhas:
        return False, "terminou sem resolver a Promise" if ling == "js" else "erro"
    # a última linha do Node é só a versão; o motivo é a última linha que nomeia o erro
    erro = [l.strip() for l in linhas if re.match(r"\s*(Uncaught )?\w*(Error|Exception)\b", l)]
    return False, (erro[-1] if erro else linhas[-1].strip())[:150]


def main():
    entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("respostas.json")
    res = json.loads(entrada.read_text(encoding="utf-8"))
    placar, tempos = defaultdict(list), defaultdict(list)
    for r in res:
        r["ok"], r["motivo"] = rodar(r["tarefa"], r["resposta"])
        placar[(r["config"], r["tarefa"])].append(r["ok"])
        tempos[r["config"]].append(r["segundos"])
        print(f"{'✅' if r['ok'] else '❌'} {r['config']:18} r{r['rodada']} {r['tarefa']:14} {r['segundos']:>6}s  {r['motivo']}")
    print()
    for config in dict.fromkeys(r["config"] for r in res):
        feitos = [ok for (c, _), v in placar.items() if c == config for ok in v]
        print(f"{config:18} {sum(feitos)}/{len(feitos)} aprovadas, média {sum(tempos[config]) / len(tempos[config]):.1f}s")
    nome = "resultado.json" if entrada.name == "respostas.json" else entrada.stem + "-resultado.json"
    entrada.with_name(nome).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
