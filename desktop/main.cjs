const { app, BrowserWindow, Menu, dialog, globalShortcut, session, shell } = require("electron");
const { spawn } = require("node:child_process");
const path = require("node:path");

const program = path.join(process.resourcesPath, "server", process.platform === "win32" ? "matuta-server.exe" : "matuta-server");
let window = null;
let server = null;
let home = "";
let leaving = false;

function isOurs(address) {
  try {
    return new URL(address).origin === home;
  } catch {
    return false;
  }
}

function openOutside(address) {
  if (/^https?:\/\//i.test(address)) shell.openExternal(address);
}

function startServer() {
  const child = spawn(program, [], {
    stdio: ["pipe", "pipe", "ignore"],
    windowsHide: true,
    env: { ...process.env, MATUTA_NODE: process.execPath }
  });
  server = child;
  let line = "";
  child.stdin.on("error", () => {});
  child.stdout.setEncoding("utf8");
  child.stdout.on("data", (part) => {
    if (line === null) return;
    line += part;
    if (!line.includes("\n")) return;
    const { url } = JSON.parse(line.split("\n")[0]);
    line = null;
    home = new URL(url).origin;
    window?.loadURL(url);
  });
  child.on("error", () => stopped(child));
  child.on("exit", () => stopped(child));
}

function stopped(child) {
  if (leaving || server !== child) return;
  server = null;
  const choice = dialog.showMessageBoxSync({
    type: "warning", title: "Matuta", message: "O Matuta parou",
    detail: "Abra de novo. Se não resolver, instale o Matuta outra vez.", buttons: ["Abrir de novo", "Sair"], defaultId: 0, cancelId: 1
  });
  if (choice === 0) startServer();
  else app.quit();
}

function show() {
  if (!window) return;
  if (window.isMinimized()) window.restore();
  window.show();
  window.focus();
  window.webContents.executeJavaScript("window.arrive?.()").catch(() => {});
}

function createWindow() {
  window = new BrowserWindow({
    width: 1080, height: 760, minWidth: 436, minHeight: 600, title: "Matuta", backgroundColor: "#17130a",
    icon: process.platform === "linux" ? path.join(__dirname, "icon.png") : undefined,
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, partition: "matuta" }
  });
  window.on("closed", () => { window = null; });
  window.webContents.setWindowOpenHandler(({ url }) => {
    openOutside(url);
    return { action: "deny" };
  });
  window.webContents.on("will-navigate", (event) => {
    if (isOurs(event.url)) return;
    event.preventDefault();
    openOutside(event.url);
  });
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", show);
  app.on("window-all-closed", () => app.quit());
  app.on("before-quit", (event) => {
    if (leaving) return;
    leaving = true;
    if (!server || server.exitCode !== null) return;
    event.preventDefault();
    const limit = setTimeout(() => server.kill(), 12000);
    server.once("exit", () => {
      clearTimeout(limit);
      app.quit();
    });
    server.stdin.end();
  });
  app.whenReady().then(() => {
    Menu.setApplicationMenu(null);
    session.fromPartition("matuta").setPermissionRequestHandler((contents, permission, answer) => answer(false));
    createWindow();
    startServer();
    globalShortcut.register("Control+Alt+M", () => {
      if (window?.isFocused()) window.minimize();
      else show();
    });
  });
}
