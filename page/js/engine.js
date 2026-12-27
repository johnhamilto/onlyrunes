// Python in the browser: Pyodide runs the same package that the terminal game uses.
import { IS_BETA, IS_LOCAL, state } from "./state.js";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
const PACKAGE = new URL("../onlyrunes.zip", import.meta.url);      // built by scripts/build

// Returns the list of commands, for whoever wants to complete them.
export const loadGame = async () => {
  const [pyodide, code] = await Promise.all([
    loadPyodide({ indexURL: PYODIDE }),
    fetch(`${PACKAGE}?v=${Date.now()}`, { cache: "no-store" }).then((reply) => {
      if (!reply.ok) throw new Error(`onlyrunes.zip: ${reply.status}`);
      return reply.arrayBuffer();
    }),
  ]);
  pyodide.unpackArchive(code, "zip");
  const game = pyodide.pyimport("onlyrunes.web.api");
  game.enable_web();
  // dev/test commands only on beta and local dev, never on live
  if (IS_BETA || IS_LOCAL) game.enable_beta();
  state.game = game;
};
