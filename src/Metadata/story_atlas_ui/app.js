/* Pathfinder Story Atlas — Client Logic (25.3.1, 100% offline, DOM-safe) */
(() => {
  "use strict";

  const { tr } = window.AtlasLanguage;

  const root = document.documentElement;
  const $ = (id) => document.getElementById(id);

  const state = {
    game: "WOTR",
    lang: "ru",
    status: { WOTR: null, KM: null },
    trees: { WOTR: null, KM: null },
    actCache: new Map(),
    openActs: new Set(),
    actCategories: new Map(),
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
    saveFailure: null,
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
    $("themeToggle").textContent = val === "dark" ? tr("☼ Светлая", "☼ Light") : tr("☾ Тёмная", "☾ Dark");
  }

  function applyAccent(accent) {
    const val = ["green", "gold", "purple"].includes(accent) ? accent : "gold";
    root.dataset.accent = val;
    writeCookie("pfkit_accent", val);
    for (const [id, key] of [["accentGreen", "green"], ["accentGold", "gold"], ["accentPurple", "purple"]]) {
      $(id).setAttribute("aria-pressed", String(key === val));
    }
  }

  let languageWrite = Promise.resolve();
  function applyLang(lang, rerender = true) {
    const val = lang === "en" ? "en" : "ru";
    if (rerender && state.lang === val) return;
    state.lang = val;
    window.AtlasLanguage.apply(val);
    $("langRU").setAttribute("aria-pressed", String(val === "ru"));
    $("langEN").setAttribute("aria-pressed", String(val === "en"));
    if (!rerender) return;

    $("toast").hidden = true;
    applyTheme(root.dataset.theme);
    applySidebar(state.sidebarCollapsed);
    if (state.status[state.game]) {
      updateGameBadge(state.game);
      updateSaveBarUi(true);
      const top = $("catalogPane").scrollTop;
      renderActTree();
      $("catalogPane").scrollTop = top;
      if (state.search.query) {
        const scroll = $("searchPane").scrollTop;
        renderSearchResults();
        $("searchPane").scrollTop = scroll;
      }
      renderCurrentView(true);
    }
    // Serialize writes so a slow response can't put a previous language back on disk.
    languageWrite = languageWrite.then(() => api({ action: "ui_language", locale: val })).catch(() => {
      showToast(tr("Не удалось сохранить язык. Выбор действует до закрытия.", "Could not save the language. It applies to this session only."));
    });
  }

  function applySidebar(collapsed) {
    state.sidebarCollapsed = Boolean(collapsed);
    writeCookie("pfkit_sidebar", state.sidebarCollapsed ? "1" : "0");
    $("workspace").classList.toggle("sidebar-collapsed", state.sidebarCollapsed);
    $("sidebarToggle").setAttribute("aria-pressed", String(state.sidebarCollapsed));
    $("sidebarToggle").textContent = state.sidebarCollapsed ? tr("◧ Показать каталог", "◧ Show contents") : tr("◧ Каталог", "◧ Contents");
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

  async function copyText(text, label = tr("Скопировано", "Copied")) {
    try {
      await navigator.clipboard.writeText(text);
      showToast(`${label}: ${text.slice(0, 48)}${text.length > 48 ? "…" : ""}`);
    } catch {
      showToast(tr("Не удалось скопировать в буфер обмена", "Could not copy to the clipboard"));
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
      keepalive: payload.action === "ui_language",
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const body = await resp.json();
    if (!body.ok) {
      const err = new Error(body.message || body.error || tr("Ошибка запроса", "Request failed"));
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

  const heartbeat = setInterval(() => sendLifecycle("ping"), 30000);
  const leave = () => sendLifecycle("leave");
  window.addEventListener("pagehide", leave);

  /* ---------- Navigation History ---------- */
  function navigate(view, push = true) {
    if (push) {
      state.history = state.history.slice(0, state.histIdx + 1);
      state.history.push(view);
      state.histIdx = state.history.length - 1;
    }
    if (view.game && view.game !== state.game) {
      setCurrentGame(view.game);
      renderActTree();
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

  let searchSeq = 0;
  function setCurrentGame(game) {
    state.game = game;
    searchSeq++;
    $("gameWOTR").setAttribute("aria-pressed", String(game === "WOTR"));
    $("gameKM").setAttribute("aria-pressed", String(game === "KM"));

    // Reset search state on game switch so previous game counts do not linger
    state.search = { query: "", kind: "", items: [], total: 0, cursor: null, revision: null };
    $("searchBadge").hidden = true;
    $("searchMeta").textContent = "";
    $("searchResults").replaceChildren();
    $("searchMore").hidden = true;
    switchSidebarTab("catalog");

    updateGameBadge(game);
    updateSaveBarUi();
  }

  async function selectGame(game, initial = false) {
    setCurrentGame(game);
    const st = state.status[game];
    if (!st?.available) {
      renderActTree();
      navigate({ type: "missing", game }, !initial || state.history.length === 0);
      return;
    }

    if (!state.trees[game]) {
      state.trees[game] = await api({ action: "tree", game });
    }
    if (state.game !== game) return;
    renderActTree();
    navigate({ type: "overview", game }, !initial || state.history.length === 0);
  }

  function updateGameBadge(game) {
    const st = state.status[game];
    const badge = $("statusBadge");
    badge.textContent = st?.available
      ? `${game} · rev ${(st.revision || "").slice(0, 8)} · ${tr("стат. дамп", "static index")}`
      : `${game} · ${tr("снимок не собран", "index missing")}`;
    badge.title = st?.available
      ? tr("Атлас показывает локальный индекс. Его версия может отличаться от версии игры. Изменения модов во время игры сюда не входят.", "Atlas uses the local blueprint index. Its version may differ from the game. Runtime mod patches are excluded.")
      : "";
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
    if (!tree) {
      if (!state.status[state.game]?.available) {
        container.append(el("p", { class: "pane-meta", text: tr(`Снимок ${state.game} отсутствует.`, `The ${state.game} index is missing.`) }));
      }
      return;
    }

    const filterText = ($("treeFilter").value || "").trim().toLowerCase();
    for (const act of tree.acts) {
      const label = pickLocalized(act.label, act.id);
      const counts = act.counts;
      const total = (counts.quests || 0) + (counts.books || 0) + (counts.dialogs || 0) + (counts.etudes || 0);
      if (total === 0) continue;

      const chapterMatches = [act.id, act.label?.ru, act.label?.en]
        .some((name) => name?.toLowerCase().includes(filterText));
      if (filterText && !chapterMatches) {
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
      if (counts.quests) countsStr.push(`${counts.quests} ${tr("кв", "Q")}`);
      if (counts.books) countsStr.push(`${counts.books} ${tr("кн", "B")}`);
      if (counts.dialogs) countsStr.push(`${counts.dialogs} ${tr("д", "D")}`);

      const summary = el("summary", {},
        el("span", { text: label }),
        el("span", { class: "act-counts", text: countsStr.join(" · ") || `${counts.etudes} ${tr("эт", "E")}` })
      );
      const body = el("div", { class: "act-body" });
      const actKey = `${state.game}:${act.id}`;
      const details = el("details", { class: "act-node", dataset: { act: act.id } }, summary, body);

      const defaultCat = counts.quests ? "quest" : (counts.books ? "book" : (counts.dialogs ? "dialog" : "etude"));
      details.addEventListener("toggle", () => {
        if (!details.isConnected) return;
        if (details.open) {
          state.openActs.add(actKey);
          if (!body.dataset.loaded) {
            body.dataset.loaded = "1";
            loadActCategory(body, act, state.actCategories.get(actKey) || defaultCat);
          }
        } else {
          state.openActs.delete(actKey);
        }
      });

      if (state.openActs.has(actKey)) {
        details.open = true;
        body.dataset.loaded = "1";
        loadActCategory(body, act, state.actCategories.get(actKey) || defaultCat);
      }

      container.append(details);
    }
  }

  async function loadActCategory(body, act, category) {
    state.actCategories.set(`${state.game}:${act.id}`, category);
    body.replaceChildren();
    const cats = [
      ["quest", tr("Квесты", "Quests"), act.counts.quests],
      ["book", tr("Книжные", "Books"), act.counts.books],
      ["dialog", tr("Диалоги", "Dialogues"), act.counts.dialogs],
      ["etude", tr("Этюды", "Etudes"), act.counts.etudes],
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
    const listWrap = el("div", {}, el("div", { class: "pane-meta", text: tr("Загрузка…", "Loading…") }));
    body.append(catRow, listWrap);

    const cacheKey = `${state.game}:${act.id}:${category}`;
    let data = state.actCache.get(cacheKey);
    if (!data) {
      try {
        data = await api({ action: "act_items", game: state.game, act: act.id, category, limit: 400 });
        state.actCache.set(cacheKey, data);
      } catch (err) {
        listWrap.replaceChildren(el("div", { class: "pane-meta", text: `${tr("Ошибка", "Error")}: ${err.message}` }));
        return;
      }
    }

    renderActItems(listWrap, data, category, act);
  }

  function renderActItems(container, data, category, act) {
    container.replaceChildren();
    const filter = ($("treeFilter").value || "").trim().toLowerCase();
    const chapterMatches = [act.id, act.label?.ru, act.label?.en]
      .some((name) => name?.toLowerCase().includes(filter));
    const items = data.items.filter((it) => {
      if (!filter || chapterMatches) return true;
      return it.name.toLowerCase().includes(filter)
        || (it.title?.ru || "").toLowerCase().includes(filter)
        || (it.title?.en || "").toLowerCase().includes(filter)
        || (it.subgroup || "").toLowerCase().includes(filter);
    });

    if (!items.length) {
      container.append(el("div", { class: "pane-meta", text: tr("Нет совпадений в этом разделе.", "No matches in this section.") }));
      return;
    }

    // Group by subgroup when there are many items (locations / companions)
    const useGroups = items.length > 14 && (category === "dialog" || category === "etude");
    if (useGroups) {
      const grouped = new Map();
      for (const it of items) {
        const key = it.subgroup || tr("Общее", "General");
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
      container.append(el("div", { class: "pane-meta", text: `${tr("Показаны первые", "Showing the first")} ${data.items.length} ${tr("из", "of")} ${data.total}. ${tr("Уточните через поиск.", "Narrow the results using search.")}` }));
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
    const seq = ++searchSeq;
    const query = ($("searchInput").value || "").trim();
    const kind = $("searchKind").value || "";
    $("searchClear").hidden = !query;
    if (!query) return;

    const st = state.status[state.game];
    if (!st?.available) {
      showToast(`${tr("Сначала соберите снимок", "Build the index first for")} ${state.game}`);
      return;
    }

    switchSidebarTab("search");
    if (!append) {
      $("searchResults").replaceChildren(el("div", { class: "pane-meta", text: tr("Идёт поиск…", "Searching…") }));
      $("searchMore").hidden = true;
    }

    try {
      const payload = { action: "search", game: state.game, query, kind: kind || undefined, limit: 30 };
      if (append && state.search.cursor) {
        payload.cursor = state.search.cursor;
        payload.revision = state.search.revision;
      }
      const data = await api(payload);
      if (seq !== searchSeq) return;
      if (!append) {
        state.search = { query, kind, items: data.items, total: data.total, cursor: data.next_cursor, revision: data.revision };
      } else {
        state.search.items.push(...data.items);
        state.search.cursor = data.next_cursor;
      }
      renderSearchResults();
    } catch (err) {
      if (seq !== searchSeq) return;
      $("searchResults").replaceChildren(el("div", { class: "pane-meta", text: `${tr("Ошибка поиска", "Search failed")}: ${err.message}` }));
    }
  }

  function renderSearchResults() {
    const box = $("searchResults");
    box.replaceChildren();
    const { items, total, cursor, query } = state.search;
    $("searchBadge").textContent = String(total);
    $("searchBadge").hidden = false;
    $("searchMeta").textContent = `«${query}${tr("» — найдено", "» — matches:")} ${total} (${tr("показано", "shown:")} ${items.length})`;

    if (!items.length) {
      box.append(el("div", { class: "pane-meta", text: tr("Ничего не найдено. Попробуйте другой запрос или уберите фильтр типа.", "No results. Change the query or clear the type filter.") }));
      $("searchMore").hidden = true;
      return;
    }

    for (const it of items) {
      const snippet = pickLocalized(it.snippet, "");
      const kindShort = {
        Quest: tr("Квест", "Quest"), QuestObjective: tr("Цель", "Objective"),
        Dialog: tr("Диалог", "Dialogue"), Cue: tr("Реплика", "Cue"),
        Answer: tr("Ответ", "Answer"), BookPage: tr("Страница", "Book page"),
        Check: tr("Проверка", "Check"), Etude: tr("Этюд", "Etude"),
        UnlockableFlag: tr("Флаг", "Flag"),
      }[it.kind] || it.kind;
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
  async function renderCurrentView(preserve = false) {
    const seq = ++renderSeq;
    const main = $("mainView");
    const positions = [];
    if (preserve) {
      for (const selector of ["#mainView", ".macro-canvas", ".dg-viewport", ".insp-body"]) {
        const node = document.querySelector(selector);
        if (node) positions.push([selector, node.scrollLeft, node.scrollTop]);
      }
    }
    await drawView(main, seq, preserve);
    if (seq !== renderSeq) return;
    for (const [selector, x, y] of positions) document.querySelector(selector)?.scrollTo(x, y);
  }

  async function drawView(main, seq, preserve) {
    const view = state.view;
    const previous = preserve && activeDialogGraph ? activeDialogGraph.snapshot() : null;
    activeDialogGraph?.destroy();
    activeDialogGraph = null;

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
      await renderDialogView(main, view.guid, view.focusGuid || null, view.rootNode || null, seq, previous);
      return;
    }
    if (view.type === "impact") {
      await renderImpactView(main, view.guid, seq);
      return;
    }
    if (view.type === "reactivity") {
      if (window.StoryAtlasInspector) {
        await window.StoryAtlasInspector.renderReactivityView(main, {
          filters: view.filters ??= {},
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

    setBreadcrumbs([{ label: game }, { label: tr("Снимок не собран", "Index missing") }]);
    main.replaceChildren(
      el("section", { class: "missing-panel" },
        el("h1", { class: "page-title", text: `${tr("Снимок", "The")} ${game} ${tr("ещё не собран", "index has not been built")}` }),
        el("p", {
          class: "lead-desc",
          text: `${tr("База artifacts/story-atlas/", "The local file artifacts/story-atlas/")}${game}.${tr("sqlite отсутствует или несовместима. Выполните команду из папки проекта. Игру и Steam запускать не нужно.", "sqlite is missing or incompatible. Run this command from the project folder. The game and Steam can stay closed.")}`,
        }),
        el("div", { class: "code-box" },
          el("code", { text: st.buildCommand }),
          el("button", { class: "btn-primary", type: "button", text: tr("Копировать", "Copy"), onclick: () => copyText(st.buildCommand, tr("Команда скопирована", "Command copied")) })
        ),
        otherAvail ? el("button", {
          class: "btn-outline",
          type: "button",
          text: `${tr("Переключиться на", "Switch to")} ${other === "WOTR" ? "Wrath of the Righteous" : "Kingmaker"}`,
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
    setBreadcrumbs([{ label: gameLabel }, { label: tr("Обзор", "Overview") }]);

    const stats = [
      [sum.quests ?? 0, tr("Квесты", "Quests")],
      [sum.dialogs ?? 0, tr("Диалоги", "Dialogues")],
      [sum.books ?? 0, tr("Книжные эпизоды", "Book events")],
      [sum.etudes ?? 0, tr("Этюды", "Etudes")],
      [sum.flags ?? 0, tr("Флаги", "Flags")],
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
        el("span", { class: "badge quest", text: tr("Карта квеста", "Quest map") })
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
        el("span", { class: "badge dialog", text: d.dialogType === "Book" ? tr("Книжный эпизод", "Book event") : tr("Диалог", "Dialogue") })
      )
    );

    main.replaceChildren(
      el("div", { class: "atlas-intro" },
        el("div", {},
          el("h1", { class: "page-title", text: gameLabel }),
          el("p", {
            class: "lead-desc",
            text: tr("Выберите главу, откройте карту квеста или нажмите /, чтобы найти реплику или GUID.", "Browse a chapter, choose a quest map or press / to find a line of dialogue or a GUID."),
          })
        ),
        $("atlasRoute").content.cloneNode(true)
      ),
      el("div", { class: "overview-grid" },
        stats.map(([val, lbl]) => el("div", { class: "stat-box" },
          el("strong", { text: Number(val).toLocaleString(state.lang) }),
          el("span", { text: lbl })
        ))
      ),
      el("div", { class: "featured-cols" },
        el("section", { class: "panel-card" },
          el("h2", { class: "section-title mt-0", text: tr("Карты квестов", "Quest maps") }),
          el("div", { class: "link-list" }, questLinks.length ? questLinks : el("p", { class: "pane-meta", text: tr("Раскройте любой акт в каталоге слева.", "Open a chapter in the sidebar.") }))
        ),
        el("section", { class: "panel-card" },
          el("h2", { class: "section-title mt-0", text: tr("Диалоги и книжные эпизоды", "Dialogues and book events") }),
          el("div", { class: "link-list" }, dialogLinks.length ? dialogLinks : el("p", { class: "pane-meta", text: tr("Раскройте любой акт в каталоге слева.", "Open a chapter in the sidebar.") }))
        )
      )
    );
  }

  /* ---------- Quest Macro-Map View ---------- */
  async function renderQuestView(main, guid, seq = renderSeq) {
    main.replaceChildren(el("div", { class: "pane-meta", text: tr("Загрузка карты квеста…", "Loading quest map…") }));
    let data;
    try {
      data = await api({ action: "quest_map", game: state.game, guid });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `${tr("Не удалось загрузить квест", "Could not load the quest")}: ${err.message}` }));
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
        el("span", { class: "badge quest", text: tr("Квест", "Quest") }),
        qSaveSt ? el("span", { class: `badge sv-q-${qSaveSt.toLowerCase()}`, text: qSaveASt && qSaveASt !== qSaveSt ? `${tr("Сейв", "Save")}: ${qSaveASt} → ${qSaveSt}` : `${tr("Сейв", "Save")}: ${qSaveSt}` }) : null,
        q.act && (q.act !== "other" || !q.group) ? el("span", { class: "badge", text: q.act }) : null,
        q.group ? el("span", { class: "badge", text: q.group }) : null,
        q.type ? el("span", { class: "badge", text: q.type }) : null,
        el("button", { class: "guid-chip", type: "button", text: q.name, title: tr("Скопировать техническое имя", "Copy internal name"), onclick: () => copyText(q.name, tr("Имя", "Name")) }),
        el("button", { class: "guid-chip", type: "button", text: q.guid, title: tr("Скопировать GUID", "Copy GUID"), onclick: () => copyText(q.guid, "GUID") })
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
          el("strong", { text: `${tr("Дополнение", "Addendum")} (${a.name}): ` }),
          el("span", { text: aText })
        );
      });

      const touchPills = (obj.touches || []).map((t) => {
        const isWriter = t.role === "writer";
        const label = `${t.op}${t.conditional ? tr(" (усл.)", " (conditional)") : ""}: ${t.dialogName || t.actorName}`;
        return el("button", {
          type: "button",
          class: `touch-pill ${isWriter ? "writer" : "reader"}`,
          title: t.dialogGuid ? tr("Открыть диалог", "Open dialogue") : tr("Открыть влияние", "View impact"),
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
          el("button", { class: "guid-chip", type: "button", text: `${obj.name} · ${obj.guid.slice(0, 8)}`, onclick: () => copyText(obj.guid, tr("GUID цели", "Objective GUID")) })
        ),
        oDesc ? el("p", { class: "obj-desc", text: oDesc }) : null,
        addNodes.length ? el("div", { class: "addendum-list" }, addNodes) : null,
        touchPills.length ? el("div", { class: "touch-pills" }, touchPills) : null
      );
    });

    // Related Dialogs & States lists
    const dlgList = el("section", { class: "panel-card" },
      el("h3", { class: "sub-title mt-0", text: `${tr("Участвующие диалоги", "Related dialogues")} (${data.dialogs.length})` }),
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
              el("span", { class: "badge dialog", text: tr("Открыть →", "Open →") })
            ))
          : el("p", { class: "pane-meta", text: tr("Прямых диалогов не найдено.", "No direct links to dialogues.") })
      )
    );

    const stateList = el("section", { class: "panel-card" },
      el("h3", { class: "sub-title mt-0", text: `${tr("Затрагиваемые этюды и флаги", "Affected etudes and flags")} (${data.states.length})` }),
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
          : el("p", { class: "pane-meta", text: tr("Связанных этюдов/флагов не найдено.", "No related etudes or flags.") })
      )
    );

    main.replaceChildren(
      head,
      macroSection,
      el("h2", { class: "section-title", text: `${tr("Цели и дополнения", "Objectives and addenda")} (${data.objectives.length})` }),
      el("div", { class: "obj-list" }, objCards.length ? objCards : el("p", { class: "pane-meta", text: tr("У этого квеста нет отдельных целей в индексе.", "There are no indexed objectives for this quest.") })),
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
        el("span", { text: tr("Наведите на узел для подсветки связей. Щелчок открывает узел, перетаскивание двигает карту. Масштаб — Ctrl + колесо.", "Hover to trace links, click to open, drag to pan. Zoom with Ctrl + wheel.") }),
        el("div", { class: "macro-legend" },
          el("span", { class: "legend-dot l-source", text: tr("Диалоги / источники", "Dialogues / sources") }),
          el("span", { class: "legend-dot l-quest", text: tr("Квест и цели", "Quest and objectives") }),
          el("span", { class: "legend-dot l-state", text: tr("Этюды / флаги", "Etudes / flags") }),
          el("span", { class: "legend-dot l-down", text: tr("Зависимые / эпилоги", "Dependencies / epilogues") })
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
      const densityGroup = el("div", { class: "seg-group", role: "group", "aria-label": tr("Размер плиток", "Tile size") },
        [["compact", tr("Компактно", "Compact")], ["normal", tr("Стандарт", "Standard")], ["large", tr("Крупно", "Large")]].map(([k, lbl]) =>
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
        title: tr("Сбросить масштаб до 100%", "Reset zoom to 100%"),
        text: `${Math.round(state.mapZoom * 100)}%`,
        onclick: () => { applyZoom(1.0); updateSvgScale(); },
      });

      const zoomGroup = el("div", { class: "seg-group", role: "group", "aria-label": tr("Масштаб карты", "Map zoom") },
        el("button", { type: "button", text: "−", title: tr("Уменьшить плитки", "Smaller tiles"), onclick: () => { applyZoom(state.mapZoom - 0.15); updateSvgScale(); } }),
        zoomReadout,
        el("button", { type: "button", text: "+", title: tr("Увеличить плитки", "Larger tiles"), onclick: () => { applyZoom(state.mapZoom + 0.15); updateSvgScale(); } }),
        el("button", {
          type: "button",
          text: tr("Вместить", "Fit"),
          title: tr("Подогнать по ширине панели (без раздувания >105%)", "Fit to panel width (up to 105%)"),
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
            text: state.mapShowAll ? tr("Первые 14", "Show top 14") : `${tr("Показать все", "Show all")} (${mm.sources.length + data.objectives.length + mm.states.length + mm.downstream.length})`,
            onclick: () => { state.mapShowAll = !state.mapShowAll; renderMapBody(); renderToolbar(); },
          })
        : null;

      toolbar.append(
        el("strong", { text: tr("Связи квеста", "Quest connections") }),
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
        { id: q.guid, fullTitle: qFullTitle, title: truncate(qFullTitle, spec.titleMax), sub: tr("Квест", "Quest"), isRoot: true, raw: q },
        ...data.objectives.slice(0, limitObj).map((o, i) => {
          const ot = `${i + 1}. ${pickFieldText(o.text, ["Title", "DisplayName"]) || o.name}`;
          return {
            id: o.guid,
            fullTitle: ot,
            title: truncate(ot, spec.titleMax),
            sub: o.addendums?.length ? `${tr("Цель", "Objective")} · +${o.addendums.length} ${tr("доп.", "extra")}` : tr("Цель", "Objective"),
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
          sub: d.kind === "epilogue" ? `${tr("Эпилог", "Epilogue")} · ${d.op || ""}` : tr("Зависимый квест", "Dependent quest"),
          isEpilogue: d.kind === "epilogue",
          raw: d,
        };
      });

      const padX = 14;
      const stepX = spec.nodeW + spec.colGap;
      const cols = [
        { key: "sources", label: `${tr("Источники и диалоги", "Sources and dialogues")} (${colSources.length}/${mm.sources.length})`, items: colSources, x: padX },
        { key: "quest", label: `${tr("Квест и цели", "Quest and objectives")} (${Math.max(0, colQuest.length - 1)}/${data.objectives.length})`, items: colQuest, x: padX + stepX },
        { key: "states", label: `${tr("Этюды и флаги", "Etudes and flags")} (${colStates.length}/${mm.states.length})`, items: colStates, x: padX + stepX * 2 },
        { key: "downstream", label: `${tr("Дальше и эпилоги", "Outcomes and epilogues")} (${colDown.length}/${mm.downstream.length})`, items: colDown, x: padX + stepX * 3 },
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
        "aria-label": tr("Связи квеста", "Quest connections"),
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
                el("span", { text: ` · ${item.sub} · ${tr("связей на карте", "map links")}: ${linkCount}` })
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

  async function renderDialogView(main, guid, focusGuid, rootNode, seq, previous) {
    main.replaceChildren(el("div", { class: "pane-meta", text: tr("Загрузка графа диалога...", "Loading dialogue graph…") }));
    let data;
    try {
      data = previous?.data || await api({
        action: "dialog_graph",
        game: state.game,
        guid,
        rootNode: rootNode || undefined,
        maxNodes: 1000,
      });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `${tr("Не удалось загрузить диалог", "Could not load the dialogue")}: ${err.message}` }));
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
    if (data.focusNode) crumbs.push({ label: `${tr("Фокус", "Focus")}: ${data.focusNode.name}` });
    setBreadcrumbs(crumbs);

    let entriesBlock = null;
    if (data.entries?.length) {
      const shown = data.entries.slice(0, 4);
      const rest = data.entries.slice(4);
      const makeEntryChip = (e) => el("span", {
        class: "badge" + (e.conditional ? " warn" : " dialog"),
        text: `${e.kind}: ${e.sourceName}${e.conditional ? tr(" (усл.)", " (conditional)") : ""}`,
      });
      entriesBlock = el("div", { class: "entry-list" },
        el("span", { class: "pane-meta", text: `${tr("Точки входа", "Entry points")} (${data.entries.length}):` }),
        shown.map(makeEntryChip),
        rest.length
          ? el("details", { class: "inline-more" },
              el("summary", { text: `${tr("+ ещё", "+ more:")} ${rest.length}` }),
              el("div", { class: "entry-list" }, rest.map(makeEntryChip))
            )
          : null
      );
    }

    const questsBlock = data.relatedQuests?.length
      ? el("div", { class: "related-quests-row" },
          el("span", { class: "pane-meta", text: tr("Связанные квесты:", "Related quests:") }),
          data.relatedQuests.map((rq) => el("button", {
            type: "button",
            class: "touch-pill writer",
            text: pickLocalized(rq.title, rq.name),
            title: `${tr("Открыть карту квеста", "Open quest map for")} ${rq.name}`,
            onclick: () => navigate({ type: "quest", game: state.game, guid: rq.guid, name: rq.name }),
          }))
        )
      : null;

    const graphHost = el("div");

    main.replaceChildren(...[
      el("h1", { class: "page-title", text: d.name }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge dialog", text: d.dialogType === "Book" ? tr("Книжный эпизод", "Book event") : tr("Диалог", "Dialogue") }),
        el("span", { class: "badge", text: d.act || "other" }),
        el("span", { class: "badge", text: `${tr("Узлов", "Nodes")}: ${data.totalNodes}${data.truncated ? "+" : ""}` }),
        el("button", { class: "guid-chip", type: "button", text: d.guid, title: tr("Скопировать GUID диалога", "Copy dialogue GUID"), onclick: () => copyText(d.guid, tr("GUID диалога", "Dialogue GUID")) }),
        el("button", { class: "guid-chip", type: "button", text: tr("Копировать имя", "Copy name"), onclick: () => copyText(d.name, tr("Имя диалога", "Dialogue name")) }),
        d.file ? el("button", { class: "guid-chip", type: "button", text: tr("Копировать путь", "Copy path"), title: d.file, onclick: () => copyText(d.file, tr("Путь файла", "File path")) }) : null
      ),
      entriesBlock,
      questsBlock,
      graphHost,
    ].filter(Boolean));

    if (window.StoryAtlasGraph) {
      activeDialogGraph = window.StoryAtlasGraph.mountDialogGraph(graphHost, data, {
        previous,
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
              previous: previous?.inspector,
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
    main.replaceChildren(el("div", { class: "pane-meta", text: tr("Загрузка карты влияния...", "Loading impact map…") }));
    let data;
    try {
      data = await api({ action: "impact", game: state.game, guid, limit: 60 });
    } catch (err) {
      if (seq !== renderSeq) return;
      main.replaceChildren(el("div", { class: "panel-card", text: `${tr("Не удалось загрузить влияние", "Could not load the impact map")}: ${err.message}` }));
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
                el("span", { class: "title", text: `${it.op_type}${it.negated ? " (NOT)" : ""}${it.conditional ? tr(" (усл.)", " (conditional)") : ""}` }),
                el("span", { class: "sub", text: `${it.actor_name} · ${it.act_tag || "other"}` })
              ),
              el("span", { class: "badge", text: it.dialog_guid ? tr("Диалог →", "Dialogue →") : it.actor_kind.replace("Blueprint", "") })
            ))
          : el("p", { class: "pane-meta", text: tr("Записей нет.", "No entries.") })
      )
    );

    const conflictsCard = data.conflicting_etudes?.length
      ? el("section", { class: "panel-card" },
          el("h3", { class: "sub-title mt-0", text: `${tr("Конфликтующие этюды", "Conflicting etudes")} (${data.conflicting_etudes.length})` }),
          el("div", { class: "link-list" },
            data.conflicting_etudes.map((c) => el("button", {
              type: "button",
              class: "link-row",
              onclick: () => navigate({ type: "impact", game: state.game, guid: c.etude_guid, name: c.etude_name }),
            },
              el("span", {},
                el("span", { class: "title", text: c.etude_name }),
                el("span", { class: "sub", text: `${tr("Группа", "Group")}: ${c.group_name}` })
              ),
              el("span", { class: "badge warn", text: tr("Конфликт", "Conflict") })
            ))
          )
        )
      : null;

    main.replaceChildren(
      el("h1", { class: "page-title", text: t.name }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge etude", text: t.kind.replace("Blueprint", "") }),
        el("span", { class: "badge", text: `${tr("Изменяют", "Writers")}: ${data.counts.writers}` }),
        el("span", { class: "badge", text: `${tr("Проверяют", "Readers")}: ${data.counts.readers}` }),
        el("span", { class: "badge epilogue", text: `${tr("Эпилогов", "Epilogues")}: ${data.counts.epilogues}` }),
        el("button", { class: "guid-chip", type: "button", text: t.guid, onclick: () => copyText(t.guid, "GUID") })
      ),
      el("div", { class: "two-col" },
        makeActorList(tr("Кто изменяет", "Writers"), data.writers || []),
        makeActorList(tr("Кто проверяет", "Readers"), data.readers || []),
        conflictsCard,
        data.epilogues?.length ? makeActorList(tr("Влияние на эпилоги", "Impact on epilogues"), data.epilogues) : null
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
      if (state.saveFailure) {
        box.append(el("button", {
          type: "button", class: "btn-ghost nav-compact", text: "✕",
          "aria-label": tr("Закрыть предупреждение", "Dismiss warning"),
          onclick: () => updateSaveBarUi(),
        }));
      }
    }
  }

  function updateSaveBarUi(preserveFailure = false) {
    if (!preserveFailure) state.saveFailure = null;
    const a = state.saves.A;
    const b = state.saves.B;
    $("saveLabelA").textContent = a ? `A: ${a.label} (${a.game}, ${tr("гл.", "ch.")} ${a.chapter})` : tr("Сейв A · выберите .zks или перетащите", "Save A · drop a .zks or browse");
    $("saveLabelB").textContent = b ? `B: ${b.label} (${b.game}, ${tr("гл.", "ch.")} ${b.chapter})` : tr("+ Сейв B для сравнения", "+ Save B to compare");
    $("saveDropA").classList.toggle("loaded", Boolean(a));
    $("saveDropB").classList.toggle("loaded", Boolean(b));
    $("saveClearA").hidden = !a;
    $("saveClearB").hidden = !b;
    $("saveSwap").hidden = !(a && b);
    $("saveDiffBtn").hidden = !(a && b);
    $("saveResetAll").hidden = !(a || b);

    const mismatch = [];
    if (a && a.game !== state.game) mismatch.push(`${tr("Сейв A принадлежит", "Save A belongs to")} ${a.game}`);
    if (b && b.game !== state.game) mismatch.push(`${tr("Сейв B принадлежит", "Save B belongs to")} ${b.game}`);
    if (state.saveFailure) {
      const { name, message } = state.saveFailure;
      showSaveWarn(`${tr("Не удалось загрузить", "Could not load")} ${name}: ${window.AtlasLanguage.saveError(message)}`);
    } else if (mismatch.length) {
      showSaveWarn(`${mismatch.join("; ")}, ${tr("а открыт Атлас", "but this atlas shows")} ${state.game}. ${tr("Оверлей отключён до переключения игры или сброса.", "Switch games or clear the saves to enable the overlay.")}`);
    } else if (a && b && a.campaign !== b.campaign) {
      showSaveWarn(tr("Сейвы A и B из разных кампаний. Сравнение может быть неточным.", "A and B belong to different campaigns. Some differences may be misleading."));
    } else {
      showSaveWarn("");
    }
  }

  async function loadSaveFile(slot, file) {
    if (!file || typeof StorySave === "undefined") return;
    showSaveWarn("");
    try {
      const parsed = await StorySave.read(file, state.game);
      state.saves[slot] = parsed;
      updateSaveBarUi();
      showToast(`${tr("Загружен Сейв", "Loaded save")} ${slot}: ${parsed.label} (${parsed.game})`);
      renderCurrentView(true);
    } catch (err) {
      state.saveFailure = { name: file.name, message: err.message };
      updateSaveBarUi(true);
    }
  }

  function renderSaveDiffView(main) {
    const a = state.saves.A;
    const b = state.saves.B;
    setBreadcrumbs([
      { label: state.game, onClick: () => navigate({ type: "overview", game: state.game }) },
      { label: tr("Сводка отличий сохранений", "Save comparison") },
    ]);
    if (!a || !b) {
      main.replaceChildren(el("div", { class: "panel-card", text: tr("Загрузите оба сохранения, чтобы сравнить их.", "Load saves A and B above to compare them.") }));
      return;
    }
    let changes;
    try {
      changes = StorySave.compare(a, b);
    } catch (err) {
      main.replaceChildren(el("div", { class: "panel-card", text: `${tr("Сравнение невозможно", "Could not compare")}: ${window.AtlasLanguage.saveError(err.message)}` }));
      return;
    }

    const groupLabels = {
      etudes: tr("Этюды", "Etudes"),
      flags: tr("Флаги", "Flags"),
      quests: tr("Квесты", "Quests"),
      objectives: tr("Цели квестов", "Quest objectives"),
      answers: tr("Выбранные ответы", "Selected answers"),
      cues: tr("Показанные реплики", "Viewed cues"),
      dialogs: tr("Пройденные диалоги", "Completed dialogues"),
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
              el("span", { class: "badge", text: tr("Открыть →", "Open →") })
            )
          )
        )
      )
    );

    main.replaceChildren(
      el("h1", { class: "page-title", text: `${tr("Сводка отличий", "Changes")}: ${a.label} → ${b.label}` }),
      el("div", { class: "meta-strip" },
        el("span", { class: "badge", text: `${tr("Игра", "Game")}: ${a.game}` }),
        el("span", { class: "badge", text: `${tr("Всего изменений", "Changes")}: ${changes.length}` })
      ),
      sections.length ? el("div", { class: "two-col save-changes" }, sections) : el("div", { class: "panel-card mt-12", text: tr("Значимых отличий в сюжетных полях не обнаружено.", "No story changes found.") })
    );
  }

  function wireSaveDrop(slot, dropEl, inputEl, clearBtn) {
    dropEl.addEventListener("keydown", (ev) => {
      if (ev.key === " " || ev.key === "Enter") {
        ev.preventDefault();
        inputEl.click();
      }
    });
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
      renderCurrentView(true);
    });
  }

  wireSaveDrop("A", $("saveDropA"), $("saveInputA"), $("saveClearA"));
  wireSaveDrop("B", $("saveDropB"), $("saveInputB"), $("saveClearB"));
  $("saveSwap").addEventListener("click", () => {
    const tmp = state.saves.A;
    state.saves.A = state.saves.B;
    state.saves.B = tmp;
    updateSaveBarUi();
    renderCurrentView(true);
  });
  $("saveDiffBtn").addEventListener("click", () => navigate({ type: "save_diff", game: state.game }));
  $("saveResetAll").addEventListener("click", () => {
    state.saves = { A: null, B: null };
    updateSaveBarUi();
    renderCurrentView(true);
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

  const prefs = document.querySelector(".prefs-menu");
  document.addEventListener("click", (ev) => {
    if (!prefs.contains(ev.target)) prefs.open = false;
  });
  prefs.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      prefs.open = false;
      prefs.querySelector("summary").focus();
      ev.stopPropagation();
    }
  });
  $("themeToggle").addEventListener("click", () => applyTheme(root.dataset.theme === "dark" ? "light" : "dark"));
  $("accentGreen").addEventListener("click", () => applyAccent("green"));
  $("accentGold").addEventListener("click", () => applyAccent("gold"));
  $("accentPurple").addEventListener("click", () => applyAccent("purple"));

  $("quitBtn").addEventListener("click", async () => {
    $("quitBtn").disabled = $("langRU").disabled = $("langEN").disabled = true;
    await languageWrite;
    clearInterval(heartbeat);
    clearTimeout(toastTimer);
    window.removeEventListener("pagehide", leave);
    activeDialogGraph?.destroy();
    ++renderSeq;
    sendLifecycle("quit");
    document.body.replaceChildren(
      el("main", { class: "shutdown-view" },
        el("h1", { class: "page-title", text: tr("Сеанс Сюжетного Атласа завершён", "Story Atlas closed") }),
        el("p", { class: "lead-desc", text: tr("Локальный сервер остановлен. Эту вкладку можно закрыть.", "The local server has stopped. You can close this tab.") })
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
    if (!$("workspace")) return;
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
  applyLang(root.lang, false);
  applyTheme("dark");
  applyAccent(readCookie("pfkit_accent") || "gold");
  applyDensity(readCookie("pfkit_density") || "normal");
  const savedZoom = parseFloat(readCookie("pfkit_zoom") || "1");
  applyZoom(Number.isFinite(savedZoom) ? savedZoom : 1.0);
  applySidebar(readCookie("pfkit_sidebar") === "1");
  loadStatus().catch((err) => {
    $("mainView").replaceChildren(el("div", { class: "panel-card", text: `${tr("Ошибка подключения к серверу", "Could not connect to the server")}: ${err.message}` }));
  });
})();
