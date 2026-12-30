using System.Collections.Immutable;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal sealed record RecipeTargetMod(
    string modId,
    string assemblyName,
    string? expectedVersion = null,
    bool staticCheck = true,
    bool allowReview = false,
    bool checkLogs = true);

internal sealed record UnitSelector(
    string? role = null,
    string? instance = null,
    string? fromInstance = null,
    string? blueprintGuid = null,
    string? raceGuid = null,
    int? index = null);

internal sealed record UiSelector(
    string? name = null,
    string? namePrefix = null,
    string? path = null,
    string? component = null,
    bool? includeInactive = null,
    string? overlapWith = null,
    int? limit = null,
    int? index = null);

internal sealed record FieldRef(string from, string field);

internal sealed record RecipeStep(
    string id,
    string op,
    string? from = null,
    string? field = null,
    string? equals = null,
    object? expected = null,
    string? notEquals = null,
    object? notExpected = null,
    FieldRef? equalsRef = null,
    FieldRef? notEqualsRef = null,
    object? greaterThanValue = null,
    object? lessThanValue = null,
    FieldRef? greaterThanRef = null,
    FieldRef? lessThanRef = null,
    bool? nonEmpty = null,
    UnitSelector? selector = null,
    UiSelector? uiSelector = null,
    string? action = null,
    string? abilityGuid = null,
    string? abilityGuidParam = null,
    string? desiredState = null,
    string? modId = null,
    double? deltaX = null,
    double? deltaY = null,
    int? steps = null,
    double? normalizedPosition = null,
    string? groupType = null,
    bool? visible = null,
    string? unitRole = null,
    int? unitIndex = null,
    string? selectMethod = null,
    int? width = null,
    int? height = null,
    bool? restore = null,
    JsonElement? query = null,
    JsonElement? expect = null,
    string? afterSaveId = null);

internal sealed record Recipe(
    string id,
    int version,
    string adapter,
    string revision,
    ImmutableArray<RecipeStep> steps,
    RecipeTargetMod? targetMod = null,
    string? mode = null);

internal sealed record RecipePlan(Recipe recipe, string saveId, int timeoutSeconds)
{
    public string[] verifyAtRuntime
    {
        get
        {
            if (recipe.version == 1)
                return ["protocol", "build", "adapter", "isolated", "load", "inspect", "area_ready"];
            var list = new List<string> { "protocol", "build", "adapter", "isolated", "load", "area_ready" };
            if (recipe.targetMod != null) list.Add("mod_state");
            if (recipe.mode == "combat") list.Add("combat_state");
            if (recipe.steps.Any(s => s.op == "ability.use")) list.AddRange(["combat_trace", "ability.use"]);
            if (recipe.steps.Any(s => s.op == "inspect")) list.Add("inspect");
            if (recipe.steps.Any(s => s.op == "inspect_unit")) list.Add("unit_state");
            if (recipe.steps.Any(s => s.op == "inspect_ui")) list.Add("ui_probe");
            if (recipe.steps.Any(s => s.op is "act" or "screenshot" or "ui_act" or "mod_toggle")) list.Add("control");
            if (recipe.steps.Any(s => s.op == "save_and_reload")) list.Add("save");
            return list.ToArray();
        }
    }

    public string Fingerprint() => Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(this, ToolkitEngine.JsonOptions)));
}

internal sealed partial class RecipeCatalog(string repo)
{
    private const int MaxBytes = 65536;
    internal const int MaxTimeout = 600;
    internal const int MaxTimeoutV2 = 1200;
    private const int MaxTextLength = 128;

    private static readonly Regex Hex32Lower = new(@"\A[0-9a-f]{32}\z", RegexOptions.Compiled);
    private static readonly Regex ModIdPattern = new(@"\A[A-Za-z0-9._-]{1,64}\z", RegexOptions.Compiled);
    private static readonly Regex DllNamePattern = new(@"\A[A-Za-z0-9._-]{1,60}\.dll\z", RegexOptions.Compiled);
    private static readonly Regex VersionPattern = new(@"\A\d+(?:\.\d+){0,3}\z", RegexOptions.Compiled);

    private enum FieldKind { Int, Number, String, Bool, Guid }

    private static bool IsNumeric(FieldKind k) => k is FieldKind.Int or FieldKind.Number;

    private static long? Maximum(string? field) => field switch
    {
        "party.count" => int.MaxValue,
        "money" => long.MaxValue,
        "unit.portrait.smallSpriteId" or "unit.portrait.uiSpriteId" => int.MaxValue,
        "ui.matchedCount" or "ui.screenWidth" or "ui.screenHeight" or "ui.selectedUnitsCount"
            or "ui.first.siblingIndex" or "ui.first.childCount" or "ui.first.slotCount"
            or "ui.first.totalGraphics" or "ui.first.maskableTrue" or "ui.first.maskableFalse"
            or "ui_act.width" or "ui_act.height" => int.MaxValue,
        _ when field != null && (field.StartsWith("unit.buffs.iconId:", StringComparison.Ordinal) ||
                                 field.StartsWith("unit.abilities.iconId:", StringComparison.Ordinal)) => int.MaxValue,
        _ => null
    };

