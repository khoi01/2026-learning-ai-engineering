(() => {
  "use strict";

  const KEY = "collapsed-levels";
  let collapsed = new Set();
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "[]");
    if (Array.isArray(saved)) collapsed = new Set(saved);
  } catch {
    // Storage may be unavailable; the toggles still work for this visit.
  }

  for (const level of document.querySelectorAll("[data-level]")) {
    const id = level.dataset.level;
    const head = level.querySelector(".level-head");
    const button = level.querySelector("[data-level-toggle]");
    const list = document.getElementById(button.getAttribute("aria-controls"));

    const render = () => {
      const open = !collapsed.has(id);
      list.hidden = !open;
      level.classList.toggle("is-collapsed", !open);
      button.setAttribute("aria-expanded", String(open));
      button.title = open ? "Hide lessons" : "Show lessons";
    };

    head.addEventListener("click", (event) => {
      const selecting = !button.contains(event.target) && String(window.getSelection());
      if (selecting) return;
      if (collapsed.has(id)) collapsed.delete(id);
      else collapsed.add(id);
      try {
        localStorage.setItem(KEY, JSON.stringify([...collapsed]));
      } catch {
        // Ignore storage errors.
      }
      render();
    });
    render();
  }
})();
