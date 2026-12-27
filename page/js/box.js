// The command box: colouring, suggestions, history and its keys.
import { byId, element, isTouch, panelOpen } from "./dom.js";
import { submitInput } from "./play.js";
import { onRefresh, playing, state } from "./state.js";
import { runSteps, splitSteps } from "./steps.js";

export const input = byId("cmdInput");
let history = [], place = -1, draft = "";
const remember = (t) => {
  if (t && history[history.length - 1] !== t) history.push(t);
  if (history.length > 100) history.shift();
  place = -1; draft = "";
};
export const submitFromBox = () => {
  const v = input.value;
  const t = v.trim();
  if (playing() && t.includes(";") && !/^button\s/i.test(t)) {        // several commands in one line
    if (state.animating) return;
    remember(t); state.kept = null; setBox("");
    const steps = splitSteps(t);
    runSteps(steps).then((at) => {   // stopped early: keep what is left to do
      if (at < steps.length && !input.value) { state.kept = steps.slice(at).join("; "); setBox(state.kept); }
    });
    return;
  }
  if (!submitInput(v)) return;       // not taken (an animation is playing): keep it
  remember(t);
  // a failed command stays in the box to be fixed, until another one is run
  state.kept = state.lastFailed ? t : null;
  setBox(state.kept || "");
  if (!isTouch() || document.activeElement === input) input.focus();
};
// ---- coloring, suggestions and preview (onlyrunes/web/suggest.py) ----
const NOTHING = { spans: [], suggest: [], hint: "", ghost: "" };
let now = NOTHING, after = () => {};
export const onDraw = (fn) => { after = fn; };
// What the row needs to know: what can follow, and whether the line can be sent as it is.
export const typed = () => {
  const v = input.value, whole = now.spans.length && !now.spans.some(([, kind]) => kind === "bad" || kind === "part");
  return { suggest: now.suggest, hint: now.hint, ready: v.includes(";") || !!whole,
    from: v.toLowerCase().split(" ").pop() };
};
const viewRoom = () => {
  const c = getComputedStyle(byId("cmdView"));
  return byId("cmdView").clientWidth
    - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight);
};
// Follow the input when a long command scrolls sideways. If the browser does not
// report that scroll position, show the input's own uncolored text.
const alignBox = () => {
  const line = document.querySelector("#cmdView > div");
  if (!line) return;
  const over = line.offsetWidth > viewRoom() + 1;
  const atEnd = document.activeElement === input
    && input.selectionStart === input.value.length;
  // a filled-in suggestion moves the caret but does not scroll to it
  if (over && atEnd && !input.scrollLeft) input.scrollLeft = input.scrollWidth;
  const x = input.scrollLeft;
  line.style.transform = x ? `translateX(${-x}px)` : "";
  byId("cmdWrap").classList.toggle("plain", over && atEnd && !x);
};
export const drawBox = () => {
  const v = input.value, view = byId("cmdView");
  now = { ...NOTHING, spans: [[v, ""]] };
  if (playing() && v.trim()) {
    try { now = JSON.parse(state.game.web_suggest(state.player, v)); } catch (e) { console.error(e); }
  }
  byId("command").classList.toggle("has", !!v);
  const line = element("div");
  for (const [text, kind] of [...now.spans, [now.ghost, "ghost"]]) line.append(element("span", kind, text));
  view.replaceChildren(line);
  if (line.offsetWidth > viewRoom()) line.lastChild.textContent = "";
  alignBox(); requestAnimationFrame(alignBox);
  after();
};
export const setBox = (v) => {
  input.value = v;
  if (document.activeElement === input) input.setSelectionRange(v.length, v.length);
  drawBox();
};
input.addEventListener("input", drawBox);
input.addEventListener("scroll", alignBox);
document.addEventListener("selectionchange", alignBox);
input.addEventListener("focus", drawBox);
input.addEventListener("blur", drawBox);
window.addEventListener("resize", drawBox);
// a command that was left in the box because it failed, once you have moved on
export const forgetFailed = () => {
  if (state.kept && input.value.trim() === state.kept) setBox("");
  state.kept = null;
};

const boxKey = (e) => {
  // in combat, 1-5 fire attack/eat/pray/flee/spec (not while typing a command)
  if (state.inCombat && /^[1-5]$/.test(e.key)
      && (input.value === "" || document.activeElement !== input)) {
    e.preventDefault(); submitInput(e.key); return;
  }
  if (e.key === "Enter") { e.preventDefault(); submitFromBox(); }
  else if (e.key === "Tab" && !e.shiftKey) {       // take the first completion, else go to the row
    e.preventDefault();
    if (now.suggest.length && input.value.trim()) setBox(now.suggest[0][0].trimEnd() + " ");
    else byId("row").querySelector("button")?.focus();
  }
  else if (e.key === "Escape" && input.value) { setBox(""); }
  else if (e.key === "ArrowRight" && now.ghost
           && input.selectionStart === input.value.length) {
    e.preventDefault(); setBox(input.value + now.ghost + " ");
  }
  else if (e.key === "ArrowUp") {
    e.preventDefault();
    if (!history.length) return;
    if (place === -1) { draft = input.value; place = history.length; }
    if (place > 0) place--;
    setBox(history[place] || "");
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    if (place === -1) return;
    place++;
    if (place >= history.length) { place = -1; setBox(draft); }
    else setBox(history[place]);
  }
};
input.addEventListener("keydown", boxKey);
// Keys also work while the box is not focused. Players such as IdleDeck send held
// keys to the focused element, which is the page itself when the keyboard is down.
window.addEventListener("keydown", (e) => {
  const on = e.target;
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey
      || panelOpen()
      || !/^([1-5]|Enter|ArrowUp|ArrowDown)$/.test(e.key)) return;
  if (on && on.closest && (on.closest("input, textarea, select")
      || (e.isTrusted && on.closest("button, a")))) return;
  if (e.isTrusted && /^Arrow/.test(e.key)) return;    // leave page scrolling alone
  boxKey(e);
});
if (!isTouch()) input.focus();
// with a keyboard, typing always goes to the command line
window.addEventListener("keydown", (e) => {
  if (e.key.length === 1 && e.key !== " " && !e.ctrlKey && !e.metaKey && !e.altKey && !panelOpen()
      && !isTouch() && document.activeElement !== input) input.focus();
}, { capture: true });
byId("clearBtn").addEventListener("click", () => { setBox(""); input.focus(); });

onRefresh(drawBox);