    private static long Minimum(string? field) => field switch
    {
        "party.count" or "money" or "ui.matchedCount" or "ui.screenWidth" or "ui.screenHeight"
            or "ui.selectedUnitsCount" or "ui.first.siblingIndex" or "ui.first.childCount"
            or "ui.first.slotCount" or "ui.first.totalGraphics" or "ui.first.maskableTrue"
            or "ui.first.maskableFalse" or "ui_act.width" or "ui_act.height" => 0,
        _ => int.MinValue
    };

    private static FieldKind ResolveFieldKind(string sourceKind, string field)
    {
        if (sourceKind == "inspect")
        {
            return field switch
            {
                "party.count" or "money" => FieldKind.Int,
                "heroId" or "area" => FieldKind.String,
                _ => throw new ToolkitErrorException("unknown_field", field)
            };
        }
        if (sourceKind == "act")
        {
            return field switch
            {
                "act.status" => FieldKind.String,
                "act.changed" or "act.isOn" or "act.hasBuff" => FieldKind.Bool,
                _ => throw new ToolkitErrorException("unknown_field", field)
            };
        }
        if (sourceKind == "ui_act")
        {
            return field switch
            {
                "ui_act.status" or "ui_act.selectedUnitId" or "ui_act.firstSelectedUnitId" => FieldKind.String,
                "ui_act.visibleState" => FieldKind.Bool,
                "ui_act.width" or "ui_act.height" => FieldKind.Int,
                _ => throw new ToolkitErrorException("unknown_field", field)
            };
        }
        if (sourceKind == "mod_toggle")
        {
            return field switch
            {
                "mod_toggle.status" => FieldKind.String,
                "mod_toggle.active" or "mod_toggle.enabled" or "mod_toggle.changed" => FieldKind.Bool,
                _ => throw new ToolkitErrorException("unknown_field", field)
            };
        }
        if (sourceKind == "ui")
        {
            return field switch
            {
                "ui.matchedCount" or "ui.screenWidth" or "ui.screenHeight" or "ui.selectedUnitsCount"
                    or "ui.first.siblingIndex" or "ui.first.childCount" or "ui.first.slotCount"
                    or "ui.first.totalGraphics" or "ui.first.maskableTrue" or "ui.first.maskableFalse" => FieldKind.Int,
                "ui.first.width" or "ui.first.height" or "ui.first.sizeDeltaX" or "ui.first.sizeDeltaY"
                    or "ui.first.anchoredX" or "ui.first.anchoredY" or "ui.first.screenX" or "ui.first.screenY"
                    or "ui.first.screenWidth" or "ui.first.screenHeight" or "ui.first.canvasScaleFactor"
                    or "ui.first.scrollVertical" or "ui.first.overlapArea" => FieldKind.Number,
                "ui.cursorResize" or "ui.fullScreen" or "ui.first.activeSelf" or "ui.first.activeInHierarchy"
                    or "ui.first.visibleState" or "ui.first.overlapsTarget" or "ui.first.scrollEnabled"
                    or "ui.first.scrollbarActive" => FieldKind.Bool,
                "ui.selectedUnitId" or "ui.firstSelectedUnitId" or "ui.first.name" or "ui.first.path"
                    or "ui.first.canvasRenderMode" or "ui.first.groupType" => FieldKind.String,
                _ => throw new ToolkitErrorException("unknown_field", field)
            };
        }
        if (sourceKind == "unit")
        {
            switch (field)
            {
                case "unit.found":
                case "unit.portrait.isCustom":
                case "unit.portrait.hasSmallSprite":
                case "unit.portrait.uiMatchesUnit":
                    return FieldKind.Bool;
                case "unit.instance":
                case "unit.guid":
                case "unit.originalGuid":
                case "unit.name":
                case "unit.role":
                case "unit.raceGuid":
                case "unit.portrait.id":
                case "unit.portrait.blueprintGuid":
                case "unit.portrait.customId":
                case "unit.portrait.smallSpriteName":
                case "unit.portrait.uiSpriteName":
                    return FieldKind.String;
                case "unit.portrait.smallSpriteId":
                case "unit.portrait.uiSpriteId":
                    return FieldKind.Int;
            }
            int colon = field.IndexOf(':');
            if (colon > 0)
            {
                string prefix = field[..colon];
                string guid = field[(colon + 1)..];
                Require(Hex32Lower.IsMatch(guid), "unknown_field", field);
                return prefix switch
                {
                    "unit.buffs.has" or "unit.buffs.iconCustom" or
                    "unit.abilities.has" or "unit.abilities.isOn" or "unit.abilities.isStarted" or
                    "unit.abilities.isAvailable" or "unit.abilities.iconCustom" => FieldKind.Bool,
                    "unit.buffs.iconName" or "unit.abilities.iconName" => FieldKind.String,
                    "unit.buffs.iconId" or "unit.abilities.iconId" => FieldKind.Int,
                    _ => throw new ToolkitErrorException("unknown_field", field)
                };
            }
        }
        throw new ToolkitErrorException("unknown_field", field);
    }

