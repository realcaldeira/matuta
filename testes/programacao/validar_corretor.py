"""Confere o próprio corretor: soluções certas têm de passar e soluções com defeito têm de reprovar."""
import sys
from pathlib import Path

from exemplos import EXEMPLOS
import tarefas_novas
import tarefas_prova
from testar import TESTES, rodar

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
from codigo import executar_exemplos, extrair_codigo  # noqa: E402

GABARITO = tarefas_novas.GABARITO | tarefas_prova.GABARITO
DEFEITOS = tarefas_novas.DEFEITOS + tarefas_prova.DEFEITOS
CERTAS = {
    "t1_intervalos": "def mesclar_intervalos(intervalos):\n    out = []\n    for a, b in sorted(intervalos):\n        if out and a <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], b)\n        else:\n            out.append([a, b])\n    return out\n",
    "t2_duracao": "import re\ndef parse_duracao(texto):\n    m = re.fullmatch(r'(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?', texto)\n    if not m or not any(m.groups()):\n        raise ValueError(texto)\n    h, mi, s = (int(x or 0) for x in m.groups())\n    return h*3600 + mi*60 + s\n",
    "t3_lru": "from collections import OrderedDict\nclass CacheLRU:\n    def __init__(self, capacidade):\n        self.c = capacidade; self.d = OrderedDict()\n    def get(self, k):\n        if k not in self.d: return None\n        self.d.move_to_end(k); return self.d[k]\n    def put(self, k, v):\n        self.d[k] = v; self.d.move_to_end(k)\n        if len(self.d) > self.c: self.d.popitem(last=False)\n",
    "t4_maplimit": "```js\nexport async function mapLimit(itens, limite, fn) {\n  const res = new Array(itens.length); let i = 0;\n  const w = async () => { while (i < itens.length) { const k = i++; res[k] = await fn(itens[k], k); } };\n  await Promise.all(Array.from({length: Math.min(limite, itens.length)}, w));\n  return res;\n}\n```",
    "t5_agrupar": "function agruparPor(itens, fnChave) {\n  const m = new Map();\n  for (const it of itens) { const k = fnChave(it); if (!m.has(k)) m.set(k, []); m.get(k).push(it); }\n  return m;\n}\n",
    "t6_slug": "import re, unicodedata\ndef slugify(texto):\n    t = unicodedata.normalize('NFKD', texto)\n    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()\n    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')\n",
    "t7_reais": "Usa a formatação americana e troca os separadores.\n```python\ndef formatar_reais(valor):\n    s = f'{abs(valor):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')\n    return ('-' if round(valor, 2) < 0 else '') + 'R$ ' + s\n```",
    "t8_debounce": "function debounce(fn, espera) {\n  let t = null;\n  const d = (...args) => { clearTimeout(t); t = setTimeout(() => { t = null; fn(...args); }, espera); };\n  d.cancelar = () => { clearTimeout(t); t = null; };\n  return d;\n}\n",
    "t9_blocos": "```javascript\nfunction dividirEmBlocos(lista, tamanho) {\n  if (!Number.isInteger(tamanho) || tamanho <= 0) throw new RangeError('tamanho inválido');\n  const out = [];\n  for (let i = 0; i < lista.length; i += tamanho) out.push(lista.slice(i, i + tamanho));\n  return out;\n}\n```",
    "t10_palavras": "function contarPalavras(texto) {\n  const out = {};\n  for (const p of texto.toLowerCase().match(/[\\p{L}\\p{N}]+/gu) || []) out[p] = (out[p] || 0) + 1;\n  return out;\n}\n",
}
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

CERTAS |= GABARITO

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
    assert certo in GABARITO[tid], (tid, defeito)
    ok, motivo = rodar(tid, GABARITO[tid].replace(certo, trocado))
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
