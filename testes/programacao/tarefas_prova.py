"""Mais 20 tarefas, 10 em Python e 10 em JavaScript, reservadas para a segunda prova.

Foram escritas antes de escolher a mudança do menu e não servem para ajuste. O formato é o de
tarefas_novas.py. Em EXEMPLOS só entra o que já está no enunciado.
"""
from tarefas import EX, SO
from tarefas_novas import _JS

PEDIDOS = {
    "p1_cesar": "Escreva em Python a função cifrar(texto, desloc), que troca cada letra de a a z pela que está `desloc` posições à frente no alfabeto, voltando ao começo depois do z: cifrar('xyz', 3) dá 'abc'. Maiúsculas continuam maiúsculas. O deslocamento pode ser negativo ou maior que 26. Qualquer outro caractere, inclusive letra acentuada, fica como está." + SO,
    "p2_pares": "Escreva em Python a função fechado(texto), que devolve True se todos os (), [] e {} do texto abrem e fecham na ordem certa e False se não: '(a[b])' dá True e '([)]' dá False. Os outros caracteres são ignorados, e texto sem nenhum desses sinais dá True." + SO,
    "p3_comprimir": "Escreva em Python a função comprimir(texto), que troca cada sequência de caracteres iguais pelo caractere seguido da quantidade, sem o número quando a quantidade é 1: 'aaabcc' vira 'a3bc2'. Maiúscula e minúscula são diferentes. Texto vazio devolve ''." + SO,
    "p4_versoes": "Escreva em Python a função comparar_versoes(a, b), que recebe versões como '1.10.2' e devolve -1 se a for mais antiga que b, 1 se for mais nova e 0 se forem iguais. As partes são comparadas como números, então '1.10' é mais nova que '1.9'. Partes que faltam valem zero: '1.2' e '1.2.0' são iguais." + SO,
    "p5_minutos": "Escreva em Python a função minutos_entre(inicio, fim), que recebe dois horários no formato 'HH:MM', de '00:00' a '23:59', e devolve quantos minutos há do início ao fim. Se o fim for menor que o início, ele é do dia seguinte: de '23:30' a '00:15' são 45. Horários iguais dão 0. Horário fora do formato, sempre com dois dígitos em cada parte, ou fora da faixa levanta ValueError." + EX,
    "p6_girar": "Escreva em Python a função girar(matriz), que recebe uma lista de linhas e devolve uma nova matriz, em lista de listas, girada 90 graus no sentido horário: [[1, 2], [3, 4]] vira [[3, 1], [4, 2]]. A matriz pode não ser quadrada. Matriz vazia devolve []. Não altere a matriz recebida." + EX,
    "p7_achatar": "Escreva em Python a função achatar(lista), que devolve uma nova lista com os itens das listas internas, em qualquer profundidade, na mesma ordem: [1, [2, [3]], []] vira [1, 2, 3]. Só listas são abertas: textos, tuplas e dicionários entram inteiros. Não altere a lista recebida." + SO,
    "p8_medias": "Escreva em Python a função medias(valores, janela), que devolve a lista com a média de cada grupo de `janela` valores seguidos: medias([1, 2, 3, 4], 2) dá [1.5, 2.5, 3.5]. Se houver menos valores que a janela, devolve []. Se a janela for menor que 1, levanta ValueError." + SO,
    "p9_centavos": "Escreva em Python a função ler_reais(texto), que converte um valor no padrão brasileiro em centavos (int): 'R$ 1.234,50' dá 123450. O sinal de menos, quando há, vem antes do R$: '-R$ 0,05' dá -5. O formato é sempre R$, um espaço, os reais com ponto separando os milhares, vírgula e dois dígitos. Qualquer outro formato, como 'R$ 1234,50' ou 'R$ 10', levanta ValueError." + EX,
    "p10_modelo": "Escreva em Python a função preencher(modelo, dados), que troca cada {nome} do modelo por str(dados['nome']): preencher('Oi, {quem}!', {'quem': 'Ana'}) dá 'Oi, Ana!'. Nomes têm só letras, números e _. '{{' vira '{' e '}}' vira '}', sem troca. Se o nome não estiver nos dados, levanta KeyError. O texto que entrou no lugar de um nome não é processado de novo." + EX,
    "p11_fila": "Escreva em JavaScript a classe FilaPrioridade com os métodos inserir(valor, prioridade) e retirar() e a propriedade somente leitura tamanho. retirar() remove e devolve o valor de maior prioridade; entre prioridades iguais, sai primeiro o que entrou primeiro. Com a fila vazia, devolve undefined." + SO,
    "p12_consulta": "Escreva em JavaScript a função lerConsulta(texto), que converte uma query string em objeto simples: 'a=1&b=2' vira {a: '1', b: '2'}. Um '?' no começo é ignorado. Chave repetida vira array, na ordem: 'a=1&a=2' vira {a: ['1', '2']}. Chaves e valores são decodificados, e + vale espaço. Chave sem = fica com ''. Só o primeiro = separa a chave do valor. Texto vazio devolve {}." + SO,
    "p13_diferenca": "Escreva em JavaScript a função diferenca(antes, depois), que compara dois objetos simples, só no primeiro nível, e devolve {adicionadas, removidas, alteradas}, cada uma um array de chaves em ordem alfabética. Uma chave está alterada quando existe nos dois e os valores são diferentes por Object.is. Exemplo: diferenca({a: 1, b: 2}, {b: 3, c: 4}) devolve {adicionadas: ['c'], removidas: ['a'], alteradas: ['b']}." + EX,
    "p14_ordenar": "Escreva em JavaScript a função ordenarPor(lista, ...chaves), que devolve um novo array com os objetos ordenados pela primeira chave, usando as seguintes para desempatar. Uma chave que começa com '-' ordena do maior para o menor: ordenarPor(pessoas, '-idade', 'nome'). Os valores são números ou textos, comparados com < e >. Empate em todas as chaves mantém a ordem original. Não altere a lista recebida." + SO,
    "p15_limite": "Escreva em JavaScript a função comLimite(promessa, ms), que devolve uma Promise com o mesmo resultado ou o mesmo erro da promessa recebida. Se ela não terminar em `ms` milissegundos, rejeita com um Error de mensagem 'tempo esgotado'. Quando a promessa termina antes, o temporizador é cancelado, para não segurar o processo." + EX,
    "p16_serie": "Escreva em JavaScript a função assíncrona emSerie(funcoes), que recebe um array de funções, síncronas ou assíncronas, e chama uma de cada vez, só começando a próxima quando a anterior terminar. Cada uma recebe o resultado da anterior, e a primeira recebe undefined. Resolve com o array de todos os resultados. Se uma falhar, rejeita com esse erro e não chama as seguintes. Array vazio resolve com []." + SO,
    "p17_truncar": "Escreva em JavaScript a função truncar(texto, max). Se o texto tiver até `max` caracteres, devolve o próprio texto. Se tiver mais, devolve o maior começo formado por palavras inteiras, sem espaço no fim, seguido de '…', com no máximo `max` caracteres no total: truncar('uma frase longa', 11) dá 'uma frase…'. Se nem a primeira palavra couber, corta a palavra no meio: truncar('paralelepípedo', 5) dá 'para…'. As palavras são separadas por um espaço." + EX,
    "p18_iguais": "Escreva em JavaScript a função iguais(a, b), que diz se dois valores são iguais por conteúdo. Os valores são primitivos, arrays e objetos simples, em qualquer profundidade. A ordem das chaves não importa, NaN é igual a NaN, um array nunca é igual a um objeto e não há conversão de tipo: 1 e '1' são diferentes. Uma chave com valor undefined é diferente de chave ausente." + SO,
    "p19_camel": "Escreva em JavaScript a função paraCamel(valor), que devolve uma cópia em que as chaves dos objetos simples passam de snake_case para camelCase, em qualquer profundidade, inclusive dentro de arrays: {nome_completo: 'Ana', lista_de_ids: [{id_do_item: 1}]} vira {nomeCompleto: 'Ana', listaDeIds: [{idDoItem: 1}]}. Um _ no começo da chave é mantido: _id_interno vira _idInterno. Os valores, inclusive textos e null, não mudam. Não altere o que recebeu." + EX,
    "p20_faixa": "Escreva em JavaScript a função faixa(inicio, fim, passo = 1), que devolve um array de inicio até antes de fim, de passo em passo: faixa(0, 5, 2) dá [0, 2, 4]. Com passo negativo a contagem desce: faixa(3, 0, -1) dá [3, 2, 1]. Se o passo não levar em direção ao fim, devolve []. Passo zero lança RangeError. Os argumentos são inteiros." + SO,
}

