"""Roda cada resposta contra os testes ocultos e mostra quem passou.

Uso: python3 testar.py [respostas.json]
O código gerado roda em um processo separado, com limite de 20 segundos.
"""
import json
import re
import secrets
import sys
import tempfile
import textwrap
from collections import defaultdict
from pathlib import Path

import tarefas
import tarefas_novas
import tarefas_prova

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
from codigo import achar_node, define, isolamento_disponivel, nome_pedido, run_isolated

TESTES = {**tarefas.TESTES, **tarefas_novas.TESTES, **tarefas_prova.TESTES}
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
    language, test = TESTES[tid]
    if not resposta.strip():
        return False, "sem resposta"
    if not isolamento_disponivel():
        raise RuntimeError("A avaliação de código exige isolamento do macOS.")
    marker = secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as folder:
        source_file = Path(folder, "x." + language)
        if language == "js":
            # Em bloco próprio, para não colidir com nomes que a resposta declarou, como assert. Com import ou await na
            # resposta, o Node a trata como módulo ES, que não tem require. O processo termina quando os testes passam:
            # um exemplo de uso que ainda vai imprimir não muda o resultado.
            test = "\n;{const require = m => process.getBuiltinModule(m);" + \
                test.replace("console.log('OK')", f"console.log('{marker}'), process.exit(0)") + "}\n"
        test = test.replace('print("OK")', f'print("{marker}")')
        source_file.write_text(extrair(resposta, language, NOMES[tid]) + "\n" + test, encoding="utf-8")
        # Com nome próprio, o `if __name__ == "__main__"` da resposta não roda, e unittest.main() não encerra os testes.
        cmd = [sys.executable, "-I", "-c", "import runpy, sys; runpy.run_path(sys.argv[1], run_name='solucao')", str(source_file)] \
            if language == "py" else [achar_node(), str(source_file)]
        timed_out, exit_code, output, errors = run_isolated(cmd, folder, 20)
        if timed_out:
            return False, "travou (tempo esgotado)"
    if exit_code == 0 and marker in output.splitlines():
        return True, ""
    lines = (output + errors).strip().splitlines()
    failure = [l for l in lines if l.startswith("FALHA")]
    if failure:
        return False, failure[0][6:150]
    if not lines:
        return False, "terminou sem resolver a Promise" if language == "js" else "erro"
    # a última linha do Node é só a versão; o motivo é a última linha que nomeia o erro
    error = [l.strip() for l in lines if re.match(r"\s*(Uncaught )?\w*(Error|Exception)\b", l)]
    return False, (error[-1] if error else lines[-1].strip())[:150]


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
