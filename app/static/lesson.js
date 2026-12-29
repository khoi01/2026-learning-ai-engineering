(() => {
  "use strict";

  const state = JSON.parse(document.getElementById("lesson-state").textContent);
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const base = `/api/tutorials/${encodeURIComponent(state.slug)}`;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  async function api(method, url, body, keepalive = false) {
    let response;
    try {
      response = await fetch(url, {
        method,
        keepalive,
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify(body),
      });
    } catch {
      throw new Error("Could not reach the server. Check your connection.");
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status}).`);
    return data;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  /* ---------- Auto-save ---------- */
  const indicators = {
    saved_code: $('[data-editor="example"] [data-save-state]'),
    saved_exercise_code: $('[data-editor="exercise"] [data-save-state]'),
    notes: $("[data-notes-state]"),
  };
  let pending = {};
  let timer = null;
  let inFlight = Promise.resolve();

  const setState = (keys, text) => keys.forEach((k) => { indicators[k].textContent = text; });

  function queueSave(field, value) {
    pending[field] = value;
    setState([field], "Editing…");
    clearTimeout(timer);
    timer = setTimeout(flush, 700);
  }

  function flush() {
    clearTimeout(timer);
    inFlight = inFlight.then(async () => {
      const batch = pending;
      const keys = Object.keys(batch);
      if (!keys.length) return;
      pending = {};
      setState(keys, "Saving…");
      try {
        await api("PUT", `${base}/draft`, batch);
        setState(keys.filter((k) => !(k in pending)), "Saved");
      } catch (err) {
        pending = { ...batch, ...pending };
        setState(keys, "Not saved");
        showError(err.message);
      }
    });
    return inFlight;
  }

  function flushOnLeave() {
    if (!Object.keys(pending).length) return;
    const batch = pending;
    pending = {};
    api("PUT", `${base}/draft`, batch, true).catch(() => {});
  }
  window.addEventListener("pagehide", flushOnLeave);
  document.addEventListener("visibilitychange", () => { if (document.hidden) flush(); });

  // Finish saving before moving to another page.
  document.addEventListener("click", async (event) => {
    const link = event.target.closest("a[href]");
    if (!link || link.getAttribute("href").startsWith("#") || link.origin !== location.origin) return;
    if (event.ctrlKey || event.metaKey || event.shiftKey || !Object.keys(pending).length) return;
    event.preventDefault();
    await flush();
    location.href = link.href;
  });

  const notes = $("[data-notes]");
  notes.addEventListener("input", () => queueSave("notes", notes.value));

  /* ---------- Errors and completion ---------- */
  const globalError = $("[data-global-error]");
  function showError(message) {
    globalError.textContent = message;
    globalError.hidden = !message;
  }

  $$("[data-complete]").forEach((button) => {
    button.addEventListener("click", async () => {
      const buttons = $$("[data-complete]");
      buttons.forEach((b) => { b.disabled = true; });
      showError("");
      try {
        const data = await api("PUT", `${base}/completion`, { is_completed: !state.completed });
        state.completed = data.is_completed;
        buttons.forEach((b) => {
          b.classList.toggle("is-done", state.completed);
          b.setAttribute("aria-pressed", String(state.completed));
          b.textContent = state.completed ? "✓ Completed" : "Mark as completed";
          b.title = state.completed ? "Click to mark as not completed" : "";
        });
        $("[data-level-count]").textContent = data.level.completed;
        $("[data-level-bar]").style.width = `${data.level.percent}%`;
        const side = $(`[data-side="${state.slug}"]`);
        side.classList.toggle("done", state.completed);
        const num = $(".num", side);
        num.textContent = state.completed ? "✓" : num.dataset.number;
      } catch (err) {
        showError(err.message);
        globalError.scrollIntoView({ block: "center" });
      } finally {
        buttons.forEach((b) => { b.disabled = false; });
      }
    });
  });

  /* ---------- Editors ---------- */
  const resultBox = $("[data-result]");

  function showOutput(kind, { stdout = "", stderr = "", meta = "" }) {
    const wrap = $(`[data-output-wrap="${kind}"]`);
    if (wrap) wrap.hidden = false;
    const out = $(`[data-output="${kind}"]`);
    out.replaceChildren();
    if (stdout) out.append(el("span", "", stdout));
    if (stderr) out.append(el("span", "stderr", (stdout && !stdout.endsWith("\n") ? "\n" : "") + stderr));
    if (!stdout && !stderr) out.append(el("span", "placeholder", "(The program printed nothing.)"));
    $(`[data-meta="${kind}"]`).textContent = meta;
  }

  function showResult(data) {
    const wrap = $('[data-output-wrap="exercise"]');
    wrap.hidden = true;
    resultBox.className = `result ${data.passed ? "pass" : "fail"}`;
    resultBox.replaceChildren(el("strong", "", (data.passed ? "Passed. " : "Not yet. ") + data.message));
    const d = data.details || {};
    if (!data.passed && d.total > 1) resultBox.append(el("p", "small", `Test ${d.test} of ${d.total}`));
    const add = (label, value, cls = "") => {
      if (value === undefined || value === null) return;
      resultBox.append(el("div", "out-label", label), el("pre", `output ${cls}`, value === "" ? "(empty)" : value));
    };
    add("Input used", d.stdin);
    add("Files used", d.files);
    add("Expected output", d.expected, "expected");
    if (d.output || !d.error) add("Your output", d.output);
    add("Error", d.error, "stderr");
    resultBox.hidden = false;
    if (data.exercise_passed) $("[data-passed]").hidden = false;
  }

  /* Light highlighting for lessons where the learner edits something other than Python. */
  const PATTERNS = {
    dockerfile: [
      [/^#.*/y, "comment"],
      [/^(FROM|RUN|CMD|EXPOSE|ENV|COPY|ADD|ENTRYPOINT|USER|WORKDIR|ARG|VOLUME|HEALTHCHECK|LABEL)\b/iy, "keyword"],
      [/"[^"]*"?|'[^']*'?/y, "string"],
      [/(?<![\w.:-])\d+\b/y, "number"],
    ],
    yaml: [
      [/(?<!\S)#.*/y, "comment"],
      [/[\w.-]+(?=:(\s|$))/y, "def"],
      [/"[^"]*"?|'[^']*'?/y, "string"],
      [/(?<![\w.:/-])(true|false|null|\d+)\b/y, "number"],
    ],
    shell: [
      [/(?<!\S)#.*/y, "comment"],
      [/(?<=^\s*(\$ )?)[\w-]+/y, "builtin"],
      [/(?<=git\s+)[\w-]+/y, "keyword"],
      [/"[^"]*"?|'[^']*'?/y, "string"],
      [/(?<=\s)--?[a-zA-Z][\w-]*/y, "def"],
    ],
    html: [
      [/(<!--.*?(-->|$)|\{#.*?(#\}|$))/y, "comment"],
      [/(\{\{.*?(\}\}|$)|\{%.*?(%\}|$))/y, "keyword"],
      [/<\/?[\w!]+|\/?>/y, "builtin"],
      [/(?<==)("[^"]*"?|'[^']*'?)/y, "string"],
    ],
  };

  function languageOf(file) {
    if (file === "main.py") return "python";
    if (file.endsWith("Dockerfile")) return "dockerfile";
    if (file.endsWith(".yaml")) return "yaml";
    if (file.endsWith(".html")) return "html";
    if (file === "commands.txt") return "shell";
    return "text/plain";
  }

  if (window.CodeMirror) {
    for (const [name, rules] of Object.entries(PATTERNS)) {
      CodeMirror.defineMode(name, () => ({
        token(stream) {
          for (const [re, style] of rules) {
            re.lastIndex = stream.pos;
            const m = re.exec(stream.string);
            if (m && m[0]) {
              stream.pos += m[0].length;
              return style;
            }
          }
          stream.next();
          return null;
        },
      }));
    }
  }

  function createEditor(textarea, initial, onRun, file) {
    const mode = languageOf(file);
    const indent = mode === "yaml" || mode === "html" ? 2 : 4;
    textarea.value = initial;
    if (!window.CodeMirror) {
      textarea.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") onRun();
      });
      return {
        get: () => textarea.value,
        set: (v) => { textarea.value = v; },
        onChange: (fn) => textarea.addEventListener("input", fn),
      };
    }
    const cm = CodeMirror.fromTextArea(textarea, {
      mode,
      lineNumbers: true,
      indentUnit: indent,
      tabSize: indent,
      indentWithTabs: false,
      matchBrackets: true,
      styleActiveLine: true,
      viewportMargin: Infinity,
      screenReaderLabel: textarea.getAttribute("aria-label"),
      extraKeys: {
        "Ctrl-Enter": () => onRun(),
        "Cmd-Enter": () => onRun(),
        Tab: (c) => (c.somethingSelected() ? c.indentSelection("add") : c.execCommand("insertSoftTab")),
        "Shift-Tab": "indentLess",
      },
    });
    return {
      get: () => cm.getValue(),
      set: (v) => cm.setValue(v),
      onChange: (fn) => cm.on("change", fn),
    };
  }

  for (const [kind, field] of [["example", "saved_code"], ["exercise", "saved_exercise_code"]]) {
    const root = $(`[data-editor="${kind}"]`);
    const runButton = $("[data-run]", root);
    const checkButton = $("[data-check]", root);
    const stdin = $("[data-stdin]", root);
    const { original, code } = state[kind];
    let busy = false;

    async function withBusy(button, label, task) {
      if (busy) return;
      busy = true;
      const text = button.textContent;
      button.textContent = label;
      [runButton, checkButton].forEach((b) => b && (b.disabled = true));
      try {
        await task();
      } finally {
        busy = false;
        button.textContent = text;
        [runButton, checkButton].forEach((b) => b && (b.disabled = false));
      }
    }

    const run = () => withBusy(runButton, "Running…", async () => {
      if (kind === "exercise") resultBox.hidden = true;
      try {
        const data = await api("POST", "/api/run", {
          code: editor.get(), stdin: stdin ? stdin.value : "", slug: state.slug, part: kind,
        });
        showOutput(kind, { ...data, meta: `· ${data.status === "ok" ? "finished" : "stopped"} in ${data.duration_ms} ms` });
      } catch (err) {
        showOutput(kind, { stderr: err.message });
      }
    });

    const editor = createEditor($(".editor-fallback", root), code, run, $(".file", root).textContent.trim());
    editor.onChange(() => {
      const value = editor.get();
      queueSave(field, value === original ? null : value);
    });
    runButton.addEventListener("click", run);
    $("[data-reset]", root).addEventListener("click", () => {
      editor.set(original);
      if (stdin) stdin.value = state[kind].stdin.replace(/\n+$/, "");
    });
    if (stdin) {
      stdin.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") run();
      });
    }
    if (checkButton) {
      checkButton.addEventListener("click", () => withBusy(checkButton, "Checking…", async () => {
        try {
          showResult(await api("POST", `${base}/exercise/check`, { code: editor.get() }));
        } catch (err) {
          showResult({ passed: false, message: err.message });
        }
      }));
    }
  }

  /* Collapse the lesson list on small screens. */
  const narrow = window.matchMedia("(max-width: 860px)");
  const panel = $(".side-panel");
  const syncPanel = () => { panel.open = !narrow.matches; };
  syncPanel();
  narrow.addEventListener("change", syncPanel);
  $("summary", panel).addEventListener("click", (e) => { if (!narrow.matches) e.preventDefault(); });

  // Also save pending edits before logging out.
  const logout = $('.account form');
  logout.addEventListener("submit", async (e) => {
    if (!Object.keys(pending).length) return;
    e.preventDefault();
    await flush();
    logout.submit();
  });
})();