NOMES = {
    "p1_cesar": "Cifra de César (Python)", "p2_pares": "Conferir parênteses (Python)", "p3_comprimir": "Comprimir repetidos (Python)",
    "p4_versoes": "Comparar versões (Python)", "p5_minutos": "Minutos entre horários (Python)", "p6_girar": "Girar matriz (Python)",
    "p7_achatar": "Achatar listas (Python)", "p8_medias": "Média móvel (Python)", "p9_centavos": "Ler valor em reais (Python)",
    "p10_modelo": "Preencher modelo de texto (Python)", "p11_fila": "Fila de prioridade (JavaScript)", "p12_consulta": "Ler query string (JavaScript)",
    "p13_diferenca": "Diferença entre objetos (JavaScript)", "p14_ordenar": "Ordenar por várias chaves (JavaScript)",
    "p15_limite": "Promise com tempo limite (JavaScript)", "p16_serie": "Funções em série (JavaScript)", "p17_truncar": "Truncar texto (JavaScript)",
    "p18_iguais": "Igualdade profunda (JavaScript)", "p19_camel": "Chaves para camelCase (JavaScript)", "p20_faixa": "Faixa de números (JavaScript)",
}


def _py(nome, casos, ruins="()", mutavel=False, aceita_float=False):
    """Testes no formato (argumentos, esperado), mais os argumentos que têm de levantar ValueError."""
    return ("py", f'''
import copy
for args, esp in {casos}:
    orig = copy.deepcopy(args); v = {nome}(*args)
    assert v == esp and (type(v) is type(esp) or {aceita_float} and type(v) is float), f"{{orig}} deu {{v!r}}"
    assert not {mutavel} or args == orig, "alterou a entrada"
for args in {ruins}:
    try: v = {nome}(*args)
    except ValueError: continue
    raise AssertionError(f"aceitou {{args}} (deu {{v!r}})")
print("OK")
''')


