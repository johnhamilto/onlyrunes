// What you need to know at all times: a line on a phone, a column of notes on a wide screen.
import { byId, element, number } from "./dom.js";
import { inPlace } from "./log.js";
import { onRefresh, playing, state } from "./state.js";
import { addWords, blocks, linkTo } from "./text.js";

const count = (label, now, most) => {
  const e = element("span"), low = most && now <= most / 3;
  e.append(element("b", low ? "red" : "", String(now)));
  if (most) e.append("/" + most);
  if (label) e.append(" " + label);
  return e;
};
// In a fight, both healths stand right under the newest text, and prayer below yours.
const fight = byId("fight");
const fill = (bar, now, most) => {
  const share = Math.min(1, Math.max(0, now / most));
  fight.querySelector(bar).style.setProperty("--share", share);
  return share;
};
// poisoned, prayers, boosts: each stays whole, and lines break between them
const words = (list) => list.flatMap(([text, tone], i) =>
  [element("span", tone, text + (i < list.length - 1 ? "," : "")), " "]);
const side = (name, who, now, most, conditions) => {
  const e = fight.querySelector(name);
  e.querySelector("span").textContent = who;
  e.querySelector("b").textContent = `${now}/${most}`;
  e.querySelector("em").replaceChildren(...words(conditions));
  e.classList.toggle("low", fill(name + " .health", now, most) <= 1 / 3);
};
const drawFight = (st) => {
  if (state.animating) return;   // or the bars tell of a hit before the story does
  fight.hidden = !st.enemy;
  if (!st.enemy) return;
  side(".you", "You", st.hp, st.max_hp, st.you);
  fight.querySelector("small").textContent = st.prayer;
  fill("i.prayer", st.prayer, st.prayer_max);
  side(".foe", st.enemy.name, st.enemy.hp, st.enemy.max, st.foe);
};
// hp and prayer, unless the fight shows them; the rest only while it matters
const vitals = (st) => {
  const all = st.enemy ? [] : [count("hp", st.hp, st.max_hp), count("prayer", st.prayer, st.prayer_max)];
  if (st.energy <= 30) all.push(count("energy", st.energy));
  if (!st.enemy) all.push(...st.you.filter(([, tone]) => tone === "bad").map(([text]) => element("span", "red", text)));
  return all;
};
// the place at the top right shows the map
const where = (place) => { const e = element("span", "where"); e.append(linkTo(place, "go", "map")); return e; };
const joined = (parts) => parts.flatMap((e, i) => i ? [", ", e] : [e]);

const wide = window.matchMedia("(min-width: 900px)");
const notes = byId("notes");
const paragraph = (...parts) => { const p = element("p"); p.append(...parts); return p; };
const when = (one) => one.ready ? element("b", "", "ready") : `about ${one.left} actions left`;
const drawNotes = (st) => {
  const d = JSON.parse(state.game.web_panel(state.player)), out = [];
  const add = (title, ...body) => { if (body.length) out.push(element("h3", "", title), ...body); };
  const now = vitals(st);
  out.push(...blocks(d.map), ...(now.length ? [paragraph(...joined(now), ".")] : []));
  const active = st.enemy ? [] : st.you.filter(([, tone]) => tone !== "bad");
  if (active.length) add("Active", paragraph(...words(active)));
  const goal = element("p"); addWords(goal, d.goal); add("Next", goal);
  if (d.task) add("Slayer task", paragraph(`${d.task.remaining} of ${d.task.amount} `, linkTo(d.task.monster, "npc", "task")));
  add("Farm", ...d.patches.map((x) => paragraph(`${x.crop}, ${x.place}: `, when(x))));
  add("Traps", ...d.traps.map((x) => paragraph(`${x.creature}: `, when(x))));
  add("Carrying", paragraph(element("b", "", number(st.coins)), " coins",
    ...d.pack.flatMap(([name, n]) => [", ", n > 1 ? number(n) + " " : "", linkTo(name, "item", "item:" + name)]), "."));
  const top = notes.scrollTop;
  notes.replaceChildren(...out);
  notes.scrollTop = top;
};

onRefresh((st) => {
  if (!st) return;
  state.place = st.location;
  inPlace(st.location);
  const line = [...vitals(st), where(st.location)];
  byId("status").replaceChildren(...line);
  drawFight(st);
  if (wide.matches && playing()) drawNotes(st);
});
