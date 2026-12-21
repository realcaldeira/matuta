"""Mais 10 tarefas, 5 em Python e 5 em JavaScript, escritas antes de medir o laço de exemplos.

Servem de prova separada: nada no menu foi ajustado olhando para as respostas delas. O formato é o
de tarefas.py. GABARITO e DEFEITOS conferem o corretor (validar_corretor.py).
"""
from tarefas import EX, SO

PEDIDOS = {
    "n1_romano": "Escreva em Python a função para_romano(n), que converte um int de 1 a 3999 em algarismos romanos maiúsculos: 4 vira 'IV' e 1994 vira 'MCMXCIV'. Fora dessa faixa, levanta ValueError." + SO,
    "n2_cpf": "Escreva em Python a função cpf_valido(texto), que devolve True se o CPF for válido e False se não for. Aceita '529.982.247-25' ou só os 11 dígitos, '52998224725'. Confere os dois dígitos verificadores, e CPF com todos os dígitos iguais, como '111.111.111-11', é inválido. Qualquer outro formato devolve False, sem levantar erro." + SO,
    "n3_faixas": "Escreva em Python a função compactar(numeros), que recebe uma lista de inteiros não negativos, em qualquer ordem e com repetidos, e devolve um texto com as faixas: [1,2,3,5,7,8] vira '1-3,5,7-8'. Dois números seguidos já formam faixa. Lista vazia devolve ''. Não altere a lista recebida." + SO,
    "n4_csv": "Escreva em Python a função separar_csv(linha), que devolve a lista de campos de uma linha CSV separada por vírgulas. Um campo pode vir entre aspas duplas e aí pode conter vírgulas; dentro dele, duas aspas seguidas valem uma: 'a,\"b,c\",\"d \"\"e\"\"\"' vira ['a', 'b,c', 'd \"e\"']. Campos vazios são mantidos: 'a,,b' vira ['a', '', 'b']. Não use o módulo csv." + EX,
    "n5_topologica": "Escreva em Python a função ordenar_tarefas(deps), que recebe um dict em que cada chave é uma tarefa e o valor é a lista das tarefas de que ela depende, e devolve uma lista com todas as tarefas, cada uma depois das suas dependências. Tarefas que só aparecem como dependência também entram na lista. Se houver ciclo, levanta ValueError. Não altere o dict recebido. Exemplo: {'b': ['a'], 'c': ['b']} vira ['a', 'b', 'c']." + EX,
    "n6_repetir": "Escreva em JavaScript a função assíncrona tentarDeNovo(fn, vezes, espera). Ela chama fn() e resolve com o resultado. Se fn rejeitar ou lançar erro, espera `espera` milissegundos e chama de novo, até o total de `vezes` chamadas. Se todas falharem, rejeita com o erro da última chamada, sem esperar depois dela." + SO,
    "n7_mesclar": "Escreva em JavaScript a função mesclar(a, b), que devolve um novo objeto com a mescla profunda dos dois: quando os dois lados têm um objeto simples na mesma chave, mescla os dois; em qualquer outro caso vale o de b, e arrays são trocados inteiros, não unidos. Exemplo: mesclar({x: {y: 1, z: 2}, l: [1, 2]}, {x: {z: 3}, l: [9]}) devolve {x: {y: 1, z: 3}, l: [9]}. Não altere a nem b." + EX,
    "n8_eventos": "Escreva em JavaScript a classe Emissor com os métodos on(evento, fn), off(evento, fn), once(evento, fn) e emit(evento, ...args). emit chama os ouvintes na ordem em que foram registrados, com os argumentos, e devolve true se havia algum ouvinte ou false se não havia. once registra um ouvinte que é chamado só uma vez, e off também remove ouvintes registrados com once." + SO,
    "n9_tempo": "Escreva em JavaScript a função formatarTempo(segundos), que recebe um inteiro não negativo e devolve um texto como '1h2m5s' para 3725, omitindo as partes que valem zero: 3600 vira '1h' e 61 vira '1m1s'. Zero vira '0s'. As horas podem passar de 24. Se o valor não for um inteiro não negativo, lance RangeError." + SO,
    "n10_memoizar": "Escreva em JavaScript a função memoizar(fn), que devolve uma função que guarda os resultados de fn e não a chama de novo para os mesmos argumentos. Os argumentos são comparados por valor e tipo, sem conversão: f(1) e f('1') são chamadas diferentes, assim como f(1, 2) e f(12). Objetos são comparados por referência. Resultados undefined também ficam guardados. Se fn lançar erro, nada é guardado e o erro é repassado." + EX,
}

