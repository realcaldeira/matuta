import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { _electron } from "playwright";

const [program, shots] = process.argv.slice(2);
mkdirSync(shots, { recursive: true });
const home = mkdtempSync(path.join(tmpdir(), "matuta-"));
const app = await _electron.launch({
  executablePath: program,
  args: process.platform === "linux" ? ["--user-data-dir=" + path.join(home, "window")] : [],
  env: { ...process.env, HOME: home, LOCALAPPDATA: home, XDG_DATA_HOME: home }
});
const page = await app.firstWindow();
const shot = (name) => page.screenshot({ path: path.join(shots, `${process.platform}-${name}.png`) });
await page.getByRole("heading", { name: "Falta baixar o modelo" }).waitFor({ timeout: 30000 });
await shot("1-falta");
assert.equal(await page.locator("main").evaluate((node) => node.inert), true);
await page.getByRole("button", { name: "Baixar o modelo" }).click();
await page.locator("#gateNote", { hasText: " GB" }).waitFor();
await page.waitForTimeout(1200);
await shot("2-baixando");
await page.getByText("Modelo pronto. É só ligar.").waitFor({ timeout: 30000 });
await page.getByRole("button", { name: "Ligar o modelo", exact: true }).click();
await page.locator("#gate").waitFor({ state: "hidden", timeout: 30000 });
await shot("3-inicio");
await page.locator("#input").fill("O que é cordel?");
await page.locator("#input").press("Enter");
await page.locator(".text", { hasText: "Cordel é poesia popular impressa em folhetos." }).waitFor({ timeout: 30000 });
await shot("4-resposta");
assert.equal(await page.locator('.modes input[value="mac"]').isVisible(), false);
assert.equal(await page.evaluate(() => typeof window.require), "undefined");
await page.locator('.modes input[value="browser"]').click();
await page.locator("#input").fill("abre example.com");
await page.locator("#input").press("Enter");
await page.getByRole("heading", { name: "Conectar o Chrome" }).waitFor();
await page.locator("#chromeStatus", { hasText: "Esperando o Ghostab" }).waitFor({ timeout: 30000 });
await page.waitForTimeout(600);
await shot("5-navegador");
await page.getByRole("button", { name: "Copiar o caminho" }).click();
await page.getByText("Caminho copiado.").waitFor();
assert.match(await app.evaluate(({ clipboard }) => clipboard.readText()), /ghostab$/);
await page.getByRole("button", { name: "Agora não" }).click();
assert.equal(await page.locator("#input").inputValue(), "abre example.com");
await page.getByRole("button", { name: "Desligar o modelo" }).click();
await page.getByRole("heading", { name: "O Matuta está dormindo" }).waitFor();
const child = app.process();
const ended = new Promise((resolve) => child.once("exit", resolve));
await app.close();
await ended;
console.log("janela empacotada: ok");
