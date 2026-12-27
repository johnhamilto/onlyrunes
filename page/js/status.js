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
// hp and prayer always; the rest only while it matters
const vitals = (st) => {
  const all = [count("hp", st.hp, st.max_hp), count("prayer", st.prayer, st.prayer_max)];
  if (st.energy <= 30) all.push(count("energy", st.energy));
  if (st.poison > 0) all.push(element("span", "red", "poisoned"));
  if (st.frozen) all.push(element("span", "red", "frozen"));
  if (st.drain > 0) all.push(element("span", "red", `stats -${st.drain}`));
  return all;
};
const foe = (st) => [element("span", "where", st.enemy.name), count("", st.enemy.hp, st.enemy.max)];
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
  out.push(...blocks(d.map), paragraph(...joined(vitals(st)), "."));
  if (st.enemy) out.push(paragraph("Fighting ", foe(st)[0], " ", foe(st)[1]));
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
  const line = [...vitals(st), ...(st.enemy ? foe(st) : [where(st.location)])];
  byId("status").replaceChildren(...line);
  if (wide.matches && playing()) drawNotes(st);
});