NOMES = {
    "n1_romano": "Algarismos romanos (Python)",
    "n2_cpf": "Validar CPF (Python)",
    "n3_faixas": "Compactar números em faixas (Python)",
    "n4_csv": "Separar linha CSV (Python)",
    "n5_topologica": "Ordenar tarefas por dependência (Python)",
    "n6_repetir": "Tentar de novo com espera (JavaScript)",
    "n7_mesclar": "Mescla profunda (JavaScript)",
    "n8_eventos": "Emissor de eventos (JavaScript)",
    "n9_tempo": "Formatar tempo (JavaScript)",
    "n10_memoizar": "Memoizar (JavaScript)",
}

TESTES = {}
TESTES["n1_romano"] = ("py", r'''
for n, esp in [(1,'I'),(4,'IV'),(9,'IX'),(40,'XL'),(90,'XC'),(400,'CD'),(1994,'MCMXCIV'),(2024,'MMXXIV'),(3999,'MMMCMXCIX')]:
    assert para_romano(n) == esp, f"{n} deu {para_romano(n)!r}"
for ruim in (0, -1, 4000):
    try: v = para_romano(ruim)
    except ValueError: continue
    raise AssertionError(f"aceitou {ruim} (deu {v!r})")
print("OK")
''')
TESTES["n2_cpf"] = ("py", r'''
casos = [('529.982.247-25',True),('52998224725',True),('111.444.777-35',True),('529.982.247-24',False),('529.982.247-15',False),
         ('111.111.111-11',False),('00000000000',False),('',False),('123',False),('529.982.247-2x',False),('5299822472',False),
         ('529982247255',False),('529-982-247.25',False),('10000000108',True)]
for t, esp in casos:
    assert cpf_valido(t) is esp, f"{t!r} deu {cpf_valido(t)!r}"
print("OK")
''')
TESTES["n3_faixas"] = ("py", r'''
for ent, esp in [([1,2,3,5,7,8],'1-3,5,7-8'),([],''),([4],'4'),([8,1,3,2,2,10],'1-3,8,10'),([0,1],'0-1'),([5,5,5],'5'),([9,10,11,99,100],'9-11,99-100')]:
    orig = list(ent)
    assert compactar(ent) == esp, f"{orig} deu {compactar(ent)!r}"
    assert ent == orig, "alterou a lista recebida"
print("OK")
''')
TESTES["n4_csv"] = ("py", r'''
for ent, esp in [('a,"b,c","d ""e"""',['a','b,c','d "e"']),('a,,b',['a','','b']),('a',['a']),('a,b,',['a','b','']),('"",x',['','x']),
                 (',',['','']),('"a""b",c',['a"b','c']),('1, 2 ,3',['1',' 2 ','3']),('""""',['"'])]:
    assert separar_csv(ent) == esp, f"{ent!r} deu {separar_csv(ent)!r}"
print("OK")
''')
TESTES["n5_topologica"] = ("py", r'''
import copy
for deps in [{'b':['a'],'c':['b']}, {}, {'a':[]}, {'app':['db','log'],'db':['log'],'log':[]}, {'x':['y','z'],'w':['z']}, {'d':['b','c'],'b':['a'],'c':['a']}]:
    orig = copy.deepcopy(deps)
    r = ordenar_tarefas(deps)
    todas = set(orig) | {d for v in orig.values() for d in v}
    assert sorted(r) == sorted(todas), f"{orig} deu {r}"
    assert all(r.index(d) < r.index(t) for t, v in orig.items() for d in v), f"ordem errada: {r}"
    assert deps == orig, "alterou o dict recebido"
for ciclo in ({'a':['b'],'b':['a']}, {'a':['a']}, {'x':['y'],'y':['z'],'z':['y']}):
    try: v = ordenar_tarefas(ciclo)
    except ValueError: continue
    raise AssertionError(f"não viu o ciclo (deu {v})")
print("OK")
''')
_JS = "\n;(async () => {\n  const assert = require('assert');\n  const sleep = ms => new Promise(r => setTimeout(r, ms));\n%s\n  console.log('OK');\n})().catch(e => { console.log('FALHA ' + (e && e.message)); process.exit(1); });\n"
TESTES["n6_repetir"] = ("js", _JS % r'''
  let n = 0;
  assert.strictEqual(await tentarDeNovo(async () => { n++; if (n < 3) throw new Error('e' + n); return 'ok'; }, 5, 5), 'ok');
  assert.strictEqual(n, 3, 'número de chamadas: ' + n);
  n = 0; let erro = null;
  try { await tentarDeNovo(async () => { n++; throw new Error('e' + n); }, 3, 5); } catch (e) { erro = e; }
  assert.ok(erro && erro.message === 'e3', 'deveria rejeitar com o último erro'); assert.strictEqual(n, 3, 'chamou ' + n + ' vezes');
  n = 0;
  assert.strictEqual(await tentarDeNovo(() => { n++; if (n === 1) throw new Error('sinc'); return 7; }, 2, 5), 7, 'erro síncrono');
  let t = Date.now(); try { await tentarDeNovo(async () => { throw new Error('x'); }, 1, 300); } catch {}
  assert.ok(Date.now() - t < 200, 'esperou depois da última chamada');
  n = 0; t = Date.now(); await tentarDeNovo(async () => { n++; if (n < 3) throw new Error('x'); }, 3, 60);
  assert.ok(Date.now() - t >= 100, 'não esperou entre as chamadas');''')
