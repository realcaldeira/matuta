"""As 5 tarefas de programação e os testes ocultos de cada uma."""

SO = " Responda somente o código, sem explicações."
EX = " Explique em uma frase e mostre o código."

PEDIDOS = {
    "t1_intervalos": "Escreva em Python a função mesclar_intervalos(intervalos). Ela recebe uma lista de pares [inicio, fim] em qualquer ordem e devolve uma nova lista com os intervalos sobrepostos ou encostados unidos (por exemplo [1,2] e [2,3] viram [1,3]), ordenada pelo início. Não altere a lista recebida. Lista vazia devolve lista vazia." + SO,
    "t2_duracao": "Escreva em Python a função parse_duracao(texto) que converte textos como '1h30m15s', '45m', '2h' ou '90s' em segundos (int). As unidades aceitas são h, m e s, nessa ordem, cada uma no máximo uma vez, e pelo menos uma deve aparecer. Qualquer outro formato, como '', '10', '5x', '1m2h' ou '1h1h', deve levantar ValueError." + SO,
    "t3_lru": "Escreva em Python a classe CacheLRU(capacidade) com os métodos get(chave), que devolve o valor ou None, e put(chave, valor). Quando a capacidade é excedida, remove o item usado há mais tempo. Tanto get quanto put contam como uso recente." + EX,
    "t4_maplimit": "Escreva em JavaScript a função assíncrona mapLimit(itens, limite, fn). Ela chama fn(item, indice) para cada item, com no máximo `limite` chamadas simultâneas, e resolve com um array de resultados na mesma ordem dos itens. Se alguma chamada rejeitar, mapLimit rejeita com esse erro. Array vazio resolve com []." + SO,
    "t5_agrupar": "Escreva em JavaScript a função agruparPor(itens, fnChave) que devolve um Map em que cada chave é o resultado de fnChave(item) e o valor é o array dos itens com essa chave, na ordem original. As chaves não devem ser convertidas em texto: 1 e '1' são chaves diferentes, e NaN deve formar um único grupo." + EX,
}

NOMES = {
    "t1_intervalos": "Mesclar intervalos (Python)",
    "t2_duracao": "Converter '1h30m' em segundos (Python)",
    "t3_lru": "Cache LRU (Python)",
    "t4_maplimit": "Limitar chamadas simultâneas (JavaScript)",
    "t5_agrupar": "Agrupar em Map (JavaScript)",
}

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
