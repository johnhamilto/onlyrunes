// Several commands in a row, for the player's own buttons and for 'a; b' in the box.
import { handleLine, redraw } from "./play.js";
import { playing, state } from "./state.js";
import { echo, write } from "./log.js";

// Each step waits for the last one (animations, auto-fights) to finish. The
// chain stops if a step fails (unless goOn), a fight starts, you die, or you do
// anything else.
// what the game accepts during a fight (combat_action in onlyrunes/systems/combat/fight.py)
const FIGHTING = /^((attack|a|hit|spec|special|sidestep|smash|back|cover|baboon|lane|stand|step|jug|hide|brace|crush|dash|dawnbringer|hold|pool|still|under|wait|left|middle|right|eat|drink|pray|flee|run|escape|style|gear|loadout|outfit|autocast|spells|spellbook|autoeat|quests|goals?|stats|skills|inventory|inv|i|equipment|worn|examine|look|l|help|commands|[1-5])\b|task$)/i;
const STARTS_FIGHT = /^(fight|attack|dig|next|challenge|duel)\b/i;
export const splitSteps = (s) => s.split(/[;\n]+/).map(x => x.trim()).filter(Boolean).slice(0, 20);
export const runSteps = async (steps, goOn = false) => {
  const me = state.chain = {};
  const pause = (ms) => new Promise(r => setTimeout(r, ms));
  const stop = (why, at) => {
    state.chain = null;
    write("\n" + why);
    return at;
  };
  const send = async (cmd) => {       // false if something else took over
    state.lastFailed = false;
    echo(cmd);
    handleLine(cmd);
    redraw();
    while (state.chain === me && state.animating) await pause(40);
    return state.chain === me;
  };
  state.died = false;
  for (let i = 0; i < steps.length; i++) {
    while (state.chain === me && (state.animating || (i && state.autoRunning))) await pause(40);
    if (state.chain !== me) return steps.length;
    if (!playing()) { state.chain = null; return steps.length; }
    if (state.died) return stop("Stopped: you died.", i);
    // The game refuses most commands during a fight, so leave it first. A fight
    // that this chain started on purpose, or a duel with a stake, is not dropped.
    let move = "flee";
    for (let n = 0; state.inCombat && !FIGHTING.test(steps[i]); n++) {
      if ((i && STARTS_FIGHT.test(steps[i - 1])) || state.foe === "arena duelist")
        return stop("Stopped: you are in a fight.", i);
      if (n === 30) return stop("Stopped: you could not get away.", i);
      if (!await send(move)) return steps.length;
      if (state.died) return stop("Stopped: you died.", i);
      move = /frozen solid!/.test(state.lastText) ? "attack" : "flee";   // attacking thaws you
      await pause(120);
    }
    if (state.chain !== me) return steps.length;
    if (!await send(steps[i])) return steps.length;
    if (state.lastFailed && !goOn)
      return steps.length > 1 ? stop("Stopped at: " + steps[i] + ".", i) : i;
  }
  state.chain = null;
  return steps.length;
};
