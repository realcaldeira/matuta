"""Confere o próprio corretor: soluções certas têm de passar e soluções com defeito têm de reprovar."""
import sys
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

falhou = False
for tid, codigo in CERTAS.items():
    ok, motivo = rodar(tid, codigo)
    print("certa      ", tid, "passou" if ok else f"REPROVOU ({motivo})")
    falhou |= not ok
for tid, codigo in COM_DEFEITO.items():
    ok, motivo = rodar(tid, codigo)
    print("com defeito", tid, "PASSOU" if ok else f"reprovou ({motivo})")
    falhou |= ok
for tid, defeito, certo, trocado in DEFEITOS:
    assert certo in CERTAS[tid], (tid, defeito)
    ok, motivo = rodar(tid, CERTAS[tid].replace(certo, trocado))
    print("com defeito", tid, f"PASSOU ({defeito})" if ok else f"reprovou ({defeito}: {motivo})")
    falhou |= ok
# Uma solução certa que traz os próprios testes declara `assert`, e isso não pode derrubar o corretor.
for tid, codigo in CERTAS.items():
    if TESTES[tid][0] == "js":
        ok, motivo = rodar(tid, "const assert = require('assert');\n" + extrair_codigo(codigo)[0])
        print("com assert ", tid, "passou" if ok else f"REPROVOU ({motivo})")
        falhou |= not ok
# Os exemplos do menu também têm de aceitar toda solução certa, senão o laço "corrige" o que está bom.
for tid, codigo in CERTAS.items():
    falhas = executar_exemplos(extrair_codigo(codigo)[0], EXEMPLOS[tid], TESTES[tid][0])
    print("exemplos   ", tid, f"BARRARAM a certa ({falhas})" if falhas else "aceitaram")
    falhou |= bool(falhas)
raise SystemExit(1 if falhou else 0)
