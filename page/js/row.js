// The row above the command line: what you can do next, or what can follow while you type.
import { input, onDraw, onTab, setBox, submitFromBox, typed } from "./box.js";
import { byId, element } from "./dom.js";
import { retire, toEnd } from "./log.js";
import { macroNames, runMacro } from "./macros.js";
import { submitInput } from "./play.js";
import { runCommand } from "./run.js";
import { onRefresh, playing, state } from "./state.js";

const row = byId("row");
let chosen = null;                // the word in the story that the row is about

// ---- what is in the row: {text, cmd, kind, fill, answer, macro, hint, cls} ----
const ALWAYS = ["look", "inventory", "spells", "me", "help"].map((cmd) => ({ text: cmd, cmd }));
const ANSWERS = { load: [["load it", "yes"], ["start a new game", "no"]], import: [["choose a file", "file"], ["cancel", "cancel"]] };
const groups = () => JSON.parse(state.game.web_room_actions(state.player));
const offers = (group) => group.actions.map((a) => ({ ...a, kind: /^(eat|drink) /.test(a.cmd) ? "item" : group.kind }));

const once = (list) => list.filter((one, i) => !one.cmd || list.findIndex((x) => x.cmd === one.cmd) === i);
const forRoom = () => once([
  ...macroNames().map((name, i) => ({ text: name, macro: i, cls: "own" })),
  ...state.exits.map((way) => ({ text: way, cmd: way })),
  ...groups().map((group) => offers(group)[0]),
  ...ALWAYS,
]);
const forTyping = () => {
  const { suggest, hint, ready, from } = typed();
  const note = hint ? [{ hint }] : [];
  const list = suggest.map(([fill, label, usable]) => ({ text: label, fill, from, cls: usable ? "" : "no" }));
  const go = ready ? [{ text: "go", go: true, cls: "go" }] : [];
  return list.length > 3 ? [...go, ...list, ...note] : [...go, ...note, ...list];
};
const contents = () => {
  if (ANSWERS[state.mode]) return ANSWERS[state.mode].map(([text, answer]) => ({ text, answer }));
  if (!playing()) return [];
  if (input.value.trim()) return forTyping();
  if (chosen) return chosen.offers;
  // on a journey the places go by too fast to use what they offer
  if (state.autoRunning && state.steady) return [{ text: "stop", cmd: "stop", cls: "red" }];
  const now = state.inCombat || state.contest ? offers(groups()[0]) : forRoom();
  return state.autoRunning ? [{ text: "stop", cmd: "stop", cls: "red" }, ...now] : now;
};

// ---- drawing it ----
const draw1 = (one) => {
  if (one.hint) return element("span", "hint", one.hint);
  const b = element("button", one.cls || "");
  const [verb, ...rest] = one.text.split(" ");
  if (one.from && one.text.startsWith(one.from)) b.append(element("span", "typed", one.from), one.text.slice(one.from.length));
  else if (one.kind && rest.length && !one.text.includes("(")) b.append(verb + " ", element("span", one.kind, rest.join(" ")));
  else b.append(one.text);
  b.does = one;
  return b;
};
let drawn = "";
let cycle = null;                 // while Tab goes through the row (below)
const fade = () => row.classList.toggle("more", row.scrollLeft + row.clientWidth < row.scrollWidth - 4);
row.addEventListener("scroll", fade, { passive: true });
window.addEventListener("resize", fade);
const ASKS = { name: "Type your name", import: "Paste your save code" };
export const drawRow = () => {
  if (cycle && input.value !== cycle.value) cycle = null;
  if (cycle) { drawCycle(); return; }
  input.placeholder = ASKS[state.mode] || "Type a command";
  if (input.value.trim()) chosen = null;
  row.querySelector(".picked")?.classList.remove("picked");
  const list = contents(), key = JSON.stringify(list);
  if (key !== drawn) {                      // else keep the words in place under fast fingers
    const inside = row.contains(document.activeElement);
    drawn = key;
    row.replaceChildren(...list.map(draw1));
    row.scrollLeft = 0; row.scrollTop = 0;
    if (inside) (row.querySelector("button") || input).focus();
  }
  fade();
  document.querySelectorAll(".link.on").forEach((e) => e.classList.remove("on"));
  if (chosen) chosen.link.classList.add("on");
  toEnd();                                  // the row may have grown
};
// ---- Tab goes through what is in the row, and fills in each word without a space ----
// cycle: { words: [button], at, typed: what was in the box before, value: what is in it now }
const says = (b) => (b.does.fill ?? b.does.cmd ?? "").trimEnd();
const drawCycle = () => {
  cycle.words.forEach((b, i) => b.classList.toggle("picked", i === cycle.at));
  cycle.words[cycle.at].scrollIntoView({ block: "nearest", inline: "center" });
  row.querySelector(".hint")?.remove();
  const { hint } = typed();
  if (hint) row.append(element("span", "hint", hint));
  fade();
};
onTab((step) => {
  if (!cycle) {
    const words = [...row.querySelectorAll("button")].filter(says);
    if (step < 1 || !playing()) return false;
    if (!words.length) return !!input.value;
    cycle = { words, at: -1, typed: input.value };
  }
  cycle.at = step ? cycle.at + step : -1;
  if (cycle.at === cycle.words.length) cycle.at = 0;
  if (cycle.at < 0) { const before = cycle.typed; cycle = null; drawn = ""; setBox(before); return true; }
  cycle.value = says(cycle.words[cycle.at]);
  setBox(cycle.value);
  return true;
});
const choose = (link, list) => { chosen = link && { link, offers: list }; drawRow(); };

