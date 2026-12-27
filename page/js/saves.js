// Moving a save between devices: a code to copy, or a small file.
import { persist, state } from "./state.js";
import { write } from "./terminal.js";

export const saveCode = () => btoa(unescape(encodeURIComponent(state.game.player_to_json(state.player))));

export const exportSave = () => {
  const code = saveCode();
  try {
    const url = URL.createObjectURL(new Blob([code], {type: "text/plain"}));
    const a = document.createElement("a");
    a.href = url; a.download = "onlyrunes-save.txt";
    document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
  } catch (e) {}
  let copied = false;
  try { if (navigator.clipboard) { navigator.clipboard.writeText(code); copied = true; } } catch (e) {}
  write("\r\n\x1b[92mSave exported!\x1b[0m Downloaded \x1b[1monlyrunes-save.txt\x1b[0m"
    + (copied ? " and copied the code to your clipboard." : ".") + "\r\n");
  write("\x1b[90mRestore it on any device with 'save import'.\x1b[0m\r\n");
};

export const loadFromCode = (raw) => {
  raw = (raw || "").trim();
  let json = null;
  try { const d = decodeURIComponent(escape(atob(raw))); JSON.parse(d); json = d; } catch (e) {}
  if (json === null) { try { JSON.parse(raw); json = raw; } catch (e) {} }
  if (json === null) {
    write("\r\n\x1b[91mThat doesn't look like a valid OnlyRunes save.\x1b[0m\r\n");
    return;
  }
  try {
    state.player = state.game.player_from_json(json); persist();
    write("\r\n");
    write(state.game.web_resume(state.player));
  } catch (e) {
    write("\r\n\x1b[91mCouldn't load that save: " + e + "\x1b[0m\r\n");
  }
};

export const pickFile = (done) => {
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".txt,text/plain";
  inp.onchange = () => {
    const f = inp.files && inp.files[0];
    if (!f) { write("\r\nNo file chosen.\r\n"); done(); return; }
    const reader = new FileReader();
    reader.onload = () => { loadFromCode(reader.result); done(); };
    reader.readAsText(f);
  };
  inp.click();
};
