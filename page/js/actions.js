// Buttons for what you can do here, or for your moves in a fight.
import { byId, escapeHtml, isTouch, root } from "./dom.js";
import { onRefresh, playing, state } from "./state.js";
import { onKeyboardMove, screen } from "./terminal.js";

const renderActions = (list) => {
  const box = byId("actions");
  const inCombat = list && list.length && /^fighting /.test(list[0].name || "");
  box.className = inCombat ? "combat" : "";
  if (!list || !list.length) { box.innerHTML = ""; box.dataset.html = ""; return; }
  const title = inCombat ? "In combat — choose your move" : "Things you can do here";
  let html = '<p class="panel-title">' + title + '</p><div class="chips">';
  for (const e of list) {
    html += '<span class="chip ' + (e.kind || "") + '"><span class="name">'
          + escapeHtml(e.name) + '</span>';
    for (const a of e.actions) {
      // the number key for each move, as onlyrunes/systems/combat/fight.py reads it
      const n = { attack: 1, eat: 2, pray: 3, flee: 4, spec: 5 }[a.cmd.split(" ")[0]];
      const key = inCombat && n
        ? '<b style="opacity:.55;margin-right:3px">' + n + '</b>' : '';
      html += '<button class="act" data-cmd="' + escapeHtml(a.cmd)
            + '">' + key + escapeHtml(a.label) + '</button>';
    }
    html += '</span>';
  }
  html += '</div>';
  if (box.dataset.html !== html || !box.firstChild) {
    box.innerHTML = html; box.dataset.html = html; actPage = 0;
  }
  pageActions();
};

// Rooms with many actions get a "More" button, not a second scroll area.
let actPage = 0;
export const pageActions = () => {
  const box = byId("actions");
  const chips = [...box.querySelectorAll(".chip")];
  const old = byId("moreBtn"); if (old) old.remove();
  chips.forEach(c => { c.style.display = ""; c.classList.remove("wide"); });
  if (!isTouch() || !chips.length || !box.offsetHeight) return;
  const cap = root.classList.contains("kb") ? 66      // one row beside the keyboard
    : Math.max(110, Math.min(230, screen.full * 0.27));
  const row = box.querySelector(".chips");
  // one row beside the keyboard is limited by width, otherwise by height
  const full = () => box.offsetHeight > cap || (root.classList.contains("kb")
    && row.scrollWidth > row.clientWidth + 1);
  if (!full()) return;
  const more = document.createElement("button");
  more.id = "moreBtn"; more.className = "btn"; more.style.display = "block";
  more.textContent = "More…"; more.dataset.ui = "more";
  row.appendChild(more);
  const pages = []; let i = 0;
  while (i < chips.length) {
    chips.forEach(c => c.style.display = "none");
    const pg = [];
    while (i < chips.length) {
      chips[i].style.display = "";
      if (full() && pg.length) { chips[i].style.display = "none"; break; }
      pg.push(chips[i++]);
    }
    if (pg.length === 1 && full()) pg[0].classList.add("wide");  // alone: may shrink
    pages.push(pg);
  }
  actPage %= pages.length;
  chips.forEach(c => c.style.display = pages[actPage].includes(c) ? "" : "none");
  more.textContent = "More " + (actPage + 1) + "/" + pages.length;
};

// Split into pages again whenever the box is shown or resized. Commands sent
// with the keyboard open redraw it while it is hidden and cannot be measured.
if (window.ResizeObserver)
  new ResizeObserver(() => pageActions()).observe(byId("actions"));
export const nextPage = () => { actPage++; pageActions(); };
onKeyboardMove(pageActions);

// ---- the button that ends an auto-fight or a repeated action ----
export const showStop = (on) => {
  const bar = byId("actions");
  if (!bar) return;
  let chip = byId("autoStopChip");
  if (on && !chip) {
    chip = document.createElement("button");
    chip.id = "autoStopChip";
    chip.className = "btn";
    chip.style.cssText = "background:#4a2326;border-color:#8a3a3e;" +
      "color:#ffd9b6;font-weight:600;margin-bottom:6px;";
    chip.textContent = "⏹ Stop";
    chip.dataset.cmd = "stop";
    bar.prepend(chip);
  } else if (!on && chip) {
    chip.remove();
  }
};

onRefresh(() => {
  renderActions(playing() ? JSON.parse(state.game.web_room_actions(state.player)) : []);
  showStop(state.autoRunning && playing());
});
