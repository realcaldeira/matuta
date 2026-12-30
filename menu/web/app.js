const $ = (selector) => document.querySelector(selector);
const root = document.documentElement;
const messages = $("#messages");
const scroller = $("#scroll");
const input = $("#input");
const hints = {
  chat: "Pergunte ou peça um código",
  browser: "Diga o que fazer no Chrome. Ex.: abre g1.globo.com e me diz a manchete",
  mac: "Diga qual app abrir. Ex.: abre a Calculadora"
};
const links = { ghostab: "https://github.com/realcaldeira/Ghostab", rasante: "https://github.com/realcaldeira/rasante", rasanteDownload: "https://github.com/realcaldeira/rasante/releases/latest" };
const moods = { chat: "Pensando", browser: "Conectando ao Chrome", mac: "Chamando o Rasante" };
let state = { conversations: [], prefs: {} };
let conversation = null;
let mode = "chat";
let run = null;
let busy = false;
let files = [];
let folder = null;
let tab = null;
let apps = [];
let sticky = true;
let lastScrollTop = 0;
let front = "";
let power = "off";
let hideGate;
let need = null;
let search = 0;

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "on") for (const [event, action] of Object.entries(value)) node.addEventListener(event, action);
    else if (value === true) node.setAttribute(name, "");
    else if (value !== false && value != null) node.setAttribute(name, value);
  }
  node.append(...children.filter((child) => child != null));
  return node;
}

