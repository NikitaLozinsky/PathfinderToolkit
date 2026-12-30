using System.Security.Cryptography;
using System.Text.Json;

namespace PathfinderToolkit.Story;

public sealed class RecipeBaseSave
{
    public string saveId { get; set; } = "";
    public string? file { get; set; }
}

public sealed class RecipeStep
{
    public string id { get; set; } = "";
    public string kind { get; set; } = "";
    public string guid { get; set; } = "";
    public int? value { get; set; }
    public List<string> dependsOn { get; set; } = [];
    public string? description { get; set; }
}

public sealed class ExpectedChange
{
    public string kind { get; set; } = ""; // "etude_status" | "quest_status" | "objective_status" | "flag_unlocked" | "answer_selected"
    public string guid { get; set; } = "";
    public string? state { get; set; }
    public int? value { get; set; }
}

public sealed class StoryRecipe
{
    public int schemaVersion { get; set; } = 1;
    public string id { get; set; } = "";
    public string gameVersion { get; set; } = "";
    public string mode { get; set; } = "route";
    public string campaign { get; set; } = "";
    public RecipeBaseSave baseSave { get; set; } = new();
    public string targetAnswer { get; set; } = "";
    public bool expectedAvailable { get; set; } = true;
    public List<ConditionNode> preconditions { get; set; } = [];
    public List<RecipeStep> steps { get; set; } = [];
    public List<ExpectedChange> expectedChanges { get; set; } = [];
}

public sealed class RecipeIssue
{
    public string code { get; set; } = "";
    public string? stepId { get; set; }
    public string? guid { get; set; }
    public string message { get; set; } = "";
}

public sealed class RecipeValidationResult
{
    public bool valid { get; set; }
    public string recipeId { get; set; } = "";
    public string mode { get; set; } = "";
    public string? baseSaveSha256Before { get; set; }
    public string? baseSaveSha256After { get; set; }
    public bool baseCopyUnchanged { get; set; }
    public int stepCount { get; set; }
    public List<string> resolvedStepOrder { get; set; } = [];
    public List<RecipeIssue> issues { get; set; } = [];
}

public static class RecipeValidator
{
    private static readonly HashSet<string> AllowedStepKinds = new(StringComparer.Ordinal)
    {
        "start_etude", "complete_etude", "unstart_etude",
        "unlock_flag", "lock_flag", "set_flag",
        "start_quest", "complete_quest", "fail_quest",
        "start_objective", "complete_objective", "fail_objective",
        "select_answer", "enter_area"
    };

