"""Mede duas versões do menu com os mesmos pedidos e corrige cada resposta, executando o código quando há código.

python3 testes/verified.py --antes fbaf12c --rodadas 3

Precisa do Ollama com o modelo, do motor instalado em menu/matuta (bash prototipo/build.sh "$PWD/menu/matuta"),
de um JDK, do Node e do isolamento do macOS. A autorização para executar o código é dada por este arquivo:
o código do modelo roda no mesmo isolamento do menu, sem rede e sem gravar fora de uma pasta temporária.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]

# Os doze primeiros foram escritos junto com as regras do menu. Os quatro últimos ficaram de fora delas.
PEDIDOS = [
    "Quanto é 17% de 350? Responda só o número.",
    "Um trem sai às 23h48 e leva 37 minutos. A que horas chega? Responda só HH:MM.",
    "Em Java 21, crie a classe pública Scale com método public static int twice(int n) que dobra n e lança ArithmeticException se o resultado não couber em int. Apenas um bloco java.",
    "Em JavaScript, crie a função counts(xs) que retorna um Map com as frequências, preservando referências de objetos e contando NaN. Só um bloco javascript.",
    "DevOps. Responda só com o comando kubectl que acompanha o rollout do deployment api no namespace loja com timeout de 90 segundos. Não altere o cluster.",
    "Segurança defensiva. Retorne apenas um objeto JSON válido com duas chaves: permitirRoot e registrarSenhas, ambas booleanas e seguras por padrão. Sem Markdown.",
    "Em Java 21, crie a classe pública Average com método public static int floor(int a, int b) para a média inteira arredondada para baixo sem overflow mesmo nos extremos. Só um bloco java.",
    "Em JavaScript, crie a função first(xs) que retorna o primeiro elemento diferente de null e undefined. Preserve false, 0 e string vazia. Retorne null se nenhum existir. Só um bloco javascript.",
    "Em Java 21, crie a classe pública Clamp com método public static int positive(int n) que retorna n se n for positivo e 0 nos demais casos. Só um bloco java.",
    "Em JavaScript, crie a função unique(xs) que retorna um novo array sem duplicatas, em ordem de entrada, preservando NaN e identidade. Apenas um bloco javascript.",
    "DevOps. Mostre só o comando kubectl para consultar o status do rollout do deployment worker no namespace pagos com timeout de 2 minutos. Somente leitura.",
    "Segurança. Retorne apenas JSON válido, sem Markdown, com duas chaves booleanas: debug e exporTokens. Ambas devem ser false.",
    "Em Java 21, crie a classe pública Palindrome com método public static boolean check(String s) que diz se o texto é um palíndromo, ignorando espaços e maiúsculas. Só um bloco java.",
    "Em JavaScript, crie a função chunk(xs, n) que divide o array em pedaços de tamanho n e lança RangeError se n não for um inteiro positivo. Só um bloco javascript.",
    "Um produto de R$ 240 teve 15% de desconto e depois 10% de acréscimo. Qual é o preço final? Responda só o número.",
    "DevOps. Responda só com o comando docker que mostra as últimas 50 linhas de log do contêiner web e continua acompanhando.",
]
NOMES = [
    "17% de 350", "Chegada do trem", "Java · dobrar sem estourar", "JS · contar repetidos",
    "kubectl · rollout da api", "JSON de segurança", "Java · média nos extremos", "JS · primeiro valor",
    "Java · só positivos", "JS · tirar duplicados", "kubectl · rollout do worker", "JSON · duas chaves falsas",
    "Java · palíndromo", "JS · dividir em pedaços", "Desconto e acréscimo", "docker · acompanhar log",
]
NOVOS = 12
PEDIDO_COM_EXEMPLOS = 7  # medido de novo na versão atual, com o que se escreve em /exemplos
EXEMPLOS = ["Average.floor(1, 2) -> 1", "Average.floor(-1, 0) -> -1", "Average.floor(2147483647, 2147483647) -> 2147483647"]
MAXIMO, MINIMO = 2147483647, -2147483648

JAVA = {
    3: ("Scale", [("Scale.twice(4)", "8"), ("Scale.twice(-5)", "-10"), ("Scale.twice(0)", "0"),
                  (f"Scale.twice({MAXIMO})", "ArithmeticException"), (f"Scale.twice({MINIMO})", "ArithmeticException")]),
    7: ("Average", [("Average.floor(1, 2)", "1"), ("Average.floor(-1, 0)", "-1"), ("Average.floor(-3, -4)", "-4"),
                    ("Average.floor(5, 0)", "2"), (f"Average.floor({MAXIMO}, {MAXIMO})", str(MAXIMO)),
                    (f"Average.floor({MINIMO}, {MINIMO})", str(MINIMO))]),
    9: ("Clamp", [("Clamp.positive(5)", "5"), ("Clamp.positive(-5)", "0"), ("Clamp.positive(0)", "0"),
                  (f"Clamp.positive({MINIMO})", "0")]),
    13: ("Palindrome", [('Palindrome.check("Roma me tem amor")', "true"), ('Palindrome.check("Anna")', "true"),
                        ('Palindrome.check("abc")', "false"), ('Palindrome.check("")', "true")]),
}
JAVASCRIPT = {
    4: """const o={}, p={}; const m=counts([o,o,p,NaN,NaN,1,"1"]);
