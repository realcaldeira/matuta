import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROFILE = "matuta-gemma"
SOURCE = "hf.co/unsloth/gemma-4-12b-it-GGUF:Q4_K_M"
THOUGHT = "Cordel vem do Nordeste e é vendido em feiras."
THOUGHT_END = "<channel|>"
ANSWER = "Cordel é poesia popular impressa em folhetos."


class Fake(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0, models=(), renderer=True, delay=0.0, fail=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.models, self.renderer, self.delay, self.fail = set(models), renderer, delay, fail
        self.calls, self.weights = [], bool(self.models)
        self.url = f"http://127.0.0.1:{self.server_address[1]}"

    def start(self):
        threading.Thread(target=self.serve_forever, daemon=True).start()
        return self

    def did(self, path):
        return [body for name, body in self.calls if name == path]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, body, status=200):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def stream(self, lines):
        self.send_response(200)
        self.end_headers()
        for line in lines:
            self.wfile.write(json.dumps(line).encode() + b"\n")
            self.wfile.flush()
            time.sleep(self.server.delay)

    def do_HEAD(self):
        self.send_response(200 if self.server.weights else 404)
        self.end_headers()

    def do_GET(self):
        self.answer(dict(version="0.40.26"))

    def do_DELETE(self):
        self.do_POST()

    def do_POST(self):
        fake = self.server
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        fake.calls.append((self.path, body))
        name = body.get("model")
        try:
            if self.path == "/api/pull":
                if fake.fail:
                    return self.stream([dict(status="pulling manifest"), dict(error=fake.fail)])
                total = 7_121_861_440
                self.stream([dict(status="pulling manifest"),
                             *(dict(status="pulling 0a27", digest="sha256:0a27", total=total, completed=total * n // 20) for n in range(21)),
                             dict(status="pulling 91f0", digest="sha256:91f0", total=175_115_840, completed=175_115_840), dict(status="success")])
                fake.models.add(name)
                fake.weights = True
            elif self.path == "/api/create":
                fake.models.add(name)
                self.answer(dict(status="success"))
            elif name not in fake.models:
                self.answer(dict(error="model not found"), 404)
            elif self.path == "/api/show":
                self.answer(dict(modelfile="FROM x\n" + ("RENDERER gemma4\n" if fake.renderer else "") + "PARSER gemma4\n"))
            elif self.path == "/api/delete":
                fake.models.discard(name)
                self.answer({})
            elif self.path == "/api/generate" and "prompt" in body:
                words = [word + " " for word in ((THOUGHT + THOUGHT_END if "<|think|>" in body["prompt"] else "") + ANSWER).split(" ")]
                self.stream([*(dict(response=word) for word in words), dict(response="", done=True, done_reason="stop")])
            elif self.path == "/api/chat":
                self.stream([*(dict(message=dict(content=word + " ")) for word in ANSWER.split(" ")),
                             dict(message=dict(content=""), done=True, done_reason="stop")])
            else:
                self.answer(dict(response="", done=True))
        except OSError:
            fake.calls.append(("dropped", body))


if __name__ == "__main__":
    Fake(port=11434, delay=0.15).serve_forever()
