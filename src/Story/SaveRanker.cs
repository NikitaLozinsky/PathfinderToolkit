using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;

namespace PathfinderToolkit.Story;

public sealed class SaveSnapshot
{
    public string FileName { get; init; } = "";
    public string FullPath { get; init; } = "";
    public string Sha256 { get; init; } = "";
    public string Name { get; init; } = "";
    public string Type { get; init; } = "";
    public string Campaign { get; init; } = "";
    public string Area { get; init; } = "";
    public string GameSaveTime { get; init; } = "";
    public int CompatibilityVersion { get; init; }
    public int Chapter { get; init; }
    public Dictionary<string, string> EtudeSavedStates { get; } = new(StringComparer.OrdinalIgnoreCase);
    public Dictionary<string, (bool IsActive, bool CompletionInProgress, bool IsCompleted)> EtudeFacts { get; } = new(StringComparer.OrdinalIgnoreCase);
    public Dictionary<string, int> UnlockedFlags { get; } = new(StringComparer.OrdinalIgnoreCase);
    public Dictionary<string, string> Quests { get; } = new(StringComparer.OrdinalIgnoreCase);
    public Dictionary<string, string> Objectives { get; } = new(StringComparer.OrdinalIgnoreCase);
    public HashSet<string> SelectedAnswers { get; } = new(StringComparer.OrdinalIgnoreCase);
    public HashSet<string> ShownDialogs { get; } = new(StringComparer.OrdinalIgnoreCase);
    public HashSet<string> ShownCues { get; } = new(StringComparer.OrdinalIgnoreCase);
    public HashSet<string> VisitedAreas { get; } = new(StringComparer.OrdinalIgnoreCase);
}

public sealed class IrreversibleRule
{
    public string kind { get; set; } = ""; // "answer_selected" | "etude_completed" | "etude_started" | "quest_finished" | "objective_finished" | "flag_unlocked" | "min_chapter"
    public string? guid { get; set; }
    public int? minChapter { get; set; }
    public string? reason { get; set; }
}

public sealed class BranchTargetSpec
{
    public int schemaVersion { get; set; } = 1;
    public string campaign { get; set; } = "";
    public string? targetAnswerGuid { get; set; }
    public List<ConditionNode> requiredConditions { get; set; } = [];
    public List<ConditionNode> alternativeGroups { get; set; } = [];
    public List<ConditionNode> unknownConditions { get; set; } = [];
    public List<IrreversibleRule> irreversiblePoints { get; set; } = [];
}

public sealed class ConditionDiff
{
    public string kind { get; set; } = "";
    public string? targetGuid { get; set; }
    public string? targetName { get; set; }
    public bool not { get; set; }
    public string expected { get; set; } = "";
    public string actual { get; set; } = "";
}

public sealed class RankedSaveCandidate
{
    public string file { get; set; } = "";
    public string sha256 { get; set; } = "";
    public string name { get; set; } = "";
    public string campaign { get; set; } = "";
    public string area { get; set; } = "";
    public string gameSaveTime { get; set; } = "";
    public int chapter { get; set; }
    public int mismatchCount { get; set; }
    public int satisfiedCount { get; set; }
    public int unknownCount { get; set; }
    public bool exactMatch { get; set; }
    public List<ConditionDiff> diffs { get; set; } = [];
    public List<string> unknownConditions { get; set; } = [];
}

public sealed class ExcludedSaveInfo
{
    public string file { get; set; } = "";
    public string sha256 { get; set; } = "";
    public string name { get; set; } = "";
    public string reasonCode { get; set; } = "";
    public string reason { get; set; } = "";
}

public sealed class RankReport
{
    public string status { get; set; } = "ok"; // "ok" | "no_base_found"
    public string? reason { get; set; }
    public string campaign { get; set; } = "";
    public string? targetAnswerGuid { get; set; }
    public int scannedCount { get; set; }
    public List<RankedSaveCandidate> candidates { get; set; } = [];
    public List<ExcludedSaveInfo> excluded { get; set; } = [];
}

