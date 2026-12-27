// The words of the story: tapping one, or pressing Enter on it, uses it.
import { input } from "./box.js";
import { byId, isTouch } from "./dom.js";
import { follow, unchoose } from "./row.js";

for (const id of ["log", "notes", "status"]) {
  const area = byId(id);
  area.addEventListener("click", (e) => {
    const link = e.target.closest(".link");
    if (link) { follow(link); return; }
    unchoose();
    // reading: put the keyboard away; with a mouse, go on typing unless text is selected
    if (isTouch()) input.blur();
    else if (!String(window.getSelection())) input.focus({ preventScroll: true });
  });
  area.addEventListener("keydown", (e) => {
    const link = e.target.closest(".link");
    if (link && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); follow(link); }
  });
}