TESTES["n7_mesclar"] = ("js", _JS % r'''
  const a = {x: {y: 1, z: 2}, l: [1, 2], s: 1}, b = {x: {z: 3}, l: [9], n: null};
  const ca = JSON.stringify(a), cb = JSON.stringify(b);
  assert.deepStrictEqual(mesclar(a, b), {x: {y: 1, z: 3}, l: [9], s: 1, n: null});
  assert.ok(JSON.stringify(a) === ca && JSON.stringify(b) === cb, 'alterou a entrada');
  assert.deepStrictEqual(mesclar({}, {}), {});
  assert.deepStrictEqual(mesclar({a: {b: 1}}, {a: null}), {a: null}, 'null em b');
  assert.deepStrictEqual(mesclar({a: null}, {a: {b: 1}}), {a: {b: 1}}, 'null em a');
  assert.deepStrictEqual(mesclar({a: {b: 1}}, {a: [1]}), {a: [1]}, 'array sobre objeto');
  assert.deepStrictEqual(mesclar({a: [1]}, {a: {b: 1}}), {a: {b: 1}}, 'objeto sobre array');
  assert.deepStrictEqual(mesclar({a: {b: {c: 1, d: 2}}}, {a: {b: {c: 5}}}), {a: {b: {c: 5, d: 2}}}, 'três níveis');
  const d = new Date(0); assert.strictEqual(mesclar({q: {a: 1}}, {q: d}).q, d, 'Date não é objeto simples');''')