TESTES = {
    "p1_cesar": _py("cifrar", "[(('xyz',3),'abc'),(('Olá, Zé!',1),'Pmá, Aé!'),(('abc',-1),'zab'),(('Abc',27),'Bcd'),(('abc',0),'abc'),(('abc',-53),'zab'),(('',5),''),(('a1b2',2),'c1d2')]"),
    "p2_pares": _py("fechado", "[(('(a[b])',),True),(('([)]',),False),(('',),True),(('abc',),True),(('(',),False),((')',),False),(('{[()]}()',),True),((')(',),False),(('(]',),False),(('((a)',),False)]"),
    "p3_comprimir": _py("comprimir", "[(('aaabcc',),'a3bc2'),(('',),''),(('a',),'a'),(('aA',),'aA'),(('aabaa',),'a2ba2'),(('z'*12,),'z12'),(('  x',),' 2x')]"),
    "p4_versoes": _py("comparar_versoes", "[(('1.10','1.9'),1),(('1.2','1.2.0'),0),(('1.2','1.2.1'),-1),(('2','1.9.9'),1),(('1.0.0','1'),0),(('0.9','1'),-1),(('1.02','1.2'),0),(('10.0','9.9'),1)]"),
    "p5_minutos": _py("minutos_entre", "[(('23:30','00:15'),45),(('08:00','09:30'),90),(('10:10','10:10'),0),(('00:00','23:59'),1439),(('00:01','00:00'),1439)]",
                      "[('24:00','10:00'),('10:60','11:00'),('8:00','09:00'),('','09:00'),('08:00','9h'),('08:00:00','09:00'),('-1:00','09:00'),('08:00','09:5'),(' 8:00','09:00'),('+8:00','09:00')]", aceita_float=True),
    "p6_girar": _py("girar", "[(([[1,2],[3,4]],),[[3,1],[4,2]]),(([[1,2,3],[4,5,6]],),[[4,1],[5,2],[6,3]]),(([],),[]),(([[1]],),[[1]]),(([[1],[2]],),[[2,1]])]", mutavel=True),
    "p7_achatar": _py("achatar", "[(([1,[2,[3]],[]],),[1,2,3]),(([],),[]),((['ab',['cd']],),['ab','cd']),(([(1,2),[(3,[4])]],),[(1,2),(3,[4])]),(([[[[5]]],{'a':[1]}],),[5,{'a':[1]}]),(([None,[0,'']],),[None,0,''])]", mutavel=True),
    "p8_medias": ("py", '''
for v, j, esp in [([1,2,3,4],2,[1.5,2.5,3.5]),([1,2],3,[]),([],1,[]),([2,4],2,[3]),([5,7],1,[5,7]),([1,2,3,6],3,[2,11/3])]:
    r = medias(v, j)
    assert len(r) == len(esp) and all(abs(a - b) < 1e-9 for a, b in zip(r, esp)), f"{v}, {j} deu {r}"
for v, j in [([1,2],0),([1,2],-1),([],0)]:
    try: r = medias(v, j)
    except ValueError: continue
    raise AssertionError(f"aceitou janela {j} (deu {r})")
print("OK")
'''),
    "p9_centavos": _py("ler_reais", "[(('R$ 1.234,50',),123450),(('-R$ 0,05',),-5),(('R$ 0,00',),0),(('R$ 999,99',),99999),(('R$ 1.234.567,89',),123456789),(('-R$ 10,00',),-1000)]",
                       "[('R$ 1234,50',),('R$ 10',),('10,00',),('R$10,00',),('R$ 1.23,00',),('R$ -1,00',),('',),('R$ 1,5',),('R$ 1.234.56,00',),('R$ 1,000',)]"),
    "p10_modelo": ("py", '''
for args, esp in [(('Oi, {quem}!',{'quem':'Ana'}),'Oi, Ana!'),(('{a}{b}{a}',{'a':1,'b':None}),'1None1'),(('{{a}}',{'a':1}),'{a}'),(('{{{a}}}',{'a':1}),'{1}'),
                  (('{a}',{'a':'{b}','b':'x'}),'{b}'),(('{a}',{'a':'{{'}),'{{'),(('',{}),''),(('sem nada',{'a':1}),'sem nada'),(('{nome_2}',{'nome_2':'ok'}),'ok')]:
    v = preencher(*args); assert v == esp, f"{args} deu {v!r}"
try: v = preencher('{x}', {'y': 1})
except KeyError: pass
else: raise AssertionError(f"nome ausente deu {v!r}")
print("OK")
'''),
    "p11_fila": ("js", _JS % r'''
  const f = new FilaPrioridade(); assert.strictEqual(f.retirar(), undefined, 'vazia'); assert.strictEqual(f.tamanho, 0);
  try { f.tamanho = 9; } catch {} assert.strictEqual(f.tamanho, 0, 'tamanho aceitou escrita');
  f.inserir('a', 1); f.inserir('b', 5); f.inserir('c', 5); f.inserir('d', -2); f.inserir('e', 10); f.inserir('g', 1);
  assert.strictEqual(f.tamanho, 6, 'tamanho ' + f.tamanho); const r = []; for (let i = 0; i < 6; i++) r.push(f.retirar());
  assert.deepStrictEqual(r, ['e', 'b', 'c', 'a', 'g', 'd'], JSON.stringify(r)); assert.strictEqual(f.tamanho, 0); assert.strictEqual(f.retirar(), undefined);
  f.inserir(0, 0); assert.strictEqual(f.retirar(), 0, 'valor 0');
  const h = new FilaPrioridade(); for (let i = 0; i < 40; i++) h.inserir(i, i % 3); const s = []; while (h.tamanho) s.push(h.retirar());
  assert.deepStrictEqual(s, [2, 1, 0].flatMap(p => [...Array(40).keys()].filter(i => i % 3 === p)), 'ordem de chegada');'''),
    "p12_consulta": ("js", _JS % r'''
  const T = [['a=1&b=2', {a: '1', b: '2'}], ['?a=1', {a: '1'}], ['a=1&a=2&a=3', {a: ['1', '2', '3']}], ['', {}], ['?', {}], ['a', {a: ''}], ['a=', {a: ''}],
             ['q=ol%C3%A1+mundo', {q: 'olá mundo'}], ['a=b=c', {a: 'b=c'}], ['n%20m=1', {'n m': '1'}], ['a=1%2B1', {a: '1+1'}], ['a=&a=', {a: ['', '']}], ['a=1?2', {a: '1?2'}]];
  for (const [t, e] of T) { const v = lerConsulta(t); assert.deepStrictEqual({...v}, e, t + ' deu ' + JSON.stringify(v)); }'''),
    "p13_diferenca": ("js", _JS % r'''
  const T = [[{a: 1, b: 2}, {b: 3, c: 4}, ['c'], ['a'], ['b']], [{}, {}, [], [], []], [{x: NaN}, {x: NaN}, [], [], []], [{x: 0}, {x: -0}, [], [], ['x']],
             [{}, {z: 1, a: 1, m: 1}, ['a', 'm', 'z'], [], []], [{a: undefined}, {}, [], ['a'], []], [{}, {a: undefined}, ['a'], [], []], [{x: 1}, {x: '1'}, [], [], ['x']],
             [{z: 1, y: 1, toString: 1}, {z: 2, y: 2}, [], ['toString'], ['y', 'z']]];
  for (const [a, b, adicionadas, removidas, alteradas] of T) { const v = diferenca(a, b); assert.deepStrictEqual(v, {adicionadas, removidas, alteradas}, 'deu ' + JSON.stringify(v)); }'''),
    "p14_ordenar": ("js", _JS % r'''
  const l = [{n: 'b', i: 2, k: 1}, {n: 'a', i: 2, k: 2}, {n: 'c', i: 10, k: 3}, {n: 'a', i: 2, k: 4}], c = JSON.stringify(l), k = (...x) => ordenarPor(l, ...x).map(o => o.k).join();
  assert.strictEqual(k('-i', 'n'), '3,2,4,1'); assert.strictEqual(k('n'), '2,4,1,3'); assert.strictEqual(k('i'), '1,2,4,3', 'estável ou numérica'); assert.strictEqual(k('-n', 'k'), '3,1,2,4');
  assert.strictEqual(k('-i'), '3,1,2,4', 'estável no decrescente'); assert.strictEqual(k('i', '-n'), '1,2,4,3'); assert.strictEqual(JSON.stringify(l), c, 'alterou a lista');
  assert.deepStrictEqual(ordenarPor([], 'a'), []); assert.strictEqual(ordenarPor([{n: 'ana'}, {n: 'Zé'}], 'n')[0].n, 'Zé', 'não comparou com < e >');
  const u = [{n: 1}]; assert.ok(ordenarPor(u, 'n') !== u, 'devolveu a própria lista');'''),
    "p15_limite": ("js", _JS % r'''
  assert.strictEqual(await comLimite(sleep(5).then(() => 7), 200), 7); let e = null;
  try { await comLimite(Promise.reject(new TypeError('x')), 100); } catch (x) { e = x; } assert.ok(e instanceof TypeError && e.message === 'x', 'não repassou o erro');
  e = null; let t = Date.now(); try { await comLimite(sleep(400), 30); } catch (x) { e = x; }
  assert.ok(e instanceof Error && e.message === 'tempo esgotado', 'deu ' + e); assert.ok(Date.now() - t < 300, 'demorou para desistir');
  const S = globalThis.setTimeout, C = globalThis.clearTimeout, vivos = new Set();
  globalThis.setTimeout = (f, m, ...a) => { const h = S(() => { vivos.delete(h); f(...a); }, m); vivos.add(h); return h; }; globalThis.clearTimeout = h => { vivos.delete(h); C(h); };
  await comLimite(Promise.resolve(1), 5000); await new Promise(r => setImmediate(r)); const n1 = vivos.size;
  try { await comLimite(Promise.reject(new Error('y')), 5000); } catch {} await new Promise(r => setImmediate(r)); const n2 = vivos.size;
  globalThis.setTimeout = S; globalThis.clearTimeout = C; for (const h of vivos) C(h);
  assert.strictEqual(n1, 0, 'não cancelou o temporizador'); assert.strictEqual(n2, 0, 'não cancelou o temporizador depois do erro');'''),
    "p16_serie": ("js", _JS % r'''
  const log = []; const r = await emSerie([async x => { log.push('a', x); await sleep(20); log.push('fim'); return 1; }, x => { log.push('b', x); return x + 1; }, async x => x * 10]);
  assert.deepStrictEqual(r, [1, 2, 20], JSON.stringify(r)); assert.deepStrictEqual(log, ['a', undefined, 'fim', 'b', 1], 'ordem das chamadas'); assert.deepStrictEqual(await emSerie([]), []);
  let n = 0, e = null; try { await emSerie([() => 1, () => { throw new TypeError('x'); }, () => { n++; }]); } catch (x) { e = x; }
  assert.ok(e instanceof TypeError, 'não repassou o erro'); assert.strictEqual(n, 0, 'continuou depois do erro');
  e = null; try { await emSerie([async () => { throw new RangeError('y'); }]); } catch (x) { e = x; } assert.ok(e instanceof RangeError); assert.deepStrictEqual(await emSerie([() => undefined, x => x === undefined]), [undefined, true]);'''),
    "p17_truncar": ("js", _JS % r'''
  for (const [t, m, s] of [['uma frase longa', 11, 'uma frase…'], ['paralelepípedo', 5, 'para…'], ['curto', 5, 'curto'], ['', 3, ''], ['uma frase longa', 10, 'uma frase…'], ['uma frase longa', 9, 'uma…'],
                            ['uma frase longa', 15, 'uma frase longa'], ['uma frase longa', 14, 'uma frase…'], ['ab cd', 3, 'ab…'], ['ab cd', 2, 'a…'], ['abc def', 4, 'abc…'], ['abc def', 5, 'abc…']])
    assert.strictEqual(truncar(t, m), s, JSON.stringify([t, m]) + ' deu ' + JSON.stringify(truncar(t, m)));'''),
    "p18_iguais": ("js", _JS % r'''
  for (const [a, b, s] of [[1, 1, true], [1, '1', false], [NaN, NaN, true], [null, undefined, false], [null, {}, false], [{}, null, false], [[1], {0: 1}, false], [{0: 1}, [1], false], [[], {}, false],
       [{a: 1, b: 2}, {b: 2, a: 1}, true], [{a: undefined}, {}, false], [{a: undefined}, {b: undefined}, false], [{a: undefined}, {b: 1}, false], [[1, [2, {c: 3}]], [1, [2, {c: 3}]], true], [[1, [2, {c: 3}]], [1, [2, {c: 4}]], false],
       [[1, 2], [1], false], [[1], [1, 2], false], [[1, 2], [2, 1], false], [{a: NaN}, {a: NaN}, true], ['', false, false], [null, null, true], [{a: {b: null}}, {a: {b: null}}, true]])
    assert.strictEqual(iguais(a, b), s, require('util').inspect([a, b]) + ' deu ' + iguais(a, b));'''),
    "p19_camel": ("js", _JS % r'''
  const o = {nome_completo: 'Ana', lista_de_ids: [{id_do_item: 1}], _id_interno: 2, sub_item: {a_b: null}, ok: 'nao_mexe', jaCamel: [1, 'x_y', [{q_w: 0}]]}, c = JSON.stringify(o);
  assert.deepStrictEqual(paraCamel(o), {nomeCompleto: 'Ana', listaDeIds: [{idDoItem: 1}], _idInterno: 2, subItem: {aB: null}, ok: 'nao_mexe', jaCamel: [1, 'x_y', [{qW: 0}]]}, JSON.stringify(paraCamel(o)));
  assert.strictEqual(JSON.stringify(o), c, 'alterou a entrada'); assert.strictEqual(paraCamel(null), null); assert.strictEqual(paraCamel('a_b'), 'a_b'); assert.deepStrictEqual(paraCamel([{a_b: 1}]), [{aB: 1}]); assert.deepStrictEqual(paraCamel({}), {});'''),
    "p20_faixa": ("js", _JS % r'''
  for (const [a, s] of [[[0, 5, 2], [0, 2, 4]], [[3, 0, -1], [3, 2, 1]], [[0, 3], [0, 1, 2]], [[2, 2], []], [[0, 3, -1], []], [[3, 0], []], [[-2, 1], [-2, -1, 0]], [[5, 0, -2], [5, 3, 1]], [[0, 4, 2], [0, 2]], [[0, 1, 9], [0]]])
    assert.deepStrictEqual(faixa(...a), s, JSON.stringify(a) + ' deu ' + JSON.stringify(faixa(...a)));
  for (const a of [[0, 5, 0], [2, 2, 0]]) { let e = null; try { faixa(...a); } catch (x) { e = x; } assert.ok(e instanceof RangeError, 'passo zero'); }'''),
}

