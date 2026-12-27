#!/usr/bin/env python3
"""Mede as perguntas de uma conversa no motor Rust, com e sem o modelo auxiliar, e no Ollama.

Uso:
  python3 testes/conversas.py [saida.json]

Precisa do menu/matuta compilado, do modelo auxiliar e do Ollama aberto. Leva uns 3 minutos.
A primeira pergunta cola um trecho do menu/codigo.py. As duas seguintes continuam a conversa.
"""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "menu"))
import codigo as menu

menu.BINARIO = RAIZ / "menu" / "matuta"
OPCOES = dict(temperature=0, num_predict=80, num_ctx=8192, seed=1)
TAMANHOS = (2000, 9000, 18000)  # caracteres colados
MOTORES = ("rust", "rust sem auxiliar", "ollama")
PERGUNTAS = ("Escreva em Python soma(a, b). Só o código.", "Agora subtrai(a, b). Só o código.",
             "Agora multiplica(a, b). Só o código.")
POPEN = subprocess.Popen


def sem_auxiliar(args, **kw):
    if "--draft" in args:
        i = args.index("--draft")
        args = args[:i] + args[i + 2:]
    return POPEN(args, **kw)


def medir(motor, chars, fonte):
    menu.MOTOR.ligado = motor != "ollama"
    subprocess.Popen = sem_auxiliar if motor == "rust sem auxiliar" else POPEN
    conversa = [dict(role="user", content="Guarde este código:\n" + fonte[:chars]),
                dict(role="assistant", content="Guardado.")]
    perguntas = []
    for pergunta in PERGUNTAS:
        conversa.append(dict(role="user", content=pergunta))
        inicio, primeira = time.time(), []
        r = menu.consultar(conversa, False, OPCOES, ao_vivo=lambda *a: primeira or primeira.append(time.time() - inicio))
        perguntas.append(dict(segundos=round(time.time() - inicio, 2), primeira_palavra=round(primeira[0], 2),
                              tokens=r.get("eval_count"), tokens_do_contexto=r.get("prompt_eval_count"),
                              resposta=r["message"]["content"]))
        conversa.append(dict(role="assistant", content=r["message"]["content"]))
    menu.MOTOR.fechar()
    subprocess.Popen = POPEN
    if motor == "ollama":
        menu.liberar_ollama()
        time.sleep(2)
    seguintes = perguntas[1:]
    return dict(motor=motor, caracteres=chars,
                primeira_pergunta_s=perguntas[0]["segundos"],
                seguintes_s=round(statistics.mean(p["segundos"] for p in seguintes), 2),
                seguintes_primeira_palavra_s=round(statistics.mean(p["primeira_palavra"] for p in seguintes), 2),
                perguntas=perguntas)


def main():
    saida = Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "testes" / "conversas.json")
    fonte = (RAIZ / "menu" / "codigo.py").read_text(encoding="utf-8")
    menu.liberar_ollama()
    medidas = []
    for chars in TAMANHOS:
        for motor in MOTORES:
            m = medir(motor, chars, fonte)
            medidas.append(m)
            contexto = m["perguntas"][0]["tokens_do_contexto"]
            print(f"{chars:6} caracteres | {motor:18} | contexto {contexto} | 1a {m['primeira_pergunta_s']:5.1f} s | "
                  f"seguintes {m['seguintes_s']:5.2f} s", flush=True)
    saida.write_text(json.dumps(medidas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
