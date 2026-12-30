import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const [program, shots] = process.argv.slice(2);
const windows = process.platform === "win32";
const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));
mkdirSync(shots, { recursive: true });
const home = mkdtempSync(path.join(tmpdir(), "matuta-"));
const env = { ...process.env, HOME: home, LOCALAPPDATA: home, XDG_DATA_HOME: home, TAURI_WEBVIEW_AUTOMATION: "true", WEBVIEW2_USER_DATA_FOLDER: path.join(home, "webview") };

async function until(check, what) {
  for (const limit = Date.now() + 40000; Date.now() < limit; await pause(200)) {
    const found = await Promise.resolve().then(check).catch(() => null);
    if (found) return found;
  }
  throw new Error("não aconteceu: " + what);
}

function picture(name) {
  const file = path.resolve(shots, `${process.platform}-janela-${name}.png`);
  if (!windows) return execFileSync("import", ["-window", "root", file]);
  execFileSync("powershell", ["-NoProfile", "-Command", `Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
$image = New-Object System.Drawing.Bitmap $screen.Width, $screen.Height
[System.Drawing.Graphics]::FromImage($image).CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size)
$image.Save('${file}')`]);
}

process.on("uncaughtException", (error) => {
  console.error(error);
  try {
    picture("falha");
  } finally {
    process.exit(1);
  }
});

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

function saved(text) {
  return readdirSync(home, { recursive: true }).some((name) => /conversas.*\.json$/.test(name) && readFileSync(path.join(home, name), "utf8").includes(text));
}

async function checkWithKeys() {
  const app = spawn(program, [], { env, stdio: "ignore" });
  const keys = async (order, time, front = true) => {
    const activate = front ? `if (-not (New-Object -ComObject WScript.Shell).AppActivate(${app.pid})) { exit 1 }; Start-Sleep -Milliseconds 400;` : "";
    execFileSync("powershell", ["-NoProfile", "-Command", `Add-Type -AssemblyName System.Windows.Forms; ${activate} [System.Windows.Forms.SendKeys]::SendWait('${order}')`]);
    await pause(time);
  };
  const look = `$user = Add-Type -PassThru -Name User -MemberDefinition '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string kind, string title);'
[Console]::Out.Write($user::FindWindow('#32770', 'Escolha a pasta que o Matuta pode ler') -ne [IntPtr]::Zero)`;
  const isChoosing = () => {
    const answer = String(execFileSync("powershell", ["-NoProfile", "-EncodedCommand", Buffer.from(look, "utf16le").toString("base64")], { stdio: ["ignore", "pipe", "ignore"] })).trim();
    assert.match(answer, /^(True|False)$/);
    return answer === "True";
  };
  await until(serverIsAlive, "o servidor abrir");
  await pause(6000);
  picture("1-falta");
  assert.equal(String(execFileSync("powershell", ["-NoProfile", "-Command", `Add-Type -AssemblyName System.Windows.Forms, UIAutomationClient, UIAutomationTypes
$place = [System.Windows.Automation.AutomationElement]::FromHandle((Get-Process -Id ${app.pid}).MainWindowHandle).Current.BoundingRectangle
$room = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
[Console]::Error.WriteLine('janela ' + $place + ', livre ' + $room)
$place.Top -ge $room.Top -and $place.Bottom -le $room.Bottom + 10`], { stdio: ["ignore", "pipe", "inherit"] })).trim(), "True", "a janela passa da área livre da tela");
  await keys("{ENTER}", 6000);
  await keys("{ENTER}", 5000);
  await keys("Explique cordel{ENTER}", 0);
  await until(() => saved("Cordel é poesia popular impressa em folhetos."), "a resposta ficar na conversa");
  await pause(1500);
  picture("2-resposta");
  await keys("{TAB}{TAB} ", 0);
  await until(isChoosing, "a escolha da pasta abrir");
  await pause(2000);
  picture("3-escolha");
  for (let tries = 0; tries < 3 && isChoosing(); tries++) {
    await keys(project.replace(/[+^%~(){}[\]]/g, "{$&}") + "{ENTER}", 2000, false);
    if (isChoosing()) await keys("{ENTER}", 2000, false);
  }
  assert.equal(isChoosing(), false, "a escolha da pasta não fechou");
  await pause(2000);
  picture("4-pasta");
  await keys("Quanto custa o frete?{ENTER}", 0);
  await until(() => saved("export const frete = 10;"), "o arquivo da pasta chegar na conversa");
  assert.equal(serverIsAlive(), true);
  execFileSync("taskkill", ["/PID", String(app.pid)]);
  await until(() => !serverIsAlive(), "o servidor terminar com a janela");
}

async function chooseFolder(turnOn, attachFolder, input) {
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
  await press(window, input);
  x("type", "--delay", "30", "Quanto custa o frete?");
  x("key", "Return");
  await until(() => saved("export const frete = 10;"), "o arquivo da pasta chegar na conversa");
  picture("3-pasta");
  execFileSync("pkill", ["-TERM", "-x", "matuta"]);
  await until(() => !serverIsAlive(), "o servidor terminar de novo");
}

async function checkWithDriver() {
  const app = await openOnLinux();
  const see = (selector, text) => until(() => app.run(`document.querySelector(${JSON.stringify(selector)})?.textContent.includes(${JSON.stringify(text)})`), text);
  const shot = (name) => app.shot(path.join(shots, `linux-janela-${name}.png`));
  const middle = (selector) => app.run(`(({ x, y, width, height }) => [x + width / 2, y + height / 2].map(Math.round))(document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect())`);
  await see("#gateTitle", "Falta baixar o modelo");
  await shot("1-falta");
  const place = await app.run("location.origin");
  assert.match(place, /^http:\/\/127\.0\.0\.1:\d+$/);
  await app.click("#turnOn");
  await see("#gateNote", "Modelo pronto");
  await app.run("void location.reload()"); // cada ponto é medido na mesma tela em que chooseFolder vai clicar
  await see("#gateNote", "Ligue o modelo");
  const turnOn = await middle("#turnOn");
  await app.click("#turnOn");
  await until(() => app.run("document.querySelector('#gate').hidden"), "o modelo ligar");
  const attachFolder = await middle("#attachFolder");
  await app.run("void window.takeFolder({ name: 'loja', files: [{ path: 'loja/medida.js', text: 'medida' }], more: false })");
  await see("#files", "loja, 1 arquivo");
  const input = await middle("#input");
  await app.click("#files .place");
  await until(() => app.run("!document.querySelector('#files .place')"), "a pasta sair");
  await app.run("(document.querySelector('#input').value = 'O que é cordel?', document.querySelector('#input').dispatchEvent(new Event('input', { bubbles: true })))");
  await app.click("#send");
  await see(".text", "Cordel é poesia popular impressa em folhetos.");
  await shot("2-resposta");
  await app.run("void (location.href = 'https://example.com/')");
  await pause(1500);
  assert.equal(await app.run("location.origin"), place);
  assert.equal(serverIsAlive(), true);
  await app.close();
  await until(() => !serverIsAlive(), "o servidor terminar com a janela");
  await chooseFolder(turnOn, attachFolder, input);
}

const project = path.join(home, "loja");
mkdirSync(project);
writeFileSync(path.join(project, "frete.js"), "export const frete = 10;");
await (windows ? checkWithKeys() : checkWithDriver());
console.log("janela instalada: ok");
process.exit(0);
