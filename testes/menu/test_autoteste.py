"""Testes do laço de exemplos do menu: extrair o código, executar, devolver o erro e tentar de novo.

Uso: python3 -B -m unittest discover -s testes/menu
Não usa o Ollama. As respostas do modelo são textos fixos, mas o código delas é executado de verdade.
"""
import contextlib
import fcntl
import functools
import http.client
import io
import json
import os
import pty
import shlex
import socket
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unittest
import urllib.error
import warnings
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu  # noqa: E402

menu.PADRAO["motor"] = "ollama"  # estes testes trocam o Ollama por um servidor de mentira, mesmo com o motor Rust instalado

PY_CERTO = "```python\ndef dobro(x):\n    return x * 2\n```"
PY_ERRADO = "```python\ndef dobro(x):\n    return x + 2\n```"


class ExtrairCodigo(unittest.TestCase):
    def test_pega_o_maior_bloco_e_a_linguagem_da_cerca(self):
        texto = "Veja:\n```js\nf()\n```\ne\n```python\ndef f():\n    return 1\n```\nfim"
        self.assertEqual(menu.extrair_codigo(texto), ("def f():\n    return 1\n", "py"))

    def test_testes_mais_longos_que_a_solucao_nao_tomam_o_lugar_dela(self):
        solucao = "def dobro(x):\n    return 2 * x\n"
        testes = "from solucao import dobro\n" + "".join(f"assert dobro({n}) == {2 * n}\n" for n in range(9))
        resposta = f"```python\n{solucao}```\nTestes:\n```python\n{testes}```"
        self.assertEqual(menu.extrair_codigo(resposta, "dobro"), (solucao, "py"))
        self.assertEqual(menu.extrair_codigo(resposta, "outra"), (testes, "py"))
        for definicao in ("class Fila:\n    pass\n", "const Fila = () => 1;\n", "async function Fila() {}\n", "export class Fila {}\n"):
            with self.subTest(definicao):
                self.assertEqual(menu.extrair_codigo(f"```\n{definicao}```\n```\nconst f = new Fila(); // {'x' * 80}\n```", "Fila")[0], definicao)

    def test_importar_a_funcao_nao_e_definir(self):
        solucao = "function dobro(x) { return 2 * x; }\n"
        for linha in ("const dobro = require('./dobro');", "const dobro = await import('./dobro.js');"):
            with self.subTest(linha):
                resposta = f"```js\n{solucao}```\n```js\n{linha}\n{'console.log(dobro(1)); ' * 9}\n```"
                self.assertEqual(menu.extrair_codigo(resposta, "dobro")[0], solucao)

    def test_bloco_recuado_dentro_de_lista_perde_o_recuo(self):
        self.assertEqual(menu.extrair_codigo("1. Solução:\n   ```python\n   def f():\n       return 1\n   ```")[0], "def f():\n    return 1\n")

    def test_quem_escolhe_o_bloco_e_o_nome_que_os_exemplos_chamam(self):
        resposta = ("```js\nconst filtrar = (l, fn) => l.filter(fn);\n```\nUso:\n```js\nconst fn = x => x > 1;\n"
                    + "console.log(filtrar([1, 2, 3], fn)); // [2, 3]\n" * 3 + "```")
        pedido = "Escreva em JavaScript uma função que receba uma lista e um predicado fn(item) e devolva os aprovados"
        r = menu.resolver_com_exemplos(lambda m, n: (resposta, False), pedido, ["filtrar([1, 2, 3], x => x > 1) -> [2, 3]"],
                                       "geral", 3, lambda codigo: True)
        self.assertEqual((r["falhas"], r["tentativas"]), ([], 1))

    def test_funcao_auxiliar_dos_exemplos_nao_escolhe_o_bloco_de_uso(self):
        dobro = "function dobro(x) { return 2 * x; }"
        resposta = ("```js\nconst aplicar = (l, f) => l.map(f);\n```\nUso:\n```js\n" + dobro + "\n"
                    + "console.log(aplicar([1, 2], dobro)); // [2, 4]\n" * 3 + "```")
        r = menu.resolver_com_exemplos(lambda m, n: (resposta, False), "Escreva em JavaScript a função aplicar(lista, f)",
                                       [dobro, "aplicar([1, 2], dobro) -> [2, 4]"], "geral", 1, lambda codigo: True)
        self.assertEqual(r["falhas"], [])

    def test_o_menu_confere_a_solucao_e_nao_os_testes(self):
        resposta = "```python\ndef dobro(x):\n    return 2 * x\n```\n```python\n" + "assert dobro(1) == TypeError  # falha de propósito\n" * 4 + "```"
        r = menu.resolver_com_exemplos(lambda m, n: (resposta, False), "Crie em Python a função dobro(x)", ["dobro(2) -> 4"],
                                        "geral", 3, lambda codigo: True)
        self.assertEqual((r["falhas"], r["tentativas"]), ([], 1))

    def test_comando_de_terminal_maior_que_o_codigo_nao_toma_o_lugar_dele(self):
        texto = "```bash\npip install requests && python3 -m unittest discover -s testes\n```\n```python\nx = 1\n```"
        self.assertEqual(menu.extrair_codigo(texto), ("x = 1\n", "py"))
        self.assertEqual(menu.extrair_codigo("```go\nfunc Soma() {}\n```"), ("func Soma() {}\n", "outra"))

    def test_saida_ou_dados_maiores_que_o_codigo_nao_tomam_o_lugar_dele(self):
        for marca in ("text", "json", "console", "shell-session", "powershell"):
            with self.subTest(marca):
                self.assertEqual(menu.extrair_codigo(f"```{marca}\n{'x' * 99}\n```\n```python\nx = 1\n```"), ("x = 1\n", "py"))

    def test_sem_cerca_usa_a_resposta_inteira(self):
        self.assertEqual(menu.extrair_codigo("def f(): pass"), ("def f(): pass", None))

    def test_cerca_que_nao_fechou_vai_ate_o_fim(self):
        self.assertEqual(menu.extrair_codigo("oi\n```js\nlet a = 1"), ("let a = 1", "js"))


    def test_cerca_dentro_de_um_texto_do_codigo_nao_corta_o_bloco(self):
        for ling, codigo in (("python", 'import re\n\ndef blocos(md):\n    return re.findall(r"```\\w*\\n(.*?)```", md, re.S)\n'),
                             ("js", "const cerca = t => '```' + t + '```';\nconst outra = 1;\n")):
            with self.subTest(ling):
                self.assertEqual(menu.extrair_codigo(f"Aqui está:\n```{ling}\n{codigo}```\nPronto.")[0], codigo)
        self.assertEqual(menu.extrair_codigo("Aqui: ```python\ndef f(): pass```\nPronto.")[0], "def f(): pass")
        self.assertEqual(menu.extrair_codigo("```bash\npip install requests\n``````python\ndef f(): pass\n```"), ("def f(): pass\n", "py"))

    def test_numa_conversao_vale_o_bloco_da_linguagem_pedida(self):
        original, convertida = 'def dobro(x):\n    """Devolve o dobro do valor recebido."""\n    return x * 2\n', "const dobro = x => x * 2;\n"
        resposta = f"Original:\n```python\n{original}```\nConvertida:\n```js\n{convertida}```"
        self.assertEqual(menu.extrair_codigo(resposta, "dobro", "js"), (convertida, "js"))
        self.assertEqual(menu.extrair_codigo(resposta, "dobro", "ts"), (original, "py"))  # se não há bloco na linguagem pedida, vale o maior

    def test_bloco_que_repete_o_codigo_colado_so_vale_se_for_o_unico(self):
        colado = "def dobro(x):\n    # devolve o dobro do valor\n    return x + x"
        resposta = f"Você mandou:\n```python\n{colado}\n```\nCorrigido:\n```python\ndef dobro(x):\n    return 2 * x\n```"
        self.assertEqual(menu.extrair_codigo(resposta, "dobro", "py", colado)[0], "def dobro(x):\n    return 2 * x\n")
        self.assertEqual(menu.extrair_codigo(f"Já está certo:\n```python\n{colado}\n```", "dobro", "py", colado)[0], colado + "\n")

    def test_solucao_em_tsx_vale_mais_que_o_exemplo_de_uso(self):
        solucao = "export function dobro(x: number): number {\n  return x * 2\n}\n"
        self.assertEqual(menu.extrair_codigo(f"```tsx\n{solucao}```\nUso:\n```ts\nconst a = dobro(2)\n```", "dobro"), (solucao, "ts"))

    def test_formas_de_definir(self):
        for definicao in ("soma = lambda a, b: a + b", "exports.soma = (a, b) => a + b", "module.exports.soma = (a, b) => a + b", "function *soma(n) { yield n }",
                          "export abstract class soma {}", "module.exports = function soma(a, b) {}", "public static int soma(int a) { return a; }"):
            with self.subTest(definicao):
                self.assertTrue(menu.define(definicao, "soma"))
        for uso in ("resultado = soma(1, 2)", "const { soma } = require('./soma')", "from calculo import soma", "x.soma = 3", "return soma(a, b)"):
            with self.subTest(uso):
                self.assertFalse(menu.define(uso, "soma"))

    def test_sem_marca_o_proprio_codigo_diz_a_linguagem(self):
        for codigo, ling in (("def f(x):\n    return x", "py"), ("const f = x => x * 2;", "js"), ("export const f = x => x * 2;", "js"),
                             ("function f(x: number): number { return x; }", "ts"), ("x = 1", None), ("Não sei responder.", None), ("func f(x int) int { return x }", None)):
            with self.subTest(codigo):
                self.assertEqual(menu.lingua_do_codigo(codigo), ling)
    def test_conserto_so_de_recuo_nao_e_repeticao_do_codigo_colado(self):
        ruim = "def soma(l):\n    t = 0\n    for x in l:\n        t += x\n        return t"
        bom = ruim.replace("\n        return", "\n    return")
        resposta = f"O return estava no laço:\n```python\n{bom}\n```\nUso:\n```python\nprint(soma([1, 2]))\n```"
        self.assertEqual(menu.extrair_codigo(resposta, "soma", "py", "corrige:\n" + ruim)[0], bom + "\n")
        citado = "O defeito:\n```python\n    " + ruim.replace("\n", "\n    ") + "\n```\nCorrigido:\n```python\ndef soma(l):\n    return sum(l)\n```"
        self.assertEqual(menu.extrair_codigo(citado, "soma", "py", "corrige:\n" + ruim)[0], "def soma(l):\n    return sum(l)\n")  # citado com outro recuo ainda é o mesmo código

    def test_codigo_citado_na_mesma_linha_da_pergunta_e_repeticao(self):
        resposta = "O erro:\n```python\ndef soma(a, b): return a - b\n```\nO certo:\n```python\ndef soma(a, b): return a + b\n```"
        self.assertEqual(menu.extrair_codigo(resposta, "soma", "py", "corrige: def soma(a, b): return a - b")[0], "def soma(a, b): return a + b\n")
        resposta = resposta.replace(": return", ":\n    return")
        self.assertEqual(menu.extrair_codigo(resposta, "soma", "py", "corrige: def soma(a, b):\n    return a - b, tá errado")[0], "def soma(a, b):\n    return a + b\n")

    def test_filtro_nenhum_tira_o_unico_bloco_que_define_o_nome(self):
        certo, uso = "function maior(l) {\n  return Math.max(...l);\n}\n", "console.log(maior([1, 9, 3])); // 9, e aqui vai um comentário comprido\n"
        self.assertEqual(menu.extrair_codigo(f"Não há erro:\n```js\n{certo}```\nTeste:\n```js\n{uso}```", "maior", "js", "tem erro?\n" + certo)[0], certo)
        self.assertEqual(menu.extrair_codigo(f"```\n{certo}```\nUso:\n```js\n{uso}```", "maior", "js")[0], certo)


class DescobrirLinguagem(unittest.TestCase):
    def test_pedido_decide_quando_a_cerca_nao_diz(self):
        self.assertEqual(menu.descobrir_linguagem(None, "Escreva em JavaScript a função f", "geral"), "js")
        self.assertEqual(menu.descobrir_linguagem(None, "Escreva em Python a função f", "javascript"), "py")

    def test_foco_decide_quando_o_pedido_nao_diz(self):
        self.assertEqual(menu.descobrir_linguagem(None, "Escreva a função f", "typescript"), "ts")

    def test_arquivo_anexado_nao_troca_a_linguagem_do_pedido(self):
        pedido = "Escreva em Python a função titulo(html)" + menu.AVISO_DOS_ANEXOS + '<script type="text/javascript">'
        self.assertEqual(menu.descobrir_linguagem(None, pedido, "geral"), "py")

    def test_sem_pista_devolve_none(self):
        self.assertIsNone(menu.descobrir_linguagem(None, "Escreva a função f", "geral"))

    def test_duas_linguagens_no_pedido_quem_decide_e_a_cerca_da_resposta(self):
        for pedido in ("Converta f de JavaScript para Python", "Escreva em JavaScript a função zip, como a do Python"):
            with self.subTest(pedido):
                self.assertIsNone(menu.descobrir_linguagem(None, pedido, "geral"))
                self.assertEqual(menu.descobrir_linguagem("py", pedido, "geral"), "py")


class LerPedido(unittest.TestCase):
    """Com /casos sim, o próprio modelo diz a linguagem e o nome do que tem de ser escrito, e se é pedido de código."""

    def ler(self, pedido="faz uma funcao q dobra um numero", cortada=False, **lido):
        resposta = json.dumps(dict(dict(linguagem="Python", classe="", funcao="dobro", pede=True), **lido))

        def pedir(mensagens):
            self.mensagens = mensagens
            return resposta[:20] if cortada else resposta, cortada
        return menu.ler_pedido(pedir, pedido)

    def test_devolve_linguagem_nome_e_se_pede_codigo(self):
        self.assertEqual(self.ler(), ("py", "dobro", True))
        self.assertEqual(self.ler(pede=False), ("py", "dobro", False))
        self.assertIn("faz uma funcao q dobra um numero", self.mensagens[-1]["content"])

    def test_linguagem_escrita_de_varios_jeitos(self):
        for dita, ling in (("Python 3", "py"), ("JavaScript", "js"), ("Node.js", "js"), ("React", "js"), ("TypeScript", "ts"), ("TSX", "ts"), ("js", "js"),
                           ("Java", "outra"), ("Go", "outra"), ("C#", "outra"), ("SQL", "outra"), ("", None)):
            with self.subTest(dita):
                self.assertEqual(self.ler(linguagem=dita)[0], ling)

    def test_o_teste_de_um_metodo_cria_a_classe(self):
        self.assertEqual(self.ler(classe="Pilha", funcao="empilhar")[1], "Pilha")
        self.assertEqual(self.ler(funcao="Pilha.empilhar()")[1], "Pilha")
        self.assertEqual(self.ler(funcao="exports.dobro")[1], "dobro")
        self.assertEqual(self.ler(funcao="`é_primo(n)`")[1], "é_primo")

    def test_sem_um_nome_nao_era_pedido_de_funcao(self):
        for dito in ("", "dobrar um número", "-", "2x"):  # ele inventa um nome quando é função e o texto não diz
            with self.subTest(dito):
                self.assertEqual(self.ler(funcao=dito), ("py", None, False))

    def test_resposta_que_nao_e_o_json_pedido(self):
        self.assertIsNone(self.ler(cortada=True))
        for resposta in ("", "[]", "{}", '{"linguagem": null, "classe": null, "funcao": null, "pede": true}'):
            with self.subTest(resposta):
                self.assertIsNone(menu.ler_pedido(lambda m: (resposta, False), "f"))

    def test_do_anexo_so_vao_o_nome_do_arquivo_e_o_que_ele_define(self):
        self.ler("o desconto tá errado, corrige" + menu.AVISO_DOS_ANEXOS + "/casa/loja.py\n# crie a função certa\nclass Pilha:\n    def topo(self):\n        pass\n\ndef desconto(v):\n    return v")
        texto = self.mensagens[-1]["content"]
        self.assertIn("/casa/loja.py, que define Pilha e desconto", " ".join(texto.split()))
        self.assertNotIn("crie a função certa", texto)
        self.ler("explica" + menu.AVISO_DOS_ANEXOS + "notas.sql\nselect 1")
        self.assertNotIn("que define", self.mensagens[-1]["content"])

    def test_de_um_texto_longo_vao_o_comeco_e_o_fim(self):
        self.ler("Corrija isto:\n" + "x = 1\n" * 5000 + "a função total quebra com lista vazia")
        texto = self.mensagens[-1]["content"]
        self.assertLess(len(texto), 9000)
        self.assertIn("Corrija isto", texto)
        self.assertIn("a função total quebra", texto)

    def test_nome_com_tipo_generico_e_dois_nomes(self):
        self.assertEqual(self.ler(classe="Cache<K, V>", funcao="")[1], "Cache")
        self.assertEqual(self.ler(funcao="soma, subtrai")[1], "soma")

    def test_idioma_nao_e_linguagem_de_programacao(self):
        for dita in ("pt-BR", "Português"):
            with self.subTest(dita):
                self.assertEqual(self.ler(linguagem=dita), (None, "dobro", True))


