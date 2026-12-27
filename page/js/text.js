// Turns the game's text into elements. onlyrunes/core/term.py colours it with ANSI codes
// and marks headings, drawings and the words that can be tapped.
import { element } from "./dom.js";

const HEADING = "\ue000", MAP = "\ue001", ART = "\ue002";
const TOKEN = /\x1b\[([\d;]*)m|\ue003([^\ue004]*)\ue004([^\ue004]*)\ue004|(\ue005)|[\ue000-\ue002]|([^\x1b\ue000-\ue005]+)/g;
export const plain = (s) => s.replace(/\x1b\[[\d;]*m|\ue003[^\ue004]*\ue004[^\ue004]*\ue004|[\ue000-\ue005]/g, "");

// In the story only these colours exist; yellow, cyan and orange are for words to tap.
const TINT = { 31: "red", 91: "red", 32: "green", 92: "green", 90: "muted", 2: "muted",
  37: "bright", 97: "bright", 33: "bright", 93: "bright", "38;5;220": "bright", "38;5;154": "green" };
// A drawing keeps every colour that it was made with.
const PAINT = { 30: "#14110d", 31: "#d64f4f", 32: "#3fa34d", 33: "#caa53a", 34: "#5f8bd0", 35: "#b15bbf",
  36: "#2b8fb0", 37: "#d8cfbb", 90: "#8d8370", 91: "#ff7a6a", 92: "#7fdc6e", 93: "#ffe24a", 94: "#7ea8ff",
  95: "#ff7bd5", 96: "#59e0ff", 97: "#ffffff", "38;5;220": "#ffd700", "38;5;208": "#ff8700",
  "38;5;130": "#b0703a", "38;5;141": "#af87ff", "38;5;154": "#afff00", "38;5;44": "#00d7d7" };

let known = new Set();                      // the first words of commands
export const setCommands = (verbs) => { known = new Set(verbs); };

export const linkTo = (words, kind, target) => {
  const link = element("span", "link " + kind);
  link.append(element("i", "", words));
  link.dataset.to = target; link.tabIndex = 0; link.setAttribute("role", "button");
  return link;
};

// a command in quotes, such as 'goto bank', can be tapped too
const QUOTED = /(?<![\w'])'([a-z][^'<>\n]{0,48})'(?!\w)/g;
export const addWords = (to, words) => {
  words = words.replace(/\s*  ·  \s*/g, ", ").replace(/ {2,}/g, "\u2003").replace(/ ([+-]\d)/g, "\u00a0$1");
  let from = 0;
  for (const found of words.matchAll(QUOTED)) {
    if (!known.has(found[1].split(" ")[0]) || /\.\.|…|[|\[]|\bn\b/.test(found[1])) continue;
    to.append(words.slice(from, found.index), linkTo(found[1], "go", found[1]));
    from = found.index + found[0].length;
  }
  to.append(words.slice(from));
};

// Adds one line to an element. Colours last until they are changed, so `now` keeps them.
const addLine = (to, line, now, drawing) => {
  let link = null;
  for (const [, code, kind, target, close, words] of line.matchAll(TOKEN)) {
    if (code !== undefined) {
      if (code === "" || code === "0") { now.code = ""; now.bold = false; }
      else if (code === "1") now.bold = true;
      else if (code !== "3" && code !== "4") now.code = code;
    } else if (target !== undefined) link = [kind, target];
    else if (close) link = null;
    else if (words) {
      if (link) { to.append(linkTo(words, ...link)); continue; }
      let box = to;
      if (drawing && now.code) { box = element("span"); box.style.color = PAINT[now.code] || ""; }
      else if (!drawing && (TINT[now.code] || now.bold))
        box = element(now.bold ? "strong" : "span", TINT[now.code] || "");
      if (drawing) box.append(words); else addWords(box, words);
      if (box !== to) to.append(box);
    }
  }
};

const noIndent = (line) => line.replace(/^((?:\x1b\[[\d;]*m)*) +/, "$1");
const isRule = (s) => /^\s*([=\-─═_~*·•])(\s?\1){3,}\s*$/.test(s);
const isTable = (s) => s.includes("\t");

// Lines with columns become a grid in the reading font. A line without columns among them,
// such as a hint about the one above, goes across.
const grid = (lines, now) => {
  const rows = lines.map((line) => noIndent(line).split("\t"));
  const wide = Math.max(...rows.map((r) => r.length));
  const box = element("div", "cells");
  box.style.gridTemplateColumns = `repeat(${wide - 1}, auto) minmax(min-content, 1fr)`;
  for (const row of rows) row.forEach((cell, i) => {
    const e = element("span"); addLine(e, cell.trimEnd(), now, false);
    if (i === row.length - 1 && row.length < wide) e.style.gridColumn = `${i + 1} / -1`;
    box.append(e);
  });
  return box;
};

export const drawing = (text, now = { code: "", bold: false }) => {
  const pre = element("pre", "art");
  pre.setAttribute("aria-hidden", "true");
  text.split("\n").forEach((line, i) => { if (i) pre.append("\n"); addLine(pre, line, now, true); });
  return pre;
};

// The mini-map: each line is a side, a tab and what lies there.
const map = (lines, now) => {
  const box = element("div", "map");
  for (const line of lines) {
    const [side, words, region] = line.replace(MAP, "").split("\t"), e = element("span", side);
    addLine(e, words, now, false);
    if (region) e.append(element("small", "", region));
    box.append(e);
  }
  return box;
};

// Some text from the game -> the blocks of the story.
export const blocks = (text) => {
  const out = [], now = { code: "", bold: false };
  const lines = text.replace(/\r/g, "").split("\n");
  let gap = true;
  const add = (e) => { if (gap) e.classList.add("gap"); gap = false; out.push(e); };
  const together = (i, same) => { let j = i; while (j < lines.length && same(lines[j])) j++; return j; };
  for (let i = 0; i < lines.length;) {
    const line = lines[i], words = plain(line);
    if (!words.trim() || isRule(words)) { addLine(element("p"), line, now, false); gap = true; i++; continue; }
    if (line.includes(HEADING)) { const h = element("h2"); addLine(h, line, now, true); h.textContent = words.trim(); add(h); i++; continue; }
    if (line.includes(MAP)) {
      const end = together(i, (l) => l.includes(MAP));
      add(map(lines.slice(i, end), now)); i = end; continue;
    }
    if (line.includes(ART)) {
      const end = together(i, (l) => l.includes(ART));
      const cut = lines.slice(i, end), used = cut.map(plain).filter((l) => l.trim());
      const lead = Math.min(...used.map((l) => l.match(/^ */)[0].length));
      add(drawing(cut.map((l) => trimLead(l, lead)).join("\n"), now)); i = end; continue;
    }
    if (isTable(words)) {
      let end = together(i, (l) => plain(l).trim() && !/[\ue000\ue002]/.test(l));
      while (!isTable(plain(lines[end - 1]))) end--;
      add(grid(lines.slice(i, end), now)); i = end; continue;
    }
    const p = element("p"); addLine(p, noIndent(line), now, false); add(p); i++;
  }
  return out;
};

// drop n columns from the left of a coloured line
export const trimLead = (line, n) => {
  let seen = 0;
  return line.replace(TOKEN, (all, ...parts) => {
    const words = parts[4];
    if (words === undefined || seen >= n) return all;
    const cut = Math.min(n - seen, words.length); seen += cut;
    return words.slice(cut);
  });
};
