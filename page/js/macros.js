// The player's own buttons: one tap runs one or more commands.
// They are kept in the save (Player.macros), so 'save export' moves them.
import { pageActions } from "./actions.js";
import { drawBox, forgetFailed, input, setBox } from "./box.js";
import { byId, capital, element, root } from "./dom.js";
import { onRefresh, persist, playing, state } from "./state.js";
import { runSteps, splitSteps } from "./steps.js";
import { toEnd } from "./terminal.js";

const bar = byId("macrobar"), list = bar.querySelector(".mlist");
const panel = document.createElement("div"); panel.id = "macros";
document.body.append(panel);
const button = (text, fn, cls) => {
  const b = element("button", cls, text); b.addEventListener("click", fn); return b;
};
const all = () => state.player ? JSON.parse(state.game.web_macros(state.player)) : [];
const store = (m) => { state.game.web_macros(state.player, JSON.stringify(m)); persist(); draw(); };
let shown = "";
const draw = () => {
  const m = playing() ? all() : [];
  bar.classList.toggle("on", m.length > 0);
  const key = JSON.stringify(m);
  if (key === shown) return;      // keep buttons in place under fast fingers
  shown = key; list.textContent = "";
  m.forEach(([name], i) => {
    const b = element("button", "", name); b.dataset.macro = i; list.append(b);
  });
};
export const runMacro = (i) => {
  const m = all()[i];
  if (m && playing() && !state.animating) {
    forgetFailed();
    runSteps(m[1], m[2] === true);
  }
};
const close = () => { root.classList.remove("macros"); pageActions(); toEnd(); drawBox(); };
const show = () => {
  root.classList.remove("menu"); root.classList.add("macros");
  input.blur(); panel.scrollTop = 0;
};
export const openMacros = () => {
  const m = all(), box = element("div", "in"), top = element("div", "bar");
  top.append(element("h2", "", "My buttons"), button("New", () => editMacro(""), "go"), button("Close", close));
  box.append(top);
  if (!m.length) box.append(element("p", "", "A button runs one or more commands in order. For example: travel brimhaven, then talk duradel."));
  m.forEach(([name, steps, goOn], i) => {
    const it = element("div", "item"), row = element("div", "bar");
    it.append(element("b", "", name), element("p", "", steps.join("; ")));
    if (goOn) it.append(element("p", "goon", "Keeps going if a command fails"));
    row.append(button("Run", () => { close(); runMacro(i); }, "go"),
               button("Edit", () => editMacro(steps.join("; "), i)));
    if (i) row.append(button("Move up", () => {
      [m[i - 1], m[i]] = [m[i], m[i - 1]]; store(m); openMacros();
    }));
    const del = button("Delete", () => {
      if (del.textContent === "Delete") { del.textContent = "Tap again to delete"; return; }
      m.splice(i, 1); store(m); openMacros();
    });
    row.append(del); it.append(row); box.append(it);
  });
  panel.replaceChildren(box); show();
};
// at: which button to change; left out for a new one
export const editMacro = (text, at) => {
  if (!playing()) return;
  const m = all(), old = m[at];
  const steps = splitSteps(text);
  const box = element("div", "in"), top = element("div", "bar");
  top.append(element("h2", "", old ? "Edit button" : "New button"));
  const name = element("input"); name.maxLength = 24; name.id = "macroName";
  name.value = old ? old[0] : "";
  name.autocomplete = "off"; name.spellcheck = false;
  const cmds = element("textarea"); cmds.rows = 4; cmds.id = "macroSteps";
  cmds.value = steps.join("\n");
  cmds.placeholder = "travel brimhaven\ntalk duradel";
  cmds.spellcheck = false; cmds.setAttribute("autocapitalize", "off");
  cmds.setAttribute("autocorrect", "off");
  const last = () => { const s = splitSteps(cmds.value); const x = s[s.length - 1] || "";
    return x ? capital(x).slice(0, 24) : ""; };
    const check = element("p", "check"); check.setAttribute("role", "status");
  const look = () => {
    name.placeholder = last() || "Duradel";
    const s = splitSteps(cmds.value); let bad = "";
    for (const x of s) {          // only commands that do not exist at all
      const r = JSON.parse(state.game.web_suggest(state.player, x)).spans.find(z => z[0].trim());
      if (r && (r[1] === "bad" || (r[1] === "part" && !/\s/.test(x)))) { bad = x; break; }
    }
    check.textContent = bad ? `"${bad}" may not be a command.` : "";
  };
  cmds.addEventListener("input", look); look();
  const fails = element("select"); fails.id = "macroFails";
  for (const [v, t] of [["", "Stop there"], ["go", "Skip it and keep going"]]) {
    const o = element("option", "", t); o.value = v; fails.append(o);
  }
  fails.value = old && old[2] ? "go" : "";
  const save = () => {
    const s = splitSteps(cmds.value);
    if (!s.length) { check.textContent = "Add at least one command."; return; }
    const one = [name.value.trim() || last(), s];
    if (fails.value) one.push(true);
    if (old) m[at] = one; else m.push(one);
    store(m);
    if (state.kept === null && splitSteps(input.value).join(";") === steps.join(";")) setBox("");
    if (old) openMacros(); else close();
  };
  const l1 = element("label", "", "Name"), l2 = element("label", "", "Commands, one per line, run in order"),
        end = element("div", "bar");
  const l3 = element("label", "", "If a command fails");
  l1.append(name); l2.append(cmds); l3.append(fails);
  end.append(button("Save", save, "go"), button("Cancel", () => old ? openMacros() : close()));
  box.append(top, l2, l1, l3, check, end);
  panel.replaceChildren(box); show();
};
window.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && root.classList.contains("macros")) close();
});

onRefresh(draw);
