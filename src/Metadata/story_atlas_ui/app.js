/* Pathfinder Story Atlas — Client Logic (25.3.1, 100% offline, DOM-safe) */
(() => {
  "use strict";

  const root = document.documentElement;
  const $ = (id) => document.getElementById(id);

  const state = {
    game: "WOTR",
    lang: "ru",
    status: { WOTR: null, KM: null },
    trees: { WOTR: null, KM: null },
    actCache: new Map(),
    openActs: new Set(),
    view: { type: "overview" },
    history: [],
    histIdx: -1,
    search: { query: "", kind: "", items: [], total: 0, cursor: null, revision: null },
    selectedGuid: null,
    mapDensity: "normal",
    mapZoom: 1.0,
    mapShowAll: false,
    sidebarCollapsed: false,
    saves: { A: null, B: null },
  };

  const DENSITY_SPECS = {
    compact: { nodeW: 186, nodeH: 34, gapY: 6, colGap: 36, titleMax: 24, subMax: 27, yTitle: 14, ySub: 27 },
    normal:  { nodeW: 214, nodeH: 42, gapY: 9, colGap: 44, titleMax: 27, subMax: 30, yTitle: 17, ySub: 32 },
    large:   { nodeW: 248, nodeH: 50, gapY: 11, colGap: 52, titleMax: 31, subMax: 34, yTitle: 20, ySub: 38 },
  };

    let activeDrag = null;
    window.addEventListener("mousemove", (ev) => {
      if (!activeDrag) return;
      activeDrag.canvas.scrollLeft = activeDrag.sl - (ev.clientX - activeDrag.x);
      activeDrag.canvas.scrollTop = activeDrag.st - (ev.clientY - activeDrag.y);
    });
    window.addEventListener("mouseup", () => {
      if (!activeDrag) return;
      activeDrag.canvas.classList.remove("dragging");
      activeDrag = null;
    });

  /* ---------- Preferences & Cookies ---------- */
  function readCookie(name) {
    const entry = document.cookie.split("; ").find((s) => s.startsWith(name + "="));
    return entry ? decodeURIComponent(entry.split("=")[1]) : null;
  }

  function writeCookie(name, value) {
    document.cookie = `${name}=${encodeURIComponent(value)}; Max-Age=31536000; Path=/; SameSite=Strict`;
  }

  function applyTheme(theme) {
    const val = theme === "light" ? "light" : "dark";
    root.dataset.theme = val;
    writeCookie("pfkit_theme", val);
    $("themeToggle").textContent = val === "dark" ? "☼ Светлая" : "☾ Тёмная";
  }

  function applyAccent(accent) {
    const val = ["green", "gold", "purple"].includes(accent) ? accent : "green";
    root.dataset.accent = val;
    writeCookie("pfkit_accent", val);
    for (const [id, key] of [["accentGreen", "green"], ["accentGold", "gold"], ["accentPurple", "purple"]]) {
      $(id).setAttribute("aria-pressed", String(key === val));
    }
  }

  function applyLang(lang, rerender = true) {
    const val = lang === "en" ? "en" : "ru";
    state.lang = val;
    writeCookie("pfkit_lang", val);
    $("langRU").setAttribute("aria-pressed", String(val === "ru"));
    $("langEN").setAttribute("aria-pressed", String(val === "en"));
    if (rerender) {
      renderActTree();
      renderCurrentView();
    }
  }

  function applySidebar(collapsed) {
    state.sidebarCollapsed = Boolean(collapsed);
    writeCookie("pfkit_sidebar", state.sidebarCollapsed ? "1" : "0");
    $("workspace").classList.toggle("sidebar-collapsed", state.sidebarCollapsed);
    $("sidebarToggle").setAttribute("aria-pressed", String(state.sidebarCollapsed));
    $("sidebarToggle").textContent = state.sidebarCollapsed ? "◧ Показать каталог" : "◧ Каталог";
  }

  function applyDensity(density) {
    state.mapDensity = DENSITY_SPECS[density] ? density : "normal";
    writeCookie("pfkit_density", state.mapDensity);
  }

  function applyZoom(zoom) {
    const clamped = Math.max(0.45, Math.min(1.8, Math.round(zoom * 100) / 100));
    state.mapZoom = clamped;
    writeCookie("pfkit_zoom", String(clamped));
  }

  /* ---------- DOM Helpers (XSS-safe: never innerHTML user/game text) ---------- */
  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
      else if (k === "dataset") Object.assign(node.dataset, v);
      else node.setAttribute(k, String(v));
    }
    for (const ch of children.flat()) {
      if (ch === null || ch === undefined || ch === false) continue;
      node.append(typeof ch === "string" ? document.createTextNode(ch) : ch);
    }
    return node;
  }

  function svgEl(tag, attrs = {}, ...children) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined) continue;
      if (k === "text") node.textContent = v;
      else node.setAttribute(k, String(v));
    }
    for (const ch of children.flat()) {
      if (ch) node.append(ch);
    }
    return node;
  }

  let toastTimer = null;
  function showToast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 2200);
  }

  async function copyText(text, label = "Скопировано") {
    try {
      await navigator.clipboard.writeText(text);
      showToast(`${label}: ${text.slice(0, 48)}${text.length > 48 ? "…" : ""}`);
    } catch {
      showToast("Не удалось скопировать в буфер обмена");
    }
  }

  function cleanGameText(str) {
    if (!str) return "";
    return str
      .replace(/\{mf\|([^|}]*)\|([^}]*)\}/gi, (_, m, f) => {
        if (m && f) return `${m}/${f}`;
        if (m) return `(${m})`;
        if (f) return `(${f})`;
        return "";
      })
      .replace(/\{\/?[ngdmbc]\b[^}]*\}/gi, "")
      .replace(/\s+\n/g, "\n")
      .trim();
  }

  function makeHighlightedSpan(text, query) {
    const span = el("span");
    if (!text) return span;
    const q = (query || "").trim();
    if (!q || q.length < 2) {
      span.textContent = text;
      return span;
    }
    const low = text.toLowerCase();
    const qlow = q.toLowerCase();
    let idx = 0;
    let hit = low.indexOf(qlow, idx);
    while (hit !== -1) {
      if (hit > idx) span.append(document.createTextNode(text.slice(idx, hit)));
      span.append(el("mark", { class: "hl", text: text.slice(hit, hit + q.length) }));
      idx = hit + q.length;
      hit = low.indexOf(qlow, idx);
    }
    if (idx < text.length) span.append(document.createTextNode(text.slice(idx)));
    return span;
  }

  function formatRoles(roles, ops) {
    const ru = state.lang !== "en";
    const roleMap = ru ? { writer: "меняет", reader: "проверяет" } : { writer: "writer", reader: "reader" };
    const opMap = ru
      ? { GiveObjective: "выдаёт цель", SetObjectiveStatus: "статус цели", CompleteQuest: "завершает", ObjectiveStatus: "условие цели", QuestStatus: "условие квеста" }
      : {};
    const rStr = (roles || []).map((r) => roleMap[r] || r).join("/");
    const oStr = ops?.length ? (opMap[ops[0]] || ops[0]) : "";
    return oStr ? `${rStr} · ${oStr}` : rStr;
  }

  function pickLocalized(obj, fallback = "") {
    if (!obj) return fallback;
    if (typeof obj === "string") return cleanGameText(obj);
    const primary = state.lang === "en" ? obj.en : obj.ru;
    const secondary = state.lang === "en" ? obj.ru : obj.en;
    return cleanGameText((primary && primary.trim()) || (secondary && secondary.trim()) || fallback);
  }

  function pickFieldText(textObj, fields = ["Title", "DisplayName", "Description", "Text"]) {
    if (!textObj) return "";
    for (const f of fields) {
      if (textObj[f]) {
        const val = pickLocalized(textObj[f]);
        if (val) return val;
      }
    }
    for (const v of Object.values(textObj)) {
      const val = pickLocalized(v);
      if (val) return val;
    }
    return "";
  }

  function truncate(s, max = 30) {
    if (!s) return "";
    return s.length > max ? s.slice(0, max - 1) + "…" : s;
  }

  /* ---------- API & Heartbeat ---------- */
  async function api(payload) {
    const resp = await fetch("api", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const body = await resp.json();
    if (!body.ok) {
      const err = new Error(body.message || body.error || "Ошибка запроса");
      err.code = body.error;
      throw err;
    }
    return body.data;
  }

  function sendLifecycle(action) {
    try {
      fetch("api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
        keepalive: true,
      }).catch(() => {});
    } catch {}
  }

  setInterval(() => sendLifecycle("ping"), 30000);
  window.addEventListener("pagehide", () => sendLifecycle("leave"));

  /* ---------- Navigation History ---------- */
  function navigate(view, push = true) {
    if (push) {
      state.history = state.history.slice(0, state.histIdx + 1);
      state.history.push(view);
      state.histIdx = state.history.length - 1;
    }
    state.view = view;
    state.selectedGuid = view.guid || null;
    updateNavButtons();
    renderCurrentView();
    highlightSelectedInTree();
  }

  function goBack() {
    if (state.histIdx > 0) {
      state.histIdx -= 1;
      navigate(state.history[state.histIdx], false);
    }
  }

  function goForward() {
    if (state.histIdx < state.history.length - 1) {
      state.histIdx += 1;
      navigate(state.history[state.histIdx], false);
    }
  }

  function updateNavButtons() {
    $("navBack").disabled = state.histIdx <= 0;
    $("navForward").disabled = state.histIdx >= state.history.length - 1;
  }

  function setBreadcrumbs(parts) {
    const bc = $("breadcrumbs");
    bc.replaceChildren();
    parts.forEach((p, idx) => {
      if (idx > 0) bc.append(el("span", { text: "›" }));
      if (p.onClick) {
        bc.append(el("button", { class: "btn-ghost", type: "button", text: p.label, onclick: p.onClick }));
      } else {
        bc.append(el("span", { text: p.label }));
      }
    });
  }

  /* ---------- Game Switch & Status ---------- */
  async function loadStatus() {
    const data = await api({ action: "status" });
    state.status = data.games;
    for (const g of ["WOTR", "KM"]) {
      const dot = $(g === "WOTR" ? "dotWOTR" : "dotKM");
      dot.className = "dot " + (state.status[g]?.available ? "ok" : "missing");
    }
    // Default to available game if WOTR is missing but KM is present
    if (!state.status.WOTR?.available && state.status.KM?.available) {
      state.game = "KM";
    }
    await selectGame(state.game, true);
  }

  async function selectGame(game, initial = false) {
    state.game = game;
    $("gameWOTR").setAttribute("aria-pressed", String(game === "WOTR"));
    $("gameKM").setAttribute("aria-pressed", String(game === "KM"));

    // Reset search state on game switch so previous game counts do not linger
    state.search = { query: "", kind: "", items: [], total: 0, cursor: null, revision: null };
    $("searchBadge").hidden = true;
    $("searchMeta").textContent = "";
    $("searchResults").replaceChildren();
    $("searchMore").hidden = true;
    switchSidebarTab("catalog");

    const st = state.status[game];
    const badge = $("statusBadge");
    badge.textContent = st?.available
      ? `${game} · rev ${(st.revision || "").slice(0, 8)} · стат. дамп`
      : `${game} · снимок не собран`;
    badge.title = st?.available
      ? "Данные построены по локальному статическому дампу; версия дампа не доказывает версию установленной игры и не включает динамические патчи модов."
      : "";
    updateSaveBarUi();

    if (!st?.available) {
      $("actTree").replaceChildren(el("p", { class: "pane-meta", text: `Снимок ${game} отсутствует.` }));
      navigate({ type: "missing", game }, !initial || state.history.length === 0);
      return;
    }

    if (!state.trees[game]) {
      state.trees[game] = await api({ action: "tree", game });
    }
    renderActTree();
    navigate({ type: "overview", game }, !initial || state.history.length === 0);
  }

  /* ---------- Left Sidebar: Act Tree ---------- */
  function switchSidebarTab(tab) {
    const isCat = tab === "catalog";
    $("tabCatalog").setAttribute("aria-selected", String(isCat));
    $("tabSearch").setAttribute("aria-selected", String(!isCat));
    $("catalogPane").hidden = !isCat;
    $("searchPane").hidden = isCat;
  }

  function renderActTree() {
    const container = $("actTree");
    container.replaceChildren();
    const tree = state.trees[state.game];
    if (!tree) return;

    const filterText = ($("treeFilter").value || "").trim().toLowerCase();
    for (const act of tree.acts) {
      const label = pickLocalized(act.label, act.id);
      const counts = act.counts;
      const total = (counts.quests || 0) + (counts.books || 0) + (counts.dialogs || 0) + (counts.etudes || 0);
      if (total === 0) continue;

      if (filterText && !label.toLowerCase().includes(filterText) && !act.id.toLowerCase().includes(filterText)) {
        // Still allow if cached items match filter
        const anyCachedMatch = ["quest", "book", "dialog", "etude"].some((cat) => {
          const cached = state.actCache.get(`${state.game}:${act.id}:${cat}`);
          return cached && cached.items.some((it) =>
            it.name.toLowerCase().includes(filterText) ||
            (it.title?.ru || "").toLowerCase().includes(filterText) ||
            (it.title?.en || "").toLowerCase().includes(filterText)
          );
        });
        if (!anyCachedMatch) continue;
      }

      const countsStr = [];
      if (counts.quests) countsStr.push(`${counts.quests} кв`);
      if (counts.books) countsStr.push(`${counts.books} кн`);
      if (counts.dialogs) countsStr.push(`${counts.dialogs} д`);

      const summary = el("summary", {},
        el("span", { text: label }),
        el("span", { class: "act-counts", text: countsStr.join(" · ") || `${counts.etudes} эт` })
      );
      const body = el("div", { class: "act-body" });
      const actKey = `${state.game}:${act.id}`;
      const details = el("details", { class: "act-node", dataset: { act: act.id } }, summary, body);

      const defaultCat = counts.quests ? "quest" : (counts.books ? "book" : (counts.dialogs ? "dialog" : "etude"));
      details.addEventListener("toggle", () => {
        if (details.open) {
          state.openActs.add(actKey);
          if (!body.dataset.loaded) {
            body.dataset.loaded = "1";
            loadActCategory(body, act, defaultCat);
          }
        } else {
          state.openActs.delete(actKey);
        }
      });

      if (state.openActs.has(actKey)) {
        details.open = true;
      }

      container.append(details);
    }
  }

  async function loadActCategory(body, act, category) {
    body.replaceChildren();
    const cats = [
      ["quest", "Квесты", act.counts.quests],
      ["book", "Книжные", act.counts.books],
      ["dialog", "Диалоги", act.counts.dialogs],
      ["etude", "Этюды", act.counts.etudes],
    ].filter(([, , n]) => n > 0);

    const catRow = el("div", { class: "cat-row" });
    for (const [key, label, n] of cats) {
      catRow.append(el("button", {
        type: "button",
        class: "cat-btn" + (key === category ? " active" : ""),
        text: `${label} (${n})`,
        onclick: () => loadActCategory(body, act, key),
      }));
    }
    const listWrap = el("div", {}, el("div", { class: "pane-meta", text: "Загрузка..." }));
    body.append(catRow, listWrap);

    const cacheKey = `${state.game}:${act.id}:${category}`;
    let data = state.actCache.get(cacheKey);
    if (!data) {
      try {
        data = await api({ action: "act_items", game: state.game, act: act.id, category, limit: 400 });
        state.actCache.set(cacheKey, data);
      } catch (err) {
        listWrap.replaceChildren(el("div", { class: "pane-meta", text: `Ошибка: ${err.message}` }));
        return;
      }
    }

    renderActItems(listWrap, data, category);
  }

  function renderActItems(container, data, category) {
    container.replaceChildren();
    const filter = ($("treeFilter").value || "").trim().toLowerCase();
    const items = data.items.filter((it) => {
      if (!filter) return true;
      return it.name.toLowerCase().includes(filter)
        || (it.title?.ru || "").toLowerCase().includes(filter)
        || (it.title?.en || "").toLowerCase().includes(filter)
        || (it.subgroup || "").toLowerCase().includes(filter);
    });

    if (!items.length) {
      container.append(el("div", { class: "pane-meta", text: "Нет совпадений в этом разделе." }));
      return;
    }

    // Group by subgroup when there are many items (locations / companions)
    const useGroups = items.length > 14 && (category === "dialog" || category === "etude");
    if (useGroups) {
      const grouped = new Map();
      for (const it of items) {
        const key = it.subgroup || "Общее";
        if (!grouped.has(key)) grouped.set(key, []);
        grouped.get(key).push(it);
      }
      for (const [grp, arr] of [...grouped.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
        container.append(el("div", { class: "tree-subgroup", text: `${grp} (${arr.length})` }));
        for (const it of arr) container.append(makeTreeItemButton(it, category));
      }
    } else {
      for (const it of items) container.append(makeTreeItemButton(it, category));
    }

    if (data.truncated) {
      container.append(el("div", { class: "pane-meta", text: `Показаны первые ${data.items.length} из ${data.total}. Уточните через поиск.` }));
    }
  }

  function makeTreeItemButton(it, category) {
    const display = pickLocalized(it.title, it.name);
    const showSub = display !== it.name;
    const btn = el("button", {
      type: "button",
      class: "tree-item" + (state.selectedGuid === it.guid ? " selected" : ""),
      dataset: { guid: it.guid },
      onclick: () => openEntity(category, it.guid, it.name),
    },
      el("span", { text: display }),
      showSub ? el("span", { class: "sub", text: it.name }) : null
    );
    return btn;
  }

  function highlightSelectedInTree() {
    for (const btn of document.querySelectorAll(".tree-item")) {
      btn.classList.toggle("selected", btn.dataset.guid === state.selectedGuid);
    }
  }

  function openEntity(category, guid, name = "") {
    if (category === "quest" || category === "BlueprintQuest") {
      navigate({ type: "quest", game: state.game, guid, name });
    } else if (category === "dialog" || category === "book" || category === "BlueprintDialog") {
      navigate({ type: "dialog", game: state.game, guid, name });
    } else {
      navigate({ type: "impact", game: state.game, guid, name });
    }
  }

  /* ---------- Search ---------- */
  async function runSearch(append = false) {
    const query = ($("searchInput").value || "").trim();
    const kind = $("searchKind").value || "";
    $("searchClear").hidden = !query;
    if (!query) return;

    const st = state.status[state.game];
    if (!st?.available) {
      showToast(`Сначала соберите снимок ${state.game}`);
      return;
    }

    switchSidebarTab("search");
    if (!append) {
      $("searchResults").replaceChildren(el("div", { class: "pane-meta", text: "Идёт поиск..." }));
      $("searchMore").hidden = true;
    }

    try {
      const payload = { action: "search", game: state.game, query, kind: kind || undefined, limit: 30 };
      if (append && state.search.cursor) {
        payload.cursor = state.search.cursor;
        payload.revision = state.search.revision;
      }
      const data = await api(payload);
      if (!append) {
        state.search = { query, kind, items: data.items, total: data.total, cursor: data.next_cursor, revision: data.revision };
      } else {
        state.search.items.push(...data.items);
        state.search.cursor = data.next_cursor;
      }
      renderSearchResults();
    } catch (err) {
      $("searchResults").replaceChildren(el("div", { class: "pane-meta", text: `Ошибка поиска: ${err.message}` }));
    }
  }

  function renderSearchResults() {
    const box = $("searchResults");
    box.replaceChildren();
    const { items, total, cursor, query } = state.search;
    $("searchBadge").textContent = String(total);
    $("searchBadge").hidden = false;
    $("searchMeta").textContent = `«${query}» — найдено ${total} (показано ${items.length})`;

    if (!items.length) {
      box.append(el("div", { class: "pane-meta", text: "Ничего не найдено. Попробуйте другой запрос или уберите фильтр типа." }));
      $("searchMore").hidden = true;
      return;
    }

    for (const it of items) {
      const snippet = pickLocalized(it.snippet, "");
      const kindShort = it.kind;
      const card = el("button", {
        type: "button",
        class: "search-card",
        onclick: () => openSearchResult(it),
      },
        el("div", { class: "search-card-head" },
          el("span", { class: "search-card-name" }, makeHighlightedSpan(it.name, query)),
          el("span", { class: "badge", text: kindShort })
        ),
        el("div", { class: "pane-meta", text: `${it.act || "other"} · ${it.guid.slice(0, 8)}` }),
        snippet ? el("div", { class: "search-card-snip" }, makeHighlightedSpan(snippet, query)) : null
      );
      box.append(card);
    }

    $("searchMore").hidden = !cursor;
  }

  function openSearchResult(it) {
    if (it.kind === "Quest") {
      navigate({ type: "quest", game: state.game, guid: it.guid, name: it.name });
    } else if (it.kind === "Dialog") {
      navigate({ type: "dialog", game: state.game, guid: it.guid, name: it.name });
    } else if (it.dialog_guid) {
      navigate({ type: "dialog", game: state.game, guid: it.dialog_guid, focusGuid: it.guid, name: it.name });
    } else if (it.kind === "Etude" || it.kind === "UnlockableFlag" || it.kind === "QuestObjective") {
      navigate({ type: "impact", game: state.game, guid: it.guid, name: it.name });
    } else {
      navigate({ type: "impact", game: state.game, guid: it.guid, name: it.name });
    }
  }

  /* ---------- Main View Router ---------- */
  let renderSeq = 0;
  async function renderCurrentView() {
    const seq = ++renderSeq;
    const view = state.view;
    const main = $("mainView");

    if (view.type === "missing") {
      renderMissingSnapshot(main, view.game);
      return;
    }
    if (view.type === "overview") {
      renderOverview(main);
      return;
    }
    if (view.type === "quest") {
      await renderQuestView(main, view.guid, seq);
      return;
    }
    if (view.type === "dialog") {
      await renderDialogView(main, view.guid, view.focusGuid || null, view.rootNode || null, seq);
      return;
    }
    if (view.type === "impact") {
      await renderImpactView(main, view.guid, seq);
      return;
    }
    if (view.type === "reactivity") {
      if (window.StoryAtlasInspector) {
        await window.StoryAtlasInspector.renderReactivityView(main, {
          game: state.game,
          api,
          setBreadcrumbs,
          onGoOverview: () => navigate({ type: "overview", game: state.game }),
          onOpenDialog: (dlgGuid, focusGuid) => navigate({ type: "dialog", game: state.game, guid: dlgGuid, focusGuid }),
          onOpenImpact: (guid, name) => navigate({ type: "impact", game: state.game, guid, name }),
        });
      }
      return;
    }
    if (view.type === "save_diff") {
      renderSaveDiffView(main);
    }
  }

  function renderMissingSnapshot(main, game) {
    const st = state.status[game] || { buildCommand: `py -3.13 -B src/Metadata/story_atlas.py ${game} build` };
    const other = game === "WOTR" ? "KM" : "WOTR";
    const otherAvail = state.status[other]?.available;

    setBreadcrumbs([{ label: game }, { label: "Снимок не собран" }]);
    main.replaceChildren(
      el("section", { class: "missing-panel" },
        el("h1", { class: "page-title", text: `Снимок ${game} ещё не собран` }),
        el("p", {
          class: "lead-desc",
          text: `Локальная база artifacts/story-atlas/${game}.sqlite отсутствует или несовместима. Соберите её одной командой из корня репозитория (игра и Steam могут быть закрыты):`,
        }),
        el("div", { class: "code-box" },
          el("code", { text: st.buildCommand }),
          el("button", { class: "btn-primary", type: "button", text: "Копировать", onclick: () => copyText(st.buildCommand, "Команда скопирована") })
        ),
        otherAvail ? el("button", {
          class: "btn-outline",
          type: "button",
          text: `Переключиться на ${other === "WOTR" ? "Wrath of the Righteous" : "Kingmaker"}`,
          onclick: () => selectGame(other),
        }) : null
      )
    );
  }

  function renderOverview(main) {
    const st = state.status[state.game];
    if (!st?.available) return renderMissingSnapshot(main, state.game);
    const sum = st.summary || {};
    const gameLabel = state.game === "WOTR" ? "Pathfinder: Wrath of the Righteous" : "Pathfinder: Kingmaker";
    setBreadcrumbs([{ label: gameLabel }, { label: "Обзор" }]);

    const stats = [
      [sum.quests ?? 0, "Квестов"],
      [sum.dialogs ?? 0, "Диалогов"],
      [sum.books ?? 0, "Книжных эпизодов"],
      [sum.etudes ?? 0, "Этюдов"],
      [sum.flags ?? 0, "Флагов"],
    ];

    const featured = st.featured || { quests: [], dialogs: [] };
    const questLinks = featured.quests.map((q) =>
      el("button", {
        type: "button",
        class: "link-row",
        onclick: () => navigate({ type: "quest", game: state.game, guid: q.guid, name: q.name }),
      },
        el("span", {},
          el("span", { class: "title", text: pickLocalized(q.title, q.name) }),
          el("span", { class: "sub", text: `${q.name} · ${q.act || "other"}` })
        ),
        el("span", { class: "badge quest", text: "Макро-карта" })
      )
    );

    const dialogLinks = featured.dialogs.map((d) =>
      el("button", {
        type: "button",
        class: "link-row",
        onclick: () => navigate({ type: "dialog", game: state.game, guid: d.guid, name: d.name }),
      },
        el("span", {},
          el("span", { class: "title", text: d.name }),
          el("span", { class: "sub", text: `${d.dialogType} · ${d.act || "other"}` })
        ),
        el("span", { class: "badge dialog", text: "Диалог" })
      )
    );

    main.replaceChildren(
      el("h1", { class: "page-title", text: gameLabel }),
      el("p", {
        class: "lead-desc",
        text: "Выберите главу в каталоге слева, найдите любую фразу или GUID через поиск (клавиша «/»), либо откройте одну из контрольных макро-карт ниже.",
      }),
      el("div", { class: "overview-grid" },
        stats.map(([val, lbl]) => el("div", { class: "stat-box" },
          el("strong", { text: Number(val).toLocaleString("ru-RU") }),
          el("span", { text: lbl })
        ))
      ),
      el("div", { class: "featured-cols" },
        el("section", { class: "panel-card" },
          el("h2", { class: "section-title mt-0", text: "Контрольные макро-карты квестов" }),
          el("div", { class: "link-list" }, questLinks.length ? questLinks : el("p", { class: "pane-meta", text: "Раскройте любой акт в каталоге слева." }))
        ),
        el("section", { class: "panel-card" },
          el("h2", { class: "section-title mt-0", text: "Знаковые диалоги и книжные эпизоды" }),
          el("div", { class: "link-list" }, dialogLinks.length ? dialogLinks : el("p", { class: "pane-meta", text: "Раскройте любой акт в каталоге слева." }))
        )
      )
    );
  }

  /* ---------- Quest Macro-Map View ---------- */
  async function renderQuestView(main, guid, seq = renderSeq) {
    main.replaceChildren(el("div", { class: "pane-meta", text: "Загрузка макро-карты квеста..." }));
    let data;
    try {
      data = await api({ action: "quest_map", game: state.game, guid });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `Не удалось загрузить квест: ${err.message}` }));
      return;
    }
    if (seq !== renderSeq) return;

    const q = data.quest;
    const title = pickFieldText(q.text, ["Title", "DisplayName", "Name"]) || q.name;
    const desc = pickFieldText(q.text, ["Description", "CompletionText"]);

    setBreadcrumbs([
      { label: state.game, onClick: () => navigate({ type: "overview", game: state.game }) },
      { label: q.act || "other" },
      { label: title },
    ]);

    const activeSaveA = state.saves.A && state.saves.A.game === state.game ? state.saves.A : null;
    const activeSaveB = state.saves.B && state.saves.B.game === state.game ? state.saves.B : null;
    const activeSave = activeSaveB || activeSaveA;
    const qSaveSt = activeSave && window.StoryAtlasSave ? window.StoryAtlasSave.evaluateQuestEntity("quest", q.guid, activeSave) : null;
    const qSaveASt = activeSaveA && activeSaveB && window.StoryAtlasSave ? window.StoryAtlasSave.evaluateQuestEntity("quest", q.guid, activeSaveA) : null;

    const head = el("section", {},
      el("h1", { class: "page-title", text: title }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge quest", text: "Квест" }),
        qSaveSt ? el("span", { class: `badge sv-q-${qSaveSt.toLowerCase()}`, text: qSaveASt && qSaveASt !== qSaveSt ? `Сейв: ${qSaveASt} → ${qSaveSt}` : `Сейв: ${qSaveSt}` }) : null,
        q.act && (q.act !== "other" || !q.group) ? el("span", { class: "badge", text: q.act }) : null,
        q.group ? el("span", { class: "badge", text: q.group }) : null,
        q.type ? el("span", { class: "badge", text: q.type }) : null,
        el("button", { class: "guid-chip", type: "button", text: q.name, title: "Скопировать техническое имя", onclick: () => copyText(q.name, "Имя") }),
        el("button", { class: "guid-chip", type: "button", text: q.guid, title: "Скопировать GUID", onclick: () => copyText(q.guid, "GUID") })
      ),
      desc ? el("p", { class: "lead-desc", text: desc }) : null
    );

    const macroSection = buildMacroMapSvg(data);

    // Objectives & Addendums
    const objCards = data.objectives.map((obj, idx) => {
      const oTitle = pickFieldText(obj.text, ["Title", "DisplayName"]) || obj.name;
      const oDesc = pickFieldText(obj.text, ["Description"]);
      const addNodes = (obj.addendums || []).map((a) => {
        const aText = pickFieldText(a.text, ["Description", "Title"]) || a.name;
        return el("div", { class: "addendum-item" },
          el("strong", { text: `Дополнение (${a.name}): ` }),
          el("span", { text: aText })
        );
      });

      const touchPills = (obj.touches || []).map((t) => {
        const isWriter = t.role === "writer";
        const label = `${t.op}${t.conditional ? " (усл.)" : ""}: ${t.dialogName || t.actorName}`;
        return el("button", {
          type: "button",
          class: `touch-pill ${isWriter ? "writer" : "reader"}`,
          title: t.dialogGuid ? "Открыть диалог" : "Открыть влияние",
          onclick: () => {
            if (t.dialogGuid) navigate({ type: "dialog", game: state.game, guid: t.dialogGuid, focusGuid: t.actorGuid });
            else navigate({ type: "impact", game: state.game, guid: t.actorGuid, name: t.actorName });
          },
        }, el("span", { text: label }));
      });

      const oSaveSt = activeSave && window.StoryAtlasSave ? window.StoryAtlasSave.evaluateQuestEntity("objective", obj.guid, activeSave) : null;
      const oSaveASt = activeSaveA && activeSaveB && window.StoryAtlasSave ? window.StoryAtlasSave.evaluateQuestEntity("objective", obj.guid, activeSaveA) : null;
      return el("article", { class: "obj-card" + (oSaveSt ? ` sv-q-${oSaveSt.toLowerCase()}` : ""), id: `obj-${obj.guid}` },
        el("div", { class: "obj-head" },
          el("span", { class: "obj-title", text: `${idx + 1}. ${oTitle}` }),
          oSaveSt ? el("span", { class: `badge sv-q-${oSaveSt.toLowerCase()}`, text: oSaveASt && oSaveASt !== oSaveSt ? `${oSaveASt} → ${oSaveSt}` : oSaveSt }) : null,
          el("button", { class: "guid-chip", type: "button", text: `${obj.name} · ${obj.guid.slice(0, 8)}`, onclick: () => copyText(obj.guid, "GUID цели") })
        ),
        oDesc ? el("p", { class: "obj-desc", text: oDesc }) : null,
        addNodes.length ? el("div", { class: "addendum-list" }, addNodes) : null,
        touchPills.length ? el("div", { class: "touch-pills" }, touchPills) : null
      );
    });

    // Related Dialogs & States lists
    const dlgList = el("section", { class: "panel-card" },
      el("h3", { class: "sub-title mt-0", text: `Участвующие диалоги (${data.dialogs.length})` }),
      el("div", { class: "link-list" },
        data.dialogs.length
          ? data.dialogs.map((d) => el("button", {
              type: "button",
              class: "link-row",
              onclick: () => navigate({ type: "dialog", game: state.game, guid: d.guid, name: d.name }),
            },
              el("span", {},
                el("span", { class: "title", text: d.name }),
                el("span", { class: "sub", text: `${d.dialogType} · ${d.act || "other"}` })
              ),
              el("span", { class: "badge dialog", text: "Открыть →" })
            ))
          : el("p", { class: "pane-meta", text: "Прямых диалогов не найдено." })
      )
    );

    const stateList = el("section", { class: "panel-card" },
      el("h3", { class: "sub-title mt-0", text: `Затрагиваемые этюды и флаги (${data.states.length})` }),
      el("div", { class: "link-list" },
        data.states.length
          ? data.states.map((s) => el("button", {
              type: "button",
              class: "link-row",
              onclick: () => navigate({ type: "impact", game: state.game, guid: s.guid, name: s.name }),
            },
              el("span", {},
                el("span", { class: "title", text: s.name }),
                el("span", { class: "sub", text: s.guid })
              ),
              el("span", { class: "badge " + (s.kind === "BlueprintEtude" ? "etude" : "flag"), text: s.kind.replace("Blueprint", "") })
            ))
          : el("p", { class: "pane-meta", text: "Связанных этюдов/флагов не найдено." })
      )
    );

    main.replaceChildren(
      head,
      macroSection,
      el("h2", { class: "section-title", text: `Цели и дополнения (${data.objectives.length})` }),
      el("div", { class: "obj-list" }, objCards.length ? objCards : el("p", { class: "pane-meta", text: "У этого квеста нет отдельных целей в индексе." })),
      el("div", { class: "two-col" }, dlgList, stateList)
    );
  }

  function buildMacroMapSvg(data) {
    const mm = data.macroMap || { sources: [], states: [], downstream: [], edges: [] };
    const q = data.quest;

    const wrap = el("section", { class: "macro-wrap" });
    const toolbar = el("div", { class: "macro-toolbar" });
    const infoBar = el("div", { class: "macro-info-bar" });
    const canvas = el("div", { class: "macro-canvas" });
    wrap.append(toolbar, infoBar, canvas);

    const hasHidden = mm.sources.length > 14 || data.objectives.length > 12 || mm.states.length > 14 || mm.downstream.length > 14;

    const setInfoDefault = () => {
      infoBar.replaceChildren(
        el("span", { text: "Наведите на плитку для подсветки связей · Клик — открыть · Перетаскивание — прокрутка · Ctrl + колесо — масштаб" }),
        el("div", { class: "macro-legend" },
          el("span", { class: "legend-dot l-source", text: "Диалоги / источники" }),
          el("span", { class: "legend-dot l-quest", text: "Квест и цели" }),
          el("span", { class: "legend-dot l-state", text: "Этюды / флаги" }),
          el("span", { class: "legend-dot l-down", text: "Зависимые / эпилоги" })
        )
      );
    };

    let currentSvg = null;
    let currentBaseW = 960;
    let currentBaseH = 240;
    let zoomReadout = null;

    const updateSvgScale = () => {
      if (!currentSvg) return;
      const w = Math.max(320, Math.round(currentBaseW * state.mapZoom));
      const h = Math.max(120, Math.round(currentBaseH * state.mapZoom));
      currentSvg.setAttribute("width", String(w));
      currentSvg.setAttribute("height", String(h));
      if (zoomReadout) zoomReadout.textContent = `${Math.round(state.mapZoom * 100)}%`;
    };

    const renderToolbar = () => {
      toolbar.replaceChildren();
      const densityGroup = el("div", { class: "seg-group", role: "group", "aria-label": "Размер плиток" },
        [["compact", "Компактно"], ["normal", "Стандарт"], ["large", "Крупно"]].map(([k, lbl]) =>
          el("button", {
            type: "button",
            text: lbl,
            "aria-pressed": String(state.mapDensity === k),
            onclick: () => { applyDensity(k); renderMapBody(); renderToolbar(); },
          })
        )
      );

      zoomReadout = el("button", {
        type: "button",
        class: "zoom-readout",
        title: "Сбросить масштаб до 100%",
        text: `${Math.round(state.mapZoom * 100)}%`,
        onclick: () => { applyZoom(1.0); updateSvgScale(); },
      });

      const zoomGroup = el("div", { class: "seg-group", role: "group", "aria-label": "Масштаб карты" },
        el("button", { type: "button", text: "−", title: "Уменьшить плитки", onclick: () => { applyZoom(state.mapZoom - 0.15); updateSvgScale(); } }),
        zoomReadout,
        el("button", { type: "button", text: "+", title: "Увеличить плитки", onclick: () => { applyZoom(state.mapZoom + 0.15); updateSvgScale(); } }),
        el("button", {
          type: "button",
          text: "Вместить",
          title: "Подогнать по ширине панели (без раздувания >105%)",
          onclick: () => {
            const avail = Math.max(360, canvas.clientWidth - 36);
            applyZoom(Math.min(1.05, avail / currentBaseW));
            updateSvgScale();
          },
        })
      );

      const showAllBtn = hasHidden
        ? el("button", {
            type: "button",
            class: "btn-outline nav-compact",
            text: state.mapShowAll ? "Свернуть до топ-14" : `Показать все (${mm.sources.length + data.objectives.length + mm.states.length + mm.downstream.length})`,
            onclick: () => { state.mapShowAll = !state.mapShowAll; renderMapBody(); renderToolbar(); },
          })
        : null;

      toolbar.append(
        el("strong", { text: "Макро-карта связей квеста" }),
        el("div", { class: "macro-controls" }, densityGroup, zoomGroup, showAllBtn)
      );
    };

    const renderMapBody = () => {
      const spec = DENSITY_SPECS[state.mapDensity] || DENSITY_SPECS.normal;
      const limitSrc = state.mapShowAll ? mm.sources.length : 14;
      const limitObj = state.mapShowAll ? data.objectives.length : 12;
      const limitSt = state.mapShowAll ? mm.states.length : 14;
      const limitDn = state.mapShowAll ? mm.downstream.length : 14;

      const colSources = mm.sources.slice(0, limitSrc).map((s) => ({
        id: s.guid,
        fullTitle: s.name,
        title: truncate(s.name, spec.titleMax),
        sub: formatRoles(s.roles, s.ops),
        isDialog: s.kind === "dialog",
        raw: s,
      }));

      const qFullTitle = pickFieldText(q.text, ["Title", "DisplayName"]) || q.name;
      const colQuest = [
        { id: q.guid, fullTitle: qFullTitle, title: truncate(qFullTitle, spec.titleMax), sub: "Квест", isRoot: true, raw: q },
        ...data.objectives.slice(0, limitObj).map((o, i) => {
          const ot = `${i + 1}. ${pickFieldText(o.text, ["Title", "DisplayName"]) || o.name}`;
          return {
            id: o.guid,
            fullTitle: ot,
            title: truncate(ot, spec.titleMax),
            sub: o.addendums?.length ? `Цель · +${o.addendums.length} доп.` : "Цель",
            isRoot: false,
            raw: o,
          };
        }),
      ];

      const colStates = mm.states.slice(0, limitSt).map((s) => ({
        id: s.guid,
        fullTitle: s.name,
        title: truncate(s.name, spec.titleMax),
        sub: s.kind === "BlueprintEtude" ? "Etude" : s.kind.replace("Blueprint", ""),
        isFlag: s.kind !== "BlueprintEtude",
        raw: s,
      }));

      const colDown = mm.downstream.slice(0, limitDn).map((d) => {
        const dt = d.title ? pickLocalized(d.title, d.name) : d.name;
        return {
          id: d.guid,
          fullTitle: dt,
          title: truncate(dt, spec.titleMax),
          sub: d.kind === "epilogue" ? `Эпилог · ${d.op || ""}` : "Зависимый квест",
          isEpilogue: d.kind === "epilogue",
          raw: d,
        };
      });

      const padX = 14;
      const stepX = spec.nodeW + spec.colGap;
      const cols = [
        { key: "sources", label: `Источники и диалоги (${colSources.length}/${mm.sources.length})`, items: colSources, x: padX },
        { key: "quest", label: `Квест и цели (${Math.max(0, colQuest.length - 1)}/${data.objectives.length})`, items: colQuest, x: padX + stepX },
        { key: "states", label: `Этюды и флаги (${colStates.length}/${mm.states.length})`, items: colStates, x: padX + stepX * 2 },
        { key: "downstream", label: `Дальше и эпилоги (${colDown.length}/${mm.downstream.length})`, items: colDown, x: padX + stepX * 3 },
      ];

      const topY = 34;
      const maxRows = Math.max(1, ...cols.map((c) => c.items.length));
      currentBaseW = padX * 2 + spec.nodeW * 4 + spec.colGap * 3;
      currentBaseH = Math.max(160, topY + maxRows * (spec.nodeH + spec.gapY) + 14);

      const pos = new Map();
      for (const c of cols) {
        c.items.forEach((item, i) => {
          pos.set(`${c.key}:${item.id}`, {
            x: c.x,
            y: topY + i * (spec.nodeH + spec.gapY),
            cy: topY + i * (spec.nodeH + spec.gapY) + spec.nodeH / 2,
          });
        });
      }

      const svg = svgEl("svg", {
        class: `macro-svg density-${state.mapDensity}`,
        viewBox: `0 0 ${currentBaseW} ${currentBaseH}`,
        role: "img",
        "aria-label": "Макро-карта связей квеста",
      });
      const edgeGroup = svgEl("g");
      const nodeGroup = svgEl("g");
      svg.append(edgeGroup, nodeGroup);

      for (const c of cols) {
        svg.append(svgEl("text", { class: "macro-col-title", x: c.x, y: 18, text: c.label }));
      }

      const edgeEls = [];
      for (const e of mm.edges) {
        const fromKey = `${e.fromCol}:${e.fromId}`;
        const toKey = `${e.toCol}:${e.toId}`;
        const p1 = pos.get(fromKey);
        const p2 = pos.get(toKey);
        if (!p1 || !p2) continue;
        const x1 = p1.x + spec.nodeW;
        const y1 = p1.cy;
        const x2 = p2.x;
        const y2 = p2.cy;
        const dx = Math.max(24, Math.abs(x2 - x1) * 0.45);
        const path = svgEl("path", { class: `macro-edge rel-${e.rel}`, d: `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}` });
        path.dataset.from = fromKey;
        path.dataset.to = toKey;
        edgeGroup.append(path);
        edgeEls.push(path);
      }

      const nodeEls = new Map();
      for (const c of cols) {
        for (const item of c.items) {
          const key = `${c.key}:${item.id}`;
          const p = pos.get(key);
          let cls = `macro-node col-${c.key}`;
          if (item.isRoot) cls += " is-root";
          if (item.isFlag) cls += " is-flag";
          const g = svgEl("g", { class: cls, tabindex: "0", role: "button", "aria-label": item.fullTitle },
            svgEl("rect", { x: p.x, y: p.y, width: spec.nodeW, height: spec.nodeH }),
            svgEl("text", { class: "n-title", x: p.x + 9, y: p.y + spec.yTitle, text: item.title }),
            svgEl("text", { class: "n-sub", x: p.x + 9, y: p.y + spec.ySub, text: truncate(item.sub, spec.subMax) }),
            svgEl("title", { text: `${item.fullTitle}\n${item.raw?.name || ""} · ${item.id}` })
          );

          const activateHighlight = () => {
            const litNodes = new Set([key]);
            let linkCount = 0;
            svg.classList.add("dimmed");
            for (const pe of edgeEls) {
              const match = pe.dataset.from === key || pe.dataset.to === key;
              pe.classList.toggle("lit", match);
              if (match) {
                linkCount += 1;
                litNodes.add(pe.dataset.from);
                litNodes.add(pe.dataset.to);
              }
            }
            for (const [nk, nel] of nodeEls.entries()) {
              nel.classList.toggle("lit", litNodes.has(nk));
            }
            infoBar.replaceChildren(
              el("span", {},
                el("strong", { text: item.fullTitle }),
                el("span", { text: ` · ${item.sub} · связей на карте: ${linkCount}` })
              ),
              el("span", { class: "guid-chip", text: item.id })
            );
          };
          const clearHighlight = () => {
            svg.classList.remove("dimmed");
            for (const pe of edgeEls) pe.classList.remove("lit");
            for (const nel of nodeEls.values()) nel.classList.remove("lit");
            setInfoDefault();
          };
          const onActivate = () => {
            if (c.key === "sources") {
              if (item.isDialog) navigate({ type: "dialog", game: state.game, guid: item.id, name: item.raw.name });
              else navigate({ type: "impact", game: state.game, guid: item.id, name: item.raw.name });
            } else if (c.key === "quest") {
              if (!item.isRoot) {
                const target = document.getElementById(`obj-${item.id}`);
                if (target) target.scrollIntoView({ behavior: "smooth", block: "center" });
              }
            } else if (c.key === "states") {
              navigate({ type: "impact", game: state.game, guid: item.id, name: item.raw.name });
            } else if (c.key === "downstream") {
              if (item.isEpilogue && item.raw.dialogGuid) {
                navigate({ type: "dialog", game: state.game, guid: item.raw.dialogGuid, name: item.raw.name });
              } else if (!item.isEpilogue) {
                navigate({ type: "quest", game: state.game, guid: item.id, name: item.raw.name });
              } else {
                navigate({ type: "impact", game: state.game, guid: item.id, name: item.raw.name });
              }
            }
          };

          g.addEventListener("mouseenter", activateHighlight);
          g.addEventListener("mouseleave", clearHighlight);
          g.addEventListener("focus", activateHighlight);
          g.addEventListener("blur", clearHighlight);
          g.addEventListener("click", onActivate);
          g.addEventListener("keydown", (ev) => {
            if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onActivate(); }
          });

          nodeGroup.append(g);
          nodeEls.set(key, g);
        }
      }

      currentSvg = svg;
      canvas.replaceChildren(svg);
      updateSvgScale();
      setInfoDefault();
    };

    // Ctrl + Wheel zoom over macro-map canvas
    canvas.addEventListener("wheel", (ev) => {
      if (!ev.ctrlKey) return;
      ev.preventDefault();
      applyZoom(state.mapZoom + (ev.deltaY < 0 ? 0.1 : -0.1));
      updateSvgScale();
    }, { passive: false });

    // Grab-and-drag panning on empty canvas space (uses shared window listeners)
    canvas.addEventListener("mousedown", (ev) => {
      if (ev.button !== 0 || ev.target.closest(".macro-node")) return;
      activeDrag = { canvas, x: ev.clientX, y: ev.clientY, sl: canvas.scrollLeft, st: canvas.scrollTop };
      canvas.classList.add("dragging");
    });

    renderToolbar();
    renderMapBody();
    return wrap;
  }

  /* ---------- Dialog Branch Graph View (25.3.2) ---------- */
  let activeDialogGraph = null;

  async function renderDialogView(main, guid, focusGuid = null, rootNode = null, seq = renderSeq) {
    if (activeDialogGraph) {
      activeDialogGraph.destroy();
      activeDialogGraph = null;
    }
    main.replaceChildren(el("div", { class: "pane-meta", text: "Загрузка графа диалога..." }));
    let data;
    try {
      data = await api({
        action: "dialog_graph",
        game: state.game,
        guid,
        rootNode: rootNode || undefined,
        maxNodes: 1000,
      });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `Не удалось загрузить диалог: ${err.message}` }));
      return;
    }
    if (seq !== renderSeq) return;

    const d = data.dialog;
    const crumbs = [
      { label: state.game, onClick: () => navigate({ type: "overview", game: state.game }) },
      { label: d.act || "other" },
      data.focusNode
        ? { label: d.name, onClick: () => navigate({ type: "dialog", game: state.game, guid: d.guid, name: d.name }) }
        : { label: d.name },
    ];
    if (data.focusNode) crumbs.push({ label: `Фокус: ${data.focusNode.name}` });
    setBreadcrumbs(crumbs);

    let entriesBlock = null;
    if (data.entries?.length) {
      const shown = data.entries.slice(0, 4);
      const rest = data.entries.slice(4);
      const makeEntryChip = (e) => el("span", {
        class: "badge" + (e.conditional ? " warn" : " dialog"),
        text: `${e.kind}: ${e.sourceName}${e.conditional ? " (усл.)" : ""}`,
      });
      entriesBlock = el("div", { class: "entry-list" },
        el("span", { class: "pane-meta", text: `Точки входа (${data.entries.length}):` }),
        shown.map(makeEntryChip),
        rest.length
          ? el("details", { class: "inline-more" },
              el("summary", { text: `+ ещё ${rest.length}` }),
              el("div", { class: "entry-list" }, rest.map(makeEntryChip))
            )
          : null
      );
    }

    const questsBlock = data.relatedQuests?.length
      ? el("div", { class: "related-quests-row" },
          el("span", { class: "pane-meta", text: "Связанные квесты:" }),
          data.relatedQuests.map((rq) => el("button", {
            type: "button",
            class: "touch-pill writer",
            text: pickLocalized(rq.title, rq.name),
            title: `Открыть макро-карту квеста ${rq.name}`,
            onclick: () => navigate({ type: "quest", game: state.game, guid: rq.guid, name: rq.name }),
          }))
        )
      : null;

    const graphHost = el("div");

    main.replaceChildren(...[
      el("h1", { class: "page-title", text: d.name }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge dialog", text: d.dialogType === "Book" ? "Книжный эпизод" : "Диалог" }),
        el("span", { class: "badge", text: d.act || "other" }),
        el("span", { class: "badge", text: `Узлов: ${data.totalNodes}${data.truncated ? "+" : ""}` }),
        el("button", { class: "guid-chip", type: "button", text: d.guid, title: "Скопировать GUID диалога", onclick: () => copyText(d.guid, "GUID диалога") }),
        el("button", { class: "guid-chip", type: "button", text: "Копировать имя", onclick: () => copyText(d.name, "Имя диалога") }),
        d.file ? el("button", { class: "guid-chip", type: "button", text: "Копировать путь", title: d.file, onclick: () => copyText(d.file, "Путь файла") }) : null
      ),
      entriesBlock,
      questsBlock,
      graphHost,
    ].filter(Boolean));

    if (window.StoryAtlasGraph) {
      activeDialogGraph = window.StoryAtlasGraph.mountDialogGraph(graphHost, data, {
        getText: (node) => pickFieldText(node.text, ["Text", "Title", "Description"]),
        copyText,
        density: state.mapDensity,
        onDensityChange: (next) => applyDensity(next),
        focusGuid,
        saves: state.saves,
        onFocusSubtree: (nodeGuid) => navigate({ type: "dialog", game: state.game, guid: d.guid, rootNode: nodeGuid, name: d.name }),
        onResetFocus: () => navigate({ type: "dialog", game: state.game, guid: d.guid, name: d.name }),
        mountInspector: window.StoryAtlasInspector
          ? (inspEl, hooksApi) => window.StoryAtlasInspector.createInspector(inspEl, data, {
              game: state.game,
              api,
              cleanText: cleanGameText,
              copyText,
              saves: state.saves,
              onJumpToNodeInDialog: hooksApi.jumpToGuid,
              onOpenDialog: (dlgGuid, nodeGuid) => navigate({ type: "dialog", game: state.game, guid: dlgGuid, focusGuid: nodeGuid }),
              onOpenQuest: (qGuid, qName) => navigate({ type: "quest", game: state.game, guid: qGuid, name: qName }),
              onOpenImpactPage: (sGuid, sName) => navigate({ type: "impact", game: state.game, guid: sGuid, name: sName }),
              onFocusSubtree: (nodeGuid) => navigate({ type: "dialog", game: state.game, guid: d.guid, rootNode: nodeGuid, name: d.name }),
              onToggleCollapse: hooksApi.toggleCollapse,
              getNodeCollapseInfo: hooksApi.getNodeCollapseInfo,
            })
          : null,
      });
    }
  }

  /* ---------- Impact View (Etudes / Flags / Objectives) ---------- */
  async function renderImpactView(main, guid, seq = renderSeq) {
    main.replaceChildren(el("div", { class: "pane-meta", text: "Загрузка карты влияния..." }));
    let data;
    try {
      data = await api({ action: "impact", game: state.game, guid, limit: 60 });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `Не удалось загрузить влияние: ${err.message}` }));
      return;
    }
    if (seq !== renderSeq) return;

    const t = data.state || { guid, name: guid.slice(0, 8), kind: "Unknown" };
    setBreadcrumbs([
      { label: state.game, onClick: () => navigate({ type: "overview", game: state.game }) },
      { label: t.kind.replace("Blueprint", "") },
      { label: t.name },
    ]);

    const makeActorList = (title, items) => el("section", { class: "panel-card" },
      el("h3", { class: "sub-title mt-0", text: `${title} (${items.length})` }),
      el("div", { class: "link-list" },
        items.length
          ? items.map((it) => el("button", {
              type: "button",
              class: "link-row",
              onclick: () => {
                if (it.dialog_guid) navigate({ type: "dialog", game: state.game, guid: it.dialog_guid, focusGuid: it.actor_guid });
                else navigate({ type: "impact", game: state.game, guid: it.actor_guid, name: it.actor_name });
              },
            },
              el("span", {},
                el("span", { class: "title", text: `${it.op_type}${it.negated ? " (NOT)" : ""}${it.conditional ? " (усл.)" : ""}` }),
                el("span", { class: "sub", text: `${it.actor_name} · ${it.act_tag || "other"}` })
              ),
              el("span", { class: "badge", text: it.dialog_guid ? "Диалог →" : it.actor_kind.replace("Blueprint", "") })
            ))
          : el("p", { class: "pane-meta", text: "Записей нет." })
      )
    );

    const conflictsCard = data.conflicting_etudes?.length
      ? el("section", { class: "panel-card" },
          el("h3", { class: "sub-title mt-0", text: `Конфликтующие этюды (${data.conflicting_etudes.length})` }),
          el("div", { class: "link-list" },
            data.conflicting_etudes.map((c) => el("button", {
              type: "button",
              class: "link-row",
              onclick: () => navigate({ type: "impact", game: state.game, guid: c.etude_guid, name: c.etude_name }),
            },
              el("span", {},
                el("span", { class: "title", text: c.etude_name }),
                el("span", { class: "sub", text: `Группа: ${c.group_name}` })
              ),
              el("span", { class: "badge warn", text: "Конфликт" })
            ))
          )
        )
      : null;

    main.replaceChildren(
      el("h1", { class: "page-title", text: t.name }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge etude", text: t.kind.replace("Blueprint", "") }),
        el("span", { class: "badge", text: `Писателей: ${data.counts.writers}` }),
        el("span", { class: "badge", text: `Читателей: ${data.counts.readers}` }),
        el("span", { class: "badge epilogue", text: `Эпилогов: ${data.counts.epilogues}` }),
        el("button", { class: "guid-chip", type: "button", text: t.guid, onclick: () => copyText(t.guid, "GUID") })
      ),
      el("div", { class: "two-col" },
        makeActorList("Кто изменяет (Writers)", data.writers || []),
        makeActorList("Кто проверяет (Readers)", data.readers || []),
        conflictsCard,
        data.epilogues?.length ? makeActorList("Влияние на эпилоги", data.epilogues) : null
      )
    );
  }

  /* ---------- .zks Save Loader Bar & Diff View (25.3.4) ---------- */
  function showSaveWarn(msg) {
    const box = $("saveWarn");
    if (!msg) {
      box.hidden = true;
      box.textContent = "";
    } else {
      box.hidden = false;
      box.textContent = msg;
    }
  }

  function updateSaveBarUi() {
    const a = state.saves.A;
    const b = state.saves.B;
    $("saveLabelA").textContent = a ? `A: ${a.label} (${a.game}, гл. ${a.chapter})` : "Сейв A · перетащите .zks или выберите";
    $("saveLabelB").textContent = b ? `B: ${b.label} (${b.game}, гл. ${b.chapter})` : "+ Сейв B (для сравнения)";
    $("saveDropA").classList.toggle("loaded", Boolean(a));
    $("saveDropB").classList.toggle("loaded", Boolean(b));
    $("saveClearA").hidden = !a;
    $("saveClearB").hidden = !b;
    $("saveSwap").hidden = !(a && b);
    $("saveDiffBtn").hidden = !(a && b);
    $("saveResetAll").hidden = !(a || b);

    const mismatch = [];
    if (a && a.game !== state.game) mismatch.push(`Сейв A принадлежит ${a.game}`);
    if (b && b.game !== state.game) mismatch.push(`Сейв B принадлежит ${b.game}`);
    if (mismatch.length) {
      showSaveWarn(`${mismatch.join("; ")}, а открыт Атлас ${state.game}. Оверлей отключён до переключения игры или сброса.`);
    } else {
      showSaveWarn("");
    }
  }

  async function loadSaveFile(slot, file) {
    if (!file || typeof StorySave === "undefined") return;
    showSaveWarn("");
    try {
      const parsed = await StorySave.read(file, state.game);
      if (slot === "B" && state.saves.A && state.saves.A.game === parsed.game) {
        if (state.saves.A.campaign !== parsed.campaign) {
          showSaveWarn("Внимание: у Сейва A и Сейва B разные кампании — сравнение может быть некорректным.");
        }
      }
      state.saves[slot] = parsed;
      updateSaveBarUi();
      showToast(`Загружен Сейв ${slot}: ${parsed.label} (${parsed.game})`);
      renderCurrentView();
    } catch (err) {
      showSaveWarn(`Не удалось загрузить ${file.name}: ${err.message}`);
    }
  }

  function renderSaveDiffView(main) {
    const a = state.saves.A;
    const b = state.saves.B;
    setBreadcrumbs([
      { label: state.game, onClick: () => navigate({ type: "overview", game: state.game }) },
      { label: "Сводка отличий сохранений" },
    ]);
    if (!a || !b) {
      main.replaceChildren(el("div", { class: "panel-card", text: "Загрузите оба сохранения (Сейв A и Сейв B) в панели выше, чтобы увидеть отличия." }));
      return;
    }
    let changes;
    try {
      changes = StorySave.compare(a, b);
    } catch (err) {
      main.replaceChildren(el("div", { class: "panel-card", text: `Сравнение невозможно: ${err.message}` }));
      return;
    }

    const groupLabels = {
      etudes: "Этюды",
      flags: "Флаги",
      quests: "Квесты",
      objectives: "Цели квестов",
      answers: "Выбранные ответы",
      cues: "Показанные реплики",
      dialogs: "Пройденные диалоги",
    };
    const grouped = new Map();
    for (const ch of changes) {
      if (!grouped.has(ch.key)) grouped.set(ch.key, []);
      grouped.get(ch.key).push(ch);
    }

    const sections = [...grouped.entries()].map(([k, list]) =>
      el("section", { class: "panel-card" },
        el("h3", { class: "sub-title mt-0", text: `${groupLabels[k] || k} (${list.length})` }),
        el("div", { class: "link-list" },
          list.slice(0, 60).map((ch) =>
            el("button", {
              type: "button",
              class: "link-row",
              onclick: () => {
                if (k === "quests") navigate({ type: "quest", game: state.game, guid: ch.id });
                else if (k === "dialogs") navigate({ type: "dialog", game: state.game, guid: ch.id });
                else navigate({ type: "impact", game: state.game, guid: ch.id });
              },
            },
              el("span", {},
                el("span", { class: "title", text: ch.id }),
                el("span", { class: "sub", text: `${String(ch.before ?? "—")} → ${String(ch.after ?? "—")}` })
              ),
              el("span", { class: "badge", text: "Открыть →" })
            )
          )
        )
      )
    );

    main.replaceChildren(
      el("h1", { class: "page-title", text: `Сводка отличий: ${a.label} → ${b.label}` }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge", text: `Игра: ${a.game}` }),
        el("span", { class: "badge", text: `Всего изменений: ${changes.length}` })
      ),
      sections.length ? el("div", { class: "two-col" }, sections) : el("div", { class: "panel-card mt-12", text: "Значимых отличий в сюжетных полях не обнаружено." })
    );
  }

  function wireSaveDrop(slot, dropEl, inputEl, clearBtn) {
    inputEl.addEventListener("change", () => {
      if (inputEl.files?.[0]) loadSaveFile(slot, inputEl.files[0]);
      inputEl.value = "";
    });
    dropEl.addEventListener("dragover", (ev) => { ev.preventDefault(); dropEl.classList.add("dragover"); });
    dropEl.addEventListener("dragleave", () => dropEl.classList.remove("dragover"));
    dropEl.addEventListener("drop", (ev) => {
      ev.preventDefault();
      dropEl.classList.remove("dragover");
      const file = ev.dataTransfer?.files?.[0];
      if (file) loadSaveFile(slot, file);
    });
    clearBtn.addEventListener("click", () => {
      state.saves[slot] = null;
      updateSaveBarUi();
      renderCurrentView();
    });
  }

  wireSaveDrop("A", $("saveDropA"), $("saveInputA"), $("saveClearA"));
  wireSaveDrop("B", $("saveDropB"), $("saveInputB"), $("saveClearB"));
  $("saveSwap").addEventListener("click", () => {
    const tmp = state.saves.A;
    state.saves.A = state.saves.B;
    state.saves.B = tmp;
    updateSaveBarUi();
    renderCurrentView();
  });
  $("saveDiffBtn").addEventListener("click", () => navigate({ type: "save_diff", game: state.game }));
  $("saveResetAll").addEventListener("click", () => {
    state.saves = { A: null, B: null };
    updateSaveBarUi();
    renderCurrentView();
  });

  /* ---------- Event Wiring & Hotkeys ---------- */
  $("brandHome").addEventListener("click", () => navigate({ type: "overview", game: state.game }));
  $("navHome").addEventListener("click", () => navigate({ type: "overview", game: state.game }));
  $("navReactivity").addEventListener("click", () => navigate({ type: "reactivity", game: state.game }));
  $("navBack").addEventListener("click", goBack);
  $("navForward").addEventListener("click", goForward);
  $("sidebarToggle").addEventListener("click", () => applySidebar(!state.sidebarCollapsed));

  $("gameWOTR").addEventListener("click", () => selectGame("WOTR"));
  $("gameKM").addEventListener("click", () => selectGame("KM"));
  $("langRU").addEventListener("click", () => applyLang("ru"));
  $("langEN").addEventListener("click", () => applyLang("en"));

  $("themeToggle").addEventListener("click", () => applyTheme(root.dataset.theme === "dark" ? "light" : "dark"));
  $("accentGreen").addEventListener("click", () => applyAccent("green"));
  $("accentGold").addEventListener("click", () => applyAccent("gold"));
  $("accentPurple").addEventListener("click", () => applyAccent("purple"));

  $("quitBtn").addEventListener("click", async () => {
    sendLifecycle("quit");
    document.body.replaceChildren(
      el("main", { class: "shutdown-view" },
        el("h1", { class: "page-title", text: "Сеанс Сюжетного Атласа завершён" }),
        el("p", { class: "lead-desc", text: "Локальный сервер остановлен. Эту вкладку можно закрыть." })
      )
    );
  });

  $("tabCatalog").addEventListener("click", () => switchSidebarTab("catalog"));
  $("tabSearch").addEventListener("click", () => switchSidebarTab("search"));

  $("searchForm").addEventListener("submit", (ev) => {
    ev.preventDefault();
    runSearch(false);
  });
  $("searchKind").addEventListener("change", () => {
    if ($("searchInput").value.trim()) runSearch(false);
  });
  $("searchClear").addEventListener("click", () => {
    $("searchInput").value = "";
    $("searchClear").hidden = true;
    switchSidebarTab("catalog");
  });
  $("searchMore").addEventListener("click", () => runSearch(true));
  $("treeFilter").addEventListener("input", () => renderActTree());

  document.addEventListener("keydown", (ev) => {
    const tag = (ev.target?.tagName || "").toUpperCase();
    const editing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    if (ev.key === "/" && !editing && !ev.ctrlKey && !ev.altKey && !ev.metaKey) {
      ev.preventDefault();
      $("searchInput").focus();
      $("searchInput").select();
    } else if (ev.key === "[" && !editing && !ev.ctrlKey && !ev.altKey && !ev.metaKey) {
      ev.preventDefault();
      applySidebar(!state.sidebarCollapsed);
    } else if (ev.key === "Escape") {
      if (document.activeElement === $("searchInput")) {
        $("searchInput").value = "";
        $("searchClear").hidden = true;
        $("searchInput").blur();
        switchSidebarTab("catalog");
      }
    } else if (ev.altKey && ev.key === "ArrowLeft") {
      ev.preventDefault();
      goBack();
    } else if (ev.altKey && ev.key === "ArrowRight") {
      ev.preventDefault();
      goForward();
    }
  });

  /* ---------- Bootstrap ---------- */
  applyTheme(readCookie("pfkit_theme") || "dark");
  applyAccent(readCookie("pfkit_accent") || "green");
  applyLang(readCookie("pfkit_lang") || "ru", false);
  applyDensity(readCookie("pfkit_density") || "normal");
  const savedZoom = parseFloat(readCookie("pfkit_zoom") || "1");
  applyZoom(Number.isFinite(savedZoom) ? savedZoom : 1.0);
  applySidebar(readCookie("pfkit_sidebar") === "1");
  loadStatus().catch((err) => {
    $("mainView").replaceChildren(el("div", { class: "panel-card", text: `Ошибка подключения к серверу: ${err.message}` }));
  });
})();