    private static Dictionary<string, object> DescribeParameters(Recipe recipe)
    {
        var map = new Dictionary<string, object>(StringComparer.Ordinal);
        var snapKinds = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var step in recipe.steps)
        {
            if (step.op == "level.read") map["after_save_id"] = new { type = "string", pattern = "^[A-F0-9]{64}$" };
            else if (step.op == "inspect") snapKinds[step.id] = "inspect";
            else if (step.op == "inspect_unit") snapKinds[step.id] = "unit";
            else if (step.op == "inspect_ui") snapKinds[step.id] = "ui";
            else if (step.op == "ui_act") snapKinds[step.id] = "ui_act";
            else if (step.op == "mod_toggle") snapKinds[step.id] = "mod_toggle";
            else if (step.op == "act")
            {
                snapKinds[step.id] = "act";
                if (step.abilityGuidParam != null)
                    map[step.abilityGuidParam] = new { type = "string", pattern = "^[0-9a-f]{32}$" };
            }
            else if (step.op == "assert")
            {
                string? paramKey = step.equals ?? step.notEquals;
                if (paramKey == null) continue;
                var kind = ResolveFieldKind(snapKinds[step.from!], step.field!);
                if (kind == FieldKind.Int)
                {
                    long max = Maximum(step.field) ?? int.MaxValue;
                    long min = Minimum(step.field);
                    if (map.TryGetValue(paramKey, out var prev) && prev is Dictionary<string, object> d)
                    {
                        d["maximum"] = Math.Min((long)d["maximum"], max);
                        d["minimum"] = Math.Max((long)d["minimum"], min);
                    }
                    else
                    {
                        map[paramKey] = new Dictionary<string, object> { ["type"] = "integer", ["minimum"] = min, ["maximum"] = max };
                    }
                }
                else if (kind == FieldKind.Number)
                {
                    map[paramKey] = new { type = "number" };
                }
                else if (kind == FieldKind.Bool)
                {
                    map[paramKey] = new { type = "boolean" };
                }
                else
                {
                    map[paramKey] = new { type = "string", minLength = 1, maxLength = MaxTextLength, pattern = @"\S" };
                }
            }
        }
        return map;
    }

    public static object Describe(Recipe recipe)
    {
        if (recipe.version == 1)
        {
            return new
            {
                recipe.id,
                recipe.version,
                recipe.adapter,
                recipe.revision,
                recipe.steps,
                campaign = "main",
                saveType = "Manual",
                readOnly = true,
                timeoutSeconds = new { minimum = 1, maximum = MaxTimeout },
                parameters = recipe.steps.Where(s => s.equals != null).GroupBy(s => s.equals!)
                    .ToDictionary(group => group.Key, group =>
                        group.Min(s => Maximum(s.field)) is long max
                            ? (object)new { type = "integer", minimum = 0, maximum = max }
                            : new { type = "string", minLength = 1, maxLength = MaxTextLength, pattern = @"\S" })
            };
        }

        bool usesControl = recipe.steps.Any(s => s.op is "act" or "screenshot" or "ui_act" or "mod_toggle");
        bool usesSaveAndReload = recipe.steps.Any(s => s.op == "save_and_reload");
        return new
        {
            recipe.id,
            recipe.version,
            recipe.adapter,
            recipe.revision,
            recipe.targetMod,
            recipe.mode,
            recipe.steps,
            campaign = "main",
            saveType = "Manual",
            readOnly = !usesControl && !usesSaveAndReload && !recipe.steps.Any(s => s.op == "ability.use"),
            usesControl,
            usesSaveAndReload,
            timeoutSeconds = new { minimum = 1, maximum = MaxTimeoutV2 },
            parameters = DescribeParameters(recipe)
        };
    }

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

    private static HashSet<string> FieldsFlexible(JsonElement obj, string[] required, string[] optional)
    {
        Require(obj.ValueKind == JsonValueKind.Object, "invalid_type", "Expected a JSON object.");
        var names = new HashSet<string>(StringComparer.Ordinal);
        var allowed = new HashSet<string>(required.Concat(optional), StringComparer.Ordinal);
        foreach (var property in obj.EnumerateObject())
        {
            Require(names.Add(property.Name), "duplicate_field", property.Name);
            Require(allowed.Contains(property.Name), "unknown_field", property.Name);
        }
        foreach (string key in required)
            Require(names.Contains(key), "missing_field", key);
        return names;
    }

    private static string Text(JsonElement obj, string key)
    {
        var value = obj.GetProperty(key);
        Require(value.ValueKind == JsonValueKind.String, "invalid_type", key);
        return value.GetString()!;
    }

    private static bool Bool(JsonElement obj, string key)
    {
        var value = obj.GetProperty(key);
        Require(value.ValueKind is JsonValueKind.True or JsonValueKind.False, "invalid_type", key);
        return value.GetBoolean();
    }

    private static string Id(JsonElement obj, string key)
    {
        string id = PathGuard.ValidateIdentifier(Text(obj, key), key);
        Require(Regex.IsMatch(id, @"^[a-z][a-z0-9_-]{0,63}\z"), "invalid_id", id);
        return id;
    }

    private static string Hex32(JsonElement obj, string key)
    {
        string value = Text(obj, key);
        Require(Hex32Lower.IsMatch(value), "invalid_guid", key);
        return value;
    }

    private static long Number(JsonElement value, long min, long max, string key)
    {
        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out long n))
            throw new ToolkitErrorException("invalid_type", key);
        Require(n >= min && n <= max, "out_of_range", key);
        return n;
    }

    private static double Real(JsonElement value, double min, double max, string key)
    {
        if (value.ValueKind != JsonValueKind.Number || !value.TryGetDouble(out double d) || !double.IsFinite(d))
            throw new ToolkitErrorException("invalid_type", key);
        Require(d >= min && d <= max, "out_of_range", key);
        return d;
    }

    private static int ReadVersion(JsonElement obj)
    {
        long v = Number(obj.GetProperty("version"), long.MinValue, long.MaxValue, "version");
        Require(v is 1 or 2, "unsupported_version", "Only recipe versions 1 and 2 are supported.");
        return (int)v;
    }

    private static object ParseLiteral(JsonElement value, FieldKind kind, string field, string key)
    {
        return kind switch
        {
            FieldKind.Int => Number(value, Minimum(field), Maximum(field) ?? int.MaxValue, key),
            FieldKind.Number => Real(value, -1e9, 1e9, key),
            FieldKind.Bool => value.ValueKind is JsonValueKind.True or JsonValueKind.False
                ? value.GetBoolean()
                : throw new ToolkitErrorException("invalid_type", key),
            FieldKind.Guid => value.ValueKind == JsonValueKind.String && Hex32Lower.IsMatch(value.GetString()!)
                ? value.GetString()!
                : throw new ToolkitErrorException("invalid_guid", key),
            _ => ParseNonEmptyText(value, key)
        };
    }

    private static string ParseNonEmptyText(JsonElement value, string key, int maxLen = MaxTextLength)
    {
        Require(value.ValueKind == JsonValueKind.String, "invalid_type", key);
        string text = value.GetString()!;
        Require(text.Length <= maxLen && !string.IsNullOrWhiteSpace(text), "invalid_id", key);
        return text;
    }

    private static UiSelector ParseUiSelector(JsonElement selEl, bool allowLimitAndOverlap)
    {
        string[] opt = allowLimitAndOverlap
            ? ["name", "namePrefix", "path", "component", "includeInactive", "overlapWith", "limit"]
            : ["name", "namePrefix", "path", "component", "index"];
        var names = FieldsFlexible(selEl, [], opt);
        string? name = names.Contains("name") ? ParseNonEmptyText(selEl.GetProperty("name"), "name") : null;
        string? namePrefix = names.Contains("namePrefix") ? ParseNonEmptyText(selEl.GetProperty("namePrefix"), "namePrefix") : null;
        string? path = names.Contains("path") ? ParseNonEmptyText(selEl.GetProperty("path"), "path", 256) : null;
        string? component = names.Contains("component") ? ParseNonEmptyText(selEl.GetProperty("component"), "component") : null;
        bool? includeInactive = names.Contains("includeInactive") ? Bool(selEl, "includeInactive") : null;
        string? overlapWith = names.Contains("overlapWith") ? ParseNonEmptyText(selEl.GetProperty("overlapWith"), "overlapWith") : null;
        int? limit = names.Contains("limit") ? (int)Number(selEl.GetProperty("limit"), 1, 32, "limit") : null;
        int? index = names.Contains("index") ? (int)Number(selEl.GetProperty("index"), 0, 31, "index") : null;
        Require(name != null || namePrefix != null || path != null || component != null,
            "invalid_selector", "UI selector must specify name, namePrefix, path, or component.");
        return new UiSelector(name, namePrefix, path, component, includeInactive, overlapWith, limit, index);
    }

    private static Recipe Parse(byte[] raw)
    {
        using var doc = JsonDocument.Parse(raw);
        var obj = doc.RootElement;
        Require(obj.ValueKind == JsonValueKind.Object && obj.TryGetProperty("version", out _), "missing_field", "version");
        int version = ReadVersion(obj);
        if (version == 1)
            return ParseV1(obj, raw);
        return ParseV2(obj, raw);
    }

    private static Recipe ParseV1(JsonElement obj, byte[] raw)
    {
        Fields(obj, "version", "id", "adapter", "steps");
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
        var types = new Dictionary<string, bool>();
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

    private static Recipe ParseV2(JsonElement obj, byte[] raw)
    {
        var topNames = FieldsFlexible(obj, ["version", "id", "adapter", "steps"], ["targetMod", "mode"]);
        string id = Id(obj, "id");
        Require(id != "token", "reserved_id", id);
        Require(Text(obj, "adapter") == Wire.Wotr, "unsupported_adapter", "Recipe v2 requires WotR.");

        RecipeTargetMod? targetMod = null;
        if (topNames.Contains("targetMod"))
        {
            var modEl = obj.GetProperty("targetMod");
            var modFields = FieldsFlexible(modEl, ["modId"], ["assemblyName", "expectedVersion", "staticCheck", "allowReview", "checkLogs"]);
            string modId = Text(modEl, "modId");
            Require(ModIdPattern.IsMatch(modId) && !modId.Contains(".."), "invalid_mod_id", modId);
            string assemblyName = modFields.Contains("assemblyName") ? Text(modEl, "assemblyName") : modId + ".dll";
            Require(DllNamePattern.IsMatch(assemblyName) && !assemblyName.Contains(".."), "invalid_assembly", assemblyName);
            string? expectedVersion = modFields.Contains("expectedVersion") ? Text(modEl, "expectedVersion") : null;
            if (expectedVersion != null) Require(VersionPattern.IsMatch(expectedVersion), "invalid_version", expectedVersion);
            bool staticCheck = !modFields.Contains("staticCheck") || Bool(modEl, "staticCheck");
            bool allowReview = modFields.Contains("allowReview") && Bool(modEl, "allowReview");
            bool checkLogs = !modFields.Contains("checkLogs") || Bool(modEl, "checkLogs");
            targetMod = new(modId, assemblyName, expectedVersion, staticCheck, allowReview, checkLogs);
        }

        var items = obj.GetProperty("steps");
        if (topNames.Contains("mode"))
        {
            Require(Text(obj, "mode") == "combat", "unsupported_mode", "Expected combat.");
            return new(id, 2, Wire.Wotr, Convert.ToHexString(SHA256.HashData(raw)), CombatSteps(items), targetMod, "combat");
        }
        Require(items.ValueKind == JsonValueKind.Array && items.GetArrayLength() is >= 2 and <= 64,
            "invalid_steps", "Expected 2 to 64 steps.");

        var steps = ImmutableArray.CreateBuilder<RecipeStep>(items.GetArrayLength());
        var ids = new HashSet<string>(StringComparer.Ordinal);
        var snapshots = new Dictionary<string, string>(StringComparer.Ordinal);
        var paramTypes = new Dictionary<string, FieldKind>(StringComparer.Ordinal);
        int assertCount = 0;
        int reloadCount = 0;

        foreach (var item in items.EnumerateArray())
        {
            Require(item.ValueKind == JsonValueKind.Object && item.TryGetProperty("op", out _), "invalid_step", "Missing op.");
            string op = Text(item, "op");
            Require(op is "inspect" or "inspect_unit" or "inspect_ui" or "act" or "ui_act" or "mod_toggle" or "screenshot" or "save_and_reload" or "assert",
                "unknown_operation", op);

            if (op == "inspect")
            {
                Fields(item, "id", "op");
                string step = Id(item, "id");
                Require(ids.Add(step), "duplicate_step", step);
                snapshots[step] = "inspect";
                steps.Add(new(step, op));
                continue;
            }
            if (op is "screenshot" or "save_and_reload")
            {
                Fields(item, "id", "op");
                string step = Id(item, "id");
                Require(ids.Add(step), "duplicate_step", step);
                if (op == "save_and_reload")
                {
                    reloadCount++;
                    Require(reloadCount <= 2, "too_many_reloads", "At most 2 save_and_reload steps are allowed.");
                }
                steps.Add(new(step, op));
                continue;
            }
            if (op == "inspect_unit")
            {
                Fields(item, "id", "op", "selector");
                string step = Id(item, "id");
                Require(ids.Add(step), "duplicate_step", step);
                var selEl = item.GetProperty("selector");
                var selNames = FieldsFlexible(selEl, [], ["role", "instance", "fromInstance", "blueprintGuid", "raceGuid", "index"]);
                string? role = selNames.Contains("role") ? Text(selEl, "role") : null;
                if (role != null) Require(role is "hero" or "party" or "companion" or "reserve" or "area", "invalid_selector", role);
                string? instance = selNames.Contains("instance") ? ParseNonEmptyText(selEl.GetProperty("instance"), "instance") : null;
                string? fromInstance = selNames.Contains("fromInstance") ? Id(selEl, "fromInstance") : null;
                if (fromInstance != null)
                {
                    Require(snapshots.TryGetValue(fromInstance, out var sk) && sk == "unit", "unknown_snapshot", fromInstance);
                    Require(instance == null, "invalid_selector", "Cannot specify both instance and fromInstance.");
                }
                string? bpGuid = selNames.Contains("blueprintGuid") ? Hex32(selEl, "blueprintGuid") : null;
                string? raceGuid = selNames.Contains("raceGuid") ? Hex32(selEl, "raceGuid") : null;
                int? index = selNames.Contains("index") ? (int)Number(selEl.GetProperty("index"), 0, 15, "index") : null;
                Require(role != null || instance != null || fromInstance != null || bpGuid != null || raceGuid != null,
                    "invalid_selector", "Selector must specify role, instance, fromInstance, blueprintGuid, or raceGuid.");
                snapshots[step] = "unit";
                steps.Add(new(step, op, selector: new UnitSelector(role, instance, fromInstance, bpGuid, raceGuid, index)));
                continue;
            }
            if (op == "inspect_ui")
            {
                Fields(item, "id", "op", "selector");
                string step = Id(item, "id");
                Require(ids.Add(step), "duplicate_step", step);
                var uiSel = ParseUiSelector(item.GetProperty("selector"), allowLimitAndOverlap: true);
                snapshots[step] = "ui";
                steps.Add(new(step, op, uiSelector: uiSel));
                continue;
            }
            if (op == "mod_toggle")
            {
                Fields(item, "id", "op", "modId", "desiredState");
                string step = Id(item, "id");
                Require(ids.Add(step), "duplicate_step", step);
                string modId = Text(item, "modId");
                Require(ModIdPattern.IsMatch(modId) && !modId.Contains("..") &&
                        !string.Equals(modId, "PathfinderBridge", StringComparison.OrdinalIgnoreCase), "invalid_mod_id", modId);
                string desiredState = Text(item, "desiredState");
                Require(desiredState is "on" or "off" or "toggle", "invalid_desired_state", desiredState);
                snapshots[step] = "mod_toggle";
                steps.Add(new(step, op, modId: modId, desiredState: desiredState));
                continue;
            }
            if (op == "ui_act")
            {
                Require(item.TryGetProperty("action", out _), "missing_field", "action");
                string action = Text(item, "action");
                Require(action is "drag" or "scroll" or "actionbar_group" or "select_unit" or "set_resolution", "unknown_action", action);
                string stepId = Id(item, "id");
                Require(ids.Add(stepId), "duplicate_step", stepId);
                snapshots[stepId] = "ui_act";
                if (action == "drag")
                {
                    var f = FieldsFlexible(item, ["id", "op", "action", "target", "deltaX", "deltaY"], ["steps"]);
                    var target = ParseUiSelector(item.GetProperty("target"), allowLimitAndOverlap: false);
                    double dx = Real(item.GetProperty("deltaX"), -2000, 2000, "deltaX");
                    double dy = Real(item.GetProperty("deltaY"), -2000, 2000, "deltaY");
                    int? st = f.Contains("steps") ? (int)Number(item.GetProperty("steps"), 1, 20, "steps") : null;
                    steps.Add(new(stepId, op, uiSelector: target, action: action, deltaX: dx, deltaY: dy, steps: st));
                }
                else if (action == "scroll")
                {
                    var f = FieldsFlexible(item, ["id", "op", "action", "target"], ["deltaX", "deltaY", "normalizedPosition"]);
                    var target = ParseUiSelector(item.GetProperty("target"), allowLimitAndOverlap: false);
                    double? dx = f.Contains("deltaX") ? Real(item.GetProperty("deltaX"), -2000, 2000, "deltaX") : null;
                    double? dy = f.Contains("deltaY") ? Real(item.GetProperty("deltaY"), -2000, 2000, "deltaY") : null;
                    double? np = f.Contains("normalizedPosition") ? Real(item.GetProperty("normalizedPosition"), 0, 1, "normalizedPosition") : null;
                    Require(dy.HasValue || np.HasValue, "invalid_step", "scroll requires deltaY or normalizedPosition.");
                    steps.Add(new(stepId, op, uiSelector: target, action: action, deltaX: dx, deltaY: dy, normalizedPosition: np));
                }
                else if (action == "actionbar_group")
                {
                    var f = FieldsFlexible(item, ["id", "op", "action", "groupType"], ["visible"]);
                    string gt = Text(item, "groupType");
                    Require(gt is "Spell" or "Ability" or "Item", "invalid_step", gt);
                    bool? vis = f.Contains("visible") ? Bool(item, "visible") : null;
                    steps.Add(new(stepId, op, action: action, groupType: gt, visible: vis));
                }
                else if (action == "select_unit")
                {
                    var f = FieldsFlexible(item, ["id", "op", "action"], ["from", "role", "index", "method"]);
                    string? from = f.Contains("from") ? Id(item, "from") : null;
                    if (from != null) Require(snapshots.TryGetValue(from, out var sk) && sk == "unit", "unknown_snapshot", from);
                    string? role = f.Contains("role") ? Text(item, "role") : null;
                    if (role != null) Require(role is "hero" or "party" or "companion", "invalid_selector", role);
                    Require(from != null || role != null, "invalid_step", "select_unit requires from or role.");
                    int? idx = f.Contains("index") ? (int)Number(item.GetProperty("index"), 0, 15, "index") : null;
                    string? method = f.Contains("method") ? Text(item, "method") : null;
                    if (method != null) Require(method is "world" or "portrait", "invalid_step", method);
                    steps.Add(new(stepId, op, from: from, action: action, unitRole: role, unitIndex: idx, selectMethod: method));
                }
                else // set_resolution
                {
                    var f = FieldsFlexible(item, ["id", "op", "action"], ["width", "height", "restore"]);
                    bool? restore = f.Contains("restore") ? Bool(item, "restore") : null;
                    int? w = f.Contains("width") ? (int)Number(item.GetProperty("width"), 800, 7680, "width") : null;
                    int? h = f.Contains("height") ? (int)Number(item.GetProperty("height"), 600, 4320, "height") : null;
                    Require(restore == true || (w.HasValue && h.HasValue), "invalid_step", "set_resolution requires width+height or restore=true.");
                    steps.Add(new(stepId, op, action: action, width: w, height: h, restore: restore));
                }
                continue;
            }
            if (op == "act")
            {
                Require(item.TryGetProperty("action", out _), "missing_field", "action");
                string action = Text(item, "action");
                Require(action is "ability_toggle" or "camera_focus" or "camera_reset", "unknown_action", action);
                if (action == "camera_reset")
                {
                    Fields(item, "id", "op", "action");
                    string step = Id(item, "id");
                    Require(ids.Add(step), "duplicate_step", step);
                    snapshots[step] = "act";
                    steps.Add(new(step, op, action: action));
                    continue;
                }
                if (action == "camera_focus")
                {
                    Fields(item, "id", "op", "action", "from");
                    string step = Id(item, "id");
                    Require(ids.Add(step), "duplicate_step", step);
                    string from = Id(item, "from");
                    Require(snapshots.TryGetValue(from, out var sk) && sk == "unit", "unknown_snapshot", from);
                    snapshots[step] = "act";
                    steps.Add(new(step, op, from: from, action: action));
                    continue;
                }
                // ability_toggle
                var actNames = FieldsFlexible(item, ["id", "op", "action", "from", "desiredState"], ["abilityGuid", "abilityGuidParam"]);
                string actStepId = Id(item, "id");
                Require(ids.Add(actStepId), "duplicate_step", actStepId);
                string fromUnit = Id(item, "from");
                Require(snapshots.TryGetValue(fromUnit, out var unitKind) && unitKind == "unit", "unknown_snapshot", fromUnit);
                string desiredState = Text(item, "desiredState");
                Require(desiredState is "on" or "off" or "toggle", "invalid_desired_state", desiredState);
                bool hasGuid = actNames.Contains("abilityGuid");
                bool hasGuidParam = actNames.Contains("abilityGuidParam");
                Require(hasGuid ^ hasGuidParam, "invalid_step", "Specify exactly one of abilityGuid or abilityGuidParam.");
                string? abilityGuid = hasGuid ? Hex32(item, "abilityGuid") : null;
                string? abilityGuidParam = hasGuidParam ? Id(item, "abilityGuidParam") : null;
                if (abilityGuidParam != null)
                {
                    Require(!paramTypes.TryGetValue(abilityGuidParam, out var oldKind) || oldKind == FieldKind.Guid,
                        "parameter_conflict", abilityGuidParam);
                    paramTypes[abilityGuidParam] = FieldKind.Guid;
                }
                snapshots[actStepId] = "act";
                steps.Add(new(actStepId, op, from: fromUnit, action: action, abilityGuid: abilityGuid,
                    abilityGuidParam: abilityGuidParam, desiredState: desiredState));
                continue;
            }
            // assert
            var assertNames = FieldsFlexible(item, ["id", "op", "from", "field"],
                ["equals", "equalsValue", "notEquals", "notEqualsValue", "equalsRef", "notEqualsRef",
                 "greaterThanValue", "lessThanValue", "greaterThanRef", "lessThanRef", "nonEmpty"]);
            string assertId = Id(item, "id");
            Require(ids.Add(assertId), "duplicate_step", assertId);
            string source = Id(item, "from");
            Require(snapshots.TryGetValue(source, out var sourceKind), "unknown_snapshot", source);
            string field = Text(item, "field");
            FieldKind fieldKind = ResolveFieldKind(sourceKind!, field);

            string[] comparators = ["equals", "equalsValue", "notEquals", "notEqualsValue", "equalsRef", "notEqualsRef",
                                    "greaterThanValue", "lessThanValue", "greaterThanRef", "lessThanRef", "nonEmpty"];
            var chosen = comparators.Where(assertNames.Contains).ToArray();
            Require(chosen.Length == 1, "invalid_step", "Assert step must specify exactly one comparator.");
            string cmp = chosen[0];

            string? eqParam = null, neqParam = null;
            object? expected = null, notExpected = null, gtVal = null, ltVal = null;
            FieldRef? eqRef = null, neqRef = null, gtRef = null, ltRef = null;
            bool? nonEmpty = null;

            switch (cmp)
            {
                case "equals":
                    eqParam = Id(item, "equals");
                    Require(!paramTypes.TryGetValue(eqParam, out var oldEq) || oldEq == fieldKind, "parameter_conflict", eqParam);
                    paramTypes[eqParam] = fieldKind;
                    break;
                case "notEquals":
                    neqParam = Id(item, "notEquals");
                    Require(!paramTypes.TryGetValue(neqParam, out var oldNeq) || oldNeq == fieldKind, "parameter_conflict", neqParam);
                    paramTypes[neqParam] = fieldKind;
                    break;
                case "equalsValue":
                    expected = ParseLiteral(item.GetProperty("equalsValue"), fieldKind, field, "equalsValue");
                    break;
                case "notEqualsValue":
                    notExpected = ParseLiteral(item.GetProperty("notEqualsValue"), fieldKind, field, "notEqualsValue");
                    break;
                case "greaterThanValue":
                    Require(IsNumeric(fieldKind), "invalid_type", "greaterThanValue requires a numeric field.");
                    gtVal = ParseLiteral(item.GetProperty("greaterThanValue"), fieldKind, field, "greaterThanValue");
                    break;
                case "lessThanValue":
                    Require(IsNumeric(fieldKind), "invalid_type", "lessThanValue requires a numeric field.");
                    ltVal = ParseLiteral(item.GetProperty("lessThanValue"), fieldKind, field, "lessThanValue");
                    break;
                case "equalsRef":
                case "notEqualsRef":
                case "greaterThanRef":
                case "lessThanRef":
                    var refEl = item.GetProperty(cmp);
                    Fields(refEl, "from", "field");
                    string refFrom = Id(refEl, "from");
                    Require(snapshots.TryGetValue(refFrom, out var refSourceKind), "unknown_snapshot", refFrom);
                    string refField = Text(refEl, "field");
                    FieldKind refKind = ResolveFieldKind(refSourceKind!, refField);
                    if (cmp is "greaterThanRef" or "lessThanRef")
                    {
                        Require(IsNumeric(fieldKind) && IsNumeric(refKind), "type_mismatch", $"{field} vs {refField}");
                    }
                    else
                    {
                        Require(refKind == fieldKind || (IsNumeric(fieldKind) && IsNumeric(refKind)), "type_mismatch", $"{field} vs {refField}");
                    }
                    var fref = new FieldRef(refFrom, refField);
                    if (cmp == "equalsRef") eqRef = fref;
                    else if (cmp == "notEqualsRef") neqRef = fref;
                    else if (cmp == "greaterThanRef") gtRef = fref;
                    else ltRef = fref;
                    break;
                case "nonEmpty":
                    Require(Bool(item, "nonEmpty"), "invalid_step", "nonEmpty must be true.");
                    Require(fieldKind == FieldKind.String, "invalid_type", "nonEmpty requires a string field.");
                    nonEmpty = true;
                    break;
            }

            assertCount++;
            steps.Add(new(assertId, op, from: source, field: field, equals: eqParam, expected: expected,
                notEquals: neqParam, notExpected: notExpected, equalsRef: eqRef, notEqualsRef: neqRef,
                greaterThanValue: gtVal, lessThanValue: ltVal, greaterThanRef: gtRef, lessThanRef: ltRef, nonEmpty: nonEmpty));
        }

        Require(assertCount > 0, "missing_assert", id);
        return new(id, 2, Wire.Wotr, Convert.ToHexString(SHA256.HashData(raw)), steps.MoveToImmutable(), targetMod);
    }

    public SortedDictionary<string, Recipe> List()
    {
        string dir = PathGuard.ResolveInside(repo, "artifacts", "recipes", "catalog");
        var items = new SortedDictionary<string, Recipe>(StringComparer.Ordinal);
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
        int reqVersion = ReadVersion(request);
        string id = Id(request, "recipeId");
        string saveId = PathGuard.ValidateSaveId(Text(request, "saveId"));
        if (!List().TryGetValue(id, out var recipe)) throw new ToolkitErrorException("not_found", id);
        Require(recipe.version == reqVersion, "unsupported_version", $"Recipe '{id}' is version {recipe.version}, request asked for {reqVersion}.");
        int maxTimeout = reqVersion == 1 ? MaxTimeout : MaxTimeoutV2;
        int timeout = (int)Number(request.GetProperty("timeoutSeconds"), 1, maxTimeout, "timeoutSeconds");
        Require(Text(request, "revision") == recipe.revision, "revision_changed", id);
        var values = request.GetProperty("values");

        var paramKeys = new List<string>();
        foreach (var s in recipe.steps)
        {
            if (s.equals != null) paramKeys.Add(s.equals);
            if (s.notEquals != null) paramKeys.Add(s.notEquals);
            if (s.abilityGuidParam != null) paramKeys.Add(s.abilityGuidParam);
            if (s.op == "level.read") paramKeys.Add("after_save_id");
        }
        Fields(values, paramKeys.Distinct(StringComparer.Ordinal).ToArray());

        var snapKinds = new Dictionary<string, string>(StringComparer.Ordinal);
        var bound = recipe.steps.Select(s =>
        {
            if (s.op == "level.read")
            {
                string after = PathGuard.ValidateSaveId(Text(values, "after_save_id"));
                string copy = PathGuard.ResolveInside(repo, "artifacts", "saves", after + ".zks");
                Require(after != saveId && ToolkitEngine.ReadSaveHeaderSummary(copy, after, mainCampaignOnly:true) != null,
                    "invalid_save", "Expected a different verified post-level WotR copy.");
                return s with { afterSaveId = after };
            }
            if (s.op == "inspect") { snapKinds[s.id] = "inspect"; return s; }
            if (s.op == "inspect_unit") { snapKinds[s.id] = "unit"; return s; }
            if (s.op == "inspect_ui") { snapKinds[s.id] = "ui"; return s; }
            if (s.op == "ui_act") { snapKinds[s.id] = "ui_act"; return s; }
            if (s.op == "mod_toggle") { snapKinds[s.id] = "mod_toggle"; return s; }
            if (s.op == "act")
            {
                snapKinds[s.id] = "act";
                if (s.abilityGuidParam is string gk)
                {
                    var guid = (string)ParseLiteral(values.GetProperty(gk), FieldKind.Guid, "abilityGuid", gk);
                    return s with { abilityGuid = guid };
                }
                return s;
            }
            if (s.op != "assert") return s;

            var kind = ResolveFieldKind(snapKinds[s.from!], s.field!);
            if (s.equals is string eqKey)
                return s with { expected = ParseLiteral(values.GetProperty(eqKey), kind, s.field!, eqKey) };
            if (s.notEquals is string neqKey)
                return s with { notExpected = ParseLiteral(values.GetProperty(neqKey), kind, s.field!, neqKey) };
            return s;
        }).ToImmutableArray();

        var plan = new RecipePlan(recipe with { steps = bound }, saveId, timeout);
        foreach (string command in plan.verifyAtRuntime)
        {
            if (command is "protocol" or "build" or "adapter" or "isolated" or "area_ready") continue;
            Require(Wire.WotrCommands.Contains(command), "unsupported_operation", command);
        }

        var path = PathGuard.ResolveInside(repo, "artifacts", "saves", saveId + ".zks");
        Require(ToolkitEngine.ReadSaveHeaderSummary(path, saveId, mainCampaignOnly: true) != null,
            "invalid_save", "Expected a verified manual WotR main campaign copy, compatibility version 2.");
        return plan;
    }

    public RecipePlan Verify(JsonElement request, string fingerprint)
    {
        var current = Preview(request);
        Require(current.Fingerprint() == fingerprint, "plan_changed", "Plan or bindings changed after preview.");
        return current;
    }
}