EXEMPLOS = {
    "p1_cesar": ["cifrar('xyz', 3) -> 'abc'"],
    "p2_pares": ["fechado('(a[b])') -> True", "fechado('([)]') -> False"],
    "p3_comprimir": ["comprimir('aaabcc') -> 'a3bc2'", "comprimir('') -> ''"],
    "p4_versoes": ["comparar_versoes('1.10', '1.9') -> 1", "comparar_versoes('1.2', '1.2.0') -> 0"],
    "p5_minutos": ["minutos_entre('23:30', '00:15') -> 45", "minutos_entre('10:00', '10:00') -> 0", "minutos_entre('24:00', '10:00') -> erro ValueError"],
    "p6_girar": ["girar([[1, 2], [3, 4]]) -> [[3, 1], [4, 2]]", "girar([]) -> []"],
    "p7_achatar": ["achatar([1, [2, [3]], []]) -> [1, 2, 3]"],
    "p8_medias": ["medias([1, 2, 3, 4], 2) -> [1.5, 2.5, 3.5]", "medias([1], 2) -> []", "medias([1], 0) -> erro ValueError"],
    "p9_centavos": ["ler_reais('R$ 1.234,50') -> 123450", "ler_reais('-R$ 0,05') -> -5", "ler_reais('R$ 1234,50') -> erro ValueError", "ler_reais('R$ 10') -> erro ValueError"],
    "p10_modelo": ["preencher('Oi, {quem}!', {'quem': 'Ana'}) -> 'Oi, Ana!'", "preencher('{x}', {}) -> erro KeyError"],
    "p11_fila": ["const f = new FilaPrioridade();", "f.retirar() -> undefined", "f.inserir('a', 1); f.inserir('b', 2);", "f.tamanho -> 2", "f.retirar() -> 'b'"],
    "p12_consulta": ["lerConsulta('a=1&b=2') -> {a: '1', b: '2'}", "lerConsulta('a=1&a=2') -> {a: ['1', '2']}", "lerConsulta('') -> {}"],
    "p13_diferenca": ["diferenca({a: 1, b: 2}, {b: 3, c: 4}) -> {adicionadas: ['c'], removidas: ['a'], alteradas: ['b']}"],
    "p14_ordenar": ["ordenarPor([{nome: 'b', idade: 1}, {nome: 'a', idade: 1}, {nome: 'c', idade: 2}], '-idade', 'nome') -> [{nome: 'c', idade: 2}, {nome: 'a', idade: 1}, {nome: 'b', idade: 1}]"],
    "p15_limite": ["comLimite(Promise.resolve(7), 50) -> 7", "comLimite(new Promise(() => {}), 20) -> erro Error"],
    "p16_serie": ["emSerie([() => 1, async x => x + 1]) -> [1, 2]", "emSerie([]) -> []", "emSerie([() => { throw new TypeError('x'); }]) -> erro TypeError"],
    "p17_truncar": ["truncar('uma frase longa', 11) -> 'uma frase…'", "truncar('paralelepípedo', 5) -> 'para…'"],
    "p18_iguais": ["iguais(1, '1') -> false", "iguais(NaN, NaN) -> true", "iguais({a: 1, b: 2}, {b: 2, a: 1}) -> true"],
    "p19_camel": ["paraCamel({nome_completo: 'Ana', lista_de_ids: [{id_do_item: 1}]}) -> {nomeCompleto: 'Ana', listaDeIds: [{idDoItem: 1}]}", "paraCamel({_id_interno: 1}) -> {_idInterno: 1}"],
    "p20_faixa": ["faixa(0, 5, 2) -> [0, 2, 4]", "faixa(3, 0, -1) -> [3, 2, 1]", "faixa(0, 5, 0) -> erro RangeError"],
}