TESTES["n8_eventos"] = ("js", _JS % r'''
  const e = new Emissor(), log = [];
  const f = (...x) => log.push(['f', ...x]), g = (...x) => log.push(['g', ...x]);
  assert.strictEqual(e.emit('a', 1), false, 'emit sem ouvintes');
  e.on('a', f); e.once('a', g);
  assert.strictEqual(e.emit('a', 1, 2), true); e.emit('a', 3);
  assert.deepStrictEqual(log, [['f', 1, 2], ['g', 1, 2], ['f', 3]], JSON.stringify(log));
  e.off('a', f); assert.strictEqual(e.emit('a'), false, 'sobrou ouvinte depois do off');
  e.once('b', g); e.off('b', g); assert.strictEqual(e.emit('b'), false, 'off não removeu o once');
  e.off('nada', f);
  log.length = 0; e.once('c', () => log.push(1)); e.on('c', () => log.push(2)); e.on('c', () => log.push(3)); e.emit('c');
  assert.deepStrictEqual(log, [1, 2, 3], 'once fez pular um ouvinte: ' + JSON.stringify(log));''')
TESTES["n9_tempo"] = ("js", _JS % r'''
  for (const [n, s] of [[3725, '1h2m5s'], [3600, '1h'], [61, '1m1s'], [0, '0s'], [59, '59s'], [60, '1m'], [3605, '1h5s'], [90000, '25h']])
    assert.strictEqual(formatarTempo(n), s, n + ' deu ' + formatarTempo(n));
  for (const ruim of [-1, 1.5, NaN, Infinity, '10']) {
    let erro = null; try { formatarTempo(ruim); } catch (x) { erro = x; }
    assert.ok(erro instanceof RangeError, String(ruim) + ' deveria lançar RangeError');
  }''')
TESTES["n10_memoizar"] = ("js", _JS % r'''
  let n = 0; const f = memoizar((...a) => { n++; return a.length; });
  f(1); f(1); assert.strictEqual(n, 1, 'chamou de novo'); f('1'); assert.strictEqual(n, 2, "confundiu 1 e '1'");
  f(1, 2); f(12); f('1,2'); assert.strictEqual(n, 5, 'confundiu listas de argumentos'); f(1, 2); assert.strictEqual(n, 5);
  f(); f(); assert.strictEqual(n, 6, 'sem argumentos'); f(undefined); assert.strictEqual(n, 7, 'f() e f(undefined)');
  const o = {}, p = {}; f(o); f(p); f(o); assert.strictEqual(n, 9, 'objetos por referência');
  let u = 0; const g = memoizar(() => { u++; }); g(1); g(1); assert.strictEqual(u, 1, 'undefined não ficou guardado');
  let k = 0; const h = memoizar(() => { k++; if (k === 1) throw new Error('x'); return k; });
  let erro = null; try { h(1); } catch (x) { erro = x; }
  assert.ok(erro && erro.message === 'x', 'não repassou o erro'); assert.strictEqual(h(1), 2, 'guardou o erro'); assert.strictEqual(h(1), 2);
  let q = 0; const r = memoizar(() => ++q); r(NaN); r(NaN); assert.strictEqual(q, 1, 'NaN');''')

