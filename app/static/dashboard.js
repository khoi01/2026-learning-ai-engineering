(() => {
  "use strict";

  const KEY = "collapsed-levels";
  const VIEW_KEY = "lesson-view";

  const savedView = () => {
    try {
      return localStorage.getItem(VIEW_KEY) === "grid" ? "grid" : "list";
    } catch {
      return "list";
    }
  };

  document.documentElement.classList.toggle("lessons-grid", savedView() === "grid");

  const start = () => {
    const page = document.getElementById("dashboard");
    const viewButtons = document.querySelectorAll("[data-lesson-view]");
    let collapsed = new Set();
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "[]");
      if (Array.isArray(saved)) collapsed = new Set(saved);
    } catch {
      // Storage may be unavailable; the toggles still work for this visit.
    }

    const applyView = (view) => {
      const grid = view === "grid";
      document.documentElement.classList.toggle("lessons-grid", grid);
      page.classList.toggle("lessons-grid", grid);
      for (const button of viewButtons) {
        button.setAttribute("aria-pressed", String(button.dataset.lessonView === view));
      }
    };

    let view = savedView();
    applyView(view);

    for (const button of viewButtons) {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        view = button.dataset.lessonView === "grid" ? "grid" : "list";
        try {
          localStorage.setItem(VIEW_KEY, view);
        } catch {
          // Ignore storage errors.
        }
        applyView(view);
      });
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
        if (event.target.closest(".view-switch")) return;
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
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