    public static RecipeValidationResult Validate(StoryRecipe recipe, BlueprintIndex index, string? savesDir, string? actualGameVersion = null)
    {
        var result = new RecipeValidationResult
        {
            recipeId = recipe.id,
            mode = recipe.mode,
            stepCount = recipe.steps.Count
        };

        // 1. Basic schema & required fields
        if (recipe.mode is not ("route" or "lab"))
            AddIssue(result, "invalid_mode", null, null, "Expected route or lab.");
        if (recipe.schemaVersion != 1)
            AddIssue(result, "invalid_schema", null, null, $"Unsupported schemaVersion={recipe.schemaVersion} (expected 1).");
        if (string.IsNullOrWhiteSpace(recipe.gameVersion))
            AddIssue(result, "invalid_schema", null, null, "Missing gameVersion.");
        else if (!string.IsNullOrWhiteSpace(actualGameVersion) &&
                 !string.Equals(recipe.gameVersion.Trim(), actualGameVersion.Trim(), StringComparison.OrdinalIgnoreCase))
            AddIssue(result, "game_version_mismatch", null, null,
                $"Recipe gameVersion '{recipe.gameVersion}' does not match running game version '{actualGameVersion}'.");

        string campaignGuid = BlueprintIndex.NormalizeGuid(recipe.campaign);
        if (campaignGuid.Length != 32)
            AddIssue(result, "invalid_schema", null, recipe.campaign, "campaign must be a 32-char hex GUID.");
        else if (index.Find(campaignGuid) is null)
            AddIssue(result, "unresolved_guid", null, campaignGuid, $"Campaign GUID not found in blueprints: {campaignGuid}");

        string answerGuid = BlueprintIndex.NormalizeGuid(recipe.targetAnswer);
        if (answerGuid.Length != 32)
            AddIssue(result, "invalid_schema", null, recipe.targetAnswer, "targetAnswer must be a 32-char hex GUID.");
        else if (index.Find(answerGuid) is null)
            AddIssue(result, "unresolved_guid", null, answerGuid, $"targetAnswer GUID not found in blueprints: {answerGuid}");

        // 2. Verify base save hash & campaign without mutating the copy
        string saveId = (recipe.baseSave?.saveId ?? "").Trim();
        if (saveId.Length != 64 || !saveId.All(c => (c >= '0' && c <= '9') || (c >= 'A' && c <= 'F')))
        {
            AddIssue(result, "invalid_schema", null, saveId, "baseSave.saveId must be a 64-char uppercase SHA256.");
        }
        else if (!string.IsNullOrWhiteSpace(savesDir))
        {
            string fileName = string.IsNullOrWhiteSpace(recipe.baseSave?.file) ? saveId + ".zks" : recipe.baseSave!.file!;
            string savePath = Path.Combine(savesDir, fileName);
            if (fileName != Path.GetFileName(fileName) || fileName.Contains(':') ||
                !fileName.EndsWith(".zks", StringComparison.OrdinalIgnoreCase) ||
                (File.Exists(savePath) && File.GetAttributes(savePath).HasFlag(FileAttributes.ReparsePoint)))
            {
                AddIssue(result, "invalid_base_file", null, saveId, "Expected a local .zks filename inside the save library.");
            }
            else if (!File.Exists(savePath))
            {
                AddIssue(result, "base_save_missing", null, saveId, $"Base save copy not found: {fileName}");
            }
            else
            {
                result.baseSaveSha256Before = ComputeSha256(savePath);
                if (!string.Equals(result.baseSaveSha256Before, saveId, StringComparison.Ordinal))
                {
                    AddIssue(result, "base_save_hash_mismatch", null, saveId,
                        $"Base save SHA256 mismatch: expected {saveId}, actual {result.baseSaveSha256Before}");
                }
                else
                {
                    try
                    {
                        var snap = SaveReader.Read(savePath);
                        if (snap.Type != "Manual" || snap.CompatibilityVersion != 2)
                            AddIssue(result, "incompatible_base_save", null, saveId, "Expected a manual WotR save with CompatibilityVersion 2.");
                        if (campaignGuid.Length == 32 && !string.Equals(snap.Campaign, campaignGuid, StringComparison.OrdinalIgnoreCase))
                        {
                            AddIssue(result, "base_save_campaign_mismatch", null, snap.Campaign,
                                $"Base save campaign {snap.Campaign} != recipe campaign {campaignGuid}");
                        }
                        foreach (var pre in recipe.preconditions)
                        {
                            var ev = SaveRanker.EvaluateCondition(snap, pre, out var diff, out var unk);
                            if (ev == SaveRanker.EvalOutcome.Mismatched)
                            {
                                AddIssue(result, "precondition_failed", null, pre.targetGuid,
                                    $"Base save fails precondition {pre.kind}: expected {diff?.expected}, actual {diff?.actual}");
                            }
                            else if (ev == SaveRanker.EvalOutcome.Unknown)
                            {
                                AddIssue(result, "precondition_unknown", null, pre.targetGuid,
                                    $"Precondition cannot be verified offline: {unk}");
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        AddIssue(result, "base_save_unreadable", null, saveId, ex.Message);
                    }
                }
                result.baseSaveSha256After = ComputeSha256(savePath);
                result.baseCopyUnchanged = string.Equals(result.baseSaveSha256Before, result.baseSaveSha256After, StringComparison.Ordinal);
                if (!result.baseCopyUnchanged)
                    AddIssue(result, "base_save_changed", null, saveId, "Base save changed during validation.");
            }
        }

        // 3. Validate steps: unique IDs, valid kinds, resolved GUIDs, dependencies, order, cycles
        var stepById = new Dictionary<string, RecipeStep>(StringComparer.Ordinal);
        var stepIndex = new Dictionary<string, int>(StringComparer.Ordinal);

        for (int i = 0; i < recipe.steps.Count; i++)
        {
            var s = recipe.steps[i];
            if (string.IsNullOrWhiteSpace(s.id))
            {
                AddIssue(result, "invalid_step", $"index:{i}", null, "Step id cannot be empty.");
                continue;
            }
            if (!stepById.TryAdd(s.id, s))
            {
                AddIssue(result, "duplicate_step_id", s.id, null, $"Duplicate step id: {s.id}");
            }
            else
            {
                stepIndex[s.id] = i;
            }

            if (s.kind == "mark_dialog_seen")
            {
                if (recipe.mode != "lab")
                    AddIssue(result, "lab_required", s.id, s.guid, "Synthetic dialog history requires lab mode.");
                if (index.Find(BlueprintIndex.NormalizeGuid(s.guid))?.TypeName != "BlueprintDialog")
                    AddIssue(result, "not_a_dialog", s.id, s.guid, "Expected a BlueprintDialog.");
            }
            else if (!AllowedStepKinds.Contains(s.kind))
                AddIssue(result, "invalid_step_kind", s.id, s.guid, $"Unknown step kind '{s.kind}' in step '{s.id}'.");

            string g = BlueprintIndex.NormalizeGuid(s.guid);
            if (g.Length != 32)
                AddIssue(result, "unresolved_guid", s.id, s.guid, $"Invalid GUID format in step '{s.id}': {s.guid}");
            else if (index.Find(g) is null)
                AddIssue(result, "unresolved_guid", s.id, g, $"GUID '{g}' in step '{s.id}' not found in blueprints.");
        }

        // Check preconditions and expectedChanges GUIDs
        foreach (var pre in recipe.preconditions)
        {
            if (!string.IsNullOrEmpty(pre.targetGuid))
            {
                string pg = BlueprintIndex.NormalizeGuid(pre.targetGuid);
                if (pg.Length != 32 || index.Find(pg) is null)
                    AddIssue(result, "unresolved_guid", null, pre.targetGuid, $"Unresolved precondition GUID: {pre.targetGuid}");
            }
        }
        foreach (var ch in recipe.expectedChanges)
        {
            string cg = BlueprintIndex.NormalizeGuid(ch.guid);
            if (cg.Length != 32 || index.Find(cg) is null)
                AddIssue(result, "unresolved_guid", null, ch.guid, $"Unresolved expectedChange GUID: {ch.guid}");
        }

        // Check dependency references and explicit ordering
        foreach (var s in recipe.steps)
        {
            if (!stepIndex.TryGetValue(s.id, out int myIdx)) continue;
            foreach (string dep in s.dependsOn)
            {
                if (!stepIndex.TryGetValue(dep, out int depIdx))
                {
                    AddIssue(result, "missing_dependency", s.id, null, $"Step '{s.id}' depends on unknown step '{dep}'.");
                }
                else if (dep == s.id)
                {
                    AddIssue(result, "dependency_cycle", s.id, null, $"Step '{s.id}' depends on itself.");
                }
                else if (depIdx > myIdx)
                {
                    AddIssue(result, "order_violation", s.id, null, $"Step '{s.id}' appears before its dependency '{dep}'.");
                }
            }
        }

        // Detect dependency cycles via DFS
        DetectCycles(recipe.steps, stepById, result);

        // 4. Semantic contradiction checks across steps
        CheckContradictions(recipe, index, result);

        if (result.issues.Count == 0)
            result.resolvedStepOrder = recipe.steps.Select(s => s.id).ToList();

        result.valid = result.issues.Count == 0;
        return result;
    }

    private static void DetectCycles(List<RecipeStep> steps, Dictionary<string, RecipeStep> map, RecipeValidationResult result)
    {
        var color = new Dictionary<string, int>(StringComparer.Ordinal); // 0=unvisited, 1=visiting, 2=done
        var stack = new List<string>();
        var reported = new HashSet<string>(StringComparer.Ordinal);

        void Dfs(string id)
        {
            color[id] = 1;
            stack.Add(id);
            if (map.TryGetValue(id, out var step))
            {
                foreach (string dep in step.dependsOn)
                {
                    if (!map.ContainsKey(dep) || dep == id) continue;
                    int c = color.GetValueOrDefault(dep, 0);
                    if (c == 1)
                    {
                        int start = stack.IndexOf(dep);
                        string chain = string.Join(" -> ", stack.Skip(start).Append(dep));
                        if (reported.Add(chain))
                            AddIssue(result, "dependency_cycle", id, null, $"Mandatory action cycle detected: {chain}");
                    }
                    else if (c == 0)
                    {
                        Dfs(dep);
                    }
                }
            }
            stack.RemoveAt(stack.Count - 1);
            color[id] = 2;
        }

        foreach (var s in steps)
        {
            if (!string.IsNullOrWhiteSpace(s.id) && color.GetValueOrDefault(s.id, 0) == 0)
                Dfs(s.id);
        }
    }

    private static void CheckContradictions(StoryRecipe recipe, BlueprintIndex index, RecipeValidationResult result)
    {
        // Track quest/objective success vs failure contradictions
        var objectiveOutcomes = new Dictionary<string, (string Kind, string StepId)>(StringComparer.OrdinalIgnoreCase);
        var questOutcomes = new Dictionary<string, (string Kind, string StepId)>(StringComparer.OrdinalIgnoreCase);
        var activeEtudes = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase); // etudeGuid -> stepId
        var activeConflictingGroups = new Dictionary<string, (string EtudeGuid, string StepId)>(StringComparer.OrdinalIgnoreCase);

        foreach (var s in recipe.steps)
        {
            string g = BlueprintIndex.NormalizeGuid(s.guid);
            if (g.Length != 32) continue;

            if (s.kind is "complete_objective" or "fail_objective")
            {
                if (objectiveOutcomes.TryGetValue(g, out var prev) && prev.Kind != s.kind)
                {
                    AddIssue(result, "conflicting_objective_outcome", s.id, g,
                        $"Objective '{g}' has both '{prev.Kind}' (step '{prev.StepId}') and '{s.kind}' (step '{s.id}').");
                }
                else
                {
                    objectiveOutcomes[g] = (s.kind, s.id);
                }
            }
            else if (s.kind is "complete_quest" or "fail_quest")
            {
                if (questOutcomes.TryGetValue(g, out var prev) && prev.Kind != s.kind)
                {
                    AddIssue(result, "conflicting_quest_outcome", s.id, g,
                        $"Quest '{g}' has both '{prev.Kind}' (step '{prev.StepId}') and '{s.kind}' (step '{s.id}').");
                }
                else
                {
                    questOutcomes[g] = (s.kind, s.id);
                }
            }
            else if (s.kind == "start_etude")
            {
                var groups = GetEtudeConflictingGroups(index, g);
                foreach (string grp in groups)
                {
                    if (activeConflictingGroups.TryGetValue(grp, out var holder) &&
                        !string.Equals(holder.EtudeGuid, g, StringComparison.OrdinalIgnoreCase))
                    {
                        AddIssue(result, "conflicting_etudes", s.id, g,
                            $"Etude '{g}' (step '{s.id}') conflicts with active etude '{holder.EtudeGuid}' (step '{holder.StepId}') on conflicting group '{grp}'.");
                    }
                    else
                    {
                        activeConflictingGroups[grp] = (g, s.id);
                    }
                }
                activeEtudes[g] = s.id;
            }
            else if (s.kind is "complete_etude" or "unstart_etude")
            {
                activeEtudes.Remove(g);
                foreach (string grp in GetEtudeConflictingGroups(index, g))
                {
                    if (activeConflictingGroups.TryGetValue(grp, out var holder) &&
                        string.Equals(holder.EtudeGuid, g, StringComparison.OrdinalIgnoreCase))
                    {
                        activeConflictingGroups.Remove(grp);
                    }
                }
            }
        }

        // Also check expectedChanges for direct contradictions (e.g., same objective Completed and Failed, or two conflicting etudes both Playing)
        var expObjectives = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        var expEtudeGroups = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var ch in recipe.expectedChanges)
        {
            string g = BlueprintIndex.NormalizeGuid(ch.guid);
            if (g.Length != 32) continue;

            if (ch.kind == "objective_status" && ch.state is "Completed" or "Failed")
            {
                if (expObjectives.TryGetValue(g, out var prev) && !string.Equals(prev, ch.state, StringComparison.OrdinalIgnoreCase))
                {
                    AddIssue(result, "conflicting_objective_outcome", null, g,
                        $"expectedChanges declares conflicting outcomes ({prev} and {ch.state}) for objective '{g}'.");
                }
                expObjectives[g] = ch.state;
            }
            else if (ch.kind == "etude_status" && ch.state is "Playing" or "Started")
            {
                foreach (string grp in GetEtudeConflictingGroups(index, g))
                {
                    if (expEtudeGroups.TryGetValue(grp, out var prevEtude) && !string.Equals(prevEtude, g, StringComparison.OrdinalIgnoreCase))
                    {
                        AddIssue(result, "conflicting_etudes", null, g,
                            $"expectedChanges requires incompatible etudes '{prevEtude}' and '{g}' active simultaneously (group '{grp}').");
                    }
                    expEtudeGroups[grp] = g;
                }
            }
        }
    }

    private static List<string> GetEtudeConflictingGroups(BlueprintIndex index, string etudeGuid)
    {
        var groups = new List<string>();
        if (!index.TryGetData(etudeGuid, out _, out var data)) return groups;
        if (data.TryGetProperty("m_ConflictingGroups", out var arr) && arr.ValueKind == JsonValueKind.Array)
        {
            foreach (var item in arr.EnumerateArray())
            {
                string g = BlueprintIndex.NormalizeGuid(item.GetString());
                if (g.Length == 32) groups.Add(g);
            }
        }
        return groups;
    }

    private static string ComputeSha256(string filePath)
    {
        using var fs = File.OpenRead(filePath);
        return Convert.ToHexString(SHA256.HashData(fs));
    }

    private static void AddIssue(RecipeValidationResult r, string code, string? stepId, string? guid, string msg)
    {
        r.issues.Add(new RecipeIssue { code = code, stepId = stepId, guid = guid, message = msg });
    }
}
