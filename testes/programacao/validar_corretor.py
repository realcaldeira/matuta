"""Confere o próprio corretor: soluções certas têm de passar e soluções com defeito têm de reprovar."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from exemplos import EXEMPLOS
import tarefas
import tarefas_novas
import tarefas_prova
from testar import TESTES, rodar

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
from codigo import executar_exemplos, extrair_codigo  # noqa: E402

CERTAS = tarefas.GABARITO | tarefas_novas.GABARITO | tarefas_prova.GABARITO
DEFEITOS = tarefas_novas.DEFEITOS + tarefas_prova.DEFEITOS
COM_DEFEITO = {
    "t1_intervalos": "def mesclar_intervalos(intervalos):\n    intervalos.sort()\n    out = []\n    for p in intervalos:\n        if out and p[0] <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], p[1])\n        else:\n            out.append(p)\n    return out\n",
    "t4_maplimit": "async function mapLimit(itens, limite, fn) { return Promise.all(itens.map(fn)); }",
    "t5_agrupar": "function agruparPor(itens, f) { const o = {}; for (const i of itens) (o[f(i)] ||= []).push(i); return new Map(Object.entries(o)); }",
    "t6_slug": "import re\ndef slugify(texto):\n    return re.sub(r'[^\\w]+', '-', texto.lower()).strip('-')\n",
    "t7_reais": "def formatar_reais(valor):\n    return 'R$ ' + f'{valor:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')\n",
    "t8_debounce": "function debounce(fn, espera) {\n  let t = null;\n  const d = (...a) => { if (t) return; t = setTimeout(() => { t = null; fn(...a); }, espera); };\n  d.cancelar = () => { clearTimeout(t); t = null; };\n  return d;\n}\n",
    "t9_blocos": "function dividirEmBlocos(lista, tamanho) { const out = []; while (lista.length) out.push(lista.splice(0, tamanho)); return out; }",
    "t10_palavras": "function contarPalavras(texto) { const o = {}; for (const p of texto.toLowerCase().match(/\\w+/g) || []) o[p] = (o[p] || 0) + 1; return o; }",
}


def solucoes():
    """(o que está sendo conferido, tarefa, resposta, tem de passar?)"""
    for tid, codigo in CERTAS.items():
        yield "certa", tid, codigo, True
        limpo, ling = extrair_codigo(codigo)[0], TESTES[tid][0]
        # O que a resposta traz além da solução não pode reprovar: programa principal, exemplo de uso que
        # termina depois dos testes, bloco recuado dentro de uma lista e o `assert` dos próprios testes.
        uso = "\nsetTimeout(() => console.log('exemplo de uso'), 100);\nsetTimeout(() => {}, 3000);\n" if ling == "js" else \
            "\nif __name__ == '__main__':\n    import unittest\n    unittest.main()\n"
        yield "com uso", tid, limpo + uso, True
        yield "em lista", tid, "1. Solução:\n   ```\n" + "".join("   " + l for l in limpo.splitlines(keepends=True)) + "   ```", True
        if ling == "js":
            yield "com assert", tid, "const assert = require('assert');\n" + limpo, True
            yield "módulo ES", tid, "import assert from 'node:assert';\n" + limpo + "\nawait 0;\n", True
        # Os testes que o próprio modelo escreve também imprimem OK, e isso não aprova quem não chegou ao fim dos nossos.
        cedo = "\nconsole.log('OK'); process.exit(0);\n" if ling == "js" else "\nprint('OK')\nimport sys\nsys.exit(0)\n"
        yield "sai antes com OK", tid, limpo + cedo, False
    # Minutos em float também são minutos: o enunciado não pede int.
    yield "em float", "p5_minutos", CERTAS["p5_minutos"] + "\n_certa = minutos_entre\ndef minutos_entre(a, b): return float(_certa(a, b))\n", True
    for tid, codigo in COM_DEFEITO.items():
        yield "com defeito", tid, codigo, False
    for tid, defeito, certo, trocado in DEFEITOS:
        assert certo in CERTAS[tid], (tid, defeito)
        yield f"com defeito ({defeito})", tid, CERTAS[tid].replace(certo, trocado), False


def conferir(caso):
    nome, tid, resposta, certa = caso
    ok, motivo = rodar(tid, resposta)
    return ok == certa, f"{tid:14} {nome}: " + ("passou" if ok else f"reprovou ({motivo})")


def conferir_exemplos(tid):
    """Os exemplos do menu também têm de aceitar toda solução certa, senão o laço "corrige" o que está bom."""
    falhas = executar_exemplos(extrair_codigo(CERTAS[tid])[0], EXEMPLOS[tid], TESTES[tid][0])
    return not falhas, f"{tid:14} exemplos: " + (f"barraram a certa ({falhas})" if falhas else "aceitaram")


with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as fila:  # poucos de cada vez: alguns testes medem tempo
    feitos = [*fila.map(conferir, solucoes()), *fila.map(conferir_exemplos, CERTAS)]
for certo, linha in feitos:
    print("  " if certo else "❌", linha)
errados = sum(not certo for certo, _ in feitos)
print(f"{len(feitos)} conferências, {errados} fora do esperado")
raise SystemExit(1 if errados else 0)