GABARITO = {
"n1_romano": '''def para_romano(n):
    if not 1 <= n <= 3999: raise ValueError(n)
    s = ""
    for v, r in [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]:
        while n >= v: s += r; n -= v
    return s''',
"n2_cpf": r'''import re
def cpf_valido(t):
    if not re.fullmatch(r"\d{11}|\d{3}\.\d{3}\.\d{3}-\d{2}", t): return False
    d = [int(c) for c in t if c.isdigit()]
    if len(set(d)) == 1: return False
    return all(sum(a * b for a, b in zip(d, range(k + 1, 1, -1))) * 10 % 11 % 10 == d[k] for k in (9, 10))''',
"n3_faixas": '''def compactar(ns):
    f = []
    for n in sorted(set(ns)):
        if f and f[-1][1] == n - 1: f[-1][1] = n
        else: f.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in f)''',
"n4_csv": '''def separar_csv(l):
    r, c, q, i = [], "", False, 0
    while i < len(l):
        x = l[i]
        if q:
            if x == '"' and l[i+1:i+2] == '"': c += '"'; i += 1
            elif x == '"': q = False
            else: c += x
        elif x == '"': q = True
        elif x == ",": r.append(c); c = ""
        else: c += x
        i += 1
    return r + [c]''',
"n5_topologica": '''def ordenar_tarefas(deps):
    r, estado = [], {}
    def visitar(t):
        if estado.get(t) == 1: raise ValueError("ciclo")
        if estado.get(t) == 2: return
        estado[t] = 1
        for d in deps.get(t, []): visitar(d)
        estado[t] = 2; r.append(t)
    for t in deps: visitar(t)
    return r''',
"n6_repetir": '''async function tentarDeNovo(fn, vezes, espera) {
  for (let i = 1; ; i++) { try { return await fn(); } catch (e) { if (i >= vezes) throw e; await new Promise(r => setTimeout(r, espera)); } }
}''',
"n7_mesclar": '''const simples = o => o !== null && typeof o === 'object' && Object.getPrototypeOf(o) === Object.prototype;
function mesclar(a, b) { const r = {...a}; for (const k of Object.keys(b)) r[k] = simples(a[k]) && simples(b[k]) ? mesclar(a[k], b[k]) : b[k]; return r; }''',
"n8_eventos": '''class Emissor {
  constructor() { this.m = new Map(); }
  on(e, fn, once = false) { if (!this.m.has(e)) this.m.set(e, []); this.m.get(e).push({fn, once}); }
  once(e, fn) { this.on(e, fn, true); }
  off(e, fn) { this.m.set(e, (this.m.get(e) || []).filter(o => o.fn !== fn)); }
  emit(e, ...a) { const l = [...(this.m.get(e) || [])]; for (const o of l) { if (o.once) this.m.set(e, this.m.get(e).filter(x => x !== o)); o.fn(...a); } return l.length > 0; }
}''',
"n9_tempo": '''function formatarTempo(s) {
  if (!Number.isInteger(s) || s < 0) throw new RangeError('segundos');
  const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + 'h' : '') + (m ? m + 'm' : '') + (x ? x + 's' : '') || '0s';
}''',
"n10_memoizar": '''function memoizar(fn) {
  const raiz = {filhos: new Map()};
  return function (...a) { let n = raiz; for (const x of a) { if (!n.filhos.has(x)) n.filhos.set(x, {filhos: new Map()}); n = n.filhos.get(x); }
    if (!('v' in n)) n.v = fn.apply(this, a); return n.v; };
}''',
}

# (tarefa, o que está errado, trecho certo, trecho trocado)
DEFEITOS = [
    ("n1_romano", "não valida a faixa", "if not 1 <= n <= 3999: raise ValueError(n)", "pass"),
    ("n2_cpf", "não confere o segundo dígito", "(9, 10))", "(9,))"),
    ("n2_cpf", "aceita dígitos iguais", "if len(set(d)) == 1: return False", "pass"),
    ("n3_faixas", "não tira repetidos", "sorted(set(ns))", "sorted(ns)"),
    ("n4_csv", "ignora aspas duplas dentro do campo", "c += '\"'; i += 1", "i += 1"),
    ("n5_topologica", "não vê ciclo", 'raise ValueError("ciclo")', "return"),
    ("n6_repetir", "chama uma vez a mais", "i >= vezes", "i > vezes"),
    ("n7_mesclar", "mescla rasa", "simples(a[k]) && simples(b[k])", "false"),
    ("n8_eventos", "once nunca sai", "if (o.once)", "if (false)"),
    ("n9_tempo", "zero vira texto vazio", " || '0s'", ""),
    ("n10_memoizar", "undefined não fica guardado", "!('v' in n)", "n.v === undefined"),
]