class ExecutarPython(unittest.TestCase):
    def rodar(self, codigo, *exemplos, **kw):
        return menu.executar_exemplos(codigo, list(exemplos), "py", **kw)

    def test_codigo_certo_nao_tem_falhas(self):
        self.assertEqual(self.rodar("def dobro(x): return x * 2", "dobro(2) -> 4", "dobro('a') -> 'aa'"), [])

    def test_falha_diz_o_esperado_e_o_que_saiu(self):
        falhas = self.rodar("def dobro(x): return x + 2", "dobro(2) -> 4", "dobro(3) -> 6")
        self.assertEqual(falhas, ["dobro(3) deveria dar 6, mas deu 5"])

    def test_erro_esperado(self):
        codigo = "def f(x):\n    if x < 0: raise ValueError('negativo')\n    return x"
        self.assertEqual(self.rodar(codigo, "f(-1) -> erro ValueError", "f(-1) -> erro"), [])
        self.assertEqual(self.rodar(codigo, "f(1) -> erro ValueError"),
                         ["f(1) deveria lançar ValueError, mas deu 1"])
        self.assertEqual(self.rodar(codigo, "f(-1) -> erro TypeError"),
                         ["f(-1) deveria lançar TypeError, mas lançou ValueError: negativo"])

    def test_excecao_no_codigo_vira_falha(self):
        self.assertEqual(self.rodar("def f(): return nada", "f() -> 1"),
                         ["f() deveria dar 1, mas lançou NameError: name 'nada' is not defined"])

    def test_linhas_sem_seta_preparam_o_estado(self):
        self.assertEqual(self.rodar("class C:\n    def __init__(s): s.n = 0", "c = C()", "for _ in range(3):",
                                    "    c.n += 1", "c.n -> 3"), [])

    def test_erro_de_sintaxe_do_modelo(self):
        falhas = self.rodar("def f(:\n  pass", "f() -> 1")
        self.assertEqual(len(falhas), 1)
        self.assertIn("SyntaxError", falhas[0])

    def test_exemplo_mal_escrito_e_culpa_do_exemplo(self):
        with self.assertRaisesRegex(ValueError, r"dobro\(2 -> 4"):
            self.rodar("def dobro(x): return x * 2", "dobro(2 -> 4")

    def test_programa_principal_da_resposta_nao_roda(self):
        for fim in ("print(dobro(int(input('Número: '))))", "import unittest; unittest.main()", "import sys; sys.exit(0)"):
            with self.subTest(fim):
                codigo = "def dobro(x):\n    return 2 * x\nif __name__ == '__main__':\n    " + fim
                self.assertEqual(menu.executar_exemplos(codigo, ["dobro(3) -> 6"], "py"), [])

    def test_dataclass_funciona(self):
        codigo = "from __future__ import annotations\nfrom dataclasses import dataclass\n@dataclass\nclass P:\n    x: int = 1"
        self.assertEqual(menu.executar_exemplos(codigo, ["P() -> P(1)"], "py"), [])

    def test_valor_esperado_que_nao_existe_e_culpa_do_exemplo(self):
        falhas = menu.executar_exemplos("def f(x): return x", ["f('oi') -> [oi]", "f(1) -> 2"], "py")
        self.assertEqual(falhas, ["ao preparar os exemplos: NameError: name 'oi' is not defined", "f(1) deveria dar 2, mas deu 1"])

    def test_resultado_que_e_so_uma_palavra_vale_como_texto(self):
        romano = "def romano(n):\n    return {4: 'IV', 5: 'V'}.get(n, 'ola-mundo')"
        self.assertEqual(self.rodar(romano, "romano(4) -> IV", "romano(0) -> ola-mundo"), [])
        self.assertEqual(self.rodar(romano, "romano(5) -> IV"), ["romano(5) deveria dar IV, mas deu 'V'"])

    def test_resultado_escrito_como_em_javascript_vale(self):
        codigo = "def f(x):\n    return {1: True, 2: False, 3: None, 4: float('inf')}[x]"
        self.assertEqual(self.rodar(codigo, "f(1) -> true", "f(2) -> false", "f(3) -> null", "f(3) -> undefined", "f(4) -> inf", "f(4) -> Infinity"), [])
        self.assertEqual(self.rodar(codigo, "f(2) -> true"), ["f(2) deveria dar true, mas deu False"])

    def test_nome_que_existe_nunca_vira_texto(self):
        self.assertEqual(self.rodar("def anterior(n): return n - 1", "n = 5", "anterior(n) -> n-1"), [])
        self.assertEqual(self.rodar("def aplicar(t, d): return t - d", "total = 100", "desconto = 15", "aplicar(total, desconto) -> total-desconto"), [])
        self.assertEqual(self.rodar("from decimal import Decimal\ndef total(l): return sum(l, Decimal(0))", "type(total([])) -> Decimal"), [])
        self.assertEqual(self.rodar("def f(x): return x", "for x in [1, 2]: pass", "f(x) -> x"), [])

    def test_laco_infinito_e_interrompido(self):
        inicio = time.time()
        falhas = self.rodar("def f():\n    while True: pass", "f() -> 1", limite=1)
        self.assertLess(time.time() - inicio, 5)
        self.assertEqual(falhas, ["o código passou de 1 s e foi interrompido"])

    def test_sair_antes_da_hora_nao_conta_como_sucesso(self):
        self.assertEqual(self.rodar("import sys\nsys.exit(0)", "1 -> 1"),
                         ["o programa terminou antes de conferir os exemplos"])

    def test_o_codigo_nao_recebe_as_variaveis_de_ambiente(self):
        import os
        os.environ["MATUTA_SEGREDO"] = "x"
        self.addCleanup(os.environ.pop, "MATUTA_SEGREDO")
        self.assertEqual(self.rodar("import os", "os.environ.get('MATUTA_SEGREDO') -> None"), [])


    def test_marcador_de_lista_nao_e_sinal_de_menos(self):
        for marcador in ("- ", "* ", "• ", "1. ", "2) ", "  - "):
            with self.subTest(marcador):
                self.assertEqual(self.rodar("def soma(a, b): return a + b", marcador + "soma(2, 3) -> 5"), [])
                self.assertEqual(len(self.rodar("def soma(a, b): return -(a + b)", marcador + "soma(2, 3) -> 5")), 1)
        self.assertEqual(self.rodar("def soma(a, b): return a + b", "-soma(2, 3) -> -5"), [])
        self.assertEqual(self.rodar("def mapa(l, f): return [f(x) for x in l]", "mapa([1, 2], lambda x: x * 2) -> [2, 4]", "[1, 2][0 - 1] -> 2"), [])

    def test_seta_dentro_de_um_texto_nao_separa_o_resultado(self):
        self.assertEqual(self.rodar("def rota(a, b): return f'{a} -> {b}'", "rota('SP', 'RJ') -> 'SP -> RJ'"), [])
        self.assertEqual(self.rodar("def partir(t): return t.split(' -> ')", "partir('a -> b') -> ['a', 'b']"), [])

    def test_exemplo_escrito_com_os_habitos_de_quem_digita(self):
        codigo = "def media(l): return sum(l) / len(l)\ndef filtrar(l, f): return [x for x in l if f(x)]\ndef dividir(a, b): return (a // b, a % b)"
        self.assertEqual(self.rodar(codigo, "media([1, 2]) -> 1,5", "media([1, 2]) -> 1.5;", "dividir(7, 2) -> 3,1", "dividir(7, 2) -> 3, 1"), [])
        self.assertEqual(self.rodar(codigo, "def par(x: int) -> bool:", "    return x % 2 == 0", "filtrar([1, 2], par) -> [2]"), [])
        self.assertEqual(self.rodar(codigo, "media([1, 2]) -> 1,6"), ["media([1, 2]) deveria dar 1,6, mas deu 1.5"])

    def test_erro_sem_tipo_nao_aceita_defeito_do_codigo(self):
        for codigo, exemplos in (("def validar(x):\n    if x < 0: raise ValorInvalido('x')\n    return x", ["validar(1) -> 1", "validar(-1) -> erro"]),
                                 ("class Conta: pass", ["c = Conta()", "c.sacar(10) -> erro"]), ("def validar_cpf(x): return x", ["validar('1') -> erro"])):
            with self.subTest(codigo):
                falhas = self.rodar(codigo, *exemplos)
                self.assertEqual(len(falhas), 1)
                self.assertIn("deveria lançar um erro de propósito, mas lançou ", falhas[0])
        self.assertEqual(self.rodar("def f(x): return x.nada", "f(1) -> erro", "f(1) -> erro AttributeError"), [])

    def test_a_mensagem_escrita_no_erro_esperado_conta(self):
        codigo = "def f(x): raise ValueError('idade inválida: ' + str(x))"
        self.assertEqual(self.rodar(codigo, "f(1) -> ValueError('idade inválida')", 'f(1) -> erro ValueError("idade inválida: 1")', "f(1) -> ValueError(1, 2)"), [])
        self.assertEqual(self.rodar(codigo, "f(1) -> ValueError('nome vazio')"), ["f(1) deveria lançar ValueError('nome vazio'), mas lançou ValueError: idade inválida: 1"])

    def test_resultado_sem_aspas_igual_ao_texto_devolvido(self):
        codigo = "def par(n): return n % 2 == 0\ndef tipo(n): return 'par' if par(n) else 'impar'\ndef eco(t): return t"
        self.assertEqual(self.rodar(codigo, "tipo(2) -> par", "tipo(3) -> impar", "eco('set') -> set", "eco('25/12/2024') -> 25/12/2024", "eco('b.com') -> b.com", "eco('Olá, Ana') -> Olá, Ana"), [])
        self.assertEqual(len(self.rodar(codigo, "eco('None') -> None", "eco('4') -> 4", "eco('true') -> true", "eco('[1]') -> [1]", "eco('25/12/2024') -> 26/12/2024")), 5)

    def test_erro_com_nome_proprio_vale_pelo_nome(self):
        codigo = "class SaldoInsuficiente(Exception): pass\ndef sacar(v): raise SaldoInsuficiente('sem saldo')"
        self.assertEqual(self.rodar(codigo, "sacar(10) -> SaldoInsuficiente", "sacar(10) -> SaldoInsuficiente('sem saldo')", "next(iter([])) -> StopIteration"), [])
        self.assertEqual(len(self.rodar(codigo, "sacar(10) -> ValorInvalido", "sacar(10) -> SaldoInsuficiente('limite')")), 2)

    def test_nan_e_infinito_negativo(self):
        codigo = "def f(n): return {1: float('nan'), 2: float('-inf'), 3: 0.0}[n]"
        self.assertEqual(self.rodar(codigo, "f(1) -> nan", "f(1) -> NaN", "f(1) -> float('nan')", "f(2) -> -inf", "f(2) -> -Infinity"), [])
        self.assertEqual(len(self.rodar(codigo, "f(3) -> nan", "f(1) -> 0", "f(3) -> -inf")), 3)

    def test_funcao_async_vale_pelo_que_devolve(self):
        codigo = "import asyncio\nasync def f(x):\n    await asyncio.sleep(0)\n    if x < 0: raise ValueError('x')\n    return x * 2"
        self.assertEqual(self.rodar(codigo, "await f(2) -> 4", "f(3) -> 6", "r = await f(4)", "r -> 8", "await f(-1) -> erro ValueError"), [])
        self.assertEqual(self.rodar(codigo, "await f(2) -> 5"), ["await f(2) deveria dar 5, mas deu 4"])

    def test_o_resultado_nao_depende_da_saida_do_programa(self):
        capturar = "import sys, io\ndef capturar(f):\n    sys.stdout = io.StringIO()\n    f()\n    return sys.stdout.getvalue()"
        self.assertEqual(self.rodar(capturar, "capturar(lambda: print('oi')) -> 'oi\\n'"), [])
        tagarela = "def f(x):\n    for i in range(200000): print('x' * 60)\n    return 1"
        self.assertNotIn("ao carregar", self.rodar(tagarela, "f(1) -> 1")[0])
        self.assertEqual(len(self.rodar("class P:\n    def __repr__(self): return 1\ndef f(): return P()", "f() -> 1", "2 -> 2")), 1)
    SEM_ASPAS = ("Olá, Ana!", "ok!", "05/01/2024", "2024-01-05", "005", "01310-100", "R$ 10,00", "1h 1m 1s", "01:02:03", "50%", "123.456.789-09", "1.2.3")

    def test_resultado_que_nao_e_uma_expressao_vale_como_texto(self):
        for texto in self.SEM_ASPAS:
            with self.subTest(texto):
                menu.conferir_escrita([f"eco('x') -> {texto}"], "py")
                self.assertEqual(self.rodar(f"def eco(t): return {texto!r}", f"eco('x') -> {texto}"), [])
                self.assertEqual(self.rodar("def eco(t): return 'outro'", f"eco('x') -> {texto}"), [f"eco('x') deveria dar {texto}, mas deu 'outro'"])

    def test_texto_sem_aspas_errado_mostra_o_que_saiu(self):
        self.assertEqual(self.rodar("def saudar(n): return 'Olá ' + n", "saudar('Ana') -> Olá, Ana"), ["saudar('Ana') deveria dar Olá, Ana, mas deu 'Olá Ana'"])
        self.assertEqual(self.rodar("def dominio(e): return e", "dominio('a@b.com') -> b.com"), ["dominio('a@b.com') deveria dar b.com, mas deu 'a@b.com'"])

    def test_numero_com_virgula_vale_como_numero_e_como_texto(self):
        for codigo in ("return '10,50'", "return 10.5", "from decimal import Decimal; return Decimal('10.50')"):
            with self.subTest(codigo):
                self.assertEqual(self.rodar("def preco(v): " + codigo, "preco(1) -> 10,50"), [])
        self.assertEqual(self.rodar("def f(v): return v", "f(1.05) -> 1,05", "f(90) -> 90,00", "f('1.234,56') -> 1.234,56"), [])
        self.assertEqual(self.rodar("def preco(v): return '10.50'", "preco(1) -> 10,50"), ["preco(1) deveria dar 10,50, mas deu '10.50'"])

    def test_comentario_no_fim_do_resultado(self):
        codigo = "def raiz(x):\n    if x < 0: raise ValueError('negativo')\n    return 'IV' if x == 4 else '#fff'"
        self.assertEqual(self.rodar(codigo, "raiz(-1) -> ValueError  # negativo não tem", "raiz(4) -> IV  # subtrai", "raiz(5) -> #fff", "raiz(5) -> '#fff'  # cor"), [])

    def test_erro_escrito_como_o_python_mostra(self):
        codigo = "def f(x): raise ValueError('idade inválida')"
        self.assertEqual(self.rodar(codigo, "f(1) -> ValueError: idade inválida", "f(1) -> exceção"), [])
        self.assertEqual(self.rodar(codigo, "f(1) -> ValueError: nome vazio"), ["f(1) deveria lançar ValueError('nome vazio'), mas lançou ValueError: idade inválida"])

    def test_exemplos_colados_com_recuo(self):
        self.assertEqual(self.rodar("class Pilha(list): empilhar = list.append", "    p = Pilha()", "    p.empilhar(1)", "    p.pop() -> 1"), [])

    def test_null_e_true_valem_tambem_na_chamada(self):
        codigo = "def f(x):\n    if x is None: raise TypeError('texto')\n    return x"
        self.assertEqual(self.rodar(codigo, "f(null) -> erro TypeError", "f([true, false]) -> [True, False]"), [])

    def test_varios_processos(self):
        codigo = ("from concurrent.futures import ProcessPoolExecutor\ndef quadrado(x):\n    return x * x\n"
                  "def quadrados(l):\n    with ProcessPoolExecutor(2) as ex:\n        return list(ex.map(quadrado, l))")
        self.assertEqual(self.rodar(codigo, "quadrados([1, 2, 3]) -> [1, 4, 9]"), [])

    def test_a_solucao_nao_recebe_os_argumentos_da_conferencia(self):
        codigo = "import sys\ndef dobro(x):\n    if x is None: sys.exit('faltou')\n    return 2 * x\nif len(sys.argv) > 1:\n    print(dobro(int(sys.argv[1])))"
        self.assertEqual(self.rodar(codigo, "dobro(3) -> 6", "dobro(None) -> erro SystemExit"), [])

    def test_regex_no_exemplo_nao_enche_a_tela_de_avisos(self):
        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            menu.conferir_escrita([r"combina('\d+') -> '\d'"], "py")
        self.assertEqual(avisos, [])


class Encerramento(unittest.TestCase):
    """O resultado sai assim que os exemplos terminam, e o que o código deixou para trás tem limite."""

    def test_temporizador_ligado_nao_segura_o_resultado(self):
        for ling, codigo in (("py", "import threading\ndef f():\n    threading.Timer(30, print).start()\n    return 1"),
                             ("js", "const f = () => { setInterval(() => {}, 50); return 1; };")):
            with self.subTest(ling):
                inicio = time.time()
                self.assertEqual(menu.executar_exemplos(codigo, ["f() -> 1"], ling, limite=4), [])
                self.assertLess(time.time() - inicio, 3)

    def test_processo_que_escapa_tem_teto_de_processador(self):
        codigo = "import resource\ndef f(): return resource.getrlimit(resource.RLIMIT_CPU)[0]"
        self.assertEqual(menu.executar_exemplos(codigo, ["f() -> 12"], "py", limite=4), [])

    def test_caractere_raro_no_resultado_vira_falha_comum(self):
        for ling, codigo in (("js", "const f = () => 'a\\u2028b';"), ("js", "const f = () => { throw new RangeError('\\ud83d'); };"),
                             ("py", "def f(): raise ValueError('\\ud83d')")):
            with self.subTest(codigo):
                falhas = menu.executar_exemplos(codigo, ["f() -> 1"], ling)
                self.assertEqual(len(falhas), 1)
                "".join(falhas).encode("utf-8")


