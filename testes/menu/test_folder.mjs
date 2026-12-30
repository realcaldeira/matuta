import assert from "node:assert/strict";
import { createRequire } from "node:module";
import test from "node:test";

const { readFolder, fromFolder } = createRequire(import.meta.url)("../../menu/web/folder.js");
const bytes = (pieces) => pieces.reduce((sum, piece) => sum + Buffer.byteLength(piece.name + piece.text) + 3, 0);
const file = (path, text = "conteúdo", size) => ({ webkitRelativePath: "site/" + path, size: size ?? Buffer.byteLength(text), text: async () => text });
const names = (folder) => folder.entries.map((entry) => entry.path);

test("only readable project files enter", async () => {
  const folder = await readFolder([
    file("src/loja.js"), file("LEIA.md"), file(".env", "SENHA=1"), file(".git/config"), file("node_modules/a/index.js"), file("web/dist/app.js"),
    file("chave.pem"), file("ssh/id_rsa"), file("package-lock.json"), file("foto.png"), file("dados.bin", "a\u0000b"), file("grande.csv", "x", 9e6), file("vazio.txt", "")
  ]);
  assert.equal(folder.name, "site");
  assert.deepEqual(names(folder), ["LEIA.md", "src/loja.js"]);
});

test("a file that cannot be read does not stop the others", async () => {
  const broken = { ...file("a.txt"), text: async () => { throw new Error("sem permissão"); } };
  assert.deepEqual(names(await readFolder([broken, file("b.txt")])), ["b.txt"]);
});

test("the question decides which files go, and the list of files always goes", async () => {
  const folder = await readFolder([file("README.md", "loja"), file("src/frete.js", "function calcular() {}"), file("src/menu.js", "abrir"), file("notas.txt", "O frete é grátis")]);
  const sent = fromFolder(folder, "Como o frete é calculado?", 8000);
  assert.equal(sent[0].name, "pasta site");
  assert.match(sent[0].text, /src\/menu\.js/);
  assert.deepEqual(sent.slice(1).map((piece) => piece.name), ["src/frete.js", "notas.txt"]);
});

test("a file named in the question comes first, with or without accents", async () => {
  const folder = await readFolder([file("a.js", "preço ".repeat(30)), file("lib/preco.js", "x")]);
  assert.equal(fromFolder(folder, "o que faz o preco.js?", 8000)[1].name, "lib/preco.js");
  assert.equal(fromFolder(folder, "qual é o PREÇO?", 8000).length, 3);
});

test("a broad question gets the files that present the project", async () => {
  const folder = await readFolder([file("src/util/z.js"), file("package.json", "{}"), file("README.md", "Site")]);
  assert.deepEqual(fromFolder(folder, "resuma tudo", 8000).slice(1, 3).map((piece) => piece.name), ["README.md", "package.json"]);
});

test("the pieces never pass the room, and a long file is cut around what matters", async () => {
  const long = "linha comum\n".repeat(4000) + "function desconto() { return 10; }\n" + "linha comum\n".repeat(4000);
  const folder = await readFolder([file("longo.js", long), ...Array.from({ length: 300 }, (_, i) => file(`muitos/desconto-ação-${i}.txt`, "desconto ção ".repeat(80)))]);
  for (const room of [900, 3000, 9000, 26000]) assert.ok(bytes(fromFolder(folder, "onde está o desconto?", room)) <= room, String(room));
  const only = await readFolder([file("longo.js", long)]);
  assert.match(fromFolder(only, "onde está o desconto?", 5000)[1].text, /return 10/);
});

test("an empty folder says so", async () => {
  assert.deepEqual((await readFolder([file(".env")])).entries, []);
});

test("symbol definitions and rare IDF terms rank above generic mentions", async () => {
  const generic = "const x = 1;\n// comentario falando sobre valor\n".repeat(30);
  const target = "function helper() {}\n" + "const pad = 0;\n".repeat(400) + "function calcularDescontoProgressivo(total) { return total * 0.85; }\n";
  const folder = await readFolder([
    file("a.js", generic + "desconto valor"),
    file("b.js", generic + "valor"),
    file("c.js", generic + "valor"),
    file("src/regras.js", target)
  ]);
  const sent = fromFolder(folder, "Onde está calcularDescontoProgressivo e qual o valor?", 5000);
  assert.match(sent[0].text, /calcularDescontoProgressivo/);
  assert.equal(sent[1].name, "src/regras.js");
  assert.match(sent[1].text, /return total \* 0\.85/);
});
