// Sends lines to the game and shows the replies; keeps auto-fights, repeated skilling
// and journeys going, one kill, action or room every beat.
import { show } from "./animation.js";
import { echo, fromStart, write } from "./log.js";
import { exportSave, loadFromCode, pickFile } from "./saves.js";
import { persist, playing, refreshUI, SAVE_KEY, state } from "./state.js";


const DIED = /YOU HAVE DIED/;
const grey = (s) => `\n\x1b[90m${s}\x1b[0m`;

export const redraw = refreshUI;

// ---- runs ----
let timer = null;
const cancelRun = () => {
  clearTimeout(timer); timer = null;
  state.autoRunning = false;
};
const scheduleRun = (beat) => {
  clearTimeout(timer);
  state.autoRunning = true;
  timer = setTimeout(() => {
    timer = null;
    if (!playing()) return;
    const reply = JSON.parse(state.game.web_autostep(state.player));
    if (DIED.test(reply.text)) state.died = true;
    show(reply.text, () => {
      persist();
      state.autoRunning = reply.auto;
      redraw();
      if (reply.auto) scheduleRun(reply.beat);
    });
  }, beat || 400);
};

// ---- one line, by what the page is waiting for ----
export const askName = () => { write("\nWhat is your name, adventurer?"); state.mode = "name"; redraw(); };

const answerLoad = (line) => {
  const t = line.trim().toLowerCase();
  if (t === "" || /^(y|load)/.test(t)) {        // Enter = resume (protects saves)
    try {
      state.player = state.game.player_from_json(localStorage.getItem(SAVE_KEY));
      state.mode = "play";
      write(state.game.web_resume(state.player));
      redraw();
    } catch (e) {
      write(grey("That save was unreadable; starting fresh."));
      askName();
    }
  } else if (/^(n|start)/.test(t)) {
    write("\nA new game replaces the saved one as soon as you give a name. To keep the saved one, reload the page.");
    askName();
  } else {
    write("\nLoad your saved game? Answer yes or no.");  // anything else: ask again
  }
};

const answerName = (line) => {
  state.player = state.game.web_new_player(line.trim() || "Guest");
  write(state.game.web_welcome(state.player));
  state.mode = "play";
  persist();
  redraw();
};

const backToPlay = () => { state.mode = "play"; redraw(); };
const answerImport = (line) => {
  const v = line.trim(), low = v.toLowerCase();
  if (low === "file" || low === "upload") { pickFile(backToPlay); return; }
  if (low === "" || low === "cancel") write("\nImport cancelled.");
  else loadFromCode(v);
  backToPlay();
};

// commands about the browser's own saves; the game never sees them
const SAVE_COMMANDS = {
  "save export": exportSave,
  "save import": () => {
    write("\nPaste your save code and press Enter, or choose the file.");
    state.mode = "import";
  },
  save: () => {
    persist();
    write("\nSaved in this browser. Use 'save export' to make a copy to keep.");
  },
  load: () => {
    write(grey("Your game auto-saves here every turn. Use 'save import' to restore a backup."));
  },
};
SAVE_COMMANDS.export = SAVE_COMMANDS.backup = SAVE_COMMANDS["save export"];
SAVE_COMMANDS.import = SAVE_COMMANDS.restore = SAVE_COMMANDS["save import"];

// commands that open a panel: `opens` gets what follows the word
const PANELS = {};
export const addPanel = (word, opens) => { PANELS[word] = opens; };

const playLine = (line) => {
  const command = line.trim(), low = command.toLowerCase();
  const word = low.split(" ")[0];
  if (Object.hasOwn(PANELS, word) && PANELS[word](command.slice(word.length).trim()) !== false) return;
  if (Object.hasOwn(SAVE_COMMANDS, low)) { SAVE_COMMANDS[low](); return; }
  let reply;
  try { reply = JSON.parse(state.game.web_command(state.player, command)); }
  catch (e) { write("\n\x1b[91mError: " + e + "\x1b[0m"); return; }
  state.lastText = reply.text;
  state.lastFailed = !!reply.failed;
  if (DIED.test(reply.text)) state.died = true;
  show(reply.text, () => {
    persist();
    if (reply.alive) {
      state.steady = reply.auto && reply.steady ? (low || " ") : "";
      if (reply.auto) scheduleRun(reply.beat);
    } else {
      write(grey("Refresh the page to begin a new adventure."));
      state.mode = "ended";
    }
    redraw();
    if (!reply.auto && !state.inCombat) fromStart();
  });
};

const ANSWERS = { load: answerLoad, name: answerName, import: answerImport, play: playLine };
export const handleLine = (line) => {
  cancelRun();                      // any input breaks off a run
  if (ANSWERS[state.mode]) ANSWERS[state.mode](line);
};

// A line from the command box. False: not taken, because an animation is playing.
export const submitInput = (text) => {
  text = (text || "").trim();
  // empty Enter means something at the load prompt (resume) and in play (repeat, attack)
  if (!text && state.mode !== "load" && !playing()) return false;
  if (state.mode === "loading" || state.mode === "ended" || state.animating) return false;
  // walking and resting go at their own pace: Enter or the same again changes nothing
  if (state.steady && state.autoRunning && (!text || text.toLowerCase() === state.steady)) return true;
  state.chain = null;
  state.lastFailed = false;
  echo(text);
  handleLine(text);
  redraw();
  return true;
};
