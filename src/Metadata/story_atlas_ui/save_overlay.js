/* Pathfinder Story Atlas — Client-Side .zks Save Evaluator (3-Valued Logic) & Branch Diff Overlay (25.3.4)
 * Uses StorySave (save.js) strictly in browser memory; never uploads or modifies .zks files. */
(() => {
  "use strict";

  function flip(v) {
    if (v === "true") return "false";
    if (v === "false") return "true";
    return "unknown";
  }

  function evalAtom(atom, save, refNames = {}) {
    const ctype = atom.type || "Unknown";
    const neg = Boolean(atom.not);
    const target = atom.target ? atom.target.toLowerCase() : null;
    const params = atom.params || {};
    const label = target ? (refNames[target]?.name || target.slice(0, 8)) : "";

    let raw = "unknown";
    let reason = "";

    if (ctype === "EtudeStatus" && save.game === "WOTR" && target) {
      const actual = save.etudes?.[target] || "NotStarted";
      const wanted = new Set(params.states || []);
      let matched = false;
      if (actual === "NotStarted") matched = wanted.has("NotStarted");
      else if (actual === "Completed" || actual === "PreCompleted") matched = wanted.has("Completed");
      else {
        matched = wanted.has("Started")
          || (actual === "Playing" && wanted.has("Playing"))
          || (actual === "CompletionInProgress" && wanted.has("CompletionInProgress"));
      }
      raw = matched ? "true" : "false";
      reason = `EtudeStatus(${label}): факт=${actual}, нужно=${[...wanted].join("|")}`;
    } else if (ctype === "FlagUnlocked" && target) {
      if (save.flags?.[target] === undefined) {
        raw = "false";
        reason = `FlagUnlocked(${label}): Locked`;
      } else {
        const val = save.flags[target];
        const vals = params.values;
        const exc = Boolean(params.exceptValues);
        const matched = vals?.length ? (vals.includes(val) !== exc) : true;
        raw = matched ? "true" : "false";
        reason = `FlagUnlocked(${label}): значение=${val}`;
      }
    } else if ((ctype === "FlagInRange" || ctype === "FlagValue") && target) {
      if (save.flags?.[target] === undefined) {
        raw = "false";
        reason = `${ctype}(${label}): Locked`;
      } else {
        const val = save.flags[target];
        const lo = params.min ?? 0;
        const hi = params.max ?? 0;
        raw = (val >= lo && val <= hi) ? "true" : "false";
        reason = `${ctype}(${label}): ${val} vs ${lo}..${hi}`;
      }
    } else if ((ctype === "QuestStatus" || ctype === "ObjectiveStatus") && target) {
      const bucket = ctype === "QuestStatus" ? save.quests : save.objectives;
      const actual = bucket?.[target] || "None";
      if (params.state !== undefined) {
        raw = actual === params.state ? "true" : "false";
        reason = `${ctype}(${label}): факт=${actual}, нужно=${params.state}`;
      } else {
        return { verdict: "unknown", reason: `${ctype}(${label}): не указан State` };
      }
    } else if ((ctype === "AnswerSelected" || ctype === "CueSeen" || ctype === "DialogSeen") && target) {
      if (params.currentDialog) {
        return { verdict: "unknown", reason: `${ctype}(${label}): CurrentDialog=true (только в активной сцене)` };
      }
      const bKey = ctype === "AnswerSelected" ? "answers" : (ctype === "CueSeen" ? "cues" : "dialogs");
      const bucket = save[bKey];
      if (!bucket) return { verdict: "unknown", reason: `${ctype}(${label}): список истории отсутствует в .zks` };
      const matched = Boolean(bucket[target]);
      raw = matched ? "true" : "false";
      reason = `${ctype}(${label}): в истории=${matched ? "да" : "нет"}`;
    } else if ((ctype === "PcMale" || ctype === "PcFemale") && (save.gender === "Male" || save.gender === "Female")) {
      const matched = save.gender === ctype.slice(2);
      raw = matched ? "true" : "false";
      reason = `${ctype}: пол=${save.gender}`;
    } else if (ctype === "CurrentChapter" && params.chapter !== undefined && Number.isInteger(save.chapter)) {
      raw = save.chapter === params.chapter ? "true" : "false";
      reason = `CurrentChapter: факт=${save.chapter}, нужно=${params.chapter}`;
    } else if (ctype === "IsCampaign" && target && save.campaign) {
      raw = save.campaign.toLowerCase() === target ? "true" : "false";
      reason = `IsCampaign(${label}): факт=${save.campaign.slice(0, 8)}`;
    } else {
      return {
        verdict: "unknown",
        reason: label ? `${ctype}(${label}): не вычисляется по .zks` : `${ctype}: не вычисляется по .zks`,
      };
    }

    const verdict = neg ? flip(raw) : raw;
    if (neg && reason) reason = "NOT " + reason;
    return { verdict, reason };
  }

  function evalAst(ast, save, refNames = {}) {
    if (!ast) return { verdict: "true", falseReasons: [], unknownReasons: [], atomResults: new Map() };
    const atomResults = new Map();

    function walk(node) {
      if (node.node === "atom") {
        const r = evalAtom(node, save, refNames);
        atomResults.set(node, r);
        if (r.verdict === "false") return { v: "false", fr: [r.reason], ur: [] };
        if (r.verdict === "unknown") return { v: "unknown", fr: [], ur: [r.reason] };
        return { v: "true", fr: [], ur: [] };
      }
      if (node.node === "not") {
        const sub = walk(node.child);
        const fv = flip(sub.v);
        atomResults.set(node, { verdict: fv, reason: fv === "false" ? "NOT(внутренняя группа истинна)" : "" });
        if (fv === "false") return { v: "false", fr: ["NOT(внутренняя группа истинна)"], ur: [] };
        if (fv === "unknown") return { v: "unknown", fr: [], ur: sub.ur };
        return { v: "true", fr: [], ur: [] };
      }
      if (node.node === "group") {
        const op = node.op || "And";
        const children = node.children || [];
        if (!children.length) return { v: "true", fr: [], ur: [] };
        const verdicts = [];
        const fr = [];
        const ur = [];
        for (const ch of children) {
          const r = walk(ch);
          verdicts.push(r.v);
          fr.push(...r.fr);
          ur.push(...r.ur);
        }
        let v;
        if (op === "Or") {
          v = verdicts.includes("true") ? "true" : (verdicts.includes("unknown") ? "unknown" : "false");
        } else {
          v = verdicts.includes("false") ? "false" : (verdicts.includes("unknown") ? "unknown" : "true");
        }
        atomResults.set(node, { verdict: v, reason: "" });
        return { v, fr: v === "false" ? fr : [], ur: v === "unknown" ? ur : [] };
      }
      return { v: "unknown", fr: [], ur: ["неизвестный узел AST"] };
    }

    const res = walk(ast);
    return { verdict: res.v, falseReasons: res.fr, unknownReasons: res.ur, atomResults };
  }

  function evaluateDialogNode(node, save, refNames = {}) {
    if (!save) return null;
    const g = node.guid.toLowerCase();
    let seen = false;
    if (node.kind === "Answer") seen = Boolean(save.answers?.[g]);
    else if (node.kind === "Cue" || node.kind === "BookPage") seen = Boolean(save.cues?.[g]);
    else if (node.kind === "Dialog") seen = Boolean(save.dialogs?.[g]);

    const blockedBy = [];
    const unselectableBy = [];
    const unknownReasons = [];
    const condEvals = new Map();

    if (node.showOnceCurrentDialog) {
      unknownReasons.push("ShowOnceCurrentDialog (зависит от текущей сессии диалога)");
    }
    if (node.mythicReq) {
      unknownReasons.push(`MythicRequirement(${node.mythicReq}): не вычисляется по .zks`);
    }
    if (node.alignmentReq) {
      unknownReasons.push(`AlignmentRequirement(${node.alignmentReq}): не вычисляется по .zks`);
    }

    for (const c of node.conditions || []) {
      if (c.slot?.endsWith(".Conditional") || c.slot?.startsWith("Component[")) continue;
      if (!c.ast) continue;
      const ev = evalAst(c.ast, save, refNames);
      condEvals.set(c, ev);
      if (c.slot === "SelectConditions") {
        if (ev.verdict === "false") unselectableBy.push(...ev.falseReasons);
        else if (ev.verdict === "unknown") unknownReasons.push(...ev.unknownReasons);
      } else {
        if (ev.verdict === "false") blockedBy.push(...ev.falseReasons);
        else if (ev.verdict === "unknown") unknownReasons.push(...ev.unknownReasons);
      }
    }

    let status;
    let showOnceExhausted = false;
    if (blockedBy.length) status = "blocked";
    else if (node.showOnce && !node.showOnceCurrentDialog && seen) { status = "seen"; showOnceExhausted = true; }
    else if (unselectableBy.length) status = "unselectable";
    else if (unknownReasons.length) status = "unknown";
    else status = "available";

    return { status, seen, showOnceExhausted, blockedBy, unselectableBy, unknownReasons, condEvals };
  }

  function compareDialogNode(node, saveA, saveB, refNames = {}) {
    if (!saveA && !saveB) return null;
    const primary = saveA || saveB;
    const a = saveA ? evaluateDialogNode(node, saveA, refNames) : null;
    const b = saveB ? evaluateDialogNode(node, saveB, refNames) : null;
    if (!a || !b) {
      const only = a || b;
      return { primary: only, a, b, diff: null, diffLabel: null };
    }
    let diff = null;
    let diffLabel = null;
    if (!a.seen && b.seen) {
      diff = "completed";
      diffLabel = "✓ пройдено";
    } else if ((a.status === "blocked" || a.status === "unselectable") && b.status === "available") {
      diff = "opened";
      diffLabel = "+ открылось";
    } else if (a.status === "available" && (b.status === "blocked" || b.status === "unselectable")) {
      diff = "closed";
      diffLabel = "− закрылось";
    } else if (a.status !== b.status) {
      diff = "changed";
      diffLabel = `${a.status} → ${b.status}`;
    }
    return { primary: b, a, b, diff, diffLabel };
  }

  function evaluateQuestEntity(kind, guid, save) {
    if (!save || !guid) return null;
    const g = guid.toLowerCase();
    if (kind === "quest") return save.quests?.[g] || "NotStarted";
    if (kind === "objective") return save.objectives?.[g] || "NotStarted";
    if (kind === "etude") return save.etudes?.[g] || "NotStarted";
    if (kind === "flag") return save.flags?.[g] !== undefined ? String(save.flags[g]) : "Locked";
    if (kind === "dialog") return save.dialogs?.[g] ? "Seen" : "NotSeen";
    return null;
  }

  const STATUS_LABELS = {
    available: "Доступно сейчас",
    seen: "Пройдено (ShowOnce)",
    blocked: "Заблокировано",
    unselectable: "Недоступно для выбора",
    unknown: "Неизвестно (?)",
  };

  window.StoryAtlasSave = {
    evalAtom,
    evalAst,
    evaluateDialogNode,
    compareDialogNode,
    evaluateQuestEntity,
    STATUS_LABELS,
  };
})();
