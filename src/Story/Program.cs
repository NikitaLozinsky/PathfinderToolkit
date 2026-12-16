using System.Text;
using System.Text.Json;
using PathfinderToolkit.Story;

Console.InputEncoding = new UTF8Encoding(false);
Console.OutputEncoding = new UTF8Encoding(false);

if (args.Length == 0)
{
    PrintUsage();
    return 2;
}

string cmd = args[0];
string? bpDir = Environment.GetEnvironmentVariable("WOTR_BLUEPRINTS");
string? cachePath = null;
string? savesDir = null;
string? outputPath = null;
string? actualGameVersion = null;
var positional = new List<string>();

for (int i = 1; i < args.Length; i++)
{
    if (args[i] == "--blueprints" && i + 1 < args.Length) bpDir = Path.GetFullPath(args[++i]);
    else if (args[i] == "--cache" && i + 1 < args.Length) cachePath = Path.GetFullPath(args[++i]);
    else if (args[i] == "--saves" && i + 1 < args.Length) savesDir = Path.GetFullPath(args[++i]);
    else if (args[i] == "--out" && i + 1 < args.Length) outputPath = Path.GetFullPath(args[++i]);
    else if (args[i] == "--game-version" && i + 1 < args.Length) actualGameVersion = args[++i];
    else positional.Add(args[i]);
}

try
{
    foreach (string? path in new[] { outputPath, cachePath })
    {
        if (path is null) continue;
        if (path.EndsWith(".zks", StringComparison.OrdinalIgnoreCase) ||
            positional.Any(input => string.Equals(Path.GetFullPath(input), path, StringComparison.OrdinalIgnoreCase)) ||
            (File.Exists(path) && File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint)))
            throw new InvalidDataException("Report and cache paths cannot overwrite saves, inputs or links.");
    }
    switch (cmd)
    {
        case "trace":
        {
            if (positional.Count < 1 || string.IsNullOrWhiteSpace(bpDir))
            {
                Console.Error.WriteLine("trace requires <answerGuid> and --blueprints (or WOTR_BLUEPRINTS)");
                return 2;
            }
            var idx = new BlueprintIndex(bpDir, cachePath);
            var tracer = new BranchTracer(idx);
            var map = tracer.TraceAnswer(positional[0]);
            EmitJson(map, outputPath);
            return 0;
        }
        case "rank":
        {
            if (positional.Count < 1 || string.IsNullOrWhiteSpace(savesDir))
            {
                Console.Error.WriteLine("rank requires <targetSpec.json> and --saves <dir>");
                return 2;
            }
            var spec = JsonSerializer.Deserialize<BranchTargetSpec>(File.ReadAllText(positional[0]))
                ?? throw new InvalidDataException("Invalid branch target spec JSON");
            var report = SaveRanker.RankDirectory(spec, savesDir);
            EmitJson(report, outputPath);
            return report.status == "ok" ? 0 : 1;
        }
        case "validate":
        {
            if (positional.Count < 1 || string.IsNullOrWhiteSpace(bpDir))
            {
                Console.Error.WriteLine("validate requires <recipe.json> and --blueprints (or WOTR_BLUEPRINTS) [--saves <dir>] [--game-version <ver>]");
                return 2;
            }
            var recipe = JsonSerializer.Deserialize<StoryRecipe>(File.ReadAllText(positional[0]))
                ?? throw new InvalidDataException("Invalid recipe JSON");
            var idx = new BlueprintIndex(bpDir, cachePath);
            var res = RecipeValidator.Validate(recipe, idx, savesDir, actualGameVersion);
            EmitJson(res, outputPath);
            return res.valid ? 0 : 1;
        }
        case "compare":
        {
            if (positional.Count < 2)
            {
                Console.Error.WriteLine("compare requires <saveA.zks> <saveB.zks> [--out <file>]");
                return 2;
            }
            var rep = SaveComparer.Compare(Path.GetFullPath(positional[0]), Path.GetFullPath(positional[1]));
            EmitJson(rep, outputPath);
            return rep.equal ? 0 : 1;
        }
        case "test":
            return SelfTest();
        default:
            PrintUsage();
            return 2;
    }
}
catch (Exception ex)
{
    Console.Error.WriteLine($"ERROR: {ex.Message}");
    return cmd == "compare" ? 2 : 1;
}

static void EmitJson(object obj, string? outPath)
{
    string json = JsonSerializer.Serialize(obj, StoryJson.Options);
    if (!string.IsNullOrWhiteSpace(outPath))
    {
        string? d = Path.GetDirectoryName(outPath);
        if (!string.IsNullOrEmpty(d)) Directory.CreateDirectory(d);
        File.WriteAllText(outPath, json);
    }
    Console.WriteLine(json);
}

static void PrintUsage()
{
    Console.Error.WriteLine("PathfinderStory trace <answerGuid> [--blueprints <dir>] [--cache <file>] [--out <file>]");
    Console.Error.WriteLine("PathfinderStory rank <spec.json> --saves <dir> [--out <file>]");
    Console.Error.WriteLine("PathfinderStory validate <recipe.json> [--blueprints <dir>] [--saves <dir>] [--game-version <version>] [--out <file>]");
    Console.Error.WriteLine("PathfinderStory compare <saveA.zks> <saveB.zks> [--out <file>] (0 equal, 1 different, 2 error)");
    Console.Error.WriteLine("PathfinderStory test");
}