public static class SaveReader
{
    public static SaveSnapshot Read(string zksPath)
    {
        if (string.IsNullOrWhiteSpace(zksPath) || !File.Exists(zksPath))
            throw new FileNotFoundException($"Save file not found: {zksPath}");
        if ((File.GetAttributes(zksPath) & FileAttributes.ReparsePoint) != 0)
            throw new IOException($"Linked save file is not allowed: {zksPath}");

        using var fs = File.OpenRead(zksPath);
        string sha = Convert.ToHexString(SHA256.HashData(fs));
        fs.Position = 0;
        using var zip = new ZipArchive(fs, ZipArchiveMode.Read);
        if (zip.GetEntry("party.json") is null)
            throw new InvalidDataException("Missing party.json");
        var headerEntry = zip.GetEntry("header.json") ?? throw new InvalidDataException("Missing header.json");
        var playerEntry = zip.GetEntry("player.json") ?? throw new InvalidDataException("Missing player.json");
        if (headerEntry.Length <= 0 || headerEntry.Length > 2_097_152)
            throw new InvalidDataException("Invalid header.json size");
        if (playerEntry.Length <= 0 || playerEntry.Length > 134_217_728)
            throw new InvalidDataException("Invalid player.json size");

        using var hDoc = ReadEntryJson(headerEntry);
        var h = hDoc.RootElement;
        using var pDoc = ReadEntryJson(playerEntry);
        var p = pDoc.RootElement;
        if (string.IsNullOrWhiteSpace(GetStr(h, "GameId")) || string.IsNullOrWhiteSpace(GetStr(h, "Area")) ||
            !p.TryGetProperty("EtudesSystem", out var etudes) ||
            !etudes.TryGetProperty("m_EtudesData", out var states) || states.ValueKind != JsonValueKind.Array ||
            !p.TryGetProperty("m_QuestBook", out var quests) || !quests.TryGetProperty("Facts", out var questFacts) ||
            !questFacts.TryGetProperty("m_Facts", out var entries) || entries.ValueKind != JsonValueKind.Array ||
            !p.TryGetProperty("m_Dialog", out var dialog) || dialog.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("Missing WotR story data in header.json or player.json.");

        var snap = new SaveSnapshot
        {
            FileName = Path.GetFileName(zksPath),
            FullPath = Path.GetFullPath(zksPath),
            Sha256 = sha,
            Name = GetStr(h, "Name"),
            Type = GetStr(h, "Type"),
            Campaign = BlueprintIndex.NormalizeGuid(GetStr(h, "Campaign")),
            Area = BlueprintIndex.NormalizeGuid(GetStr(h, "Area")),
            GameSaveTime = GetStr(h, "GameSaveTime"),
            CompatibilityVersion = GetInt(h, "CompatibilityVersion"),
            Chapter = GetInt(p, "Chapter")
        };

        if (p.TryGetProperty("EtudesSystem", out var es) && es.ValueKind == JsonValueKind.Object)
        {
            if (es.TryGetProperty("m_EtudesData", out var ed) && ed.ValueKind == JsonValueKind.Array)
            {
                foreach (var kv in ed.EnumerateArray())
                {
                    string k = BlueprintIndex.NormalizeGuid(GetStr(kv, "Key"));
                    string v = GetStr(kv, "Value");
                    if (k.Length == 32 && v.Length > 0)
                        snap.EtudeSavedStates[k] = v;
                }
            }
            if (es.TryGetProperty("Facts", out var facts) && facts.ValueKind == JsonValueKind.Object &&
                facts.TryGetProperty("m_Facts", out var mf) && mf.ValueKind == JsonValueKind.Array)
            {
                foreach (var fact in mf.EnumerateArray())
                {
                    if (fact.ValueKind != JsonValueKind.Object) continue;
                    string bp = BlueprintIndex.NormalizeGuid(GetStr(fact, "Blueprint"));
                    if (bp.Length != 32) continue;
                    snap.EtudeFacts[bp] = (
                        GetBool(fact, "IsActive"),
                        GetBool(fact, "CompletionInProgress"),
                        GetBool(fact, "IsCompleted"));
                }
            }
        }

        if (p.TryGetProperty("m_UnlockableFlags", out var uf) && uf.ValueKind == JsonValueKind.Object &&
            uf.TryGetProperty("m_UnlockedFlags", out var arr) && arr.ValueKind == JsonValueKind.Array)
        {
            foreach (var kv in arr.EnumerateArray())
            {
                string k = BlueprintIndex.NormalizeGuid(GetStr(kv, "Key"));
                if (k.Length == 32 && kv.TryGetProperty("Value", out var val) && val.ValueKind == JsonValueKind.Number && val.TryGetInt32(out int iv))
                    snap.UnlockedFlags[k] = iv;
            }
        }

        if (p.TryGetProperty("m_QuestBook", out var qb) && qb.ValueKind == JsonValueKind.Object &&
            qb.TryGetProperty("Facts", out var qf) && qf.ValueKind == JsonValueKind.Object &&
            qf.TryGetProperty("m_Facts", out var qArr) && qArr.ValueKind == JsonValueKind.Array)
        {
            foreach (var item in qArr.EnumerateArray())
            {
                if (item.ValueKind != JsonValueKind.Object) continue;
                string bp = BlueprintIndex.NormalizeGuid(GetStr(item, "Blueprint"));
                string state = GetStr(item, "m_State");
                string type = GetStr(item, "$type");
                if (bp.Length == 32 && state.Length > 0)
                {
                    if (type.Contains("QuestObjective", StringComparison.Ordinal))
                        snap.Objectives[bp] = state;
                    else
                        snap.Quests[bp] = state;
                }
                if (item.TryGetProperty("PersistentObjectives", out var po) && po.ValueKind == JsonValueKind.Array)
                {
                    foreach (var obj in po.EnumerateArray())
                    {
                        if (obj.ValueKind != JsonValueKind.Object) continue;
                        string obp = BlueprintIndex.NormalizeGuid(GetStr(obj, "Blueprint"));
                        string ost = GetStr(obj, "m_State");
                        if (obp.Length == 32 && ost.Length > 0)
                            snap.Objectives[obp] = ost;
                    }
                }
            }
        }

        if (p.TryGetProperty("m_Dialog", out var dlg) && dlg.ValueKind == JsonValueKind.Object)
        {
            ReadGuidSet(dlg, "SelectedAnswers", snap.SelectedAnswers);
            ReadGuidSet(dlg, "ShownDialogs", snap.ShownDialogs);
            ReadGuidSet(dlg, "ShownCues", snap.ShownCues);
        }

        ReadGuidSet(p, "VisitedAreas", snap.VisitedAreas);
        return snap;
    }

    private static JsonDocument ReadEntryJson(ZipArchiveEntry entry)
    {
        using var reader = new StreamReader(entry.Open());
        return JsonDocument.Parse(reader.ReadToEnd());
    }

    private static void ReadGuidSet(JsonElement parent, string prop, HashSet<string> set)
    {
        if (!parent.TryGetProperty(prop, out var arr) || arr.ValueKind != JsonValueKind.Array) return;
        foreach (var item in arr.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String) continue;
            string g = BlueprintIndex.NormalizeGuid(item.GetString());
            if (g.Length == 32) set.Add(g);
        }
    }

