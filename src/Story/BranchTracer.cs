using System.Text.Json;

namespace PathfinderToolkit.Story;

public sealed class BranchTracer
{
    private readonly BlueprintIndex _index;

    public BranchTracer(BlueprintIndex index)
    {
        _index = index;
    }

    public BranchMap TraceAnswer(string rawAnswerGuid)
    {
        string answerGuid = BlueprintIndex.NormalizeGuid(rawAnswerGuid);
        if (!_index.TryGetData(answerGuid, out var entry, out var data) || entry is null)
            throw new InvalidOperationException($"Answer blueprint not found: {rawAnswerGuid}");

        var map = new BranchMap
        {
            answerGuid = entry.Guid,
            answerName = entry.Name,
            answerPath = entry.RelativePath
        };

        var visitedAncestry = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var etudeGuids = new Queue<string>();
        var seenEtudes = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        // 1. Walk ParentAsset chain up to BlueprintDialog with cycle protection
        string? currentGuid = entry.Guid;
        while (!string.IsNullOrEmpty(currentGuid))
        {
            if (!visitedAncestry.Add(currentGuid))
            {
                map.cyclesDetected.Add($"ancestry:{currentGuid}");
                if (map.ancestry.Count > 0)
                    map.ancestry[^1].cycleDetected = true;
                break;
            }

            if (!_index.TryGetData(currentGuid, out var curEntry, out var curData) || curEntry is null)
                break;

            var step = new ParentStep
            {
                guid = curEntry.Guid,
                name = curEntry.Name,
                type = curEntry.TypeName,
                path = curEntry.RelativePath,
                showOnce = GetBool(curData, "ShowOnce"),
                showOnceCurrentDialog = GetBool(curData, "ShowOnceCurrentDialog"),
                mythicRequirement = GetNonNoneString(curData, "MythicRequirement"),
                alignmentRequirement = GetNonNoneString(curData, "AlignmentRequirement")
            };

            if (curEntry.TypeName == "BlueprintDialog")
            {
                map.dialogGuid = curEntry.Guid;
                map.dialogName = curEntry.Name;
                map.dialogPath = curEntry.RelativePath;
            }

            CollectChecker(curData, "ShowConditions", curEntry, "ShowConditions", step.showConditions, map, etudeGuids, seenEtudes);
            CollectChecker(curData, "SelectConditions", curEntry, "SelectConditions", step.selectConditions, map, etudeGuids, seenEtudes);
            CollectChecker(curData, "Conditions", curEntry, "Conditions", step.nodeConditions, map, etudeGuids, seenEtudes);

            if (step.mythicRequirement is not null)
            {
                var u = new ConditionNode
                {
                    kind = "unknown",
                    sourceType = "MythicRequirement",
                    sourceNodeGuid = curEntry.Guid,
                    sourceNodeName = curEntry.Name,
                    slot = "MythicRequirement",
                    unknownReason = $"Code/character mythic requirement: {step.mythicRequirement}"
                };
                map.unknownConditions.Add(u);
            }
            if (step.alignmentRequirement is not null)
            {
                var u = new ConditionNode
                {
                    kind = "unknown",
                    sourceType = "AlignmentRequirement",
                    sourceNodeGuid = curEntry.Guid,
                    sourceNodeName = curEntry.Name,
                    slot = "AlignmentRequirement",
                    unknownReason = $"Code/character alignment requirement: {step.alignmentRequirement}"
                };
                map.unknownConditions.Add(u);
            }

            map.ancestry.Add(step);

            // Walk upward via ParentAsset
            string? parent = GetGuidProperty(curData, "ParentAsset");
            if (string.IsNullOrEmpty(parent) && curEntry.TypeName != "BlueprintDialog")
            {
                // Fallback: look for BlueprintDialog referencing this cue in FirstCue in the same folder
                string? folderPrefix = Path.GetDirectoryName(curEntry.RelativePath)?.Replace('\\', '/');
                var refs = _index.FindReferencesTo(curEntry.Guid, folderPrefix, 8);
                var dlg = refs.FirstOrDefault(r => r.TypeName == "BlueprintDialog");
                parent = dlg?.Guid;
            }
            currentGuid = parent;
        }

        // 2. Recursively trace referenced etudes (parent chain, ActivationCondition, conflicting groups, linked areas, triggers)
        var visitedEtudes = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        while (etudeGuids.Count > 0)
        {
            string eGuid = etudeGuids.Dequeue();
            if (!visitedEtudes.Add(eGuid))
                continue;

            if (!_index.TryGetData(eGuid, out var eEntry, out var eData) || eEntry is null)
                continue;

            var info = new EtudeInfo
            {
                guid = eEntry.Guid,
                name = eEntry.Name,
                path = eEntry.RelativePath
            };

            string? parentEtude = GetGuidProperty(eData, "m_Parent");
            if (!string.IsNullOrEmpty(parentEtude))
            {
                info.parentGuid = parentEtude;
                info.parentName = _index.Find(parentEtude)?.Name;
                if (IsEtudeParentCycle(eGuid, parentEtude))
                {
                    info.cycleDetected = true;
                    map.cyclesDetected.Add($"etude_parent:{eGuid}->{parentEtude}");
                }
                else if (seenEtudes.Add(parentEtude))
                {
                    etudeGuids.Enqueue(parentEtude);
                }
            }

            string? areaPart = GetGuidProperty(eData, "m_LinkedAreaPart");
            if (!string.IsNullOrEmpty(areaPart))
            {
                var areaEntry = _index.Find(areaPart);
                info.linkedAreaPartGuid = areaPart;
                info.linkedAreaPartName = areaEntry?.Name;
                info.linkedAreaPartPath = areaEntry?.RelativePath;
            }

            if (eData.TryGetProperty("m_ConflictingGroups", out var cg) && cg.ValueKind == JsonValueKind.Array)
            {
                foreach (var item in cg.EnumerateArray())
                {
                    string g = BlueprintIndex.NormalizeGuid(item.GetString());
                    if (g.Length == 32) info.conflictingGroups.Add(g);
                }
            }

            if (eData.TryGetProperty("Components", out var comps) && comps.ValueKind == JsonValueKind.Array)
            {
                foreach (var comp in comps.EnumerateArray())
                {
                    string compType = ExtractTypeName(comp);
                    if (!string.IsNullOrEmpty(compType))
                        info.triggerTypes.Add(compType);

                    if (compType.Contains("Trigger", StringComparison.OrdinalIgnoreCase) ||
                        compType.Contains("Area", StringComparison.OrdinalIgnoreCase) ||
                        compType.Contains("Dialog", StringComparison.OrdinalIgnoreCase))
                    {
                        map.locationTriggers.Add(new LocationTriggerInfo
                        {
                            sourceGuid = eEntry.Guid,
                            sourceName = eEntry.Name,
                            sourceType = eEntry.TypeName,
                            sourcePath = eEntry.RelativePath,
                            linkedAreaPartGuid = info.linkedAreaPartGuid,
                            linkedAreaPartName = info.linkedAreaPartName,
                            triggerKind = compType
                        });
                    }
                    if (compType.Contains("Delayed", StringComparison.OrdinalIgnoreCase))
                    {
                        map.unknownConditions.Add(new ConditionNode
                        {
                            kind = "unknown",
                            sourceType = compType,
                            sourceNodeGuid = eEntry.Guid,
                            sourceNodeName = eEntry.Name,
                            slot = "Components",
                            unknownReason = $"Delayed/timed etude action component: {compType}"
                        });
                    }
                }
            }

            if (eData.TryGetProperty("ActivationCondition", out var ac) && ac.ValueKind == JsonValueKind.Object)
            {
                var parsed = ParseChecker(ac, eEntry, "ActivationCondition", etudeGuids, seenEtudes);
                if (parsed is not null)
                {
                    info.activationConditions.Add(parsed);
                    CollectUnknownDescendants(parsed, map.unknownConditions);
                }
            }

            map.etudes.Add(info);
        }

        // 3. Locate etudes/triggers referencing the dialog (e.g., entering a location or starting companion dialog)
        if (!string.IsNullOrEmpty(map.dialogGuid))
        {
            var dialogRefs = _index.FindReferencesTo(map.dialogGuid, "blueprints/World/Etudes", 12);
            foreach (var r in dialogRefs)
            {
                string? linkedArea = null;
                string? linkedAreaName = null;
                if (_index.TryGetData(r.Guid, out _, out var rd))
                {
                    linkedArea = GetGuidProperty(rd, "m_LinkedAreaPart");
                    if (!string.IsNullOrEmpty(linkedArea))
                        linkedAreaName = _index.Find(linkedArea)?.Name;
                }
                map.locationTriggers.Add(new LocationTriggerInfo
                {
                    sourceGuid = r.Guid,
                    sourceName = r.Name,
                    sourceType = r.TypeName,
                    sourcePath = r.RelativePath,
                    linkedAreaPartGuid = linkedArea,
                    linkedAreaPartName = linkedAreaName,
                    triggerKind = "DialogReferenceInEtude"
                });
            }
        }

        BuildContrastExamples(map);
        return map;
    }

