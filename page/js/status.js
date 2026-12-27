// The bar above the terminal: levels, meters, the foe's health, what ails you.
import { byId } from "./dom.js";
import { onRefresh } from "./state.js";

const setMeter = (id, cur, max, base) => {
  const el = byId(id);
  const r = max ? Math.max(0, Math.min(1, cur / max)) : 0;
  el.style.width = Math.round(r * 100) + "%";
  if (base === "hp")
    el.style.background = r > 0.5 ? "#3fa34d" : r > 0.25 ? "#caa53a" : "#d64f4f";
};

onRefresh((st) => {
  if (!st) return;
  const sb = byId("statusbar");
  sb.style.display = "flex";
  byId("st-cb").textContent = st.combat;
  byId("st-hp").textContent = st.hp + "/" + st.max_hp;
  byId("st-pray").textContent = (st.prayer ?? 0) + "/" + (st.prayer_max ?? 0);
  byId("st-gp").textContent = (st.coins || 0).toLocaleString();
  byId("st-loc").textContent = st.location;
  const styleTxt = st.style + (st.style === "melee" && st.stance ? "/" + st.stance : "")
    + (st.members ? " · member" : "");
  byId("st-style").textContent = styleTxt;
  byId("st-energy").textContent = (st.energy ?? 100) + "%";
  byId("st-spec").textContent = (st.spec ?? 100) + "%";
  setMeter("hpfill", st.hp, st.max_hp, "hp");
  setMeter("prayfill", st.prayer ?? 0, st.prayer_max ?? 1);
  setMeter("runfill", st.energy ?? 100, 100);
  setMeter("specfill", st.spec ?? 100, 100);
  // live enemy HP bar (only while fighting)
  const foe = byId("st-foe");
  if (st.enemy) {
    foe.style.display = "";
    byId("foe-name").textContent =
      st.enemy.name + (st.enemy.level ? " (lvl " + st.enemy.level + ")" : "");
    byId("foe-hp").textContent = st.enemy.hp + "/" + st.enemy.max;
    setMeter("foefill", st.enemy.hp, st.enemy.max);
  } else {
    foe.style.display = "none";
  }
  // live combat afflictions (poison / frozen / stat drain)
  const aff = byId("afflict");
  let h = "";
  if (st.poison > 0) h += '<span class="aff poison">☣ poison ' + st.poison + '</span>';
  if (st.frozen) h += '<span class="aff frozen">❄ frozen</span>';
  if (st.drain > 0) h += '<span class="aff drain">▼ -' + st.drain + ' stats</span>';
  aff.innerHTML = h;
});
