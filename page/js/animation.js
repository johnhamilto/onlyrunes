// ASCII animations: boss fights, level-ups. onlyrunes/core/animation.py marks one as
// OPEN + JSON({frames, delay, loops, hold, height, still}) + CLOSE. The frames are drawn
// in place with cursor moves, then the rest of the text follows.
import { state } from "./state.js";
import { ANSI, term, write } from "./terminal.js";

const ANIM_OPEN = "\x00\x00ONLYRUNES_ANIM\x00";
const ANIM_CLOSE = "\x00ONLYRUNES_ANIM\x00\x00";
const reduceMotion = !!(window.matchMedia
  && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

// The engine centres frames for 78 columns. Centre them for this screen instead:
// a line that wraps would also break the redraw, which counts rows.
const fitFrames = (frames) => {
  const cols = term.cols, lines = frames.map((f) => f.split("\n"));
  const bare = lines.flat().map((l) => l.replace(ANSI, "").trimEnd()).filter(Boolean);
  const lead = Math.min(...bare.map((l) => l.match(/^ */)[0].length));
  const wide = Math.max(...bare.map((l) => l.length)) - lead;
  const pad = " ".repeat(Math.max(0, (Math.min(cols, 78) - wide) >> 1));
  const cut = (line) => {
    let n = 0;                      // visible characters seen so far
    return pad + line.replace(/\x1b\[[0-9;]*m|[^]/g, (c) =>
      c.length > 1 ? c : ++n > lead && n <= lead + cols - pad.length ? c : "");
  };
  return bare.length ? lines.map((ls) => ls.map(cut).join("\n")) : frames;
};
const playFrames = (anim, done) => {
  const frames = fitFrames((anim && anim.frames) || []);
  if (!frames.length) { done(); return; }
  if (reduceMotion) {                         // accessibility: show final frame only
    term.write((anim.still || frames[frames.length - 1]).replace(/\n/g, "\r\n") + "\r\n");
    done(); return;
  }
  const H = anim.height || frames[0].split("\n").length;
  const delay = anim.delay || 140, hold = anim.hold || 0;
  const loops = Math.max(1, anim.loops || 1);
  const up = "\x1b[" + H + "A\x1b[0J";   // cursor up H rows, clear below
  let li = 0, fi = 0;
  const step = () => {
    term.write(frames[fi].replace(/\n/g, "\r\n") + "\r\n");
    const lastFrame = fi === frames.length - 1, lastLoop = li >= loops - 1;
    if (lastFrame && lastLoop) {
      if (hold) setTimeout(done, hold); else done();
      return;
    }
    setTimeout(() => {
      term.write(up);
      if (lastFrame) { fi = 0; li++; } else { fi++; }
      step();
    }, delay);
  };
  step();
};

export const show = (text, done = () => {}) => {
  if (text.indexOf(ANIM_OPEN) === -1) { write(text); done(); return; }
  state.animating = true;
  const pump = (s) => {
    const i = s.indexOf(ANIM_OPEN);
    if (i === -1) { write(s); state.animating = false; done(); return; }
    const rest = s.slice(i + ANIM_OPEN.length);
    const j = rest.indexOf(ANIM_CLOSE);
    if (j === -1) { write(s.slice(0, i) + rest); state.animating = false; done(); return; }
    write(s.slice(0, i));                       // text before the animation
    const after = rest.slice(j + ANIM_CLOSE.length);
    let anim = null;
    try { anim = JSON.parse(rest.slice(0, j)); } catch (e) {}
    if (!anim) { pump(after); return; }
    playFrames(anim, () => pump(after));    // play, then continue
  };
  pump(text);
};
