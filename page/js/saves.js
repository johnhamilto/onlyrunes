// Moving a save between devices: a code to copy, or a small file.
import { persist, state } from "./state.js";
import { write } from "./log.js";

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
  write("\nDownloaded onlyrunes-save.txt" + (copied ? " and copied the code to your clipboard" : "")
    + ". Use 'save import' to restore it on any device.");
};

export const loadFromCode = (raw) => {
  raw = (raw || "").trim();
  let json = null;
  try { const d = decodeURIComponent(escape(atob(raw))); JSON.parse(d); json = d; } catch (e) {}
  if (json === null) { try { JSON.parse(raw); json = raw; } catch (e) {} }
  if (json === null) {
    write("\n\x1b[91mThat is not an OnlyRunes save. Paste the whole code, or choose the file.\x1b[0m");
    return;
  }
  try {
    state.player = state.game.player_from_json(json); persist();
    write(state.game.web_resume(state.player));
  } catch (e) {
    write("\n\x1b[91mThat save could not be loaded: " + e + "\x1b[0m");
  }
};

export const pickFile = (done) => {
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".txt,text/plain";
  inp.onchange = () => {
    const f = inp.files && inp.files[0];
    if (!f) { write("\nNo file chosen."); done(); return; }
    const reader = new FileReader();
    reader.onload = () => { loadFromCode(reader.result); done(); };
    reader.readAsText(f);
  };
  inp.click();
};
