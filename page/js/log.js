// The story: newest at the bottom, and it stays there unless you scroll up to read.
import { byId, element } from "./dom.js";
import { blocks } from "./text.js";
import { onViewport } from "./viewport.js";

const log = byId("log");
const KEEP = 400;                 // blocks; older ones go
let follow = true;
let said = null;                  // the command that the newest text answers

export const toEnd = () => { if (follow) log.scrollTop = log.scrollHeight; };
let last = 0;
let byHand = false;
for (const kind of ["wheel", "touchmove", "pointerdown", "keydown"])
  log.addEventListener(kind, () => { byHand = true; }, { passive: true });
log.addEventListener("scroll", () => {
  const atEnd = log.scrollTop + log.clientHeight >= log.scrollHeight - 24;
  // The browser also moves the story, when the row or the strip above it changes height.
  // Only a hand on it counts as wanting to read further up.
  if (atEnd) follow = true; else if (byHand && log.scrollTop < last) follow = false;
  last = log.scrollTop;
  log.classList.toggle("below", !atEnd);
}, { passive: true });

// a drawing never wraps: its letters shrink until its widest line fits
const fitArt = (pre) => {
  pre.style.fontSize = "";
  const wide = pre.scrollWidth, room = pre.clientWidth;
  if (wide > room && room)
    pre.style.fontSize = Math.max(4, 14 * room / wide * 0.995) + "px";
};
const refit = () => { log.querySelectorAll("pre.art").forEach(fitArt); toEnd(); };
onViewport(toEnd);
let width = 0;
new ResizeObserver(() => {
  if (log.clientWidth !== width) { width = log.clientWidth; refit(); } else toEnd();
}).observe(log);
if (document.fonts) document.fonts.ready.then(refit);

export const append = (...elements) => {
  log.append(...elements);
  elements.forEach((e) => { if (e.matches("pre.art")) fitArt(e); });
  while (log.children.length > KEEP) log.firstChild.remove();
  toEnd();
};
export const write = (text) => append(...blocks(String(text)));
export const echo = (command) => {
  follow = true; byHand = false;
  said?.classList.remove("now");
  said = element("p", "said now", command);   // empty when Enter alone repeats an action
  append(said);
};
// A long list, such as 'help', is read from its start. Anything that nearly fits ends at the
// bottom: how much room there is changes with the row, and the line shows where to start.
export const fromStart = () => {
  if (!follow || !said?.isConnected) return;
  const top = said.offsetTop - log.offsetTop - 6;
  if (log.scrollHeight - top > log.clientHeight * 1.5) { log.scrollTop = top; follow = false; }
};
// Words about a place mean nothing once you have left it. After a journey of several
// rooms, only what follows the last room's name is about where you are.
export const inPlace = (place) => {
  const here = [...log.querySelectorAll("h2")].reverse().find((h) => h.textContent === place);
  for (const link of log.querySelectorAll(".link:not(.old)")) {
    if (!/^(here|way):/.test(link.dataset.to)) continue;
    link.dataset.room ||= here && here.compareDocumentPosition(link) & 4 ? place : "?";
    if (link.dataset.room !== place) retire(link);
  }
};
export const retire = (link) => {
  link.classList.add("old"); link.removeAttribute("tabindex"); link.removeAttribute("role");
};
