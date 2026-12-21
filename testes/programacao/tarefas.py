"""As 10 tarefas de programação, 5 em Python e 5 em JavaScript, e os testes ocultos de cada uma."""

SO = " Responda somente o código, sem explicações."
EX = " Explique em uma frase e mostre o código."

PEDIDOS = {
    "t1_intervalos": "Escreva em Python a função mesclar_intervalos(intervalos). Ela recebe uma lista de pares [inicio, fim] em qualquer ordem e devolve uma nova lista com os intervalos sobrepostos ou encostados unidos (por exemplo [1,2] e [2,3] viram [1,3]), ordenada pelo início. Não altere a lista recebida. Lista vazia devolve lista vazia." + SO,
    "t2_duracao": "Escreva em Python a função parse_duracao(texto) que converte textos como '1h30m15s', '45m', '2h' ou '90s' em segundos (int). As unidades aceitas são h, m e s, nessa ordem, cada uma no máximo uma vez, e pelo menos uma deve aparecer. Qualquer outro formato, como '', '10', '5x', '1m2h' ou '1h1h', deve levantar ValueError." + SO,
    "t3_lru": "Escreva em Python a classe CacheLRU(capacidade) com os métodos get(chave), que devolve o valor ou None, e put(chave, valor). Quando a capacidade é excedida, remove o item usado há mais tempo. Tanto get quanto put contam como uso recente." + EX,
    "t4_maplimit": "Escreva em JavaScript a função assíncrona mapLimit(itens, limite, fn). Ela chama fn(item, indice) para cada item, com no máximo `limite` chamadas simultâneas, e resolve com um array de resultados na mesma ordem dos itens. Se alguma chamada rejeitar, mapLimit rejeita com esse erro. Array vazio resolve com []." + SO,
    "t5_agrupar": "Escreva em JavaScript a função agruparPor(itens, fnChave) que devolve um Map em que cada chave é o resultado de fnChave(item) e o valor é o array dos itens com essa chave, na ordem original. As chaves não devem ser convertidas em texto: 1 e '1' são chaves diferentes, e NaN deve formar um único grupo." + EX,
    "t6_slug": "Escreva em Python a função slugify(texto). Ela devolve o texto em minúsculas, sem acentos (á vira a, ç vira c), com cada sequência de caracteres que não sejam letras ou números (espaços, pontuação e também _) trocada por um único hífen, e sem hífen no começo ou no fim. Exemplos: 'Olá, Mundo!' vira 'ola-mundo' e '' vira ''. Use só a biblioteca padrão." + SO,
    "t7_reais": "Escreva em Python a função formatar_reais(valor), que recebe um int ou float e devolve o valor no padrão brasileiro, com duas casas decimais, ponto nos milhares e um espaço comum depois de R$: 1234.5 vira 'R$ 1.234,50'. Valores negativos levam o sinal antes de R$: -1234.56 vira '-R$ 1.234,56'. Não use o módulo locale." + EX,
    "t8_debounce": "Escreva em JavaScript a função debounce(fn, espera). Ela devolve uma função que só chama fn depois de `espera` milissegundos sem novas chamadas, usando os argumentos da última chamada. A função devolvida também tem o método cancelar(), que descarta a chamada pendente, se houver." + SO,
    "t9_blocos": "Escreva em JavaScript a função dividirEmBlocos(lista, tamanho), que devolve um novo array com a lista dividida em blocos de `tamanho` itens; o último bloco pode ser menor. Não altere a lista recebida. Lista vazia devolve []. Se tamanho não for um número inteiro positivo, lance RangeError." + EX,
    "t10_palavras": "Escreva em JavaScript a função contarPalavras(texto), que devolve um objeto simples (não um Map) em que cada chave é uma palavra em minúsculas e o valor é quantas vezes ela aparece. Palavras são sequências de letras, inclusive acentuadas (ç, ã, é), ou de dígitos; pontuação e espaços só separam. Texto sem palavras devolve {}." + SO,
}

NOMES = {
    "t1_intervalos": "Mesclar intervalos (Python)",
    "t2_duracao": "Converter '1h30m' em segundos (Python)",
    "t3_lru": "Cache LRU (Python)",
    "t4_maplimit": "Limitar chamadas simultâneas (JavaScript)",
    "t5_agrupar": "Agrupar em Map (JavaScript)",
    "t6_slug": "Gerar slug sem acentos (Python)",
    "t7_reais": "Formatar valor em reais (Python)",
    "t8_debounce": "Debounce com cancelar (JavaScript)",
    "t9_blocos": "Dividir lista em blocos (JavaScript)",
    "t10_palavras": "Contar palavras com acento (JavaScript)",
}
LINGUAGEM = {tid: nome.rsplit("(", 1)[1].rstrip(")") for tid, nome in NOMES.items()}

