"""Checks a packaged server from start to end: python check_server.py path/to/matuta-server"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from fake_ollama import ANSWER, PROFILE, Fake


def main():
    fake = Fake(port=11434).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        environment = {**os.environ, "HOME": home, "LOCALAPPDATA": home, "XDG_DATA_HOME": home}
        server = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=environment)
        link = json.loads(server.stdout.readline())["url"]
        origin = link.split("/?")[0]
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor())

        def ask(path, body=None):
            request = urllib.request.Request(origin + path, None if body is None else json.dumps(body).encode(),
                                             {"Content-Type": "application/json", "Origin": origin})
            try:
                with opener.open(request, timeout=30) as answer:
                    return answer.status, [json.loads(line) for line in answer.read().splitlines()]
            except urllib.error.HTTPError as error:
                return error.code, [json.loads(error.read())]

        page = opener.open(link, timeout=10).read().decode()
        assert "Ligar o modelo" in page
        assert opener.open(origin + "/fonts/lilita-one.woff2", timeout=10).read(4) == b"wOF2"
        state = ask("/api/state")[1][0]
        assert (state["on"], state["need"], Path(state["ghostab"]).name) == (False, "model", "ghostab"), state
        assert ask("/api/chat", dict(text="oi"))[0] == 409
        assert ask("/api/setup", {})[1][-1]["type"] == "done"
        assert fake.models == {PROFILE}
        assert ask("/api/power", dict(on=True)) == (200, [dict(on=True)])
        status, events = ask("/api/chat", dict(text="O que é cordel?"))
        said = "".join(event["text"] for event in events if event["type"] == "content")
        assert status == 200 and said.strip() == ANSWER, events
        sys.stdout.write(f"estado: {state['system']}, resposta: {said}\n")
        data = next(Path(home).rglob("conversas"))
        assert len(list(data.glob("*.json"))) == 1
        assert (data.parent / "ghostab" / "manifest.json").is_file()
        server.stdin.close()
        assert server.wait(timeout=20) == 0
        server.stdout.close()
    assert fake.did("/api/generate")[-1].get("keep_alive") == 0
    print("servidor empacotado: ok")


if __name__ == "__main__":
    main()
