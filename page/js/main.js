// Starts the page: draws the title, loads the game, then asks for a save or a name.
import { byId } from "./dom.js";
import "./status.js";
import "./exits.js";
import "./actions.js";
import "./journal.js";
import "./macros.js";
import "./box.js";
import "./buttons.js";
import { loadGame } from "./engine.js";
import { askName, handleLine, redraw, submitInput } from "./play.js";
import { runCommand } from "./run.js";
import { loadFromCode, saveCode } from "./saves.js";
import { IS_BETA, IS_LOCAL, SAVE_KEY, state } from "./state.js";
import { write } from "./terminal.js";

if (IS_BETA) {
  byId("betaTag").style.display = "inline";
  document.title = "OnlyRunes BETA";
}

const start = async () => {
  write("\x1b[90mUnofficial fork of OnlyRunes. Loading the realm...\x1b[0m\r\n");
  try { await loadGame(); }
  catch (e) {
    write("\r\n\x1b[91mFailed to load the game: " + e + "\x1b[0m\r\n");
    write("\x1b[90m(If you opened this as a file, run a local server instead:\r\n");
    write("see README.md. Online, just reload.)\x1b[0m\r\n");
    return;
  }
  write(state.game.web_logo());
  let saved = null;
  try { saved = localStorage.getItem(SAVE_KEY); } catch (e) { /* private browsing */ }
  if (!saved) { askName(); return; }
  write("\r\nA saved game exists. Load it? (Y/n) ");
  state.mode = "load";
  byId("actions").innerHTML = '<div class="chips"><button class="btn" data-answer="y">Load saved game</button></div>';
};

// for tests/web/test_page.py, on a local server only
if (IS_LOCAL) {
  window.__onlyrunes = {
    run: runCommand, submit: submitInput, feed: handleLine, refresh: redraw,
    saveCode, loadFromCode, state,
  };
}

start();
