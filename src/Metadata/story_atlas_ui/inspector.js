/* Pathfinder Story Atlas — Right Inspector Panel, Impact Drill-Down, Mod Hooks & RPG Reactivity View (25.3.3)
 * Zero external CDN dependencies, strict CSP compliant (no inline style attributes). */
(() => {
  "use strict";

  const { tr } = window.AtlasLanguage;

  const CATEGORY_LABELS = {
    get mythic() { return tr("Мифик", "Mythic path"); },
    get alignment() { return tr("Мировоззрение", "Alignment"); },
    get skill() { return tr("Навык / DC", "Skill / DC"); },
    get class() { return tr("Класс", "Class"); },
    get race() { return tr("Раса", "Race"); },
    get fact_deity_bg() { return tr("Божество / факт", "Deity / fact"); },
    get companion() { return tr("Спутник", "Companion"); },
    get item() { return tr("Предмет", "Item"); },
    get kingdom() { return tr("Королевство / поход", "Kingdom / crusade"); },
    get gender() { return tr("Пол", "Gender"); },
  };

  const HOOK_LABELS = {
    get answers_list() { return tr("Список ответов (AnswersList)", "Answers (AnswersList)"); },
    get cue_sequence() { return tr("Вставка спутников (CueSequence)", "Companion interjection (CueSequence)"); },
    get cue_selection() { return tr("Ветвление реплик (CueSelection)", "Cue branch (CueSelection)"); },
    get etude_trigger() { return tr("Триггер этюда (Etude)", "Etude trigger (Etude)"); },
  };

  const RISK_LABELS = {
    get low() { return tr("Низкий риск", "Low risk"); },
    get medium() { return tr("Средний риск", "Medium risk"); },
    get high() { return tr("Высокий риск", "High risk"); },
  };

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

  function formatAtomParams(atom) {
    const p = atom.params || {};
    const parts = [];
    if (p.states?.length) parts.push(p.states.join("|"));
    if (p.state) parts.push(p.state);
    if (p.values?.length) parts.push((p.exceptValues ? "≠" : "=") + p.values.join(","));
    if (p.min !== undefined || p.max !== undefined) parts.push(`${p.min ?? 0}..${p.max ?? 0}`);
    if (p.currentDialog) parts.push("CurrentDialog");
    if (p.alignment) parts.push(p.alignment);
    if (p.race) parts.push(p.race);
    if (p.minLevel !== undefined) parts.push(`lvl≥${p.minLevel}`);
    if (p.quantity !== undefined) parts.push(`×${p.quantity}`);
    if (p.chapter !== undefined) parts.push(`ch.${p.chapter}`);
    return parts.join(", ");
  }

  function collectNodeStateRefs(node, refNames) {
    const refs = new Map();
    function walkCond(ast) {
      if (!ast) return;
      if (ast.node === "atom" && ast.target) {
        const info = refNames[ast.target] || { name: ast.target.slice(0, 8), kind: "Unknown" };
        if (!refs.has(ast.target)) refs.set(ast.target, { guid: ast.target, name: info.name, kind: info.kind, source: tr("Условие", "Condition") });
      } else if (ast.node === "not") {
        walkCond(ast.child);
      } else if (ast.node === "group") {
        for (const ch of ast.children || []) walkCond(ch);
      }
    }
    function walkAct(list) {
      for (const item of list || []) {
        if (item.node === "action" && item.target) {
          const info = refNames[item.target] || { name: item.target.slice(0, 8), kind: "Unknown" };
          if (!refs.has(item.target)) refs.set(item.target, { guid: item.target, name: info.name, kind: info.kind, source: tr("Действие", "Action") });
        } else if (item.node === "conditional") {
          walkCond(item.cond);
          walkAct(item.if_true);
          walkAct(item.if_false);
        } else if (item.node === "random") {
          walkAct(item.actions);
        }
      }
    }
    for (const c of node.conditions || []) walkCond(c.ast);
    for (const a of node.actions || []) walkAct(a.ast);
    return [...refs.values()];
  }

  // Translate the indexer's count labels without changing game identifiers or custom notes.
  function hookNotes(hook) {
    const counts = {
      answers: tr("Ответы", "Answers"), incoming: tr("Входящие", "Incoming"),
      checks: tr("Проверки", "Checks"), cues: tr("Реплики", "Cues"), entries: tr("Входы", "Entries"),
    };
    return (hook.notes || "").replace(/(\d+) (answers|incoming|checks|cues|entries)\b/g,
      (_, count, kind) => `${counts[kind]}: ${count}`);
  }

  function buildHookSnippet(game, dialog, node, hook) {
    return [
      `${tr("### Точка врезки для мода", "### Mod hook")} (${game})`,
      `- ${tr("**Диалог:**", "**Dialogue:**")} \`${dialog.name}\` (\`${dialog.guid}\`)`,
      `- ${tr("**Узел:**", "**Node:**")} \`${node.name}\` (\`${node.guid}\`, \`${node.kind}\`)`,
      `- ${tr("**Файл:**", "**File:**")} \`${node.file || dialog.file || ""}\``,
      `- ${tr("**Тип врезки:**", "**Hook type:**")} \`${hook.hookKind}\` (${HOOK_LABELS[hook.hookKind] || hook.hookKind})`,
      `- ${tr("**Оценка риска:**", "**Risk:**")} \`${hook.risk}\` (${hookNotes(hook)})`,
      `- ${tr("**Метрики:** элементов", "**Metrics:** entries")}=${hook.existingCount}, ${tr("входящих", "incoming")}=${hook.incomingRefs}, ${tr("зависимых проверок", "dependent checks")}=${hook.dependentChecks}${hook.showOnce ? ", ShowOnce=true" : ""}`,
    ].join("\n");
  }

  /* ---------- Right Inspector Panel for Dialog Graph ---------- */
  function createInspector(hostEl, data, opts) {
    const {
      game,
      api,
      cleanText,
      copyText,
      onJumpToNodeInDialog,
      onOpenDialog,
      onOpenQuest,
      onOpenImpactPage,
      onFocusSubtree,
      onToggleCollapse,
      getNodeCollapseInfo,
      saves = null,
    } = opts;

    const saveA = saves?.A && saves.A.game === game ? saves.A : null;
    const saveB = saves?.B && saves.B.game === game ? saves.B : null;

    const refNames = data.refNames || {};
    const hookByGuid = new Map((data.hooks || []).map((h) => [h.nodeGuid, h]));
    const reactByGuid = new Map();
    for (const r of data.reactivity || []) {
      if (!reactByGuid.has(r.ownerGuid)) reactByGuid.set(r.ownerGuid, []);
      reactByGuid.get(r.ownerGuid).push(r);
    }

    const st = opts.previous || {
      tab: "node", // "node" | "impact" | "raw"
      node: null,
      impactTargetGuid: null,
      impactCache: new Map(),
      rawCache: new Map(),
    };

    const panel = el("aside", { class: "dg-inspector", "aria-label": tr("Инспектор узла", "Node inspector") });
    const tabBar = el("div", { class: "insp-tabs", role: "tablist" });
    const body = el("div", { class: "insp-body" });
    panel.append(tabBar, body);
    hostEl.replaceChildren(panel);

    function setTab(tab) {
      st.tab = tab;
      renderTabs();
      renderBody();
    }

    function renderTabs() {
      tabBar.replaceChildren(
        ...[
          ["node", tr("Узел и условия", "Node & conditions")],
          ["impact", tr("Последствия", "Impact")],
          ["raw", tr("Сырой JSON", "Raw JSON")],
        ].map(([k, lbl]) =>
          el("button", {
            type: "button",
            role: "tab",
            "aria-selected": String(st.tab === k),
            text: lbl,
            onclick: () => setTab(k),
          })
        )
      );
    }

    function onRefClick(guid) {
      const info = refNames[guid];
      if (info && info.dialogGuid === data.dialog.guid && onJumpToNodeInDialog) {
        if (onJumpToNodeInDialog(guid)) return;
      }
      if (info && info.kind === "BlueprintQuest" && onOpenQuest) {
        onOpenQuest(guid, info.name);
        return;
      }
      // Show inline impact inside the Consequences tab
      st.impactTargetGuid = guid;
      setTab("impact");
    }

    /* ----- Recursive Condition AST Renderer (with optional .zks evaluation overlay) ----- */
    function renderCondAst(ast, atomResults = null) {
      if (!ast) return null;
      const ev = atomResults ? atomResults.get(ast) : null;
      const evalCls = ev ? ` eval-${ev.verdict}` : "";
      if (ast.node === "group") {
        const op = (ast.op || "And").toUpperCase();
        const children = (ast.children || []).map((ch) => renderCondAst(ch, atomResults)).filter(Boolean);
        return el("div", { class: `ast-group op-${op.toLowerCase()}${evalCls}` },
          el("div", { class: "ast-op-row" },
            el("span", { class: `ast-op-pill op-${op.toLowerCase()}`, text: op }),
            ev ? el("span", { class: `eval-pill eval-${ev.verdict}`, text: ev.verdict === "true" ? "✓ true" : (ev.verdict === "false" ? "✕ false" : "? unknown") }) : null,
            !ev && ast.has_unknown ? el("span", { class: "ast-unk-pill", text: "? unknown" }) : null
          ),
          el("div", { class: "ast-children" }, children)
        );
      }
      if (ast.node === "not") {
        return el("div", { class: `ast-group op-not${evalCls}` },
          el("div", { class: "ast-op-row" },
            el("span", { class: "ast-not-pill", text: "NOT" }),
            ev ? el("span", { class: `eval-pill eval-${ev.verdict}`, text: ev.verdict === "true" ? "✓ true" : (ev.verdict === "false" ? "✕ false" : "? unknown") }) : null
          ),
          el("div", { class: "ast-children" }, renderCondAst(ast.child, atomResults))
        );
      }
      if (ast.node === "atom") {
        const ref = ast.target ? refNames[ast.target] : null;
        const targetLabel = ref ? ref.name : (ast.target ? ast.target.slice(0, 8) : "");
        const paramStr = formatAtomParams(ast);
        const isUnk = ev ? ev.verdict === "unknown" : (ast.eval && ast.eval !== "zks");
        return el("div", { class: "ast-atom" + (ast.not ? " is-neg" : "") + (isUnk ? " is-unk" : "") + evalCls },
          ev ? el("span", { class: `eval-pill eval-${ev.verdict}`, text: ev.verdict === "true" ? "✓" : (ev.verdict === "false" ? "✕" : "?") }) : null,
          ast.not ? el("span", { class: "ast-not-pill", text: "NOT" }) : null,
          el("span", { class: "ast-type", text: ast.type || "Condition" }),
          ast.target
            ? el("button", {
                type: "button",
                class: "ast-ref-btn",
                text: targetLabel,
                title: `${targetLabel} (${ast.target}) ${tr("— клик для просмотра влияния / перехода", "— view impact or follow link")}`,
                onclick: () => onRefClick(ast.target),
              })
            : null,
          paramStr ? el("span", { class: "ast-params", text: `(${paramStr})` }) : null,
          ev?.reason ? el("div", { class: "eval-reason", text: ev.reason }) : null,
          !ev && isUnk ? el("span", { class: "ast-unk-pill", title: tr("Не вычисляется по одному .zks (кодовое / runtime-only условие)", "Requires information outside the save, such as runtime state."), text: "? unknown" }) : null
        );
      }
      return null;
    }

    /* ----- Recursive Action AST Renderer (Preserving Conditional IfTrue / IfFalse) ----- */
    function renderActionList(list) {
      if (!list || !list.length) return el("div", { class: "pane-meta", text: tr("(пусто)", "(empty)") });
      return el("div", { class: "act-tree-list" },
        list.map((item) => {
          if (item.node === "conditional") {
            return el("div", { class: "act-cond-box" },
              el("div", { class: "act-cond-head" },
                el("span", { class: "ast-op-pill op-if", text: "IF" }),
                el("span", { class: "pane-meta", text: tr("Условное действие (Conditional)", "Conditional action") })
              ),
              item.cond ? el("div", { class: "act-cond-pred" }, renderCondAst(item.cond)) : null,
              item.if_true?.length
                ? el("div", { class: "act-branch branch-true" },
                    el("div", { class: "act-branch-label", text: tr("THEN (если истинно):", "THEN (true)") }),
                    renderActionList(item.if_true)
                  )
                : null,
              item.if_false?.length
                ? el("div", { class: "act-branch branch-false" },
                    el("div", { class: "act-branch-label", text: tr("ELSE (если ложно):", "ELSE (false)") }),
                    renderActionList(item.if_false)
                  )
                : null
            );
          }
          if (item.node === "random") {
            return el("div", { class: "act-cond-box" },
              el("div", { class: "act-cond-head" },
                el("span", { class: "ast-op-pill op-rand", text: "RANDOM" }),
                el("span", { class: "pane-meta", text: tr("Случайная ветка", "Random branch") })
              ),
              renderActionList(item.actions)
            );
          }
          const ref = item.target ? refNames[item.target] : null;
          const targetLabel = ref ? ref.name : (item.target ? item.target.slice(0, 8) : "");
          const pStr = Object.entries(item.params || {}).map(([k, v]) => `${k}=${v}`).join(", ");
          return el("div", { class: "ast-atom" },
            el("span", { class: "ast-type act-kind", text: item.type || "Action" }),
            item.target
              ? el("button", {
                  type: "button",
                  class: "ast-ref-btn",
                  text: targetLabel,
                  title: `${targetLabel} (${item.target}) ${tr("— посмотреть влияние", "— view impact")}`,
                  onclick: () => onRefClick(item.target),
                })
              : null,
            pStr ? el("span", { class: "ast-params", text: `(${pStr})` }) : null
          );
        })
      );
    }

    /* ----- Tab 1: Node & Conditions ----- */
    function renderNodeTab(node) {
      const collapseInfo = getNodeCollapseInfo ? getNodeCollapseInfo(node.id) : null;
      const hook = hookByGuid.get(node.guid) || null;
      const reactItems = reactByGuid.get(node.guid) || [];

      const textEntries = [];
      for (const [field, val] of Object.entries(node.text || {})) {
        const ru = cleanText(val?.ru || "");
        const en = cleanText(val?.en || "");
        if (ru || en) {
          textEntries.push(
            el("div", { class: "insp-text-block" },
              el("div", { class: "insp-field-label", text: field }),
              el("p", { class: "insp-text-ru", text: tr(ru, en) || ru || en }),
              ru && en && ru !== en ? el("p", { class: "insp-text-en", text: tr(en, ru) }) : null
            )
          );
        }
      }

      const hookCard = hook
        ? el("section", { class: `insp-hook-card risk-${hook.risk}` },
            el("div", { class: "insp-section-head" },
              el("strong", { text: tr("Точка врезки для мода", "Mod hook") }),
              el("span", { class: `badge risk-badge-${hook.risk}`, text: RISK_LABELS[hook.risk] || hook.risk })
            ),
            el("div", { class: "pane-meta", text: `${HOOK_LABELS[hook.hookKind] || hook.hookKind} · ${hookNotes(hook)}` }),
            el("button", {
              type: "button",
              class: "btn-primary nav-compact mt-8",
              text: tr("Копировать ТЗ для агента", "Copy brief for agent"),
              onclick: () => copyText(buildHookSnippet(game, data.dialog, node, hook), tr("ТЗ точки врезки", "Mod hook brief")),
            })
          )
        : null;

      const reactCard = reactItems.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: `${tr("RPG-реактивность", "RPG reactivity")} (${reactItems.length})` }),
            el("div", { class: "touch-pills" },
              reactItems.map((r) =>
                el("span", {
                  class: "badge flag",
                  text: `${CATEGORY_LABELS[r.category] || r.category}: ${r.subtype}${r.dc ? ` DC ${r.dc}` : ""}`,
                })
              )
            )
          )
        : null;

      const saveCmp = (saveA || saveB) && window.StoryAtlasSave
        ? window.StoryAtlasSave.compareDialogNode(node, saveA, saveB, refNames)
        : null;
      const activeEval = saveCmp?.primary || null;

      let saveCard = null;
      if (activeEval) {
        const labels = window.StoryAtlasSave.STATUS_LABELS;
        const reasons = [
          ...(activeEval.blockedBy || []).map((r) => `✕ ${r}`),
          ...(activeEval.unselectableBy || []).map((r) => `${tr("✕ (выбор", "✕ (selection")}) ${r}`),
          ...(activeEval.unknownReasons || []).map((r) => `? ${r}`),
        ];
        saveCard = el("section", { class: `insp-save-card sv-${activeEval.status}` },
          el("div", { class: "insp-section-head" },
            el("strong", { text: saveA && saveB ? tr("Сравнение сохранений (A → B)", "Save comparison (A → B)") : tr("Состояние на сохранении .zks", "Save state (.zks)") }),
            el("span", { class: `badge sv-badge-${activeEval.status}`, text: labels[activeEval.status] || activeEval.status })
          ),
          saveCmp.diffLabel ? el("div", { class: `badge sv-diff-badge diff-${saveCmp.diff}`, text: `${tr("Изменение", "Change")}: ${saveCmp.diffLabel}` }) : null,
          saveA && saveB && saveCmp.a && saveCmp.b
            ? el("div", { class: "pane-meta", text: `A (${saveA.label}): ${labels[saveCmp.a.status]} ${saveCmp.a.seen ? tr("· было в истории", "· in history") : ""} → B (${saveB.label}): ${labels[saveCmp.b.status]} ${saveCmp.b.seen ? tr("· было в истории", "· in history") : ""}` })
            : el("div", { class: "pane-meta", text: `${tr("В истории сохранения", "In save history")}: ${activeEval.seen ? tr("да (выбиралось/показывалось)", "yes (chosen or shown)") : tr("не зафиксировано", "no record")}` }),
          reasons.length
            ? el("div", { class: "insp-save-reasons" }, reasons.map((r) => el("div", { class: "formula-line", text: r })))
            : null
        );
      }

      const condSection = el("section", { class: "insp-section" },
        el("h4", { class: "insp-h4", text: `${tr("Условия", "Conditions")} (${(node.conditions || []).length})` }),
        node.conditions?.length
          ? node.conditions.map((c) => {
              const cev = activeEval?.condEvals?.get(c) || null;
              return el("div", { class: "insp-slot-block" },
                el("div", { class: "insp-slot-title", text: c.slot }),
                c.ast ? renderCondAst(c.ast, cev?.atomResults || null) : el("div", { class: "formula-line", text: c.formula })
              );
            })
          : el("div", { class: "pane-meta", text: tr("Условий нет — узел доступен безусловно.", "This node has no conditions.") })
      );

      const entriesSection = data.entries?.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: `${tr("Кто запускает диалог", "Dialogue triggers")} (${data.entries.length})` }),
            el("div", { class: "insp-entry-list" },
              data.entries.map((e) =>
                el("div", { class: "insp-entry-item" },
                  el("span", { class: "badge" + (e.conditional ? " warn" : " dialog"), text: e.kind }),
                  el("span", { text: e.sourceName }),
                  e.conditional ? el("span", { class: "pane-meta", text: tr("(условно)", "(conditional)") }) : null
                )
              )
            )
          )
        : null;

      body.replaceChildren(...[
        el("div", { class: "insp-node-head" },
          el("div", { class: "insp-badges" },
            el("span", { class: `badge dg-kind-${node.kind}`, text: `${node.id} · ${node.kind}` }),
            node.speaker ? el("span", { class: "badge dialog", text: node.speaker }) : null,
            node.showOnce ? el("span", { class: "badge", text: node.showOnceCurrentDialog ? "ShowOnceCurrentDialog" : "ShowOnce" }) : null,
            node.alignmentReq ? el("span", { class: "badge warn", text: node.alignmentReq }) : null,
            node.mythicReq ? el("span", { class: "badge flag", text: `${tr("Мифический путь", "Mythic path")}: ${node.mythicReq}` }) : null,
            node.statType ? el("span", { class: "badge epilogue", text: `${node.statType} DC ${node.dc ?? 0}` }) : null
          ),
          el("h3", { class: "insp-node-name", text: node.name }),
          el("div", { class: "insp-copy-row" },
            el("button", { type: "button", class: "guid-chip", text: node.guid.slice(0, 12) + "…", title: node.guid, onclick: () => copyText(node.guid, tr("GUID узла", "Node GUID")) }),
            el("button", { type: "button", class: "guid-chip", text: tr("Имя", "Name"), onclick: () => copyText(node.name, tr("Имя узла", "Node name")) }),
            node.file ? el("button", { type: "button", class: "guid-chip", text: tr("Путь", "Path"), title: node.file, onclick: () => copyText(node.file, tr("Путь файла", "File path")) }) : null,
            collapseInfo?.hasKids && node.id !== data.rootId
              ? el("button", {
                  type: "button",
                  class: "btn-outline nav-compact",
                  text: collapseInfo.collapsed ? `${tr("Развернуть", "Expand")} (+${collapseInfo.hidden})` : tr("Свернуть", "Collapse"),
                  onclick: () => onToggleCollapse(node.id),
                })
              : null,
            collapseInfo?.hasKids && node.id !== data.rootId && onFocusSubtree
              ? el("button", { type: "button", class: "btn-outline nav-compact", text: tr("Фокус", "Focus"), onclick: () => onFocusSubtree(node.guid) })
              : null
          )
        ),
        textEntries.length ? el("section", { class: "insp-section" }, textEntries) : null,
        saveCard,
        hookCard,
        reactCard,
        condSection,
        entriesSection,
      ].filter(Boolean));
    }

    /* ----- Tab 2: Consequences & Impact Drill-Down ----- */
    async function renderImpactTab(node) {
      const stateRefs = collectNodeStateRefs(node, refNames);
      if (!st.impactTargetGuid && stateRefs.length) {
        st.impactTargetGuid = stateRefs[0].guid;
      }

      const actionsSection = el("section", { class: "insp-section" },
        el("h4", { class: "insp-h4", text: `${tr("Действия узла", "Node actions")} (${(node.actions || []).length})` }),
        node.actions?.length
          ? node.actions.map((a) =>
              el("div", { class: "insp-slot-block" },
                el("div", { class: "insp-slot-title", text: a.slot }),
                a.ast ? renderActionList(a.ast) : el("div", { class: "formula-line", text: a.summary })
              )
            )
          : el("div", { class: "pane-meta", text: tr("У этого узла нет действий.", "This node has no actions.") })
      );

      const refChips = stateRefs.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: tr("Выберите состояние, чтобы увидеть реакции", "Select a state to find reactions") }),
            el("div", { class: "touch-pills" },
              stateRefs.map((r) =>
                el("button", {
                  type: "button",
                  class: "touch-pill" + (st.impactTargetGuid === r.guid ? " active-pill" : ""),
                  text: `${r.name}`,
                  title: `${r.kind} · ${r.source} · ${r.guid}`,
                  onclick: () => { st.impactTargetGuid = r.guid; renderImpactTab(node); },
                })
              )
            )
          )
        : null;

      const impactHost = el("section", { class: "insp-section" });
      body.replaceChildren(...[actionsSection, refChips, impactHost].filter(Boolean));

      const targetGuid = st.impactTargetGuid;
      if (!targetGuid) {
        impactHost.append(el("div", { class: "pane-meta", text: tr("Кликните по любому флагу, этюду или квесту в условиях/действиях, чтобы увидеть все реакции в игре.", "Choose a flag, etude or quest in a condition or action to see its impact.") }));
        return;
      }

      impactHost.append(el("div", { class: "pane-meta", text: tr("Загрузка карты последствий (Impact)...", "Loading impact map…") }));
      let imp = st.impactCache.get(targetGuid);
      if (!imp) {
        try {
          imp = await api({ action: "impact", game, guid: targetGuid, limit: 40 });
          st.impactCache.set(targetGuid, imp);
        } catch (err) {
          impactHost.replaceChildren(el("div", { class: "pane-meta", text: `${tr("Ошибка загрузки Impact", "Could not load impact")}: ${err.message}` }));
          return;
        }
      }
      // Guard against stale async render if user switched tab or node
      if (st.tab !== "impact" || st.impactTargetGuid !== targetGuid) return;

      const t = imp.state || { guid: targetGuid, name: targetGuid.slice(0, 8), kind: "Unknown" };
      const makeMiniList = (title, items, badgeCls) => {
        if (!items?.length) return null;
        return el("div", { class: "insp-impact-group" },
          el("div", { class: "insp-slot-title", text: `${title} (${items.length})` }),
          items.slice(0, 18).map((it) =>
            el("button", {
              type: "button",
              class: "insp-impact-row",
              onclick: () => {
                if (it.dialog_guid && onOpenDialog) onOpenDialog(it.dialog_guid, it.actor_guid);
                else if (onOpenImpactPage) onOpenImpactPage(it.actor_guid, it.actor_name);
              },
            },
              el("span", { class: "insp-impact-main", text: `${it.op_type}${it.negated ? " (NOT)" : ""}${it.conditional ? tr(" (усл.)", " (conditional)") : ""}` }),
              el("span", { class: "insp-impact-sub", text: `${it.actor_name} · ${it.act_tag || "other"}` }),
              el("span", { class: `badge ${badgeCls}`, text: it.dialog_guid ? tr("Диалог →", "Dialogue →") : it.actor_kind.replace("Blueprint", "") })
            )
          )
        );
      };

      const conflictsBlock = imp.conflicting_etudes?.length
        ? el("div", { class: "insp-impact-group" },
            el("div", { class: "insp-slot-title", text: `${tr("Конфликты m_ConflictingGroups", "m_ConflictingGroups conflicts")} (${imp.conflicting_etudes.length})` }),
            imp.conflicting_etudes.slice(0, 12).map((c) =>
              el("button", {
                type: "button",
                class: "insp-impact-row",
                onclick: () => { st.impactTargetGuid = c.etude_guid; renderImpactTab(node); },
              },
                el("span", { class: "insp-impact-main", text: c.etude_name }),
                el("span", { class: "insp-impact-sub", text: `${tr("Группа", "Group")}: ${c.group_name}` }),
                el("span", { class: "badge warn", text: tr("Конфликт", "Conflict") })
              )
            )
          )
        : null;

      impactHost.replaceChildren(...[
        el("div", { class: "insp-section-head" },
          el("strong", { text: `${tr("Последствия", "Impact")}: ${t.name}` }),
          onOpenImpactPage
            ? el("button", { type: "button", class: "guid-chip", text: tr("На весь экран →", "Full screen →"), onclick: () => onOpenImpactPage(t.guid, t.name) })
            : null
        ),
        el("div", { class: "insp-badges" },
          el("span", { class: "badge etude", text: t.kind.replace("Blueprint", "") }),
          el("span", { class: "badge", text: `${tr("Изменяют", "Writers")}: ${imp.counts.writers}` }),
          el("span", { class: "badge", text: `${tr("Проверяют", "Readers")}: ${imp.counts.readers}` }),
          imp.counts.conflicting_etudes ? el("span", { class: "badge warn", text: `${tr("Конфликтов", "Conflicts")}: ${imp.counts.conflicting_etudes}` }) : null,
          imp.counts.epilogues ? el("span", { class: "badge epilogue", text: `${tr("Эпилогов", "Epilogues")}: ${imp.counts.epilogues}` }) : null
        ),
        makeMiniList(tr("Кто изменяет", "Writers"), imp.writers, "dialog"),
        makeMiniList(tr("Кто проверяет", "Readers"), imp.readers, "etude"),
        conflictsBlock,
        makeMiniList(tr("Влияние на эпилоги", "Impact on epilogues"), imp.epilogues, "epilogue"),
      ].filter(Boolean));
    }

    /* ----- Tab 3: Raw Dump JSON ----- */
    async function renderRawTab(node) {
      body.replaceChildren(el("div", { class: "pane-meta", text: tr("Чтение исходного JSON дампа...", "Reading source JSON…") }));
      let res = st.rawCache.get(node.guid);
      if (!res) {
        try {
          res = await api({ action: "raw_node", game, guid: node.guid });
          st.rawCache.set(node.guid, res);
        } catch (err) {
          body.replaceChildren(el("div", { class: "pane-meta", text: `${tr("Ошибка чтения JSON", "Could not read JSON")}: ${err.message}` }));
          return;
        }
      }
      if (st.tab !== "raw" || st.node?.guid !== node.guid) return;

      if (!res.available) {
        body.replaceChildren(
          el("div", { class: "insp-section" },
            el("div", { class: "insp-slot-title", text: tr("Исходный файл дампа недоступен", "Source dump unavailable") }),
            el("div", { class: "pane-meta", text: `${tr("Файл", "File")}: ${res.file || node.file || "—"} (${res.reason})` }),
            el("pre", { class: "raw-json", text: JSON.stringify(node, null, 2) })
          )
        );
        return;
      }

      const pretty = JSON.stringify(res.raw, null, 2);
      body.replaceChildren(
        el("div", { class: "insp-section-head" },
          el("span", { class: "pane-meta", text: res.file }),
          el("button", { type: "button", class: "guid-chip", text: tr("Копировать JSON", "Copy JSON"), onclick: () => copyText(pretty, tr("Сырой JSON", "Raw JSON")) })
        ),
        el("pre", { class: "raw-json", text: pretty })
      );
    }

    function renderBody() {
      if (!st.node) {
        body.replaceChildren(el("div", { class: "pane-meta", text: tr("Выберите любой узел на графе диалога.", "Select a node in the dialogue graph.") }));
        return;
      }
      if (st.tab === "node") renderNodeTab(st.node);
      else if (st.tab === "impact") renderImpactTab(st.node);
      else renderRawTab(st.node);
    }

    renderTabs();
    return {
      snapshot: () => st,
      setNode(node) {
        const changed = st.node?.guid !== node?.guid;
        st.node = node;
        if (changed) st.impactTargetGuid = null;
        renderBody();
      },
      openImpactFor(guid) {
        st.impactTargetGuid = guid;
        setTab("impact");
      },
      refresh() {
        renderBody();
      },
    };
  }

  /* ---------- Full-Screen RPG Reactivity Explorer View (25.3.3) ---------- */
  async function renderReactivityView(mainEl, opts) {
    const { game, api, onOpenDialog, onOpenImpact, setBreadcrumbs } = opts;
    const filters = opts.filters;

    setBreadcrumbs([
      { label: game, onClick: opts.onGoOverview },
      { label: tr("Реактивность RPG", "RPG reactivity") },
    ]);

    const wrap = el("div", { class: "react-page" });
    const head = el("section", {},
      el("h1", { class: "page-title", text: `${tr("Реактивность RPG", "RPG reactivity")} · ${game}` }),
      el("p", { class: "lead-desc", text: tr("Найдите проверки расы, класса, божества, мировоззрения, мифика, навыков, спутников и предметов. Выберите категорию или главу, чтобы уточнить результаты.", "Find dialogue checks for race, class, deity, alignment, mythic path, skills, companions or items. Choose a category or chapter to narrow the results.") })
    );
    const controls = el("div", { class: "react-controls" });
    const statsGrid = el("div", { class: "two-col" });
    const listSection = el("section", { class: "panel-card mt-12" });
    wrap.append(head, controls, statsGrid, listSection);
    mainEl.replaceChildren(wrap);

    const subtypeInput = el("input", {
      type: "search",
      class: "dlg-filter-input",
      placeholder: tr("Подтип, например PlayerIsAeon", "Subtype, e.g. PlayerIsAeon"),
    });
    const applyBtn = el("button", { type: "button", class: "btn-primary nav-compact", text: tr("Применить", "Apply") });
    const resetBtn = el("button", { type: "button", class: "btn-outline nav-compact", text: tr("Сбросить фильтры", "Clear filters") });
    subtypeInput.value = filters.input || "";
    subtypeInput.addEventListener("input", () => { filters.input = subtypeInput.value; });
    controls.append(subtypeInput, applyBtn, resetBtn);

    async function load(append = false) {
      if (!append) listSection.replaceChildren(el("div", { class: "pane-meta", text: tr("Загрузка индекса реактивности...", "Loading reactivity index…") }));
      let data;
      try {
        data = await api({
          action: "reactivity_overview",
          game,
          act: filters.act || undefined,
          category: filters.category || undefined,
          subtype: filters.subtype || undefined,
          limit: 50,
          cursor: append ? filters.cursor : undefined,
        });
      } catch (err) {
        listSection.replaceChildren(el("div", { class: "pane-meta", text: `${tr("Ошибка", "Error")}: ${err.message}` }));
        return;
      }

      if (!append) {
        filters.items = data.items || [];
      } else {
        filters.items.push(...(data.items || []));
      }
      filters.total = data.total || 0;
      filters.cursor = data.next_cursor || null;

      filters.page = data;
      paint(data);
    }

    function paint(data) {
      // Render category breakdown & act breakdown
      const maxCat = Math.max(1, ...(data.byCategoryScope || []).map((c) => c.count));
      const catCard = el("section", { class: "panel-card" },
        el("h3", { class: "sub-title mt-0", text: `${tr("По категориям", "By category")}${filters.act ? ` (${filters.act})` : tr(" (вся игра)", " (whole game)")}` }),
        el("div", { class: "bar-list" },
          (data.byCategoryScope || []).map((c) => {
            const pct = Math.max(2, Math.round((c.count / maxCat) * 100));
            return el("button", {
              type: "button",
              class: "bar-row" + (filters.category === c.category ? " active" : ""),
              onclick: () => {
                filters.category = filters.category === c.category ? "" : c.category;
                load(false);
              },
            },
              el("span", { class: "bar-label", text: CATEGORY_LABELS[c.category] || c.category }),
              el("span", { class: "bar-track" }, el("span", { class: "bar-fill", dataset: { pct: String(pct) } })),
              el("span", { class: "bar-val", text: String(c.count) })
            );
          })
        )
      );

      const actCard = el("section", { class: "panel-card" },
        el("h3", { class: "sub-title mt-0", text: tr("По актам и разделам", "Chapters and sections") }),
        el("div", { class: "touch-pills" },
          (data.byAct || []).map((a) =>
            el("button", {
              type: "button",
              class: "touch-pill" + (filters.act === a.act ? " active-pill" : ""),
              text: `${a.act}: ${a.count}`,
              onclick: () => {
                filters.act = filters.act === a.act ? "" : a.act;
                load(false);
              },
            })
          )
        )
      );
      statsGrid.replaceChildren(catCard, actCard);

      // Apply bar widths via SVG-free CSS classes? Keep strict CSP: use width step classes w-0..w-100 or SVG bars!
      // Replace CSS span bar with crisp inline SVG bar (SVG width attribute is 100% CSP-compliant!)
      for (const track of catCard.querySelectorAll(".bar-track")) {
        const fill = track.firstElementChild;
        const pct = Number(fill?.dataset.pct || 0);
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", "bar-svg");
        svg.setAttribute("viewBox", "0 0 100 8");
        svg.setAttribute("preserveAspectRatio", "none");
        const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
        rect.setAttribute("class", "bar-svg-fill");
        rect.setAttribute("x", "0");
        rect.setAttribute("y", "0");
        rect.setAttribute("width", String(pct));
        rect.setAttribute("height", "8");
        rect.setAttribute("rx", "3");
        svg.append(rect);
        track.replaceChildren(svg);
      }

      const moreBtn = filters.cursor
        ? el("button", { type: "button", class: "btn-outline mt-12", text: tr("Показать ещё", "Show more"), onclick: () => load(true) })
        : null;

      listSection.replaceChildren(...[
        el("div", { class: "insp-section-head" },
          el("h3", { class: "sub-title mt-0", text: `${tr("Узлы реактивности", "Reactive nodes")} (${filters.items.length} ${tr("из", "of")} ${filters.total})` }),
          el("span", { class: "pane-meta", text: [filters.act, filters.category && (CATEGORY_LABELS[filters.category] || filters.category), filters.subtype].filter(Boolean).join(" · ") || tr("Все категории", "All categories") })
        ),
        el("div", { class: "link-list" },
          filters.items.length
            ? filters.items.map((it) =>
                el("button", {
                  type: "button",
                  class: "link-row",
                  onclick: () => {
                    if (it.dialog_guid) onOpenDialog(it.dialog_guid, it.owner_guid);
                    else onOpenImpact(it.owner_guid, it.owner_name);
                  },
                },
                  el("span", {},
                    el("span", { class: "title", text: `${it.owner_name} · ${it.subtype}${it.dc ? ` (DC ${it.dc})` : ""}` }),
                    el("span", { class: "sub", text: `${it.act_tag || "other"} · ${it.owner_kind.replace("Blueprint", "")}${it.target_name ? ` · ${it.target_name}` : ""}` })
                  ),
                  el("span", { class: "badge flag", text: CATEGORY_LABELS[it.category] || it.category })
                )
              )
            : el("p", { class: "pane-meta", text: tr("Совпадений не найдено.", "No matches.") })
        ),
        moreBtn,
      ].filter(Boolean));
    }

    applyBtn.addEventListener("click", () => { filters.subtype = subtypeInput.value.trim(); load(false); });
    subtypeInput.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { filters.subtype = subtypeInput.value.trim(); load(false); } });
    resetBtn.addEventListener("click", () => {
      filters.act = "";
      filters.category = "";
      filters.subtype = "";
      filters.input = subtypeInput.value = "";
      load(false);
    });

    if (filters.page) paint(filters.page);
    else await load(false);
  }

  window.StoryAtlasInspector = { createInspector, renderReactivityView, CATEGORY_LABELS, HOOK_LABELS, RISK_LABELS };
})();
