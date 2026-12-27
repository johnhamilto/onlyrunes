// The game's output: an xterm.js terminal that only shows text.
import { byId, isMobile, isTouch, root, touchQuery } from "./dom.js";

const PROMPT = "\x1b[92m\x1b[1m> \x1b[0m";
export const ANSI = /\x1b\[[0-9;]*m/g;

// load JuliaMono first so xterm measures it correctly (fine braille dots)
try {
  await Promise.all([document.fonts.load("14px JuliaMono"), document.fonts.load("12px JuliaMono")]);
} catch (e) { /* the fallback font will do */ }

export const term = new Terminal({
  fontFamily: "'JuliaMono', ui-monospace, Menlo, Consolas, monospace",
  fontSize: isMobile || isTouch() ? (window.innerWidth < 430 ? 11 : 12) : 14, convertEol: false,
  disableStdin: true,        // read-only: input comes from the box + buttons
  cursorBlink: false, cursorStyle: "bar", cursorInactiveStyle: "none",
  theme: {
    background: "#14161b", foreground: "#c8cdd6", cursor: "#14161b",
    black: "#14161b", red: "#d64f4f", green: "#3fa34d", yellow: "#caa53a",
    blue: "#4a78c0", magenta: "#b15bbf", cyan: "#2b8fb0", white: "#c8cdd6",
    brightBlack: "#8b93a0", brightRed: "#ff6a6a", brightGreen: "#6ee36e",
    brightYellow: "#ffe24a", brightBlue: "#6a9bff", brightMagenta: "#ff7bd5",
    brightCyan: "#59e0ff", brightWhite: "#ffffff"
  }
});
const fit = new FitAddon.FitAddon();
term.loadAddon(fit);
term.open(byId("terminal"));
fit.fit();

// Keep the newest output in view unless the player has scrolled up to read.
export const view = { follow: true };
export const toEnd = () => term.write("", () => { if (view.follow) term.scrollToBottom(); });
const refit = () => {
  try { fit.fit(); if (isTouch()) toEnd(); } catch (e) { /* hidden: nothing to measure */ }
};

// follow the visual viewport so the on-screen keyboard shrinks the layout
// instead of covering it
const keyboardMoved = [];
export const screen = { full: 0 };     // the height without the keyboard
let fullW = 0;
const syncViewport = () => {
  const vv = window.visualViewport;
  if (!vv || vv.scale > 1.01) return;
  if (vv.width !== fullW) { fullW = vv.width; screen.full = 0; }
  screen.full = Math.max(screen.full, vv.height);
  root.style.setProperty("--vh", vv.height + "px");
  root.style.setProperty("--vtop", vv.offsetTop + "px");
  const was = root.classList.contains("kb");
  root.classList.toggle("kb", document.activeElement === byId("cmdInput")
    && vv.height < screen.full - 120);
  if (was !== root.classList.contains("kb")) setTimeout(() => keyboardMoved.forEach((fn) => fn()));
};
if (window.visualViewport) {
  window.visualViewport.addEventListener("resize", syncViewport);
  window.visualViewport.addEventListener("scroll", syncViewport);
}
syncViewport();
export const onKeyboardMove = (fn) => keyboardMoved.push(fn);
touchQuery.addEventListener("change", refit);
if (window.ResizeObserver)
  new ResizeObserver(() => { if (isTouch()) refit(); }).observe(byId("terminal"));
if (isTouch() && term.textarea) term.textarea.disabled = true;  // no keyboard on tap

// xterm drags 1:1 with the finger but has no momentum; add it
(() => {
  const el = byId("terminal");
  let y = 0, t = 0, v = 0, raf = 0;
  const atEnd = () => { const b = term.buffer.active; return b.viewportY >= b.baseY; };
  const settle = () => setTimeout(() => { view.follow = atEnd(); }, 50);
  // a resize makes xterm emit a late scroll event that pulls the view back
  el.querySelector(".xterm-viewport").addEventListener("scroll", () => {
    if (isTouch() && view.follow) requestAnimationFrame(() => { if (view.follow && !atEnd()) term.scrollToBottom(); });
  });
  el.addEventListener("wheel", () => { view.follow = false; settle(); }, { passive: true });
  el.addEventListener("touchstart", (e) => {
    if (isTouch()) {
      // no mouse events from this touch, or xterm selects text while scrolling
      if (e.cancelable) e.preventDefault();
      byId("cmdInput").blur();
    }
    cancelAnimationFrame(raf); v = 0; y = e.touches[0].clientY; t = e.timeStamp;
  }, { passive: false, capture: true });
  el.addEventListener("touchmove", (e) => {
    const ny = e.touches[0].clientY, dt = Math.max(1, e.timeStamp - t);
    view.follow = false;
    v = 0.6 * v + 0.4 * (y - ny) / dt; y = ny; t = e.timeStamp;
  }, { passive: true, capture: true });
  el.addEventListener("touchend", (e) => {
    if (e.timeStamp - t > 60 || !v) { settle(); return; }
    const vp = el.querySelector(".xterm-viewport"); let last = performance.now(), pos = vp.scrollTop;
    const glide = (now) => {
      pos += v * (now - last); v *= Math.exp(-(now - last) / 325); last = now;
      vp.scrollTop = pos;
      if (Math.abs(v) > 0.02) raf = requestAnimationFrame(glide); else settle();
    };
    raf = requestAnimationFrame(glide);
  }, { passive: true, capture: true });
})();
window.addEventListener("resize", refit);
window.addEventListener("orientationchange", () => setTimeout(refit, 300));
if (window.visualViewport) window.visualViewport.addEventListener("resize", refit);

// The engine formats for 78 columns. Break longer lines at spaces and trim
// rules, instead of letting the terminal split words.
const wrapLine = (line) => {
  const cols = term.cols, raw = line.replace(ANSI, "");
  if (raw.length <= cols && !(cols < 78 && / {13}/.test(raw))) return line;
  line = line.replace(/ +((?:\x1b\[[0-9;]*m)*)$/, "$1");
  const plain = raw.trimEnd();
  const centred = / $/.test(raw) && /^ {13}/.test(raw);
  if (centred && plain.trim().length <= cols)
    return " ".repeat((cols - plain.trim().length) >> 1)
      + line.replace(/^((?:\x1b\[[0-9;]*m)*) +/, "$1");
  if (plain.length <= cols) return line;
  if (/^\s*([=\-─═_])\1+\s*$/.test(plain)) {
    let n = 0;
    return line.replace(/\x1b\[[0-9;]*m|[^]/g, (c) => c.length > 1 ? c : n++ < cols ? c : "");
  }
  const lead = plain.match(/^ */)[0].length;
  const pad = " ".repeat(Math.min(lead, 6));
  let out = "", col = 0;
  for (const tok of line.match(/(?:\x1b\[[0-9;]*m)+|[^\S\x1b]+|[^\s\x1b]+/g) || []) {
    if (tok[0] === "\x1b") { out += tok; continue; }
    if (col + tok.length > cols && col > pad.length) {
      out += "\n" + pad; col = pad.length;
      if (!tok.trim()) continue;
    }
    out += tok; col += tok.length;
  }
  return out;
};
// rejoin prose the engine broke at 78 columns when the screen is narrower
const unfill = (s) => term.cols >= 78 ? s
  : s.replace(/^([^\s\x1b][^\n\x1b]{54,})\n(?=[a-z('"])/gm, "$1 ");
export const write = (s) => term.write(unfill(String(s)).split("\n").map(wrapLine).join("\n").replace(/\n/g, "\r\n"));
export const prompt = () => term.write(PROMPT);
export const echo = (command) => { view.follow = true; term.write(command + "\r\n"); };
