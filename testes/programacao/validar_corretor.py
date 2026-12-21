"""Confere o próprio corretor: soluções certas têm de passar e soluções com defeito têm de reprovar."""
from testar import rodar

CERTAS = {
    "t1_intervalos": "def mesclar_intervalos(intervalos):\n    out = []\n    for a, b in sorted(intervalos):\n        if out and a <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], b)\n        else:\n            out.append([a, b])\n    return out\n",
    "t2_duracao": "import re\ndef parse_duracao(texto):\n    m = re.fullmatch(r'(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?', texto)\n    if not m or not any(m.groups()):\n        raise ValueError(texto)\n    h, mi, s = (int(x or 0) for x in m.groups())\n    return h*3600 + mi*60 + s\n",
    "t3_lru": "from collections import OrderedDict\nclass CacheLRU:\n    def __init__(self, capacidade):\n        self.c = capacidade; self.d = OrderedDict()\n    def get(self, k):\n        if k not in self.d: return None\n        self.d.move_to_end(k); return self.d[k]\n    def put(self, k, v):\n        self.d[k] = v; self.d.move_to_end(k)\n        if len(self.d) > self.c: self.d.popitem(last=False)\n",
    "t4_maplimit": "```js\nexport async function mapLimit(itens, limite, fn) {\n  const res = new Array(itens.length); let i = 0;\n  const w = async () => { while (i < itens.length) { const k = i++; res[k] = await fn(itens[k], k); } };\n  await Promise.all(Array.from({length: Math.min(limite, itens.length)}, w));\n  return res;\n}\n```",
    "t5_agrupar": "function agruparPor(itens, fnChave) {\n  const m = new Map();\n  for (const it of itens) { const k = fnChave(it); if (!m.has(k)) m.set(k, []); m.get(k).push(it); }\n  return m;\n}\n",
}
COM_DEFEITO = {
    "t1_intervalos": "def mesclar_intervalos(intervalos):\n    intervalos.sort()\n    out = []\n    for p in intervalos:\n        if out and p[0] <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], p[1])\n        else:\n            out.append(p)\n    return out\n",
    "t4_maplimit": "async function mapLimit(itens, limite, fn) { return Promise.all(itens.map(fn)); }",
    "t5_agrupar": "function agruparPor(itens, f) { const o = {}; for (const i of itens) (o[f(i)] ||= []).push(i); return new Map(Object.entries(o)); }",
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
raise SystemExit(1 if falhou else 0)
