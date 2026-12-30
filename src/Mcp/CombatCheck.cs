using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal static class CombatCheck
{
    static readonly string[] Selectors=["actor","actorGuid","target","targetGuid","neighbor","ability","fromAbility","book","variant","meta","modId","mvid"];
    internal static object QuerySchema => new {
        type="object", additionalProperties=false,
        properties=Selectors.ToDictionary(k=>k,k=>(object)new {type="string",maxLength=96})
            .Append(new("details",new {type="boolean"}))
            .Append(new("expect",new {type="object",description="Required keys: save, classGuid, classLevel, archetypes, stats, equipment, facts. Stats and equipment use slot names, facts use GUID to active rank (0 for absent)."}))
            .ToDictionary()
    };

    static ToolkitErrorException Invalid(string field) => new("invalid_arguments","Combat query: "+field);
    static bool Hex(string? id) => id!=null && Regex.IsMatch(id,@"\A[a-f0-9]{32}\z");

    internal static string Query(JsonElement q,string session)
    {
        var request=new Dictionary<string,object>{{"session",session},{"v",Wire.CombatProtocol}};
        if (q.ValueKind!=JsonValueKind.Object || !q.TryGetProperty("actor",out _) && !q.TryGetProperty("actorGuid",out _))
            throw Invalid("actor or actorGuid");
        foreach (var (key,value) in q.EnumerateObject().Select(p=>(p.Name,p.Value)))
        {
            if (key=="expect") {ValidateProfile(value);continue;}
            if (key=="details" && value.ValueKind is JsonValueKind.True or JsonValueKind.False) request[key]=value;
            else if (!Selectors.Contains(key) || value.ValueKind!=JsonValueKind.String ||
                value.GetString()!.Length is 0 or >96 ||
                key is "actorGuid" or "targetGuid" or "ability" or "fromAbility" or "book" && !Hex(value.GetString()) ||
                !request.TryAdd(key,value)) throw Invalid(key);
        }
        if (q.TryGetProperty("expect",out _)) request["details"]=true;
        return JsonSerializer.Serialize(request);
    }

    static void ValidateProfile(JsonElement e)
    {
        string[] keys=["save","classGuid","classLevel","archetypes","stats","equipment","facts"];
        if (e.ValueKind!=JsonValueKind.Object || e.EnumerateObject().Count()!=keys.Length ||
            keys.Any(k=>!e.TryGetProperty(k,out _))) throw Invalid("expected "+string.Join(", ",keys));
        JsonElement Field(string key) => e.GetProperty(key);
        bool GuidValue(JsonElement v) => v.ValueKind==JsonValueKind.String && Hex(v.GetString());
        if (Field("save").ValueKind!=JsonValueKind.String || !Regex.IsMatch(Field("save").GetString()!,@"\A[A-F0-9]{64}\z") ||
            !GuidValue(Field("classGuid")) || Field("classLevel").ValueKind!=JsonValueKind.Number ||
            !Field("classLevel").TryGetInt32(out int level) || level<1 ||
            Field("archetypes").ValueKind!=JsonValueKind.Array || !Field("archetypes").EnumerateArray().All(GuidValue))
            throw Invalid("save, class, level or archetypes");
        foreach (string key in keys.Skip(4))
        {
            var map=Field(key);
            if (map.ValueKind!=JsonValueKind.Object || map.EnumerateObject().Count() is <1 or >64) throw Invalid(key);
            foreach (var p in map.EnumerateObject())
            {
                if (key=="equipment" ? !GuidValue(p.Value) && p.Value.ValueKind!=JsonValueKind.Null :
                    p.Value.ValueKind!=JsonValueKind.Number || !p.Value.TryGetInt32(out var n) ||
                    key=="facts" && (!Hex(p.Name) || n<0)) throw Invalid(key+"."+p.Name);
            }
        }
    }

    internal static object Profile(JsonElement state,JsonElement expected)
    {
        var mismatch=new List<object>();
        void Compare(string field,object? want,object? got)
        {
            if (!Equals(want,got)) mismatch.Add(new {field,expected=want,observed=got});
        }
        Compare("save",expected.GetProperty("save").GetString(),state.GetProperty("save").GetString());
        Compare("inCombat",false,state.GetProperty("inCombat").GetBoolean());
        if (!state.GetProperty("ok").GetBoolean())
            return new {ok=false,reason=state.GetProperty("reason"),mismatch};
        var actor=state.GetProperty("actor");
        var classes=actor.GetProperty("classes").EnumerateArray().Where(c=>
            c.GetProperty("guid").GetString()==expected.GetProperty("classGuid").GetString()).ToArray();
        Compare("classCount",1,classes.Length);
        if (classes.Length==1)
        {
            Compare("classLevel",expected.GetProperty("classLevel").GetInt32(),classes[0].GetProperty("level").GetInt32());
            string Archetypes(JsonElement e) => string.Join(",",e.GetProperty("archetypes").EnumerateArray().Select(v=>v.GetString()).Order());
            Compare("archetypes",Archetypes(expected),Archetypes(classes[0]));
        }
        foreach (var p in expected.GetProperty("stats").EnumerateObject())
            Compare("stats."+p.Name,p.Value.GetInt32(),actor.GetProperty("stats").TryGetProperty(p.Name,out var stat) ? stat.GetInt32() : null);
        foreach (var p in expected.GetProperty("equipment").EnumerateObject())
        {
            var matches=actor.GetProperty("equipment").EnumerateArray().Where(v=>v.GetProperty("slot").GetString()==p.Name).ToArray();
            Compare("equipment."+p.Name,p.Value.GetString(),matches.Length==1 ? matches[0].GetProperty("guid").GetString() : "unknown_slot");
        }
        foreach (var p in expected.GetProperty("facts").EnumerateObject())
            Compare("facts."+p.Name,p.Value.GetInt32(),actor.GetProperty("facts").EnumerateArray()
                .Where(v=>v.GetProperty("guid").GetString()==p.Name && v.GetProperty("active").GetBoolean())
                .Sum(v=>v.GetProperty("rank").GetInt32()));
        return new {ok=mismatch.Count==0,reason=mismatch.Count==0 ? null : "profile_mismatch",mismatch,
            instance=actor.GetProperty("identity").GetProperty("instance"),frame=state.GetProperty("frame"),
            session=state.GetProperty("session"),save=state.GetProperty("save")};
    }
}
