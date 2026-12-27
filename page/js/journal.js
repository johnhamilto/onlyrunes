// The side panel on wide screens: next goal, slayer task, crops, traps.
import { byId, escapeHtml } from "./dom.js";
import { onRefresh, state } from "./state.js";

onRefresh(() => {
  const sp = byId("sidepanel");
    if (!window.matchMedia("(min-width: 1200px)").matches) return;
  const d = JSON.parse(state.game.web_panel(state.player));
  let h = `<div class="sp-card"><h4>Next up</h4>` +
          `<div class="sp-goal">${escapeHtml(d.goal)}</div></div>`;
  h += `<div class="sp-card"><h4>Slayer</h4>`;
  if (d.task) {
    h += `<div class="row"><span>task</span><b>${escapeHtml(d.task.remaining)}` +
         `/${escapeHtml(d.task.amount)} ${escapeHtml(d.task.monster)}s</b></div>`;
  } else {
    h += `<div class="row muted"><span>no task — see a master</span></div>`;
  }
  h += `<div class="row"><span>streak</span><b>${escapeHtml(d.streak)}</b></div>` +
       `<div class="row"><span>points</span><b>${escapeHtml(d.points)}</b></div></div>`;
  if (d.patches.length) {
    h += `<div class="sp-card"><h4>Farm</h4>`;
    for (const pt of d.patches) {
      h += `<div class="row"><span>${escapeHtml(pt.crop)} · ${escapeHtml(pt.place)}</span>` +
           (pt.ready ? `<b class="good">ready!</b>`
                     : `<span class="warn">~${escapeHtml(pt.left)}</span>`) + `</div>`;
    }
    h += `</div>`;
  }
  if (d.traps.length) {
    h += `<div class="sp-card"><h4>Traps</h4>`;
    for (const t of d.traps) {
      h += `<div class="row"><span>${escapeHtml(t.creature)}</span>` +
           (t.ready ? `<b class="good">sprung!</b>`
                    : `<span class="warn">~${escapeHtml(t.left)}</span>`) + `</div>`;
    }
    h += `</div>`;
  }
  sp.innerHTML = h;
});
