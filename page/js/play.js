// Sends lines to the game and shows the replies; keeps auto-fights, repeated skilling
// and journeys going, one kill, action or room every beat.
import { showStop } from "./actions.js";
import { show } from "./animation.js";
import { byId } from "./dom.js";
import { exportSave, loadFromCode, pickFile } from "./saves.js";
import { persist, playing, refreshUI, SAVE_KEY, state } from "./state.js";
import { echo, prompt, toEnd, write } from "./terminal.js";

const DIED = /YOU HAVE DIED/;
const grey = (s) => `\r\n\x1b[90m${s}\x1b[0m\r\n`;

export const redraw = () => { toEnd(); refreshUI(); };

// ---- runs ----
let timer = null;
const cancelRun = () => {
  clearTimeout(timer); timer = null;
  state.autoRunning = false;
  showStop(false);
};
const scheduleRun = (beat) => {
  clearTimeout(timer);
  state.autoRunning = true;
  showStop(true);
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
      else { showStop(false); prompt(); }
    });
  }, beat || 400);
};

// ---- one line, by what the page is waiting for ----
export const askName = () => { write("\r\nWhat is your name, adventurer? "); state.mode = "name"; };

const answerLoad = (line) => {
  const t = line.trim().toLowerCase();
  if (t === "" || t.startsWith("y")) {        // Enter = resume (protects saves)
    try {
      state.player = state.game.player_from_json(localStorage.getItem(SAVE_KEY));
      state.mode = "play";
      write(state.game.web_resume(state.player));
      prompt();
      redraw();
    } catch (e) {
      write(grey("That save was unreadable; starting fresh."));
      askName();
    }
  } else if (t.startsWith("n")) {
    byId("actions").innerHTML = "";
    askName();                                // explicit no = new game
  } else {
    write("\r\nLoad your saved game? (Y/n) ");  // anything else: ask again
  }
};

const answerName = (line) => {
  state.player = state.game.web_new_player(line.trim() || "Guest");
  write(state.game.web_welcome(state.player));
  state.mode = "play";
  persist();
  write("\r\n"); prompt(); redraw();
};

const backToPlay = () => { state.mode = "play"; prompt(); redraw(); };
const answerImport = (line) => {
  const v = line.trim(), low = v.toLowerCase();
  if (low === "file" || low === "upload") { pickFile(backToPlay); return; }
  if (low === "" || low === "cancel") write("\r\nImport cancelled.\r\n");
  else loadFromCode(v);
  backToPlay();
};

// commands about the browser's own saves; the game never sees them
const SAVE_COMMANDS = {
  "save export": () => { exportSave(); prompt(); },
  "save import": () => {
    write("\r\n\x1b[90mPaste your save code + Enter, or type \x1b[0m'file'\x1b[90m to upload, or \x1b[0m'cancel'\x1b[90m:\x1b[0m\r\n");
    state.mode = "import";
  },
  save: () => {
    persist();
    write("\r\n\x1b[92mSaved in this browser. (Use 'save export' to back up off-device.)\x1b[0m\r\n");
    prompt();
  },
  load: () => {
    write(grey("Your game auto-saves here every turn. Use 'save import' to restore a backup."));
    prompt();
  },
};
SAVE_COMMANDS.export = SAVE_COMMANDS.backup = SAVE_COMMANDS["save export"];
SAVE_COMMANDS.import = SAVE_COMMANDS.restore = SAVE_COMMANDS["save import"];

const playLine = (line) => {
  const command = line.trim(), low = command.toLowerCase();
  if (Object.hasOwn(SAVE_COMMANDS, low)) { SAVE_COMMANDS[low](); return; }
  let reply;
  try { reply = JSON.parse(state.game.web_command(state.player, command)); }
  catch (e) { write("\r\n\x1b[91mError: " + e + "\x1b[0m\r\n"); prompt(); return; }
  state.lastText = reply.text;
  state.lastFailed = !!reply.failed;
  if (DIED.test(reply.text)) state.died = true;
  show(reply.text, () => {
    persist();
    if (reply.alive) {
      state.steady = reply.auto && reply.steady ? (low || " ") : "";
      if (reply.auto) scheduleRun(reply.beat);    // no prompt yet
      else prompt();
    } else {
      write(grey("(refresh the page to begin a new adventure)"));
      state.mode = "ended";
    }
    redraw();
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
