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
  const SYMBOL_DEF = /^[ \t]*(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:(?:def|class|function|fn|struct|enum|trait|interface|type)\s+|(?:const|let|var)\s+)([A-Za-z_$][\w$]{2,})(?=\s*(?:\(|=|\{|:|<))/gm;

  function splitTerms(text) {
    const spaced = text.replace(/([a-z0-9])([A-Z])/g, "$1 $2").replace(/_/g, " ");
    return [...new Set(plain(spaced).split(/[^a-z0-9]+/))].filter((word) => word.length > 2 && !COMMON.has(word));
  }

  function extractSymbols(text) {
    const found = [];
    const seen = new Set();
    SYMBOL_DEF.lastIndex = 0;
    let match;
    while ((match = SYMBOL_DEF.exec(text)) && found.length < 24) {
      const name = match[1];
      if (!seen.has(name)) {
        seen.add(name);
        found.push({ name, pos: match.index, terms: splitTerms(name) });
      }
    }
    return found;
  }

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
      const search = plain(text);
      const symbols = extractSymbols(text);
      const termSet = new Set(splitTerms(path + " " + text.slice(0, 24000)));
      entries.push({ path, text, search, symbols, termSet });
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
    const words = [...new Set([...asked.split(/[^a-z0-9]+/), ...splitTerms(question)])]
      .filter((word) => word.length > 2 && !COMMON.has(word));
    const pieces = [];
    const add = (name, text, from) => {
      const space = Math.min(PIECE, room - weigh(name) - 3);
      if (space < 200 && weigh(text) > space) return false;
      const piece = { name, text: cut(text, space, from) };
      room -= weigh(piece.name + piece.text) + 3;
      pieces.push(piece);
      return true;
    };
    const listing = folder.entries.map((entry) => {
      const syms = (entry.symbols || []).slice(0, 6).map((s) => s.name);
      return syms.length ? `${entry.path} (${syms.join(", ")})` : entry.path;
    }).join("\n");
    add("pasta " + folder.name, cut(listing, Math.min(1500, Math.floor(room / 4))));
    const totalDocs = Math.max(1, folder.entries.length);
    const idf = new Map(words.map((word) => {
      const df = folder.entries.reduce((count, entry) => count + (entry.termSet ? entry.termSet.has(word) : entry.search.includes(word) ? 1 : 0), 0);
      return [word, Math.log(1 + totalDocs / (1 + df))];
    }));
    const ranked = folder.entries.map((entry) => {
      const path = plain(entry.path);
      const baseName = path.split("/").at(-1);
      let score = asked.includes(baseName) ? 100 : 0;
      let focusPos = -1;
      for (const sym of entry.symbols || []) {
        const symPlain = plain(sym.name);
        const exactSym = words.some((word) => word === symPlain);
        const partHits = words.filter((word) => sym.terms.includes(word));
        if (exactSym || partHits.length) {
          const weight = exactSym ? 22 : partHits.reduce((sum, word) => sum + 10 * (idf.get(word) || 1), 0);
          score += weight;
          if (focusPos < 0) focusPos = sym.pos;
        }
      }
      const hits = [];
      for (const word of words) {
        const w = idf.get(word) || 1;
        if (path.includes(word)) score += 6 * w;
        const first = entry.search.indexOf(word);
        if (first >= 0) {
          hits.push(first);
          let tf = 1;
          let pos = first + word.length;
          while (tf < 4 && (pos = entry.search.indexOf(word, pos)) >= 0) {
            tf += 1;
            pos += word.length;
          }
          score += 3 * w * (1 + (tf - 1) * 0.25);
        }
      }
      const opening = OPENING.findIndex((shape) => shape.test(entry.path));
      const from = focusPos >= 0 ? focusPos : hits.length ? Math.min(...hits) : 0;
      return { entry, score, opening: opening < 0 ? OPENING.length : opening, from };
    }).sort((a, b) => b.score - a.score || a.opening - b.opening);
    const matched = ranked.filter((item) => item.score > 0);
    for (const { entry, from } of matched.length ? matched : ranked.slice(0, 5)) if (!add(entry.path, entry.text, from)) break;
    return pieces;
  }

  return { readFolder, fromFolder, weigh };
})();

if (typeof module === "object") module.exports = folderTools;
