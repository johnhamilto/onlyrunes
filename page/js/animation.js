// Animations: boss fights and level 99. onlyrunes/core/animation.py marks one as
// OPEN + JSON({frames, delay, loops, hold, height, still}) + CLOSE. The frames are drawn
// one after another in the same place, then the rest of the text follows.
import { append, toEnd, write } from "./log.js";
import { state } from "./state.js";
import { drawing, plain, trimLead } from "./text.js";

const OPEN = "\x00\x00ONLYRUNES_ANIM\x00", CLOSE = "\x00ONLYRUNES_ANIM\x00\x00";
const still = window.matchMedia("(prefers-reduced-motion: reduce)");

// The engine centres frames for 78 columns; here they start at the left edge.
const trimmed = (frames) => {
  const used = frames.flatMap((f) => f.split("\n")).map((l) => plain(l).trimEnd()).filter(Boolean);
  if (!used.length) return { frames, wide: 0 };
  const lead = Math.min(...used.map((l) => l.match(/^ */)[0].length));
  return { wide: Math.max(...used.map((l) => l.length)) - lead,
    frames: frames.map((f) => f.split("\n").map((l) => trimLead(l, lead)).join("\n")) };
};

const play = (anim, done) => {
  const all = (anim.frames || []).length ? anim.frames : [""];
  const { frames, wide } = trimmed(still.matches && anim.still ? [anim.still] : all);
  const draw = (frame) => {
    const pre = drawing(frame), ruler = document.createElement("span");
    ruler.textContent = "\n" + " ".repeat(wide);         // every frame as wide as the widest
    pre.append(ruler);
    return pre;
  };
  let pre = draw(frames[still.matches ? frames.length - 1 : 0]);
  document.querySelector("#log .played")?.remove();      // only the newest one stays in the story
  pre.classList.add("gap", "played");
  append(pre);
  if (still.matches) { done(); return; }
  const last = frames.length * Math.max(1, anim.loops || 1) - 1;
  let n = 0;
  const step = () => {
    if (n === last) { setTimeout(done, anim.hold || 0); return; }
    setTimeout(() => {
      n++;
      pre.replaceChildren(...draw(frames[n % frames.length]).childNodes);
      toEnd(); step();
    }, anim.delay || 140);
  };
  step();
};

// Writes text, playing the animations in it. `done` runs after the last one.
export const show = (text, done = () => {}) => {
  const at = text.indexOf(OPEN), end = text.indexOf(CLOSE, at + OPEN.length);
  if (at < 0 || end < 0) { write(text); state.animating = false; done(); return; }
  state.animating = true;
  write(text.slice(0, at));
  let anim = {};
  try { anim = JSON.parse(text.slice(at + OPEN.length, end)); } catch (e) { console.error(e); }
  play(anim, () => show(text.slice(end + CLOSE.length), done));
};
