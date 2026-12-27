// The Look Up panel: items and prices, monsters, how to train each skill.
// The data comes from the running game (onlyrunes/web/lookup.py).
import { asPanel, byId, capital, escapeHtml, isTouch, number, root, showPanel } from "./dom.js";
import { addPanel } from "./play.js";
import { runCommand } from "./run.js";
import { playing, state } from "./state.js";

let DATA = null;
const CATS = { "": "All items", own: "Carrying", w: "Weapons and ammo", a: "Armour", f: "Food and potions",
  r: "Runes", t: "Tools", s: "Seeds", m: "Materials and other" };
const FOES = { "": "All monsters", t: "Turael's tasks", v: "Vannaka's tasks", d: "Duradel's tasks", b: "Bosses" };
const panel = asPanel("lookup", "Look up");
const options = (o) => Object.entries(o).map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
panel.innerHTML = `<div class="top"><div class="tabs">${["Items", "Monsters", "Skills"].map((n) =>
    `<button data-tab="${n}">${n}</button>`).join("")}<button class="close">Close</button></div>
  <input type="search" placeholder="Search items" aria-label="Search items" autocapitalize="off"
    autocorrect="off" autocomplete="off" spellcheck="false">
  <select class="cat" aria-label="Category"></select>
  <select class="sort" aria-label="Sort"></select>
  <span class="coins"></span><span class="say" role="status"></span></div><div class="list"></div>`;
const el = (s) => panel.querySelector(s);
const save = () => state.player ? JSON.parse(state.game.player_to_json(state.player)) : {};
const pack = () => save().inventory || {};
const atGE = () => playing()
  && state.place === "Grand Exchange";
let openItem = "";
const details = ([name, price, , , info], have, coins) => {
  const lines = (info ? info.split("|") : []).map((l) => `<p>${escapeHtml(l)}</p>`).join("");
  const shop = `<p>Shops pay ${number(Math.max(1, Math.floor(price * 0.4)))}</p>`;
  const mine = (save().owned || []).includes(name) && !/Nobody sells/.test(info || "");
  const buy = !mine ? ["<p>You can buy this here after you have found or made one.</p>"] : [1, 10, 100].map((n) =>
    `<button data-t="buy" data-n="${n}"${coins < price * n ? " disabled" : ""}>Buy ${n}</button>`);
  const sell = [`<button data-t="sell" data-n="1"${have ? "" : " disabled"}>Sell 1</button>`,
    `<button data-t="sell" data-n="${have}"${have ? "" : " disabled"}>Sell all</button>`];
  return `<div class="more">${lines}${shop}` + (atGE()
    ? `<div class="trade">${buy.join("")}${sell.join("")}</div></div>`
    : "<p>Trade this at the Grand Exchange.</p></div>");
};
let tab = "Items";
const chosen = { Items: "", Monsters: "", Skills: "slayer" };
const setTab = (name) => {
  tab = name; openItem = "";
  panel.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.tab === tab));
  el(".cat").innerHTML = options(tab === "Items" ? CATS : tab === "Monsters" ? FOES
    : Object.fromEntries(Object.keys(DATA.skills).sort().map((k) => [k, capital(k)])));
  el(".cat").value = chosen[tab];
  el(".sort").innerHTML = options(tab === "Items"
    ? { name: "Name", low: "Price: low first", high: "Price: high first" }
    : tab === "Monsters" ? { low: "Level: low first", high: "Level: high first", name: "Name" }
    : { low: "Level: low first", high: "Best XP first" });
  el("input").value = "";
  el("input").placeholder = tab === "Items" ? "Search items" : tab === "Monsters" ? "Search name, place or drop" : "Search this skill";
  draw();
  note(tab === "Items" ? (atGE() ? "Tap an item. You pay the price shown, and get 40% of it when you sell."
      : `${DATA.items.length} items. Prices are Grand Exchange prices.`)
    : tab === "Monsters" ? `${DATA.monsters.length} monsters. Quest and arena fights are left out.`
    : "XP is for one successful action.");
};
const words = () => el("input").value.toLowerCase().split(/\s+/).filter(Boolean);
const row = (key, name, small, right, open, extra) =>
  `<button class="row" data-item="${escapeHtml(key)}" aria-expanded="${open}"><b>${escapeHtml(name)}<small>${escapeHtml(small)}</small></b>`
  + `<i>${escapeHtml(right)}</i></button>` + (open ? extra() : "");
