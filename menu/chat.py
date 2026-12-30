"""The chat inside Matuta.app. Prints its link and lives until the app closes its input."""
import contextlib
import hmac
import http.client
import io
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chat_tools as tools  # noqa: E402
import codigo as menu  # noqa: E402
import model_setup as setup  # noqa: E402

WEB = Path(__file__).resolve().parent / "web"
BUNDLED_GHOSTAB = Path(sys.executable).resolve().parents[1] / "ghostab"
SYSTEM = dict(darwin="mac", win32="windows").get(sys.platform, "linux")
PAGES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript"), "/folder.js": ("folder.js", "text/javascript"),
         **{f"/fonts/{name}": (f"fonts/{name}", "font/woff2") for name in ("lilita-one.woff2", "nunito.woff2")}}
SETTINGS = ("foco", "estilo", "idioma", "temperatura", "limite", "contexto", "memoria", "motor")
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; "
          "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
FILES_LIMIT = 14000
WEEK = 7 * 24 * 3600
LOCKED = {"ghostab", "chat", "browse", "mac", "prefs", "permissions", "effort", "reasoning", "rasante", "conversations"}
BODY_LIMIT = 300_000
EFFORTS = dict(baixo=dict(name="Baixo", note="Responde direto. O mais rápido.", think="não", steps=15),
               medio=dict(name="Médio", note="Raciocina só quando há conta ou dedução.", think="auto", steps=20),
               alto=dict(name="Alto", note="Raciocina antes de toda resposta e pode escrever mais.", think="sim", steps=30),
               maximo=dict(name="Máximo", note="Raciocina, responde, confere e corrige a própria resposta. O mais demorado.", think="sim", steps=40))
REVIEW = ("Confira a sua última resposta contra o pedido: fatos, contas, código, casos de borda e se o formato foi seguido. "
          "Se o pedido não pediu código, a resposta deve ser direta em texto, sem programa. "
          "Você roda offline: remova qualquer data, fato ou citação inventada. "
          "Se ela estiver certa e completa, responda só CERTO. Se não, escreva a resposta inteira já corrigida, sem falar da conferência.")
FAILURES = (OSError, ValueError, subprocess.TimeoutExpired, http.client.HTTPException, tools.ToolError)


class Stopped(KeyboardInterrupt):
    pass


class Refused(Exception):
    def __init__(self, status, message, **extra):
        super().__init__(message)
        self.status, self.body = status, dict(error=message, **extra)


def trim(history, room):
    kept, size = [], 0
    for message in reversed(history):
        size += len(message["content"])
        if size > room:
            break
        kept.insert(0, message)
    while kept and kept[0]["role"] != "user":
        kept.pop(0)
    return kept


def engine_running():
    process = menu.MOTOR.processo
    return process is not None and process.poll() is None


def engine_ready():
    try:
        return menu.BINARIO.is_file() and bool(menu.ler_perfil())
    except menu.MotorFalhou:
        return False


