using System.Collections.Immutable;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal sealed record RecipeStep(string id, string op, string? from = null, string? field = null,
    string? equals = null, object? expected = null);
internal sealed record Recipe(string id, int version, string adapter, string revision, ImmutableArray<RecipeStep> steps);
internal sealed record RecipePlan(Recipe recipe, string saveId, int timeoutSeconds)
{
    public string[] verifyAtRuntime => ["protocol", "build", "adapter", "isolated", "load", "inspect", "area_ready"];
    public string Fingerprint() => Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(this)));
}

internal sealed class RecipeCatalog(string repo)
{
    private const int MaxBytes = 65536;
    internal const int MaxTimeout = 600;
    private const int MaxTextLength = 128;

    private static long? Maximum(string? field) => field switch
    {
        "party.count" => int.MaxValue,
        "money" => long.MaxValue,
        _ => null
    };

    public static object Describe(Recipe recipe) => new
    {
        recipe.id, recipe.version, recipe.adapter, recipe.revision, recipe.steps,
        campaign = "main", saveType = "Manual", readOnly = true,
        timeoutSeconds = new { minimum = 1, maximum = MaxTimeout },
        parameters = recipe.steps.Where(s => s.equals != null).GroupBy(s => s.equals!)
            .ToDictionary(group => group.Key, group =>
                group.Min(s => Maximum(s.field)) is long max
                    ? (object)new { type = "integer", minimum = 0, maximum = max }
                    : new { type = "string", minLength = 1, maxLength = MaxTextLength, pattern = @"\S" })
    };
    private static void Require(bool valid, string code, string message)
    {
        if (!valid) throw new ToolkitErrorException(code, message);
    }

    private static void Fields(JsonElement obj, params string[] allowed)
    {
        Require(obj.ValueKind == JsonValueKind.Object, "invalid_type", "Expected a JSON object.");
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (var property in obj.EnumerateObject())
        {
            Require(names.Add(property.Name), "duplicate_field", property.Name);
            Require(allowed.Contains(property.Name), "unknown_field", property.Name);
        }
        foreach (string key in allowed)
            Require(names.Contains(key), "missing_field", key);
    }

    private static string Text(JsonElement obj, string key)
    {
        var value = obj.GetProperty(key);
        Require(value.ValueKind == JsonValueKind.String, "invalid_type", key);
        return value.GetString()!;
    }

    private static string Id(JsonElement obj, string key)
    {
        string id = PathGuard.ValidateIdentifier(Text(obj, key), key);
        Require(Regex.IsMatch(id, @"^[a-z][a-z0-9_-]{0,63}\z"), "invalid_id", id);
        return id;
    }