const para = (info) => info ? info.split("|").map((l) => `<p>${escapeHtml(l)}</p>`).join("") : "";
const drawFoes = () => {
  const cat = el(".cat").value, sort = el(".sort").value, w = words();
  const hits = DATA.monsters.filter((x) => (!cat || x[2].includes(cat))
    && w.every((q) => (x[0] + " " + x[4]).toLowerCase().includes(q)));
  if (sort === "high") hits.reverse();
  if (sort === "name") hits.sort((a, b) => a[0] < b[0] ? -1 : 1);
  return hits.map((x) => row(x[0], x[0], [x[2].includes("b") ? "boss" : "", x[3] ? "members" : ""].filter(Boolean).join(", "),
    "Lvl " + x[1], x[0] === openItem, () => `<div class="more">${para(x[4])}</div>`)).join("");
};
// same level curve as the game
const levelOf = (xp) => {
  let sum = 0, l = 1;
  while (l < 99) { sum += Math.floor(l + 300 * 2 ** (l / 7)); if (Math.floor(sum / 4) > xp) break; l++; }
  return l;
};
const drawSkill = () => {
  const skill = el(".cat").value, [notes, all] = DATA.skills[skill], w = words(), xp = save().skills || {};
  const mine = skill.split(", ").map((k) => [k, levelOf(xp[k] || 0)]), level = mine[0][1];
  const can = all.filter((x) => x[0] <= level);
  const best = can.length ? Math.max(...can.map((x) => x[2])) : 0;
  const hits = all.filter((x) => w.every((q) => x.join(" ").toLowerCase().includes(q)));
  if (el(".sort").value === "high") hits.sort((a, b) => b[2] - a[2]);
  return `<div class="more"><p><b>${mine.map(([k, l]) => `Your ${k} level: ${l}`).join("<br>")}</b></p>`
    + notes.map((n) => `<p>${escapeHtml(n)}</p>`).join("") + "</div>"
    + hits.map((x) => `<div class="row way${x[0] > level ? " locked" : ""}"><b>${escapeHtml(x[1])}`
      + (x[0] <= level && x[2] === best ? "<em>Most XP at your level</em>" : "")
      + (x[3] ? `<small>${escapeHtml(x[3])}</small>` : "") + `</b><i>Lvl ${x[0]}<br>${number(x[2])} XP</i></div>`).join("");
};
const draw = (keep) => {
  if (tab === "Items") { drawItems(keep); return; }
  const list = el(".list"), top = list.scrollTop;
  el(".coins").textContent = "";
  list.innerHTML = (tab === "Monsters" ? drawFoes() : drawSkill()) || "<p>Nothing matches.</p>";
  list.scrollTop = keep ? top : 0;
};
const drawItems = (keep) => {
  const inv = pack(), coins = inv.coins || 0, list = el(".list"), top = list.scrollTop;
  const w = words(), cat = el(".cat").value, sort = el(".sort").value;
  const hits = DATA.items.filter((i) => (!cat || (cat === "own" ? inv[i[0]] : i[2] === cat))
    && w.every((q) => i[0].includes(q)));
  if (sort !== "name") hits.sort((a, b) => sort === "low" ? a[1] - b[1] : b[1] - a[1]);
  el(".coins").textContent = number(coins) + " gp";
  list.innerHTML = hits.map((i) => {
    const have = inv[i[0]] || 0, open = i[0] === openItem;
    return `<button class="row" data-item="${escapeHtml(i[0])}" aria-expanded="${open}"><b>${escapeHtml(i[0])}`
      + `<small>${[have ? "have " + number(have) : "", i[3] ? "members" : ""].filter(Boolean).join(", ")}</small></b>`
      + `<i>${number(i[1])}</i></button>` + (open ? details(i, have, coins) : "");
  }).join("") || "<p>No items match.</p>";
  list.scrollTop = keep ? top : 0;
};
const note = (s) => { el(".say").textContent = s; };
export const showLookup = (name) => {
  if (!DATA) DATA = JSON.parse(state.game.web_lookup());
  showPanel("lookup", true);
  byId("cmdInput").blur();
  if (name || !el(".cat").options.length) setTab(name || tab); else draw(true);
};
const hideItems = () => { el("input").blur(); showPanel("lookup", false); if (!isTouch()) byId("cmdInput").focus(); };
el("input").addEventListener("input", () => draw());
el("input").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.blur(); });
el(".cat").addEventListener("change", (e) => { chosen[tab] = e.target.value; draw(); });
el(".sort").addEventListener("change", () => draw());
el(".tabs").addEventListener("click", (e) => { const n = e.target.dataset.tab; if (n) setTab(n); });
el(".close").addEventListener("click", hideItems);
el(".list").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.item) {
    openItem = openItem === b.dataset.item ? "" : b.dataset.item; draw(true); return;
  }
  if (!atGE()) { drawItems(true); return; }
  const n = Number(b.dataset.n), before = pack()[openItem] || 0;
  runCommand(`ge ${b.dataset.t} ${openItem} ${n}`);
  const change = (pack()[openItem] || 0) - before, price = DATA.items.find((i) => i[0] === openItem)[1];
  note(change ? `${change > 0 ? "Bought" : "Sold"} ${number(Math.abs(change))} ${openItem} for ${number(Math.abs(change) * price)}.`
    : "The trade did not go through. Close this list to see why.");
  drawItems(true);
});
window.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && root.classList.contains("lookup")) hideItems();
});

addPanel("lookup", (words) => {
  const name = Object.keys({ Items: 1, Monsters: 1, Skills: 1 }).find((n) => n.toLowerCase() === words);
  showLookup(name);
  if (words && !name) { setTab("Items"); el("input").value = words; draw(); }
  if (!isTouch()) el("input").focus();
});
addPanel("ge", (words) => { if (words || !atGE()) return false; showLookup("Items"); });
