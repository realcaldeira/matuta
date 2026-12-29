"""The local door the Ghostab extension knocks on. Speaks the same protocol as Ghostab's own bridge, without Node.js."""
import base64
import json
import os
import select
import socket
import tempfile
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HOST, PORT = "127.0.0.1", 3939
EXTENSION = "chrome-extension://lbjkclgakgljpfekelbhigghaocpbhae"
POLL, RECENT = 20, 25
COMMAND_LIMIT, REPLY_LIMIT = 2 * 1024 * 1024, 25 * 1024 * 1024
IMAGES = (".png", ".jpg", ".jpeg", ".gif")


def time_for(command):
    """How long the extension may take, in seconds."""
    batch = command.get("action") == "batch"
    usual = 120 if batch else 60 if command.get("action") == "record-stop" else 25
    try:
        wanted = float(command.get("timeoutMs") or 0) / 1000
    except (TypeError, ValueError):
        wanted = 0
    return min(300 if batch else 60, max(2, wanted if wanted > 0 else usual))


def image_place(file):
    """Images only go to the temporary folder, wherever the links in the path lead."""
    if not isinstance(file, str) or not file.lower().endswith(IMAGES):
        return None
    place = Path(os.path.realpath(file))
    homes = [tempfile.gettempdir(), *([] if os.name == "nt" else ["/tmp"])]
    return place if any(Path(os.path.realpath(home)) in place.parents for home in homes) else None


def keep_image(answer, place):
    if not place or not isinstance(answer, dict) or not answer.get("imageBase64"):
        return answer
    try:
        data = base64.b64decode(answer["imageBase64"])
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_bytes(data)
    except (OSError, ValueError, TypeError) as error:
        return dict(error=f"failed-to-write-image: {error}")
    return {**{k: v for k, v in answer.items() if k not in ("imageBase64", "compactPng")}, "file": str(place), "bytes": len(data)}


class Bridge:
    def __init__(self, version=None):
        self.version, self.change = version, threading.Condition()
        self.queue, self.pending, self.polls, self.contact, self.next, self.open = deque(), {}, 0, 0.0, int(time.time() * 1000), True
        self.server = Server((HOST, PORT), type("BridgeHandler", (Handler,), dict(bridge=self)))
        threading.Thread(target=self.server.serve_forever, args=(0.1,), daemon=True).start()

    def close(self):
        with self.change:
            if not self.open:
                return
            self.open = False
            self.change.notify_all()
        self.server.shutdown()
        self.server.server_close()

    def connected(self):
        return self.polls > 0 or time.monotonic() - self.contact < RECENT and self.contact > 0

    def places(self, command):
        """Where the images of a command and of its steps go, or why it is refused."""
        steps = command["steps"] if command.get("action") == "batch" and isinstance(command.get("steps"), list) else []
        found = []
        for number, step in enumerate([command, *steps]):
            where = dict(step=number) if number else {}
            if not isinstance(step, dict) or not isinstance(step.get("action"), str) or not step["action"]:
                return None, dict(error="invalid-step" if number else "action-required", **where)
            if step["action"] == "upload":
                return None, dict(error="upload-file-invalid-or-not-allowed", hint="feche o Matuta e rode: node cli.cjs start", **where)
            place = image_place(step["file"]) if step["action"] in ("screenshot", "record-stop") and step.get("file") else None
            if step["action"] in ("screenshot", "record-stop") and step.get("file") and not place:
                return None, dict(error="image-path-not-allowed", **where)
            found.append(place)
        return found, None

    def send(self, command, gone=lambda: False):
        places, refusal = self.places(command)
        if refusal:
            return 400, refusal
        deadline = time.monotonic() + time_for(command)
        with self.change:
            number, self.next = self.next, self.next + 1
            self.pending[number] = None
            self.queue.append((number, command, deadline))
            self.change.notify_all()
            while self.open and self.pending[number] is None and time.monotonic() < deadline and not gone():
                self.change.wait(min(0.5, max(0.01, deadline - time.monotonic())))
            answer = self.pending.pop(number)
            self.queue = deque(item for item in self.queue if item[0] != number)
            connected = self.connected()
        if answer is None:
            return 504, dict(error="timed-out" if connected else "extension-disconnected")
        answer = keep_image(answer[0], places[0])
        if isinstance(answer, dict) and isinstance(answer.get("results"), list):
            answer["results"] = [keep_image(item, place) for item, place in zip(answer["results"], [*places[1:], *[None] * len(answer["results"])])]
        return 200, answer or dict(error="no-response")

    def take(self, until, gone):
        """The next command for the extension, or None when there is nothing to do until then."""
        with self.change:
            while self.open and time.monotonic() < until and not gone():
                if self.queue:
                    number, command, deadline = self.queue.popleft()
                    return dict(id=number, command=command, limitMs=max(0, int((deadline - time.monotonic()) * 1000)))
                self.change.wait(min(0.5, max(0.01, until - time.monotonic())))

    def answer(self, number, response):
        with self.change:
            self.contact = time.monotonic()
            if number in self.pending:
                self.pending[number] = (response,)
                self.change.notify_all()


