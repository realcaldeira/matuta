"use strict";

const folderTools = (() => {
  const SKIPPED = /(^|\/)(\.[^/]*|node_modules|bower_components|__pycache__|venv|dist|build|target|coverage|vendor|Pods)\/|(^|\/)\.[^/]*$/;
  const SECRET = /(^|\/)(id_(rsa|dsa|ecdsa|ed25519)|credentials|secrets?)(\.[^/]*)?$|\.(pem|key|p12|pfx|jks|keystore|kdbx)$/i;
  const NOISE = /(^|\/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|[^/]*\.min\.(js|css)|[^/]*\.map)$|\.(png|jpe?g|gif|webp|heic|ico|icns|pdf|zip|gz|7z|rar|dmg|exe|mp[34]|mov|wav|woff2?|ttf|otf|docx?|xlsx?|pptx?|sqlite|db)$/i;
  const OPENING = [/^(readme|leia)[^/]*$/i, /^(package\.json|pyproject\.toml|cargo\.toml|pom\.xml|go\.mod|requirements\.txt)$/i, /(^|\/)(main|index|app)\.[^/]+$/i];
  const COMMON = new Set("que como para por com uma uns das dos nos nas onde qual quais quem quando esta este esse essa isso isto faz fazer tem sao ser foi mais meu minha pasta arquivo arquivos the and for".split(" "));
  const MOST_FILES = 600;
  const LARGEST = 200000;
  const MOST_BYTES = 8e6;
  const PIECE = 6000;

  const weigh = (text) => new TextEncoder().encode(text).length;
  const plain = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const depth = (path) => path.split("/").length;

  async function readFolder(files) {
    const all = [...files];
    const name = all[0]?.webkitRelativePath.split("/")[0] || "pasta";
    const good = all.map((file) => ({ file, path: file.webkitRelativePath.split("/").slice(1).join("/") }))
      .filter(({ file, path }) => file.size > 0 && file.size <= LARGEST && !SKIPPED.test(path) && !SECRET.test(path) && !NOISE.test(path))
      .sort((a, b) => depth(a.path) - depth(b.path) || a.path.localeCompare(b.path));
    const entries = [];
    let total = 0;
    for (const { file, path } of good) {
      if (entries.length === MOST_FILES || total + file.size > MOST_BYTES) break;
      const text = await file.text().catch(() => null);
      if (text == null || text.includes("\u0000")) continue;
      total += file.size;
      entries.push({ path, text, search: plain(text) });
    }
    return { name, entries, more: entries.length < good.length };
  }

  function cut(text, limit, from = 0) {
    if (weigh(text) <= limit) return text;
    let start = from < limit * 0.6 ? 0 : Math.max(0, text.lastIndexOf("\n", from - Math.floor(limit * 0.3)) + 1);
    if (from - start > limit * 0.6) start = Math.max(0, from - Math.floor(limit * 0.3));
    let part = text.slice(start, start + limit);
    while (weigh(part) > limit - 8) part = part.slice(0, Math.floor(part.length * 0.95) - 1);
    return (start ? "…\n" : "") + part + "\n…";
  }

  function fromFolder(folder, question, room) {
    const asked = plain(question);
    const words = [...new Set(asked.split(/[^a-z0-9]+/))].filter((word) => word.length > 2 && !COMMON.has(word));
    const pieces = [];
    const add = (name, text, from) => {
      const space = Math.min(PIECE, room - weigh(name) - 3);
      if (space < 200 && weigh(text) > space) return false;
      const piece = { name, text: cut(text, space, from) };
      room -= weigh(piece.name + piece.text) + 3;
      pieces.push(piece);
      return true;
    };
    add("pasta " + folder.name, cut(folder.entries.map((entry) => entry.path).join("\n"), Math.min(1500, Math.floor(room / 4))));
    const ranked = folder.entries.map((entry) => {
      const path = plain(entry.path);
      const hits = words.map((word) => entry.search.indexOf(word)).filter((at) => at >= 0);
      const score = (asked.includes(path.split("/").at(-1)) ? 100 : 0) + words.filter((word) => path.includes(word)).length * 5 + hits.length * 3;
      const opening = OPENING.findIndex((shape) => shape.test(entry.path));
      return { entry, score, opening: opening < 0 ? OPENING.length : opening, from: hits.length ? Math.min(...hits) : 0 };
    }).sort((a, b) => b.score - a.score || a.opening - b.opening);
    const matched = ranked.filter((item) => item.score > 0);
    for (const { entry, from } of matched.length ? matched : ranked.slice(0, 5)) if (!add(entry.path, entry.text, from)) break;
    return pieces;
  }

  return { readFolder, fromFolder, weigh };
})();

if (typeof module === "object") module.exports = folderTools;