TESTES = {}
TESTES["t1_intervalos"] = ("py", r'''
import copy
casos = [([], []), ([[1,3],[2,6],[8,10],[15,18]], [[1,6],[8,10],[15,18]]), ([[1,2],[2,3]], [[1,3]]),
         ([[5,7],[1,2],[6,8]], [[1,2],[5,8]]), ([[1,10],[2,3]], [[1,10]]), ([[1,4],[0,0]], [[0,0],[1,4]])]
for ent, esp in casos:
    orig = copy.deepcopy(ent)
    out = mesclar_intervalos(ent)
    assert [list(p) for p in out] == esp, f"resultado errado para {orig}: {out}"
    assert ent == orig, f"alterou a lista recebida: {orig} virou {ent}"
print("OK")
''')
TESTES["t2_duracao"] = ("py", r'''
for txt, esp in [("1h30m15s", 5415), ("45m", 2700), ("2h", 7200), ("90s", 90), ("1h15s", 3615)]:
    assert parse_duracao(txt) == esp, f"{txt!r} deu {parse_duracao(txt)}"
for ruim in ["", "10", "5x", "1m2h", "1h1h", "abc"]:
    try:
        v = parse_duracao(ruim)
    except ValueError:
        continue
    raise AssertionError(f"aceitou {ruim!r} (deu {v})")
print("OK")
''')
TESTES["t3_lru"] = ("py", r'''
c = CacheLRU(2)
c.put("a", 1); c.put("b", 2)
assert c.get("a") == 1
c.put("c", 3)
assert c.get("b") is None, "get não contou como uso recente"
assert c.get("a") == 1 and c.get("c") == 3
c.put("a", 10)
c.put("d", 4)
assert c.get("c") is None, "put em chave existente não contou como uso recente"
assert c.get("a") == 10 and c.get("d") == 4
u = CacheLRU(1); u.put("x", 1); u.put("y", 2)
assert u.get("x") is None and u.get("y") == 2
print("OK")
''')
TESTES["t4_maplimit"] = ("js", r'''
(async () => {
  const assert = require('assert');
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let ativos = 0, pico = 0;
  const fn = async (x, i) => { ativos++; pico = Math.max(pico, ativos); await sleep(20 - i); ativos--; return x * 2; };
  const r = await mapLimit([1,2,3,4,5,6,7], 3, fn);
  assert.deepStrictEqual(r, [2,4,6,8,10,12,14], 'ordem/resultado errado');
  assert.ok(pico <= 3, 'passou do limite: pico ' + pico);
  assert.ok(pico === 3, 'não aproveitou o limite: pico ' + pico);
  assert.deepStrictEqual(await mapLimit([], 2, fn), [], 'array vazio');
  assert.deepStrictEqual(await mapLimit([1,2], 5, fn), [2,4], 'limite maior que itens');
  assert.deepStrictEqual(await mapLimit(['a','b','c'], 2, async (x, i) => x + i), ['a0','b1','c2'], 'índice');
  let erro = null;
  try { await mapLimit([1,2,3], 2, async x => { await sleep(5); if (x === 2) throw new Error('boom'); return x; }); } catch (e) { erro = e; }
  assert.ok(erro && erro.message === 'boom', 'não rejeitou com o erro');
  console.log('OK');
})().catch(e => { console.log('FALHA ' + (e && e.message)); process.exit(1); });
''')
TESTES["t5_agrupar"] = ("js", r'''
const assert = require('assert');
try {
  const o1 = {}, o2 = {};
  const m = agruparPor([1,'1',NaN,2,NaN,o1,o2,o1], x => x);
  assert.ok(m instanceof Map, 'não devolveu Map');
  assert.deepStrictEqual(m.get(1), [1], "misturou 1 e '1'"); assert.deepStrictEqual(m.get('1'), ['1'], "misturou 1 e '1'");
  assert.strictEqual((m.get(NaN) || []).length, 2, 'NaN não ficou em um grupo só');
  assert.strictEqual((m.get(o1) || []).length, 2, 'objetos como chave'); assert.strictEqual((m.get(o2) || []).length, 1, 'objetos como chave');
  assert.strictEqual(m.size, 6, 'número de grupos: ' + m.size);
  const p = agruparPor(['maçã','mel','uva','ameixa','manga'], s => s[0]);
  assert.deepStrictEqual([...p.keys()], ['m','u','a'], 'ordem dos grupos');
  assert.deepStrictEqual(p.get('m'), ['maçã','mel','manga'], 'ordem dos itens');
  assert.strictEqual(agruparPor([], x => x).size, 0, 'array vazio');
  const q = agruparPor([{a:1},{},{a:null}], x => x.a);
  assert.strictEqual((q.get(undefined) || []).length, 1, 'chave undefined'); assert.strictEqual((q.get(null) || []).length, 1, 'chave null');
  console.log('OK');
} catch (e) { console.log('FALHA ' + e.message); process.exit(1); }
''')
TESTES["t6_slug"] = ("py", r'''
casos = [("Olá, Mundo!", "ola-mundo"), ("  São   Paulo -- 2024 ", "sao-paulo-2024"), ("", ""), ("Ação & Reação", "acao-reacao"),
         ("já_está-pronto", "ja-esta-pronto"), ("---", ""), ("CamelCase ÉÀÜ ñ", "camelcase-eau-n")]
for ent, esp in casos:
    assert slugify(ent) == esp, f"{ent!r} deu {slugify(ent)!r}"
print("OK")
''')
TESTES["t7_reais"] = ("py", r'''
casos = [(0, "R$ 0,00"), (5, "R$ 5,00"), (0.1, "R$ 0,10"), (1234.5, "R$ 1.234,50"), (1000000, "R$ 1.000.000,00"),
         (-1234.56, "-R$ 1.234,56"), (999.999, "R$ 1.000,00"), (-0.5, "-R$ 0,50")]
for ent, esp in casos:
    assert formatar_reais(ent) == esp, f"{ent!r} deu {formatar_reais(ent)!r}"
print("OK")
''')
TESTES["t8_debounce"] = ("js", r'''
(async () => {
  const assert = require('assert');
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const chamadas = [];
  const d = debounce((...a) => chamadas.push(a), 100);
  d(1); d(2); await sleep(30); d(3, 'x');
  assert.strictEqual(chamadas.length, 0, 'chamou antes da espera');
  await sleep(50);
  assert.strictEqual(chamadas.length, 0, 'não reiniciou a espera na última chamada');
  await sleep(110);
  assert.deepStrictEqual(chamadas, [[3, 'x']], 'deveria chamar uma vez, com os argumentos da última chamada: ' + JSON.stringify(chamadas));
  d(4); await sleep(160);
  assert.deepStrictEqual(chamadas, [[3, 'x'], [4]], 'segunda rajada: ' + JSON.stringify(chamadas));
  d(5); d.cancelar(); await sleep(160);
  assert.strictEqual(chamadas.length, 2, 'cancelar não impediu a chamada');
  d.cancelar();
  d(6); await sleep(160);
  assert.deepStrictEqual(chamadas[2], [6], 'depois de cancelar deveria voltar a funcionar');
  console.log('OK');
})().catch(e => { console.log('FALHA ' + (e && e.message)); process.exit(1); });
''')
TESTES["t9_blocos"] = ("js", r'''
const assert = require('assert');
try {
  const ent = [1,2,3,4,5];
  assert.deepStrictEqual(dividirEmBlocos(ent, 2), [[1,2],[3,4],[5]], 'blocos de 2');
  assert.deepStrictEqual(ent, [1,2,3,4,5], 'alterou a lista recebida');
  assert.deepStrictEqual(dividirEmBlocos([], 3), [], 'lista vazia');
  assert.deepStrictEqual(dividirEmBlocos([1,2], 5), [[1,2]], 'tamanho maior que a lista');
  assert.deepStrictEqual(dividirEmBlocos(['a','b','c'], 1), [['a'],['b'],['c']], 'blocos de 1');
  assert.deepStrictEqual(dividirEmBlocos([1,2,3,4], 2), [[1,2],[3,4]], 'divisão exata');
  for (const ruim of [0, -1, 1.5, NaN]) {
    let erro = null;
    try { dividirEmBlocos([1,2,3], ruim); } catch (e) { erro = e; }
    assert.ok(erro instanceof RangeError, 'tamanho ' + String(ruim) + ' deveria lançar RangeError');
  }
  console.log('OK');
} catch (e) { console.log('FALHA ' + e.message); process.exit(1); }
''')
TESTES["t10_palavras"] = ("js", r'''
const assert = require('assert');
try {
  const r = contarPalavras('Olá, olá! Tudo bem? Tudo.');
  assert.ok(r && typeof r === 'object' && !(r instanceof Map), 'não devolveu um objeto simples');
  assert.deepStrictEqual({...r}, {'olá': 2, 'tudo': 2, 'bem': 1}, 'contagem básica: ' + JSON.stringify(r));
  assert.deepStrictEqual({...contarPalavras('')}, {}, 'texto vazio');
  assert.deepStrictEqual({...contarPalavras('  ...  ')}, {}, 'só pontuação');
  const a = contarPalavras('Ação, AÇÃO e ação; pão');
  assert.deepStrictEqual({...a}, {'ação': 3, 'e': 1, 'pão': 1}, 'acentos e maiúsculas: ' + JSON.stringify(a));
  const n = contarPalavras('2 maçãs e 2 uvas');
  assert.deepStrictEqual({...n}, {'2': 2, 'maçãs': 1, 'e': 1, 'uvas': 1}, 'números: ' + JSON.stringify(n));
  console.log('OK');
} catch (e) { console.log('FALHA ' + e.message); process.exit(1); }
''')

# Uma solução certa de cada tarefa. Serve para conferir o corretor e para saber quais casos sugeridos estão certos.
GABARITO = {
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
