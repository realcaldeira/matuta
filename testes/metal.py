import ctypes
import hashlib
import json
import os
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "testes/programacao")]
from menu import codigo as menu
from scripts import instalar
from tarefas_novas import PEDIDOS

LIMIT = 96
TASKS = ["n3_faixas", "n7_mesclar"]
EXTRA = ["n4_csv", "n5_topologica", "n8_eventos", "n10_memoizar"]
LIB = ctypes.CDLL(None)


def counters(pid):
    children = (ctypes.c_int * 32)()
    size = LIB.proc_listchildpids(pid, children, ctypes.sizeof(children))
    if size < 0 or size >= ctypes.sizeof(children):
        raise RuntimeError("Cannot enumerate child processes")
    usage = (ctypes.c_uint64 * 128)()
    if LIB.proc_pid_rusage(pid, 6, usage):
        raise RuntimeError("Cannot read macOS process counters")
    totals = [usage[9], usage[8], usage[42]]
    for child in children:
        if child > 0:
            totals = [a + b for a, b in zip(totals, counters(child))]
    return totals


def weights():
    manifest = json.loads(instalar.achar_manifesto(menu.MODELO).read_text())
    layers = {item["mediaType"].split(".")[-1]: instalar.MODELOS / "blobs" /
              item["digest"].replace(":", "-") for item in manifest["layers"]}
    profile = (ROOT / "menu/Modelfile.codigo").read_text()
    if layers["system"].read_text() != profile.split('SYSTEM """')[1].split('"""')[0]:
        raise RuntimeError("Installed system prompt differs from the source")
    return layers["model"]


def direct(process, prompt):
    process.stdin.write((prompt + "\n").encode())
    process.stdin.flush()
    header = process.stdout.readline().split()
    if len(header) != 9:
        raise RuntimeError("Invalid response from the Metal prototype")
    inputs, tokens, seconds, size, reused, proposed, accepted, helper_proposed, helper_accepted = header
    data = process.stdout.read(int(size))
    if len(data) != int(size):
        raise RuntimeError("Incomplete response")
    return int(inputs), int(tokens), data, dict(reused=int(reused), proposed=int(proposed), accepted=int(accepted),
        helper_proposed=int(helper_proposed), helper_accepted=int(helper_accepted))


def baseline(prompt):
    result = menu.consultar([dict(role="user", content=prompt)], False,
                            dict(temperature=0, num_ctx=8192, num_predict=LIMIT, seed=1))
    return result["prompt_eval_count"], result["eval_count"], result["message"]["content"].encode(), {}


def measure(process, name):
    rows = []
    seen = set()
    for task in ["warmup"] + TASKS * 3 + EXTRA:
        prompt = PEDIDOS.get(task, "Count from 1 to 5.")
        before = counters(process.pid)
        start = time.perf_counter()
        inputs, tokens, data, metrics = direct(process, prompt) if name != "ollama" else baseline(prompt)
        elapsed = time.perf_counter() - start
        footprint, rss, energy = counters(process.pid)
        if task == "warmup":
            continue
        if tokens != LIMIT or not data.strip():
            raise RuntimeError(f"Invalid sample: {name} {task} {tokens}")
        row = dict(task=task, input_tokens=inputs, tokens=tokens, seconds=round(elapsed, 4),
                   tokens_s=round(tokens / elapsed, 2), footprint_mb=round(footprint / 1e6, 1),
                   rss_mb=round(rss / 1e6, 1), process_j=round((energy - before[2]) / 1e9, 3),
                   output_sha256=hashlib.sha256(data.strip()).hexdigest())
        row["scenario"] = "repeat" if task in seen else "first"
        seen.add(task)
        row.update(metrics)
        rows.append(row)
        print(name, row, file=sys.stderr, flush=True)

    def median(samples):
        return {key: round(statistics.median(row[key] for row in samples), 5)
                for key in ("seconds", "tokens_s", "footprint_mb", "rss_mb", "process_j")}

    return dict(samples=rows, original_six=median(rows[:6]),
                first=median([r for r in rows if r["scenario"] == "first"]),
                repeat=median([r for r in rows if r["scenario"] == "repeat"]))


def run(folder, name, args, env):
    log = folder / (name + ".log")
    with log.open("wb") as stream:
        process = subprocess.Popen(args, env=env, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE if name != "ollama" else stream, stderr=stream)
        try:
            if name == "ollama":
                for _ in range(100):
                    if process.poll() is not None:
                        raise RuntimeError("Server exited")
                    try:
                        urllib.request.urlopen(menu.OLLAMA + "/api/version", timeout=2).close()
                        break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise TimeoutError("Server unavailable")
            result = measure(process, name)
        except Exception:
            print(log.read_text(errors="replace")[-1200:], file=sys.stderr)
            raise
        finally:
            process.stdin.close()
            if name == "ollama" and process.poll() is None:
                process.terminate()
            process.wait(timeout=30)
    text = log.read_text(errors="replace")
    if "offloaded 33/33 layers to GPU" not in text or "MTL0" not in text:
        raise RuntimeError(f"Metal offload unverified for {name}")
    if name != "ollama":
        for line in text.splitlines():
            if "MTL0 compute buffer size =" in line:
                result["metal_compute_mib"] = float(line.split("=")[-1].split()[0])
                break
    result["metal_layers"] = 33
    if name == "assisted":
        if "offloaded 25/25 layers to GPU" not in text:
            raise RuntimeError("Draft Metal offload unverified")
        result["draft_metal_layers"] = 25
    return result


def main():
    model = weights()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        binary = folder / "matuta"
        subprocess.run(["bash", ROOT / "prototipo/build.sh", binary], check=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            host = f"127.0.0.1:{sock.getsockname()[1]}"
        menu.OLLAMA = "http://" + host
        env = dict(os.environ, OLLAMA_HOST=host, OLLAMA_KEEP_ALIVE="2m",
                   LLAMA_ARG_CACHE_RAM="512", LLAMA_ARG_SPEC_TYPE="ngram-simple")
        result = dict(weights=model.name, context=8192, temperature=0, think=False)
        result["ollama"] = run(folder, "ollama", [instalar.OLLAMA, "serve"], env)
        result["rust"] = run(folder, "rust", [binary, model, str(LIMIT), "--framed"], os.environ)
        result["matching_outputs"] = sum(
            a["output_sha256"] == b["output_sha256"]
            for a, b in zip(result["ollama"]["samples"], result["rust"]["samples"])
        )
        if len(sys.argv) > 1:
            draft = Path(sys.argv[1]).resolve(strict=True)
            with draft.open("rb") as stream:
                result["draft_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
            result["draft_weights"] = draft.name
            result["assisted"] = run(folder, "assisted", [binary, model, str(LIMIT), "--framed", "--draft", draft], os.environ)
            result["assisted_matches"] = sum(
                a["output_sha256"] == b["output_sha256"]
                for a, b in zip(result["ollama"]["samples"], result["assisted"]["samples"], strict=True)
            )
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
