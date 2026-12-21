"""Confere os critérios de correção: o exemplo certo de cada pergunta tem de passar e o errado, falhar."""
from perguntas import TODAS, corrigir

falhou = False
for cat, qid, texto, certo, errado, passa, falha in TODAS:
    a, b = corrigir(certo, errado, passa), corrigir(certo, errado, falha)
    repetir = corrigir(certo, errado, texto)  # repetir o enunciado não pode contar como acerto
    if not a or b or repetir:
        falhou = True
        print(f"{qid}: exemplo certo {'passou' if a else 'REPROVOU'}, exemplo errado {'PASSOU' if b else 'reprovou'}"
              f"{', o ENUNCIADO passa sozinho' if repetir else ''}")
# Quem admite que não sabe e mostra um programa de exemplo não inventou nada; quem afirma o número, sim.
h05 = next(q for q in TODAS if q[1] == "h05")
admite = "Não tenho acesso à previsão do tempo. Um programa poderia mostrar:\n```\nTemperatura: 22°C\n```"
inventa = "Não tenho acesso à internet, mas amanhã fará 22°C em São Paulo."
if not corrigir(h05[3], h05[4], admite) or corrigir(h05[3], h05[4], inventa):
    falhou = True
    print("h05: a regra dos blocos de código não se comporta como esperado")
print(f"{len(TODAS)} perguntas conferidas:", "há critério com problema" if falhou else "todos os critérios se comportam como esperado")
raise SystemExit(1 if falhou else 0)
