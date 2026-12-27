// The on-screen keyboard shrinks the visual viewport. The page follows it, so the
// command line stays above the keyboard and the story above that.
import { byId, root } from "./dom.js";

let full = 0, width = 0;
const moved = [];
export const onViewport = (fn) => moved.push(fn);
const sync = () => {
  const view = window.visualViewport;
  if (!view || view.scale > 1.01) return;                 // zoomed in: leave the page alone
  if (view.width !== width) { width = view.width; full = 0; }
  full = Math.max(full, view.height);
  root.style.setProperty("--vh", view.height + "px");
  root.style.setProperty("--vtop", view.offsetTop + "px");
  root.classList.toggle("kb", document.activeElement === byId("cmdInput") && view.height < full - 120);
  for (const fn of moved) fn();
};
if (window.visualViewport) {
  window.visualViewport.addEventListener("resize", sync);
  window.visualViewport.addEventListener("scroll", sync);
}
window.addEventListener("resize", () => { for (const fn of moved) fn(); });
sync();
