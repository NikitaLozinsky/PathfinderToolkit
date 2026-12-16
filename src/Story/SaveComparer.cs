namespace PathfinderToolkit.Story;

public sealed class SaveComparisonReport
{
    public bool equal { get; set; }
    public string fileA { get; set; } = "";
    public string sha256A { get; set; } = "";
    public string fileB { get; set; } = "";
    public string sha256B { get; set; } = "";
    public string[] excludedVolatileFields { get; set; } =
    [
        "header.Name",
        "header.SystemSaveTime",
        "header.GameSaveTime",
        "player.RealTime",
        "player.GameTime",
        "Etude.AttachTime",
        "QuestObjective.m_ObjectiveStartTime",
        "Json.$id",
        "Entity.UniqueId",
        "Zip.EntryTimestamps"
    ];
    public int etudeCountA { get; set; }
    public int etudeCountB { get; set; }
    public int questCountA { get; set; }
    public int questCountB { get; set; }
    public int objectiveCountA { get; set; }
    public int objectiveCountB { get; set; }
    public int selectedAnswerCountA { get; set; }
    public int selectedAnswerCountB { get; set; }
    public List<string> questAndObjectiveDiffs { get; set; } = [];
    public List<string> diffs { get; set; } = [];
}

public static class SaveComparer
{
    public static SaveComparisonReport Compare(string pathA, string pathB)
    {
        var a = SaveReader.Read(pathA);
        var b = SaveReader.Read(pathB);

        var rep = new SaveComparisonReport
        {
            fileA = a.FileName,
            sha256A = a.Sha256,
            fileB = b.FileName,
            sha256B = b.Sha256,
            etudeCountA = a.EtudeSavedStates.Count,
            etudeCountB = b.EtudeSavedStates.Count,
            questCountA = a.Quests.Count,
            questCountB = b.Quests.Count,
            objectiveCountA = a.Objectives.Count,
            objectiveCountB = b.Objectives.Count,
            selectedAnswerCountA = a.SelectedAnswers.Count,
            selectedAnswerCountB = b.SelectedAnswers.Count
        };

        void CheckEq(string field, string? va, string? vb)
        {
            if (!string.Equals(va, vb, StringComparison.OrdinalIgnoreCase))
                rep.diffs.Add($"{field}: '{va}' != '{vb}'");
        }

        CheckEq("Campaign", a.Campaign, b.Campaign);
        CheckEq("Area", a.Area, b.Area);
        CheckEq("Chapter", a.Chapter.ToString(), b.Chapter.ToString());
        CheckEq("CompatibilityVersion", a.CompatibilityVersion.ToString(), b.CompatibilityVersion.ToString());

        CompareDict("EtudeState", a.EtudeSavedStates, b.EtudeSavedStates, rep.diffs);
        CompareEtudeFacts(a.EtudeFacts, b.EtudeFacts, rep.diffs);
        CompareIntDict("Flag", a.UnlockedFlags, b.UnlockedFlags, rep.diffs);
        CompareDict("Quest", a.Quests, b.Quests, rep.questAndObjectiveDiffs);
        CompareDict("Objective", a.Objectives, b.Objectives, rep.questAndObjectiveDiffs);
        rep.diffs.AddRange(rep.questAndObjectiveDiffs);
        CompareSet("SelectedAnswer", a.SelectedAnswers, b.SelectedAnswers, rep.diffs);
        CompareSet("ShownDialog", a.ShownDialogs, b.ShownDialogs, rep.diffs);
        CompareSet("ShownCue", a.ShownCues, b.ShownCues, rep.diffs);
        CompareSet("VisitedArea", a.VisitedAreas, b.VisitedAreas, rep.diffs);

        rep.equal = rep.diffs.Count == 0;
        return rep;
    }

    private static void CompareDict(string prefix, Dictionary<string, string> a, Dictionary<string, string> b, List<string> diffs)
    {
        var keys = new HashSet<string>(a.Keys, StringComparer.OrdinalIgnoreCase);
        keys.UnionWith(b.Keys);
        foreach (string k in keys.OrderBy(x => x, StringComparer.OrdinalIgnoreCase))
        {
            a.TryGetValue(k, out var va);
            b.TryGetValue(k, out var vb);
            if (!string.Equals(va, vb, StringComparison.OrdinalIgnoreCase))
                diffs.Add($"{prefix}[{k}]: '{va ?? "<missing>"}' != '{vb ?? "<missing>"}'");
        }
    }

    private static void CompareIntDict(string prefix, Dictionary<string, int> a, Dictionary<string, int> b, List<string> diffs)
    {
        var keys = new HashSet<string>(a.Keys, StringComparer.OrdinalIgnoreCase);
        keys.UnionWith(b.Keys);
        foreach (string k in keys.OrderBy(x => x, StringComparer.OrdinalIgnoreCase))
        {
            bool ha = a.TryGetValue(k, out int va);
            bool hb = b.TryGetValue(k, out int vb);
            if (ha != hb || (ha && va != vb))
                diffs.Add($"{prefix}[{k}]: '{(ha ? va.ToString() : "<locked>")}' != '{(hb ? vb.ToString() : "<locked>")}'");
        }
    }

    private static void CompareEtudeFacts(
        Dictionary<string, (bool IsActive, bool CompletionInProgress, bool IsCompleted)> a,
        Dictionary<string, (bool IsActive, bool CompletionInProgress, bool IsCompleted)> b,
        List<string> diffs)
    {
        var keys = new HashSet<string>(a.Keys, StringComparer.OrdinalIgnoreCase);
        keys.UnionWith(b.Keys);
        foreach (string k in keys.OrderBy(x => x, StringComparer.OrdinalIgnoreCase))
        {
            bool ha = a.TryGetValue(k, out var va);
            bool hb = b.TryGetValue(k, out var vb);
            if (ha != hb || va != vb)
                diffs.Add($"EtudeFact[{k}]: {(ha ? va.ToString() : "<none>")} != {(hb ? vb.ToString() : "<none>")}");
        }
    }

    private static void CompareSet(string prefix, HashSet<string> a, HashSet<string> b, List<string> diffs)
    {
        foreach (string x in a.Except(b, StringComparer.OrdinalIgnoreCase).OrderBy(s => s, StringComparer.OrdinalIgnoreCase))
            diffs.Add($"{prefix}: only in A ({x})");
        foreach (string x in b.Except(a, StringComparer.OrdinalIgnoreCase).OrderBy(s => s, StringComparer.OrdinalIgnoreCase))
            diffs.Add($"{prefix}: only in B ({x})");
    }
}
