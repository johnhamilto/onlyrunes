// What the page knows about the game in progress, shared by the other modules.
export const IS_BETA = /^beta\.|onlyrunes-beta/.test(location.hostname);
export const IS_LOCAL = ["localhost", "127.0.0.1"].includes(location.hostname);
export const SAVE_KEY = IS_BETA ? "onlyrunes_save_beta" : "onlyrunes_save_v1";

export const state = {
  mode: "loading",      // loading, load, name, play, import or ended
  game: null,           // onlyrunes/web/api.py, once Python has loaded
  player: null,         // the Python player
  animating: false,     // an animation is playing: input waits
  inCombat: false,
  foe: "",              // who you are fighting
  exits: [],            // the ways out of it
  place: "",            // the name of the room
  died: false,          // since the chain of commands started
  lastText: "",         // what the last command printed
  lastFailed: false,
  autoRunning: false,   // an auto-fight or repeated action goes on by itself
  steady: "",           // the command of a journey or rest in progress
  chain: null,          // the row of commands in progress (steps.js)
  kept: null,           // a failed command left in the box to be fixed
};

export const playing = () => state.mode === "play";

export const persist = () => {
  try { localStorage.setItem(SAVE_KEY, state.game.player_to_json(state.player)); }
  catch (e) { /* private browsing: the game goes on without saving */ }
};

// ---- redrawing: each part of the page registers its own ----
const parts = [];
export const onRefresh = (draw) => parts.push(draw);
export const refreshUI = () => {
  let status = null;
  if (state.player) {
    try { status = JSON.parse(state.game.web_status(state.player)); } catch (e) { console.error(e); }
  }
  state.inCombat = !!(status && status.in_combat);
  state.contest = !state.inCombat && !!(status && status.enemy);   // such as the Wintertodt
  state.foe = state.inCombat && status.enemy ? status.enemy.name : "";
  for (const draw of parts) {
    try { draw(status); } catch (e) { console.error(e); }   // one broken part must not stop the rest
  }
};
