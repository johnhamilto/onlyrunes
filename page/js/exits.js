// Exit and direction buttons: moving without typing.
import { byId, escapeHtml, isTouch } from "./dom.js";
import { onRefresh, playing } from "./state.js";

const NAV = { north: ["↑", "North"], south: ["↓", "South"], east: ["→", "East"],
              west: ["←", "West"], up: ["▲", "Up"], down: ["▼", "Down"] };
onRefresh((st) => {
  const show = playing();
  const bar = byId("navbar");
  let exits = (show && st && st.exits) || [];
  const real = new Set(exits);
  if ((!exits.length && !isTouch()) || !show || (st && st.in_combat)) {
    bar.innerHTML = ""; return;
  }
  // touch: compass buttons keep fixed positions from room to room
  if (isTouch()) {
    const compass = ["west", "north", "south", "east"];
    exits = exits.filter(d => !compass.includes(d)).concat(compass);
  }
  let h = '<span class="navlbl">Go</span>';
  for (const d of exits) {
    const m = NAV[d];
    const ar = m ? m[0] : "•";
    const label = m ? m[1] : (d.charAt(0).toUpperCase() + d.slice(1));
    h += '<button class="navbtn' + (real.has(d) ? "" : " off")
       + (/^(west|north|south|east)$/.test(d) ? " dir" : "") + '" data-dir="' + escapeHtml(d) + '"><span class="ar">'
       + ar + '</span>' + escapeHtml(label) + '</button>';
  }
  bar.innerHTML = h;
  if (isTouch()) {                         // compass on its own row
    const br = document.createElement("i");
    br.style.cssText = "flex:1 0 100%;height:0;margin-top:-6px";
    bar.insertBefore(br, bar.querySelector(".dir"));
  }
});
