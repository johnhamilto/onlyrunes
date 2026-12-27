// A command from a button, rather than from the box.
import { forgetFailed, input } from "./box.js";
import { isMobile, isTouch, panelOpen } from "./dom.js";
import { handleLine, redraw } from "./play.js";
import { playing, state } from "./state.js";
import { echo } from "./terminal.js";

export const runCommand = (command) => {
  if (!playing() || state.animating) return;
  state.chain = null;               // pressing anything stops a row of commands
  echo(command);
  handleLine(command);
  forgetFailed();
  redraw();
  if (!isMobile && !isTouch() && !panelOpen()) input.focus();
};