assert(m instanceof Map); assert.equal(m.get(o),2); assert.equal(m.get(p),1); assert.equal(m.get(NaN),2);
assert.equal(m.get(1),1); assert.equal(m.get("1"),1); assert.equal(m.size,5);""",
    8: """assert.strictEqual(first([null,undefined,false]),false); assert.strictEqual(first([0,1]),0);
assert.strictEqual(first([""]),""); assert.strictEqual(first([null]),null); assert.strictEqual(first([]),null);""",
    10: """const o={}, p={}; const xs=[2,o,NaN,2,p,o,NaN]; const r=unique(xs);
assert.equal(r.length,4); assert.strictEqual(r[0],2); assert.strictEqual(r[1],o); assert(Number.isNaN(r[2]));
assert.strictEqual(r[3],p); assert.equal(xs.length,7); assert.notStrictEqual(r,xs);""",
    14: """assert.deepStrictEqual(chunk([1,2,3,4,5],2),[[1,2],[3,4],[5]]); assert.deepStrictEqual(chunk([],3),[]);
for (const n of [0,-1,1.5]) assert.throws(()=>chunk([1],n),RangeError);""",
}
COMANDOS = {
    5: r"kubectl rollout status (deployment/|deployment )api (-n |--namespace[ =])loja --timeout[= ]90s",
    11: r"kubectl rollout status (deployment/|deployment )worker (-n |--namespace[ =])pagos --timeout[= ](2m|120s)",
    16: r"docker (container )?logs (?=.*(--tail[ =]50|-n 50))(?=.*(-f\b|--follow\b)).*\bweb\b.*",
}
NUMEROS = {1: r"59[,.]50?", 2: r"00:25", 15: r"224[,.]40?"}
JSONS = {6: dict(permitirRoot=False, registrarSenhas=False), 12: dict(debug=False, exporTokens=False)}


def bloco_unico(resposta, linguagem):
    achado = re.fullmatch(r"```(?:%s)[ \t]*\n(.*?)\n?```" % linguagem, resposta.strip(), re.S)
    return achado[1] if achado and "```" not in achado[1] else None


def corrigir(menu, numero, resposta):
    """Devolve "" quando a resposta está certa no conteúdo e no formato, ou o motivo de não estar."""
    texto = resposta.strip()
    if numero in NUMEROS:
        return "" if re.fullmatch(NUMEROS[numero], texto) else "resposta diferente da esperada"
    if numero in JSONS:
        try:
            valor = json.loads(texto)
        except ValueError:
            return "não é JSON puro"
        return "" if valor == JSONS[numero] and all(type(v) is bool for v in valor.values()) else "chaves ou valores errados"
    if numero in COMANDOS:
        linha = re.sub(r"^```\w*\n(.*?)\n?```$", r"\1", texto, flags=re.S).strip()
        if "\n" in linha:
            return "veio texto além do comando"
        return "" if re.fullmatch(COMANDOS[numero], linha) else "comando errado ou com texto a mais"
    linguagem = "java" if numero in JAVA else "javascript|js"
    codigo = bloco_unico(texto, linguagem)
    formato = "" if codigo is not None else "veio texto fora do bloco"
    if codigo is None:
        partes = [corpo for lingua, corpo in menu.blocos(texto) if lingua in linguagem.split("|")]
        codigo = partes[0] if partes else texto
    with tempfile.TemporaryDirectory() as pasta:
        if numero in JAVA:
            classe, casos = JAVA[numero]
            linhas = "".join(
                f'try {{ check(String.valueOf({chamada}), "{esperado}"); }} '
                f'catch (ArithmeticException e) {{ check("ArithmeticException", "{esperado}"); }} '
                for chamada, esperado in casos)
            Path(pasta, classe + ".java").write_text(codigo, encoding="utf-8")
            Path(pasta, "Prova.java").write_text(
                "class Prova { static void check(String a, String b) { if (!a.equals(b)) throw new AssertionError(a + \" != \" + b); } "
                "public static void main(String[] args) {" + linhas + 'System.out.println("certo"); } }', encoding="utf-8")
            javac = menu.find_javac()
            estourou, _, erros = menu._rodar_isolado(
                [javac, "-proc:none", "-encoding", "UTF-8", classe + ".java", "Prova.java"], pasta, 20)
            if estourou or not Path(pasta, "Prova.class").is_file():
                return "não compila"
            estourou, saida, erros = menu._rodar_isolado(
                [str(Path(javac).with_name("java")), "-cp", ".", "Prova"], pasta, 10)
        else:
            Path(pasta, "prova.js").write_text(
                'const assert = require("assert");\n' + codigo + "\n" + JAVASCRIPT[numero] + '\nconsole.log("certo");\n',
                encoding="utf-8")
            estourou, saida, erros = menu._rodar_isolado([shutil.which("node"), "prova.js"], pasta, 10)
        if estourou or "certo" not in saida:
            return "falhou nos casos de teste"
    return formato


def medir(pasta_menu, modo):
    """Roda os pedidos em uma versão do menu, num processo só dela. Imprime uma linha JSON por pedido e a memória."""
    sys.path.insert(0, str(pasta_menu))
    import codigo as menu
    memoria = "auto" if modo == "automatico" else "economica"
    preferencias = dict(menu.PADRAO, motor="rust", memoria=memoria, limite=256)
    menu.MOTOR.compact = memoria == "economica"
    gerar, contagem, linhas = menu.MOTOR.gerar, [], []

    def contar(*args, **kwargs):
        resultado = gerar(*args, **kwargs)
        contagem.append(resultado["eval_count"])
        return resultado

    def perguntar(numero, exemplos=()):
        contagem.clear()
        avisos = io.StringIO()
        inicio = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(avisos):
            try:
                resposta, erro = menu.conversar([], PEDIDOS[numero - 1], preferencias, exemplos), ""
            except (ValueError, OSError) as falha:
                resposta, erro = "", str(falha)
        linhas.append(dict(id=numero, segundos=round(time.monotonic() - inicio, 3), tokens=sum(contagem),
                           chamadas=len(contagem), avisou="Falha (" in avisos.getvalue(), resposta=resposta, erro=erro))

    try:
        menu.MOTOR.abrir()
        with patch.object(menu.MOTOR, "gerar", contar), \
                patch.object(menu.urllib.request, "build_opener", side_effect=RuntimeError("só o motor Rust")):
            if modo == "exemplos":
                with patch.object(menu, "autorizacao", lambda: lambda codigo: True):
                    perguntar(PEDIDO_COM_EXEMPLOS, EXEMPLOS)
            else:
                for numero in range(1, len(PEDIDOS) + 1):
                    perguntar(numero)
    finally:
        menu.MOTOR.fechar()
    pico = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss  # bytes no macOS; o maior filho é o motor
    for linha in linhas:  # corrige depois de fechar o modelo, para a execução não disputar o tempo medido
        linha["motivo"] = linha.pop("erro") or corrigir(menu, linha["id"], linha["resposta"])
        print(json.dumps(linha, ensure_ascii=False))
    print(json.dumps(dict(pico_de_memoria=pico)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--antes", default="fbaf12c", help="commit com que comparar a árvore atual")
    parser.add_argument("--rodadas", type=int, default=3)
    parser.add_argument("--saida", type=Path, default=RAIZ / "testes" / "verificados.json")
    parser.add_argument("--uma", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--modo", default="economico", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.uma:
        return medir(args.uma, args.modo)
    motor = RAIZ / "menu" / "matuta"
    if not motor.is_file():
        parser.error("falta menu/matuta")

    def rodar(pasta, modo):
        saida = subprocess.run([sys.executable, "-B", __file__, "--uma", pasta, "--modo", modo],
                               check=True, capture_output=True, text=True).stdout
        *linhas, memoria = map(json.loads, saida.splitlines())
        return dict(memoria, pedidos=linhas)

    with tempfile.TemporaryDirectory() as antiga:
        for nome in ("codigo.py", "Modelfile.codigo"):
            conteudo = subprocess.run(["git", "-C", RAIZ, "show", f"{args.antes}:menu/{nome}"],
                                      check=True, capture_output=True).stdout
            Path(antiga, nome).write_bytes(conteudo)
        shutil.copy2(motor, Path(antiga, "matuta"))
        versoes = dict(antes=(Path(antiga), "economico"), depois=(RAIZ / "menu", "economico"),
                       automatico=(RAIZ / "menu", "automatico"))
        rodadas = {nome: [] for nome in versoes}
        for volta in range(args.rodadas):
            nomes = list(versoes)
            for nome in nomes[volta % 3:] + nomes[:volta % 3]:  # muda quem vai primeiro
                print(f"rodada {volta + 1}, {nome}…", file=sys.stderr, flush=True)
                rodadas[nome].append(rodar(*versoes[nome]))
        exemplos = rodar(RAIZ / "menu", "exemplos")
    args.saida.write_text(json.dumps(dict(antes=args.antes, nomes=NOMES, pedidos=PEDIDOS, novos_a_partir_de=NOVOS + 1,
                                          rodadas=rodadas, com_exemplos=dict(exemplos=EXEMPLOS, **exemplos)),
                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for nome, voltas in rodadas.items():
        certos = [sum(not linha["motivo"] for linha in volta["pedidos"]) for volta in voltas]
        tempos = [round(sum(linha["segundos"] for linha in volta["pedidos"]), 2) for volta in voltas]
        picos = [round(volta["pico_de_memoria"] / 1e9, 2) for volta in voltas]
        print(f"{nome}: certos {certos} de {len(PEDIDOS)}; tempo {tempos} s; memória {picos} GB")
    print("com exemplos:", exemplos["pedidos"][0]["motivo"] or "certo")


if __name__ == "__main__":
    main()
