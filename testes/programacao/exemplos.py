"""Os exemplos que uma pessoa digitaria em /exemplos para cada tarefa, no formato do menu.

Só entra aqui o que já está escrito no enunciado. Os testes ocultos de TESTES conferem mais coisas.
"""

import tarefas_prova

EXEMPLOS = {
    "t1_intervalos": ["lista = [[2, 3], [1, 2]]", "[list(p) for p in mesclar_intervalos(lista)] -> [[1, 3]]", "lista -> [[2, 3], [1, 2]]", "mesclar_intervalos([]) -> []"],
    "t2_duracao": ["parse_duracao('1h30m15s') -> 5415", "parse_duracao('45m') -> 2700", "parse_duracao('2h') -> 7200", "parse_duracao('90s') -> 90",
                   "parse_duracao('') -> erro ValueError", "parse_duracao('10') -> erro ValueError", "parse_duracao('5x') -> erro ValueError",
                   "parse_duracao('1m2h') -> erro ValueError", "parse_duracao('1h1h') -> erro ValueError"],
    "t3_lru": ["c = CacheLRU(2)", "c.put('a', 1)", "c.put('b', 2)", "c.get('a') -> 1", "c.put('c', 3)", "c.get('b') -> None", "c.get('a') -> 1"],
    "t4_maplimit": ["let ativos = 0, pico = 0;",
                    "const dobro = async (x, i) => { ativos++; pico = Math.max(pico, ativos); await new Promise(r => setTimeout(r, 12 - 2 * i)); ativos--; return x * 2; };",
                    "mapLimit([1, 2, 3, 4, 5], 2, dobro) -> [2, 4, 6, 8, 10]", "pico -> 2", "mapLimit([], 2, dobro) -> []",
                    "mapLimit([1], 1, async () => { throw new TypeError('x'); }) -> erro TypeError"],
    "t5_agrupar": ["agruparPor([1, '1', NaN, NaN], x => x) -> new Map([[1, [1]], ['1', ['1']], [NaN, [NaN, NaN]]])"],
    "t6_slug": ["slugify('Olá, Mundo!') -> 'ola-mundo'", "slugify('') -> ''"],
    "t7_reais": ["formatar_reais(1234.5) -> 'R$ 1.234,50'", "formatar_reais(-1234.56) -> '-R$ 1.234,56'"],
    "t8_debounce": ["const chamadas = [], espera = ms => new Promise(r => setTimeout(r, ms));", "const d = debounce((...a) => chamadas.push(a), 40);",
                    "d(1); d(2); await espera(80);", "chamadas -> [[2]]", "d(3); d.cancelar(); await espera(80);", "chamadas -> [[2]]"],
    "t9_blocos": ["dividirEmBlocos([1, 2, 3], 2) -> [[1, 2], [3]]", "dividirEmBlocos([], 2) -> []", "dividirEmBlocos([1], 0) -> erro RangeError"],
    "t10_palavras": ["contarPalavras('Ação, ação 2') -> {'ação': 2, '2': 1}", "contarPalavras('') -> {}"],

    "n1_romano": ["para_romano(4) -> 'IV'", "para_romano(1994) -> 'MCMXCIV'", "para_romano(0) -> erro ValueError", "para_romano(4000) -> erro ValueError"],
    "n2_cpf": ["cpf_valido('529.982.247-25') -> True", "cpf_valido('52998224725') -> True", "cpf_valido('111.111.111-11') -> False", "cpf_valido('abc') -> False"],
    "n3_faixas": ["compactar([1, 2, 3, 5, 7, 8]) -> '1-3,5,7-8'", "compactar([]) -> ''"],
    "n4_csv": ["separar_csv('a,\"b,c\",\"d \"\"e\"\"\"') -> ['a', 'b,c', 'd \"e\"']", "separar_csv('a,,b') -> ['a', '', 'b']"],
    "n5_topologica": ["ordenar_tarefas({'b': ['a'], 'c': ['b']}) -> ['a', 'b', 'c']", "ordenar_tarefas({'a': ['b'], 'b': ['a']}) -> erro ValueError"],
    "n6_repetir": ["let n = 0;", "tentarDeNovo(async () => { n++; if (n < 3) throw new Error('x'); return 'ok'; }, 3, 5) -> 'ok'", "n -> 3",
                   "tentarDeNovo(async () => { throw new TypeError('x'); }, 2, 5) -> erro TypeError"],
    "n7_mesclar": ["mesclar({x: {y: 1, z: 2}, l: [1, 2]}, {x: {z: 3}, l: [9]}) -> {x: {y: 1, z: 3}, l: [9]}"],
    "n8_eventos": ["const e = new Emissor(), log = [], f = x => log.push(x);", "e.emit('a', 1) -> false", "e.once('a', f);", "e.emit('a', 1) -> true",
                   "e.emit('a', 2) -> false", "log -> [1]", "e.once('a', f); e.off('a', f);", "e.emit('a', 3) -> false"],
    "n9_tempo": ["formatarTempo(3725) -> '1h2m5s'", "formatarTempo(3600) -> '1h'", "formatarTempo(61) -> '1m1s'", "formatarTempo(0) -> '0s'", "formatarTempo(-1) -> erro RangeError"],
    "n10_memoizar": ["let n = 0;", "const f = memoizar((...a) => { n++; });", "f(1); f(1);", "n -> 1", "f('1'); f(1, 2); f(12);", "n -> 4"],
}

EXEMPLOS |= tarefas_prova.EXEMPLOS