GABARITO = {
"p1_cesar": '''def cifrar(texto, desloc):
    def t(c):
        for b in (65, 97):
            if b <= ord(c) < b + 26: return chr((ord(c) - b + desloc) % 26 + b)
        return c
    return "".join(map(t, texto))''',
"p2_pares": '''def fechado(texto):
    par, p = {")": "(", "]": "[", "}": "{"}, []
    for c in texto:
        if c in "([{": p.append(c)
        elif c in par and (not p or p.pop() != par[c]): return False
    return not p''',
"p3_comprimir": '''from itertools import groupby
def comprimir(texto):
    return "".join(c + (str(n) if n > 1 else "") for c, n in ((c, len(list(g))) for c, g in groupby(texto)))''',
"p4_versoes": '''from itertools import zip_longest
def comparar_versoes(a, b):
    for x, y in zip_longest(map(int, a.split(".")), map(int, b.split(".")), fillvalue=0):
        if x != y: return -1 if x < y else 1
    return 0''',
"p5_minutos": '''import re
def minutos_entre(inicio, fim):
    def m(t):
        if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", t): raise ValueError(t)
        return int(t[:2]) * 60 + int(t[3:])
    return (m(fim) - m(inicio)) % 1440''',
"p6_girar": '''def girar(matriz):
    return [list(l) for l in zip(*matriz[::-1])]''',
"p7_achatar": '''def achatar(lista):
    r = []
    for x in lista: r.extend(achatar(x) if isinstance(x, list) else [x])
    return r''',
"p8_medias": '''def medias(valores, janela):
    if janela < 1: raise ValueError(janela)
    return [sum(valores[i:i + janela]) / janela for i in range(len(valores) - janela + 1)]''',
"p9_centavos": r'''import re
def ler_reais(texto):
    m = re.fullmatch(r"(-?)R\$ (\d{1,3}(?:\.\d{3})*),(\d{2})", texto)
    if not m: raise ValueError(texto)
    return int(m[2].replace(".", "") + m[3]) * (-1 if m[1] else 1)''',
"p10_modelo": r'''import re
def preencher(modelo, dados):
    return re.sub(r"\{\{|\}\}|\{(\w+)\}", lambda m: str(dados[m[1]]) if m[1] else m[0][0], modelo)''',
"p11_fila": '''class FilaPrioridade {
  #l = [];
  get tamanho() { return this.#l.length; }
  inserir(v, p) { let i = this.#l.length; while (i > 0 && this.#l[i - 1].p < p) i--; this.#l.splice(i, 0, {v, p}); }
  retirar() { return this.#l.shift()?.v; }
}''',
"p12_consulta": '''function lerConsulta(texto) {
  const r = {}; for (const [k, v] of new URLSearchParams(texto)) r[k] = !Object.hasOwn(r, k) ? v : Array.isArray(r[k]) ? [...r[k], v] : [r[k], v]; return r;
}''',
"p13_diferenca": '''function diferenca(a, b) {
  const t = (o, k) => Object.prototype.hasOwnProperty.call(o, k), A = Object.keys(a).sort(), B = Object.keys(b).sort();
  return {adicionadas: B.filter(k => !t(a, k)), removidas: A.filter(k => !t(b, k)), alteradas: A.filter(k => t(b, k) && !Object.is(a[k], b[k]))};
}''',
"p14_ordenar": '''function ordenarPor(lista, ...chaves) {
  return [...lista].sort((a, b) => { for (const c of chaves) { const d = c[0] === '-', k = d ? c.slice(1) : c; if (a[k] < b[k]) return d ? 1 : -1; if (a[k] > b[k]) return d ? -1 : 1; } return 0; });
}''',
"p15_limite": '''function comLimite(promessa, ms) {
  let t; const limite = new Promise((_, r) => { t = setTimeout(() => r(new Error('tempo esgotado')), ms); });
  return Promise.race([promessa, limite]).finally(() => clearTimeout(t));
}''',
"p16_serie": '''async function emSerie(funcoes) {
  const r = []; let x; for (const f of funcoes) { x = await f(x); r.push(x); } return r;
}''',
"p17_truncar": '''function truncar(texto, max) {
  if (texto.length <= max) return texto;
  const i = texto.lastIndexOf(' ', max - 1); return (i > 0 ? texto.slice(0, i) : texto.slice(0, max - 1)) + '…';
}''',
"p18_iguais": '''function iguais(a, b) {
  if (typeof a !== 'object' || typeof b !== 'object' || !a || !b) return a === b || (a !== a && b !== b);
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const k = Object.keys(a); return k.length === Object.keys(b).length && k.every(x => Object.hasOwn(b, x) && iguais(a[x], b[x]));
}''',
"p19_camel": '''function paraCamel(v) {
  if (Array.isArray(v)) return v.map(paraCamel);
  if (v === null || typeof v !== 'object') return v;
  return Object.fromEntries(Object.entries(v).map(([k, x]) => [k.replace(/(?<=[^_])_+([a-z0-9])/g, (_, c) => c.toUpperCase()), paraCamel(x)]));
}''',
"p20_faixa": '''function faixa(inicio, fim, passo = 1) {
  if (passo === 0) throw new RangeError('passo');
  const r = []; for (let i = inicio; passo > 0 ? i < fim : i > fim; i += passo) r.push(i); return r;
}''',
}