    private static long Number(JsonElement value, long min, long max, string key)
    {
        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out long n))
            throw new ToolkitErrorException("invalid_type", key);
        Require(n >= min && n <= max, "out_of_range", key);
        return n;
    }

    private static void Version(JsonElement obj) =>
        Require(Number(obj.GetProperty("version"), long.MinValue, long.MaxValue, "version") == 1,
            "unsupported_version", "Only recipe version 1 is supported.");

    private static Recipe Parse(byte[] raw)
    {
        using var doc = JsonDocument.Parse(raw);
        var obj = doc.RootElement;
        Fields(obj, "version", "id", "adapter", "steps");
        Version(obj);
        string id = Id(obj, "id");
        Require(id != "token", "reserved_id", id);
        Require(Text(obj, "adapter") == Wire.Wotr, "unsupported_adapter",
            "Recipe v1 requires WotR. Kingmaker is not supported yet.");
        var items = obj.GetProperty("steps");
        Require(items.ValueKind == JsonValueKind.Array && items.GetArrayLength() is >= 2 and <= 32,
            "invalid_steps", "Expected 2 to 32 steps.");
        var steps = ImmutableArray.CreateBuilder<RecipeStep>(items.GetArrayLength());
        var ids = new HashSet<string>();
        var snapshots = new HashSet<string>();
        var types = new Dictionary<string,bool>();
        foreach (var item in items.EnumerateArray())
        {
            Require(item.ValueKind == JsonValueKind.Object && item.TryGetProperty("op", out _), "invalid_step", "Missing op.");
            string op = Text(item, "op");
            Require(op is "inspect" or "assert", "unknown_operation", op);
            if (op == "inspect") Fields(item, "id", "op");
            else Fields(item, "id", "op", "from", "field", "equals");
            string step = Id(item, "id");
            Require(ids.Add(step), "duplicate_step", step);
            if (op == "inspect")
            {
                snapshots.Add(step);
                steps.Add(new(step, op));
                continue;
            }
            string source = Id(item, "from"), field = Text(item, "field"), key = Id(item, "equals");
            Require(snapshots.Contains(source), "unknown_snapshot", source);
            Require(field is "party.count" or "heroId" or "area" or "money", "unknown_field", field);
            bool numeric = Maximum(field).HasValue;
            Require(!types.TryGetValue(key, out var old) || old == numeric, "parameter_conflict", key);
            types[key] = numeric;
            steps.Add(new(step, op, source, field, key));
        }
        Require(types.Count > 0, "missing_assert", id);
        return new(id, 1, Wire.Wotr, Convert.ToHexString(SHA256.HashData(raw)), steps.MoveToImmutable());
    }

    public SortedDictionary<string,Recipe> List()
    {
        string dir = PathGuard.ResolveInside(repo, "artifacts", "recipes", "catalog");
        var items = new SortedDictionary<string,Recipe>(StringComparer.Ordinal);
        if (!Directory.Exists(dir)) return items;
        foreach (var path in Directory.EnumerateFiles(dir, "*.json").Order(StringComparer.Ordinal))
        {
            using var file = File.OpenRead(PathGuard.AssertLocalPath(path));
            Require(file.Length is > 0 and <= MaxBytes, "recipe_size", Path.GetFileName(path));
            byte[] raw = new byte[file.Length];
            file.ReadExactly(raw);
            var recipe = Parse(raw);
            Require(items.TryAdd(recipe.id, recipe), "duplicate_recipe", recipe.id);
        }
        return items;
    }

    public RecipePlan Preview(JsonElement request)
    {
        Require(System.Text.Encoding.UTF8.GetByteCount(request.GetRawText()) <= MaxBytes, "request_size", "64 KiB maximum.");
        Fields(request, "version", "recipeId", "revision", "saveId", "timeoutSeconds", "values");
        Version(request);
        string id = Id(request, "recipeId");
        string saveId = PathGuard.ValidateSaveId(Text(request, "saveId"));
        int timeout = (int)Number(request.GetProperty("timeoutSeconds"), 1, MaxTimeout, "timeoutSeconds");
        if (!List().TryGetValue(id, out var recipe)) throw new ToolkitErrorException("not_found", id);
        Require(Text(request, "revision") == recipe.revision, "revision_changed", id);
        var values = request.GetProperty("values");
        Fields(values, recipe.steps.Where(s => s.op == "assert").Select(s => s.equals!).Distinct().ToArray());
        var bound = recipe.steps.Select(s =>
        {
            if (s.equals is not string key) return s;
            if (Maximum(s.field) is long max)
                return s with { expected = Number(values.GetProperty(key), 0, max, key) };
            var text = Text(values, key);
            Require(text.Length <= MaxTextLength && !string.IsNullOrWhiteSpace(text), "invalid_id", key);
            return s with { expected = text };
        }).ToImmutableArray();
        foreach (string command in new[] { "load", "inspect" })
            Require(Wire.WotrCommands.Contains(command), "unsupported_operation", command);
        var path = PathGuard.ResolveInside(repo, "artifacts", "saves", saveId + ".zks");
        Require(ToolkitEngine.ReadSaveHeaderSummary(path, saveId, mainCampaignOnly: true) != null,
            "invalid_save", "Expected a verified manual WotR main campaign copy, compatibility version 2.");
        return new(recipe with { steps = bound }, saveId, timeout);
    }

    public RecipePlan Verify(JsonElement request, string fingerprint)
    {
        var current = Preview(request);
        Require(current.Fingerprint() == fingerprint, "plan_changed", "Plan or bindings changed after preview.");
        return current;
    }
}
