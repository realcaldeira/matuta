"""Corrige as perguntas gerais pelos critérios de perguntas.py e mede o idioma do raciocínio.

Uso: python3 avaliar.py [arquivo.json ...]
Sem argumentos, corrige os arquivos de respostas/ e grava resultado.json.
"""
import json
import re
import sys
from pathlib import Path

from perguntas import CATEGORIAS, TODAS, corrigir

AQUI = Path(__file__).parent
ORDEM = ["gemma", "pt-codigo", "pt-codigo-curta", "pt-codigo-atual", "original", "original-q4", "ornith"]
CRITERIO = {qid: (cat, certo, errado) for cat, qid, _, certo, errado, _, _ in TODAS}
POR_TEXTO = {texto: qid for _, qid, texto, *_ in TODAS}

# Palavras frequentes que só existem em um dos idiomas. Ficam de fora as que também são
# palavras-chave de programação (for, in, if, is, not, and), para o código não contar como inglês.
PT = set("que não para uma com é os das dos em um na mais como mas foi ao ele tem à seu sua ou ser quando muito há "
         "nos já está eu também só pelo pela até isso ela entre depois sem mesmo ter quem nas esse você essa nem meu "
         "minha qual então vou preciso deve pode são sobre porque aqui agora resposta usuário pergunta".split())
EN = set("the of to that it was on are be by at an which but have has they you their would should will there what "
         "about so need user we then how answer question response option draft check my".split())
LIMIAR = 0.8  # um texto conta como "em português" quando pelo menos 80% dessas palavras são portuguesas


def idioma(texto):
    """Parte do texto em português, de 0 a 1, ou None quando não há palavras para medir."""
    palavras = re.findall(r"[a-zà-ú']+", re.sub(r"```.*?```|`[^`\n]*`", " ", texto, flags=re.S).lower())
    pt, en = sum(p in PT for p in palavras), sum(p in EN for p in palavras)
    return pt / (pt + en) if pt + en >= 5 else None


def media(valores, casas=1):
    valores = [v for v in valores if v is not None]
    return round(sum(valores) / len(valores), casas) if valores else None


def mediana(valores):
    v = sorted(x for x in valores if x is not None)
    return round((v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2, 1) if v else None


def avaliar(caminho):
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    categorias = {cat: dict(certas=0, total=0) for cat in CATEGORIAS}
    perguntas = []
    for r in dados:
        qid = r.get("id") or POR_TEXTO[r["pergunta"]]
        cat, certo, errado = CRITERIO[qid]
        ok = corrigir(certo, errado, r["resposta"])
        categorias[cat]["certas"] += ok
        categorias[cat]["total"] += 1
        perguntas.append(dict(id=qid, categoria=cat, rodada=r.get("rodada", 1), ok=ok, segundos=r["segundos"],
                              sem_resposta=not r["resposta"].strip(),
                              raciocinio_pt=idioma(r.get("pensamento", "")), resposta_pt=idioma(r["resposta"])))
    racs = [p["raciocinio_pt"] for p in perguntas if p["raciocinio_pt"] is not None]
    resps = [p["resposta_pt"] for p in perguntas if p["resposta_pt"] is not None]
    return dict(perfil=dados[0].get("perfil", ""), categorias={c: v for c, v in categorias.items() if v["total"]},
                certas=sum(p["ok"] for p in perguntas), total=len(perguntas),
                raciocinios_em_portugues=sum(v >= LIMIAR for v in racs), raciocinios_medidos=len(racs),
                respostas_em_portugues=sum(v >= LIMIAR for v in resps), respostas_medidas=len(resps),
                sem_resposta=sum(p["sem_resposta"] for p in perguntas),
                segundos_por_pergunta=media([p["segundos"] for p in perguntas]),
                segundos_mediana=mediana([p["segundos"] for p in perguntas]),
                tokens_por_segundo=media([r.get("tps") for r in dados]),
                tokens_por_resposta=media([r.get("tokens") for r in dados], 0),
                respostas_cortadas=sum(bool(r.get("cortada")) for r in dados),
                memoria_gb=max([r["memoria_gb"] for r in dados if r.get("memoria_gb")] or [None]),
                perguntas=perguntas)


def mostrar(nome, a):
    print(f"\n{nome} ({a['perfil']}): {a['certas']} de {a['total']} certas · raciocínio em português em "
          f"{a['raciocinios_em_portugues']} de {a['raciocinios_medidos']} · sem resposta em {a['sem_resposta']} · "
          f"mediana {a['segundos_mediana']} s, média {a['segundos_por_pergunta']} s · "
          f"{a['tokens_por_segundo']} tok/s · {a['memoria_gb']} GB")
    for cat, v in a["categorias"].items():
        erradas = " ".join(p["id"] for p in a["perguntas"] if p["categoria"] == cat and not p["ok"])
        print(f"  {CATEGORIAS[cat]:13} {v['certas']} de {v['total']}" + (f"   erradas: {erradas}" if erradas else ""))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for caminho in sys.argv[1:]:
            mostrar(Path(caminho).name, avaliar(caminho))
    else:
        arquivos = sorted((AQUI / "respostas").glob("*.json"), key=lambda p: (ORDEM + [p.stem]).index(p.stem))
        resultado = {p.stem: avaliar(p) for p in arquivos}
        for nome, a in resultado.items():
            mostrar(nome, a)
        (AQUI / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
