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

export const panelOpen = () => root.classList.contains("lookup") || root.classList.contains("macros");

// ---- touch layout ----
// Any coarse-pointer device (unfolded phones and tablets are wider than 640px too)
// and narrow windows.
export const isMobile = window.matchMedia("(max-width: 640px)").matches
  || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
export const touchQuery = window.matchMedia("(pointer: coarse), (max-width: 640px)");
export const isTouch = () => root.classList.contains("touch");
const setTouch = () => root.classList.toggle("touch", touchQuery.matches);
setTouch();
touchQuery.addEventListener("change", setTouch);