def review(messages, content, options, hear, emit):
    """A second look at the answer. Returns the corrected one, or None to keep the first."""
    asked = [*messages, dict(role="assistant", content=content), dict(role="user", content=REVIEW)]
    room = options["num_ctx"] - sum(len(m["content"]) for m in asked) // 3
    if room < max(700, len(content) // 3 * 2):
        return None
    emit(dict(type="status", text="Conferindo a resposta"))
    hear("thinking", "\n\nConferindo a resposta\n\n")
    try:
        again = menu.consultar(asked, True, dict(options, num_predict=min(room, options["num_predict"])), ao_vivo=hear)
    except FAILURES:
        return None
    better = menu.texto_seguro(again["message"]["content"]).strip()
    if again.get("done_reason") == "length" or re.fullmatch(r"\W*(?:certo)?\W*", better, re.I):
        return None
    return better


def answer(history, request, prefs, emit, stopped, effort="baixo"):
    command = menu.rollout_command(request)
    if command:
        emit(dict(type="content", text=command))
        return dict(content=command, thinking="", cut=False, stopped=False, asked=request)
    prefs = menu.select_engine(prefs)
    more = effort in ("alto", "maximo") and len(request) // 3 + 4096 + 600 <= prefs["contexto"]
    prefs = dict(prefs, pensar=EFFORTS[effort]["think"], limite=max(prefs["limite"], 4096) if more else prefs["limite"])
    asked = menu.acrescentar(request, "\nSó código sem Markdown.") if prefs["estilo"] == "só código" else request
    thinking = menu.wants_reasoning(prefs, asked)
    options = menu.generation_options(prefs, asked, thinking)
    guide, note = menu.follow_up(prefs, request, history)
    asked, request_read = menu.acrescentar(asked, note), menu.acrescentar(request, note)
    room = (options["num_ctx"] - options["num_predict"]) * 3 - len(asked) - sum(len(m["content"]) for m in guide)
    kept = trim(history, room)
    if len(kept) < len(history):
        emit(dict(type="trimmed"))
    messages = [*guide, *kept, dict(role="user", content=asked)]
    text = dict(thinking="", content="")

    def piece(kind, part):
        if stopped():
            raise Stopped()
        if kind == "thinking" and not thinking:
            return
        part = menu.texto_seguro(part)
        if kind == "thinking" and not text[kind] and part and (part[0].isspace() or part[0].islower()):
            part = "Para responder," + part
        text[kind] += part
        emit(dict(type=kind, text=part))

    def quiet(kind, part):
        if stopped():
            raise Stopped()

    def hear(kind, part):
        (piece if kind == "thinking" else quiet)(kind, part)

    try:
        result = menu.consultar(messages, thinking, options, ao_vivo=piece)
        cut = result.get("done_reason") == "length"
        if effort == "maximo" and not cut and text["content"].strip():
            better = review(messages, text["content"], options, hear, emit)
            if better:
                text["content"] = better
                emit(dict(type="replace", text=better))
        if menu.needs_check(prefs, request) and not cut and text["content"].strip():
            emit(dict(type="status", text="Conferindo o código"))

            def retry(diagnostic):
                again = menu.consultar([*messages, dict(role="assistant", content=text["content"]), dict(role="user", content=diagnostic)],
                                       thinking, dict(options, temperature=0.2), ao_vivo=quiet)
                return menu.texto_seguro(again["message"]["content"]), again.get("done_reason") == "length"
            checked = menu.verify_answer(text["content"], menu.expertise(prefs, request), prefs["estilo"] == "só código", retry, request)
            if checked != text["content"]:
                text["content"] = checked
                emit(dict(type="replace", text=checked))
    except Stopped:
        return dict(text, cut=False, stopped=True, asked=request_read)
    return dict(text, cut=cut, stopped=False, asked=request_read)


class Run:
    def __init__(self):
        self.id, self.stop, self.choices, self.waiting = secrets.token_hex(6), threading.Event(), queue.Queue(), None


class App:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.talks = self.folder / "conversas"
        self.talks.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.shots = Path(tempfile.mkdtemp(prefix="matuta-", dir="/tmp" if os.name == "posix" else None))
        self.key = secrets.token_urlsafe(32)
        self.generation, self.run, self.port = threading.Lock(), None, None
        self.power = self.closed = False
        found = self.load_tools()
        self.ghostab = tools.Ghostab(found["ghostab"], self.shots) if "ghostab" in found else None
        self.rasante = tools.Rasante(found["rasante"]) if "rasante" in found else None
        with contextlib.redirect_stdout(io.StringIO()):
            self.prefs = menu.carregar()

    def load_tools(self):
        saved = {}
        with contextlib.suppress(OSError, ValueError):
            saved = json.loads((self.folder / "tools.json").read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            saved = {}
        extra = ["/opt/homebrew/bin", "/usr/local/bin"] if SYSTEM == "mac" else []
        os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", os.defpath), *extra])
        places = dict(ghostab=[saved.get("ghostab"), self.unpack_ghostab()])
        if SYSTEM == "mac":
            places["rasante"] = [saved.get("rasante"), "/Applications/Rasante.app"]
        marks = dict(ghostab="cli.cjs", rasante="Contents/MacOS/Rasante")
        found = {name: next((str(p) for p in options if p and Path(p, marks[name]).is_file()), None) for name, options in places.items()}
        return {name: place for name, place in found.items() if place}

    @property
    def linked(self):
        """Remembers that the extension is already in Chrome."""
        return (self.folder / "chrome-conectado").is_file()

    def link(self, on):
        file = self.folder / "chrome-conectado"
        with contextlib.suppress(OSError):
            file.touch() if on else file.unlink(missing_ok=True)

    def allowed(self):
        """What the person chose to stop confirming. Anything unreadable allows nothing."""
        try:
            saved = json.loads((self.folder / "permissoes.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return frozenset()
        valid = isinstance(saved, list) and all(isinstance(name, str) and name in tools.PERMISSIONS for name in saved)
        return frozenset(saved) if valid else frozenset()

    def allow(self, name, on):
        names = set(tools.PERMISSIONS) if name == "all" else {name}
        chosen = self.allowed() | names if on else self.allowed() - names
        self.write(self.folder / "permissoes.json", json.dumps(sorted(chosen)))

    def effort(self):
        try:
            saved = (self.folder / "esforco").read_text(encoding="utf-8")
        except (OSError, ValueError):
            saved = ""
        return saved if saved in EFFORTS else dict(sim="alto", auto="medio").get(self.prefs["pensar"], "baixo")

    def reasoning(self):
        return (self.folder / "raciocinio").is_file()

    def permissions(self):
        chosen = self.allowed()
        return [dict(id=name, name=title, note=note, on=name in chosen) for name, (title, note) in tools.PERMISSIONS.items()
                if name != "cloud" or SYSTEM == "mac"]

    def look_at_chrome(self):
        on, problem = self.ghostab.look() if self.ghostab else (False, None)
        if on and not self.linked:
            self.link(True)
        return dict(ghostab=on, linked=self.linked, problem=problem)

    def unpack_ghostab(self):
        """Chrome needs the extension in a folder that does not move when the app is updated."""
        target = self.folder / "ghostab"
        if (BUNDLED_GHOSTAB / "manifest.json").is_file():
            with contextlib.suppress(OSError):
                shutil.copytree(BUNDLED_GHOSTAB, target, dirs_exist_ok=True)
        return target

    @staticmethod
    def write(file, text):
        with tempfile.NamedTemporaryFile("w", dir=file.parent, encoding="utf-8", delete=False) as draft:
            draft.write(text)
        os.replace(draft.name, file)

    def close(self):
        if self.run:
            self.run.stop.set()
        self.closed = True
        self.unload()
        if self.ghostab:
            self.ghostab.close()
        shutil.rmtree(self.shots, ignore_errors=True)

    def is_on(self):
        return self.power and (not menu.MOTOR.ligado or bool(menu.MOTOR.falha) or engine_running())

    @contextlib.contextmanager
    def alone(self):
        if not self.generation.acquire(blocking=False):
            raise Refused(409, "O Matuta está ocupado. Espere ou pare a resposta atual.")
        try:
            yield
        finally:
            self.generation.release()

    def load_model(self):
        self.power = False
        self.open_model()
        self.power = True

    def open_model(self):
        prefs = menu.select_engine(self.prefs)
        if not (menu.MOTOR.ligado and engine_running()):
            menu.MOTOR.fechar()
            menu.MOTOR.falha = None
            try:
                if not menu.MOTOR.ligado:
                    raise menu.MotorFalhou("o motor escolhido é o Ollama")
                menu.MOTOR.abrir()
            except menu.MotorFalhou:
                menu.MOTOR.fechar()
                if self.closed:
                    raise Refused(409, "O Matuta está fechando.") from None
                setup.start()
                missing = setup.need()
                if missing:
                    raise Refused(409, "Falta preparar este computador.", need=missing) from None
                try:
                    menu.hold_ollama(-1, 300, num_ctx=prefs["contexto"])
                except FAILURES as error:
                    raise Refused(502, "O modelo não ligou. Abra o Ollama e tente de novo. " + menu.motivo(error)) from None

    def unload(self):
        in_ollama = self.power and not engine_running()
        self.power = False
        menu.MOTOR.fechar()
        if in_ollama:
            menu.liberar_ollama()

    def start_run(self):
        self.run = Run()
        return self.run

    def file(self, conversation):
        if not re.fullmatch(r"[0-9a-f]{16}", str(conversation)):
            raise Refused(404, "Conversa não encontrada.")
        return self.talks / f"{conversation}.json"

    def load(self, conversation):
        try:
            return json.loads(self.file(conversation).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise Refused(404, "Conversa não encontrada.") from None

    def listing(self):
        talks = []
        for file in self.talks.glob("*.json"):
            with contextlib.suppress(OSError, ValueError, KeyError):
                talk = json.loads(file.read_text(encoding="utf-8"))
                talks.append(dict(id=talk["id"], title=talk["title"], updated=talk["updated"]))
        return sorted(talks, key=lambda t: -t["updated"])

    def open_talk(self, conversation, text):
        if conversation:
            return self.load(conversation)
        title = " ".join(text.split())
        return dict(id=secrets.token_hex(8), title=title[:60] + ("…" if len(title) > 60 else ""), created=time.time(), tab=None, messages=[])

    def save(self, talk, *messages):
        talk["messages"].extend(messages)
        talk["updated"] = time.time()
        self.write(self.file(talk["id"]), json.dumps(talk, ensure_ascii=False, indent=1))

    def ask_step(self, run):
        def ask(messages, attempt=0):
            prefs = menu.select_engine(self.prefs)

            def quiet(kind, part):
                if run.stop.is_set():
                    raise Stopped()
            temperature = 0.1 if attempt == 0 else min(0.6, 0.1 + 0.3 * attempt)
            result = menu.consultar(messages, False, dict(temperature=temperature, num_ctx=max(8192, prefs["contexto"]), num_predict=500, seed=42 + attempt),
                                    ao_vivo=quiet, formato=tools.STEP_FORMAT)
            try:
                step = json.loads(result["message"]["content"])
                return step if isinstance(step, dict) else {}
            except ValueError:
                return {}
        return ask


class Handler(BaseHTTPRequestHandler):
    app = None
    server_version, sys_version = "Matuta", ""

    def log_message(self, *args):
        pass

    def reply(self, status, body, kind="application/json", **headers):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.head(kind if kind.startswith(("image/", "font/")) else kind + "; charset=utf-8", **headers)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def head(self, kind, **headers):
        for name, value in dict({"Content-Type": kind, "Content-Security-Policy": POLICY, "X-Content-Type-Options": "nosniff",
                                 "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}, **headers).items():
            self.send_header(name.replace("_", "-"), value)

    def cookie(self):
        found = re.search(r"(?:^|;\s*)matuta=([\w-]+)", self.headers.get("Cookie", ""))
        return found[1] if found else ""

    def allowed(self, key):
        return hmac.compare_digest(key.encode(), self.app.key.encode())

    def guard(self):
        homes = {f"127.0.0.1:{self.app.port}", f"localhost:{self.app.port}"}
        if self.headers.get("Host") not in homes:
            raise Refused(403, "Endereço não permitido.")
        if self.command != "GET":
            if self.headers.get("Origin") != "http://" + self.headers["Host"]:
                raise Refused(403, "Pedido de outra página.")
            if self.command == "POST" and not self.headers.get("Content-Type", "").startswith("application/json"):
                raise Refused(403, "Formato não permitido.")

    def handle_request(self):
        try:
            self.guard()
            parts = urlsplit(self.path)
            if self.command == "GET" and parts.path == "/" and parts.query:
                if self.allowed(parse_qs(parts.query).get("key", [""])[0]):
                    return self.reply(303, b"", "text/plain", Location="/",
                                      Set_Cookie=f"matuta={self.app.key}; Path=/; HttpOnly; SameSite=Strict")
            if not self.allowed(self.cookie()):
                raise Refused(403, "Abra o chat pelo app Matuta.")
            self.route(parts.path)
        except Refused as error:
            self.reply(error.status, error.body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    do_GET = do_POST = do_DELETE = handle_request

    def route(self, path):
        name, _, item = path.removeprefix("/api/").partition("/")
        if path.startswith("/api/") and name in LOCKED and not self.app.is_on():
            raise Refused(409, "O modelo está desligado. Ligue para continuar.", need="power")
        if self.command == "GET":
            if path in PAGES:
                file, kind = PAGES[path]
                return self.reply(200, (WEB / file).read_bytes(), kind)
            if path == "/api/state":
                return self.reply(200, self.state())
            if path == "/api/tools":
                return self.reply(200, dict(self.app.look_at_chrome(), apps=tools.running_apps() if self.app.rasante else []))
            if path.startswith("/api/conversations/"):
                return self.reply(200, self.app.load(item))
            if path.startswith("/api/shots/") and re.fullmatch(r"\d+\.jpg", item) and (self.app.shots / item).is_file():
                return self.reply(200, (self.app.shots / item).read_bytes(), "image/jpeg")
        elif self.command == "DELETE" and path.startswith("/api/conversations/"):
            file = self.app.file(item)
            if not file.is_file():
                raise Refused(404, "Conversa não encontrada.")
            file.unlink()
            return self.reply(200, dict(ok=True))
        elif self.command == "POST" and not item:
            action = dict(setup=self.prepare, ghostab=self.link_chrome, chat=self.chat, browse=self.browse, mac=self.mac, prefs=self.prefs, decision=self.decision, stop=self.stop, power=self.power,
                          effort=self.effort, reasoning=self.reasoning, permissions=self.permissions, rasante=self.open_rasante).get(name)
            if action and path.startswith("/api/"):
                return action(self.body())
        raise Refused(404, "Não encontrado.")

    def body(self):
        try:
            size = int(self.headers.get("Content-Length", ""))
            if not 0 < size <= BODY_LIMIT:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
        except ValueError:
            raise Refused(400, "Pedido inválido ou grande demais.") from None
        if not isinstance(body, dict):
            raise Refused(400, "Pedido inválido.")
        return body

    def state(self):
        on = self.app.is_on()
        return dict(on=on, need=None if on or engine_ready() else setup.need(), system=SYSTEM, engine=menu.BINARIO.is_file(), prefs={k: self.app.prefs[k] for k in SETTINGS}, names={k: menu.NOMES[k] for k in SETTINGS},
                    choices={k: menu.ESCOLHAS.get(k, ["auto", 0, 0.2, 0.6, 1]) for k in SETTINGS},
                    conversations=self.app.listing(), ghostab=str(self.app.ghostab.cli.parent) if self.app.ghostab else None, linked=self.app.linked,
                    rasante=bool(self.app.rasante), permissions=self.app.permissions(),
                    effort=self.app.effort(), reasoning=self.app.reasoning(), efforts=[dict(id=k, name=v["name"], note=v["note"]) for k, v in EFFORTS.items()])

    def prefs(self, body):
        name = body.get("name")
        if name not in SETTINGS:
            raise Refused(400, "Opção desconhecida.")
        try:
            value = menu.validar(name, body.get("value"))
        except ValueError as error:
            raise Refused(400, str(error)) from None
        reload = value != self.app.prefs[name] and name in ("memoria", "motor")
        with self.app.alone() if reload else contextlib.nullcontext():
            self.app.prefs = dict(self.app.prefs, **{name: value})
            with contextlib.redirect_stdout(io.StringIO()):
                menu.gravar(self.app.prefs)
            if reload:
                self.app.unload()
                self.app.load_model()
        self.reply(200, dict(prefs={k: self.app.prefs[k] for k in SETTINGS}))

    def effort(self, body):
        value = body.get("value")
        if not isinstance(value, str) or value not in EFFORTS:
            raise Refused(400, "Esforço desconhecido.")
        self.app.write(self.app.folder / "esforco", value)
        self.reply(200, dict(effort=value))

    def reasoning(self, body):
        on, file = body.get("on"), self.app.folder / "raciocinio"
        if not isinstance(on, bool):
            raise Refused(400, "Escolha mostrar ou esconder.")
        if on:
            self.app.write(file, "")
        else:
            file.unlink(missing_ok=True)
        self.reply(200, dict(reasoning=on))

    def permissions(self, body):
        name, on = body.get("name"), body.get("on")
        if not isinstance(name, str) or name != "all" and name not in tools.PERMISSIONS or not isinstance(on, bool):
            raise Refused(400, "Permissão desconhecida.")
        self.app.allow(name, on)
        self.reply(200, dict(permissions=self.app.permissions()))

    def open_rasante(self, body):
        if not self.app.rasante:
            raise Refused(404, "O Rasante não foi encontrado neste Mac.")
        self.reply(200, dict(ok=tools.launch(["/usr/bin/open", str(self.app.rasante.app)])))

    def power(self, body):
        if not isinstance(body.get("on"), bool):
            raise Refused(400, "Pedido inválido.")
        with self.app.alone():
            if body["on"]:
                self.app.load_model()
            else:
                self.app.unload()
        self.reply(200, dict(on=self.app.is_on()))

    def stop(self, body):
        run = self.app.run
        if run and body.get("run") == run.id:
            run.stop.set()
        self.reply(200, dict(ok=True))

    def decision(self, body):
        run = self.app.run
        if not run or body.get("run") != run.id or run.waiting is None or body.get("step") != run.waiting or body.get("choice") not in ("yes", "all", "no"):
            raise Refused(409, "Este passo não espera mais resposta.")
        run.waiting = None
        run.choices.put(body["choice"])
        self.reply(200, dict(ok=True))

    def question(self, body):
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            raise Refused(400, "Escreva uma mensagem.")
        text = menu.texto_seguro(text.strip())
        files = body.get("files") or []
        if not isinstance(files, list) or not all(isinstance(f, dict) and isinstance(f.get("name"), str) and isinstance(f.get("text"), str) for f in files):
            raise Refused(400, "Arquivo inválido.")
        parts = [f"{menu.texto_seguro(f['name'])}\n{menu.texto_seguro(f['text'])}" for f in files]
        content = text + (menu.AVISO_DOS_ANEXOS + "\n\n".join(parts) if parts else "")
        if len(content.encode()) > (30000 if self.app.prefs["contexto"] == 16384 else FILES_LIMIT):
            raise Refused(400, "Texto grande demais. Envie menos arquivos ou aumente o contexto nos ajustes.")
        return text, content, [f["name"] for f in files]

    def prepare(self, body):
        with self.streaming() as (run, emit):
            setup.download(emit, lambda: run.stop.is_set() or self.app.closed)
            emit(dict(type="done"))

    @contextlib.contextmanager
    def streaming(self, talk=None):
        if not self.app.generation.acquire(blocking=False):
            raise Refused(409, "O Matuta ainda está respondendo. Espere ou pare a resposta atual.")
        try:
            run = self.app.start_run()
            self.send_response(200)
            self.head("application/x-ndjson; charset=utf-8")
            self.end_headers()

            def emit(event):
                try:
                    self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
                    self.wfile.flush()
                except OSError:
                    run.stop.set()
            emit(dict(type="start", run=run.id, **(dict(conversation=talk["id"], title=talk["title"]) if talk else {})))
            try:
                yield run, emit
            except KeyboardInterrupt:
                emit(dict(type="done", stopped=True))
            except FAILURES as error:
                text = str(error) if isinstance(error, tools.ToolError) else menu.motivo(error)
                emit(dict(type="error", text=text))
            except Exception as error:
                emit(dict(type="error", text=f"Algo deu errado aqui dentro ({type(error).__name__}). Tente de novo."))
        finally:
            self.app.run = None
            self.app.generation.release()

    def chat(self, body):
        text, content, files = self.question(body)
        talk = self.app.open_talk(body.get("conversation"), text)
        history = [dict(role=m["role"], content=m["content"]) for m in talk["messages"]]
        with self.streaming(talk) as (run, emit):
            result = answer(history, content, self.app.prefs, emit, run.stop.is_set, self.app.effort())
            if result["content"].strip():
                self.app.save(talk, dict(role="user", mode="chat", content=result["asked"], text=text, files=files),
                              dict(role="assistant", mode="chat", content=result["content"], thinking=result["thinking"], cut=result["cut"]))
            elif not result["stopped"]:
                raise ValueError("A resposta veio vazia. Escolha um esforço menor ou aumente o limite nos ajustes.")
            emit(dict(type="done", cut=result["cut"], stopped=result["stopped"]))

    def link_chrome(self, body):
        if not self.app.ghostab:
            raise Refused(400, "O Ghostab não foi encontrado. Instale o Matuta de novo.")
        order = body.get("do")
        if order == "start":
            try:
                self.app.ghostab.begin()
            except tools.ToolError as error:
                raise Refused(502, str(error)) from None
            return self.reply(200, dict(ok=True))
        if order == "stop":
            self.app.ghostab.close()
            return self.reply(200, dict(ok=True))
        if order == "chrome":
            return self.reply(200, dict(ok=tools.open_chrome(SYSTEM)))
        if order == "folder":
            return self.reply(200, dict(ok=tools.show_folder(SYSTEM, self.app.ghostab.cli.parent)))
        if order == "tab":
            return self.show_tab(body.get("tab"))
        raise Refused(400, "Pedido inválido.")

    def show_tab(self, tab):
        if type(tab) is not int or tab <= 0:
            raise Refused(400, "Esta conversa ainda não abriu nenhuma aba.")
        try:
            self.app.ghostab.ready()
            self.app.ghostab.front(tab)
        except tools.ToolError as error:
            if "no-tab" in str(error):
                raise Refused(404, "Essa aba já foi fechada no Chrome. No próximo pedido, o Matuta abre outra.") from None
            raise Refused(502, str(error)) from None
        tools.show_chrome(SYSTEM)
        self.reply(200, dict(ok=True))

    def browse(self, body):
        text, _, _ = self.question(dict(body, files=[]))
        if not self.app.ghostab:
            raise Refused(400, "O Ghostab não foi encontrado. Instale o Matuta de novo.")
        talk = self.app.open_talk(body.get("conversation"), text)
        with self.streaming(talk) as (run, emit):
            steps = {}

            def record(event):
                if event["type"] == "step":
                    steps.setdefault(event["number"], {}).update({k: event[k] for k in ("title", "status", "free") if k in event})
                emit(event)

            def decide(number):
                run.waiting = number
                while True:
                    if run.stop.is_set():
                        raise Stopped()
                    try:
                        return run.choices.get(timeout=1)
                    except queue.Empty:
                        emit(dict(type="ping"))
            emit(dict(type="status", text="Conectando ao Chrome"))
            try:
                self.app.ghostab.ready()
            except tools.ToolError:
                self.app.link(False)
                raise
            self.app.link(True)
            emit(dict(type="status", text="Olhando a página"))
            recent = [dict(role=m["role"], content=m["content"]) for m in talk["messages"]]
            result, talk["tab"] = tools.browse(text, recent, talk.get("tab"), self.app.ghostab, self.app.ask_step(run), record, decide, self.app.allowed,
                                               EFFORTS[self.app.effort()]["steps"])
            result = menu.texto_seguro(result)
            emit(dict(type="content", text=result))
            self.app.save(talk, dict(role="user", mode="browser", content=text, text=text, files=[]),
                          dict(role="assistant", mode="browser", content=result, steps=list(steps.values())))
            emit(dict(type="done"))

    def mac(self, body):
        text, _, _ = self.question(dict(body, files=[]))
        if not self.app.rasante:
            raise Refused(400, "O Rasante não foi encontrado. Ele só existe no Mac.")
        target = body.get("app") or ""
        if target and not re.fullmatch(r"[A-Za-z0-9][\w.-]*", str(target)):
            raise Refused(400, "App inválido.")
        try:
            plan = self.app.rasante.plan(text)
        except tools.ToolError as error:
            raise Refused(502, str(error)) from None
        if not plan["local"] and body.get("cloud") is not True and "cloud" not in self.app.allowed():
            raise Refused(428, "Este pedido precisa da IA configurada no Rasante, que pode receber o conteúdo da janela.", need="cloud")
        if not target and not plan["opens"]:
            raise Refused(428, "Escolha em qual app o Rasante deve agir.", need="app")
        talk = self.app.open_talk(body.get("conversation"), text)
        with self.streaming(talk) as (run, emit):
            emit(dict(type="status", text="O Rasante está agindo"))
            beat = [time.monotonic()]

            def tick():
                if time.monotonic() - beat[0] > 1:
                    beat[0] = time.monotonic()
                    emit(dict(type="ping"))
                if run.stop.is_set():
                    raise Stopped()
            ok, result = self.app.rasante.run(text, target, tick)
            result = menu.texto_seguro(result)
            emit(dict(type="content", text=result))
            self.app.save(talk, dict(role="user", mode="mac", content=text, text=text, files=[]),
                          dict(role="assistant", mode="mac", content=result, ok=ok))
            emit(dict(type="done"))


def serve(app, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), type("ChatHandler", (Handler,), dict(app=app)))
    server.daemon_threads = True
    app.port = server.server_address[1]
    return server


def main():
    menu.MOTOR.OCIOSO, menu.KEEP_ALIVE = WEEK, -1
    app = App(menu.PREFS.parent)
    server = serve(app, 0)
    print(json.dumps(dict(url=f"http://127.0.0.1:{app.port}/?key={app.key}")), flush=True)

    def wait_for_the_app():
        sys.stdin.buffer.read()
        server.shutdown()
    threading.Thread(target=wait_for_the_app, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.close()
        server.server_close()


if __name__ == "__main__":
    main()