// ---- doing what a word says ----
const does = (one) => {
  if (one.answer) submitInput(one.answer);
  else if (one.go) submitFromBox();
  else if (one.macro !== undefined) runMacro(one.macro);
  else if (one.fill !== undefined) complete(one);
  else { chosen = null; runCommand(one.cmd); }
};
// Fill in a completion; run it if nothing can follow.
const complete = (one) => {
  setBox(one.fill.trimEnd() + " ");
  const { suggest, ready } = typed();
  if (ready && !suggest.length) submitFromBox(); else input.focus();
};

export const follow = (link) => {
  const to = link.dataset.to;
  if (link.classList.contains("old") || !playing()) return;
  if (chosen && chosen.link === link) { choose(null); return; }
  let list;
  if (/^(item|spell):/.test(to)) list = JSON.parse(state.game.web_offers(state.player, to.replace(/^item:/, ""))).map((a) => ({ ...a, kind: "item" }));
  else if (to.startsWith("here:")) {
    const group = state.inCombat ? null : groups().find((g) => g.name === to.slice(5));
    if (!group && state.inCombat) return;
    if (!group) { retire(link); return; }
    list = offers(group);
  } else list = [{ cmd: to.replace(/^way:/, "") }];
  if (state.kept || !input.value.trim()) setBox("");
  if (list.length > 1) { setBox(""); choose(link, list); } else { chosen = null; runCommand(list[0].cmd); }
};
export const unchoose = () => { if (chosen) choose(null); };

// ---- taps: on finger-up, for every finger, and held words repeat ----
const REPEAT = /^(attack|spec|chop|mine|fish|pickpocket|steal|pick|agility|farm|collect|milk|shear|next)\b/;
const offered = (cmd) => [...row.children].find((b) => b.does && b.does.cmd === cmd);
const fingers = new Map();
const forget = (id) => {
  const f = fingers.get(id);
  if (f) { clearTimeout(f.timer); f.button.classList.remove("held"); fingers.delete(id); }
  return f;
};
row.addEventListener("pointerdown", (e) => {
  const button = e.target.closest("button");
  if (!button || e.button) return;
  const f = { button, x: e.clientX, y: e.clientY, repeated: false, timer: 0 };
  button.classList.add("held");
  fingers.set(e.pointerId, f);
  const cmd = button.does.cmd;
  if (!cmd || !REPEAT.test(cmd)) return;
  const again = () => {
    const still = offered(cmd);
    if (!still) { forget(e.pointerId); return; }
    if (still !== f.button) { f.button = still; still.classList.add("held"); }
    f.repeated = true; does(still.does);
    f.timer = setTimeout(again, 260);
  };
  f.timer = setTimeout(again, 450);
});
window.addEventListener("pointermove", (e) => {
  const f = fingers.get(e.pointerId);
  if (f && !f.repeated && Math.hypot(e.clientX - f.x, e.clientY - f.y) > 10) forget(e.pointerId);
}, { passive: true });
window.addEventListener("pointerup", (e) => {
  const f = forget(e.pointerId);
  if (f && !f.repeated) does(f.button.does);
});
window.addEventListener("pointercancel", (e) => forget(e.pointerId));
row.addEventListener("contextmenu", (e) => e.preventDefault());
row.addEventListener("mousedown", (e) => e.preventDefault());        // keep the keyboard open
// from a keyboard or a script: a click without a pointer
row.addEventListener("click", (e) => {
  const button = e.target.closest("button");
  if (button && e.detail === 0) does(button.does);
});
row.addEventListener("keydown", (e) => {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
  if (step) {
    const all = [...row.querySelectorAll("button")], to = all[all.indexOf(document.activeElement) + step];
    e.preventDefault(); if (to) to.focus();
  } else if (e.key === "Escape") input.focus();
});

onRefresh((st) => {
  state.exits = (st && st.exits) || [];
  if (chosen && !chosen.link.isConnected) chosen = null;
  drawRow();
});
onDraw(drawRow);
