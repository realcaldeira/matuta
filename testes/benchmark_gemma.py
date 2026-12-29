import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

from metal import counters, menu
from tarefas_prova import PEDIDOS


def measure(binary, draft, output):
    engine = menu.Motor()
    engine.perfil = menu.ler_perfil()
    command = [binary, engine.perfil[0], "--serve", "120"]
    if draft:
        command.extend(["--mtp", draft])
    samples = []
    with output.with_suffix(".log").open("wb") as log:
        engine.processo = subprocess.Popen(command, bufsize=0, stdin=subprocess.PIPE,
                                          stdout=subprocess.PIPE, stderr=log, start_new_session=True)
        try:
            if engine._linha() != ["P"]:
                raise RuntimeError("Engine failed to start")
            def sample(name, messages, limit):
                before = counters(engine.processo.pid)
                start = time.perf_counter()
                first = []
                def capture(kind, chunk):
                    if chunk and not first:
                        first.append(time.perf_counter() - start)
                result = engine.gerar(messages, False, dict(num_predict=limit, num_ctx=4096, temperature=0, seed=42), capture)
                elapsed = time.perf_counter() - start
                footprint, rss, energy = counters(engine.processo.pid)
                answer = result["message"]["content"]
                if not answer.strip() or not first:
                    raise RuntimeError(f"Empty result for {name}")
                count = result["eval_count"] - int(result["done_reason"] == "stop")
                row = dict(task=name, tokens=count, seconds=round(elapsed, 4), first_s=round(first[0], 4),
                           tokens_s=round(count / elapsed, 2), cached=result["prompt_eval_cached_count"],
                           proposed=result["draft_proposed"], accepted=result["draft_accepted"],
                           rss_mb=round(rss / 1e6, 1), footprint_mb=round(footprint / 1e6, 1),
                           process_j=round((energy - before[2]) / 1e9, 4),
                           sha256=hashlib.sha256(answer.encode()).hexdigest())
                if name != "warmup":
                    samples.append(row)
                    print(name, row["tokens_s"], row["rss_mb"], row["process_j"], row["cached"], flush=True)
                return answer
            sample("warmup", [dict(role="user", content="Diga olá.")], 8)
            for key in ("p1_cesar", "p13_diferenca", "p19_camel"):
                prompt = [dict(role="user", content=PEDIDOS[key])]
                answer = sample(key, prompt, 96)
                sample(key + "_repeat", prompt, 96)
                sample(key + "_followup", prompt + [dict(role="assistant", content=answer),
                       dict(role="user", content="Continue o código a partir de onde parou.")], 64)
        finally:
            engine.fechar()
    output.write_text(json.dumps(samples, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mtp", type=Path)
    args = parser.parse_args()
    measure(args.binary, args.mtp, args.output)
