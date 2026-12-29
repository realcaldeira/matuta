import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { chromium } from "playwright";

const [program, shots] = process.argv.slice(2);
const windows = process.platform === "win32";
const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));
mkdirSync(shots, { recursive: true });
const home = mkdtempSync(path.join(tmpdir(), "matuta-"));
const env = { ...process.env, HOME: home, LOCALAPPDATA: home, XDG_DATA_HOME: home, TAURI_WEBVIEW_AUTOMATION: "true", WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: "--remote-debugging-port=9333", WEBVIEW2_USER_DATA_FOLDER: path.join(home, "webview") };

async function until(check, what) {
  for (const limit = Date.now() + 40000; Date.now() < limit; await pause(200)) {
    const found = await Promise.resolve().then(check).catch(() => null);
    if (found) return found;
  }
  throw new Error("não aconteceu: " + what);
}

function showWhatIsOpen() {
  const file = path.resolve(shots, `${process.platform}-falha.png`);
  if (!windows) return execFileSync("import", ["-window", "root", file]);
  const look = `Get-CimInstance Win32_Process | Where-Object Name -match 'matuta|webview2' | ForEach-Object { $_.CommandLine }
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
$image = New-Object System.Drawing.Bitmap $screen.Width, $screen.Height
[System.Drawing.Graphics]::FromImage($image).CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size)
$image.Save('${file}')`;
  execFileSync("powershell", ["-NoProfile", "-Command", look], { stdio: "inherit" });
}

process.on("uncaughtException", (error) => {
  console.error(error);
  try {
    showWhatIsOpen();
  } finally {
    process.exit(1);
  }
});

async function openOnWindows() {
  spawn(program, [], { env, stdio: "ignore" });
  const browser = await until(() => chromium.connectOverCDP("http://127.0.0.1:9333"), "a janela abrir");
  const page = await until(() => browser.contexts()[0].pages()[0], "a página abrir");
  return {
    run: (code) => page.evaluate(code),
    click: (selector) => page.locator(selector).click(),
    shot: (file) => page.screenshot({ path: file }),
    close: () => execFileSync("taskkill", ["/IM", "matuta.exe"])
  };
}

async function openOnLinux() {
  const driver = spawn("WebKitWebDriver", ["--port=9444"], { env, stdio: "inherit" });
  const ask = async (route, body) => {
    const answer = await fetch("http://127.0.0.1:9444" + route, body ? { method: "POST", body: JSON.stringify(body) } : {});
    const { value } = await answer.json();
    if (!answer.ok) throw new Error(JSON.stringify(value));
    return value;
  };
  await until(() => ask("/status"), "o WebKitWebDriver responder");
  const { sessionId } = await ask("/session", { capabilities: { alwaysMatch: { "webkitgtk:browserOptions": { binary: program, args: [] } } } });
  const session = "/session/" + sessionId;
  return {
    run: (code) => ask(session + "/execute/sync", { script: "return " + code, args: [] }),
    click: async (selector) => {
      const element = Object.values(await ask(session + "/element", { using: "css selector", value: selector }))[0];
      await ask(`${session}/element/${element}/click`, {});
    },
    shot: async (file) => writeFileSync(file, Buffer.from(await ask(session + "/screenshot"), "base64")),
    close: () => {
      execFileSync("pkill", ["-TERM", "-x", "matuta"]);
      driver.kill();
    }
  };
}

function serverIsAlive() {
  try {
    const list = windows ? execFileSync("tasklist", ["/FI", "IMAGENAME eq matuta-server.exe"]) : execFileSync("pgrep", ["-f", "server/matuta-server"]);
    return String(list).includes(windows ? "matuta-server" : "");
  } catch {
    return false;
  }
}

async function chooseFolder(turnOn, attachFolder, input) {
  const project = path.join(home, "loja");
  mkdirSync(project);
  writeFileSync(path.join(project, "frete.js"), "export const frete = 10;");
  const x = (...order) => String(execFileSync("xdotool", order)).trim();
  const find = (name) => until(() => x("search", "--onlyvisible", "--name", name).split("\n")[0], `a janela ${name} aparecer`);
  const press = async (window, place) => {
    x("windowfocus", "--sync", window, "mousemove", "--window", window, ...place.map(String), "click", "1");
    await pause(3000);
  };
  spawn(program, [], { env: { ...env, TAURI_WEBVIEW_AUTOMATION: undefined }, stdio: "ignore" });
  const window = await find("^Matuta$");
  await until(serverIsAlive, "o servidor abrir de novo");
  await pause(3000);
  await press(window, turnOn);
  await press(window, attachFolder);
  const chooser = await find("Escolha a pasta");
  x("windowfocus", "--sync", chooser, "key", "ctrl+l", "sleep", "0.5", "type", "--delay", "30", project);
  await pause(500);
  x("key", "Return");
  await until(() => !x("search", "--onlyvisible", "--name", "Matuta").includes(chooser), "a escolha da pasta fechar");
  await press(window, [input[0], input[1] - 40]);
  x("type", "--delay", "30", "Quanto custa o frete?");
  x("key", "Return");
  const talks = () => readdirSync(home, { recursive: true }).filter((name) => /conversas.*\.json$/.test(name)).map((name) => readFileSync(path.join(home, name), "utf8"));
  await until(() => talks().some((talk) => talk.includes("export const frete = 10;")), "o arquivo da pasta chegar na conversa");
  execFileSync("import", ["-window", "root", path.join(shots, "linux-janela-3-pasta.png")]);
  execFileSync("pkill", ["-TERM", "-x", "matuta"]);
  await until(() => !serverIsAlive(), "o servidor terminar de novo");
}

const app = await (windows ? openOnWindows() : openOnLinux());
const see = (selector, text) => until(() => app.run(`document.querySelector(${JSON.stringify(selector)})?.textContent.includes(${JSON.stringify(text)})`), text);
const shot = (name) => app.shot(path.join(shots, `${process.platform}-janela-${name}.png`));
const middle = (selector) => app.run(`(({ x, y, width, height }) => [x + width / 2, y + height / 2].map(Math.round))(document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect())`);
await see("#gateTitle", "Falta baixar o modelo");
await shot("1-falta");
const place = await app.run("location.origin");
assert.match(place, /^http:\/\/127\.0\.0\.1:\d+$/);
await app.click("#turnOn");
await see("#gateNote", "Modelo pronto");
const turnOn = await middle("#turnOn");
await app.click("#turnOn");
await until(() => app.run("document.querySelector('#gate').hidden"), "o modelo ligar");
await app.run("(document.querySelector('#input').value = 'O que é cordel?', document.querySelector('#input').dispatchEvent(new Event('input', { bubbles: true })))");
await app.click("#send");
await see(".text", "Cordel é poesia popular impressa em folhetos.");
await shot("2-resposta");
await app.run("void (location.href = 'https://example.com/')");
await pause(1500);
assert.equal(await app.run("location.origin"), place);
const [attachFolder, input] = [await middle("#attachFolder"), await middle("#input")];
assert.equal(serverIsAlive(), true);
await app.close();
await until(() => !serverIsAlive(), "o servidor terminar com a janela");
if (!windows) await chooseFolder(turnOn, attachFolder, input);
console.log("janela instalada: ok");
process.exit(0);