# (tarefa, o que está errado, trecho certo, trecho trocado)
DEFEITOS = [
    ("p1_cesar", "não dá a volta", "% 26 + b", "+ b"),
    ("p2_pares", "aceita aberto no fim", "return not p", "return True"),
    ("p3_comprimir", "escreve o 1", ' if n > 1 else ""', ' if n > 0 else ""'),
    ("p4_versoes", "compara como texto", "map(int, a.split(\".\")), map(int, b.split(\".\")), fillvalue=0", "a.split(\".\"), b.split(\".\"), fillvalue=\"0\""),
    ("p5_minutos", "não vira o dia", " % 1440", ""),
    ("p6_girar", "gira para o outro lado", "zip(*matriz[::-1])", "list(zip(*matriz))[::-1]"),
    ("p7_achatar", "abre tuplas", "isinstance(x, list)", "isinstance(x, (list, tuple))"),
    ("p8_medias", "não valida a janela", "if janela < 1: raise ValueError(janela)", "pass"),
    ("p9_centavos", "aceita milhar sem ponto", r"\d{1,3}(?:\.\d{3})*", r"[\d.]+"),
    ("p10_modelo", "ignora chaves duplas", r"\{\{|\}\}|", ""),
    ("p11_fila", "inverte os empates", "[i - 1].p < p", "[i - 1].p <= p"),
    ("p12_consulta", "não junta repetidas", "!Object.hasOwn(r, k) ? v", "true ? v"),
    ("p13_diferenca", "usa === no lugar de Object.is", "!Object.is(a[k], b[k])", "a[k] !== b[k]"),
    ("p14_ordenar", "ignora o -", "const d = c[0] === '-'", "const d = false"),
    ("p15_limite", "não cancela o temporizador", ".finally(() => clearTimeout(t))", ""),
    ("p16_serie", "não espera", "await f(x)", "f(x)"),
    ("p17_truncar", "passa do máximo", "max - 1); return", "max); return"),
    ("p18_iguais", "undefined igual a ausente", "Object.hasOwn(b, x) && ", ""),
    ("p19_camel", "não entra em arrays", "return v.map(paraCamel)", "return v"),
    ("p20_faixa", "inclui o fim", "i < fim", "i <= fim"),
    ("p5_minutos", "aceita espaço e sinal na hora", '''if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", t): raise ValueError(t)
        return int(t[:2]) * 60 + int(t[3:])''', '''h, _, n = t.partition(":")
        if len(h) != 2 or len(n) != 2 or not (0 <= int(h) < 24 and 0 <= int(n) < 60): raise ValueError(t)
        return int(h) * 60 + int(n)'''),
    ("p11_fila", "deixa escrever em tamanho", "get tamanho() { return this.#l.length; }",
     "#t; get tamanho() { return this.#t ?? this.#l.length; } set tamanho(v) { this.#t = v; }"),
    ("p12_consulta", "tira todos os ?", "new URLSearchParams(texto)", "new URLSearchParams(texto.replaceAll('?', ''))"),
    ("p14_ordenar", "usa a ordem do idioma no lugar de < e >", "if (a[k] < b[k]) return d ? 1 : -1; if (a[k] > b[k]) return d ? -1 : 1;",
     "const s = typeof a[k] === 'string' ? a[k].localeCompare(b[k]) : a[k] - b[k]; if (s) return d ? -s : s;"),
]
