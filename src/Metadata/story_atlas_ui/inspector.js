/* Pathfinder Story Atlas — Right Inspector Panel, Impact Drill-Down, Mod Hooks & RPG Reactivity View (25.3.3)
 * Zero external CDN dependencies, strict CSP compliant (no inline style attributes). */
(() => {
  "use strict";

  const CATEGORY_LABELS = {
    mythic: "Мифик",
    alignment: "Мировоззрение",
    skill: "Навык / DC",
    class: "Класс",
    race: "Раса",
    fact_deity_bg: "Божество / факт",
    companion: "Спутник",
    item: "Предмет",
    kingdom: "Королевство / поход",
    gender: "Пол",
  };

  const HOOK_LABELS = {
    answers_list: "Список ответов (AnswersList)",
    cue_sequence: "Вставка спутников (CueSequence)",
    cue_selection: "Ветвление реплик (CueSelection)",
    etude_trigger: "Триггер этюда (Etude)",
  };

  const RISK_LABELS = {
    low: "Низкий риск",
    medium: "Средний риск",
    high: "Высокий риск",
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
        if (!refs.has(ast.target)) refs.set(ast.target, { guid: ast.target, name: info.name, kind: info.kind, source: "Условие" });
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
          if (!refs.has(item.target)) refs.set(item.target, { guid: item.target, name: info.name, kind: info.kind, source: "Действие" });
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

  function buildHookSnippet(game, dialog, node, hook) {
    return [
      `### Точка врезки для мода (${game})`,
      `- **Диалог:** \`${dialog.name}\` (\`${dialog.guid}\`)`,
      `- **Узел:** \`${node.name}\` (\`${node.guid}\`, \`${node.kind}\`)`,
      `- **Файл:** \`${node.file || dialog.file || ""}\``,
      `- **Тип врезки:** \`${hook.hookKind}\` (${HOOK_LABELS[hook.hookKind] || hook.hookKind})`,
      `- **Оценка риска:** \`${hook.risk}\` (${hook.notes || ""})`,
      `- **Метрики:** элементов=${hook.existingCount}, входящих=${hook.incomingRefs}, зависимых проверок=${hook.dependentChecks}${hook.showOnce ? ", ShowOnce=true" : ""}`,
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

    const st = {
      tab: "node", // "node" | "impact" | "raw"
      node: null,
      impactTargetGuid: null,
      impactCache: new Map(),
      rawCache: new Map(),
    };

    const panel = el("aside", { class: "dg-inspector", "aria-label": "Инспектор узла" });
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
          ["node", "Узел и условия"],
          ["impact", "Последствия"],
          ["raw", "Сырой JSON"],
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
                title: `${targetLabel} (${ast.target}) — клик для просмотра влияния / перехода`,
                onclick: () => onRefClick(ast.target),
              })
            : null,
          paramStr ? el("span", { class: "ast-params", text: `(${paramStr})` }) : null,
          ev?.reason ? el("div", { class: "eval-reason", text: ev.reason }) : null,
          !ev && isUnk ? el("span", { class: "ast-unk-pill", title: "Не вычисляется по одному .zks (кодовое / runtime-only условие)", text: "? unknown" }) : null
        );
      }
      return null;
    }

    /* ----- Recursive Action AST Renderer (Preserving Conditional IfTrue / IfFalse) ----- */
    function renderActionList(list) {
      if (!list || !list.length) return el("div", { class: "pane-meta", text: "(пусто)" });
      return el("div", { class: "act-tree-list" },
        list.map((item) => {
          if (item.node === "conditional") {
            return el("div", { class: "act-cond-box" },
              el("div", { class: "act-cond-head" },
                el("span", { class: "ast-op-pill op-if", text: "IF" }),
                el("span", { class: "pane-meta", text: "Условное действие (Conditional)" })
              ),
              item.cond ? el("div", { class: "act-cond-pred" }, renderCondAst(item.cond)) : null,
              item.if_true?.length
                ? el("div", { class: "act-branch branch-true" },
                    el("div", { class: "act-branch-label", text: "THEN (если истинно):" }),
                    renderActionList(item.if_true)
                  )
                : null,
              item.if_false?.length
                ? el("div", { class: "act-branch branch-false" },
                    el("div", { class: "act-branch-label", text: "ELSE (если ложно):" }),
                    renderActionList(item.if_false)
                  )
                : null
            );
          }
          if (item.node === "random") {
            return el("div", { class: "act-cond-box" },
              el("div", { class: "act-cond-head" },
                el("span", { class: "ast-op-pill op-rand", text: "RANDOM" }),
                el("span", { class: "pane-meta", text: "Случайная ветка" })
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
                  title: `${targetLabel} (${item.target}) — посмотреть влияние`,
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
              ru ? el("p", { class: "insp-text-ru", text: ru }) : null,
              en && en !== ru ? el("p", { class: "insp-text-en", text: en }) : null
            )
          );
        }
      }

      const hookCard = hook
        ? el("section", { class: `insp-hook-card risk-${hook.risk}` },
            el("div", { class: "insp-section-head" },
              el("strong", { text: "Точка врезки для мода" }),
              el("span", { class: `badge risk-badge-${hook.risk}`, text: RISK_LABELS[hook.risk] || hook.risk })
            ),
            el("div", { class: "pane-meta", text: `${HOOK_LABELS[hook.hookKind] || hook.hookKind} · ${hook.notes}` }),
            el("button", {
              type: "button",
              class: "btn-primary nav-compact mt-8",
              text: "Копировать ТЗ для агента",
              onclick: () => copyText(buildHookSnippet(game, data.dialog, node, hook), "ТЗ точки врезки"),
            })
          )
        : null;

      const reactCard = reactItems.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: `RPG-реактивность (${reactItems.length})` }),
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
          ...(activeEval.unselectableBy || []).map((r) => `✕ (выбор) ${r}`),
          ...(activeEval.unknownReasons || []).map((r) => `? ${r}`),
        ];
        saveCard = el("section", { class: `insp-save-card sv-${activeEval.status}` },
          el("div", { class: "insp-section-head" },
            el("strong", { text: saveA && saveB ? "Сравнение сохранений (A → B)" : "Состояние на сохранении .zks" }),
            el("span", { class: `badge sv-badge-${activeEval.status}`, text: labels[activeEval.status] || activeEval.status })
          ),
          saveCmp.diffLabel ? el("div", { class: `badge sv-diff-badge diff-${saveCmp.diff}`, text: `Изменение: ${saveCmp.diffLabel}` }) : null,
          saveA && saveB && saveCmp.a && saveCmp.b
            ? el("div", { class: "pane-meta", text: `A (${saveA.label}): ${labels[saveCmp.a.status]} ${saveCmp.a.seen ? "· было в истории" : ""} → B (${saveB.label}): ${labels[saveCmp.b.status]} ${saveCmp.b.seen ? "· было в истории" : ""}` })
            : el("div", { class: "pane-meta", text: `В истории сохранения: ${activeEval.seen ? "да (выбиралось/показывалось)" : "не зафиксировано"}` }),
          reasons.length
            ? el("div", { class: "insp-save-reasons" }, reasons.map((r) => el("div", { class: "formula-line", text: r })))
            : null
        );
      }

      const condSection = el("section", { class: "insp-section" },
        el("h4", { class: "insp-h4", text: `Условия (${(node.conditions || []).length})` }),
        node.conditions?.length
          ? node.conditions.map((c) => {
              const cev = activeEval?.condEvals?.get(c) || null;
              return el("div", { class: "insp-slot-block" },
                el("div", { class: "insp-slot-title", text: c.slot }),
                c.ast ? renderCondAst(c.ast, cev?.atomResults || null) : el("div", { class: "formula-line", text: c.formula })
              );
            })
          : el("div", { class: "pane-meta", text: "Условий нет — узел доступен безусловно." })
      );

      const entriesSection = data.entries?.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: `Кто запускает диалог (${data.entries.length})` }),
            el("div", { class: "insp-entry-list" },
              data.entries.map((e) =>
                el("div", { class: "insp-entry-item" },
                  el("span", { class: "badge" + (e.conditional ? " warn" : " dialog"), text: e.kind }),
                  el("span", { text: e.sourceName }),
                  e.conditional ? el("span", { class: "pane-meta", text: "(условно)" }) : null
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
            node.mythicReq ? el("span", { class: "badge flag", text: `Mythic: ${node.mythicReq}` }) : null,
            node.statType ? el("span", { class: "badge epilogue", text: `${node.statType} DC ${node.dc ?? 0}` }) : null
          ),
          el("h3", { class: "insp-node-name", text: node.name }),
          el("div", { class: "insp-copy-row" },
            el("button", { type: "button", class: "guid-chip", text: node.guid.slice(0, 12) + "…", title: node.guid, onclick: () => copyText(node.guid, "GUID узла") }),
            el("button", { type: "button", class: "guid-chip", text: "Имя", onclick: () => copyText(node.name, "Имя узла") }),
            node.file ? el("button", { type: "button", class: "guid-chip", text: "Путь", title: node.file, onclick: () => copyText(node.file, "Путь файла") }) : null,
            collapseInfo?.hasKids && node.id !== data.rootId
              ? el("button", {
                  type: "button",
                  class: "btn-outline nav-compact",
                  text: collapseInfo.collapsed ? `Развернуть (+${collapseInfo.hidden})` : "Свернуть",
                  onclick: () => onToggleCollapse(node.id),
                })
              : null,
            collapseInfo?.hasKids && node.id !== data.rootId && onFocusSubtree
              ? el("button", { type: "button", class: "btn-outline nav-compact", text: "Фокус", onclick: () => onFocusSubtree(node.guid) })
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
        el("h4", { class: "insp-h4", text: `Действия узла (${(node.actions || []).length})` }),
        node.actions?.length
          ? node.actions.map((a) =>
              el("div", { class: "insp-slot-block" },
                el("div", { class: "insp-slot-title", text: a.slot }),
                a.ast ? renderActionList(a.ast) : el("div", { class: "formula-line", text: a.summary })
              )
            )
          : el("div", { class: "pane-meta", text: "У этого узла нет действий." })
      );

      const refChips = stateRefs.length
        ? el("section", { class: "insp-section" },
            el("h4", { class: "insp-h4", text: "Состояния в узле (клик → кто реагирует)" }),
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
        impactHost.append(el("div", { class: "pane-meta", text: "Кликните по любому флагу, этюду или квесту в условиях/действиях, чтобы увидеть все реакции в игре." }));
        return;
      }

      impactHost.append(el("div", { class: "pane-meta", text: "Загрузка карты последствий (Impact)..." }));
      let imp = st.impactCache.get(targetGuid);
      if (!imp) {
        try {
          imp = await api({ action: "impact", game, guid: targetGuid, limit: 40 });
          st.impactCache.set(targetGuid, imp);
        } catch (err) {
          impactHost.replaceChildren(el("div", { class: "pane-meta", text: `Ошибка загрузки Impact: ${err.message}` }));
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
              el("span", { class: "insp-impact-main", text: `${it.op_type}${it.negated ? " (NOT)" : ""}${it.conditional ? " (усл.)" : ""}` }),
              el("span", { class: "insp-impact-sub", text: `${it.actor_name} · ${it.act_tag || "other"}` }),
              el("span", { class: `badge ${badgeCls}`, text: it.dialog_guid ? "Диалог →" : it.actor_kind.replace("Blueprint", "") })
            )
          )
        );
      };

      const conflictsBlock = imp.conflicting_etudes?.length
        ? el("div", { class: "insp-impact-group" },
            el("div", { class: "insp-slot-title", text: `Конфликты m_ConflictingGroups (${imp.conflicting_etudes.length})` }),
            imp.conflicting_etudes.slice(0, 12).map((c) =>
              el("button", {
                type: "button",
                class: "insp-impact-row",
                onclick: () => { st.impactTargetGuid = c.etude_guid; renderImpactTab(node); },
              },
                el("span", { class: "insp-impact-main", text: c.etude_name }),
                el("span", { class: "insp-impact-sub", text: `Группа: ${c.group_name}` }),
                el("span", { class: "badge warn", text: "Конфликт" })
              )
            )
          )
        : null;

      impactHost.replaceChildren(...[
        el("div", { class: "insp-section-head" },
          el("strong", { text: `Impact: ${t.name}` }),
          onOpenImpactPage
            ? el("button", { type: "button", class: "guid-chip", text: "На весь экран →", onclick: () => onOpenImpactPage(t.guid, t.name) })
            : null
        ),
        el("div", { class: "insp-badges" },
          el("span", { class: "badge etude", text: t.kind.replace("Blueprint", "") }),
          el("span", { class: "badge", text: `Писателей: ${imp.counts.writers}` }),
          el("span", { class: "badge", text: `Читателей: ${imp.counts.readers}` }),
          imp.counts.conflicting_etudes ? el("span", { class: "badge warn", text: `Конфликтов: ${imp.counts.conflicting_etudes}` }) : null,
          imp.counts.epilogues ? el("span", { class: "badge epilogue", text: `Эпилогов: ${imp.counts.epilogues}` }) : null
        ),
        makeMiniList("Кто изменяет (Writers)", imp.writers, "dialog"),
        makeMiniList("Кто проверяет (Readers)", imp.readers, "etude"),
        conflictsBlock,
        makeMiniList("Влияние на эпилоги", imp.epilogues, "epilogue"),
      ].filter(Boolean));
    }

    /* ----- Tab 3: Raw Dump JSON ----- */
    async function renderRawTab(node) {
      body.replaceChildren(el("div", { class: "pane-meta", text: "Чтение исходного JSON дампа..." }));
      let res = st.rawCache.get(node.guid);
      if (!res) {
        try {
          res = await api({ action: "raw_node", game, guid: node.guid });
          st.rawCache.set(node.guid, res);
        } catch (err) {
          body.replaceChildren(el("div", { class: "pane-meta", text: `Ошибка чтения JSON: ${err.message}` }));
          return;
        }
      }
      if (st.tab !== "raw" || st.node?.guid !== node.guid) return;

      if (!res.available) {
        body.replaceChildren(
          el("div", { class: "insp-section" },
            el("div", { class: "insp-slot-title", text: "Исходный файл дампа недоступен" }),
            el("div", { class: "pane-meta", text: `Файл: ${res.file || node.file || "—"} (${res.reason})` }),
            el("pre", { class: "raw-json", text: JSON.stringify(node, null, 2) })
          )
        );
        return;
      }

      const pretty = JSON.stringify(res.raw, null, 2);
      body.replaceChildren(
        el("div", { class: "insp-section-head" },
          el("span", { class: "pane-meta", text: res.file }),
          el("button", { type: "button", class: "guid-chip", text: "Копировать JSON", onclick: () => copyText(pretty, "Сырой JSON") })
        ),
        el("pre", { class: "raw-json", text: pretty })
      );
    }

    function renderBody() {
      if (!st.node) {
        body.replaceChildren(el("div", { class: "pane-meta", text: "Выберите любой узел на графе диалога." }));
        return;
      }
      if (st.tab === "node") renderNodeTab(st.node);
      else if (st.tab === "impact") renderImpactTab(st.node);
      else renderRawTab(st.node);
    }

    renderTabs();
    return {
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
    const filters = { act: "", category: "", subtype: "", items: [], cursor: null, total: 0 };

    setBreadcrumbs([
      { label: game, onClick: opts.onGoOverview },
      { label: "Реактивность RPG" },
    ]);

    const wrap = el("div", { class: "react-page" });
    const head = el("section", {},
      el("h1", { class: "page-title", text: `Реактивность RPG · ${game}` }),
      el("p", { class: "lead-desc", text: "Распределение механических проверок отыгрыша (раса, класс, божество, мировоззрение, мифик, навык/DC, спутник, предмет) по актам и диалогам. Показывает, где в игре отыгрыш есть, а где его не хватает." })
    );
    const controls = el("div", { class: "react-controls" });
    const statsGrid = el("div", { class: "two-col" });
    const listSection = el("section", { class: "panel-card mt-12" });
    wrap.append(head, controls, statsGrid, listSection);
    mainEl.replaceChildren(wrap);

    const subtypeInput = el("input", {
      type: "search",
      class: "dlg-filter-input",
      placeholder: "Фильтр подтипа (например PlayerIsAeon, SkillPersuasion, Good)...",
    });
    const applyBtn = el("button", { type: "button", class: "btn-primary nav-compact", text: "Применить" });
    const resetBtn = el("button", { type: "button", class: "btn-outline nav-compact", text: "Сбросить фильтры" });
    controls.append(subtypeInput, applyBtn, resetBtn);

    async function load(append = false) {
      if (!append) listSection.replaceChildren(el("div", { class: "pane-meta", text: "Загрузка индекса реактивности..." }));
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
        listSection.replaceChildren(el("div", { class: "pane-meta", text: `Ошибка: ${err.message}` }));
        return;
      }

      if (!append) {
        filters.items = data.items || [];
      } else {
        filters.items.push(...(data.items || []));
      }
      filters.total = data.total || 0;
      filters.cursor = data.next_cursor || null;

      // Render category breakdown & act breakdown
      const maxCat = Math.max(1, ...(data.byCategoryScope || []).map((c) => c.count));
      const catCard = el("section", { class: "panel-card" },
        el("h3", { class: "sub-title mt-0", text: `По категориям${filters.act ? ` (${filters.act})` : " (вся игра)"}` }),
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
        el("h3", { class: "sub-title mt-0", text: "По актам и разделам" }),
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
        ? el("button", { type: "button", class: "btn-outline mt-12", text: "Показать ещё", onclick: () => load(true) })
        : null;

      listSection.replaceChildren(...[
        el("div", { class: "insp-section-head" },
          el("h3", { class: "sub-title mt-0", text: `Узлы реактивности (${filters.items.length} из ${filters.total})` }),
          el("span", { class: "pane-meta", text: [filters.act, filters.category && (CATEGORY_LABELS[filters.category] || filters.category), filters.subtype].filter(Boolean).join(" · ") || "Все категории" })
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
            : el("p", { class: "pane-meta", text: "Совпадений не найдено." })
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
      subtypeInput.value = "";
      load(false);
    });

    await load(false);
  }

  window.StoryAtlasInspector = { createInspector, renderReactivityView, CATEGORY_LABELS, HOOK_LABELS, RISK_LABELS };
})();