    private bool IsEtudeParentCycle(string startGuid, string firstParent)
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { startGuid };
        string? cur = firstParent;
        while (!string.IsNullOrEmpty(cur))
        {
            if (!seen.Add(cur)) return true;
            if (!_index.TryGetData(cur, out _, out var d)) return false;
            cur = GetGuidProperty(d, "m_Parent");
        }
        return false;
    }

    private void CollectChecker(
        JsonElement parentObj,
        string propertyName,
        BlueprintEntry owner,
        string slot,
        List<ConditionNode> stepList,
        BranchMap map,
        Queue<string> etudeQueue,
        HashSet<string> seenEtudes)
    {
        if (!parentObj.TryGetProperty(propertyName, out var checker) || checker.ValueKind != JsonValueKind.Object)
            return;
        var root = ParseChecker(checker, owner, slot, etudeQueue, seenEtudes);
        if (root is null) return;

        stepList.Add(root);

        // Classify top-level conditions into required (And) vs alternatives (Or) vs unknown
        if (root.kind == "group" && root.operation == "And" && !root.not && root.children is not null)
        {
            foreach (var child in root.children)
                ClassifyCondition(child, map);
        }
        else
        {
            ClassifyCondition(root, map);
        }
    }

    private static void ClassifyCondition(ConditionNode node, BranchMap map)
    {
        if (node.kind == "unknown")
        {
            map.unknownConditions.Add(node);
            return;
        }
        if (node.kind == "group" && node.operation == "Or" && !node.not)
        {
            map.alternativeGroups.Add(node);
            CollectUnknownDescendants(node, map.unknownConditions);
            return;
        }
        map.requiredConditions.Add(node);
        CollectUnknownDescendants(node, map.unknownConditions);
    }

    private static void CollectUnknownDescendants(ConditionNode node, List<ConditionNode> target)
    {
        if (node.children is null) return;
        foreach (var child in node.children)
        {
            if (child.kind == "unknown")
                target.Add(child);
            else
                CollectUnknownDescendants(child, target);
        }
    }

    private ConditionNode? ParseChecker(
        JsonElement checker,
        BlueprintEntry owner,
        string slot,
        Queue<string> etudeQueue,
        HashSet<string> seenEtudes)
    {
        if (!checker.TryGetProperty("Conditions", out var arr) || arr.ValueKind != JsonValueKind.Array || arr.GetArrayLength() == 0)
            return null;

        string op = checker.TryGetProperty("Operation", out var opEl) && opEl.ValueKind == JsonValueKind.String
            ? opEl.GetString() ?? "And"
            : "And";

        var children = new List<ConditionNode>();
        foreach (var item in arr.EnumerateArray())
        {
            children.Add(ParseCondition(item, owner, slot, etudeQueue, seenEtudes));
        }

        return new ConditionNode
        {
            kind = "group",
            sourceType = "ConditionsChecker",
            sourceNodeGuid = owner.Guid,
            sourceNodeName = owner.Name,
            slot = slot,
            operation = op,
            not = false,
            children = children
        };
    }

    private ConditionNode ParseCondition(
        JsonElement el,
        BlueprintEntry owner,
        string slot,
        Queue<string> etudeQueue,
        HashSet<string> seenEtudes)
    {
        string typeName = ExtractTypeName(el);
        bool not = GetBool(el, "Not");

        if (typeName == "OrAndLogic" && el.TryGetProperty("ConditionsChecker", out var inner))
        {
            var group = ParseChecker(inner, owner, slot, etudeQueue, seenEtudes) ?? new ConditionNode
            {
                kind = "group",
                sourceType = "OrAndLogic",
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                operation = "And",
                children = []
            };
            group.sourceType = "OrAndLogic";
            group.not = not;
            return group;
        }

        if (typeName == "EtudeStatus")
        {
            string? guid = GetGuidProperty(el, "m_Etude");
            var states = new List<string>();
            if (GetBool(el, "NotStarted")) states.Add("NotStarted");
            if (GetBool(el, "Started")) states.Add("Started");
            if (GetBool(el, "Playing")) states.Add("Playing");
            if (GetBool(el, "CompletionInProgress")) states.Add("CompletionInProgress");
            if (GetBool(el, "Completed")) states.Add("Completed");
            var target = _index.Find(guid);
            if (!string.IsNullOrEmpty(guid) && seenEtudes.Add(guid))
                etudeQueue.Enqueue(guid);
            return new ConditionNode
            {
                kind = "etude_status",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                etudeStates = states.ToArray()
            };
        }

        if (typeName == "FlagUnlocked")
        {
            string? guid = GetGuidProperty(el, "m_ConditionFlag");
            var target = _index.Find(guid);
            var vals = new List<int>();
            if (el.TryGetProperty("SpecifiedValues", out var sv) && sv.ValueKind == JsonValueKind.Array)
            {
                foreach (var v in sv.EnumerateArray())
                    if (v.ValueKind == JsonValueKind.Number && v.TryGetInt32(out int iv)) vals.Add(iv);
            }
            return new ConditionNode
            {
                kind = "flag_unlocked",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                exceptSpecifiedValues = GetBool(el, "ExceptSpecifiedValues"),
                flagValues = vals.Count > 0 ? vals.ToArray() : null
            };
        }

        if (typeName == "FlagInRange")
        {
            string? guid = GetGuidProperty(el, "m_Flag");
            var target = _index.Find(guid);
            return new ConditionNode
            {
                kind = "flag_in_range",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                minValue = GetInt(el, "MinValue"),
                maxValue = GetInt(el, "MaxValue")
            };
        }

        if (typeName == "QuestStatus")
        {
            string? guid = GetGuidProperty(el, "m_Quest");
            var target = _index.Find(guid);
            return new ConditionNode
            {
                kind = "quest_status",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                questState = GetString(el, "State")
            };
        }

        if (typeName == "ObjectiveStatus")
        {
            string? guid = GetGuidProperty(el, "m_QuestObjective");
            var target = _index.Find(guid);
            return new ConditionNode
            {
                kind = "objective_status",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                questState = GetString(el, "State")
            };
        }

        if (typeName == "AnswerSelected")
        {
            string? guid = GetGuidProperty(el, "m_Answer");
            bool currentDialog = GetBool(el, "CurrentDialog");
            var target = _index.Find(guid);
            if (currentDialog)
            {
                return new ConditionNode
                {
                    kind = "unknown",
                    sourceType = typeName,
                    sourceNodeGuid = owner.Guid,
                    sourceNodeName = owner.Name,
                    slot = slot,
                    not = not,
                    targetGuid = guid,
                    targetName = target?.Name,
                    targetPath = target?.RelativePath,
                    currentDialog = true,
                    unknownReason = "Depends on current active dialog session (CurrentDialog=true)."
                };
            }
            return new ConditionNode
            {
                kind = "answer_selected",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath,
                currentDialog = false
            };
        }

        if (typeName is "DialogSeen" or "CueSeen")
        {
            string? guid = GetGuidProperty(el, typeName == "DialogSeen" ? "m_Dialog" : "m_Cue");
            var target = _index.Find(guid);
            return new ConditionNode
            {
                kind = typeName == "DialogSeen" ? "dialog_seen" : "cue_seen",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath
            };
        }

        if (typeName is "CurrentAreaIs" or "AreaVisited")
        {
            string? guid = GetGuidProperty(el, "m_Area");
            var target = _index.Find(guid);
            return new ConditionNode
            {
                kind = typeName == "CurrentAreaIs" ? "current_area_is" : "area_visited",
                sourceType = typeName,
                sourceNodeGuid = owner.Guid,
                sourceNodeName = owner.Name,
                slot = slot,
                not = not,
                targetGuid = guid,
                targetName = target?.Name,
                targetPath = target?.RelativePath
            };
        }

        return new ConditionNode
        {
            kind = "unknown",
            sourceType = typeName,
            sourceNodeGuid = owner.Guid,
            sourceNodeName = owner.Name,
            slot = slot,
            not = not,
            unknownReason = $"Unsupported/runtime condition type: {typeName}"
        };
    }

    private static void BuildContrastExamples(BranchMap map)
    {
        var avail = new ExampleState
        {
            label = "available",
            answerAvailable = true,
            summary = "All required conditions satisfied (respecting Not) and at least one branch in each Or-group satisfied."
        };
        var blocked = new ExampleState
        {
            label = "blocked",
            answerAvailable = false,
            summary = "Same state except the primary required condition is inverted, hiding the answer."
        };

        void ApplyCondition(ConditionNode c, ExampleState s, bool satisfy)
        {
            bool effective = c.not ? !satisfy : satisfy;
            if (c.kind == "group" && c.children is not null && c.children.Count > 0)
            {
                if (c.operation == "Or")
                {
                    if (effective)
                        ApplyCondition(c.children[0], s, true);
                    else
                        foreach (var ch in c.children) ApplyCondition(ch, s, false);
                }
                else
                {
                    if (effective)
                        foreach (var ch in c.children) ApplyCondition(ch, s, true);
                    else
                        ApplyCondition(c.children[0], s, false);
                }
                return;
            }

            if (string.IsNullOrEmpty(c.targetGuid)) return;
            string key = c.targetName is not null ? $"{c.targetName} ({c.targetGuid})" : c.targetGuid;
            switch (c.kind)
            {
                case "etude_status":
                    string desired = c.etudeStates is { Length: > 0 } ? c.etudeStates[0] : "Playing";
                    s.etudes[key] = effective ? desired : (desired == "NotStarted" ? "Playing" : "NotStarted");
                    break;
                case "quest_status":
                    string qs = c.questState ?? "Started";
                    s.quests[key] = effective ? qs : (qs == "Completed" ? "Started" : "None");
                    break;
                case "objective_status":
                    string os = c.questState ?? "Started";
                    s.objectives[key] = effective ? os : (os == "Completed" ? "Started" : "None");
                    break;
                case "flag_unlocked":
                    int val = c.flagValues is { Length: > 0 } ? c.flagValues[0] : 0;
                    s.flags[key] = effective ? val : null;
                    break;
                case "flag_in_range":
                    s.flags[key] = effective ? (c.minValue ?? 0) : null;
                    break;
                case "answer_selected":
                    if (effective && !s.selectedAnswers.Contains(key)) s.selectedAnswers.Add(key);
                    break;
            }
        }

        foreach (var req in map.requiredConditions)
            ApplyCondition(req, avail, true);
        foreach (var alt in map.alternativeGroups)
            ApplyCondition(alt, avail, true);

        // Build blocked state: satisfy everything except flip the first required condition (or first alternative group)
        bool flipped = false;
        foreach (var req in map.requiredConditions)
        {
            if (!flipped)
            {
                ApplyCondition(req, blocked, false);
                blocked.summary = $"Required condition {req.sourceType} ({req.targetName ?? req.targetGuid}, not={req.not}) violated.";
                flipped = true;
            }
            else
            {
                ApplyCondition(req, blocked, true);
            }
        }
        foreach (var alt in map.alternativeGroups)
        {
            if (!flipped)
            {
                ApplyCondition(alt, blocked, false);
                blocked.summary = "None of the alternative Or-group conditions satisfied.";
                flipped = true;
            }
            else
            {
                ApplyCondition(alt, blocked, true);
            }
        }

        map.availableExample = avail;
        map.blockedExample = blocked;
    }

    private static string ExtractTypeName(JsonElement el)
    {
        if (!el.TryGetProperty("$type", out var t) || t.ValueKind != JsonValueKind.String)
            return "";
        string raw = t.GetString() ?? "";
        int comma = raw.IndexOf(',');
        return comma >= 0 ? raw[(comma + 1)..].Trim() : raw.Trim();
    }

    private static string? GetGuidProperty(JsonElement el, string prop)
    {
        if (!el.TryGetProperty(prop, out var v) || v.ValueKind != JsonValueKind.String)
            return null;
        string g = BlueprintIndex.NormalizeGuid(v.GetString());
        return g.Length == 32 ? g : null;
    }

    private static bool GetBool(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.True;

    private static int? GetInt(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetInt32(out int i) ? i : null;

    private static string? GetString(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

    private static string? GetNonNoneString(JsonElement el, string prop)
    {
        string? s = GetString(el, prop);
        return string.IsNullOrWhiteSpace(s) || s == "None" ? null : s;
    }
}