static int SelfTest()
{
    string root = Path.Combine(Path.GetTempPath(), "pfkit-story-selftest-" + Guid.NewGuid().ToString("N"));
    string bpDir = Path.Combine(root, "bp");
    Directory.CreateDirectory(bpDir);
    try
    {
        // Minimal cyclic blueprint graph to verify cycle guard and unknown condition marking
        string gAns = "11111111111111111111111111111111";
        string gList = "22222222222222222222222222222222";
        string gEtudeA = "33333333333333333333333333333333";
        string gEtudeB = "44444444444444444444444444444444";
        string gGroup = "55555555555555555555555555555555";
        string gCamp = "66666666666666666666666666666666";
        string gObj = "77777777777777777777777777777777";

        File.WriteAllText(Path.Combine(bpDir, "Answer_Test.jbp"), $$"""
        {
          "AssetId": "{{gAns}}",
          "Data": {
            "$type": "df78945bb9f434e40b897758499cb714, BlueprintAnswer",
            "ParentAsset": "{{gList}}",
            "ShowConditions": {
              "Operation": "And",
              "Conditions": [
                { "$type": "ea981728db8a5f84888ecba390671a05, EtudeStatus", "Not": false, "m_Etude": "!bp_{{gEtudeA}}", "Playing": true },
                { "$type": "00000000000000000000000000000000, CustomCodeCondition", "Not": false }
              ]
            }
          }
        }
        """);
        File.WriteAllText(Path.Combine(bpDir, "AnswersList_Cycle.jbp"), $$"""
        {
          "AssetId": "{{gList}}",
          "Data": {
            "$type": "52ca6275d0a87bf428811a8c24d89de4, BlueprintAnswersList",
            "ParentAsset": "{{gAns}}",
            "Conditions": { "Operation": "And", "Conditions": [] }
          }
        }
        """);
        File.WriteAllText(Path.Combine(bpDir, "EtudeA.jbp"), $$"""
        {
          "AssetId": "{{gEtudeA}}",
          "Data": {
            "$type": "de1b6b4bab9b223478a7bc8835ca81d7, BlueprintEtude",
            "m_Parent": "!bp_{{gEtudeB}}",
            "m_ConflictingGroups": ["!bp_{{gGroup}}"],
            "Components": []
          }
        }
        """);
        File.WriteAllText(Path.Combine(bpDir, "EtudeB.jbp"), $$"""
        {
          "AssetId": "{{gEtudeB}}",
          "Data": {
            "$type": "de1b6b4bab9b223478a7bc8835ca81d7, BlueprintEtude",
            "m_Parent": "!bp_{{gEtudeA}}",
            "m_ConflictingGroups": ["!bp_{{gGroup}}"],
            "Components": []
          }
        }
        """);
        File.WriteAllText(Path.Combine(bpDir, "Campaign.jbp"), $"{{\"AssetId\":\"{gCamp}\",\"Data\":{{\"$type\":\"x, BlueprintCampaign\"}}}}");
        File.WriteAllText(Path.Combine(bpDir, "Objective.jbp"), $"{{\"AssetId\":\"{gObj}\",\"Data\":{{\"$type\":\"x, BlueprintQuestObjective\"}}}}");

        var idx = new BlueprintIndex(bpDir, worldOnlyFirst: false);
        var map = new BranchTracer(idx).TraceAnswer(gAns);
        if (map.cyclesDetected.Count < 2)
            throw new Exception("Expected both ancestry and etude cycles to be detected");
        if (map.unknownConditions.Count != 1)
            throw new Exception("Expected 1 unknown condition");

        // Recipe contradiction checks: conflicting etudes, conflicting objective, cycle
        var badRecipe = new StoryRecipe
        {
            schemaVersion = 1,
            id = "bad-1",
            gameVersion = "2.7.0x",
            campaign = gCamp,
            baseSave = new RecipeBaseSave { saveId = new string('A', 64) },
            targetAnswer = gAns,
            steps =
            [
                new RecipeStep { id = "s1", kind = "start_etude", guid = gEtudeA, dependsOn = ["s2"] },
                new RecipeStep { id = "s2", kind = "start_etude", guid = gEtudeB, dependsOn = ["s1"] },
                new RecipeStep { id = "s3", kind = "complete_objective", guid = gObj },
                new RecipeStep { id = "s4", kind = "fail_objective", guid = gObj }
            ]
        };
        var vr = RecipeValidator.Validate(badRecipe, idx, null);
        var codes = vr.issues.Select(i => i.code).ToHashSet();
        if (vr.valid || !codes.Contains("dependency_cycle") || !codes.Contains("conflicting_etudes") || !codes.Contains("conflicting_objective_outcome"))
            throw new Exception("Missing expected contradiction codes: " + string.Join(",", codes));

        Console.WriteLine("PASS story trace cycles, unknown marking, conflicting etudes, objective outcome, action cycles");
        return 0;
    }
    finally
    {
        try { Directory.Delete(root, true); } catch { /* ignore */ }
    }
}
