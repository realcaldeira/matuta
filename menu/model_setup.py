"""Finds out what is missing to run the model, starts Ollama and downloads the weights through it."""
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import codigo as menu

SOURCE = "hf.co/unsloth/gemma-4-12b-it-GGUF:Q4_K_M"
WEIGHTS = "sha256:0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42"


def send(path, body=None, method="POST", timeout=30):
    request = urllib.request.Request(menu.OLLAMA + path, None if body is None else json.dumps(body).encode(),
                                     {"Content-Type": "application/json"}, method=method)
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout)


def exists(path, body=None, method="POST"):
    try:
        with send(path, body, method) as answer:
            return answer.read() or b"{}"
    except urllib.error.HTTPError as error:
        with error:
            if error.code == 404:
                return None
        raise


def launcher():
    """The command that starts Ollama on this system, or None when it is not installed."""
    if sys.platform == "darwin":
        places = [Path("/Applications/Ollama.app"), Path.home() / "Applications" / "Ollama.app"]
        found = next((place for place in places if place.is_dir()), None)
        if found:
            return ["/usr/bin/open", "-g", "-a", str(found)]
    if sys.platform == "win32":
        app = Path(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama app.exe")
        if app.is_file():
            return [str(app)]
    program = shutil.which("ollama") or next((p for p in ("/opt/homebrew/bin/ollama", "/usr/local/bin/ollama") if os.access(p, os.X_OK)), None)
    return [program, "serve"] if program else None


def answering():
    try:
        with send("/api/version", method="GET", timeout=3):
            return True
    except OSError:
        return False


def start(limit=25):
    if answering():
        return True
    command = launcher()
    if not command:
        return False
    detached = dict(creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if sys.platform == "win32" else dict(start_new_session=True)
    try:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached)
    except OSError:
        return False
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        if answering():
            return True
        time.sleep(0.4)
    return False


def need():
    """What the person still has to get: "ollama", "model" or nothing."""
    if not answering():
        return None if launcher() else "ollama"
    profile = exists("/api/show", dict(model=menu.MODELO))
    if profile is None:
        return "model"
    menu.RAW = bool(re.search(r"(?m)^RENDERER ", json.loads(profile).get("modelfile", "")))
    return None


def profile():
    text = Path(__file__).with_name("Modelfile.codigo").read_text(encoding="utf-8")
    parameters = {}
    for name, value in re.findall(r"(?m)^PARAMETER (\S+) (.+)$", text):
        if name == "stop":
            parameters.setdefault(name, []).append(value)
        else:
            parameters[name] = float(value) if "." in value else int(value)
    return dict(model=menu.MODELO, parser="gemma4", parameters=parameters, stream=False,
                system=re.search(r'SYSTEM """(.*?)"""', text, re.S)[1], template=re.search(r'TEMPLATE """(.*?)"""', text, re.S)[1])


def pull(emit, stopped):
    sizes, told = {}, 0.0
    with send("/api/pull", dict(model=SOURCE), timeout=300) as answer:
        for line in answer:
            if stopped():
                raise KeyboardInterrupt()
            event = json.loads(line)
            if event.get("error"):
                raise ValueError(menu.texto_seguro(str(event["error"])))
            if event.get("digest"):
                size, done = sizes.get(event["digest"], (0, 0))
                sizes[event["digest"]] = max(size, event.get("total", 0)), max(done, event.get("completed", 0))
                complete = event.get("completed") == event.get("total")
                if complete or time.monotonic() - told > 0.25:
                    told = time.monotonic()
                    emit(dict(type="progress", done=sum(done for _, done in sizes.values()), total=sum(size for size, _ in sizes.values())))
            if event.get("status") == "success":
                return
    raise ValueError("O download parou no meio. Tente de novo: ele continua de onde estava.")


def download(emit, stopped):
    """Gets the weights and creates the profile. Ollama checks the files and resumes a paused download."""
    pulled = False
    if not exists("/api/blobs/" + WEIGHTS, method="HEAD"):
        theirs = exists("/api/show", dict(model=SOURCE)) is not None
        pull(emit, stopped)
        pulled = not theirs
    same = exists("/api/blobs/" + WEIGHTS, method="HEAD")
    weights = {"files": {"gemma-4-12b-it-Q4_K_M.gguf": WEIGHTS}} if same else {"from": SOURCE}
    emit(dict(type="status", text="Preparando o modelo"))
    with send("/api/create", dict(profile(), **weights), timeout=300) as answer:
        result = json.loads(answer.read().splitlines()[-1])
    if result.get("error"):
        raise ValueError(menu.texto_seguro(str(result["error"])))
    if pulled:
        with contextlib.suppress(OSError):
            send("/api/delete", dict(model=SOURCE), "DELETE").close()