    private static string GetStr(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";

    private static int GetInt(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetInt32(out int i) ? i : 0;

    private static bool GetBool(JsonElement el, string prop) =>
        el.TryGetProperty(prop, out var v) && v.ValueKind == JsonValueKind.True;
}

public static class SaveRanker
{
    public enum EvalOutcome { Satisfied, Mismatched, Unknown }

    public static RankReport RankDirectory(BranchTargetSpec spec, string savesDir)
    {
        if (!Directory.Exists(savesDir))
            throw new DirectoryNotFoundException($"Saves directory not found: {savesDir}");

        string expectedCampaign = BlueprintIndex.NormalizeGuid(spec.campaign);
        if (spec.schemaVersion != 1 || expectedCampaign.Length != 32 || !expectedCampaign.All(Uri.IsHexDigit))
            throw new InvalidDataException("Expected schemaVersion 1 and a campaign GUID.");
        foreach (var rule in spec.irreversiblePoints)
        {
            string guid = BlueprintIndex.NormalizeGuid(rule.guid);
            bool valid = rule.kind switch
            {
                "min_chapter" => rule.minChapter is >= 0,
                "answer_selected" or "etude_completed" or "etude_started" or "quest_finished" or
                "objective_finished" or "flag_unlocked" => guid.Length == 32 && guid.All(Uri.IsHexDigit),
                _ => false
            };
            if (!valid) throw new InvalidDataException($"Invalid irreversible point: {rule.kind}");
        }
        var report = new RankReport
        {
            campaign = expectedCampaign,
            targetAnswerGuid = spec.targetAnswerGuid is not null ? BlueprintIndex.NormalizeGuid(spec.targetAnswerGuid) : null
        };

        var files = Directory.GetFiles(savesDir, "*.zks", SearchOption.TopDirectoryOnly)
            .OrderBy(Path.GetFileName, StringComparer.OrdinalIgnoreCase)
            .ToList();
        report.scannedCount = files.Count;

        foreach (string file in files)
        {
            SaveSnapshot snap;
            try
            {
                snap = SaveReader.Read(file);
            }
            catch (Exception ex)
            {
                report.excluded.Add(new ExcludedSaveInfo
                {
                    file = Path.GetFileName(file),
                    reasonCode = "invalid_save",
                    reason = ex.Message
                });
                continue;
            }

            if (snap.Type != "Manual")
            {
                report.excluded.Add(new ExcludedSaveInfo
                {
                    file = snap.FileName, sha256 = snap.Sha256, name = snap.Name,
                    reasonCode = "not_manual", reason = "Only manual saves can be used as a story base."
                });
                continue;
            }
            if (snap.CompatibilityVersion != 2)
            {
                report.excluded.Add(new ExcludedSaveInfo
                {
                    file = snap.FileName,
                    sha256 = snap.Sha256,
                    name = snap.Name,
                    reasonCode = "incompatible_version",
                    reason = $"CompatibilityVersion={snap.CompatibilityVersion} (expected 2)"
                });
                continue;
            }

            if (expectedCampaign.Length == 32 && !string.Equals(snap.Campaign, expectedCampaign, StringComparison.OrdinalIgnoreCase))
            {
                report.excluded.Add(new ExcludedSaveInfo
                {
                    file = snap.FileName,
                    sha256 = snap.Sha256,
                    name = snap.Name,
                    reasonCode = "campaign_mismatch",
                    reason = $"Save campaign {snap.Campaign} != required {expectedCampaign}"
                });
                continue;
            }

            string? irreversibleHit = FindIrreversibleHit(snap, spec.irreversiblePoints);
            if (irreversibleHit is not null)
            {
                report.excluded.Add(new ExcludedSaveInfo
                {
                    file = snap.FileName,
                    sha256 = snap.Sha256,
                    name = snap.Name,
                    reasonCode = "past_irreversible_point",
                    reason = irreversibleHit
                });
                continue;
            }

            report.candidates.Add(EvaluateSave(snap, spec));
        }

        report.candidates = report.candidates
            .OrderBy(c => c.mismatchCount)
            .ThenBy(c => c.unknownCount)
            .ThenByDescending(c => ParseGameTimeTicks(c.gameSaveTime))
            .ThenBy(c => c.file, StringComparer.OrdinalIgnoreCase)
            .ToList();

        if (report.candidates.Count == 0)
        {
            report.status = "no_base_found";
            if (report.scannedCount == 0)
            {
                report.reason = "No .zks saves found in directory.";
            }
            else
            {
                var groups = report.excluded.GroupBy(e => e.reasonCode)
                    .Select(g => $"{g.Key}={g.Count()}");
                report.reason = "All scanned saves were excluded: " + string.Join(", ", groups);
            }
        }

        return report;
    }

    public static EvalOutcome EvaluateCondition(SaveSnapshot snap, ConditionNode node, out ConditionDiff? diff, out string? unknownText)
    {
        diff = null;
        unknownText = null;

        if (node.kind == "unknown")
        {
            unknownText = $"{node.sourceType}: {node.unknownReason ?? "unsupported condition"}";
            return EvalOutcome.Unknown;
        }

        if (node.kind == "group")
        {
            var children = node.children ?? [];
            if (children.Count == 0) return EvalOutcome.Satisfied;

            bool isOr = string.Equals(node.operation, "Or", StringComparison.OrdinalIgnoreCase);
            bool anyTrue = false;
            bool anyFalse = false;
            bool anyUnknown = false;
            ConditionDiff? firstDiff = null;
            string? firstUnknown = null;

            foreach (var child in children)
            {
                var r = EvaluateCondition(snap, child, out var cd, out var cu);
                if (r == EvalOutcome.Satisfied) anyTrue = true;
                else if (r == EvalOutcome.Mismatched) { anyFalse = true; firstDiff ??= cd; }
                else { anyUnknown = true; firstUnknown ??= cu; }
            }

            EvalOutcome raw;
            if (isOr)
            {
                if (anyTrue) raw = EvalOutcome.Satisfied;
                else if (anyUnknown) { raw = EvalOutcome.Unknown; unknownText = firstUnknown ?? "Or-group contains unknown condition"; }
                else { raw = EvalOutcome.Mismatched; diff = firstDiff ?? new ConditionDiff { kind = "group", expected = "Any Or branch satisfied", actual = "None satisfied" }; }
            }
            else
            {
                if (anyFalse) { raw = EvalOutcome.Mismatched; diff = firstDiff ?? new ConditionDiff { kind = "group", expected = "All And branches satisfied", actual = "At least one failed" }; }
                else if (anyUnknown) { raw = EvalOutcome.Unknown; unknownText = firstUnknown ?? "And-group contains unknown condition"; }
                else raw = EvalOutcome.Satisfied;
            }

            if (!node.not) return raw;
            if (raw == EvalOutcome.Unknown) { unknownText ??= "Negated unknown group"; return EvalOutcome.Unknown; }
            if (raw == EvalOutcome.Satisfied)
            {
                diff = new ConditionDiff
                {
                    kind = "group",
                    not = true,
                    expected = $"NOT ({node.operation})",
                    actual = "Group evaluated to true"
                };
                return EvalOutcome.Mismatched;
            }
            return EvalOutcome.Satisfied;
        }

        string guid = BlueprintIndex.NormalizeGuid(node.targetGuid);
        bool rawResult;
        string actualDesc;
        string expectedDesc;

        switch (node.kind)
        {
            case "etude_status":
                var allowed = new HashSet<string>(node.etudeStates ?? [], StringComparer.OrdinalIgnoreCase);
                actualDesc = DescribeEtudeState(snap, guid);
                rawResult = EvaluateEtudeStatus(snap, guid, allowed);
                expectedDesc = $"{(node.not ? "NOT " : "")}[{string.Join("|", allowed)}]";
                break;

            case "flag_unlocked":
                bool unlocked = snap.UnlockedFlags.TryGetValue(guid, out int fVal);
                actualDesc = unlocked ? $"Unlocked({fVal})" : "Locked";
                if (!unlocked)
                {
                    rawResult = false;
                }
                else if (node.flagValues is null || node.flagValues.Length == 0)
                {
                    rawResult = true;
                }
                else
                {
                    bool inList = node.flagValues.Contains(fVal);
                    rawResult = node.exceptSpecifiedValues == true ? !inList : inList;
                }
                expectedDesc = $"{(node.not ? "NOT " : "")}Unlocked" +
                    (node.flagValues is { Length: > 0 } ? $"({(node.exceptSpecifiedValues == true ? "except " : "")}{string.Join(",", node.flagValues)})" : "");
                break;

            case "flag_in_range":
                bool hasF = snap.UnlockedFlags.TryGetValue(guid, out int rVal);
                actualDesc = hasF ? $"Unlocked({rVal})" : "Locked";
                int min = node.minValue ?? int.MinValue;
                int max = node.maxValue ?? int.MaxValue;
                rawResult = hasF && rVal >= min && rVal <= max;
                expectedDesc = $"{(node.not ? "NOT " : "")}[{min}..{max}]";
                break;

            case "quest_status":
                string qActual = snap.Quests.TryGetValue(guid, out var qs) ? qs : "None";
                actualDesc = qActual;
                rawResult = string.Equals(qActual, node.questState, StringComparison.OrdinalIgnoreCase);
                expectedDesc = $"{(node.not ? "NOT " : "")}{node.questState}";
                break;

            case "objective_status":
                string oActual = snap.Objectives.TryGetValue(guid, out var os) ? os : "None";
                actualDesc = oActual;
                rawResult = string.Equals(oActual, node.questState, StringComparison.OrdinalIgnoreCase);
                expectedDesc = $"{(node.not ? "NOT " : "")}{node.questState}";
                break;

            case "answer_selected":
                bool sel = snap.SelectedAnswers.Contains(guid);
                actualDesc = sel ? "Selected" : "NotSelected";
                rawResult = sel;
                expectedDesc = node.not ? "NotSelected" : "Selected";
                break;

            case "dialog_seen":
                bool dSeen = snap.ShownDialogs.Contains(guid);
                actualDesc = dSeen ? "Seen" : "NotSeen";
                rawResult = dSeen;
                expectedDesc = node.not ? "NotSeen" : "Seen";
                break;

            case "cue_seen":
                bool cSeen = snap.ShownCues.Contains(guid);
                actualDesc = cSeen ? "Seen" : "NotSeen";
                rawResult = cSeen;
                expectedDesc = node.not ? "NotSeen" : "Seen";
                break;

            case "current_area_is":
                actualDesc = snap.Area;
                rawResult = string.Equals(snap.Area, guid, StringComparison.OrdinalIgnoreCase);
                expectedDesc = $"{(node.not ? "NOT " : "")}{guid}";
                break;

            case "area_visited":
                bool vis = snap.VisitedAreas.Contains(guid);
                actualDesc = vis ? "Visited" : "NotVisited";
                rawResult = vis;
                expectedDesc = node.not ? "NotVisited" : "Visited";
                break;

            default:
                unknownText = $"{node.sourceType}: unsupported kind '{node.kind}'";
                return EvalOutcome.Unknown;
        }

        bool effective = node.not ? !rawResult : rawResult;
        if (effective) return EvalOutcome.Satisfied;

        diff = new ConditionDiff
        {
            kind = node.kind,
            targetGuid = guid,
            targetName = node.targetName,
            not = node.not,
            expected = expectedDesc,
            actual = actualDesc
        };
        return EvalOutcome.Mismatched;
    }

    // Matches Kingmaker.Designers.EventConditionActionSystem.Conditions.EtudeStatus.CheckCondition()
    private static bool EvaluateEtudeStatus(SaveSnapshot snap, string guid, HashSet<string> allowed)
    {
        if (!snap.EtudeSavedStates.TryGetValue(guid, out var savedState))
            return allowed.Contains("NotStarted");

        if (savedState is "Completed" or "PreCompleted")
            return allowed.Contains("Completed");

        if (!snap.EtudeFacts.TryGetValue(guid, out var fact) || (!fact.IsActive && !fact.CompletionInProgress))
            return allowed.Contains("Started");

        if (fact.CompletionInProgress)
            return allowed.Contains("CompletionInProgress") || allowed.Contains("Started");

        if (fact.IsActive)
            return allowed.Contains("Playing") || allowed.Contains("Started");

        return false;
    }

    private static string DescribeEtudeState(SaveSnapshot snap, string guid)
    {
        if (!snap.EtudeSavedStates.TryGetValue(guid, out var savedState))
            return "NotStarted";
        if (savedState is "Completed" or "PreCompleted")
            return "Completed";
        if (!snap.EtudeFacts.TryGetValue(guid, out var fact) || (!fact.IsActive && !fact.CompletionInProgress))
            return "Started";
        if (fact.CompletionInProgress) return "CompletionInProgress";
        if (fact.IsActive) return "Playing";
        return savedState;
    }

    private static RankedSaveCandidate EvaluateSave(SaveSnapshot snap, BranchTargetSpec spec)
    {
        var cand = new RankedSaveCandidate
        {
            file = snap.FileName,
            sha256 = snap.Sha256,
            name = snap.Name,
            campaign = snap.Campaign,
            area = snap.Area,
            gameSaveTime = snap.GameSaveTime,
            chapter = snap.Chapter
        };

        foreach (var cond in spec.requiredConditions)
        {
            var r = EvaluateCondition(snap, cond, out var diff, out var unk);
            if (r == EvalOutcome.Satisfied) cand.satisfiedCount++;
            else if (r == EvalOutcome.Mismatched)
            {
                cand.mismatchCount++;
                if (diff is not null) cand.diffs.Add(diff);
            }
            else
            {
                cand.unknownCount++;
                cand.unknownConditions.Add(unk ?? $"{cond.sourceType}: unknown");
            }
        }

        foreach (var alt in spec.alternativeGroups)
        {
            var r = EvaluateCondition(snap, alt, out var diff, out var unk);
            if (r == EvalOutcome.Satisfied) cand.satisfiedCount++;
            else if (r == EvalOutcome.Mismatched)
            {
                cand.mismatchCount++;
                if (diff is not null) cand.diffs.Add(diff);
            }
            else
            {
                cand.unknownCount++;
                cand.unknownConditions.Add(unk ?? "Alternative Or-group contains unknown condition");
            }
        }

        foreach (var unkNode in spec.unknownConditions)
        {
            string label = $"{unkNode.sourceType}: {unkNode.unknownReason ?? "unknown"}";
            if (!cand.unknownConditions.Contains(label))
            {
                cand.unknownCount++;
                cand.unknownConditions.Add(label);
            }
        }

        // Unknown values never count as an exact match.
        cand.exactMatch = cand.mismatchCount == 0 && cand.unknownCount == 0;
        return cand;
    }

    private static string? FindIrreversibleHit(SaveSnapshot snap, List<IrreversibleRule> rules)
    {
        foreach (var rule in rules)
        {
            string g = BlueprintIndex.NormalizeGuid(rule.guid);
            bool triggered = rule.kind switch
            {
                "answer_selected" => g.Length == 32 && snap.SelectedAnswers.Contains(g),
                "etude_completed" => g.Length == 32 && snap.EtudeSavedStates.TryGetValue(g, out var st) && st is "Completed" or "PreCompleted",
                "etude_started" => g.Length == 32 && snap.EtudeSavedStates.ContainsKey(g),
                "quest_finished" => g.Length == 32 && snap.Quests.TryGetValue(g, out var qs) && qs is "Completed" or "Failed",
                "objective_finished" => g.Length == 32 && snap.Objectives.TryGetValue(g, out var os) && os is "Completed" or "Failed",
                "flag_unlocked" => g.Length == 32 && snap.UnlockedFlags.ContainsKey(g),
                "min_chapter" => rule.minChapter.HasValue && snap.Chapter >= rule.minChapter.Value,
                _ => false
            };

            if (triggered)
                return rule.reason ?? $"Irreversible point '{rule.kind}' ({rule.guid ?? rule.minChapter?.ToString()}) already passed";
        }
        return null;
    }

    private static long ParseGameTimeTicks(string timeStr) =>
        TimeSpan.TryParse(timeStr, out var ts) ? ts.Ticks : 0;
}
