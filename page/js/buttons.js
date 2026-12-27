// Every button on the page: what a press does, and the menu's own buttons.
import { nextPage, pageActions } from "./actions.js";
import { input, setBox, submitFromBox } from "./box.js";
import { byId, element, root } from "./dom.js";
import { showLookup } from "./lookup.js";
import { editMacro, openMacros, runMacro } from "./macros.js";
import { submitInput } from "./play.js";
import { runCommand } from "./run.js";
import { playing, state } from "./state.js";

// Touch acts on finger-down, per finger, so fast taps and several fingers
// all register. Holding a repeatable action repeats it until release, or
// until that action is no longer on screen.
const REPEAT = /^(attack|spec|chop|mine|fish|pickpocket|steal|pick|agility|farm|collect|milk|shear)\b/;
const press = (b) => {
  const ui = b.dataset.ui;
  if (ui === "more") { nextPage(); return; }
  if (ui === "menu") { input.blur(); root.classList.toggle("menu"); pageActions(); return; }
  if (ui === "keep") { toggleKeep(); return; }
  if (ui === "send") { submitFromBox(); return; }
  if (ui === "clear") { setBox(""); return; }
  if (ui === "savebtn") { editMacro(input.value); return; }
  if (ui === "macros") { if (playing()) openMacros(); return; }
  if (b.dataset.macro) { runMacro(Number(b.dataset.macro)); return; }
  if (b.dataset.fill) { setBox(b.dataset.fill + " "); return; }
  if (ui === "lookup") { if (state.game) showLookup(); return; }
  if (b.classList.contains("off")) return;
  if (b.dataset.answer) { submitInput(b.dataset.answer); return; }
  const cmd = b.dataset.cmd || b.dataset.dir;
  if (!cmd) return;
  if (cmd === "ge" && playing()) { showLookup("Items"); return; }
  root.classList.remove("menu");
  runCommand(cmd);
};
const live = (cmd) => [...document.querySelectorAll("#actions .act")]
  .some(b => b.dataset.cmd === cmd);
for (const id of ["actions", "navbar", "quickbar", "inputbar", "assist", "macrobar"]) {
  const area = byId(id);
  area.addEventListener("touchstart", (e) => {
    for (const t of e.changedTouches) {
      const b = t.target.closest && t.target.closest("button");
      if (!b || !area.contains(b)) continue;
      e.preventDefault();                  // no delayed click, zoom or callout
      const cmd = b.dataset.cmd;
      let timer = 0;
      b.classList.add("held");
      // touchend goes to the original node even if a redraw removed it
      const stop = (ev) => {
        if (![...ev.changedTouches].some(x => x.identifier === t.identifier)) return;
        clearTimeout(timer); b.classList.remove("held");
        t.target.removeEventListener("touchend", stop);
        t.target.removeEventListener("touchcancel", stop);
        // iOS allows clipboard and file access on finger-up, not finger-down
        if (b.dataset.ui === "send" && ev.type === "touchend") press(b);
      };
      t.target.addEventListener("touchend", stop);
      t.target.addEventListener("touchcancel", stop);
      if (cmd && REPEAT.test(cmd)) {
        const again = () => {
          if (!live(cmd)) return;
          runCommand(cmd); timer = setTimeout(again, 220);
        };
        timer = setTimeout(again, 450);
      }
      if (b.dataset.ui !== "send") press(b);
    }
  }, { passive: false });
  area.addEventListener("click", (e) => {  // mouse and keyboard
    const b = e.target.closest("button");
    if (b && area.contains(b)) press(b);
  });
}
byId("menuBtn").dataset.ui = "menu";
byId("sendBtn").dataset.ui = "send";
byId("clearBtn").dataset.ui = "clear";
byId("saveBtn").dataset.ui = "savebtn";
byId("macroEdit").dataset.ui = "macros";
// a mouse click on a suggestion must not take focus from the box
for (const id of ["assist", "clearBtn"])
  byId(id).addEventListener("mousedown", (e) => e.preventDefault());

// ---- the menu ----
const MENU = [["Look", "look"], ["Me", "me"], ["Stats", "stats"], ["Inventory", "inventory"],
  ["Equipment", "equipment"], ["Map", "map"], ["Quests", "quests"], ["Bestiary", "bestiary"],
  ["Collection Log", "log"], ["Slayer Task", "task"], ["Auto-fight", "auto"],
  ["Tutorial", "tutorial"], ["Help", "help"], ["Feedback", "feedback"]];
for (const [label, command] of MENU) {
  const b = element("button", "btn", label);
  b.dataset.cmd = command;
  byId("quickbar").append(b);
}
for (const [label, ui] of [["Look Up", "lookup"], ["My Buttons", "macros"], ["", "keep"]]) {
  const b = element("button", "btn", label);
  b.dataset.ui = ui;
  if (ui === "keep") b.id = "keepBtn";
  byId("quickbar").append(b);
}

// Whether the buttons stay when the keyboard opens. Kept per device, not in the save.
const KEEP = "onlyrunes_keep_buttons";
const setKeep = (on) => {
  root.classList.toggle("keep", on);
  byId("keepBtn").textContent = "Buttons while typing: " + (on ? "shown" : "hidden");
};
const toggleKeep = () => {
  const on = !root.classList.contains("keep");
  setKeep(on);
  try { localStorage.setItem(KEEP, on ? "1" : "0"); } catch (e) { /* not kept */ }
};
let kept = null;
try { kept = localStorage.getItem(KEEP); } catch (e) { /* private browsing */ }
setKeep(kept === "1");
