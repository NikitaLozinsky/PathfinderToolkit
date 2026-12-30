using System.Collections.Immutable;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal sealed partial class RecipeCatalog
{
    // A combat plan always owns a fresh process. Do not mix writes, control and read-recipe steps.
    private static ImmutableArray<RecipeStep> CombatSteps(JsonElement items)
    {
        Require(items.ValueKind == JsonValueKind.Array && items.GetArrayLength() == 2,
            "invalid_steps", "Expected one trial and one verification.");
        var first = items[0];
        var last = items[1];
        Fields(first, "id", "op", "query");
        Fields(last, "id", "op", "expect");
        string trialId = Id(first, "id"), verifyId = Id(last, "id");
        string op = Text(first, "op");
        Require(trialId != verifyId && op is "ability.use" or "level.read" && Text(last, "op") == "verify",
            "invalid_combat_order", "Expected ability.use or level.read followed by verify.");
        var query = first.GetProperty("query");
        var spec = last.GetProperty("expect");
        Require(spec.ValueKind == JsonValueKind.Object && spec.TryGetProperty("kind", out _), "invalid_combat_check", "kind");
        string kind = Text(spec, "kind");
        Require(op == "level.read" ? kind == "level" : kind is "fire" or "buff", "invalid_combat_check", kind);
        if (kind == "level")
        {
            FieldsFlexible(query, ["actorGuid"], ["actor"]);
            FieldsFlexible(spec, ["kind","classGuid","archetypes","level","grant","progression","prior"], ["excluded"]);
            Number(spec.GetProperty("level"), 2, 40, "level");
            foreach (string key in new[]{"classGuid","grant","progression","excluded"})
                if (spec.TryGetProperty(key, out _)) Hex32(spec, key);
            foreach (string key in new[]{"archetypes","prior"})
            {
                var ids = spec.GetProperty(key);
                Require(ids.ValueKind == JsonValueKind.Array && ids.GetArrayLength() <= 64 &&
                    ids.EnumerateArray().All(v=>v.ValueKind == JsonValueKind.String && Hex32Lower.IsMatch(v.GetString()!)) &&
                    ids.EnumerateArray().Select(v=>v.GetString()).Distinct().Count() == ids.GetArrayLength(), "invalid_guids", key);
            }
        }
        else
        {
            if (kind == "buff")
            {
                FieldsFlexible(query, ["actorGuid","ability"], ["actor","variant"]);
                Fields(spec, "kind","buff","seconds","rank","descriptor","stacking","bonus","resource");
                Hex32(spec, "buff");
                Real(spec.GetProperty("seconds"), 0.1, 30, "seconds");
                Number(spec.GetProperty("rank"), 1, 100, "rank");
                Number(spec.GetProperty("bonus"), 0, 1000, "bonus");
                Require(Text(spec,"stacking") == "highest" && Text(spec,"descriptor") == "Insight",
                    "unsupported_bonus", "Only highest positive Insight to attack is supported.");
            }
            else
            {
                FieldsFlexible(query, ["actorGuid","targetGuid","neighbor","ability","book","meta"],
                    ["actor","target","variant","fromAbility"]);
                FieldsFlexible(spec, ["kind","casterLevel","saveType","spellResistance","difficulty","parts","requireDamage","resource"],
                    ["tempBuff"]);
                if (spec.TryGetProperty("tempBuff", out _)) Hex32(spec, "tempBuff");
                Number(spec.GetProperty("casterLevel"), 1, 100, "casterLevel");
                Require(Text(spec,"saveType") is "None" or "Reflex", "unsupported_save", "saveType");
                Bool(spec,"spellResistance");
                Bool(spec,"requireDamage");
                Real(spec.GetProperty("difficulty"), 0.01, 10, "difficulty");
                var parts = spec.GetProperty("parts");
                Require(parts.ValueKind == JsonValueKind.Array && parts.GetArrayLength() is >=1 and <=16,
                    "invalid_damage", "parts");
                foreach (var part in parts.EnumerateArray())
                {
                    FieldsFlexible(part, ["rolls","bonus","extra","percent","resistance","immune"], ["bypass","source"]);
                    if (part.TryGetProperty("source", out _)) Hex32(part,"source");
                    Number(part.GetProperty("rolls"), 1, 100, "rolls");
                    foreach (string key in new[]{"bonus","extra","percent"}) Number(part.GetProperty(key), -1000, 1000, key);
                    Number(part.GetProperty("resistance"), 0, 10000, "resistance");
                    if (part.TryGetProperty("bypass", out _) && Bool(part, "bypass"))
                        Require(part.GetProperty("resistance").GetInt32() == 0, "invalid_damage", "bypass requires zero effective resistance");
                    Bool(part,"immune");
                }
            }
            var pool = spec.GetProperty("resource");
            if (kind == "fire")
            {
                Fields(pool,"kind","id","level","count","cost");
                Number(pool.GetProperty("level"), 1, 10, "level");
            }
            else Fields(pool,"kind","id","count","cost");
            string id = Hex32(pool,"id");
            Require(kind == "buff" ? Text(pool,"kind") == "pool" :
                Text(pool,"kind") == "spontaneous" && id == Text(query,"book"), "invalid_resource", id);
            Number(pool.GetProperty("count"), 0, 10000, "count");
            Number(pool.GetProperty("cost"), 1, 10000, "cost");
        }
        foreach (var field in query.EnumerateObject())
        {
            if (field.Name is "actorGuid" or "targetGuid" or "ability" or "book" or "fromAbility")
                Hex32(query, field.Name);
            else
                Require(Regex.IsMatch(Text(query, field.Name), @"\A[A-Za-z0-9_, -]{1,96}\z"),
                    "invalid_selector", field.Name);
        }
        return [new(trialId, op, query:query.Clone()), new(verifyId,"verify",expect:spec.Clone())];
    }
}
