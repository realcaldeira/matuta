"""Mede o que o menu entende de um pedido: se ele quer código, em que linguagem e com que nome.

Uso: python3 medir_leitura.py pedidos-prova.json [--saida leitura.json] [--modelo qwen3.5-pt-codigo] [--porta 11434] [--juntos 4]
     python3 medir_leitura.py pedidos-prova.json --regras antigo.py   mede as regras escritas à mão, que o modelo substituiu
     python3 medir_leitura.py --comparar leitura.json regras.json      a conta pareada entre duas medidas gravadas
Para ter as regras: git show d789f11:menu/codigo.py > antigo.py

pedidos-ajuste.json serviu para escrever a pergunta que o menu faz ao modelo. pedidos-prova.json foi escrito depois, por quem
não viu o projeto, e rotulado duas vezes, com este critério:
  pede       a pessoa quer o código de uma função, classe ou método, novo ou mudado
  linguagem  a que o pedido diz (numa conversão, a de chegada). Senão, a do código colado, a do código da conversa e a do foco.
             "outra" o menu não executa, e "livre" é quando nada disso diz
  nome       o que um teste chama. De um método, é a classe. "livre" é quando nem o pedido nem a conversa dizem
Com "livre", qualquer linguagem que o menu executa e qualquer nome servem, porque os casos de teste vão no pedido e fixam os dois.
Se a linguagem é "outra", o nome não importa, porque o menu para ali.
"""
import argparse
import importlib.util
import json
import math
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "menu"))
import codigo as menu  # noqa: E402


def ler(p):
    """(linguagem, nome, pede) e os segundos, pelo mesmo caminho que o menu faz com /casos sim."""
    prefs = dict(menu.PADRAO, foco=p["foco"])
    antes = [dict(role={"pessoa": "user"}.get(h["papel"], "assistant"), content=h["texto"]) for h in p["historico"]]
    mensagens = [*menu.instrucoes(prefs, p["pedido"]), *antes]
    opcoes = dict(num_ctx=prefs["contexto"], seed=prefs["semente"], **menu.OPCOES_DA_LEITURA)
    inicio = time.time()
    lido = menu.ler_pedido(lambda m: menu.solicitar(mensagens + m, False, opcoes, formato=menu.FORMATO_DA_LEITURA), p["pedido"])
    return lido or (None, None, None), round(time.time() - inicio, 2)


def nota(p, lido):
    """O que a leitura causa no menu. "perguntou" é quando ele pede à pessoa para dizer a linguagem ou o nome."""
    ling, nome, pede = lido
    if not p["pede"]:
        return "sugeriu numa pergunta" if pede else "certo"
    if not pede:
        return "não sugeriu"
    if not ling:
        return "perguntou"
    if ling != p["linguagem"] and (p["linguagem"] != "livre" or ling == "outra"):
        return "linguagem errada"
    if ling == "outra":
        return "certo"
    if not nome:
        return "perguntou"
    mesmo = nome.replace("_", "").lower() == p["nome"].replace("_", "").lower()  # calcular_frete vira calcularFrete numa conversão
    return "certo" if mesmo or p["nome"] == "livre" else "nome errado"


def pareada(a, b):
    """Em quantos pedidos só a primeira leitura acertou, em quantos só a segunda, e o p do teste exato do sinal.

    Os pedidos em que as duas acertam ou as duas erram não dizem qual é melhor. Se elas fossem iguais, cada um dos outros
    seria um cara ou coroa. O p é a chance de dar uma diferença pelo menos tão grande quanto a medida.
    """
    if [x["pedido"] for x in a] != [x["pedido"] for x in b]:
        raise ValueError("As duas medidas não são dos mesmos pedidos.")
    certos = [(x["nota"] == "certo", y["nota"] == "certo") for x, y in zip(a, b)]
    so_a, so_b = certos.count((True, False)), certos.count((False, True))
    n = so_a + so_b
    return so_a, so_b, min(1.0, 2 * sum(math.comb(n, k) for k in range(min(so_a, so_b) + 1)) / 2 ** n)


def comparar(a, b):
    quem = sorted({x.get("quem", "") for x in a})
    grupos = [("todos", quem)] + [("só " + q, [q]) for q in quem] + [("sem " + q, [r for r in quem if r != q]) for q in quem]
    for nome, dentro in grupos if len(quem) > 1 else grupos[:1]:
        x, y = ([r for r in m if r.get("quem", "") in dentro] for m in (a, b))
        so_a, so_b, p = pareada(x, y)
        ca, cb = (sum(r["nota"] == "certo" for r in m) for m in (x, y))
        print(f"{nome}: {ca} e {cb} certos de {len(x)} ({ca / len(x):.0%} e {cb / len(y):.0%}). Só a primeira {so_a}, só a segunda {so_b}, p = {p:.3g}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("pedidos", type=Path, nargs="?")
    a.add_argument("--comparar", type=Path, nargs=2, metavar=("LEITURA", "OUTRA"))
    a.add_argument("--saida", type=Path)
    a.add_argument("--modelo", default=menu.MODELO)
    a.add_argument("--porta", type=int, default=11434)
    a.add_argument("--juntos", type=int, default=4)
    a.add_argument("--parte", default="1/1", help="2/3 é a segunda de três partes")
    a.add_argument("--regras", type=Path)
    uso, a = a, a.parse_args()
    if a.comparar:
        return comparar(*(json.loads(m.read_text(encoding="utf-8")) for m in a.comparar))
    if not a.pedidos:
        uso.error("diga o arquivo dos pedidos")
    menu.MODELO, menu.OLLAMA = a.modelo, f"http://127.0.0.1:{a.porta}"
    n, de = map(int, a.parte.split("/"))
    pedidos = json.loads(a.pedidos.read_text(encoding="utf-8"))[n - 1::de]
    if a.regras:
        spec = importlib.util.spec_from_file_location("regras", a.regras)
        velho = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(velho)
        lidos = [((velho.descobrir_linguagem(None, p["pedido"], p["foco"]), velho.nome_pedido(p["pedido"]), velho.pede_codigo(p["pedido"])), 0) for p in pedidos]
    else:
        with ThreadPoolExecutor(a.juntos) as ex:
            lidos = list(ex.map(ler, pedidos))
    saida = [dict(p, lido=lido, nota=nota(p, lido), segundos=s) for p, (lido, s) in zip(pedidos, lidos)]
    for r in saida:
        if r["nota"] != "certo":
            print(f"{r['nota']}: era {r['pede'], r['linguagem'], r['nome']}, leu {r['lido']} | {' '.join(r['pedido'].split())[:150]}")
    placar = Counter(r["nota"] for r in saida)
    print(f"\n{placar['certo']}/{len(saida)} certos ({placar['certo'] / len(saida):.0%}) | " + ", ".join(f"{k} {v}" for k, v in placar.most_common() if k != "certo"))
    if not a.regras:
        print(f"{statistics.median(r['segundos'] for r in saida):.1f} s por pedido (mediana), {a.juntos} ao mesmo tempo")
    if a.saida:
        a.saida.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
