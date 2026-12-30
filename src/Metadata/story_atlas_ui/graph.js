/* Pathfinder Story Atlas — Interactive Dialog Branch Graph & Linear Script Engine (25.3.2)
 * Zero external CDN dependencies, strict CSP compliant (no inline style attributes). */
(() => {
  "use strict";

  const { tr } = window.AtlasLanguage;

  const SVG_NS = "http://www.w3.org/2000/svg";

  const DENSITY = {
    compact: { w: 236, hubW: 196, checkW: 204, colGap: 78, gapY: 16, lineChars: 31, maxLines: 2, lineH: 14, pad: 9 },
    normal:  { w: 274, hubW: 214, checkW: 224, colGap: 92, gapY: 22, lineChars: 36, maxLines: 3, lineH: 15.5, pad: 11 },
    large:   { w: 320, hubW: 236, checkW: 250, colGap: 108, gapY: 26, lineChars: 42, maxLines: 4, lineH: 17, pad: 13 },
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

  function svgEl(tag, attrs = {}, ...children) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "text") node.textContent = v;
      else node.setAttribute(k, String(v));
    }
    for (const ch of children.flat()) {
      if (ch) node.append(ch);
    }
    return node;
  }

  function wrapLines(text, maxChars, maxLines) {
    if (!text) return [];
    const clean = text.replace(/\s+/g, " ").trim();
    if (!clean) return [];
    const words = clean.split(" ");
    const lines = [];
    let cur = "";
    for (const word of words) {
      if (!cur) {
        cur = word.length > maxChars ? word.slice(0, maxChars - 1) + "…" : word;
      } else if (cur.length + 1 + word.length <= maxChars) {
        cur += " " + word;
      } else {
        lines.push(cur);
        if (lines.length >= maxLines) {
          const last = lines[lines.length - 1];
          if (!last.endsWith("…")) {
            lines[lines.length - 1] = last.slice(0, Math.max(1, maxChars - 1)) + "…";
          }
          return lines;
        }
        cur = word.length > maxChars ? word.slice(0, maxChars - 1) + "…" : word;
      }
    }
    if (cur && lines.length < maxLines) lines.push(cur);
    return lines;
  }

  function truncate(s, max) {
    if (!s) return "";
    return s.length > max ? s.slice(0, max - 1) + "…" : s;
  }

  /* ---------- Graph Topology & Cycle Detection ---------- */
  function buildTopology(data) {
    const nodeById = new Map();
    const nodeByGuid = new Map();
    for (const n of data.nodes) {
      nodeById.set(n.id, n);
      nodeByGuid.set(n.guid, n);
    }

    const outEdges = new Map();
    const inEdges = new Map();
    for (const n of data.nodes) {
      outEdges.set(n.id, []);
      inEdges.set(n.id, []);
    }
    const edges = data.edges.map((e, idx) => ({ ...e, idx, isBackEdge: false }));
    for (const e of edges) {
      if (!nodeById.has(e.from) || !nodeById.has(e.to)) continue;
      outEdges.get(e.from).push(e);
      inEdges.get(e.to).push(e);
    }
    for (const list of outEdges.values()) {
      list.sort((a, b) => (a.order ?? 0) - (b.order ?? 0) || a.idx - b.idx);
    }

    // Classify back-edges via deterministic DFS from rootId
    const color = new Map(); // 0=unvisited, 1=visiting, 2=done
    function dfs(u) {
      color.set(u, 1);
      for (const e of outEdges.get(u) || []) {
        const st = color.get(e.to) || 0;
        if (st === 1) {
          e.isBackEdge = true;
        } else if (st === 0) {
          dfs(e.to);
        }
      }
      color.set(u, 2);
    }
    if (nodeById.has(data.rootId)) dfs(data.rootId);
    for (const n of data.nodes) {
      if (!color.get(n.id)) dfs(n.id);
    }

    // Precompute forward-only adjacency & shortest parent path from root
    const fwdOut = new Map();
    const fwdIn = new Map();
    for (const n of data.nodes) {
      fwdOut.set(n.id, []);
      fwdIn.set(n.id, []);
    }
    for (const e of edges) {
      if (e.isBackEdge || !nodeById.has(e.from) || !nodeById.has(e.to)) continue;
      fwdOut.get(e.from).push(e);
      fwdIn.get(e.to).push(e);
    }

    const parentMap = new Map();
    const bfsDepth = new Map([[data.rootId, 0]]);
    const q = [data.rootId];
    while (q.length) {
      const u = q.shift();
      for (const e of fwdOut.get(u) || []) {
        if (!bfsDepth.has(e.to)) {
          bfsDepth.set(e.to, bfsDepth.get(u) + 1);
          parentMap.set(e.to, u);
          q.push(e.to);
        }
      }
    }

    return { nodeById, nodeByGuid, edges, outEdges, inEdges, fwdOut, fwdIn, parentMap, bfsDepth };
  }

  /* ---------- Visibility with Collapsible Subtrees ---------- */
  function computeVisibility(rootId, topo, collapsed) {
    const visible = new Set();
    const q = [rootId];
    visible.add(rootId);
    while (q.length) {
      const u = q.shift();
      if (collapsed.has(u)) continue;
      for (const e of topo.fwdOut.get(u) || []) {
        if (!visible.has(e.to)) {
          visible.add(e.to);
          q.push(e.to);
        }
      }
    }

    // For each collapsed visible node, count descendants not reachable via other open branches
    const hiddenCounts = new Map();
    for (const u of visible) {
      if (!collapsed.has(u)) continue;
      const seenSub = new Set();
      const sq = [u];
      while (sq.length) {
        const cur = sq.shift();
        for (const e of topo.fwdOut.get(cur) || []) {
          if (!visible.has(e.to) && !seenSub.has(e.to)) {
            seenSub.add(e.to);
            sq.push(e.to);
          }
        }
      }
      if (seenSub.size > 0) hiddenCounts.set(u, seenSub.size);
    }

    return { visible, hiddenCounts };
  }

  /* ---------- Node Card Geometry & Badges ---------- */
  function getNodeBadges(node) {
    const badges = [];
    if (node.kind === "Dialog") badges.push({ text: node.dialogType || "Common", cls: "nb-quest" });
    if (node.showOnce) badges.push({ text: node.showOnceCurrentDialog ? "Once/Dlg" : "ShowOnce", cls: "nb-muted" });
    if (node.alignmentReq) badges.push({ text: node.alignmentReq, cls: "nb-warn" });
    if (node.mythicReq) badges.push({ text: `${tr("Мифический путь", "Mythic path")}: ${node.mythicReq}`, cls: "nb-flag" });
    if (node.alignmentShift) badges.push({ text: `${node.alignmentShift.direction} +${node.alignmentShift.value}`, cls: "nb-warn" });
    if (node.showCheck) badges.push({ text: `${node.showCheck.type} DC ${node.showCheck.dc ?? 0}`, cls: "nb-epilogue" });
    if (node.statType) badges.push({ text: `${node.statType} DC ${node.dc ?? 0}${node.hidden ? tr(" (скр.)", " (hidden)") : ""}`, cls: "nb-epilogue" });
    if (node.conditions?.length) {
      const hasUnk = node.conditions.some((c) => c.unknown);
      badges.push({ text: hasUnk ? `${tr("Условия", "Conditions")} (${node.conditions.length}) ?` : `${tr("Условия", "Conditions")} (${node.conditions.length})`, cls: "nb-etude" });
    }
    if (node.actions?.length) {
      const slots = [...new Set(node.actions.map((a) => a.slot))].slice(0, 2).join("/");
      badges.push({ text: slots, cls: "nb-dialog" });
    }
    return badges;
  }

  function measureNode(node, spec, getText, outCount) {
    let w = spec.w;
    if (node.kind === "AnswersList" || node.kind === "SequenceExit" || node.kind === "CueSequence") w = spec.hubW;
    else if (node.kind === "Check") w = spec.checkW;

    const rawText = getText(node);
    const lines = rawText ? wrapLines(rawText, Math.max(20, Math.round((w / spec.w) * spec.lineChars)), spec.maxLines) : [];
    const badges = getNodeBadges(node);
    if (node.kind === "AnswersList" && outCount > 0) {
      badges.unshift({ text: `${tr("Ответов", "Answers")}: ${outCount}`, cls: "nb-flag" });
    }

    // Header (alias + name/speaker) + optional body lines + optional badges row
    let h = spec.pad + 20;
    if (node.speaker && (node.kind === "Cue" || node.kind === "BookPage")) h += 15;
    if (lines.length) h += 6 + lines.length * spec.lineH;
    if (badges.length) h += 24;
    h += spec.pad;
    h = Math.max(46, Math.round(h));

    return { w, h, lines, badges };
  }

  /* ---------- Guaranteed Non-Overlapping Layered DAG Layout ---------- */
  function computeLayout(rootId, topo, visible, spec, getText) {
    const visNodes = [...visible].map((id) => topo.nodeById.get(id)).filter(Boolean);
    const visEdges = topo.edges.filter((e) => visible.has(e.from) && visible.has(e.to));
    const fwdEdges = visEdges.filter((e) => !e.isBackEdge);

    // 1. Assign ranks (layers) via longest-path on DAG using Kahn topological order
    const inDeg = new Map();
    const adj = new Map();
    for (const n of visNodes) {
      inDeg.set(n.id, 0);
      adj.set(n.id, []);
    }
    for (const e of fwdEdges) {
      adj.get(e.from).push(e);
      inDeg.set(e.to, (inDeg.get(e.to) || 0) + 1);
    }

    const rank = new Map();
    const queue = [];
    for (const n of visNodes) {
      if ((inDeg.get(n.id) || 0) === 0) {
        rank.set(n.id, n.id === rootId ? 0 : (topo.bfsDepth.get(n.id) || 0));
        queue.push(n.id);
      }
    }
    const topoOrder = [];
    while (queue.length) {
      const u = queue.shift();
      topoOrder.push(u);
      const ru = rank.get(u) || 0;
      for (const e of adj.get(u) || []) {
        const nextR = Math.max(rank.get(e.to) || 0, ru + 1);
        rank.set(e.to, nextR);
        const nd = (inDeg.get(e.to) || 1) - 1;
        inDeg.set(e.to, nd);
        if (nd === 0) queue.push(e.to);
      }
    }
    // Fallback for any node not reached by Kahn (defensive against rare secondary cycles)
    for (const n of visNodes) {
      if (!rank.has(n.id)) rank.set(n.id, topo.bfsDepth.get(n.id) || 0);
    }

    // 2. Group into layers
    const layersMap = new Map();
    for (const n of visNodes) {
      const r = rank.get(n.id) || 0;
      if (!layersMap.has(r)) layersMap.set(r, []);
      layersMap.get(r).push(n.id);
    }
    const rankKeys = [...layersMap.keys()].sort((a, b) => a - b);
    const layers = rankKeys.map((k) => layersMap.get(k));

    // Measure every visible node
    const metrics = new Map();
    for (const n of visNodes) {
      metrics.set(n.id, measureNode(n, spec, getText, (topo.outEdges.get(n.id) || []).length));
    }

    // 3. Initial ordering within each layer using parent order + edge.order_idx, then 2 barycenter passes
    const orderPos = new Map();
    const updateOrderPos = () => {
      layers.forEach((layer) => layer.forEach((id, idx) => orderPos.set(id, idx)));
    };
    updateOrderPos();

    const primaryOrderHint = new Map();
    for (const e of fwdEdges) {
      if (!primaryOrderHint.has(e.to)) primaryOrderHint.set(e.to, e.order ?? 0);
    }

    // Forward pass (left -> right) and backward pass (right -> left)
    for (let pass = 0; pass < 3; pass++) {
      for (let li = 1; li < layers.length; li++) {
        const layer = layers[li];
        const scores = new Map();
        for (const id of layer) {
          const parents = (topo.fwdIn.get(id) || []).filter((e) => visible.has(e.from));
          if (parents.length) {
            const avg = parents.reduce((s, e) => s + (orderPos.get(e.from) ?? 0) + (e.order ?? 0) * 0.01, 0) / parents.length;
            scores.set(id, avg);
          } else {
            scores.set(id, orderPos.get(id) ?? 0);
          }
        }
        layer.sort((a, b) => (scores.get(a) - scores.get(b)) || ((primaryOrderHint.get(a) ?? 0) - (primaryOrderHint.get(b) ?? 0)));
        layer.forEach((id, idx) => orderPos.set(id, idx));
      }
      for (let li = layers.length - 2; li >= 0; li--) {
        const layer = layers[li];
        const scores = new Map();
        for (const id of layer) {
          const kids = (topo.fwdOut.get(id) || []).filter((e) => visible.has(e.to));
          if (kids.length) {
            const avg = kids.reduce((s, e) => s + (orderPos.get(e.to) ?? 0), 0) / kids.length;
            scores.set(id, avg);
          } else {
            scores.set(id, orderPos.get(id) ?? 0);
          }
        }
        layer.sort((a, b) => scores.get(a) - scores.get(b));
        layer.forEach((id, idx) => orderPos.set(id, idx));
      }
    }

    // 4. Compute exact X and Y coordinates with strict non-overlap constraint
    const padX = 42;
    const padY = 56; // leave headroom for back-edge loop channels
    const pos = new Map();
    let curX = padX;
    let maxY = padY + 120;

    // First pass: place each layer compactly and align gently toward parent centroid
    for (let li = 0; li < layers.length; li++) {
      const layer = layers[li];
      const maxW = Math.max(...layer.map((id) => metrics.get(id).w));
      let curY = padY;
      for (const id of layer) {
        const m = metrics.get(id);
        let desiredY = curY;
        const parents = (topo.fwdIn.get(id) || []).filter((e) => pos.has(e.from));
        if (parents.length) {
          const avgCy = parents.reduce((s, e) => s + pos.get(e.from).cy, 0) / parents.length;
          desiredY = Math.max(curY, Math.round(avgCy - m.h / 2));
        }
        pos.set(id, { x: curX, y: desiredY, w: m.w, h: m.h, cx: curX + m.w / 2, cy: desiredY + m.h / 2, layer: li });
        curY = desiredY + m.h + spec.gapY;
      }
      if (curY > maxY) maxY = curY;
      curX += maxW + spec.colGap;
    }

    // Second pass: vertically center single-parent hubs relative to their children if no collision occurs
    for (let li = layers.length - 2; li >= 0; li--) {
      const layer = layers[li];
      for (let i = 0; i < layer.length; i++) {
        const id = layer[i];
        const p = pos.get(id);
        const kids = (topo.fwdOut.get(id) || []).filter((e) => pos.has(e.to));
        if (!kids.length) continue;
        const minK = Math.min(...kids.map((e) => pos.get(e.to).y));
        const maxK = Math.max(...kids.map((e) => pos.get(e.to).y + pos.get(e.to).h));
        let targetY = Math.round((minK + maxK) / 2 - p.h / 2);
        const lowerBound = i > 0 ? pos.get(layer[i - 1]).y + pos.get(layer[i - 1]).h + spec.gapY : padY;
        const upperBound = i < layer.length - 1 ? pos.get(layer[i + 1]).y - p.h - spec.gapY : Infinity;
        targetY = Math.max(lowerBound, Math.min(upperBound, targetY));
        if (Number.isFinite(targetY) && targetY >= lowerBound) {
          p.y = targetY;
          p.cy = targetY + p.h / 2;
        }
      }
    }

    // Final non-overlap invariant pass (guarantees zero overlaps mathematically)
    for (const layer of layers) {
      let minAllowed = padY;
      for (const id of layer) {
        const p = pos.get(id);
        if (p.y < minAllowed) {
          p.y = minAllowed;
          p.cy = p.y + p.h / 2;
        }
        minAllowed = p.y + p.h + spec.gapY;
        if (minAllowed > maxY) maxY = minAllowed;
      }
    }

    const totalW = Math.max(600, curX + padX);
    const totalH = Math.max(360, maxY + 64);

    return { pos, metrics, visNodes, visEdges, totalW, totalH, layers };
  }

  /* ---------- Path-to-Root Highlighting ---------- */
  function computeRootPaths(rootId, targetId, topo, visible) {
    // All nodes & edges that lie on any forward path from rootId to targetId
    const canReachTarget = new Set([targetId]);
    const revQ = [targetId];
    while (revQ.length) {
      const cur = revQ.shift();
      for (const e of topo.fwdIn.get(cur) || []) {
        if (visible.has(e.from) && !canReachTarget.has(e.from)) {
          canReachTarget.add(e.from);
          revQ.push(e.from);
        }
      }
    }
    const litNodes = new Set();
    const litEdges = new Set();
    if (canReachTarget.has(rootId)) {
      const fwdQ = [rootId];
      litNodes.add(rootId);
      while (fwdQ.length) {
        const cur = fwdQ.shift();
        for (const e of topo.fwdOut.get(cur) || []) {
          if (visible.has(e.to) && canReachTarget.has(e.to)) {
            litEdges.add(e.idx);
            if (!litNodes.has(e.to)) {
              litNodes.add(e.to);
              fwdQ.push(e.to);
            }
          }
        }
      }
    }
    litNodes.add(targetId);
    // Also highlight direct outgoing edges of the selected node (including back-edges!)
    for (const e of topo.outEdges.get(targetId) || []) {
      if (visible.has(e.to)) {
        litEdges.add(e.idx);
        litNodes.add(e.to);
      }
    }
    return { litNodes, litEdges };
  }

  /* ---------- Edge Label Formatting ---------- */
  function formatEdgeBadge(edge, outList) {
    if (edge.kind === "success") return { text: tr("✓ Успех", "✓ Success"), cls: "el-success" };
    if (edge.kind === "fail") return { text: tr("✕ Провал", "✕ Failure"), cls: "el-fail" };
    if (edge.isBackEdge) return { text: tr("↺ петля", "↺ loop"), cls: "el-loop" };
    if (outList.length > 1) {
      const num = `#${edge.order ?? 0}`;
      if (edge.kind === "answer") return { text: num, cls: "el-order" };
      const strat = edge.strategy ? ` ${edge.strategy}` : "";
      return { text: `${num}${strat}`, cls: edge.strategy === "Random" ? "el-random" : "el-order" };
    }
    if (edge.strategy === "Random") return { text: "Random", cls: "el-random" };
    return null;
  }

  /* ---------- Linear Script Renderer ---------- */
  function renderLinearScript(container, data, topo, opts) {
    const { getText, searchQuery, selectedId, onSelect, copyText, onFocusSubtree } = opts;
    const list = el("div", { class: "script-view" });
    const visited = new Set();
    const q = (searchQuery || "").trim().toLowerCase();

    function walk(id, depth) {
      const node = topo.nodeById.get(id);
      if (!node) return;
      const txt = getText(node);
      const condStr = (node.conditions || []).map((c) => `${c.slot}: ${c.formula}`).join(" · ");
      const actStr = (node.actions || []).map((a) => `${a.slot}: ${a.summary}`).join(" · ");
      const matchesSearch = !q || `${node.id} ${node.name} ${node.kind} ${node.speaker || ""} ${txt} ${condStr} ${actStr} ${node.guid}`.toLowerCase().includes(q);

      if (visited.has(id)) {
        if (matchesSearch) {
          list.append(el("button", {
            type: "button",
            class: `script-ref depth-${Math.min(depth, 8)}`,
            onclick: () => {
              const target = document.getElementById(`script-${node.id}`);
              if (target) target.scrollIntoView({ behavior: "smooth", block: "center" });
              onSelect(node.id);
            },
          }, `${tr("↺ Переход к", "↺ Jump to")} ${node.id} · ${node.name} (${node.kind})`));
        }
        return;
      }
      visited.add(id);

      if (matchesSearch) {
        const badges = getNodeBadges(node);
        const row = el("article", {
          id: `script-${node.id}`,
          class: `script-card kind-${node.kind} depth-${Math.min(depth, 8)}` + (selectedId === node.id ? " selected" : ""),
          onclick: () => onSelect(node.id),
        },
          el("div", { class: "script-head" },
            el("span", { class: "badge", text: `${node.id} · ${node.kind}` }),
            el("strong", { text: node.name }),
            node.speaker ? el("span", { class: "badge dialog", text: node.speaker }) : null,
            badges.map((b) => el("span", { class: `badge ${b.cls}`, text: b.text })),
            el("button", {
              type: "button",
              class: "guid-chip",
              text: node.guid.slice(0, 8),
              title: tr("Скопировать GUID", "Copy GUID"),
              onclick: (ev) => { ev.stopPropagation(); copyText(node.guid, "GUID"); },
            }),
            (topo.fwdOut.get(node.id)?.length > 0 && node.id !== data.rootId)
              ? el("button", {
                  type: "button",
                  class: "guid-chip",
                  text: tr("Фокус", "Focus"),
                  title: tr("Открыть это поддерево отдельно", "Open only this branch"),
                  onclick: (ev) => { ev.stopPropagation(); onFocusSubtree(node.guid); },
                })
              : null
          ),
          txt ? el("p", { class: "script-text", text: txt }) : null,
          condStr ? el("div", { class: "formula-line", text: `${tr("Условия", "Conditions")}: ${condStr}` }) : null,
          actStr ? el("div", { class: "formula-line", text: `${tr("Действия", "Actions")}: ${actStr}` }) : null
        );
        list.append(row);
      }

      const outs = topo.outEdges.get(id) || [];
      for (const e of outs) {
        if (outs.length > 1 || e.kind === "success" || e.kind === "fail" || e.isBackEdge) {
          const eb = formatEdgeBadge(e, outs);
          if (eb && matchesSearch) {
            list.append(el("div", { class: `script-branch-tag depth-${Math.min(depth + 1, 8)} ${eb.cls}`, text: `↳ ${eb.text}` }));
          }
        }
        walk(e.to, depth + 1);
      }
    }

    walk(data.rootId, 0);
    if (!list.childNodes.length) {
      list.append(el("p", { class: "pane-meta", text: tr("Нет узлов, соответствующих фильтру поиска.", "No nodes match the search.") }));
    }
    container.replaceChildren(list);
  }

  /* ---------- Main Mount Function ---------- */
  function mountDialogGraph(hostEl, data, options) {
    const {
      getText,
      copyText,
      density = "normal",
      onDensityChange,
      focusGuid = null,
      onFocusSubtree,
      onResetFocus,
      onSelectNode,
      mountInspector,
      saves = null,
    } = options;

    const topo = buildTopology(data);
    const refNames = data.refNames || {};
    const saveA = saves?.A && saves.A.game === data.game ? saves.A : null;
    const saveB = saves?.B && saves.B.game === data.game ? saves.B : null;
    const saveOverlayActive = Boolean((saveA || saveB) && window.StoryAtlasSave);
    const saveEvalById = new Map();
    let diffNodeCount = 0;
    if (saveOverlayActive) {
      for (const n of data.nodes) {
        const res = window.StoryAtlasSave.compareDialogNode(n, saveA, saveB, refNames);
        if (res) {
          saveEvalById.set(n.id, res);
          if (res.diff) diffNodeCount += 1;
        }
      }
    }
    const hookByGuid = new Map((data.hooks || []).map((h) => [h.nodeGuid, h]));
    const reactGuidsByCat = new Map();
    for (const r of data.reactivity || []) {
      if (!reactGuidsByCat.has(r.category)) reactGuidsByCat.set(r.category, new Set());
      reactGuidsByCat.get(r.category).add(r.ownerGuid);
    }

    // Local view state
    const ui = options.previous?.ui || {
      mode: "graph", // "graph" | "script"
      density: DENSITY[density] ? density : "normal",
      collapsed: new Set(),
      selectedId: null,
      searchQuery: "",
      searchHits: [],
      searchIdx: -1,
      reactFilter: "",
      hooksMode: false,
      inspectorOpen: Boolean(mountInspector),
      tx: 24,
      ty: 24,
      scale: 1.0,
      layout: null,
      visibility: null,
    };

    // Auto-collapse deep branches on huge hub dialogs (> 70 nodes)
    function applyDefaultCollapse() {
      ui.collapsed.clear();
      if (data.nodes.length <= 70) return;
      for (const n of data.nodes) {
        const d = topo.bfsDepth.get(n.id) ?? n.depth ?? 0;
        if (d >= 3 && (topo.fwdOut.get(n.id)?.length || 0) > 0) {
          ui.collapsed.add(n.id);
        }
      }
    }

    function expandPathTo(targetId) {
      let cur = topo.parentMap.get(targetId);
      let guard = 0;
      let changed = false;
      while (cur && guard++ < 500) {
        if (ui.collapsed.delete(cur)) changed = true;
        cur = topo.parentMap.get(cur);
      }
      return changed;
    }

    if (!options.previous) applyDefaultCollapse();

    if (!options.previous && focusGuid && topo.nodeByGuid.has(focusGuid)) {
      const target = topo.nodeByGuid.get(focusGuid);
      ui.selectedId = target.id;
      expandPathTo(target.id);
    } else {
      ui.selectedId ??= data.rootId;
    }

    /* ----- Shell DOM ----- */
    const shell = el("div", { class: "dg-shell" });
    const toolbar = el("div", { class: "dg-toolbar" });
    const split = el("div", { class: "dg-body-split" + (ui.inspectorOpen ? "" : " inspector-closed") });
    const viewport = el("div", { class: "dg-viewport" });
    const inspectorHost = el("div", { class: "dg-inspector-host" });
    const detailBar = el("div", { class: "dg-detail-bar", hidden: Boolean(mountInspector) });
    split.append(viewport, inspectorHost);
    shell.append(toolbar, split, detailBar);
    hostEl.replaceChildren(shell);

    let inspectorApi = null;
    let mainSvg = null;
    let panGroup = null;
    let minimapSvg = null;
    let miniRect = null;
    let zoomLabel = null;
    let searchCountEl = null;
    let searchInputEl = null;

    /* ----- Camera Transform & Minimap Sync ----- */
    function applyTransform() {
      if (panGroup) {
        panGroup.setAttribute("transform", `translate(${Math.round(ui.tx)} ${Math.round(ui.ty)}) scale(${ui.scale.toFixed(5)})`);
      }
      if (zoomLabel) zoomLabel.textContent = `${Math.round(ui.scale * 100)}%`;
      updateMinimapViewport();
    }

    function fitToViewport(maxScale = 1.05) {
      if (!ui.layout || !viewport.clientWidth) return;
      const vw = Math.max(1, viewport.clientWidth - 24);
      const vh = Math.max(1, viewport.clientHeight - 24);
      const s = Math.min(maxScale, vw / ui.layout.totalW, vh / ui.layout.totalH);
      ui.scale = s;
      ui.tx = Math.round((viewport.clientWidth - ui.layout.totalW * s) / 2);
      ui.ty = Math.max(14, Math.round((viewport.clientHeight - ui.layout.totalH * s) / 2));
      applyTransform();
    }

    function centerOnNode(nodeId, targetScale = null) {
      if (!ui.layout) return;
      const p = ui.layout.pos.get(nodeId);
      if (!p) return;
      if (targetScale !== null) ui.scale = Math.max(0.35, Math.min(1.6, targetScale));
      else if (ui.scale < 0.65) ui.scale = 0.85;
      const vw = viewport.clientWidth || 900;
      const vh = viewport.clientHeight || 540;
      ui.tx = Math.round(vw / 2 - p.cx * ui.scale);
      ui.ty = Math.round(vh / 2 - p.cy * ui.scale);
      applyTransform();
    }

    function updateMinimapViewport() {
      if (!miniRect || !ui.layout || !minimapSvg) return;
      const mw = 190;
      const mh = 112;
      const scaleX = mw / ui.layout.totalW;
      const scaleY = mh / ui.layout.totalH;
      const ms = Math.min(scaleX, scaleY);
      const vw = viewport.clientWidth || 900;
      const vh = viewport.clientHeight || 540;
      const x = (-ui.tx / ui.scale) * ms;
      const y = (-ui.ty / ui.scale) * ms;
      const w = (vw / ui.scale) * ms;
      const h = (vh / ui.scale) * ms;
      miniRect.setAttribute("x", String(Math.max(0, x)));
      miniRect.setAttribute("y", String(Math.max(0, y)));
      miniRect.setAttribute("width", String(Math.max(10, Math.min(mw, w))));
      miniRect.setAttribute("height", String(Math.max(8, Math.min(mh, h))));
    }

    /* ----- Selected Node Details Panel / Right Inspector Sync ----- */
    function renderDetailBar() {
      const node = ui.selectedId ? topo.nodeById.get(ui.selectedId) : null;
      if (inspectorApi) {
        inspectorApi.setNode(node);
        return;
      }
      if (!node) {
        detailBar.replaceChildren(el("span", { class: "pane-meta", text: tr("Выберите узел, чтобы увидеть путь от корня и подробности.", "Select a node to trace its path from the root and inspect details.") }));
        return;
      }
      const txt = getText(node);
      const hasKids = (topo.fwdOut.get(node.id)?.length || 0) > 0;
      const isCol = ui.collapsed.has(node.id);
      const hiddenN = ui.visibility?.hiddenCounts.get(node.id) || 0;

      const actionsRow = el("div", { class: "dg-detail-actions" },
        el("button", { type: "button", class: "guid-chip", text: `GUID: ${node.guid.slice(0, 8)}`, title: node.guid, onclick: () => copyText(node.guid, tr("GUID узла", "Node GUID")) }),
        el("button", { type: "button", class: "guid-chip", text: tr("Копировать имя", "Copy name"), onclick: () => copyText(node.name, tr("Имя узла", "Node name")) }),
        node.file ? el("button", { type: "button", class: "guid-chip", text: tr("Копировать путь", "Copy path"), title: node.file, onclick: () => copyText(node.file, tr("Путь файла", "File path")) }) : null,
        (hasKids && node.id !== data.rootId)
          ? el("button", {
              type: "button",
              class: "btn-outline nav-compact",
              text: isCol ? `${tr("Развернуть ветку", "Expand branch")} (+${hiddenN})` : tr("Свернуть ветку", "Collapse branch"),
              onclick: () => toggleCollapse(node.id),
            })
          : null,
        (hasKids && node.id !== data.rootId && onFocusSubtree)
          ? el("button", {
              type: "button",
              class: "btn-outline nav-compact",
              text: tr("Фокус на поддереве", "Focus on branch"),
              onclick: () => onFocusSubtree(node.guid),
            })
          : null
      );

      const condEls = (node.conditions || []).map((c) =>
        el("div", { class: "formula-line", text: `${c.slot}${c.unknown ? " [?]" : ""}: ${c.formula}` })
      );
      const actEls = (node.actions || []).map((a) =>
        el("div", { class: "formula-line", text: `${a.slot}: ${a.summary}` })
      );

      detailBar.replaceChildren(...[
        el("div", { class: "dg-detail-head" },
          el("div", { class: "dg-detail-title" },
            el("span", { class: `badge dg-kind-${node.kind}`, text: `${node.id} · ${node.kind}` }),
            el("strong", { text: node.name }),
            node.speaker ? el("span", { class: "badge dialog", text: node.speaker }) : null,
            node.statType ? el("span", { class: "badge epilogue", text: `${node.statType} DC ${node.dc ?? 0}` }) : null
          ),
          actionsRow
        ),
        txt ? el("p", { class: "dg-detail-text", text: txt }) : null,
        condEls.length || actEls.length ? el("div", { class: "dg-detail-formulas" }, condEls, actEls) : null,
      ].filter(Boolean));
    }

    /* ----- Search Inside Canvas (F3 / Shift+F3) ----- */
    function runCanvasSearch(jump = false) {
      const q = (ui.searchQuery || "").trim().toLowerCase();
      ui.searchHits = [];
      ui.searchIdx = -1;
      if (q) {
        for (const n of data.nodes) {
          const txt = getText(n);
          const cond = (n.conditions || []).map((c) => c.formula).join(" ");
          const act = (n.actions || []).map((a) => a.summary).join(" ");
          const hay = `${n.id} ${n.name} ${n.kind} ${n.speaker || ""} ${txt} ${cond} ${act} ${n.guid}`.toLowerCase();
          if (hay.includes(q)) ui.searchHits.push(n.id);
        }
      }
      if (ui.mode === "script") {
        renderBody();
      } else {
        updateSearchBadge();
        applySelectionAndSearchClasses();
        if (jump && ui.searchHits.length) stepSearch(1);
      }
    }

    function updateSearchBadge() {
      if (!searchCountEl) return;
      if (!ui.searchQuery.trim()) {
        searchCountEl.textContent = "";
        return;
      }
      searchCountEl.textContent = ui.searchHits.length
        ? `${ui.searchIdx >= 0 ? ui.searchIdx + 1 : 0}/${ui.searchHits.length}`
        : "0/0";
    }

    function stepSearch(delta) {
      if (!ui.searchHits.length) return;
      ui.searchIdx = (ui.searchIdx + delta + ui.searchHits.length) % ui.searchHits.length;
      const targetId = ui.searchHits[ui.searchIdx];
      ui.selectedId = targetId;
      const expanded = expandPathTo(targetId);
      if (expanded || ui.mode === "script") {
        renderBody();
      } else {
        applySelectionAndSearchClasses();
        renderDetailBar();
      }
      updateSearchBadge();
      if (ui.mode === "graph") {
        centerOnNode(targetId);
      } else {
        const elRow = document.getElementById(`script-${targetId}`);
        if (elRow) elRow.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    function toggleCollapse(nodeId) {
      if (ui.collapsed.has(nodeId)) ui.collapsed.delete(nodeId);
      else ui.collapsed.add(nodeId);
      renderBody(false);
    }

    /* ----- Toolbar ----- */
    function renderToolbar() {
      toolbar.replaceChildren();

      const modeGroup = el("div", { class: "seg-group", role: "group", "aria-label": tr("Режим просмотра", "View mode") },
        el("button", {
          type: "button",
          text: tr("Граф", "Graph"),
          "aria-pressed": String(ui.mode === "graph"),
          onclick: () => { ui.mode = "graph"; renderToolbar(); renderBody(true); },
        }),
        el("button", {
          type: "button",
          text: tr("Линейный скрипт", "Script"),
          "aria-pressed": String(ui.mode === "script"),
          onclick: () => { ui.mode = "script"; renderToolbar(); renderBody(false); },
        })
      );

      const densityGroup = ui.mode === "graph"
        ? el("div", { class: "seg-group", role: "group", "aria-label": tr("Плотность карточек", "Card density") },
            [["compact", tr("Компактно", "Compact")], ["normal", tr("Стандарт", "Standard")], ["large", tr("Крупно", "Large")]].map(([k, lbl]) =>
              el("button", {
                type: "button",
                text: lbl,
                "aria-pressed": String(ui.density === k),
                onclick: () => {
                  ui.density = k;
                  if (onDensityChange) onDensityChange(k);
                  renderToolbar();
                  renderBody(false);
                },
              })
            )
          )
        : null;

      zoomLabel = el("button", {
        type: "button",
        class: "zoom-readout",
        title: tr("Сбросить масштаб к 100%", "Reset zoom to 100%"),
        text: `${Math.round(ui.scale * 100)}%`,
        onclick: () => { ui.scale = 1.0; applyTransform(); },
      });

      const zoomGroup = ui.mode === "graph"
        ? el("div", { class: "seg-group", role: "group", "aria-label": tr("Масштаб графа", "Graph zoom") },
            el("button", { type: "button", text: "−", title: tr("Уменьшить", "Zoom out"), onclick: () => { ui.scale = Math.max(0.001, ui.scale - Math.min(0.15, ui.scale / 3)); applyTransform(); } }),
            zoomLabel,
            el("button", { type: "button", text: "+", title: tr("Увеличить", "Zoom in"), onclick: () => { ui.scale = Math.min(2.0, ui.scale + 0.15); applyTransform(); } }),
            el("button", { type: "button", text: tr("Вместить", "Fit"), title: tr("Поместить весь видимый граф в окно", "Fit visible nodes to the window"), onclick: () => fitToViewport(1.0) }),
            el("button", { type: "button", text: tr("К корню", "Root"), title: tr("Центрировать на корне диалога", "Center on the dialogue root"), onclick: () => centerOnNode(data.rootId, 0.95) })
          )
        : null;

      const hasCollapsed = ui.collapsed.size > 0;
      const branchBtn = ui.mode === "graph" && data.nodes.length > 20
        ? el("button", {
            type: "button",
            class: "btn-outline nav-compact",
            text: hasCollapsed ? `${tr("Развернуть всё", "Expand all")} (${data.nodes.length})` : tr("Свернуть глубокие", "Collapse deep branches"),
            onclick: () => {
              if (hasCollapsed) ui.collapsed.clear();
              else {
                for (const n of data.nodes) {
                  const d = topo.bfsDepth.get(n.id) ?? n.depth ?? 0;
                  if (d >= 3 && (topo.fwdOut.get(n.id)?.length || 0) > 0) ui.collapsed.add(n.id);
                }
              }
              renderToolbar();
              renderBody(true);
            },
          })
        : null;

      const resetFocusBtn = data.focusNode && onResetFocus
        ? el("button", {
            type: "button",
            class: "btn-primary nav-compact",
            text: `${tr("Выйти из фокуса", "Exit focus")} (${data.focusNode.name})`,
            onclick: () => onResetFocus(),
          })
        : null;

      // Reactivity category filter (only categories present in this dialog)
      let reactSelect = null;
      if (ui.mode === "graph" && reactGuidsByCat.size > 0) {
        const catLabels = window.StoryAtlasInspector?.CATEGORY_LABELS || {};
        reactSelect = el("select", {
          class: "dg-react-select",
          "aria-label": tr("Подсветка RPG-реактивности", "Highlight role-playing checks"),
          title: tr("Подсветить узлы диалога по категории реактивности", "Highlight dialogue nodes by reactivity category"),
        },
          el("option", { value: "", text: `${tr("Реактивность", "Reactivity")} (${(data.reactivity || []).length})` }),
          ...[...reactGuidsByCat.entries()].sort((a, b) => b[1].size - a[1].size).map(([cat, gset]) =>
            el("option", {
              value: cat,
              text: `${catLabels[cat] || cat} (${gset.size})`,
              selected: ui.reactFilter === cat,
            })
          )
        );
        reactSelect.addEventListener("change", () => {
          ui.reactFilter = reactSelect.value;
          if (ui.reactFilter) {
            // Auto-expand paths to matching reactive nodes so user immediately sees them
            let expanded = false;
            const gset = reactGuidsByCat.get(ui.reactFilter) || new Set();
            for (const g of gset) {
              const nd = topo.nodeByGuid.get(g);
              if (nd && expandPathTo(nd.id)) expanded = true;
            }
            if (expanded) renderBody(false);
            else applySelectionAndSearchClasses();
          } else {
            applySelectionAndSearchClasses();
          }
        });
      }

      // Mod injection hooks overlay toggle
      const hooksBtn = ui.mode === "graph" && hookByGuid.size > 0
        ? el("button", {
            type: "button",
            class: ui.hooksMode ? "btn-primary nav-compact" : "btn-outline nav-compact",
            "aria-pressed": String(ui.hooksMode),
            text: `${tr("Точки врезки", "Mod hooks")} (${hookByGuid.size})`,
            title: tr("Подсветить безопасные точки врезки для модов по уровню риска", "Highlight possible mod hooks by risk"),
            onclick: () => {
              ui.hooksMode = !ui.hooksMode;
              renderToolbar();
              renderBody(false);
            },
          })
        : null;

      const inspToggleBtn = mountInspector
        ? el("button", {
            type: "button",
            class: ui.inspectorOpen ? "btn-outline nav-compact" : "btn-primary nav-compact",
            "aria-pressed": String(ui.inspectorOpen),
            text: ui.inspectorOpen ? tr("Инспектор ▸", "Inspector ▸") : tr("◂ Инспектор", "◂ Inspector"),
            title: tr("Показать или скрыть правую панель инспектора", "Show or hide the inspector"),
            onclick: () => {
              ui.inspectorOpen = !ui.inspectorOpen;
              split.classList.toggle("inspector-closed", !ui.inspectorOpen);
              renderToolbar();
              updateMinimapViewport();
            },
          })
        : null;

      searchInputEl = el("input", {
        type: "search",
        class: "dg-search-input",
        placeholder: tr("Поиск по графу (F3 / Shift+F3)…", "Find in graph (F3 / Shift+F3)…"),
        value: ui.searchQuery,
        "aria-label": tr("Поиск по узлам диалога", "Search dialogue nodes"),
      });
      searchInputEl.addEventListener("input", () => {
        ui.searchQuery = searchInputEl.value;
        runCanvasSearch(false);
      });
      searchInputEl.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          stepSearch(ev.shiftKey ? -1 : 1);
        }
      });

      searchCountEl = el("span", { class: "dg-search-count" });
      const searchBox = el("div", { class: "dg-search-box" },
        searchInputEl,
        searchCountEl,
        el("button", { type: "button", class: "btn-outline nav-compact", text: "‹", title: tr("Предыдущее совпадение (Shift+F3)", "Previous match (Shift+F3)"), onclick: () => stepSearch(-1) }),
        el("button", { type: "button", class: "btn-outline nav-compact", text: "›", title: tr("Следующее совпадение (F3)", "Next match (F3)"), onclick: () => stepSearch(1) })
      );

      const diffBadge = (saveA && saveB && diffNodeCount > 0)
        ? el("span", { class: "badge warn", text: `${tr("Отличий A→B", "A→B changes")}: ${diffNodeCount}` })
        : null;

      toolbar.append(...[modeGroup, densityGroup, zoomGroup, branchBtn, reactSelect, hooksBtn, diffBadge, resetFocusBtn, searchBox, inspToggleBtn].filter(Boolean));
      updateSearchBadge();
    }

    /* ----- SVG Graph Rendering ----- */
    let nodeElMap = new Map();
    let edgeElMap = new Map();

    function applySelectionAndSearchClasses() {
      if (!mainSvg || !ui.visibility) return;
      const hitSet = new Set(ui.searchHits);
      const activeHitId = ui.searchIdx >= 0 ? ui.searchHits[ui.searchIdx] : null;
      const pathInfo = ui.selectedId && ui.visibility.visible.has(ui.selectedId)
        ? computeRootPaths(data.rootId, ui.selectedId, topo, ui.visibility.visible)
        : null;

      const reactSet = ui.reactFilter ? (reactGuidsByCat.get(ui.reactFilter) || new Set()) : null;

      mainSvg.classList.toggle("has-selection", Boolean(pathInfo && ui.selectedId !== data.rootId));
      mainSvg.classList.toggle("has-react-filter", Boolean(reactSet));
      mainSvg.classList.toggle("has-hooks-mode", Boolean(ui.hooksMode));

      for (const [id, g] of nodeElMap.entries()) {
        const nd = topo.nodeById.get(id);
        const hk = nd ? hookByGuid.get(nd.guid) : null;
        g.classList.toggle("is-selected", id === ui.selectedId);
        g.classList.toggle("on-path", Boolean(pathInfo && pathInfo.litNodes.has(id)));
        g.classList.toggle("is-hit", hitSet.has(id));
        g.classList.toggle("is-active-hit", id === activeHitId);
        g.classList.toggle("is-react-hit", Boolean(reactSet && nd && reactSet.has(nd.guid)));
        g.classList.toggle("is-hook-low", Boolean(ui.hooksMode && hk && hk.risk === "low"));
        g.classList.toggle("is-hook-medium", Boolean(ui.hooksMode && hk && hk.risk === "medium"));
        g.classList.toggle("is-hook-high", Boolean(ui.hooksMode && hk && hk.risk === "high"));
      }
      for (const [idx, g] of edgeElMap.entries()) {
        g.classList.toggle("on-path", Boolean(pathInfo && pathInfo.litEdges.has(idx)));
      }
    }

    function renderGraphCanvas(autoFit) {
      const spec = DENSITY[ui.density] || DENSITY.normal;
      ui.visibility = computeVisibility(data.rootId, topo, ui.collapsed);
      ui.layout = computeLayout(data.rootId, topo, ui.visibility.visible, spec, getText);

      const { pos, metrics, visNodes, visEdges, totalW, totalH } = ui.layout;

      const svg = svgEl("svg", {
        class: `dg-svg density-${ui.density}`,
        role: "img",
        "aria-label": `${tr("Граф ветвления диалога", "Dialogue graph for")} ${data.dialog.name}`,
      });

      // Arrowhead markers
      const defs = svgEl("defs", {},
        makeMarker("dg-arrow", "dg-marker"),
        makeMarker("dg-arrow-success", "dg-marker-success"),
        makeMarker("dg-arrow-fail", "dg-marker-fail"),
        makeMarker("dg-arrow-loop", "dg-marker-loop"),
        makeMarker("dg-arrow-lit", "dg-marker-lit")
      );
      svg.append(defs);

      panGroup = svgEl("g", { class: "dg-pan-group" });
      const edgesLayer = svgEl("g", { class: "dg-edges-layer" });
      const nodesLayer = svgEl("g", { class: "dg-nodes-layer" });
      panGroup.append(edgesLayer, nodesLayer);
      svg.append(panGroup);

      nodeElMap = new Map();
      edgeElMap = new Map();

      // Render edges
      let loopChannelIdx = 0;
      for (const e of visEdges) {
        const p1 = pos.get(e.from);
        const p2 = pos.get(e.to);
        if (!p1 || !p2) continue;

        const outList = topo.outEdges.get(e.from) || [];
        const eg = svgEl("g", { class: `dg-edge kind-${e.kind}${e.isBackEdge ? " is-loop" : ""}` });
        let d;
        let lx;
        let ly;
        let markerId = "dg-arrow";

        if (e.kind === "success") markerId = "dg-arrow-success";
        else if (e.kind === "fail") markerId = "dg-arrow-fail";
        else if (e.isBackEdge) markerId = "dg-arrow-loop";

        if (e.isBackEdge) {
          // Route loop edge cleanly around the top/bottom channel so it never slices through cards
          loopChannelIdx += 1;
          const goTop = loopChannelIdx % 2 === 1;
          const lift = 28 + Math.min(loopChannelIdx, 10) * 14;
          const x1 = p1.x + p1.w;
          const y1 = p1.cy;
          const x2 = p2.cx;
          const y2 = goTop ? p2.y : p2.y + p2.h;
          const laneY = goTop ? Math.min(p1.y, p2.y) - lift : Math.max(p1.y + p1.h, p2.y + p2.h) + lift;
          d = `M ${x1} ${y1} C ${x1 + 48} ${y1}, ${x1 + 48} ${laneY}, ${(x1 + x2) / 2} ${laneY} S ${x2} ${laneY}, ${x2} ${y2}`;
          lx = (x1 + x2) / 2;
          ly = laneY - 4;
        } else {
          const x1 = p1.x + p1.w;
          const y1 = p1.cy;
          const x2 = p2.x;
          const y2 = p2.cy;
          const dx = Math.max(32, Math.abs(x2 - x1) * 0.45);
          d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
          // For dense fan-outs (> 4 edges), place label near target entry so labels never pile up at the trunk
          if (outList.length > 4) {
            lx = x2 - 28;
            ly = y2 - 8;
          } else {
            lx = x1 + (x2 - x1) * 0.36;
            ly = y1 + (y2 - y1) * 0.30 - 4;
          }
        }

        const path = svgEl("path", { class: "dg-edge-path", d, "marker-end": `url(#${markerId})` });
        eg.append(path);

        const eb = formatEdgeBadge(e, outList);
        if (eb) {
          const bw = Math.max(24, eb.text.length * 6.4 + 10);
          eg.append(
            svgEl("rect", { class: `dg-edge-pill ${eb.cls}`, x: lx - bw / 2, y: ly - 10, width: bw, height: 15, rx: 4 }),
            svgEl("text", { class: `dg-edge-label ${eb.cls}`, x: lx, y: ly + 1, "text-anchor": "middle", text: eb.text })
          );
        }

        edgesLayer.append(eg);
        edgeElMap.set(e.idx, eg);
      }

      // Render nodes
      for (const node of visNodes) {
        const p = pos.get(node.id);
        const m = metrics.get(node.id);
        const hasKids = (topo.fwdOut.get(node.id)?.length || 0) > 0;
        const isCol = ui.collapsed.has(node.id);
        const hiddenN = ui.visibility.hiddenCounts.get(node.id) || 0;

        const sv = saveEvalById.get(node.id);
        const svCls = sv?.primary ? ` sv-${sv.primary.status}` : "";
        const diffCls = sv?.diff ? ` sv-diff-${sv.diff}` : "";
        const ng = svgEl("g", {
          class: `dg-node kind-${node.kind}${svCls}${diffCls}`,
          transform: `translate(${p.x} ${p.y})`,
          tabindex: "0",
          role: "button",
          "aria-label": `${node.id} ${node.name}`,
        });

        // Main card rect + colored left accent bar
        ng.append(
          svgEl("rect", { class: "dg-card-bg", x: 0, y: 0, width: p.w, height: p.h, rx: 8 }),
          svgEl("rect", { class: "dg-card-bar", x: 0, y: 0, width: 5, height: p.h, rx: 2 })
        );

        // Header line: [Alias] Name
        const maxTitleChars = Math.max(14, Math.floor((p.w - 72) / 6.8));
        ng.append(
          svgEl("text", { class: "dg-alias", x: 12, y: spec.pad + 12, text: node.id }),
          svgEl("text", { class: "dg-name", x: 12 + node.id.length * 7.2 + 8, y: spec.pad + 12, text: truncate(node.name, maxTitleChars) })
        );

        let curY = spec.pad + 22;

        // Speaker line for Cue/BookPage
        if (node.speaker && (node.kind === "Cue" || node.kind === "BookPage")) {
          ng.append(svgEl("text", { class: "dg-speaker", x: 12, y: curY + 9, text: truncate(node.speaker, maxTitleChars + 6) }));
          curY += 15;
        }

        // Wrapped text body
        if (m.lines.length) {
          curY += 4;
          const textEl = svgEl("text", { class: "dg-body", x: 12, y: curY + 10 });
          m.lines.forEach((line, li) => {
            textEl.append(svgEl("tspan", { x: 12, dy: li === 0 ? 0 : spec.lineH, text: line }));
          });
          ng.append(textEl);
          curY += m.lines.length * spec.lineH + 4;
        }

        // Compact badges row
        if (m.badges.length) {
          let bx = 12;
          const by = p.h - spec.pad - 16;
          for (const b of m.badges) {
            const label = truncate(b.text, 22);
            const bw = Math.round(label.length * 6.0 + 10);
            if (bx + bw > p.w - 10) break;
            ng.append(
              svgEl("rect", { class: `dg-nb-bg ${b.cls}`, x: bx, y: by, width: bw, height: 16, rx: 4 }),
              svgEl("text", { class: `dg-nb-txt ${b.cls}`, x: bx + 5, y: by + 11.5, text: label })
            );
            bx += bw + 5;
          }
        }

        // Collapse / Expand pill in top-right corner
        if (hasKids && node.id !== data.rootId) {
          const pillText = isCol ? `+${hiddenN}` : "−";
          const pw = Math.max(22, pillText.length * 7 + 10);
          const cg = svgEl("g", { class: `dg-collapse-btn${isCol ? " is-collapsed" : ""}`, transform: `translate(${p.w - pw - 6} 6)` },
            svgEl("rect", { x: 0, y: 0, width: pw, height: 17, rx: 5 }),
            svgEl("text", { x: pw / 2, y: 12, "text-anchor": "middle", text: pillText }),
            svgEl("title", { text: isCol ? `${tr("Развернуть скрытые узлы", "Expand hidden nodes")} (${hiddenN})` : tr("Свернуть подветвь", "Collapse branch") })
          );
          cg.addEventListener("click", (ev) => {
            ev.stopPropagation();
            toggleCollapse(node.id);
          });
          ng.append(cg);
        }

        // Mod hook risk pill when Hooks overlay mode is active
        const hookInfo = ui.hooksMode ? hookByGuid.get(node.guid) : null;
        if (hookInfo) {
          const hText = `HOOK · ${hookInfo.risk}`;
          const hw = hText.length * 6.4 + 12;
          ng.append(
            svgEl("rect", { class: `dg-hook-pill risk-${hookInfo.risk}`, x: 10, y: -11, width: hw, height: 15, rx: 4 }),
            svgEl("text", { class: `dg-hook-txt risk-${hookInfo.risk}`, x: 10 + hw / 2, y: 0, "text-anchor": "middle", text: hText })
          );
        }

        // Save overlay status / diff pill
        if (sv?.primary) {
          const stMap = { available: tr("● доступно", "● available"), seen: tr("✓ пройдено", "✓ seen"), blocked: tr("✕ блок", "✕ blocked"), unselectable: tr("✕ невыб.", "✕ disabled"), unknown: "?" };
          const pillTxt = sv.diffLabel || stMap[sv.primary.status] || sv.primary.status;
          const pillCls = sv.diff ? `sv-pill diff-${sv.diff}` : `sv-pill st-${sv.primary.status}`;
          const sw = Math.max(22, pillTxt.length * 6.3 + 12);
          const sx = hookInfo ? 96 : 10;
          ng.append(
            svgEl("rect", { class: pillCls, x: sx, y: -11, width: sw, height: 15, rx: 4 }),
            svgEl("text", { class: `sv-pill-txt ${sv.diff ? "diff-" + sv.diff : "st-" + sv.primary.status}`, x: sx + sw / 2, y: 0, "text-anchor": "middle", text: pillTxt })
          );
        }

        ng.append(svgEl("title", { text: `${node.id} · ${node.name} (${node.kind})\n${node.guid}` }));

        ng.addEventListener("click", (ev) => {
          ev.stopPropagation();
          ui.selectedId = node.id;
          applySelectionAndSearchClasses();
          renderDetailBar();
          if (onSelectNode) onSelectNode(node);
        });
        ng.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            ui.selectedId = node.id;
            applySelectionAndSearchClasses();
            renderDetailBar();
          }
        });

        nodesLayer.append(ng);
        nodeElMap.set(node.id, ng);
      }

      mainSvg = svg;

      // Build Minimap
      const mw = 190;
      const mh = 112;
      const ms = Math.min(mw / totalW, mh / totalH);
      minimapSvg = svgEl("svg", { class: "dg-minimap-svg", width: mw, height: mh, viewBox: `0 0 ${mw} ${mh}` });
      for (const node of visNodes) {
        const p = pos.get(node.id);
        minimapSvg.append(svgEl("rect", {
          class: `dg-mini-node kind-${node.kind}`,
          x: (p.x * ms).toFixed(1),
          y: (p.y * ms).toFixed(1),
          width: Math.max(2.5, p.w * ms).toFixed(1),
          height: Math.max(2, p.h * ms).toFixed(1),
          rx: 1,
        }));
      }
      miniRect = svgEl("rect", { class: "dg-mini-vp", x: 0, y: 0, width: 40, height: 30, rx: 2 });
      minimapSvg.append(miniRect);

      const minimapClick = (ev) => {
        const rect = minimapSvg.getBoundingClientRect();
        const mx = (ev.clientX - rect.left) / ms;
        const my = (ev.clientY - rect.top) / ms;
        ui.tx = Math.round((viewport.clientWidth || 900) / 2 - mx * ui.scale);
        ui.ty = Math.round((viewport.clientHeight || 540) / 2 - my * ui.scale);
        applyTransform();
      };
      let miniDrag = false;
      minimapSvg.addEventListener("mousedown", (ev) => { ev.stopPropagation(); miniDrag = true; minimapClick(ev); });
      minimapSvg.addEventListener("mousemove", (ev) => { if (miniDrag) minimapClick(ev); });
      window.addEventListener("mouseup", () => { miniDrag = false; });

      const hiddenTotal = data.nodes.length - visNodes.length;
      const statusOverlay = el("div", { class: "dg-status-pill" },
        `${tr("Показано узлов", "Visible nodes")}: ${visNodes.length}/${data.nodes.length}` + (hiddenTotal > 0 ? ` (${tr("свёрнуто", "collapsed")}: ${hiddenTotal})` : "")
      );

      const minimapBox = el("div", { class: "dg-minimap", title: tr("Щёлкните или перетащите для навигации по миникарте", "Click or drag the minimap to move") }, minimapSvg);
      viewport.replaceChildren(svg, statusOverlay, minimapBox);

      applySelectionAndSearchClasses();
      if (autoFit) {
        if (focusGuid && ui.selectedId && ui.selectedId !== data.rootId) {
          centerOnNode(ui.selectedId, 0.9);
        } else if (visNodes.length <= 30) {
          fitToViewport(0.95);
        } else {
          ui.scale = 0.85;
          centerOnNode(data.rootId, 0.85);
        }
      } else {
        applyTransform();
      }
    }

    function makeMarker(id, cls) {
      return svgEl("marker", {
        id,
        class: cls,
        viewBox: "0 0 10 10",
        refX: 8.5,
        refY: 5,
        markerWidth: 6.5,
        markerHeight: 6.5,
        orient: "auto-start-reverse",
      }, svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z" }));
    }

    function renderBody(autoFit = false) {
      if (ui.mode === "graph") {
        viewport.classList.remove("is-script");
        renderGraphCanvas(autoFit);
      } else {
        viewport.classList.add("is-script");
        renderLinearScript(viewport, data, topo, {
          getText,
          searchQuery: ui.searchQuery,
          selectedId: ui.selectedId,
          copyText,
          onFocusSubtree,
          onSelect: (id) => {
            ui.selectedId = id;
            renderDetailBar();
          },
        });
      }
      renderDetailBar();
    }

    /* ----- Pan & Wheel Zoom on Viewport ----- */
    let panState = null;
    viewport.addEventListener("mousedown", (ev) => {
      if (ui.mode !== "graph" || ev.button !== 0) return;
      if (ev.target.closest(".dg-node, .dg-minimap")) return;
      panState = { x: ev.clientX, y: ev.clientY, tx: ui.tx, ty: ui.ty };
      viewport.classList.add("dragging");
    });
    const onMove = (ev) => {
      if (!panState) return;
      ui.tx = panState.tx + (ev.clientX - panState.x);
      ui.ty = panState.ty + (ev.clientY - panState.y);
      applyTransform();
    };
    const onUp = () => {
      if (!panState) return;
      panState = null;
      viewport.classList.remove("dragging");
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);

    viewport.addEventListener("wheel", (ev) => {
      if (ui.mode !== "graph") return;
      ev.preventDefault();
      const rect = viewport.getBoundingClientRect();
      const mx = ev.clientX - rect.left;
      const my = ev.clientY - rect.top;
      const factor = ev.deltaY < 0 ? 1.12 : 0.89;
      const nextScale = Math.max(0.001, Math.min(2.0, ui.scale * factor));
      const ratio = nextScale / ui.scale;
      ui.tx = mx - (mx - ui.tx) * ratio;
      ui.ty = my - (my - ui.ty) * ratio;
      ui.scale = nextScale;
      applyTransform();
    }, { passive: false });

    // F3 / Shift+F3 canvas search navigation
    const onKeyDown = (ev) => {
      if (!hostEl.isConnected) {
        window.removeEventListener("keydown", onKeyDown);
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
        return;
      }
      if (ev.key === "F3") {
        ev.preventDefault();
        if (ui.searchHits.length) stepSearch(ev.shiftKey ? -1 : 1);
        else if (searchInputEl) { searchInputEl.focus(); searchInputEl.select(); }
      }
    };
    window.addEventListener("keydown", onKeyDown);

    if (mountInspector) {
      inspectorApi = mountInspector(inspectorHost, {
        jumpToGuid: (guid) => {
          const nd = topo.nodeByGuid.get(guid);
          if (!nd) return false;
          ui.selectedId = nd.id;
          const expanded = expandPathTo(nd.id);
          if (expanded) renderBody(false);
          else {
            applySelectionAndSearchClasses();
            renderDetailBar();
          }
          if (ui.mode === "graph") centerOnNode(nd.id);
          return true;
        },
        toggleCollapse,
        getNodeCollapseInfo: (nodeId) => ({
          hasKids: (topo.fwdOut.get(nodeId)?.length || 0) > 0,
          collapsed: ui.collapsed.has(nodeId),
          hidden: ui.visibility?.hiddenCounts.get(nodeId) || 0,
        }),
      });
    }

    renderToolbar();
    renderBody(!options.previous);
    if (options.previous && ui.searchQuery) {
      runCanvasSearch();
      ui.searchIdx = ui.searchHits.indexOf(ui.selectedId);
      updateSearchBadge();
      applySelectionAndSearchClasses();
    }

    return {
      snapshot: () => ({ data, ui, inspector: inspectorApi?.snapshot() }),
      destroy: () => {
        window.removeEventListener("keydown", onKeyDown);
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      },
      getStats: () => ({
        totalNodes: data.nodes.length,
        visibleNodes: ui.layout?.visNodes.length || 0,
        backEdges: topo.edges.filter((e) => e.isBackEdge).length,
      }),
    };
  }

  window.StoryAtlasGraph = { mountDialogGraph };
})();
