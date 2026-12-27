// Starts the page: draws the title, loads the game, then asks for a save or a name.
import "./viewport.js";
import "./status.js";
import "./lookup.js";
import "./macros.js";
import "./row.js";
import "./words.js";
import { loadGame } from "./engine.js";
import { write } from "./log.js";
import { askName, handleLine, redraw, submitInput } from "./play.js";
import { runCommand } from "./run.js";
import { loadFromCode, saveCode } from "./saves.js";
import { IS_BETA, IS_LOCAL, SAVE_KEY, state } from "./state.js";
import { setCommands } from "./text.js";

if (IS_BETA) document.title = "OnlyRunes BETA";

const start = async () => {
  write("\x1b[90mLoading the realm…");
  try { await loadGame(); }
  catch (e) {
    write(`\n\x1b[91mThe game could not be loaded: ${e}\x1b[0m\nReload the page to try again. `
      + "If you opened it as a file, start a local server first (see README.md).");
    return;
  }
  setCommands(JSON.parse(state.game.web_commands()));
  document.getElementById("log").textContent = "";
  write(state.game.web_logo());
  let saved = null;
  try { saved = localStorage.getItem(SAVE_KEY); } catch (e) { /* private browsing */ }
  if (!saved) { askName(); return; }
  write("\nYou have a saved game. Load it?");
  state.mode = "load";
  redraw();
};

// for tests/web, on a local server only
if (IS_LOCAL) {
  window.__onlyrunes = {
    run: runCommand, submit: submitInput, feed: handleLine, refresh: redraw,
    saveCode, loadFromCode, state,
  };
}

start();