class Server(ThreadingHTTPServer):
    daemon_threads, allow_reuse_address = True, os.name != "nt"


class Handler(BaseHTTPRequestHandler):
    bridge = None
    timeout = 60

    def log_message(self, *args):
        pass

    def gone(self):
        """Whether the other side hung up."""
        try:
            return bool(select.select([self.connection], [], [], 0)[0]) and not self.connection.recv(1, socket.MSG_PEEK)
        except (OSError, ValueError):
            return True

    def reply(self, status, body=None):
        data = b"" if body is None else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.allow_extension()
        self.end_headers()
        self.wfile.write(data)

    def allow_extension(self):
        if self.headers.get("Origin") == EXTENSION:
            for name, value in (("Origin", EXTENSION), ("Methods", "GET, POST, OPTIONS"), ("Headers", "content-type"), ("Private-Network", "true")):
                self.send_header("Access-Control-Allow-" + name, value)

    def body(self, limit):
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not 0 <= size <= limit:
            self.close_connection = True
            self.reply(413, dict(error="body-too-large", maxBytes=limit))
            return None
        try:
            body = json.loads(self.rfile.read(size))
        except ValueError:
            body = None
        if not isinstance(body, dict):
            self.reply(400, dict(error="action-required"))
            return None
        return body

    def handle_request(self):
        path, origin = urlsplit(self.path).path, self.headers.get("Origin")
        typed = (self.headers.get("Content-Type") or "").startswith("application/json")
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.reply(403)
        if path in ("/poll", "/reply", "/pending"):
            if origin != EXTENSION:
                return self.reply(403)
            if self.command == "OPTIONS":
                return self.reply(204)
            if self.command != "POST":
                return self.reply(405)
            return dict([("/poll", self.poll), ("/reply", self.take_reply), ("/pending", self.still_pending)])[path]()
        if path == "/status" and self.command == "GET":
            return self.reply(200, dict(connected=self.bridge.connected(), version=self.bridge.version, pid=os.getpid(), app="Matuta"))
        if path not in ("/command", "/shutdown"):
            return self.reply(404)
        if self.command != "POST" or origin or not typed:
            return self.reply(403)
        if path == "/shutdown":
            self.reply(200, dict(ok=True, stopped=True))
            return threading.Thread(target=self.bridge.close, daemon=True).start()
        command = self.body(COMMAND_LIMIT)
        if command is not None:
            self.reply(*self.bridge.send(command, self.gone))

    def do_GET(self):
        try:
            self.handle_request()
        except OSError:
            self.close_connection = True

    do_POST = do_OPTIONS = do_GET

    def poll(self):
        options = parse_qs(urlsplit(self.path).query)
        stream = options.get("stream") == ["1"]
        try:
            wait = min(POLL, float(options.get("wait", ["0"])[0]) / 1000) or POLL
        except ValueError:
            wait = POLL
        until = time.monotonic() + max(0, wait)
        with self.bridge.change:
            self.bridge.polls += 1
        try:
            if stream:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.allow_extension()
                self.end_headers()
            while True:
                item = self.bridge.take(until, self.gone)
                if not stream:
                    return self.reply(200, item or dict(noop=True))
                if not item:
                    return None
                self.wfile.write(json.dumps(item).encode() + b"\n")
                self.wfile.flush()
                if item["command"]["action"] == "reload":
                    return None
        finally:
            with self.bridge.change:
                self.bridge.polls -= 1
                self.bridge.contact = time.monotonic()

    def take_reply(self):
        body = self.body(REPLY_LIMIT)
        if body is not None:
            self.bridge.answer(body.get("id"), body.get("response"))
            self.reply(200, dict(ok=True))

    def still_pending(self):
        number = parse_qs(urlsplit(self.path).query).get("id", [""])[0]
        self.reply(200, dict(pending=number.isdigit() and int(number) in self.bridge.pending))