class Perguntas(unittest.TestCase):
    """O que foi digitado enquanto o modelo escrevia não responde a uma pergunta que ainda não tinha aparecido."""

    def digitar(self, antes, depois, perguntar):
        try:
            mestre, escravo = pty.openpty()
        except OSError:
            self.skipTest("sem pseudoterminal aqui")
        self.addCleanup(os.close, mestre)
        colando = threading.Thread(target=os.write, args=(mestre, antes), daemon=True)
        colando.start()
        colando.join(0.05)
        relogio = threading.Timer(0.3, os.write, (mestre, depois))
        self.addCleanup(relogio.join)
        with open(escravo) as teclado, mock.patch.object(sys, "stdin", teclado), contextlib.redirect_stdout(io.StringIO()):
            relogio.start()
            return perguntar()

    def test_tecla_adiantada_nao_autoriza_executar(self):
        self.assertFalse(self.digitar(b"t\n", b"n\n", lambda: menu.autorizacao()("x = 1")))

    def test_enter_adiantado_nao_descarta_os_casos(self):
        casos = [["dobro(1) -> 2"]]
        self.assertEqual(self.digitar(b"\n", b"1\n", lambda: menu.escolher_casos(casos)), casos)


    def test_erro_de_varias_linhas_colado_vira_uma_pergunta_so(self):
        colado = "Por que dá esse erro?\nTraceback (most recent call last):\n  File \"a.py\", line 3\nKeyError: 'preco'"
        for fim in ("\n", ""):  # sem Enter no fim, a última linha espera a pessoa confirmar
            with self.subTest(fim):
                self.assertEqual(self.digitar((colado + fim).encode(), b"" if fim else b"\n", menu.ler_pergunta), colado)

    def test_comando_colado_com_outras_linhas_continua_sendo_so_o_comando(self):
        self.assertEqual(self.digitar(b"/exemplos\ndobro(3) -> 6\n", b"", menu.ler_pergunta), "/exemplos")

    def test_rota_com_nome_de_comando_no_fim_de_um_texto_colado_vai_na_pergunta(self):
        for colado in ("Crie um link que leva para\n/sair", "Por que essa rota do Express dá 404?\n/buscar"):
            with self.subTest(colado):
                self.assertEqual(self.digitar(b"", (colado + "\n").encode(), menu.ler_pergunta), colado)

    def test_comando_digitado_depois_da_pergunta_continua_sendo_comando(self):
        def duas():
            return [menu.ler_pergunta(), menu.ler_pergunta()]
        self.assertEqual(self.digitar(b"obrigado\n/sair\n", b"\n", duas), ["obrigado", "/sair"])
        self.assertEqual(self.digitar("quero em JavaScript\n/pensar sim\n".encode(), b"\n", duas), ["quero em JavaScript", "/pensar sim"])
        for colado in ("rota\n/nada\n", "a\n/sair\nb\n"):  # o que não é comando, ou está no meio do texto, continua texto
            with self.subTest(colado):
                self.assertEqual(self.digitar(colado.encode(), b"\n", menu.ler_pergunta), colado.strip())

    def test_sim_por_extenso_autoriza(self):
        for resposta, vale in (("sim", True), ("S", True), ("todas", True), ("não", False), ("", False)):
            with self.subTest(resposta), mock.patch.object(menu, "perguntar", return_value=resposta), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(menu.autorizacao()("x = 1"), vale)
        with mock.patch.object(menu, "perguntar", return_value="Sim"), contextlib.redirect_stdout(io.StringIO()):
            self.assertIn("oi", menu.testar("echo oi"))
        with mock.patch.object(menu, "perguntar", return_value="todos"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(menu.escolher_casos([["f(1) -> 1"]]), [["f(1) -> 1"]])

    def test_colagem_maior_que_a_fila_do_terminal_nao_responde_a_autorizacao(self):
        self.assertFalse(self.digitar(b"s" * 60 + b"\n" + b"linha de um erro colado\n" * 100 + b"s\n", b"n\n", lambda: menu.autorizacao()("x = 1")))

    def test_texto_colado_que_comeca_com_uma_rota_ou_um_caminho_chega_inteiro(self):
        for colado in ("/login retorna 500 depois do deploy, por quê?\nTraceback (most recent call last):\nKeyError: 'user'", "/login\n/logout\n/perfil",
                       "/entrypoint.sh: line 5: gunicorn: command not found\nexited with code 127"):
            with self.subTest(colado):
                self.assertEqual(self.digitar(b"", (colado + "\n").encode(), menu.ler_pergunta), colado)

    def test_codigo_colado_mantem_o_recuo_da_primeira_linha(self):
        colado = "    if x > 0:\n        return 'positivo'\n    return 'zero'"
        self.assertEqual(self.digitar(b"", (colado + "\n").encode(), menu.ler_pergunta), colado)
        self.assertEqual(self.digitar(b"", b"\n\n" + (colado + "\n").encode(), menu.ler_pergunta), colado)
        self.assertEqual(self.digitar(b"", b"  oi \n", menu.ler_pergunta), "oi")

    def test_ctrl_d_numa_pergunta_vale_como_nao(self):
        with mock.patch("builtins.input", side_effect=EOFError), contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(menu.autorizacao()("x = 1"))
            self.assertEqual(menu.escolher_casos([["f(1) -> 1"]]), [])


class ArquivosDoProjeto(unittest.TestCase):
    """O que /arquivo, /buscar e /teste levam para a pergunta, em uma pasta de projeto de verdade."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(pasta.name)

    def test_diz_por_que_o_arquivo_nao_serve(self):
        Path("antigo.py").write_bytes("# ação".encode("latin-1"))
        Path("config.yml").write_text("a: 1")
        with tempfile.NamedTemporaryFile(suffix=".py") as fora:
            for alvo, motivo in (("sooma.py", "Não achei sooma.py"), ("sooma.py o que ela faz?", "em outra linha"), (fora.name, "fora da pasta"), ("antigo.py", "UTF-8"), ("config.yml", ".yml")):
                with self.subTest(alvo), self.assertRaisesRegex(ValueError, motivo):
                    menu.ler(menu.caminho(alvo))
        Path("util.mjs").write_text("export const a = 1;")
        self.assertIn("export", menu.ler(Path("util.mjs")))

    def test_mensagem_de_validacao_nao_e_segredo(self):
        Path("login.ts").write_text('export const erros = {\n  password: "A senha precisa ter 8 caracteres",\n};', encoding="utf-8")
        self.assertIn("8 caracteres", menu.ler(Path("login.ts")))
        self.assertEqual(len(menu.buscar("senha")), 1)
        for segredo in ("password = 'hunter2hunter2'", "token: 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6'", 'API_KEY="sk-aaaaaaaaaaaaaaaa"'):
            Path("login.ts").write_text("// chave\n" + segredo, encoding="utf-8")
            with self.subTest(segredo):
                self.assertRaisesRegex(ValueError, "dado privado", menu.ler, Path("login.ts"))
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(menu.buscar("chave"), [])
        self.assertIn("login.ts", saida.getvalue())  # não pula em silêncio

    def test_o_trecho_da_busca_contem_o_termo(self):
        item = '  <li class="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm font-medium">Item {}</li>\n'
        Path("loja.html").write_text("<ul>\n" + "".join(item.format(i) for i in range(30)) + '  <li id="Carrinho-Vazio">Vazio</li>\n</ul>\n', encoding="utf-8")
        trecho, = menu.buscar("carrinho-vazio")
        cabeca, _, texto = trecho.partition("\n")
        self.assertIn("Carrinho-Vazio", texto)
        self.assertLessEqual(len(texto), 1800)
        primeira = int(cabeca.split("linha ")[1].rstrip(")"))
        self.assertIn(Path("loja.html").read_text(encoding="utf-8").splitlines()[primeira - 1][-20:], texto.split("\n")[0])
        Path("loja.html").write_text("x" * 9000 + "minificado" + "y" * 9000, encoding="utf-8")
        self.assertIn("minificado", menu.buscar("minificado")[0])

    def test_teste_com_sinais_do_terminal_e_recusado(self):
        for comando in ("cd backend && python3 -m unittest", "cd backend", "echo pronto; false", "npm test | tail", "npm test > a.txt", "npm test 2>&1", "npm test & "):
            with self.subTest(comando), self.assertRaisesRegex(ValueError, "um comando só"):
                menu.testar(comando)
        for comando in ("node -e 'soma(1, 2); 1 > 0'", 'pytest -k "a and not b"', "sh -c 'cd . && npm test'", "npm run test:unit -- --watch=false"):
            with self.subTest(comando), mock.patch.object(menu, "perguntar", return_value="n"), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                menu.testar(comando)


class Colagem(unittest.TestCase):
    """O menu de verdade num pseudoterminal, com `conversar` trocada por uma que só anota a pergunta.

    O macOS embaralha o que está na fila quando o terminal volta ao modo normal, e a fila guarda 1 KB.
    """

    def test_erro_de_varias_paginas_chega_igual(self):
        self.colar_no_menu()

    def test_aberto_por_um_zsh_tambem(self):  # como no uso real: a casca deixa o terminal de outro jeito
        if not os.access("/bin/zsh", os.X_OK):
            self.skipTest("sem zsh aqui")
        self.colar_no_menu(["/bin/zsh", "-f", "-i"])

    def colar_no_menu(self, casca=()):
        colado = "Por que dá esse erro?\nTraceback (most recent call last):\n" + "".join(
            f'  File "/Users/ana/loja/pacote_{i}/modulo.py", line {i * 7}, in funcao_{i}\n    return proxima_{i}(itens[{i}])\n' for i in range(90)) + "KeyError: 'preço'"
        with tempfile.TemporaryDirectory() as pasta:
            anotado = Path(pasta, "perguntas")
            programa = (f"import sys; sys.path.insert(0, {str(Path(menu.__file__).parent)!r})\nimport codigo as m, json, pathlib, termios\n"
                        "m.PREFS = pathlib.Path('/nao/existe')\n"
                        f"def anotar(historico, pedido, *_):\n    open({str(anotado)!r}, 'a').write(json.dumps([pedido, modo()]) + '\\n')\n"
                        "m.conversar = anotar\nmodo = lambda: termios.tcgetattr(0)[3] & (termios.ICANON | termios.ECHO)\n"
                        "antes = modo()\nm.chat()\nsys.exit(modo() != antes)")
            try:
                mestre, escravo = pty.openpty()
            except OSError:
                self.skipTest("sem pseudoterminal aqui")
            self.addCleanup(os.close, escravo)
            Path(pasta, "menu.py").write_text(programa, encoding="utf-8")
            abrir = [sys.executable, "-B", str(Path(pasta, "menu.py"))]
            menu_aberto = subprocess.Popen(casca or abrir, stdin=escravo, stdout=escravo, stderr=escravo, start_new_session=True,
                                           preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0), env=dict(os.environ, TERM="xterm-256color", LANG="pt_BR.UTF-8"))
            self.addCleanup(menu_aberto.wait)
            self.addCleanup(menu_aberto.kill)
            tela = []

            def ler_a_tela():
                with contextlib.suppress(OSError):
                    while trecho := os.read(mestre, 65536):
                        tela.append(trecho)
            threading.Thread(target=ler_a_tela, daemon=True).start()

            def esperar(condicao, limite=15):
                fim = time.time() + limite
                while not condicao() and time.time() < fim:
                    time.sleep(0.02)
            if casca:
                esperar(lambda: b"% " in b"".join(tela))
                os.write(mestre, (shlex.join(abrir) + "; exit $?\r").encode())
            perguntas = ["oi", colado, colado, colado]  # a primeira é de uma linha só: o modo do terminal muda depois de cada uma lida
            for n, pergunta in enumerate(perguntas, 1):
                esperar(lambda: b"".join(tela).count("Você ›".encode()) >= n)
                threading.Thread(target=os.write, args=(mestre, (pergunta + "\n").replace("\n", "\r").encode()), daemon=True).start()
                esperar(lambda: anotado.exists() and anotado.read_text().count("\n") >= n)
            recebidas = [json.loads(linha) for linha in anotado.read_text().splitlines()]
            self.assertEqual([pedido == certa for (pedido, _), certa in zip(recebidas, perguntas)], [True] * 4)
            self.assertEqual([modo for _, modo in recebidas], [0] * 4, "o terminal voltou ao modo normal enquanto o modelo escrevia")
            os.write(mestre, b"/sair\r")
            self.assertEqual(menu_aberto.wait(10), 0, "o terminal tem de voltar a ser como era")
            os.close(mestre)


class TextoSeguro(unittest.TestCase):
    def test_tira_quebras_que_so_o_javascript_ve_e_controles_de_direcao(self):
        self.assertEqual(menu.texto_seguro("// nota\u2028rm()\u2029 a\u202eb\u2066c\x1b[2J\tok\n"), "// notarm() abc[2J\tok\n")

    def test_erro_do_ollama_na_linha_de_comando_sai_limpo(self):
        self.assertEqual(menu.motivo(ValueError("falhou\x1b]0;x\x07")), "Não foi possível concluir — falhou]0;x")
        erro = urllib.error.HTTPError("u", 500, "m", {}, io.BytesIO(b"falhou\x1b[2J"))
        self.assertEqual(menu.motivo(erro), "Ollama 500 — falhou[2J")


class ExecutarJavaScript(unittest.TestCase):
    def rodar(self, codigo, *exemplos, ling="js"):
        return menu.executar_exemplos(codigo, list(exemplos), ling)

    def test_espera_promise_e_compara_por_valor(self):
        codigo = "export async function f(x) { return [x, {a: NaN}]; }"
        self.assertEqual(self.rodar(codigo, "f(1) -> [1, {a: NaN}]"), [])

    def test_diferencia_numero_de_texto(self):
        self.assertEqual(self.rodar("const f = () => '1';", "f() -> 1"), ["f() deveria dar 1, mas deu '1'"])

    def test_erro_esperado(self):
        codigo = "function f(x) { if (x < 0) throw new RangeError('ruim'); return x; }"
        self.assertEqual(self.rodar(codigo, "f(-1) -> erro RangeError"), [])
        self.assertEqual(self.rodar(codigo, "f(1) -> erro RangeError"),
                         ["f(1) deveria lançar RangeError, mas deu 1"])

    def test_linhas_sem_seta_e_funcao_seta(self):
        self.assertEqual(self.rodar("const mapa = (l, f) => l.map(f);", "const g = x => x + 1;",
                                    "mapa([1, 2], g) -> [2, 3]"), [])

    def test_espaco_especial_e_zero_negativo_nao_reprovam(self):
        reais = "const reais = v => v.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});"
        self.assertEqual(self.rodar(reais, "reais(1234.5) -> 'R$ 1.234,50'", "({a: [reais(1)]}) -> {a: ['R$ 1,00']}"), [])
        self.assertEqual(self.rodar("const vezes = (a, b) => a * b;", "vezes(-3, 0) -> 0", "[vezes(-3, 0), {b: vezes(-1, 0)}] -> [0, {b: 0}]"), [])
        self.assertEqual(len(self.rodar("const f = () => 'a  b';", "f() -> 'a b'")), 1)
        self.assertEqual(self.rodar("const f = () => { const o = {n: 1}; o.eu = o; return o; };", "f().eu.eu.n -> 1"), [])
        self.assertEqual(len(self.rodar("const f = () => { const o = {n: 1}; o.eu = o; return o; };", "f() -> {n: 1}")), 1)

    def test_quem_escreve_o_espaco_especial_ou_o_zero_negativo_quer_que_eles_contem(self):
        for codigo, exemplos in (("const limpar = t => t.trim();", ["limpar('a\\u00a0b') -> 'a b'"]), ("const limpar = t => t.trim();", ["const t = 'a\\u00a0b';", "limpar(t) -> 'a b'"]),
                                 ("const semQuebra = t => t;", ["semQuebra('10 km') -> '10\\xa0km'"]), ("const negar = n => 0;", ["negar(0) -> -0"])):
            with self.subTest(exemplos):
                self.assertEqual(len(self.rodar(codigo, *exemplos)), 1)
        self.assertEqual(self.rodar("const limpar = t => t.replace(/\\u00a0/g, ' ');", "limpar('a\\u00a0b') -> 'a b'"), [])

    def test_metodo_refeito_errado_nao_engana_a_conferencia(self):
        for codigo, exemplo in (("map = function (f) { const r = []; for (let i = 0; i < this.length; i++) f(this[i]); return r; }", "[1, 2].map(x => x * 2) -> [2, 4]"),
                                ("includes = function (x) { return false; }", "[1, 2].includes(2) -> true"), ("push = function (x) { return 0; }", "[1].push(2) -> 2"),
                                ("map = function (f) { return []; }", "({a: [1].map(x => x + 1)}) -> {a: [2]}")):
            with self.subTest(codigo):
                self.assertEqual(len(self.rodar("Array.prototype." + codigo, exemplo)), 1)
        self.assertEqual(self.rodar("Array.prototype.ultimo = function () { return this[this.length - 1]; };", "[1, 2].ultimo() -> 2", "[[1], [2]] -> [[1], [2]]"), [])

    def test_classe_propria_e_compara_como_o_node_compara(self):
        matriz = ("class Matriz extends Array { constructor(linhas) { super(); linhas.forEach(l => this.push(l)); }\n"
                  "transposta() { return new Matriz(this[0].map((_, i) => Array.from(this, l => l[i]))); } }")
        self.assertEqual(self.rodar(matriz, "new Matriz([[1, 2], [3, 4]]).transposta() -> new Matriz([[1, 3], [2, 4]])"), [])
        self.assertEqual(len(self.rodar(matriz, "new Matriz([[1, 2]]) -> new Matriz([[1, 3]])")), 1)
        self.assertEqual(len(self.rodar("const f = () => new Date(0);", "({d: f()}) -> {d: new Date(1)}", "[1, , 3] -> [1, undefined, 3]")), 2)
        self.assertEqual(self.rodar("class Map { constructor() { this.d = {}; } por(k, v) { this.d[k] = v; return this; } }", "[new Map().por('a', [1]).d] -> [{a: [1]}]"), [])

    def test_objetos_que_apontam_uns_para_os_outros_nao_estouram_o_tempo(self):
        grafo = "const f = n => { const v = Array.from({length: n}, (_, i) => ({id: i, viz: []})); for (const a of v) for (const b of v) if (a !== b) a.viz.push(b); return v; };"
        self.assertEqual(self.rodar(grafo, "f(9) -> f(9)"), [])
        self.assertEqual(len(self.rodar(grafo, "f(12) -> null")), 1)

    def test_funcao_chamada_process_nao_derruba_a_conferencia(self):
        self.assertEqual(self.rodar("function process(l) { return l.length; }", "process([1, 2]) -> 2"), [])

    def test_resultado_que_e_so_uma_palavra_vale_como_texto(self):
        codigo = "const f = x => ({1: 'IV', 2: 'ola-mundo', 3: true, 4: false, 5: null})[x];"
        self.assertEqual(self.rodar(codigo, "f(1) -> IV", "f(2) -> ola-mundo", "f(3) -> True", "f(4) -> False", "f(5) -> None"), [])
        self.assertEqual(self.rodar(codigo, "f(2) -> IV"), ["f(2) deveria dar IV, mas deu 'ola-mundo'"])
        self.assertEqual(self.rodar("const anterior = n => n - 1;", "const n = 5;", "anterior(n) -> n-1"), [])

    def test_erro_de_sintaxe_do_modelo(self):
        falhas = self.rodar("function f( { return 1 }", "f() -> 1")
        self.assertEqual(len(falhas), 1)
        self.assertIn("SyntaxError", falhas[0])

    def test_exemplo_mal_escrito_e_culpa_do_exemplo(self):
        with self.assertRaises(ValueError):
            self.rodar("const f = () => 1;", "f( -> 1")

    def test_promise_que_nunca_resolve(self):
        self.assertEqual(self.rodar("const f = () => new Promise(() => {});", "f() -> 1"),
                         ["o programa terminou antes de conferir os exemplos: uma Promise que não resolve ou um process.exit()"])

    def test_sair_antes_da_hora_nao_culpa_so_a_promise(self):
        codigo = "const dobro = x => x * 2;\nprocess.exit(1);"
        self.assertEqual(self.rodar(codigo, "dobro(3) -> 6"), ["o programa terminou antes de conferir os exemplos: uma Promise que não resolve ou um process.exit()"])

    def test_marcador_de_lista_seta_no_texto_e_comentario_no_fim(self):
        self.assertEqual(self.rodar("const soma = (a, b) => a + b;", "- soma(2, 3) -> 5", "soma(2, 2) -> 4 // caso simples"), [])
        self.assertEqual(self.rodar("const rota = (a, b) => `${a} -> ${b}`;", "rota('SP', 'RJ') -> 'SP -> RJ'", "rota('a', 'b') -> `a -> b`"), [])

    def test_exemplo_escrito_com_os_habitos_de_quem_digita(self):
        media = "const media = l => l.reduce((a, b) => a + b, 0) / l.length;"
        self.assertEqual(self.rodar(media, "media([1, 2]) -> 1,5", "media([1, 2]) -> 1.5;"), [])
        self.assertEqual(self.rodar(media, "media([1, 2]) -> 1,6"), ["media([1, 2]) deveria dar 1,6, mas deu 1.5"])

    def test_jeitos_de_exportar(self):
        for fim in ("export { dobro };", "export { dobro as default };", "export {\n  dobro,\n  dobro as duplicar\n};", "export default dobro;", "export default { nome: 'x', dobro: dobro };",
                    "export default [dobro, 1];", "export default (x) => x;", "module.exports = { dobro };", "exports.dobro = dobro;", ""):
            with self.subTest(fim):
                self.assertEqual(self.rodar("const dobro = x => x * 2\n" + fim, "dobro(3) -> 6"), [])
        for inicio in ("export const dobro = x => x * 2;", "export default function dobro(x) { return x * 2; }", "export async function dobro(x) { return x * 2; }"):
            with self.subTest(inicio):
                self.assertEqual(self.rodar(inicio, "dobro(3) -> 6"), [])

    def test_erro_sem_tipo_nao_aceita_defeito_do_codigo(self):
        for codigo, exemplos in (("const validar = x => { if (x < 0) throw new ValidationError('x'); return x; };", ["validar(1) -> 1", "validar(-1) -> erro"]),
                                 ("class Conta {}", ["const c = new Conta();", "c.sacar(10) -> erro"]), ("class Conta {}", ["const c = new Conta();", "c.sacar(10) -> erro TypeError"])):
            with self.subTest(exemplos):
                falhas = self.rodar(codigo, *exemplos)
                self.assertEqual(len(falhas), 1)
                self.assertIn("deveria lançar um erro de propósito, mas lançou ", falhas[0])
        self.assertEqual(self.rodar("const f = g => g();", "f(1) -> erro", "f(1) -> erro TypeError"), [])

    def test_a_mensagem_escrita_no_erro_esperado_conta(self):
        codigo = "const f = x => { throw new RangeError('idade inválida: ' + x); };"
        self.assertEqual(self.rodar(codigo, "f(1) -> RangeError('idade inválida')", "f(1) -> Error('idade inválida: 1')"), [])
        self.assertEqual(self.rodar(codigo, "f(1) -> RangeError('nome vazio')"), ["f(1) deveria lançar RangeError('nome vazio'), mas lançou RangeError: idade inválida: 1"])

    def test_resultado_sem_aspas_igual_ao_texto_devolvido(self):
        codigo = "const par = n => n % 2 === 0; const tipo = n => par(n) ? 'par' : 'impar'; const eco = t => t;"
        self.assertEqual(self.rodar(codigo, "tipo(2) -> par", "tipo(3) -> impar", "eco('25/12/2024') -> 25/12/2024", "eco('b.com') -> b.com"), [])
        self.assertEqual(len(self.rodar(codigo, "eco('null') -> null", "eco('4') -> 4", "eco('true') -> true", "eco('[1]') -> [1]")), 4)

    def test_erro_com_nome_proprio_vale_pelo_nome(self):
        codigo = "class SaldoInsuficiente extends Error {}; const sacar = v => { throw new SaldoInsuficiente('sem saldo'); };"
        self.assertEqual(self.rodar(codigo, "sacar(10) -> SaldoInsuficiente", "sacar(10) -> SaldoInsuficiente('sem saldo')"), [])
        self.assertEqual(len(self.rodar(codigo, "sacar(10) -> ValorInvalido", "sacar(10) -> SaldoInsuficiente('limite')")), 2)

    def test_nan_e_infinito_escritos_como_em_python(self):
        codigo = "const f = n => [NaN, -Infinity, [null, true]][n];"
        self.assertEqual(self.rodar(codigo, "f(0) -> nan", "f(1) -> -inf", "f(2) -> [None, True]"), [])

    def test_metodo_nativo_refeito_errado_nao_engana_a_conferencia_nem_em_object_e_string(self):
        self.assertEqual(len(self.rodar("Object.assign = function (alvo, ...f) { return alvo; };", "Object.assign([1, 2, 3], [4, 5]) -> [4, 5, 3]")), 1)
        self.assertEqual(len(self.rodar("String.prototype.replace = function (a, b) { let s = ''; for (const c of this) s += c === a ? b : c; };",
                                        "'banana'.replace('a', 'o') -> 'bonana'")), 1)

    def test_console_trocado_pela_solucao_nao_some_com_o_resultado(self):
        codigo = "const linhas = [];\nconsole.log = (...a) => { linhas.push(a.join(' ')); };\nconst f = x => { console.log(x); return linhas; };"
        self.assertEqual(self.rodar(codigo, "f('a') -> ['a']"), [])

    def test_assert_do_node_vale_como_conferencia(self):
        self.assertEqual(self.rodar("const dobro = x => x * 2;", "assert(dobro(3) === 6)", "assert.deepStrictEqual([dobro(1)], [2])"), [])
        self.assertEqual(len(self.rodar("const dobro = x => x * 2;", "assert(dobro(3) === 7)")), 1)

    def test_tipos_nos_exemplos_em_typescript(self):
        pilha = "class Pilha<T> { itens: T[] = []; push(x: T): void { this.itens.push(x); } topo(): T | undefined { return this.itens[this.itens.length - 1]; } }"
        self.assertEqual(self.rodar(pilha, "const p = new Pilha<number>();", "p.push(3 as number);", "p.topo() -> 3", ling="ts"), [])
        self.assertEqual(self.rodar("const f = (p: {n: number}) => p.n;", "interface P { n: number }", "const p: P = {n: 2};", "f(p) -> 2", ling="ts"), [])
        with self.assertRaisesRegex(ValueError, "sintaxe"):
            self.rodar(pilha, "new Pilha<number( -> 3", ling="ts")

    def test_typescript(self):
        self.assertEqual(self.rodar("function f(x: number): number { return x * 2; }", "f(2) -> 4", ling="ts"), [])

    def test_so_exportado(self):
        for codigo in ("exports.dobro = x => x * 2;", "module.exports = function dobro(x) { return x * 2; };", "module.exports = {\n  dobro(x) {\n    return x * 2;\n  },\n};"):
            with self.subTest(codigo):
                self.assertEqual(self.rodar(codigo, "dobro(3) -> 6"), [])
        self.assertEqual(self.rodar("module.exports = class Fila { n() { return 0; } };", "new Fila().n() -> 0"), [])

    def test_programa_principal_da_resposta_nao_roda(self):
        for principal in ("process.exit(1);", "require('http').createServer().listen(3000);"):
            with self.subTest(principal):
                self.assertEqual(self.rodar("const dobro = x => x * 2;\nif (require.main === module) { " + principal + " }", "dobro(3) -> 6"), [])

    def test_resultado_que_nao_e_uma_expressao_vale_como_texto(self):
        for texto in ExecutarPython.SEM_ASPAS + ("ana@site.com",):
            with self.subTest(texto):
                menu.conferir_escrita([f"eco('x') -> {texto}"], "js")
                self.assertEqual(self.rodar(f"const eco = t => {texto!r};", f"eco('x') -> {texto}"), [])
                self.assertEqual(self.rodar("const eco = t => 'outro';", f"eco('x') -> {texto}"), [f"eco('x') deveria dar {texto}, mas deu 'outro'"])

    def test_numero_com_virgula_vale_como_numero_e_como_texto(self):
        for codigo in ("'10,50'", "10.5"):
            with self.subTest(codigo):
                self.assertEqual(self.rodar(f"const preco = v => {codigo};", "preco(1) -> 10,50"), [])
        self.assertEqual(self.rodar("const preco = v => '10.50';", "preco(1) -> 10,50"), ["preco(1) deveria dar 10,50, mas deu '10.50'"])

    def test_resultado_calculado_com_o_que_o_exemplo_preparou(self):
        self.assertEqual(self.rodar("const anterior = n => n - 1;", "const n = 5;", "anterior(n) -> n-1", "await anterior(n) -> n - 1"), [])

    def test_comentario_no_fim_do_resultado(self):
        self.assertEqual(self.rodar("const f = x => { if (x < 0) throw new RangeError('x'); return x > 4 ? '#fff' : 5; };", "f(-1) -> RangeError // negativo", "f(1) -> 5  # simples", "f(9) -> #fff"), [])


class Isolamento(unittest.TestCase):
    """Só vale onde o sandbox do macOS funciona. Dentro de outro sandbox ele não pode ser aplicado."""

    def setUp(self):
        if not menu.isolamento_disponivel():
            self.skipTest("sandbox-exec indisponível aqui")

    def test_nao_escreve_fora_da_pasta_temporaria(self):
        alvo = Path(__file__).with_name("nao-devia-existir.txt")
        self.addCleanup(alvo.unlink, missing_ok=True)
        falhas = menu.executar_exemplos(f"def f(): open({str(alvo)!r}, 'w').write('x')", ["f() -> erro PermissionError"], "py")
        self.assertEqual(falhas, [])
        self.assertFalse(alvo.exists())

    def test_escreve_na_propria_pasta(self):
        self.assertEqual(menu.executar_exemplos("def f(): return open('a.txt', 'w').write('x')", ["f() -> 1"], "py"), [])

    def test_sem_rede(self):
        with socket.create_server(("127.0.0.1", 0)) as servidor:
            porta = servidor.getsockname()[1]
            codigo = f"import socket\ndef f(): socket.create_connection(('127.0.0.1', {porta}), 2)"
            self.assertEqual(menu.executar_exemplos(codigo, ["f() -> erro PermissionError"], "py"), [])

    def test_nao_encerra_programas_de_fora(self):
        fora = subprocess.Popen(["/bin/sleep", "30"])
        self.addCleanup(fora.wait)
        self.addCleanup(fora.kill)
        falhas = menu.executar_exemplos(f"import os\ndef f(): os.kill({fora.pid}, 15)", ["f() -> erro PermissionError"], "py")
        self.assertEqual((falhas, fora.poll()), ([], None))

    def test_encerra_os_programas_que_ele_mesmo_abriu(self):
        codigo = "import subprocess\ndef f():\n    p = subprocess.Popen(['/bin/sleep', '30'])\n    p.terminate()\n    return p.wait()"
        self.assertEqual(menu.executar_exemplos(codigo, ["f() -> -15"], "py"), [])

    def test_nao_abre_apps_nem_muda_preferencias(self):
        codigo = ("import ctypes, os\nlib = ctypes.CDLL('/usr/lib/libSystem.B.dylib')\n"
                  "def negado(acao): return lib.sandbox_check(os.getpid(), acao.encode(), 0)")
        acoes = ("lsopen", "appleevent-send", "user-preference-write", "job-creation")
        self.assertEqual(menu.executar_exemplos(codigo, [f"negado({a!r}) -> 1" for a in acoes], "py"), [])

    def test_node_tambem_roda_isolado(self):
        codigo = "const f = () => require('fs').writeFileSync('/Users/Shared/matuta-teste.txt', 'x');"
        self.assertEqual(menu.executar_exemplos(codigo, ["f() -> erro Error"], "js"), [])


class Laco(unittest.TestCase):
    def laco(self, respostas, tentativas=3, autorizar=lambda codigo: True, exemplos=("dobro(3) -> 6",), casos=(),
             pedido="Escreva em Python dobro(x)", previsto=None):
        self.pedidos = []
        fila = iter(respostas)

        def pedir(mensagens, tentativa):
            self.pedidos.append(mensagens)
            r = next(fila)
            if isinstance(r, BaseException):
                raise r
            return r if isinstance(r, tuple) else (r, False)
        return menu.resolver_com_exemplos(pedir, pedido, list(exemplos), "geral",
                                          tentativas, autorizar, casos, previsto)

    def test_para_na_primeira_que_passa(self):
        r = self.laco([PY_CERTO])
        self.assertEqual((r["resposta"], r["tentativas"], r["falhas"]), (PY_CERTO, 1, []))

    def test_primeiro_pedido_ja_leva_os_exemplos(self):
        self.laco([PY_CERTO])
        self.assertIn("dobro(3) -> 6", self.pedidos[0][-1]["content"])

    def test_erro_volta_para_o_modelo_e_a_segunda_passa(self):
        r = self.laco([PY_ERRADO, PY_CERTO])
        self.assertEqual((r["resposta"], r["tentativas"], r["falhas"]), (PY_CERTO, 2, []))
        self.assertEqual([m["role"] for m in self.pedidos[1]], ["user", "assistant", "user"])
        self.assertIn("dobro(3) deveria dar 6, mas deu 5", self.pedidos[1][-1]["content"])

    def test_esgotou_devolve_a_que_falhou_menos(self):
        pior = "```python\ndef dobro(x):\n    return 0\n```"
        r = self.laco([PY_ERRADO, pior], tentativas=2, exemplos=("dobro(2) -> 4", "dobro(3) -> 6"))
        self.assertEqual((r["resposta"], r["tentativas"]), (PY_ERRADO, 2))
        self.assertEqual(r["falhas"], ["dobro(3) deveria dar 6, mas deu 5"])

    def test_sem_autorizacao_nada_roda(self):
        r = self.laco([PY_ERRADO], autorizar=lambda codigo: False)
        self.assertEqual((r["resposta"], r["tentativas"], r["falhas"]), (PY_ERRADO, 1, None))

    def test_resposta_cortada_recomeca_sem_o_rascunho(self):
        r = self.laco([("```python\ndef dobro(x):", True), PY_CERTO])
        self.assertEqual((r["tentativas"], r["falhas"]), (2, []))
        self.assertEqual([m["role"] for m in self.pedidos[1]], ["user"])

    def test_linguagem_desconhecida_devolve_a_resposta_sem_executar(self):
        r = menu.resolver_com_exemplos(lambda m, n: ("f = 1", False), "Escreva f", ["f -> 1"], "geral", 3,
                                       lambda codigo: self.fail("não podia executar"))
        self.assertEqual((r["resposta"], r["tentativas"], r["falhas"]), ("f = 1", 1, None))

    def test_exemplo_mal_escrito_aparece_antes_de_gastar_uma_geracao(self):
        with self.assertRaises(ValueError):
            self.laco([], exemplos=("dobro(2 -> 4",))
        self.assertEqual(self.pedidos, [])

    def test_exemplo_sem_o_resultado_nao_passa_por_conferido(self):
        for linhas in (["dobro(2) == 4"], ["dobro(2)"], ["c = dobro(2)", "c == 5", "dobro(2) -> 4"], ["c = {'v': dobro(2)}", "c['v'] == 5", "dobro(2) -> 4"],
                       ["import datetime as d", "d.date.min.year == 5", "dobro(2) -> 4"], ["c = dobro(2)", "c === 5", "dobro(2) -> 4"]):
            with self.subTest(linhas), self.assertRaisesRegex(ValueError, "->"):
                self.laco([PY_ERRADO], exemplos=linhas)
            self.assertEqual(self.pedidos, [])
        for linhas in (["assert dobro(2) == 4"], ["c = dobro(2) == 4", "c -> True"], ["c = 0", "if c == 0: c = dobro(2)", "c -> 4"], ["c = 1", "while c == 1: c = 4", "c -> 4"]):
            with self.subTest(linhas):
                self.assertEqual(self.laco([PY_CERTO], exemplos=linhas)["falhas"], [])

    def test_titulo_antes_dos_exemplos_nao_e_codigo(self):
        for titulo in ("Exemplos:", "Casos de teste:", "exemplos de uso :"):
            with self.subTest(titulo):
                self.assertEqual(menu.conferir_escrita([titulo, "dobro(3) -> 6"], "py"), "py")  # em JavaScript, Exemplos: é um rótulo
                self.assertEqual(self.laco([PY_CERTO], exemplos=(titulo, "dobro(3) -> 6"))["falhas"], [])
        blocos = ("try:", "    n = dobro()", "except TypeError:", "    n = 1", "else:", "    n = 2", "n -> 1")
        self.assertEqual(self.laco([PY_CERTO], exemplos=blocos)["falhas"], [])

    def test_tentativa_que_nao_termina_deixa_valendo_a_anterior(self):
        for erro in (KeyboardInterrupt(), ValueError("O Ollama parou no meio da resposta."), urllib.error.URLError("fechou")):
            with self.subTest(erro):
                r = self.laco([PY_ERRADO, erro])
                self.assertEqual((r["resposta"], r["tentativas"], len(r["falhas"])), (PY_ERRADO, 1, 1))
                self.assertTrue(r["parou"])
                with self.assertRaises(type(erro)):
                    self.laco([erro])

    def test_exemplo_mal_escrito_em_javascript_tambem_aparece_antes(self):
        with self.assertRaisesRegex(ValueError, "sintaxe"):
            menu.resolver_com_exemplos(lambda m, n: self.fail("não podia gerar"), "Escreva em JavaScript soma(a, b)", ["soma(1, 2 -> 3"],
                                       "geral", 3, lambda codigo: True)

    def test_antes_de_gerar_so_acusa_o_que_esta_errado_em_qualquer_linguagem(self):
        for exemplos, ling in ((["romano(4) -> IV"], "py"), (["par(2) -> true"], "py"), (["par(2) -> True"], "js"), (["type(total([])) -> Decimal"], "py"),
                               (["n = 5", "anterior(n) -> n-1"], "py"), (["dividir(1, 0) -> inf"], "py"),
                               (["mapa([1], x => x + 1) -> [2]"], "py"), (["f([x for x in [1]]) -> [1]"], "js")):  # o menu pode ter entendido mal a linguagem do pedido
            with self.subTest(exemplos):
                menu.conferir_escrita(exemplos, ling)
        for ling in ("py", "js"):
            with self.subTest(ling), self.assertRaisesRegex(ValueError, "sintaxe"):
                menu.conferir_escrita(["dobro(2 -> 4"], ling)

    def test_exemplo_que_nao_vale_na_linguagem_da_resposta_nao_perde_a_resposta(self):
        r = self.laco([PY_CERTO], exemplos=("mapa([1], x => x + 1) -> [2]",))
        self.assertEqual((r["resposta"], r["falhas"]), (PY_CERTO, None))
        self.assertRegex(r["motivo"], "em Python.*sintaxe.*mapa")

    def test_a_linguagem_em_que_os_exemplos_estao_escritos(self):
        self.assertEqual(menu.conferir_escrita(["new Pilha().tamanho() -> 0"], "py"), "js")
        self.assertEqual(menu.conferir_escrita(["dobro(3) -> 6"], "py"), "py")
        self.assertEqual(menu.conferir_escrita(["dobro(3) -> 6"], "outra"), "outra")
        with mock.patch.object(menu.shutil, "which", return_value=None):  # sem Node, um palpite de JavaScript não impede de responder em Python
            self.assertEqual(menu.conferir_escrita(["dobro(3) -> 6"], "js"), "py")

    def test_resposta_sem_codigo_nao_e_executada(self):
        r = self.laco(["Em que formato vem a data: dia/mês/ano ou mês/dia/ano?"], autorizar=lambda codigo: self.fail("não há o que executar"))
        self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
        self.assertIn("não trouxe código", r["motivo"])
        self.assertEqual(self.laco(["def dobro(x:\n    return 2 * x", PY_CERTO])["tentativas"], 2)  # com defeito, mas é código

    def test_correcao_que_cita_o_codigo_antigo_e_conferida_pelo_novo(self):
        longo = PY_ERRADO.replace("    return", "    # uma linha a mais, que deixa este mais comprido\n    return")
        r = self.laco([longo, "O defeito estava aqui:\n" + longo + "\nCorrigido:\n" + PY_CERTO])
        self.assertEqual((r["falhas"], r["tentativas"]), ([], 2))

    def test_duas_versoes_na_resposta_diz_qual_foi_conferida(self):
        longo = PY_CERTO.replace("    return", "    # agora com a conta certa\n    return")
        r = self.laco(["Primeira:\n" + PY_ERRADO + "\nMelhor:\n" + longo])
        self.assertEqual((r["falhas"], r["versao"]), ([], (2, 2)))
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            menu.relatar(r)
        self.assertIn("2 versões", saida.getvalue())
        self.assertNotIn("versao", self.laco([PY_CERTO]))

    ARQUIVO = ("from datetime import date, timedelta\n\nFERIADOS = {date(2026, 4, 21)}\n\n\ndef prazo(inicio, dias):\n    return inicio + timedelta(days=dias)\n\n\n"
               "def outra():\n    return 1\n")

    def test_conserto_de_uma_funcao_roda_junto_com_o_codigo_da_pessoa(self):
        conserto = "```python\ndef prazo(inicio, dias):\n    fim = inicio + timedelta(days=dias)\n    return fim + timedelta(days=1) if fim in FERIADOS else fim\n```"
        exemplo = ("prazo(date(2026, 4, 20), 1) -> date(2026, 4, 22)",)
        for nome, pedido in (("anexado", "corrige a função prazo em Python" + menu.AVISO_DOS_ANEXOS + "src/a.py\n" + self.ARQUIVO),
                             ("dois anexos", "corrige a função prazo em Python" + menu.AVISO_DOS_ANEXOS + "b.py\nx = 1\n\n\nsrc/a.py\n" + self.ARQUIVO),
                             ("colado", "corrige a função prazo em Python:\n\n" + self.ARQUIVO + "\nela ignora os feriados")):
            with self.subTest(nome):
                r = self.laco([conserto], tentativas=1, exemplos=exemplo, pedido=pedido)
                self.assertEqual((r["falhas"], r.get("junto")), ([], True))
        r = self.laco([conserto.replace("days=1", "days=2")], tentativas=1, exemplos=exemplo, pedido=pedido)
        self.assertEqual(r["falhas"], ["prazo(date(2026, 4, 20), 1) deveria dar date(2026, 4, 22), mas deu datetime.date(2026, 4, 23)"])

    def test_conserto_em_javascript_roda_junto_com_o_codigo_da_pessoa(self):
        original = "const { inspect } = require('util');\nconst dormir = ms => new Promise(r => setTimeout(r, ms));\n\nconst tentar = async f => f();\n"
        for nome, pedido in (("colado", "melhora a tentar em JavaScript:\n" + original), ("cerca", "melhora a tentar em JavaScript:\n```js\n" + original + "```\nobrigado")):
            with self.subTest(nome):
                r = self.laco(["```js\nconst tentar = async f => { await dormir(1); return f(); };\n```"], tentativas=1, exemplos=("tentar(() => 3) -> 3",), pedido=pedido)
                self.assertEqual((r["falhas"], r.get("junto")), ([], True))

    def test_nome_que_o_codigo_da_pessoa_nao_tem_continua_erro(self):
        r = self.laco(["```python\ndef prazo(a, b):\n    return nada\n```"], tentativas=1, exemplos=("prazo(1, 2) -> 3",), pedido="corrige a função prazo em Python" + menu.AVISO_DOS_ANEXOS + "a.py\n" + self.ARQUIVO)
        self.assertEqual(r["falhas"], ["prazo(1, 2) deveria dar 3, mas lançou NameError: name 'nada' is not defined"])

    def test_importar_outro_arquivo_do_projeto_nao_e_erro_do_codigo(self):
        for marca, importa in (("js", "import { arredondar } from './numeros.js';"), ("js", "const { arredondar } = require('./numeros');"),
                               ("python", "from .numeros import arredondar"), ("python", "from numeros import arredondar")):
            with self.subTest(importa):
                corpo = "function dobro(x) { return arredondar(2 * x); }" if marca == "js" else "def dobro(x):\n    return arredondar(2 * x)"
                r = self.laco([f"```{marca}\n{importa}\n{corpo}\n```"], pedido="corrige dobro(x)" + menu.AVISO_DOS_ANEXOS + f"a.{marca[:2]}\n{importa}\n{corpo}")
                self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
                self.assertIn("numeros", r["motivo"])
        r = self.laco(["```js\nconst { a } = require('./numeros.js');\nfunction dobro(x) { return a(2 * x); }\n```"], pedido="corrige dobro(x)" + menu.AVISO_DOS_ANEXOS + "a.js\nconst { a } = require('./numeros');\nfunction dobro(x) {}")
        self.assertIn("numeros", r["motivo"])  # com e sem a extensão é o mesmo arquivo

    def test_comparacao_solta_no_meio_dos_exemplos_e_apontada(self):
        with self.assertRaisesRegex(ValueError, "dobro.3. == 7"):
            menu.conferir_escrita(["dobro(2) -> 4", "dobro(3) == 7"], "py")
        menu.conferir_escrita(["igual = dobro(2) == 4", "assert dobro(1) == 2", "igual -> True"], "py")
        menu.conferir_escrita(["def par(x):", "    return resto(x, 2) == 0", "filtrar([1, 2], par) -> [2]"], "py")
        menu.conferir_escrita(["function par(x) { return resto(x, 2) === 0 }", "filtrar([1, 2], par) -> [2]"], "js")
        menu.conferir_escrita(["v = Validador()", "v.regra(lambda s: len(s) == 8)", "v.validar('12345678') -> True"], "py")
        menu.conferir_escrita(["const e = new Emissor();", "e.on('x', v => String(v) === 'a');", "e.emitir('x', 'a') -> [true]"], "js")
        menu.conferir_escrita(["l = Leitor()", "l.ler('(x) == 1')", "l.total() -> 1"], "py")
        for linha in ("soma(dobro(1), 2) == 4", "await dobro(3) === 6", "console.assert(dobro(3) === 6)"):
            with self.subTest(linha), self.assertRaises(ValueError):
                menu.conferir_escrita(["dobro(2) -> 4", linha], "js")

    def test_linguagem_que_o_menu_nao_executa_nao_vira_reprovacao(self):
        r = self.laco(["```go\nfunc Dobro(x int) int { return x * 2 }\n```"], pedido="Escreva em Go dobro(x)")
        self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
        self.assertIn("Python, JavaScript e TypeScript", r["motivo"])

    def test_pedido_em_go_com_o_equivalente_em_python_nao_executa_o_equivalente(self):
        r = self.laco(["```go\nfunc Dobro(x int) int { return x * 2 }\n```\nEm Python seria:\n" + PY_CERTO], pedido="Escreva em Go dobro(x)", previsto="outra")
        self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
        self.assertIn("Python, JavaScript e TypeScript", r["motivo"])

    def test_primeira_resposta_em_html_num_pedido_de_funcao_javascript_volta_para_o_modelo(self):
        html = "```html\n<script>\nfunction dobro(x) { return x * 2; }\n</script>\n```"
        r = self.laco([html, "```js\nfunction dobro(x) { return x * 2; }\n```"], pedido="Crie uma função JavaScript dobro(x)")
        self.assertEqual((r["falhas"], r["tentativas"]), ([], 2))

    def test_bloco_de_outra_linguagem_num_pedido_em_python_volta_para_o_modelo(self):
        r = self.laco(["```go\nfunc Dobro(x int) int { return x * 2 }\n```", PY_CERTO])
        self.assertEqual((r["falhas"], r["tentativas"]), ([], 2))

    def test_modulo_que_o_pedido_exige_e_nao_esta_aqui_nao_e_erro_do_codigo(self):
        codigo = "```python\nimport modulo_que_nao_existe\ndef dobro(x):\n    return 2 * x\n```"
        def pedir(m, n):
            self.assertEqual(n, 1, "não adianta tentar de novo")
            return codigo, False
        r = menu.resolver_com_exemplos(pedir, "Escreva em Python, com modulo_que_nao_existe, a função dobro(x)", ["dobro(1) -> 2"],
                                       "geral", 3, lambda codigo: True)
        self.assertIsNone(r["falhas"])
        self.assertIn("modulo_que_nao_existe", r["motivo"])
        # quando o pedido não fala no módulo, o erro volta para o modelo, que pode escrever sem ele
        self.assertEqual(self.laco([codigo, PY_CERTO])["tentativas"], 2)

    def test_typescript_que_o_node_nao_executa_nao_e_erro_do_codigo(self):
        for codigo, exemplo in (("enum Cor { Azul = 1 }\nfunction f(): number { return Cor.Azul; }", "f() -> 1"),
                                ("class C { constructor(private s: number) {} v(): number { return this.s; } }", "new C(3).v() -> 3")):
            with self.subTest(codigo):
                r = menu.resolver_com_exemplos(lambda m, n: (f"```ts\n{codigo}\n```", False), "Escreva em TypeScript",
                                               [exemplo], "geral", 3, lambda codigo: True)
                self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
                self.assertIn("TypeScript", r["motivo"])

    def test_objetos_com_campos_privados_nao_passam_por_iguais(self):
        vetor = "class Vetor {\n  #x;\n  constructor(x) { this.#x = x; }\n  somar(o) { return new Vetor(this.#x - o.#x); }\n  x() { return this.#x; }\n}"
        def laco(*exemplos):
            return menu.resolver_com_exemplos(lambda m, n: (f"```js\n{vetor}\n```", False), "Escreva em JavaScript a classe Vetor", list(exemplos), "geral", 1, lambda c: True)
        r = laco("new Vetor(1).somar(new Vetor(3)) -> new Vetor(4)")
        self.assertIsNone(r["falhas"])
        self.assertIn("campos privados", r["motivo"])
        self.assertEqual(laco("new Vetor(1).x() -> 1")["falhas"], [])
        r = laco("new Vetor(1).x() -> 2", "[new Vetor(1)] -> [new Vetor(4)]")  # o que dá para conferir vem antes
        self.assertEqual(r["falhas"], ["new Vetor(1).x() deveria dar 2, mas deu 1"])

    def test_jsx_nao_e_erro_do_codigo(self):
        for marca in ("jsx", "tsx"):
            with self.subTest(marca):
                r = menu.resolver_com_exemplos(lambda m, n: (f"```{marca}\nexport function Botao() {{\n  return <button>oi</button>\n}}\n```", False), "Escreva em TypeScript o componente Botao",
                                               ["Botao() -> 1"], "geral", 3, lambda c: True)
                self.assertEqual((r["falhas"], r["tentativas"]), (None, 1))
                self.assertIn("JSX", r["motivo"])

    def test_conversao_que_repete_o_original_e_conferida_na_linguagem_pedida(self):
        resposta = 'Original:\n```python\ndef dobro(x):\n    """Devolve o dobro do valor recebido."""\n    return x * 2\n```\nConvertida:\n```js\nconst dobro = x => x * 3;\n```'
        r = self.laco([resposta], tentativas=1, pedido="Passe a função dobro(x) de Python para JavaScript", previsto="js")
        self.assertEqual(r["falhas"], ["dobro(3) deveria dar 6, mas deu 9"])

    def test_resposta_sem_cerca_roda_na_linguagem_em_que_foi_escrita(self):
        r = self.laco(["def dobro(x):\n    return x * 2"], tentativas=1, pedido="Dobre os números, com dobro(x). Uso JavaScript no resto do projeto")
        self.assertEqual(r["falhas"], [])

    def test_preparacao_que_falha_perde_de_quem_erra_dois(self):
        outra, quase = "```js\nclass Queue {}\n```", "```js\nclass Fila { n() { return 9; } }\n```"
        fila = iter([outra, quase])
        r = menu.resolver_com_exemplos(lambda m, n: (next(fila), False), "Escreva em JavaScript a classe Fila",
                                       ["const f = new Fila();", "f.n() -> 0", "f.n() -> 1"], "geral", 2, lambda codigo: True)
        self.assertEqual(r["resposta"], quase)

    def test_caso_confirmado_vai_no_pedido_e_reprova_o_codigo(self):
        r = self.laco([PY_ERRADO, PY_CERTO], exemplos=("dobro(2) -> 4",), casos=[["x = 5", "dobro(x) -> 10"]])
        self.assertIn("x = 5\ndobro(x) -> 10", self.pedidos[0][-1]["content"])
        self.assertIn("dobro(x) deveria dar 10, mas deu 7", self.pedidos[1][-1]["content"])
        self.assertEqual((r["resposta"], r["falhas"]), (PY_CERTO, []))

    def test_so_com_casos_o_pedido_nao_fala_em_exemplos(self):
        r = self.laco([PY_ERRADO, PY_CERTO], exemplos=(), casos=[["dobro(5) -> 10"]])
        pedido = self.pedidos[0][-1]["content"]
        self.assertIn("dobro(5) -> 10", pedido)
        self.assertNotIn("nestes exemplos", pedido)
        self.assertEqual((r["tentativas"], r["falhas"]), (2, []))

    def test_cada_caso_comeca_do_zero(self):
        codigo = "```js\nconst dobro = x => x * 2;\n```"
        r = self.laco([codigo], casos=[["const n = 1;", "dobro(n) -> 2"], ["const n = 2;", "dobro(n) -> 4"]])
        self.assertEqual((r["tentativas"], r["falhas"]), (1, []))

    CASOS = [["dobro(0) -> 0"], ["dobro(4) -> 8"], ["dobro(5) -> 10"]]

    def test_codigo_que_nao_carrega_da_um_erro_so(self):
        r = self.laco(["```python\ndef dobro(x:\n```"], tentativas=1, casos=self.CASOS)
        self.assertEqual(len(r["falhas"]), 1)

    def test_codigo_que_trava_nao_espera_o_tempo_de_cada_caso(self):
        rapido = functools.partial(menu.executar_exemplos, limite=1)
        inicio = time.time()
        with mock.patch.object(menu, "executar_exemplos", rapido):
            r = self.laco(["```python\nwhile True: pass\n```"], tentativas=1, casos=self.CASOS)
        self.assertEqual(r["falhas"], ["o código passou de 1 s e foi interrompido"])
        self.assertLess(time.time() - inicio, 2.5)

    def test_codigo_que_nao_carrega_perde_de_um_que_erra_dois(self):
        erra_dois = "```python\ndef dobro(x):\n    return 0\n```"
        r = self.laco(["```python\ndef dobro(x:\n```", erra_dois], tentativas=2, exemplos=("dobro(2) -> 4", "dobro(3) -> 6"))
        self.assertEqual(r["resposta"], erra_dois)


class ErroEsperado(unittest.TestCase):
    """O modelo e as pessoas escrevem o erro esperado de várias formas. Todas viram a mesma conferência."""

    def test_formas_de_dizer_que_da_erro(self):
        for escrito in ("erro ValueError", "ValueError", "raise ValueError", "ValueError()", "raises ValueError", "lança ValueError"):
            with self.subTest(escrito):
                self.assertEqual(menu.ler_exemplos([f"f(1) -> {escrito}"], "py"), [["erro", "f(1)", "ValueError"]])
        self.assertEqual(menu.ler_exemplos(["f(1) -> ValueError('x')"], "py"), [["erro", "f(1)", "ValueError", "x"]])
        self.assertEqual(menu.ler_exemplos(["f(1) -> throws TypeError"], "js"), [["erro", "f(1)", "TypeError"]])
        for escrito in ("erro", "Erro", "error", "Error", "ERRO"):  # em Python não existe um tipo chamado Error
            with self.subTest(escrito):
                self.assertEqual(menu.ler_exemplos([f"f(1) -> {escrito}"], "py"), [["erro", "f(1)", ""]])

    def test_promise_e_map_do_jeito_que_o_node_mostra(self):
        for escrito, esperado in (("Promise { [2, 4] }", "[2, 4]"), ("Map([[1, 2]])", "new Map([[1, 2]])"), ("new Map([[1, 2]])", "new Map([[1, 2]])"),
                                  ("[Set([1]), new Set([2])]", "[new Set([1]), new Set([2])]"), ("meuMap(1)", "meuMap(1)"), ("x.Map(1)", "x.Map(1)")):
            with self.subTest(escrito):
                self.assertEqual(menu.ler_exemplos([f"f(1) -> {escrito}"], "js"), [["valor", "f(1)", esperado]])
        self.assertEqual(menu.ler_exemplos(["f(1) -> Map([1])"], "py"), [["valor", "f(1)", "Map([1])"]])

    def test_error_e_exception_sem_mais_nada_tambem_sao_erros(self):
        for esperado, *tipo in (("Error", "Error"), ("throws Error", "Error"), ("Error('x')", "Error", "x"), ("Exception", ""), ("error", "")):
            with self.subTest(esperado):
                self.assertEqual(menu.ler_exemplos([f"f(0) -> {esperado}"], "js"), [["erro", "f(0)", *tipo]])

    def test_erro_error_aceita_os_derivados_em_javascript(self):
        codigo = "class Meu extends RangeError {}; const f = n => { throw n ? new Meu('x') : 'texto'; };"
        self.assertEqual(menu.executar_exemplos(codigo, ["f(1) -> erro Error", "f(1) -> erro RangeError", "f(1) -> erro Meu"], "js"), [])
        self.assertEqual(len(menu.executar_exemplos(codigo, ["f(1) -> erro TypeError", "f(0) -> erro Error"], "js")), 2)

    def test_map_dentro_de_um_texto_fica_como_esta(self):
        self.assertEqual(menu.ler_exemplos(["f(1) -> 'Set(1,2)'"], "js"), [["valor", "f(1)", "'Set(1,2)'"]])
        self.assertEqual(menu.ler_exemplos(["f(1) -> ['Map(1)', Map([[1, 2]])]"], "js"), [["valor", "f(1)", "['Map(1)', new Map([[1, 2]])]"]])

    def test_valor_que_so_parece_erro_continua_valor(self):
        for escrito in ("'ValueError'", "'erro'", "[ValueError]", "erros"):
            with self.subTest(escrito):
                self.assertEqual(menu.ler_exemplos([f"f(1) -> {escrito}"], "py"), [["valor", "f(1)", escrito]])


class NomePedido(unittest.TestCase):
    """A regra simples, que lê os pedidos do estudo. No menu, com /casos sim, quem lê o pedido é o modelo."""

    def test_classe_ou_primeira_chamada(self):
        for pedido, nome in (("Escreva em Python a função para_romano(n), que converte um int.", "para_romano"),
                             ("Escreva em JavaScript a função assíncrona mapLimit(itens, limite, fn). fn(item) devolve", "mapLimit"),
                             ("Escreva a classe Emissor com os métodos on(evento, fn) e off(evento, fn)", "Emissor"),
                             ("Escreva em Python a função é_primo(n)", "é_primo"), ("Escreva uma função que soma dois números", None)):
            with self.subTest(pedido):
                self.assertEqual(menu.nome_pedido(pedido), nome)

    def test_nome_que_comeca_com_acento(self):
        self.assertEqual(menu.nomes_chamados(["é_primo(7) -> True"]), ["é_primo"])


class CasosDeBorda(unittest.TestCase):
    """O modelo sugere casos, o menu joga fora os que não dá para usar e a pessoa diz quais estão certos."""

    def propor(self, resposta, exemplos=("dobro(3) -> 6",), pedido="Escreva em Python dobro(x)", cortada=False, lido=None):
        self.mensagens = []

        def pedir(mensagens):
            self.mensagens = mensagens
            return resposta, cortada
        return menu.propor_casos(pedir, pedido, list(exemplos), "geral", lido)

    def test_pedido_leva_o_enunciado_os_exemplos_e_um_modelo_de_caso(self):
        self.propor("")
        texto = self.mensagens[-1]["content"]
        self.assertIn("Escreva em Python dobro(x)", texto)
        self.assertIn("dobro(3) -> 6", texto)
        self.assertIn("como em `dobro(3) -> 6`", texto)

    def test_sem_exemplos_os_casos_saem_so_do_pedido(self):
        casos = self.propor("dobro(0) -> 0", exemplos=())
        self.assertEqual(casos, [["dobro(0) -> 0"]])
        texto = self.mensagens[-1]["content"]
        self.assertIn("Escreva em Python dobro(x)", texto)
        self.assertNotIn("Casos que já tenho", texto)

    def test_sem_exemplos_o_nome_pedido_entra_no_formato(self):
        self.propor("", exemplos=(), pedido="Escreva em Python a função dobro(x)")
        self.assertIn("`dobro(...) -> valor`", self.mensagens[-1]["content"])
        self.propor("", exemplos=(), pedido="Escreva em Python a classe Pilha com empilhar(x)")
        self.assertIn("cria o seu `Pilha`", self.mensagens[-1]["content"])

    def test_javascript_explica_como_escrever_promise_e_map(self):
        for exemplos in ((), ("dobro(3) -> 6",)):
            self.propor("", exemplos=exemplos, pedido="Escreva em JavaScript a função dobro(x)")
            self.assertIn("Promise", self.mensagens[-1]["content"])
            self.propor("", exemplos=exemplos, pedido="Escreva em Python a função dobro(x)")
            self.assertNotIn("Promise", self.mensagens[-1]["content"])

    def test_valor_de_promise_e_map_da_para_conferir(self):
        pedido = "Escreva em JavaScript a função agrupar(itens)"
        casos = self.propor("agrupar([1, 1]) -> new Map([[1, [1, 1]]])", exemplos=(), pedido=pedido)
        certo = "function agrupar(itens) { const m = new Map(); for (const i of itens) m.set(i, [...(m.get(i) || []), i]); return m; }"
        self.assertEqual(menu.executar_exemplos(certo, casos[0], "js"), [])
        self.assertEqual(menu.executar_exemplos("async " + certo, casos[0], "js"), [])
        self.assertEqual(len(menu.executar_exemplos("function agrupar() { return new Map(); }", casos[0], "js")), 1)

    def test_caso_que_nao_usa_o_nome_pedido_sai(self):
        casos = self.propor("3 -> 6\n\ndobrar(3) -> 6\n\ndobro(3) -> 6", exemplos=())
        self.assertEqual(casos, [["dobro(3) -> 6"]])
        casos = self.propor("p = Pilha()\np.topo() -> None\n\ntopo() -> None", exemplos=(), pedido="Escreva em Python a classe Pilha com topo()")
        self.assertEqual(casos, [["p = Pilha()", "p.topo() -> None"]])

    def test_sem_exemplos_e_sem_nome_nem_pergunta_ao_modelo(self):
        self.assertEqual(self.propor("dobro(0) -> 0", exemplos=(), pedido="Escreva em Python uma função que dobra um número"), [])
        self.assertEqual(self.mensagens, [])

    def test_leitura_do_modelo_vale_quando_o_pedido_nao_diz(self):
        casos = self.propor("dobro(0) -> 0\n\ntriplo(1) -> 3", exemplos=(), pedido="faz uma funcao q dobra um numero", lido=("js", "dobro"))
        self.assertEqual(casos, [["dobro(0) -> 0"]])
        self.assertIn("`dobro(...) -> valor`", self.mensagens[-1]["content"])
        self.assertIn("Promise", self.mensagens[-1]["content"])

    def test_nome_que_nao_esta_nos_exemplos_nao_filtra(self):
        self.assertEqual(self.propor("dobro(0) -> 0", pedido="Escreva em Python uma função que use calcular(x)"), [["dobro(0) -> 0"]])

    def test_separa_por_linha_em_branco_e_guarda_a_preparacao(self):
        casos = self.propor("dobro(0) -> 0\n\nx = -1\ndobro(x) -> -2\n")
        self.assertEqual(casos, [["dobro(0) -> 0"], ["x = -1", "dobro(x) -> -2"]])

    def test_linhas_seguidas_so_com_resultado_sao_casos_separados(self):
        self.assertEqual(self.propor("dobro(0) -> 0\ndobro(1) -> 2"), [["dobro(0) -> 0"], ["dobro(1) -> 2"]])

    def test_aceita_bloco_de_codigo_e_ignora_comentarios(self):
        self.assertEqual(self.propor("```python\n# zero\ndobro(0) -> 0\n```"), [["dobro(0) -> 0"]])

    def test_descarta_repetido_sem_resultado_e_com_erro_de_sintaxe(self):
        casos = self.propor("dobro(3) -> 6\n\ndobro(0) -> 0\n\ndobro(0) -> 0\n\nx = 1\n\ndobro(2 -> 4")
        self.assertEqual(casos, [["dobro(0) -> 0"]])

    def test_caso_parecido_com_um_exemplo_continua_na_lista(self):
        self.assertEqual(self.propor("dobro(3) -> 60", exemplos=("dobro(3) -> 6",)), [["dobro(3) -> 60"]])
        self.assertEqual(self.propor("dobro(3) -> 6", exemplos=("dobro(3) -> 60",)), [["dobro(3) -> 6"]])

    def test_sintaxe_de_javascript_tambem_e_conferida(self):
        casos = self.propor("dobro(2 -> 4\n\nconst n = 1;\ndobro(n) -> 2", pedido="Escreva em JavaScript dobro(x)")
        self.assertEqual(casos, [["const n = 1;", "dobro(n) -> 2"]])

    def test_resultado_sem_aspas_continua_na_lista_e_da_para_conferir(self):
        casos = self.propor("romano(4) -> IV\nromano(9) -> 'IX'", exemplos=(), pedido="Escreva em Python romano(n)")
        self.assertEqual(casos, [["romano(4) -> IV"], ["romano(9) -> 'IX'"]])
        self.assertEqual(menu.executar_tudo("def romano(n): return {4: 'IV', 9: 'IX'}[n]", [], casos, "py"), [])
        self.assertEqual(self.propor("n = 5\nanterior(n) -> n-1", exemplos=(), pedido="Escreva em Python a função anterior(n)"), [["n = 5", "anterior(n) -> n-1"]])

    def test_no_maximo_dez(self):
        self.assertEqual(len(self.propor("\n\n".join(f"dobro({n}) -> {2 * n}" for n in range(10, 30)))), 10)

    def test_sugestao_cortada_sem_linha_em_branco_perde_so_a_ultima_linha(self):
        casos = menu.propor_casos(lambda m: ("dobro(0) -> 0\ndobro(4) -> 8\ndobro(5) ->", True), "Escreva em Python a função dobro(x)", [], "geral")
        self.assertEqual(casos, [["dobro(0) -> 0"], ["dobro(4) -> 8"]])

    def test_sugestao_cortada_perde_so_o_ultimo_caso(self):
        self.assertEqual(self.propor("dobro(0) -> 0\n\ndobro(1) -> 2", cortada=True), [["dobro(0) -> 0"]])

    def test_linha_sem_resultado_nao_derruba_as_outras(self):
        self.assertEqual(self.propor("dobro(0) -> 0\ndobro(1) -> \ndobro(2) -> 4\ndobro(5) ->"), [["dobro(0) -> 0"], ["dobro(2) -> 4"]])

    def test_erro_tipo_copiado_do_formato_vale_qualquer_erro(self):
        self.assertEqual(self.propor("dobro('a') -> erro Tipo\ndobro([]) -> 'erro ValueError'"), [["dobro('a') -> erro"], ["dobro([]) -> erro ValueError"]])

    def test_comparacao_no_resultado_vira_a_linha_que_confere(self):
        casos = self.propor("c = Carrinho()\nc.por('Pão', 2.0, 5) -> c.total() == 10.0", exemplos=(), pedido="Escreva em Python a classe Carrinho")
        self.assertEqual(casos, [["c = Carrinho()", "c.por('Pão', 2.0, 5)", "c.total() -> 10.0"]])

    def test_objeto_criado_sem_nome_ganha_o_nome_que_o_caso_usa(self):
        for ling, cria, certo in (("JavaScript", "new Estoque();", "const estoque = new Estoque();"), ("Python", "Estoque()", "estoque = Estoque()")):
            with self.subTest(ling):
                casos = self.propor(f"{cria}\nestoque.por('arroz', 5)\nestoque.quantos('arroz') -> 5", exemplos=(), pedido=f"Escreva em {ling} a classe Estoque")
                self.assertEqual(casos, [[certo, "estoque.por('arroz', 5)", "estoque.quantos('arroz') -> 5"]])

    def test_criacao_sem_nome_so_ganha_o_nome_que_a_linha_que_confere_usa(self):
        casos = self.propor("new Estoque();\nconsole.log('oi')\nEstoque.nome -> 'Estoque'", exemplos=(), pedido="Escreva em JavaScript a classe Estoque")
        self.assertEqual(casos, [["new Estoque();", "console.log('oi')", "Estoque.nome -> 'Estoque'"]])

    def test_caso_que_usa_um_objeto_que_ninguem_criou_sai(self):
        casos = self.propor("estoque.por('arroz', 5)\nestoque.quantos('arroz') -> 5 # Estoque\n\ne = Estoque()\ne.quantos('x') -> 0", exemplos=(), pedido="Escreva em Python a classe Estoque")
        self.assertEqual(casos, [["e = Estoque()", "e.quantos('x') -> 0"]])

    def test_resultado_em_formato_brasileiro_sem_aspas_continua_na_lista(self):
        pedido = "Escreva em JavaScript a função total(itens), que devolve o texto do preço"
        self.assertEqual(self.propor("total([1]) -> R$ 1,00\ntotal([]) -> R$ 0,00", exemplos=(), pedido=pedido), [["total([1]) -> R$ 1,00"], ["total([]) -> R$ 0,00"]])


class Repeticao(unittest.TestCase):
    """O Ollama responde 500 quando o modelo fica repetindo o mesmo trecho."""

    def solicitar(self, status, erro):
        falha = urllib.error.HTTPError("http://127.0.0.1", status, "erro", {}, io.BytesIO(erro.encode()))
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir:
            abrir.return_value.open.side_effect = falha
            return menu.solicitar([dict(role="user", content="oi")], False, {})

    def test_repeticao_conta_como_resposta_cortada(self):
        self.assertEqual(self.solicitar(500, '{"error":"prediction aborted, token repeat limit reached"}'), ("", True))

    def test_outros_erros_continuam_aparecendo_com_o_motivo(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.solicitar(500, '{"error":"out of memory"}')
        with e.exception as erro:
            self.assertIn(b"out of memory", erro.read())


class Formato(unittest.TestCase):
    def test_formato_vai_no_pedido_so_quando_ha_um(self):
        for formato in (None, {"type": "object"}):
            with self.subTest(formato), mock.patch.object(menu.urllib.request, "build_opener") as abrir:
                abrir.return_value.open.return_value = io.BytesIO(b'{"message": {"content": "{}"}, "done_reason": "stop"}')
                self.assertEqual(menu.solicitar([], False, {}, formato=formato), ("{}", False))
                self.assertEqual(json.loads(abrir.return_value.open.call_args[0][0].data).get("format"), formato)


class AoVivo(unittest.TestCase):
    """A resposta aparece enquanto o modelo escreve, e o texto que volta para o histórico é o mesmo."""

    FIM = dict(message=dict(content=""), done=True, done_reason="stop", eval_count=3)

    def pedir(self, *linhas, pensar=False):
        saida = io.StringIO()
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir, contextlib.redirect_stdout(saida):
            abrir.return_value.open.return_value = io.BytesIO(b"".join(json.dumps(x).encode() + b"\n" for x in linhas))
            try:
                r = menu.solicitar([dict(role="user", content="oi")], pensar, {}, ao_vivo=True)
            except ValueError as e:
                r = str(e)
            self.pedido = json.loads(abrir.return_value.open.call_args[0][0].data)
        return r, saida.getvalue()

    def trecho(self, texto, tipo="content"):
        return dict(message=dict(dict(content=""), **{tipo: texto}), done=False)

    def test_mostra_cada_trecho_e_devolve_o_texto_inteiro(self):
        r, saida = self.pedir(self.trecho("\n"), self.trecho("Olá"), self.trecho(", mun\x1b[31mdo\n  fim"), self.FIM)
        self.assertEqual(saida, "Matuta › Olá, mun[31mdo\n  fim\n")
        self.assertEqual(r, ("\nOlá, mun[31mdo\n  fim", False))
        self.assertTrue(self.pedido["stream"])

    def test_raciocinio_aparece_antes_e_so_quando_esta_ligado(self):
        trechos = [self.trecho(" ", "thinking"), self.trecho("vou somar", "thinking"), self.trecho("\n\n"), self.trecho("5"), self.FIM]
        self.assertEqual(self.pedir(*trechos, pensar=True)[1], "\nRaciocínio › Para responder, vou somar\n\nMatuta › 5\n")
        self.assertEqual(self.pedir(*trechos)[1], "Matuta › 5\n")

    def test_raciocinio_aberto_pelo_perfil_sai_da_resposta(self):
        trechos = [self.trecho(" vou somar"), self.trecho("\n\n"), self.trecho("<channel|>"), self.trecho("5"), self.FIM]
        r, saida = self.pedir(*trechos, pensar=True)
        self.assertEqual(saida, "\nRaciocínio › Para responder, vou somar\n\nMatuta › 5\n")
        self.assertEqual(r, ("5", False))

    def test_sem_transmissao_o_raciocinio_tambem_sai_da_resposta(self):
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir:
            abrir.return_value.open.return_value = io.BytesIO(
                b'{"message": {"content": " vou somar\\n<channel|>5"}, "done_reason": "stop"}')
            self.assertEqual(menu.consultar([], True, {})["message"], dict(thinking=" vou somar", content="5"))

    def test_resposta_cortada_ou_repetida_e_avisada(self):
        self.assertEqual(self.pedir(self.trecho("a"), dict(self.FIM, done_reason="length"))[0], ("a", True))
        self.assertEqual(self.pedir(self.trecho("a"), dict(error="prediction aborted, token repeat limit reached"))[0], ("", True))

    def test_linha_sem_mensagem_nao_derruba_o_menu(self):
        self.assertEqual(self.pedir(self.trecho("a"), dict(done=False), dict(done=True, done_reason="stop"))[0], ("a", False))

    def test_ctrl_c_no_meio_guarda_o_que_ja_saiu(self):
        def fluxo():
            yield json.dumps(self.trecho("Use um laço"))
            raise KeyboardInterrupt
        resposta = mock.MagicMock()
        resposta.__enter__.return_value = fluxo()
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir, contextlib.redirect_stdout(io.StringIO()):
            abrir.return_value.open.return_value = resposta
            with self.assertRaises(menu.Interrompida) as e:
                menu.solicitar([], False, {}, ao_vivo=True)
        self.assertEqual(e.exception.parcial, "Use um laço")

    def test_ctrl_c_durante_o_raciocinio_tambem_guarda_a_pergunta(self):
        def fluxo():
            yield json.dumps(self.trecho("vou usar regex", "thinking"))
            raise KeyboardInterrupt
        resposta = mock.MagicMock()
        resposta.__enter__.return_value = fluxo()
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir, contextlib.redirect_stdout(io.StringIO()):
            abrir.return_value.open.return_value = resposta
            with self.assertRaises(KeyboardInterrupt) as e:
                menu.solicitar([], True, {}, ao_vivo=True)
        self.assertEqual(getattr(e.exception, "parcial", None), "")

    def test_conexao_que_cai_no_meio_de_um_pedaco_vira_aviso(self):
        with mock.patch.object(menu.urllib.request, "build_opener") as abrir, contextlib.redirect_stdout(io.StringIO()):
            abrir.return_value.open.side_effect = http.client.IncompleteRead(b"")
            with self.assertRaisesRegex(ValueError, "parou no meio"):
                menu.solicitar([], False, {}, ao_vivo=True)

    def test_erro_no_meio_e_conexao_que_cai(self):
        r, saida = self.pedir(self.trecho("a"), dict(error="out of memory"))
        self.assertEqual((r, saida), ("out of memory", "Matuta › a\n"))
        self.assertIn("parou no meio", self.pedir(self.trecho("a"))[0])


class RaciocinioAutomatico(unittest.TestCase):
    def test_liga_em_conta_e_deducao(self):
        for pedido in ("Um trem sai às 14h a 80 km/h e outro às 15h a 100 km/h. Quando se encontram?",
                       "Quanto é 15% de 240 mais 30?",
                       "Quantos dias faltam entre 3 de março e 20 de maio?",
                       "Se todo gato mia e Mimi é um gato, então Mimi mia?",
                       "Qual é o próximo número da sequência 2, 6, 12, 20?",
                       "Ana é mais velha que Bia e mais nova que Caio. Quem é o mais velho?"):
            with self.subTest(pedido):
                self.assertTrue(menu.precisa_pensar(pedido))

    def test_fica_desligado_em_codigo_e_pergunta_direta(self):
        for pedido in ("Escreva em Python a função media(a, b), que calcula a média de 2 números.",
                       "Corrige este código:\n```python\nx = 10 / 0\n```",
                       "Quanto é 2 + 2? Responda com uma query SQL.",
                       "Qual é a capital da França?",
                       "Explique o que é uma API REST.",
                       "Obrigado!"):
            with self.subTest(pedido):
                self.assertFalse(menu.precisa_pensar(pedido))

    def test_anexo_nao_decide(self):
        self.assertFalse(menu.precisa_pensar("Resuma o texto." + menu.AVISO_DOS_ANEXOS + "\nQuanto é 15% de 240?"))

    def test_conversar_segue_a_preferencia(self):
        conta, simples = "Quanto é 15% de 240?", "Qual é a capital da França?"
        for modo, pedido, esperado in (("auto", conta, True), ("auto", simples, False), ("não", conta, False), ("sim", simples, True)):
            with self.subTest(modo=modo, pedido=pedido), mock.patch.object(menu, "solicitar", return_value=("ok", False)) as pedir, \
                    contextlib.redirect_stdout(io.StringIO()):
                menu.conversar([], pedido, dict(menu.PADRAO, pensar=modo))
                self.assertEqual(pedir.call_args.args[1], esperado)
                self.assertEqual(pedir.call_args.args[2]["temperature"], menu.AUTO[esperado])


MOTOR_FALSO = """#!{python}
import os, signal, sys, time
parar = []
signal.signal(signal.SIGUSR1, lambda *a: parar.append(1))
def sair(texto):
    dados = texto.encode()
    sys.stdout.buffer.write(b"T %d\\n" % len(dados) + dados)
    sys.stdout.buffer.flush()
def linha(texto):
    print(texto, flush=True)
linha("P")
while cabecalho := sys.stdin.buffer.readline():
    parar.clear()
    tamanhos = [int(n) for n in cabecalho.split()[-3:]]
    comeco, fim, regras = (sys.stdin.buffer.read(n).decode() for n in tamanhos)
    if "CAIR ANTES" in comeco: sys.exit(1)
    if "CHEIO" in comeco: linha("E overflow"); continue
    if "SEM FIM" in comeco:
        while not parar: sair("a"); time.sleep(0.01)
        linha("F cancel 1 0 0 1 1 0 0"); continue
    if "ACENTO" in comeco:
        b = "é".encode()
        for i in (0, 1): sys.stdout.buffer.write(b"T 1\\n" + b[i:i+1])
    elif "CABECALHO" in comeco: sair(cabecalho.decode())
    elif "PENSA" in comeco:
        for t in (" vou somar", "\\n\\n<chan", "nel|>", "\\n5"): sair(t)
    else: sair("oi")
    if "CAIR NO MEIO" in comeco: sys.exit(1)
    linha("F stop 9 4 0.5 3 1.5 0 0")
    if "SAIR DEPOIS" in comeco: sys.exit(0)
"""


class MotorRust(unittest.TestCase):
    """A conversa com o motor Rust, trocado por um programa de mentira que fala o mesmo protocolo."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        binario = Path(pasta.name, "matuta")
        binario.write_text(MOTOR_FALSO.format(python=sys.executable))
        binario.chmod(0o700)
        self.motor = menu.Motor()
        self.motor.ligado = True
        self.addCleanup(self.motor.fechar)
        perfil = (Path("pesos"), "Instrução.", dict(top_k=20, top_p=0.95, temperature=0.6))
        self.ollama = mock.Mock(side_effect=lambda *a, **k: io.BytesIO(json.dumps(AoVivo.FIM | dict(message=dict(content="do ollama"))).encode()))
        for alvo, valor in dict(MOTOR=self.motor, BINARIO=binario, ler_perfil=lambda: perfil, liberar_ollama=lambda: None).items():
            p = mock.patch.object(menu, alvo, valor)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(menu.urllib.request, "build_opener")
        p.start().return_value.open = self.ollama
        self.addCleanup(p.stop)

    def pedir(self, texto, pensar=False, ao_vivo=None, **opcoes):
        self.saida = io.StringIO()
        with contextlib.redirect_stdout(self.saida):
            return menu.consultar([dict(role="user", content=texto)], pensar, opcoes, ao_vivo=ao_vivo)

    def test_devolve_o_mesmo_objeto_que_o_ollama(self):
        r = self.pedir("olá")
        self.assertEqual((r["message"]["content"], r["done_reason"], r["prompt_eval_count"], r["eval_count"]), ("oi", "stop", 9, 4))
        self.assertEqual(r["eval_duration"], 1_500_000_000)
        self.ollama.assert_not_called()

    def test_opcoes_do_menu_valem_sobre_as_do_perfil(self):
        campos = self.pedir("CABECALHO", temperature=0.2, seed=42, num_ctx=4096, num_predict=700)["message"]["content"].split()
        self.assertEqual(campos[:8], ["700", "4096", "0.2", "20", "0.95", "0", "0", "42"])
        self.assertGreaterEqual(int(self.pedir("CABECALHO", seed=-1)["message"]["content"].split()[7]), 0)

    def test_letra_partida_em_dois_pedacos_sai_inteira(self):
        self.assertEqual(self.pedir("ACENTO")["message"]["content"], "é")

    def test_raciocinio_sai_separado_da_resposta(self):
        trechos = []
        r = self.pedir("PENSA", pensar=True, ao_vivo=lambda *t: trechos.append(t))
        self.assertEqual(r["message"], dict(thinking=" vou somar", content="5"))
        self.assertEqual(trechos, [("thinking", " vou somar"), ("content", "5")])

    def test_ctrl_c_para_o_motor_e_a_proxima_pergunta_sai_limpa(self):
        def parar(tipo, trecho):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.pedir("SEM FIM", ao_vivo=parar)
        processo = self.motor.processo
        self.assertEqual(self.pedir("olá")["message"]["content"], "oi")
        self.assertIs(self.motor.processo, processo)

    def test_reabre_quando_o_motor_saiu_por_ficar_parado(self):
        self.pedir("SAIR DEPOIS")
        self.motor.processo.wait()
        self.assertEqual(self.pedir("olá")["message"]["content"], "oi")
        self.ollama.assert_not_called()

    def test_queda_antes_da_resposta_vai_para_o_ollama_e_avisa_uma_vez(self):
        self.assertEqual(self.pedir("CAIR ANTES", ao_vivo=lambda *t: None)["message"]["content"], "do ollama")
        self.assertIn("Usando o Ollama", self.saida.getvalue())
        self.pedir("CAIR ANTES")
        self.assertEqual(self.saida.getvalue(), "")

    def test_queda_no_meio_nao_repete_o_que_ja_apareceu(self):
        with self.assertRaisesRegex(ValueError, "parou no meio"):
            self.pedir("CAIR NO MEIO", ao_vivo=lambda *t: None)
        self.ollama.assert_not_called()
        self.assertEqual(self.pedir("CAIR NO MEIO")["message"]["content"], "do ollama")  # nada apareceu, então dá para repetir

    def test_contexto_cheio_diz_o_que_fazer(self):
        with self.assertRaisesRegex(ValueError, "/limpar"):
            self.pedir("CHEIO")
        self.ollama.assert_not_called()

    def test_o_padrao_e_o_ollama_mesmo_com_o_motor_instalado(self):
        self.assertEqual(menu.motor_padrao(), "ollama")

    def test_motor_que_nao_esta_instalado_vai_para_o_ollama(self):
        with mock.patch.object(menu, "BINARIO", Path("/nao/existe")):
            self.assertEqual(self.pedir("olá")["message"]["content"], "do ollama")

    def test_ferramentas_e_formatos_diferentes_vao_para_o_ollama(self):
        with contextlib.redirect_stdout(io.StringIO()):
            r = menu.consultar([dict(role="tool", content="22 graus")], False, {})
            self.assertEqual(r["message"]["content"], "do ollama")
            r = menu.consultar([dict(role="user", content="olá")], False, {}, formato=dict(type="array"))
        self.assertEqual(r["message"]["content"], "do ollama")

    def test_desligado_nem_abre(self):
        self.motor.ligado = False
        self.assertEqual(self.pedir("olá")["message"]["content"], "do ollama")
        self.assertIsNone(self.motor.processo)


class PromptDoMotor(unittest.TestCase):
    """O texto tem de ser igual ao que o Ollama monta com o TEMPLATE do perfil."""

    def montar(self, *mensagens, pensar=False):
        return menu.montar_prompt([dict(role=p, content=t) for p, t in mensagens], pensar, "S")

    def test_igual_ao_do_ollama(self):  # o esperado foi copiado de um pedido com _debug_render_only
        mensagens = (("user", "oi"), ("assistant", " olá \n"), ("user", "a"), ("user", "b\n"))
        comeco, fim = self.montar(*mensagens)
        self.assertEqual(comeco, "<|turn>system\nS<turn|>\n<|turn>user\noi<turn|>\n<|turn>model\n olá \n<turn|>\n"
                                 "<|turn>user\na\n\nb\n<turn|>\n")
        self.assertEqual(fim, "<|turn>model\n<|channel>thought\n<channel|>")
        comeco, fim = self.montar(*mensagens, pensar=True)
        self.assertTrue(comeco.startswith("<|turn>system\n<|think|>\nS<turn|>\n"))
        self.assertEqual(fim, "<|turn>model\n<|channel>thought\nVou pensar em português do Brasil, de forma curta e direta.\nPara responder,")

    def test_instrucao_do_pedido_troca_a_do_perfil(self):
        self.assertTrue(self.montar(("system", "A"), ("system", "B"), ("user", "x"))[0].startswith("<|turn>system\nA\n\nB<turn|>"))

    def test_a_pergunta_seguinte_comeca_com_a_anterior(self):
        antes = self.montar(("user", "a"))[0]
        self.assertTrue(self.montar(("user", "a"), ("assistant", "b"), ("user", "c"))[0].startswith(antes))


class Aplicar(unittest.TestCase):
    def test_o_perfil_regravado_continua_sem_o_montador_do_ollama(self):
        with tempfile.TemporaryDirectory() as pasta:
            modelos = Path(pasta)
            manifesto = modelos / "manifests/registry.ollama.ai/library" / menu.MODELO / "latest"
            manifesto.parent.mkdir(parents=True)
            (modelos / "blobs").mkdir()

            def criar(*args, **kw):  # o Ollama devolve o montador interno a cada `ollama create`
                (modelos / "blobs" / "sha256-antes").write_text(json.dumps(dict(renderer="gemma4", parser="gemma4")))
                manifesto.write_text(json.dumps(dict(config=dict(digest="sha256:antes", size=1))))
                return subprocess.CompletedProcess(args, 0, "", "")
            with mock.patch.object(menu, "MODELOS", modelos), mock.patch.object(menu.subprocess, "run", criar), \
                    mock.patch.object(menu, "perguntar", lambda texto: "s"), mock.patch("builtins.print"):
                menu.aplicar(dict(menu.PADRAO))
            digest = json.loads(manifesto.read_text())["config"]["digest"].replace(":", "-")
            self.assertEqual(json.loads((modelos / "blobs" / digest).read_text()), dict(parser="gemma4"))


class ComandoDireto(unittest.TestCase):
    """O pedido feito na linha de comando segue a mesma temperatura automática do menu."""

    def test_temperatura_baixa_sem_raciocinio(self):
        for argumentos, esperada in ((["oi"], 0.2), (["oi", "--pensar"], 0.6)):
            with self.subTest(argumentos), mock.patch.object(menu.urllib.request, "build_opener") as abrir, \
                    mock.patch.object(menu.sys, "argv", ["codigo.py", *argumentos]), contextlib.redirect_stdout(io.StringIO()):
                abrir.return_value.open.return_value = io.BytesIO(json.dumps(AoVivo.FIM).encode())
                menu.main()
                self.assertEqual(json.loads(abrir.return_value.open.call_args[0][0].data)["options"]["temperature"], esperada)


class Menu(unittest.TestCase):
    """O menu de verdade, com o teclado e o Ollama trocados por textos fixos."""

    def abrir(self, digitado, respostas, **lido):
        self.chamadas, self.ao_vivo, self.leituras = [], [], []
        fila = iter(respostas)

        def solicitar(mensagens, pensar, opcoes, ao_vivo=False, formato=None):
            if formato:  # a leitura do pedido
                self.leituras.append((mensagens, opcoes, formato))
                return json.dumps(dict(dict(linguagem="Python", classe="", funcao="dobro", pede=True), **lido)), False
            self.chamadas.append((mensagens, opcoes))
            self.ao_vivo.append(ao_vivo)
            resposta = next(fila)
            if isinstance(resposta, BaseException):
                raise resposta
            return resposta if isinstance(resposta, tuple) else (resposta, False)
        teclas = iter(digitado)

        def ler(aviso=""):
            print(aviso, end="")
            tecla = next(teclas, EOFError)
            if tecla in (KeyboardInterrupt, EOFError):
                raise tecla
            return tecla
        saida = io.StringIO()
        with mock.patch.object(menu, "solicitar", solicitar), mock.patch("builtins.input", ler), \
                mock.patch.object(menu, "PREFS", Path("/nao/existe")), contextlib.redirect_stdout(saida):
            menu.chat()
        return saida.getvalue()

    def test_pergunta_comum_sai_ao_vivo_e_nao_aparece_duas_vezes(self):
        saida = self.abrir(["O que é uma lista?"], ["Uma sequência."])
        self.assertEqual(self.ao_vivo, [True])
        self.assertNotIn("Uma sequência.", saida)  # quem mostra é solicitar, trocada aqui por uma de mentira

    def test_com_exemplos_ou_revisao_a_resposta_so_aparece_pronta(self):
        saida = self.abrir(self.EXEMPLOS + ["t"], [PY_CERTO])
        self.assertEqual(self.ao_vivo, [False])
        self.assertIn("return x * 2", saida.split("Matuta ›")[1])
        saida = self.abrir(["/revisao sim", "O que é uma lista?"], ["Uma sequência."])
        self.assertEqual(self.ao_vivo, [False])
        self.assertIn("Matuta › Uma sequência.", saida)

    EXEMPLOS = ["/exemplos", "dobro(3) -> 6", "/fim", "Escreva em Python dobro(x)"]

    def test_corrige_e_avisa_em_qual_tentativa_passou(self):
        saida = self.abrir(self.EXEMPLOS + ["s", "s"], [PY_ERRADO, PY_CERTO])
        self.assertIn("Passou nos exemplos na tentativa 2", saida)
        self.assertIn("return x * 2", saida.split("Matuta ›")[1])
        self.assertEqual([o["seed"] for _, o in self.chamadas], [42, 43])

    def test_t_autoriza_todas_as_tentativas_da_pergunta(self):
        saida = self.abrir(self.EXEMPLOS + ["t"], [PY_ERRADO, PY_CERTO])
        self.assertIn("Passou nos exemplos na tentativa 2", saida)

    def test_mostra_o_codigo_antes_de_pedir_autorizacao(self):
        saida = self.abrir(self.EXEMPLOS + ["n"], [PY_ERRADO])
        self.assertLess(saida.index("return x + 2"), saida.index("Executar"))
        self.assertIn("não foi executado", saida)

    def test_avisa_quando_nenhuma_passa(self):
        saida = self.abrir(["/tentativas 2"] + self.EXEMPLOS + ["t"], [PY_ERRADO, PY_ERRADO])
        self.assertIn("NÃO passou", saida)
        self.assertIn("dobro(3) deveria dar 6, mas deu 5", saida)

    def test_exemplos_diz_o_que_digitar(self):
        self.assertIn("Um por linha, como soma(2, 3) -> 5. Termine com /fim.", self.abrir(["/exemplos", "/fim"], []))

    def test_ctrl_c_dentro_de_exemplos_descarta_o_que_foi_digitado(self):
        self.abrir(["/exemplos", "dobro(3) -> 6", KeyboardInterrupt, "Explique o que é uma lista"], ["Uma sequência."])
        self.assertEqual(self.chamadas[0][0][-1]["content"], "Explique o que é uma lista")
        self.assertEqual(self.ao_vivo, [True])

    def test_resposta_interrompida_continua_na_conversa(self):
        saida = self.abrir(["Leia um CSV", "não, use o módulo csv"], [menu.Interrompida("linha.split(',')"), "ok"])
        mensagens = [(m["role"], m["content"]) for m in self.chamadas[1][0] if m["role"] != "system"]
        self.assertEqual(mensagens, [("user", "Leia um CSV"), ("assistant", "linha.split(',')"), ("user", "não, use o módulo csv")])
        self.assertIn("continuam na conversa", saida)

    def conversa(self, n):
        return [(m["role"], m["content"]) for m in self.chamadas[n][0] if m["role"] != "system"]

    def test_interrompida_no_raciocinio_guarda_so_a_pergunta(self):
        saida = self.abrir(["/pensar sim", "Valide um CPF", "só com 11 dígitos"], [menu.Interrompida(""), "ok"])
        self.assertEqual(self.conversa(1), [("user", "Valide um CPF"), ("user", "só com 11 dígitos")])
        self.assertIn("A pergunta continua na conversa", saida)

    def test_resposta_cortada_no_limite_da_para_continuar(self):
        saida = self.abrir(["Escreva um jogo", "continue"], [("import random", True), "ok"])
        self.assertEqual(self.conversa(1), [("user", "Escreva um jogo"), ("assistant", "import random"), ("user", "continue")])
        self.assertIn("parou no limite", saida)
        self.assertNotIn("Não foi possível concluir", saida)
        self.assertIn("Resposta incompleta", self.abrir(["Escreva um jogo"], [("", True)]))

    def test_ctrl_c_avisa_que_os_exemplos_continuam_guardados(self):
        aviso = "Use /descartar para tirar"
        self.assertIn(aviso, self.abrir(self.EXEMPLOS, [KeyboardInterrupt()]))
        self.assertNotIn(aviso, self.abrir(["Oi", KeyboardInterrupt], ["Olá"]))

    def test_texto_na_mesma_linha_do_comando_entra(self):
        self.abrir(["/bloco Por que dá esse erro?", "KeyError: 'preco'", "/fim "], ["ok"])
        self.assertEqual(self.conversa(0), [("user", "Por que dá esse erro?\nKeyError: 'preco'")])
        self.assertIn("2 linha(s) de exemplo", self.abrir(["/exemplos dobro(3) -> 6", "dobro(0) -> 0", "/fim"], []))

    def test_caminho_de_arquivo_no_inicio_nao_e_comando(self):
        saida = self.abrir(["/Users/fulano/loja/a.js:3\n  ^\nTypeError: x"], ["ok"])
        self.assertEqual(self.conversa(0), [("user", "/Users/fulano/loja/a.js:3\n  ^\nTypeError: x")])
        self.assertNotIn("Comando desconhecido", saida)
        self.assertIn("Comando desconhecido", self.abrir(["/nada", "/"], []))

    def test_comentario_de_bloco_no_inicio_nao_e_comando(self):
        for colado in ("/**\n * Soma\n */\nfunction soma(a, b) {}", "/* util */\nconst x = 1;"):
            with self.subTest(colado):
                self.abrir([colado], ["ok"])
                self.assertEqual(self.conversa(0), [("user", colado)])

    def test_resposta_cortada_no_limite_guarda_os_exemplos(self):
        cortada = ("```python\ndef dobro(x):", True)
        saida = self.abrir(self.EXEMPLOS + ["/limite 4096", "Escreva em Python dobro(x)", "t"], [cortada] * 3 + [PY_CERTO])
        self.assertIn("exemplos continuam guardados", saida)
        self.assertIn("Passou nos exemplos na tentativa 1", saida)
        self.assertEqual(len(self.conversa(3)), 1)

    def test_exemplos_sim_so_abre_a_lista(self):
        saida = self.abrir(["/exemplos sim", "dobro(3) -> 6", "/fim"], [])
        self.assertIn("1 linha(s) de exemplo", saida)

    def test_til_de_usuario_que_nao_existe_nao_derruba_o_menu(self):
        saida = self.abrir(["/arquivo ~naoexiste_aqui/a.py", "Oi"], ["Olá"])
        self.assertIn("Escolha um arquivo", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_casos_em_linguagem_que_o_menu_nao_executa(self):
        saida = self.abrir(["/casos sim", "Escreva em Go a função Soma(a, b int) int"], ["func Soma"], linguagem="Go")
        self.assertIn("Python, JavaScript e TypeScript", saida)
        self.assertNotIn("Pensando em casos", saida)
        self.assertEqual(self.ao_vivo, [True])

    def test_arquivo_arrastado_para_o_terminal(self):
        with tempfile.TemporaryDirectory(dir=".") as pasta:
            Path(pasta, "loja ação").mkdir()
            alvo = Path(pasta, "loja ação", "a b.py")
            alvo.write_text("x = 1\n", encoding="utf-8")
            for escrito in (str(alvo), str(alvo).replace(" ", "\\ "), f"'{alvo}'", f'"{alvo}"', str(alvo) + " "):
                with self.subTest(escrito):
                    self.assertIn("Arquivo anexado", self.abrir(["/arquivo " + escrito], []))

    def test_exemplo_mal_escrito_aparece_antes_de_sugerir_casos(self):
        saida = self.abrir(["/casos sim", "/exemplos", "dobro(2 -> 4", "/fim", "Escreva em Python dobro(x)"], [])
        self.assertIn("erro de sintaxe", saida)
        self.assertEqual(self.chamadas, [])

    def test_exemplos_a_linguagem_e_a_que_o_modelo_leu(self):
        resposta = "```go\nfunc Dobro(x int) int { return x * 2 }\n```\nEm Python seria:\n" + PY_CERTO
        saida = self.abrir(self.EXEMPLOS[:-1] + ["quero dobro(x), mas em go"], [resposta], linguagem="Go")
        self.assertIn("Só sei conferir", saida)
        self.assertNotIn("Executar", saida)

    def test_exemplos_leitura_que_falha_nao_impede_de_conferir(self):
        saida = self.abrir(self.EXEMPLOS + ["t"], [PY_ERRADO, PY_CERTO], pede=None)
        self.assertIn("Passou nos exemplos na tentativa 2", saida)

    def test_casos_nao_sugere_para_componente_nem_hook(self):
        for pedido, nome in (("cria um componente Botao em react com loading", "Botao"), ("faz um hook que guarda no localStorage", "useStorage"),
                             ("conserta:\n\nexport const Lista = ({ itens }) => <ul>{itens.map(i => <li>{i}</li>)}</ul>", "Lista"), ("quero um useDebounce", "useDebounce")):
            with self.subTest(pedido):
                saida = self.abrir(["/casos sim", pedido], ["pronto"], linguagem="JavaScript", funcao=nome)
                self.assertIn("componente nem hook", saida)
                self.assertNotIn("Pensando em casos", saida)
                self.assertEqual(self.ao_vivo, [True])

    def test_casos_sem_linguagem_explica_o_que_falta(self):
        saida = self.abrir(["/casos sim", "Escreva a função dobro(x)"], ["pronto"], linguagem="")
        self.assertIn("diga a linguagem", saida)
        self.assertNotIn("Pensando em casos", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_casos_sem_node_responde_mesmo_assim(self):
        with mock.patch.object(menu.shutil, "which", return_value=None):
            saida = self.abrir(["/casos sim", "Escreva em JavaScript a função dobro(x)"], ["const dobro = x => 2 * x;"], linguagem="JavaScript")
        self.assertIn("Node", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_preferencias_da_versao_antiga_passam_a_temperatura_automatica(self):
        with tempfile.TemporaryDirectory() as pasta:
            for salvo, esperada in (({"foco": "python", "temperatura": 0.6}, "auto"), ({"temperatura": 0.3}, 0.3),
                                    ({"temperatura": 0.6, "casos": "não"}, 0.6)):
                arq = Path(pasta, "p.json")
                arq.write_text(json.dumps(salvo), encoding="utf-8")
                with self.subTest(salvo), mock.patch.object(menu, "PREFS", arq):
                    self.assertEqual(menu.carregar()["temperatura"], esperada)

    def test_exemplos_valem_so_para_a_proxima_pergunta(self):
        self.abrir(self.EXEMPLOS + ["t", "E triplo(x)?"], [PY_ERRADO, PY_CERTO, "ok"])
        mensagens = [m for m in self.chamadas[-1][0] if m["role"] != "system"]
        self.assertEqual([m["role"] for m in mensagens], ["user", "assistant", "user"])
        self.assertEqual(mensagens[1]["content"], PY_CERTO)
        self.assertEqual(mensagens[2]["content"], "E triplo(x)?")

    CASOS = "dobro(0) -> 0\n\ndobro(4) -> 9\n\ndobro('a') -> 'aa'"

    def test_casos_so_confere_o_caso_que_a_pessoa_confirmou(self):
        saida = self.abrir(["/casos sim"] + self.EXEMPLOS + ["1 3", "t"], [self.CASOS, PY_ERRADO, PY_CERTO])
        self.assertIn("2  dobro(4) -> 9", saida)
        pedido = self.chamadas[1][0][-1]["content"]
        self.assertIn("dobro('a') -> 'aa'", pedido)
        self.assertNotIn("dobro(4) -> 9", pedido)
        self.assertIn("Passou nos exemplos na tentativa 2", saida)

    def test_casos_sao_sugeridos_com_mais_variedade_que_o_codigo(self):
        self.abrir(["/casos sim"] + self.EXEMPLOS + ["1", "t"], [self.CASOS, PY_CERTO])
        sugestao, codigo = [o for _, o in self.chamadas]
        self.assertEqual({k: sugestao[k] for k in ("temperature", "presence_penalty", "num_predict")},
                         dict(temperature=0.6, presence_penalty=1.0, num_predict=900))
        self.assertEqual((codigo["temperature"], "presence_penalty" in codigo), (0.2, False))

    def test_casos_enter_segue_so_com_os_exemplos(self):
        self.abrir(["/casos sim"] + self.EXEMPLOS + ["", "t"], [self.CASOS, PY_CERTO])
        pedido = self.chamadas[1][0][-1]["content"]
        self.assertIn("dobro(3) -> 6", pedido)
        self.assertNotIn("dobro(0)", pedido)

    def test_casos_resposta_que_nao_da_para_entender_pergunta_de_novo(self):
        saida = self.abrir(["/casos sim"] + self.EXEMPLOS + ["9", "x", "1", "t"], [self.CASOS, PY_CERTO])
        self.assertEqual(saida.count("Quais estão certos?"), 3)
        self.assertIn("dobro(0) -> 0", self.chamadas[1][0][-1]["content"])

    def test_casos_sem_sugestao_util_segue_adiante(self):
        saida = self.abrir(["/casos sim"] + self.EXEMPLOS + ["t"], ["não sei", PY_CERTO])
        self.assertIn("Nenhum caso novo", saida)
        self.assertIn("Passou nos exemplos na tentativa 1", saida)

    def test_casos_dispensa_escrever_exemplos(self):
        saida = self.abrir(["/casos sim", "Escreva em Python a função dobro(x)", "1", "t"], [self.CASOS, PY_ERRADO, PY_CERTO])
        self.assertIn("dobro(0) -> 0", self.chamadas[1][0][-1]["content"])
        self.assertIn("return x * 2", saida.split("Matuta ›")[1])
        self.assertIn("Passou nos casos na tentativa 2", saida)

    def test_casos_script_sem_funcao_responde_sem_sugerir(self):
        saida = self.abrir(["/casos sim", "Escreva um programa em Python que leia 10 números"], [PY_CERTO], funcao="")
        self.assertEqual(self.ao_vivo, [True])
        self.assertNotIn("Pensando em casos", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_casos_pedido_sem_nome_nem_linguagem_usa_o_que_o_modelo_leu(self):
        saida = self.abrir(["/casos sim", "faz uma funcao q dobra um numero", "1", "t"], [self.CASOS, PY_ERRADO, PY_CERTO])
        self.assertIn("casos de teste para dobro, em Python", saida)
        self.assertIn("Passou nos casos na tentativa 2", saida)

    def test_casos_a_leitura_e_curta_sem_sorteio_e_ve_a_conversa(self):
        self.abrir(["O que é uma pilha?", "/casos sim", "Escreva uma em Python", ""], ["Uma lista", self.CASOS, PY_CERTO])
        mensagens, opcoes, formato = self.leituras[0]
        self.assertEqual(len(self.leituras), 1)
        self.assertEqual((opcoes["temperature"], opcoes["num_predict"], opcoes["num_ctx"]), (0, 150, 8192))
        self.assertEqual(set(formato["required"]), {"linguagem", "classe", "funcao", "pede"})
        self.assertEqual([m["content"] for m in mensagens if m["role"] == "assistant"], ["Uma lista"])

    def test_casos_leitura_que_nao_da_para_entender_segue_sem_sugestao(self):
        saida = self.abrir(["/casos sim", "Preciso dobrar um número em Python"], [PY_CERTO], pede=None, funcao=None)
        self.assertIn("Não entendi o pedido", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_casos_sem_nenhum_confirmado_responde_como_sempre(self):
        saida = self.abrir(["/casos sim", "Escreva em Python a função dobro(x)", ""], [self.CASOS, PY_CERTO])
        self.assertEqual(self.chamadas[1][0][-1]["content"], "Escreva em Python a função dobro(x)")
        self.assertNotIn("Executar", saida)

    def test_casos_ignora_nomes_e_verbos_que_so_aparecem_no_arquivo_anexado(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "loja.py").write_text("# crie a função certa\nclass Pilha:\n    pass\n", encoding="utf-8")
            aqui = os.getcwd()
            os.chdir(pasta)
            try:
                self.abrir(["/casos sim", "/arquivo loja.py", "O que faz este arquivo?"], ["ok"], pede=False)
                self.assertEqual(len(self.chamadas), 1)
                self.assertNotIn("crie a função certa", self.leituras[0][0][-1]["content"])
                self.abrir(["/casos sim", "/arquivo loja.py", "Escreva em Python a função dobro(x)", "1", "t"], [self.CASOS, PY_CERTO])
                self.assertIn("`dobro(...) -> valor`", self.chamadas[0][0][-1]["content"])
            finally:
                os.chdir(aqui)

    def test_casos_nao_se_mete_em_pergunta_que_nao_pede_codigo(self):
        for pergunta in ("O que é uma closure em JavaScript?", "Explique em Python a função map", "Escreva um resumo sobre Python"):
            with self.subTest(pergunta):
                self.abrir(["/casos sim", pergunta], ["ok"], pede=False)
                self.assertEqual(len(self.chamadas), 1)
                self.assertEqual(self.ao_vivo, [True])

    def test_casos_desligadas_nao_gastam_uma_geracao(self):
        saida = self.abrir(["/casos não"] + self.EXEMPLOS + ["t"], [PY_CERTO])
        self.assertNotIn("Comando desconhecido", saida)
        self.assertEqual(len(self.chamadas), 1)

    def test_pergunta_comum_nao_passa_pela_leitura(self):
        self.abrir(["Escreva em Python a função dobro(x)"], [PY_CERTO])
        self.assertEqual((len(self.chamadas), self.leituras), (1, []))

    def temperaturas(self, *digitado):
        self.abrir([*digitado, "Escreva em Python dobro(x)"], [PY_CERTO])
        return [o["temperature"] for _, o in self.chamadas]

    def test_temperatura_auto_e_baixa_sem_raciocinio_e_normal_com_ele(self):
        self.assertEqual(self.temperaturas(), [0.2])
        self.assertEqual(self.temperaturas("/pensar sim"), [0.6])
        self.assertEqual(self.temperaturas("/temperatura 0.9", "/temperatura auto"), [0.2])

    def test_temperatura_escolhida_vale_sempre(self):
        self.assertEqual(self.temperaturas("/temperatura 0,5"), [0.5])
        self.assertEqual(self.temperaturas("/temperatura 0.5", "/pensar sim"), [0.5])

    def test_aplicar_com_temperatura_auto_mantem_a_do_perfil(self):
        original = [x for x in Path(menu.__file__).with_name("Modelfile.codigo").read_text(encoding="utf-8").splitlines() if "temperature" in x]
        for escolha, esperado in (("auto", original), (0.9, ["PARAMETER temperature 0.9"])):
            perfil = menu.perfil_nativo(dict(menu.PADRAO, temperatura=escolha))
            self.assertEqual([x for x in perfil.splitlines() if "temperature" in x], esperado)

    def test_ctrl_d_fecha_o_bloco_e_os_exemplos_e_nao_o_menu(self):
        saida = self.abrir(["/bloco", "Explique:", "x = 1", EOFError, "/exemplos", "dobro(3) -> 6", EOFError, "Escreva em Python dobro(x)", "t"], ["ok", PY_CERTO])
        self.assertEqual(self.conversa(0), [("user", "Explique:\nx = 1")])
        self.assertIn("/fim", saida.split("/config para ver as opções")[1].split("Gerando")[0].split("Pasta")[1])
        self.assertIn("Passou nos exemplos na tentativa 1", saida)

    def test_rota_com_outras_linhas_e_pergunta(self):
        saida = self.abrir(["/login retorna 500\nKeyError: 'user'"], ["ok"])
        self.assertEqual(self.conversa(0), [("user", "/login retorna 500\nKeyError: 'user'")])
        self.assertNotIn("Comando desconhecido", saida)

    def test_a_linguagem_lida_vai_no_pedido_quando_a_pessoa_nao_diz(self):
        frase = "O código tem de ser em Python."
        self.abrir(["/casos sim", "faz uma funcao q dobra um numero", "1", "t", "/casos não", "obrigado"], [self.CASOS, PY_CERTO, "de nada"])
        self.assertIn(frase, self.chamadas[0][0][-1]["content"])
        self.assertIn(frase, self.chamadas[1][0][-1]["content"])
        self.assertEqual(self.conversa(2)[0], ("user", "faz uma funcao q dobra um numero"))  # na conversa fica o que a pessoa escreveu
        self.abrir(["/casos sim", "Escreva em Python a função dobro(x)", "1", "t"], [self.CASOS, PY_CERTO])
        self.assertNotIn(frase, str(self.chamadas))
        self.abrir(["/exemplos", "new Pilha().n() -> 0", "/fim", "crie a classe Pilha", "n"], [PY_CERTO], funcao="", classe="Pilha")  # quem manda são os exemplos
        self.assertIn("O código tem de ser em JavaScript.", self.chamadas[0][0][-1]["content"])

    PARCELAS = "```python\ndef parcelar(valor, vezes):\n    return [valor / vezes] * vezes\n```"

    def test_continuacao_sem_nome_e_sobre_a_funcao_da_conversa(self):
        saida = self.abrir(["divide uma compra em parcelas", "/casos sim", "arredonda pra cima", ""], [self.PARCELAS, "parcelar(10, 2) -> [5, 5]", "ok"], funcao="arredondar_pra_cima")
        self.assertIn("casos de teste para parcelar, em Python", saida)
        self.assertIn("parcelar(10, 2) -> [5, 5]", saida)
        novas = ("agora faz uma função que soma dois números", "cria outra pra somar", "faz uma parecida pra somar", "e uma pra somar?", "a mesma coisa, mas pra somar", "crie a função de somar")
        da_conversa = ("quero que a função arredonde pra baixo", "essa função tem que devolver texto", "faz de novo mas com juros", "coloca juros de 2%")
        for pedido, nome in [(x, "somar") for x in novas] + [("escreve a triplo", "triplo"), ("muda a parcelar", "parcelar")]:
            with self.subTest(pedido):
                self.assertIn(f"casos de teste para {nome}, em", self.abrir(["divide uma compra em parcelas", "/casos sim", pedido, ""], [self.PARCELAS, "", "ok"], funcao=nome))

        for pedido in da_conversa:
            with self.subTest(pedido):
                self.assertIn("casos de teste para parcelar, em", self.abrir(["divide uma compra em parcelas", "/casos sim", pedido, ""], [self.PARCELAS, "", "ok"], funcao="inventado"))

    def test_linguagem_que_o_menu_entendeu_nao_vai_para_a_revisao(self):
        self.abrir(["/casos sim", "/revisao sim", "faz uma funcao q dobra um numero", ""], [self.CASOS, PY_CERTO, PY_CERTO])
        self.assertNotIn("O código tem de ser", str(self.chamadas[1:]))

    def test_arquivo_com_varias_funcoes_e_pedido_que_nao_diz_qual(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "a.py").write_text("def um():\n    pass\n\n\ndef dois():\n    pass\n", encoding="utf-8")
            Path(pasta, "b.py").write_text("def um():\n    pass\n", encoding="utf-8")
            aqui = os.getcwd()
            os.chdir(pasta)
            try:
                self.assertIn("diga no pedido o nome da função", self.abrir(["/casos sim", "/arquivo a.py", "corrige o bug desse arquivo"], ["ok"], funcao=""))
                self.assertIn("casos de teste para um, em Python", self.abrir(["/casos sim", "/arquivo b.py", "corrige o bug desse arquivo", ""], ["", "ok"], funcao=""))
            finally:
                os.chdir(aqui)

    def test_continuacao_com_varias_funcoes_pede_o_nome(self):
        duas = self.PARCELAS.replace("def parcelar", "def total(l):\n    return sum(l)\n\ndef parcelar")
        saida = self.abrir(["divide uma compra em parcelas", "/casos sim", "arredonda pra cima"], [duas, "ok"], funcao="arredondar_pra_cima")
        self.assertIn("diga no pedido o nome da função", saida)
        self.assertEqual(self.ao_vivo, [True, True])

    def test_nome_que_nao_esta_no_pedido_vem_do_arquivo_anexado(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "precos.py").write_text("def ler_preco(texto):\n    return float(texto)\n", encoding="utf-8")
            aqui = os.getcwd()
            os.chdir(pasta)
            try:
                saida = self.abrir(["/casos sim", "/arquivo precos.py", "o teste do milhar tá quebrando, corrige", ""], ["", "ok"], funcao="corrigir_milhar")
            finally:
                os.chdir(aqui)
        self.assertIn("casos de teste para ler_preco, em Python", saida)

    def test_linguagem_que_a_leitura_nao_diz_e_a_do_codigo_da_conversa(self):
        saida = self.abrir(["divide uma compra em parcelas", "/casos sim", "devolve como texto tipo R$ 10,00", ""], [self.PARCELAS, "", "ok"], linguagem="pt-BR", funcao="parcelar")
        self.assertIn("casos de teste para parcelar, em Python", saida)

    def test_o_que_falhou_fica_na_conversa(self):
        self.abrir(["/tentativas 1"] + self.EXEMPLOS + ["t", "corrige esse caso que falhou"], [PY_ERRADO, "ok"])
        papeis = self.conversa(1)
        self.assertEqual([p for p, _ in papeis], ["user", "assistant", "user", "user"])
        self.assertIn("dobro(3) deveria dar 6, mas deu 5", papeis[2][1])
        self.assertEqual(papeis[3][1], "corrige esse caso que falhou")

    def test_antes_de_tentar_de_novo_diz_o_que_deu_errado(self):
        saida = self.abrir(self.EXEMPLOS + ["t"], [PY_ERRADO, ("```python\ndef", True), PY_CERTO])
        self.assertLess(saida.index("dobro(3) deveria dar 6, mas deu 5"), saida.index("Tentativa 2 de 3"))
        self.assertLess(saida.index("parou no limite"), saida.index("Tentativa 3 de 3"))

    def test_segunda_tentativa_que_nao_termina_nao_perde_a_primeira_resposta(self):
        cheio = urllib.error.HTTPError("", 400, "", {}, io.BytesIO(b"exceeds the available context size"))
        for erro, aviso in ((KeyboardInterrupt(), "interrompida"), (cheio, "context size")):
            with self.subTest(aviso):
                saida = self.abrir(self.EXEMPLOS + ["t", "muda o nome para duplicar"], [PY_ERRADO, erro, "ok"])
                self.assertRegex(saida, "A tentativa 2 não terminou.*" + aviso)
                self.assertIn("Matuta › " + PY_ERRADO, saida)
                self.assertIn("return x + 2", str(self.conversa(2)))
                self.assertIn("dobro(3) deveria dar 6, mas deu 5", str(self.conversa(2)))

    def test_erro_avisa_que_os_exemplos_continuam_guardados(self):
        self.assertIn("continuam guardados", self.abrir(self.EXEMPLOS, [ValueError("caiu")]))
        self.assertNotIn("continuam guardados", self.abrir(["Oi"], [ValueError("caiu")]))

    def test_preco_com_virgula_sem_aspas_avisa_que_vale_dos_dois_jeitos(self):
        exemplos = ["/exemplos", "preco(10.5) -> 10,50", "/fim", "Escreva em Python preco(v)", "n"]
        self.assertIn("'10,50'", self.abrir(exemplos, [PY_CERTO], funcao="preco").split("Gerando")[0].split("/fim")[-1])
        self.assertNotIn("dos dois jeitos", self.abrir(self.EXEMPLOS + ["n"], [PY_CERTO]))

    def test_sem_exemplos_nada_muda(self):
        saida = self.abrir(["Escreva em Python dobro(x)"], [PY_ERRADO])
        self.assertEqual(len(self.chamadas), 1)
        self.assertNotIn("Executar", saida)


if __name__ == "__main__":
    unittest.main()
