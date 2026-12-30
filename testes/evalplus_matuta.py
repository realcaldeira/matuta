"""Mede o Matuta e o Qwen3.5 9B base na régua oficial do EvalPlus (HumanEval e HumanEval+).

Uso (com o venv onde o evalplus está instalado):
  ~/.cache/matuta/evalplus-venv/bin/python testes/evalplus_matuta.py
  ~/.cache/matuta/evalplus-venv/bin/python testes/evalplus_matuta.py --limite 5 --saida /tmp/smoke.json

Os dois rodam nos mesmos pesos (qwen3.5:9b-q4_K_M) pelo motor em Rust, com decodificação gulosa
(temperature=0, think=False), seguindo o protocolo pass@1 do EvalPlus. A única diferença entre
`qwen` e `matuta` é a instrução de sistema do perfil `qwen3.5-pt-codigo`.
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from evalplus.data import get_human_eval_plus, write_jsonl
from evalplus.evaluate import evaluate
from evalplus.sanitize import sanitize

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "menu"))
import codigo as menu  # noqa: E402

BINARIO = menu.PASTA_MENU / "matuta" if (menu.PASTA_MENU / "matuta").is_file() else RAIZ / "menu" / "matuta"
MTP = menu.PASTA_MENU / menu.MTP_FILE if (menu.PASTA_MENU / menu.MTP_FILE).is_file() else BINARIO.with_name(menu.MTP_FILE)
SAIDA_PADRAO = RAIZ / "testes" / "programacao" / "evalplus-humaneval-gemma.json"


def prompt_evalplus(enunciado):
    return (
        "Please provide a self-contained Python script that solves the following problem "
        f"in a markdown code block:\n```python\n{enunciado.strip()}\n```"
    )


class MotorLocal:
    def __init__(self, usar_auxiliar=True):
        self.modelo, self.sistema, self.params = menu.ler_perfil()
        if not BINARIO.is_file():
            raise SystemExit(f"Binário não encontrado: {BINARIO}")
        cmd = [str(BINARIO), str(self.modelo), "--serve", "300"]
        if usar_auxiliar and MTP.is_file():
            cmd += ["--mtp", str(MTP)]
        menu.liberar_ollama()
        self.proc = subprocess.Popen(
            cmd, bufsize=0, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        self.sobra = b""
        if self._linha() != ["P"]:
            raise RuntimeError("O motor em Rust não iniciou")

    def _ler(self, pronto):
        while not (n := pronto(self.sobra)):
            pedaco = os.read(self.proc.stdout.fileno(), 65536)
            if not pedaco:
                raise RuntimeError("O motor em Rust parou inesperadamente")
            self.sobra += pedaco
        out, self.sobra = self.sobra[:n], self.sobra[n:]
        return out

    def _linha(self):
        return self._ler(lambda s: s.find(b"\n") + 1).decode().split()

    def _bytes(self, n):
        return self._ler(lambda s: n if len(s) >= n else 0)

    def gerar(self, usuario, com_sistema, num_predict=1024, num_ctx=4096):
        estavel = f"<|turn>system\n{self.sistema}<turn|>\n" if com_sistema else ""
        fim = f"<|turn>user\n{usuario}<turn|>\n<|turn>model\n{menu.PENSAR_DESLIGADO}"
        sb, tb = estavel.encode("utf-8"), fim.encode("utf-8")
        cabecalho = f"{num_predict} {num_ctx} 0 20 0.95 0 0 42 {len(sb)} {len(tb)} 0\n".encode()
        t0 = time.perf_counter()
        self.proc.stdin.write(cabecalho + sb + tb)
        saida = bytearray()
        linha = self._linha()
        while linha[0] == "T":
            saida.extend(self._bytes(int(linha[1])))
            linha = self._linha()
        wall = time.perf_counter() - t0
        if linha[0] == "E":
            raise RuntimeError(f"Erro do motor: {linha}")
        _, razao, entrada, reuso, prefill, escritos, segundos, *_ = linha
        return dict(
            texto=saida.decode("utf-8", errors="replace"),
            razao=razao,
            entrada=int(entrada),
            tokens=int(escritos),
            segundos=float(segundos),
            wall=wall,
        )

    def fechar(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=15)
        except Exception:
            self.proc.kill()


def rodar_modo(motor, problemas, ids, modo, pasta_tmp):
    com_sistema = modo == "matuta"
    amostras, metricas = [], {}
    inicio = time.perf_counter()
    for i, tid in enumerate(ids, 1):
        prob = problemas[tid]
        r = motor.gerar(prompt_evalplus(prob["prompt"]), com_sistema=com_sistema)
        codigo = sanitize(r["texto"], entrypoint=prob["entry_point"])
        amostras.append(dict(task_id=tid, solution=codigo))
        metricas[tid] = dict(
            tokens=r["tokens"],
            segundos=round(r["segundos"], 3),
            wall=round(r["wall"], 3),
            razao=r["razao"],
        )
        if i == 1 or i % 20 == 0 or i == len(ids):
            decorrido = time.perf_counter() - inicio
            tot_tok = sum(m["tokens"] for m in metricas.values())
            print(f"[{modo:6}] {i:3d}/{len(ids)} ({decorrido:5.1f}s, {tot_tok / max(decorrido, 1e-6):5.1f} tok/s)", flush=True)

    if platform.system() == "Darwin":
        os.environ.setdefault("EVALPLUS_MAX_MEMORY_BYTES", "-1")

    arq_amostras = pasta_tmp / f"{modo}.jsonl"
    # EvalPlus exige todas as 164 chaves no jsonl; num teste parcial (--limite), preenche o resto vazio
    cheias = amostras + [dict(task_id=t, solution="") for t in problemas if t not in metricas]
    write_jsonl(str(arq_amostras), cheias)
    # Avalia com o corretor oficial do EvalPlus (base + plus)
    evaluate(dataset="humaneval", samples=str(arq_amostras), parallel=4, i_just_wanna_run=True)
    arq_res = pasta_tmp / f"{modo}_eval_results.json"
    bruto = json.loads(arq_res.read_text(encoding="utf-8"))

    por_tarefa = {}
    base_ok = plus_ok = 0
    for tid in ids:
        item = bruto["eval"][tid][0]
        b_ok = item["base_status"] == "pass"
        p_ok = b_ok and item["plus_status"] == "pass"
        base_ok += b_ok
        plus_ok += p_ok
        por_tarefa[tid] = dict(base=b_ok, plus=p_ok, **metricas[tid])

    toks = [m["tokens"] for m in metricas.values()]
    segs = [m["segundos"] for m in metricas.values()]
    n = len(ids)
    resumo = dict(
        tarefas=n,
        humaneval_certas=base_ok,
        humaneval_pct=round(100 * base_ok / n, 1),
        humaneval_plus_certas=plus_ok,
        humaneval_plus_pct=round(100 * plus_ok / n, 1),
        tokens_mediana=round(statistics.median(toks), 1),
        tokens_media=round(statistics.mean(toks), 1),
        tokens_total=sum(toks),
        segundos_total=round(sum(segs), 1),
        segundos_mediana=round(statistics.median(segs), 2),
        tokens_por_segundo=round(sum(toks) / max(sum(segs), 1e-6), 1),
        wall_total=round(time.perf_counter() - inicio, 1),
    )
    print(
        f"==> {modo:6}: HumanEval {base_ok}/{n} ({resumo['humaneval_pct']}%) | "
        f"HumanEval+ {plus_ok}/{n} ({resumo['humaneval_plus_pct']}%) | "
        f"mediana {resumo['tokens_mediana']:.0f} tok | {resumo['tokens_por_segundo']} tok/s",
        flush=True,
    )
    return dict(resumo=resumo, tarefas=por_tarefa)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limite", type=int, default=0, help="Avalia só as N primeiras tarefas (0 = todas as 164)")
    ap.add_argument("--modos", nargs="+", default=["gemma", "matuta"], choices=["gemma", "matuta"])
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    args = ap.parse_args()

    problemas = get_human_eval_plus()
    ids = list(problemas.keys())
    if args.limite > 0:
        ids = ids[:args.limite]

    ambiente = json.loads((RAIZ / "testes" / "ambiente.json").read_text(encoding="utf-8"))
    resultado = dict(
        benchmark="EvalPlus HumanEval / HumanEval+",
        versao_evalplus="0.3.1",
        protocolo=dict(temperature=0, think=False, num_predict=1024, num_ctx=4096, motor="rust+mtp", pesos="gemma4-gguf:12b-q4_K_M"),
        maquina=ambiente.get("maquina", {}),
        data=time.strftime("%Y-%m-%d"),
        modelos={},
    )

    motor = MotorLocal(usar_auxiliar=True)
    try:
        motor.gerar("Reply only: ok", com_sistema=False, num_predict=8)  # aquecimento
        with tempfile.TemporaryDirectory(prefix="matuta-evalplus-") as tmp:
            pasta = Path(tmp)
            for modo in args.modos:
                resultado["modelos"][modo] = rodar_modo(motor, problemas, ids, modo, pasta)
    finally:
        motor.fechar()

    if {"gemma", "matuta"} <= resultado["modelos"].keys():
        q = resultado["modelos"]["gemma"]["tarefas"]
        m = resultado["modelos"]["matuta"]["tarefas"]
        resultado["comparacao_plus"] = dict(
            ambos_certos=sum(q[t]["plus"] and m[t]["plus"] for t in ids),
            so_matuta=sum(m[t]["plus"] and not q[t]["plus"] for t in ids),
            so_base=sum(q[t]["plus"] and not m[t]["plus"] for t in ids),
            ambos_errados=sum(not q[t]["plus"] and not m[t]["plus"] for t in ids),
        )
        print("COMPARAÇÃO HumanEval+:", resultado["comparacao_plus"], flush=True)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("salvo em", args.saida, flush=True)


if __name__ == "__main__":
    main()
