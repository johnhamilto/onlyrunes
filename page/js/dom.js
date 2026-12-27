// Small helpers for the page's elements.
export const root = document.documentElement;
export const byId = (id) => document.getElementById(id);
export const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
export const number = (n) => n.toLocaleString("en-US");
export const capital = (s) => s[0].toUpperCase() + s.slice(1);

export const element = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};

// A panel covers the page, which then takes no focus.
export const showPanel = (name, on) => {
  root.classList.toggle(name, on);
  for (const e of document.querySelectorAll("main, #notes")) e.inert = on;
};
export const asPanel = (id, label) => {
  const e = element("div", "panel");
  e.id = id; e.setAttribute("role", "dialog"); e.setAttribute("aria-modal", "true"); e.setAttribute("aria-label", label);
  document.body.append(e);
  return e;
};
export const panelOpen = () => root.classList.contains("lookup") || root.classList.contains("macros");

// On a touch screen the keyboard opens only when you tap the command line.
const coarse = window.matchMedia("(pointer: coarse)");
export const isTouch = () => coarse.matches;