async function api(path, body, method = body ? "POST" : "GET") {
  const response = await fetch("/api/" + path, {
    method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw Object.assign(new Error(data.error), { status: response.status, need: data.need });
  return data;
}

function explain(error) {
  return error instanceof TypeError ? "O Matuta parou. Feche o app, abra de novo e repita o pedido." : error.message;
}

function inline(text) {
  const nodes = [];
  const pattern = /(`+)([\s\S]+?)\1|\*\*([\s\S]+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>)\]]+[^\s<>)\].,;:!?])|(?<![\w*])\*([^\s*][^*]*?)\*(?![\w*])/g;
  let from = 0;
  for (const match of text.matchAll(pattern)) {
    nodes.push(text.slice(from, match.index));
    from = match.index + match[0].length;
    if (match[2] != null) nodes.push(el("code", {}, match[2].trim() || match[2]));
    else if (match[3] != null) nodes.push(el("strong", {}, ...inline(match[3])));
    else if (match[5] || match[6]) nodes.push(el("a", { href: match[5] || match[6], target: "_blank", rel: "noopener noreferrer" }, match[4] || match[6]));
    else nodes.push(el("em", {}, ...inline(match[7])));
  }
  nodes.push(text.slice(from));
  return nodes.filter((node) => node !== "");
}

function codeBlock(language, code) {
  const copy = el("button", { type: "button", on: { click: () => {
    copy.textContent = copyText(code) ? "Copiado" : "Selecione e copie";
    setTimeout(() => { copy.textContent = "Copiar"; }, 1600);
  } } }, "Copiar");
  return el("div", { class: "block" }, el("header", {}, el("span", {}, language || "código"), copy), el("pre", { tabindex: "0" }, el("code", {}, code)));
}

function list(lines) {
  const ordered = /^\s*\d+[.)]\s/.test(lines[0]);
  const node = el(ordered ? "ol" : "ul", ordered ? { start: parseInt(lines[0], 10) } : {});
  const base = lines[0].match(/^\s*/)[0].length;
  let nested = [];
  const flush = () => {
    if (nested.length && node.lastChild) node.lastChild.append(/^\s*(?:[-*+]|\d+[.)])\s/.test(nested[0]) ? list(nested) : el("div", {}, ...inline(nested.map((l) => l.trim()).join(" "))));
    nested = [];
  };
  for (const line of lines) {
    const item = line.match(/^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$/);
    if (item && item[1].length <= base + 1) {
      flush();
      node.append(el("li", {}, ...inline(item[2])));
    } else nested.push(line);
  }
  flush();
  return node;
}

function markdown(text) {
  const out = document.createDocumentFragment();
  const lines = text.replace(/\r/g, "").split("\n");
  const special = /^\s*(?:```|~~~)|^#{1,6}\s|^\s*(?:[-*+]|\d+[.)])\s|^>|^\s*(?:---+|\*\*\*+)\s*$/;
  for (let i = 0; i < lines.length;) {
    const line = lines[i];
    const fence = line.match(/^\s*(```+|~~~+)\s*([\w+#.-]*)/);
    if (fence) {
      const code = [];
      for (i += 1; i < lines.length && !lines[i].trim().startsWith(fence[1]); i += 1) code.push(lines[i]);
      i += 1;
      out.append(codeBlock(fence[2], code.join("\n")));
    } else if (/^#{1,6}\s/.test(line)) {
      const depth = Math.min(4, Math.max(2, line.match(/^#+/)[0].length));
      out.append(el("h" + depth, {}, ...inline(line.replace(/^#+\s+/, ""))));
      i += 1;
    } else if (/^\s*(?:---+|\*\*\*+)\s*$/.test(line)) {
      out.append(el("hr"));
      i += 1;
    } else if (/^>/.test(line)) {
      const quote = [];
      for (; i < lines.length && /^>/.test(lines[i]); i += 1) quote.push(lines[i].replace(/^>\s?/, ""));
      out.append(el("blockquote", {}, markdown(quote.join("\n"))));
    } else if (/^\s*(?:[-*+]|\d+[.)])\s/.test(line)) {
      const items = [];
      for (; i < lines.length && (/^\s*(?:[-*+]|\d+[.)])\s/.test(lines[i]) || /^\s{2,}\S/.test(lines[i])); i += 1) items.push(lines[i]);
      out.append(list(items));
    } else if (line.includes("|") && /^\s*\|?\s*:?-{2,}/.test(lines[i + 1] || "")) {
      const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());
      const table = el("table", {}, el("tr", {}, ...cells(line).map((cell) => el("th", {}, ...inline(cell)))));
      for (i += 2; i < lines.length && lines[i].includes("|"); i += 1) table.append(el("tr", {}, ...cells(lines[i]).map((cell) => el("td", {}, ...inline(cell)))));
      out.append(el("div", { class: "wide" }, table));
    } else if (line.trim()) {
      const paragraph = [line];
      for (i += 1; i < lines.length && lines[i].trim() && !special.test(lines[i]); i += 1) paragraph.push(lines[i]);
      out.append(el("p", {}, ...inline(paragraph.join("\n"))));
    } else i += 1;
  }
  return out;
}

function setPower(next, message = "", bad = false) {
  const gate = $("#gate");
  const was = power;
  if (next !== "on") clearTimeout(hideGate);
  power = next;
  const view = next === "off" && need ? need : next;
  gate.dataset.power = next;
  root.dataset.power = next;
  gate.dataset.view = view;
  $("#modelStatus").textContent = { off: "Modelo desligado", model: "Configuração inicial", ollama: "Configuração inicial", getting: "Download em andamento", starting: "Iniciando", on: "Modelo ativo" }[view];
  document.querySelectorAll(".side, .stage").forEach((part) => { part.inert = next !== "on"; });
  $("#gateTitle").textContent = { off: "Boas-vindas ao Matuta", ollama: "Falta o Ollama", model: "Falta baixar o modelo", getting: "Baixando o modelo", starting: "Iniciando o Matuta", on: "Matuta está pronto" }[view];
  $("#gateNote").textContent = message || {
    off: "Ligue o modelo para começar a conversar. Ele permanece ativo até você desligá-lo ou fechar o app.",
    ollama: "É o programa gratuito que roda o modelo neste computador. Instale, abra uma vez e volte aqui.",
    model: "São 7,3 GB, uma vez só. Depois o Matuta conversa sem internet.",
    getting: "Começando", starting: "Leva alguns segundos.", on: ""
  }[view];
  $("#gateNote").classList.toggle("bad", bad);
  $("#turnOn").textContent = { off: "Ligar o modelo", model: "Baixar o modelo", getting: "Pausar", starting: "Ligando", on: "Ligado" }[view];
  $("#turnOn").disabled = next === "starting" || next === "on";
  $("#turnOn").hidden = view === "ollama";
  $("#getOllama").hidden = $("#again").hidden = view !== "ollama";
  $("#gateBar").hidden = next !== "getting";
  if (next === "on") {
    if (was !== "on") hideGate = setTimeout(() => { gate.hidden = true; }, 1000);
  } else {
    gate.hidden = false;
    document.querySelectorAll("dialog[open]").forEach((dialog) => dialog.close());
  }
  window.arrive();
}

async function turn(on) {
  if (power === "starting" || busy) return;
  if (on) setPower("starting");
  $("#turnOff").disabled = true;
  try {
    await api("power", { on });
    setPower(on ? "on" : "off");
    if (on) await refresh();
  } catch (error) {
    if (on) {
      need = error.need || null;
      setPower("off", need ? "" : explain(error), !need);
    }
    else $("#notice").textContent = explain(error);
  }
  $("#turnOff").disabled = false;
}

async function getModel() {
  if (busy) return;
  busy = true;
  const began = { at: 0, done: 0 };
  let message = "";
  let bad = false;
  setPower("getting");
  try {
    await stream("setup", {}, { receive(event) {
      if (event.type === "error") throw new Error(event.text);
      if (event.type === "status") $("#gateNote").textContent = event.text;
      if (event.type === "done") {
        this.finished = true;
        if (event.stopped) message = "Pausado. O download continua de onde parou.";
        else need = null;
      }
      if (event.type !== "progress" || !event.total) return;
      if (!began.at) Object.assign(began, { at: Date.now(), done: event.done });
      const speed = (event.done - began.done) / (Date.now() - began.at);
      const minutes = Date.now() - began.at > 5000 && speed ? Math.ceil((event.total - event.done) / speed / 60000) : 0;
      const size = (bytes) => (bytes / 1e9).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
      $("#gateBar").value = event.done / event.total;
      $("#gateNote").textContent = `${size(event.done)} de ${size(event.total)} GB` + (minutes ? `. ${minutes > 1 ? `Faltam uns ${minutes} minutos` : "Falta cerca de 1 minuto"}` : "");
    } });
  } catch (error) {
    message = explain(error);
    bad = true;
  }
  busy = false;
  run = null;
  setPower("off", message || (need ? "" : "Modelo pronto. É só ligar."), bad);
}

window.arrive = () => {
  if (power === "off" && need === "ollama") $("#getOllama").focus();
  else if (power === "off" || power === "getting") $("#turnOn").focus();
  else if (power === "on" && !document.querySelector("dialog[open]")) input.focus();
};

function mood(name) {
  root.dataset.mood = name;
}

function drawOrb(svg, count, lobes = 3) {
  for (let index = 0; index < count; index++) {
    const angle = index / count * Math.PI * 2;
    const wave = Math.sin(angle * lobes + 0.6);
    const radius = 146 + 18 * wave;
    const tilt = angle + 0.95 + 0.35 * Math.cos(angle * lobes);
    const ring = document.createElementNS(svg.namespaceURI, "ellipse");
    ring.setAttribute("rx", 118 + 19 * wave);
    ring.setAttribute("ry", 67 + 18 * Math.sin(angle * 2));
    ring.setAttribute("transform", `translate(${radius * Math.cos(angle)} ${radius * Math.sin(angle)}) rotate(${tilt * 180 / Math.PI})`);
    ring.setAttribute("stroke", `hsl(${171 + 19 * Math.cos(angle - 1)} 84% ${53 + 24 * Math.sin(angle * 2 + 1)}%)`);
    svg.append(ring);
  }
}

function showWelcome(on) {
  $("#welcome").hidden = !on;
  root.toggleAttribute("data-talk", !on);
}

function follow(force) {
  if (force) sticky = true;
  if (!sticky || !$("#welcome").hidden) return;
  scroller.scrollTop = scroller.scrollHeight;
  lastScrollTop = scroller.scrollTop;
}

function said(text, names = []) {
  const node = el("div", { class: "turn" }, el("div", { class: "said" }, text, names.length ? el("small", {}, "Com " + names.join(", ")) : null));
  messages.append(node);
  return node;
}

class Reply {
  constructor() {
    this.steps = new Map();
    this.content = "";
    this.thinking = "";
    this.status = el("p", { class: "note", role: "status" });
    this.stepList = el("ol", { class: "steps", hidden: true });
    this.thoughtText = el("div");
    this.thought = el("details", { class: "thought", hidden: true, open: state.reasoning }, el("summary", {}, "Raciocínio"), this.thoughtText);
    this.text = el("div", { class: "text" });
    this.node = el("div", { class: "turn reply" }, this.thought, this.stepList, this.text, this.status);
    messages.append(this.node);
  }
  say(text, bad = false) {
    this.status.textContent = text;
    this.status.classList.toggle("bad", bad);
  }
  draw() {
    if (this.queued) return;
    this.queued = true;
    setTimeout(() => {
      this.queued = false;
      this.thoughtText.textContent = this.thinking.trim();
      this.thought.hidden = !this.thinking.trim();
      this.text.replaceChildren(markdown(this.content));
    }, 40);
  }
  step(event, live = true) {
    const step = Object.assign(this.steps.get(event.number) || {}, event);
    this.steps.set(event.number, step);
    this.stepList.hidden = false;
    const answer = (choice) => async () => {
      node.querySelectorAll("button").forEach((button) => { button.disabled = true; });
      try {
        await api("decision", { run, step: step.number, choice });
      } catch (error) {
        this.say(explain(error), true);
      }
    };
    const choices = step.status === "waiting" && live ? el("div", { class: "pick" },
      el("button", { type: "button", class: "act main", on: { click: answer("yes") } }, step.manual ? "Já preenchi, continuar" : "Fazer este passo"),
      step.manual || step.reason ? null : el("button", { type: "button", class: "act", on: { click: answer("all") } }, "Fazer e seguir sem perguntar"),
      tab ? el("button", { type: "button", class: "act", on: { click: () => goToTab((text) => this.say(text, true)) } }, "Ir para a aba") : null,
      el("button", { type: "button", class: "act", on: { click: answer("no") } }, "Parar aqui")) : null;
    const outcome = { failed: "Não deu certo. O Matuta vai tentar outro caminho.", refused: "Não foi feito." }[step.status];
    const shot = step.shot ? el("img", { src: "/api/shots/" + step.shot, alt: "Página depois do passo " + step.number }) : null;
    const node = el("li", { class: "step", "data-status": step.status }, el("span", { class: "mark", "aria-hidden": "true" }, String(step.number)),
      el("div", {}, el("b", {}, step.title), step.thought ? el("p", {}, step.thought) : null,
        step.reason && step.status === "waiting" ? el("p", { class: "why" }, step.reason) : null, outcome ? el("p", {}, outcome) : null,
        step.free && step.status === "done" ? el("p", { class: "free" }, "Feito sem perguntar, como você escolheu.") : null, choices,
        shot && el("button", { type: "button", "aria-label": "Ampliar a página do passo " + step.number, on: { click: () => { $("#shot img").src = shot.src; $("#shot").showModal(); } } }, shot)));
    if (step.node) step.node.replaceWith(node);
    else this.stepList.append(node);
    step.node = node;
    if (live) {
      mood(step.status === "waiting" ? "waiting" : "busy");
      this.say(step.status === "waiting" ? "Esperando você" : "Trabalhando");
      if (choices && !step.reason && !input.value) choices.firstChild.focus({ preventScroll: true });
    }
    follow(true);
  }
  receive(event) {
    if (event.type === "content" || event.type === "thinking") {
      this[event.type] += event.text;
      if (event.type === "content") this.say("");
      else if (!this.content) this.say("Raciocinando");
      this.draw();
    } else if (event.type === "replace") {
      this.content = event.text;
      this.draw();
    } else if (event.type === "status") this.say(event.text);
    else if (event.type === "trimmed") this.trimmed = true;
    else if (event.type === "tab") setTab(event.tab);
    else if (event.type === "step") this.step(event);
    else if (event.type === "error") throw new Error(event.text);
    else if (event.type === "done") {
      this.finished = true;
      this.say(event.stopped ? (this.content ? "Você parou a resposta aqui." : "Parado.")
        : event.cut ? "A resposta parou no limite. Peça para continuar ou aumente o limite nos ajustes."
          : this.trimmed ? "A conversa ficou longa, e o começo dela não foi lido desta vez." : "");
    }
  }
}

async function stream(path, body, reply) {
  const response = await fetch("/api/" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) {
    const data = await response.json();
    throw Object.assign(new Error(data.error), { status: response.status, need: data.need });
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    const lines = (rest + value).split("\n");
    rest = lines.pop();
    for (const line of lines.filter(Boolean)) {
      const event = JSON.parse(line);
      if (event.type === "start") {
        run = event.run;
        reply.conversation = event.conversation;
      } else reply.receive(event);
    }
  }
  if (!reply.finished) throw new Error("A ligação com o Matuta caiu no meio da resposta. Tente de novo.");
}

function working(on) {
  busy = on;
  $("#send").hidden = on;
  $("#stop").hidden = !on;
  $("#turnOff").disabled = on;
  if (on) mood("busy");
}

function consent(reply, text) {
  return new Promise((resolve) => {
    const pick = el("div", { class: "pick" },
      el("button", { type: "button", class: "act main", on: { click: () => { pick.remove(); resolve(true); } } }, "Usar a IA do Rasante"),
      el("button", { type: "button", class: "act", on: { click: () => { pick.remove(); resolve(false); } } }, "Cancelar"));
    reply.say(text);
    reply.node.append(pick);
    mood("waiting");
    follow(true);
    pick.lastChild.focus();
  });
}

function pickApp(reply) {
  return new Promise((resolve) => {
    const choose = (id) => () => { pick.remove(); resolve(id); };
    const pick = el("div", { class: "pick" }, ...apps.map((app) => el("button", { type: "button", class: "act", on: { click: choose(app.id) } }, app.name)),
      el("button", { type: "button", class: "act", on: { click: choose(null) } }, "Cancelar"));
    reply.say(apps.length ? "Em qual app?" : "Abra o app em que você quer agir e envie de novo.");
    reply.node.append(pick);
    mood("waiting");
    follow(true);
    pick.firstChild.focus();
  });
}

async function ask(path, body, reply) {
  for (;;) {
    try {
      return await stream(path, body, reply);
    } catch (error) {
      if (error.need === "cloud") {
        if (!await consent(reply, error.message)) throw Object.assign(new Error("Pedido cancelado. Nada foi enviado."), { calm: true });
        body.cloud = true;
      } else if (error.need === "app") {
        await loadApps();
        body.app = await pickApp(reply);
        if (!body.app) throw Object.assign(new Error("Pedido cancelado. Nada foi feito."), { calm: true });
        $("#app").value = body.app;
        drawWhere();
      } else throw error;
      mood("busy");
      reply.say(moods.mac);
    }
  }
}

async function send() {
  const text = input.value.trim();
  if (text && mode === "mac" && !state.rasante) return openKit();
  if (!text || busy || !await chromeReady() || busy) return;
  const sent = mode === "chat" ? [...files, ...folderPieces(text)] : [];
  showWelcome(false);
  const question = said(text, sent.map((file) => file.name));
  const reply = new Reply();
  reply.node.classList.add("live");
  const body = { text, conversation, files: sent };
  if (mode === "mac") body.app = $("#app").value;
  input.value = "";
  grow();
  run = null;
  working(true);
  reply.say(moods[mode]);
  follow(true);
  const path = { chat: "chat", browser: "browse", mac: "mac" }[mode];
  let failed = false;
  try {
    await ask(path, body, reply);
    if (reply.content) conversation = reply.conversation;
    if (files.length) setFiles([]);
  } catch (error) {
    failed = !error.calm;
    reply.say(explain(error), failed);
    if (!input.value) input.value = text;
    grow();
    question.classList.add("unsent");
  }
  run = null;
  reply.node.classList.remove("live");
  working(false);
  mood(failed ? "hidden" : "awake");
  setTimeout(() => { if (!busy) mood("rest"); }, 2600);
  await refresh();
}

async function stop() {
  if (run) await api("stop", { run }).catch(() => {});
  else $(".live .pick button:last-child")?.click();
}

function setMode(next) {
  mode = next;
  root.dataset.mode = next;
  $(`.modes input[value="${next}"]`).checked = true;
  input.placeholder = hints[next];
  $("#attach").hidden = next !== "chat";
  $("#files").hidden = next !== "chat";
  $("#attachFolder").hidden = next !== "chat";
  $("#where").hidden = next !== "mac";
  $("#effort").hidden = next === "mac";
  drawAsk();
  drawWhere();
  setTab(tab);
  $("#connect").hidden = true;
  checkTools();
}

function listApps(found) {
  const chosen = front || $("#app").value;
  apps = found;
  $("#app").replaceChildren(el("option", { value: "" }, "o app que eu citar"), ...apps.map((app) => el("option", { value: app.id }, app.name)));
  if (apps.some((app) => app.id === chosen)) $("#app").value = chosen;
  drawWhere();
}

async function loadApps() {
  const found = await api("tools").catch(() => null);
  if (found) listApps(found.apps);
}

function drawWhere() {
  if (mode !== "mac") return;
  const name = apps.find((app) => app.id === $("#app").value)?.name;
  $("#where label").hidden = $("#app").hidden = !state.rasante;
  input.placeholder = !state.rasante ? "Instale o Rasante para usar os apps do Mac por aqui" : name ? `O que fazer em ${name}? Ex.: clica em Arquivo` : hints.mac;
  const tries = name ? [["clica em…", "clica em "], ["rola para baixo"], ["aperta Enter"]] : [["abre a Calculadora"], ["abre o Finder"], ["abre as Notas"]];
  $("#tries").replaceChildren(...(state.rasante ? [el("span", {}, "Experimente"), ...tries.map(([title, text = title]) => el("button", { type: "button", on: { click: () => suggest(text) } }, title))]
    : [el("span", {}, "O Rasante é o app que clica e abre coisas no Mac por você. Ele não está neste computador."), el("button", { type: "button", on: { click: openKit } }, "Ver como instalar")]));
}

function suggest(text) {
  input.value = text;
  grow();
  mood("awake");
  input.focus();
}

function setTab(next) {
  tab = next;
  $("#goTab").hidden = mode !== "browser" || !tab;
}

async function goToTab(tell) {
  $("#goTab").disabled = true;
  try {
    await api("ghostab", { do: "tab", tab });
  } catch (error) {
    tell(explain(error));
    if (error.status === 404) setTab(null);
  }
  $("#goTab").disabled = false;
}

function drawAsk() {
  const items = state.permissions || [];
  const free = items.filter((item) => item.on).length;
  const all = free > 0 && free === items.length;
  const label = !free ? "Pergunta antes" : all ? "Sem perguntar" : `Livre em ${free} de ${items.length}`;
  $("#ask").hidden = !items.length;
  $("#ask").classList.toggle("on", all);
  $("#ask").title = label;
  $("#askName").textContent = label;
  const choice = (title, note, on, click) => el("button", { type: "button", "aria-pressed": String(on), on: { click: () => { $("#access").hidePopover(); click(); } } }, el("b", {}, title), el("small", {}, note));
  $("#access").replaceChildren(
    choice("Perguntar antes", "Mostra cada passo e espera o seu clique.", !free, () => setAccess(false)),
    choice("Escolher item por item", "Você marca o que ele pode fazer direto.", free > 0 && !all, openFree),
    choice("Fazer tudo sem perguntar", "Envia, apaga, compra e confirma direto. Pode gastar dinheiro de verdade.", all, () => setAccess(true)),
    el("p", {}, "Senhas e cartões continuam com você." + (state.system === "mac" ? " Nos Apps do Mac, o Rasante ainda deixa com você o último clique de ações como apagar e enviar." : "")));
}

async function setAccess(on) {
  try {
    state.permissions = (await api("permissions", { name: "all", on })).permissions;
    $("#notice").textContent = "";
  } catch (error) {
    $("#notice").textContent = explain(error);
  }
  drawAsk();
  input.focus();
}

function toggle(id, title, note, on, change) {
  const box = el("input", { type: "checkbox", role: "switch", id, checked: on, on: { change: () => change(box.checked) } });
  return el("label", { class: "switch", for: id }, el("span", {}, el("b", {}, title), el("small", {}, note)), box);
}

function drawFree() {
  const change = (name) => async (on) => {
    $("#freeNote").textContent = "";
    try {
      state.permissions = (await api("permissions", { name, on })).permissions;
    } catch (error) {
      $("#freeNote").textContent = explain(error);
    }
    drawFree();
    drawAsk();
    $("#free-" + name).focus();
  };
  const all = state.permissions.every((item) => item.on);
  $("#freeItems").replaceChildren(toggle("free-all", "Tudo", "Não perguntar nada, em nenhum dos itens abaixo.", all, change("all")),
    ...state.permissions.map((item) => toggle("free-" + item.id, item.name, item.note, item.on, change(item.id))));
}

function openFree() {
  $("#freeNote").textContent = "";
  drawFree();
  $("#free").showModal();
}

function drawEffort() {
  const levels = state.efforts || [];
  const at = levels.findIndex((level) => level.id === state.effort);
  if (at < 0) return;
  $("#effort").dataset.level = at + 1;
  $("#effortName").textContent = "Esforço " + levels[at].name.toLowerCase();
  $("#efforts").replaceChildren(...levels.map((level, index) => el("button", { type: "button", "aria-pressed": String(index === at), "data-level": index + 1, on: { click: async () => {
    $("#efforts").hidePopover();
    try {
      state.effort = (await api("effort", { value: level.id })).effort;
      $("#notice").textContent = "";
    } catch (error) {
      $("#notice").textContent = explain(error);
    }
    drawEffort();
    input.focus();
  } } }, el("span", { class: "bars", "aria-hidden": "true" }, el("i"), el("i"), el("i"), el("i")), el("span", {}, el("b", {}, level.name), el("small", {}, level.note)))),
  toggle("showThought", "Mostrar o raciocínio", at ? "Deixa aberto, em cada resposta, o caminho que o modelo fez." : "No esforço baixo ele não raciocina. Escolha outro para ver.", state.reasoning, async (on) => {
    try {
      state.reasoning = (await api("reasoning", { on })).reasoning;
      document.querySelectorAll(".thought").forEach((thought) => { thought.open = state.reasoning; });
    } catch (error) {
      $("#notice").textContent = explain(error);
    }
    $("#showThought").checked = state.reasoning;
  }));
}

function tool(art, title, about, status, good, ...actions) {
  const picture = $(art).cloneNode(true);
  return el("section", { class: "tool" }, picture, el("div", {}, el("h3", {}, title), el("p", {}, about), el("p", { class: good ? "good" : "missing" }, status),
    el("div", { class: "pick" }, ...actions)));
}

function drawKit() {
  const link = (title, href, main) => el("a", { class: main ? "act main" : "act", href, target: "_blank", rel: "noopener noreferrer" }, title);
  const act = (title, click, main) => el("button", { type: "button", class: main ? "act main" : "act", on: { click } }, title);
  const use = (next) => act("Usar agora", () => { $("#kit").close(); setMode(next); input.focus(); }, true);
  const connect = (title, main) => act(title, () => { $("#kit").close(); connectChrome(); }, main);
  const mac = state.system === "mac";
  $("#kitItems").replaceChildren(
    tool(".booklet[data-mode=browser] svg", "Ghostab", "Abre sites, clica e preenche no seu Chrome.", !state.ghostab ? "Não encontrado neste computador" : state.linked ? "Conectado ao Chrome" : "Falta conectar ao Chrome", state.linked,
      ...(!state.ghostab ? [] : state.linked ? [use("browser"), connect("Conferir a conexão")] : [connect("Conectar o Chrome", true)]), link("Ver no GitHub", links.ghostab)),
    tool(".booklet[data-mode=mac] svg", "Rasante", "Abre apps, clica e escreve no Mac.", !mac ? "Com o Matuta, funciona só no Mac" : state.rasante ? "Instalado neste Mac" : "Falta instalar", mac && state.rasante,
      ...(!mac ? [] : state.rasante ? [use("mac"), act("Abrir o Rasante", async () => {
        await api("rasante", {}).catch((error) => { $("#kitNote").textContent = explain(error); });
      })] : [link("Baixar o Rasante", links.rasanteDownload, true)]), link("Ver no GitHub", links.rasante)));
}

async function openKit() {
  $("#kitNote").textContent = "";
  drawKit();
  $("#kit").showModal();
  if (!state.ghostab) return;
  const found = await api("tools").catch(() => null);
  if (!found) return;
  state.linked = found.linked;
  drawKit();
}

async function checkTools() {
  const notice = $("#notice");
  notice.textContent = "";
  if (mode === "chat") return;
  if (mode === "browser" && !state.ghostab) notice.textContent = "Ghostab não encontrado neste computador.";
  if (notice.textContent) return;
  const asked = mode;
  const found = await api("tools").catch(() => null);
  if (!found || asked !== mode) return;
  if (mode === "browser") {
    state.linked = found.linked;
    $("#connect").hidden = found.linked;
    if (found.linked) notice.textContent = found.ghostab ? "Chrome conectado" : "O Chrome será conectado no envio";
  }
  if (mode === "mac") {
    listApps(found.apps);
  }
}

function copyText(text) {
  const box = el("textarea");
  box.value = text;
  (document.querySelector("dialog[open]") || document.body).append(box);
  box.select();
  const done = document.execCommand("copy");
  box.remove();
  return done;
}

function drawChrome(linked, sending) {
  $("#chrome").classList.toggle("linked", linked);
  $("#chromeTitle").textContent = linked ? "Chrome conectado" : "Conectar o Chrome";
  $("#chromeNote").textContent = linked ? "O Matuta trabalha em uma aba própria e pede licença antes de cada passo."
    : "Quem mexe no Chrome é o Ghostab, que já veio com o Matuta. Falta colocar a extensão lá, uma vez só.";
  $("#chromeSteps").hidden = linked;
  $("#chromeStatus").hidden = linked;
  $("#chromeLater").textContent = linked ? "Fechar" : "Agora não";
  $("#chromeGo").hidden = !linked || !sending;
  $("#chromeGo").textContent = "Enviar o pedido";
}

async function connectChrome(sending = false) {
  if ($("#chrome").open) return;
  const mine = ++search;
  const status = $("#chromeStatus");
  $("#folderName").textContent = state.ghostab.split(/[\\/]/).at(-1);
  status.textContent = "Procurando o Ghostab no Chrome";
  drawChrome(false, sending);
  $("#chrome").showModal();
  $("#chrome").scrollTop = 0;
  let trouble = await api("ghostab", { do: "start" }).then(() => "", explain);
  while (mine === search && $("#chrome").open) {
    const found = await api("tools").catch((error) => ({ problem: explain(error) }));
    if (mine !== search || !$("#chrome").open) return;
    if (found.ghostab) {
      state.linked = true;
      drawChrome(true, sending);
      $("#chrome").scrollTop = 0;
      $(sending ? "#chromeGo" : "#chromeLater").focus();
      checkTools();
      return;
    }
    status.textContent = found.problem || trouble || "Esperando o Ghostab aparecer no Chrome. O Matuta avisa aqui.";
    status.classList.toggle("bad", Boolean(found.problem || trouble));
    await new Promise((resolve) => setTimeout(resolve, 1500));
  }
}

async function chromeReady() {
  if (mode !== "browser" || state.linked || !state.ghostab) return true;
  const found = await api("tools").catch(() => ({}));
  state.linked = Boolean(found.linked);
  if (!state.linked) connectChrome(true);
  return state.linked;
}

function drawTalks() {
  $("#talks").replaceChildren(...state.conversations.map((talk) => el("li", { class: talk.id === conversation ? "now" : "" },
    el("button", { type: "button", class: "open", title: talk.title, "aria-current": talk.id === conversation ? "true" : null, on: { click: () => openTalk(talk.id) } }, talk.title),
    el("button", { type: "button", class: "drop", "aria-label": "Apagar a conversa " + talk.title, on: { click: () => dropTalk(talk) } }, "Apagar"))));
}

async function refresh() {
  try {
    state = await api("state");
    drawTalks();
    document.querySelectorAll("[data-mac]").forEach((part) => { part.hidden = state.system !== "mac"; });
    drawAsk();
    drawEffort();
    drawWhere();
    if (!state.on && power === "off" && state.need !== need) {
      need = state.need;
      setPower("off");
    }
    if (state.on && power === "off") setPower("on");
    if (!state.on && power === "on") setPower("off", "O modelo desligou. Ligue de novo para continuar.");
  } catch (error) {
    $("#notice").textContent = explain(error);
  }
}

function clear() {
  conversation = null;
  setTab(null);
  messages.replaceChildren();
  showWelcome(true);
  scroller.scrollTop = 0;
  drawTalks();
}

async function openTalk(id) {
  if (busy) return;
  let talk;
  try {
    talk = await api("conversations/" + id);
  } catch (error) {
    $("#notice").textContent = explain(error);
    return;
  }
  clear();
  conversation = id;
  showWelcome(false);
  for (const message of talk.messages) {
    if (message.role === "user") {
      said(message.text ?? message.content, message.files);
      continue;
    }
    const reply = new Reply();
    (message.steps || []).forEach((step, index) => reply.step({ ...step, number: index + 1 }, false));
    reply.content = message.content;
    reply.thinking = message.thinking || "";
    reply.draw();
  }
  setTab(talk.tab);
  setMode(talk.messages.at(-1)?.mode || "chat");
  drawTalks();
  follow(true);
  input.focus();
}

function dropTalk(talk) {
  if (busy && talk.id === conversation) return;
  $("#dropName").textContent = `“${talk.title}” será apagada deste computador. Não dá para desfazer.`;
  $("#dropYes").onclick = async () => {
    $("#drop").close();
    await api("conversations/" + talk.id, null, "DELETE").catch(() => {});
    if (talk.id === conversation) clear();
    await refresh();
  };
  $("#drop").showModal();
}

function drawOptions() {
  $("#options").replaceChildren(...Object.keys(state.prefs).filter((name) => name !== "motor" || state.engine).map((name) => {
    const select = el("select", { id: "option-" + name, on: { change: async () => {
      const heavy = name === "motor" || name === "memoria";
      if (heavy) {
        $("#tuneNote").textContent = "Ligando o modelo de novo";
        $("#settings").querySelectorAll("select, button").forEach((control) => { control.disabled = true; });
      }
      try {
        state.prefs = (await api("prefs", { name, value: select.value })).prefs;
        $("#tuneNote").textContent = "Salvo. Vale a partir da próxima resposta.";
      } catch (error) {
        $("#tuneNote").textContent = explain(error);
        select.value = String(state.prefs[name]);
      }
      if (heavy) {
        $("#settings").querySelectorAll("select, button").forEach((control) => { control.disabled = false; });
        await refresh();
      }
    } } });
    const choices = [...new Set([...state.choices[name], state.prefs[name]].map(String))];
    select.append(...choices.map((choice) => el("option", { value: choice }, choice)));
    select.value = String(state.prefs[name]);
    return el("div", { class: "option" }, el("label", { for: "option-" + name }, state.names[name]), select);
  }));
  const more = (title, name, open) => el("div", { class: "option" }, el("span", {}, title), el("button", { type: "button", class: "act", on: { click: () => { $("#settings").close(); open(); } } }, name));
  $("#options").append(more("O que fazer sem perguntar", "Escolher", openFree), more("Ghostab e Rasante", "Ver ferramentas", openKit));
}

function setFiles(next) {
  files = next;
  const place = folder && el("button", { type: "button", class: "place", "aria-label": "Tirar a pasta " + folder.name, on: { click: () => setFolder(null) } },
    `${folder.name}, ${folder.entries.length} ${folder.entries.length === 1 ? "arquivo" : "arquivos"}  ×`);
  $("#files").replaceChildren(...(place ? [place] : []), ...files.map((file) => el("button", { type: "button", "aria-label": "Tirar " + file.name, on: { click: () => setFiles(files.filter((other) => other !== file)) } }, file.name + "  ×")));
}

function setFolder(next) {
  folder = next;
  setFiles(files);
}

async function chooseFolder(chosen, more = false) {
  if (!chosen.length) return;
  const notice = $("#notice");
  notice.textContent = "Lendo a pasta";
  const found = await folderTools.readFolder(chosen);
  if (!found.entries.length) {
    notice.textContent = `Não achei arquivos de texto em ${found.name}.`;
    return;
  }
  setFolder(found);
  notice.textContent = found.more || more ? "A pasta é grande: parte dela ficou de fora." : "O Matuta só lê, e usa os arquivos que combinam com a pergunta.";
  input.focus();
}

function folderPieces(text) {
  if (!folder) return [];
  const { contexto, memoria } = state.prefs;
  const most = Number(contexto) <= 4096 || memoria === "economica" ? 5000 : Number(contexto) === 16384 ? 27000 : 11000;
  const used = folderTools.weigh(text) + files.reduce((sum, file) => sum + folderTools.weigh(file.name + file.text) + 3, 0);
  return most - used > 600 ? folderTools.fromFolder(folder, text, most - used) : [];
}

async function addFiles(chosen) {
  const added = [];
  for (const file of chosen) {
    const text = file.size > 30000 ? null : await file.text().catch(() => null);
    if (text == null || text.includes("\u0000")) $("#notice").textContent = `${file.name} não entrou: só arquivos de texto de até 30 KB.`;
    else added.push({ name: file.name, text });
  }
  setFiles([...files.filter((old) => !added.some((file) => file.name === old.name)), ...added]);
}

function grow() {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 220) + "px";
}

window.frontApp = (id) => {
  front = id;
  if (mode === "mac" && !busy) checkTools();
};
const conversationSize = new ResizeObserver(() => follow());
conversationSize.observe(messages);
conversationSize.observe(scroller);
scroller.addEventListener("scroll", () => {
  const top = scroller.scrollTop;
  const nearEnd = scroller.scrollHeight - top - scroller.clientHeight < 80;
  if (nearEnd || top < lastScrollTop) sticky = nearEnd;
  lastScrollTop = top;
});
input.addEventListener("input", () => {
  grow();
  if (!busy) mood(input.value ? "awake" : "rest");
});
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    send();
  }
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && busy && !document.querySelector("dialog[open]")) stop();
});
$("#form").addEventListener("submit", (event) => {
  event.preventDefault();
  send();
});
$("#stop").addEventListener("click", stop);
$("#turnOn").addEventListener("click", () => {
  if (power === "getting") stop();
  else if (need === "model") getModel();
  else turn(true);
});
$("#again").addEventListener("click", refresh);
$("#turnOff").addEventListener("click", () => turn(false));
window.addEventListener("focus", () => { if (["on", "off"].includes(power) && !busy) refresh(); });
$("#new").addEventListener("click", () => {
  if (busy) return;
  clear();
  input.focus();
});
$("#tune").addEventListener("click", () => {
  $("#tuneNote").textContent = "";
  drawOptions();
  $("#settings").showModal();
});
$("#tools").addEventListener("click", openKit);
$("#goTab").addEventListener("click", () => goToTab((text) => { $("#notice").textContent = text; }));
$("#app").addEventListener("change", () => {
  front = "";
  drawWhere();
  input.focus();
});
for (const [menu, opener] of [["#efforts", "#effort"], ["#access", "#ask"]]) $(menu).addEventListener("beforetoggle", (event) => {
  if (event.newState !== "open") return;
  const { left, top } = $(opener).getBoundingClientRect();
  $(menu).style.setProperty("--x", `${Math.max(12, Math.min(left, innerWidth - 372))}px`);
  $(menu).style.setProperty("--y", `${innerHeight - top + 12}px`);
});
$("#attach").addEventListener("click", () => $("#picker").click());
$("#connect").addEventListener("click", () => connectChrome());
$("#openChrome").addEventListener("click", async () => {
  const copied = copyText("chrome://extensions");
  const { ok } = await api("ghostab", { do: "chrome" }).catch(() => ({ ok: false }));
  $("#pageNote").textContent = (ok ? "" : "Não achei o Chrome. Abra-o você. ")
    + (copied ? "Endereço copiado: cole na barra do Chrome e aperte Enter." : "Digite chrome://extensions na barra do Chrome e aperte Enter.");
});
$("#openFolder").addEventListener("click", async () => {
  const { ok } = await api("ghostab", { do: "folder" }).catch(() => ({ ok: false }));
  if (!ok) $("#folderNote").textContent = `A pasta não abriu. Ela fica em ${state.ghostab}`;
});
$("#copyFolder").addEventListener("click", () => {
  $("#folderNote").textContent = copyText(state.ghostab) ? "Caminho copiado. Clique em Carregar sem compactação e cole-o na janela que abrir." : state.ghostab;
});
$("#chrome").addEventListener("close", () => {
  if (!state.linked && power === "on") api("ghostab", { do: "stop" }).catch(() => {});
});
$("#chromeGo").addEventListener("click", () => {
  $("#chrome").close();
  send();
});
window.takeFolder = async ({ name, files: read, more }) => {
  if (!read.length) $("#notice").textContent = `Não achei arquivos de texto em ${name}.`;
  await chooseFolder(read.map(({ path, text }) => ({ webkitRelativePath: path, size: folderTools.weigh(text), text: async () => text })), more);
};
$("#attachFolder").addEventListener("click", () => (window.pickFolder ? window.pickFolder() : $("#folderPicker").click()));
$("#folderPicker").addEventListener("change", async (event) => {
  await chooseFolder([...event.target.files]);
  event.target.value = "";
});
$("#picker").addEventListener("change", async (event) => {
  await addFiles(event.target.files);
  event.target.value = "";
});
document.addEventListener("dragover", (event) => event.preventDefault());
document.addEventListener("drop", (event) => {
  event.preventDefault();
  if (power === "on" && mode === "chat" && event.dataTransfer.files.length) addFiles(event.dataTransfer.files);
});
document.querySelectorAll(".modes input").forEach((option) => option.addEventListener("change", () => {
  setMode(option.value);
  input.focus();
}));
document.querySelectorAll(".booklet").forEach((booklet) => booklet.addEventListener("click", () => {
  setMode(booklet.dataset.mode);
  suggest(booklet.dataset.text);
}));
document.querySelectorAll("dialog [data-close]").forEach((button) => button.addEventListener("click", () => button.closest("dialog").close()));

document.addEventListener("visibilitychange", () => root.toggleAttribute("data-away", document.hidden));
let quiet = 0;
function wake() {
  clearTimeout(quiet);
  root.removeAttribute("data-rest");
  quiet = setTimeout(rest, document.hasFocus() ? 15000 : 3000);
}
function rest() {
  if (busy || !["on", "off"].includes(power)) wake();
  else root.setAttribute("data-rest", "");
}
for (const name of ["pointermove", "pointerdown", "keydown", "wheel", "focus", "blur"]) window.addEventListener(name, wake, { passive: true });

drawOrb($(".gate .orb"), 164);
drawOrb($(".welcome .orb"), 66);
setPower("off");
wake();
refresh().then(() => setMode("chat"));
