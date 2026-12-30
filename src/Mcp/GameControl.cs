using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal static class GameControl
{
    static readonly Dictionary<string,string[]> Fields = new() {
        ["pfkit_control"]=["operation"],
        ["km_dialog_state"]=[], ["km_dialog_select"]=["dialog","cue","answer"],
        ["area_exits"]=[], ["area_enter"]=["instance","destination"], ["area_return"]=["instance","destination"],
        ["resume_after_transition"]=["transitionId"],
        ["area_confirm"]=["previous"], ["party_move"]=["x","y","z"], ["area_map"]=[],
        ["world_routes"]=[], ["world_army"]=["army"], ["world_travel"]=["destination"], ["world_prepare"]=["destination"], ["world_enter"]=["destination"],
        ["camp"]=[], ["rest"]=["campId"], ["cancel_camp"]=["campId"],
        ["dialog_open"]=["instance","dialog"], ["dialog_state"]=["instance","dialog"],
        ["dialog_select"]=["instance","dialog","cue","answer"], ["dialog_close"]=["instance","dialog","cue"],
        ["move_to"]=["x","y","z"], ["move_to_unit"]=["instance"], ["interact"]=["instance"],
        ["ability_toggle"]=["instance","abilityGuid","desiredState"],
        ["combat_state"]=["query"],
        ["companion_talk"]=["instance","abilityGuid","dialog"],
        ["class_level"]=["instance","classGuid","archetypeGuid","before","attribute","choices"],
        ["companion_level"]=["instance","classGuid","featureGuid"],
        ["reserve_slot"]=["instance","unitGuid"],
        ["story_facts"]=["guids"],
        ["object_state"]=["objectGuid"], ["object_use"]=["objectGuid","instance"], ["object_loot"]=["objectGuid","instance"],
        ["story_view"]=[], ["story_select"]=["dialog","cue","answer"], ["finale_prepare"]=[],
        ["model_preview"]=["instance","angle"], ["model_walk"]=["instance","angle","x","y","z"],
        ["ui_probe"]=["selector"],
        ["ui_act"]=["action"],
        ["mod_toggle"]=["modId","desiredState"],
        ["camera_focus"]=["instance"], ["camera_rotate"]=["angle"], ["camera_zoom"]=["distance"],
        ["camera_reset"]=[], ["screenshot"]=[], ["screenshot_turntable"]=["instance","angles"]
    };

    static readonly HashSet<string> UiActOptional = new(StringComparer.Ordinal) {
        "target", "deltaX", "deltaY", "steps", "normalizedPosition",
        "groupType", "visible", "instance", "role", "index", "method",
        "width", "height", "restore"
    };

    static readonly Regex SafeModId = new(@"\A[A-Za-z0-9._-]{1,64}\z", RegexOptions.Compiled);

    internal static bool Supports(string name) => Fields.ContainsKey(name);
    static string[] Keys(string name) => ["session","area","actionId",.. Fields[name]];

    internal static IEnumerable<object> Tools()
    {
        foreach (var name in Fields.Keys) {
            var properties = Keys(name).ToDictionary(k=>k, k=>(object)new {type="string"});
            if (name=="screenshot") properties["locale"]=new {type="string",@enum=new[]{"enGB","ruRU"},
                description="Lab world map only. Temporarily resolve dynamic text in another language."};
            if (name=="world_army") properties["army"]=new {type="boolean"};
            if (name=="world_travel") properties["fast"]=new {type="boolean",description="Lab only. Triple party speed for this journey."};
            if (name=="pfkit_control") properties["operation"]=new {type="string", @enum=new[]{"status","cancel","units"}};
            if (name=="class_level") {
                properties["choices"]=new {type="array",maxItems=8,items=new {type="string",pattern="^[a-f0-9]{32}$"}};
                properties["before"]=new {type="integer",minimum=1,maximum=39};
                properties["archetypeGuid"]=new {type="string",pattern="^(base|[a-f0-9]{32})$"};
                properties["attribute"]=new {type="string",@enum=new[]{"none","Strength","Dexterity","Constitution","Intelligence","Wisdom","Charisma"}};
            }
            if (name=="combat_state") properties["query"]=CombatCheck.QuerySchema;
            if (name=="ui_probe") {
                properties["selector"]=new {
                    type="object", additionalProperties=false, minProperties=1,
                    properties=new {
                        name=new {type="string",minLength=1,maxLength=128},
                        namePrefix=new {type="string",minLength=1,maxLength=128},
                        path=new {type="string",minLength=1,maxLength=256},
                        component=new {type="string",minLength=1,maxLength=128},
                        includeInactive=new {type="boolean"},
                        overlapWith=new {type="string",minLength=1,maxLength=128},
                        limit=new {type="integer",minimum=1,maximum=32}
                    }
                };
            }
            if (name=="ui_act") {
                properties["action"]=new {type="string", @enum=new[]{"drag","scroll","actionbar_group","select_unit","set_resolution"}};
                properties["target"]=new {type="object", description="UI target selector for drag/scroll."};
                properties["deltaX"]=new {type="number",minimum=-2000,maximum=2000};
                properties["deltaY"]=new {type="number",minimum=-2000,maximum=2000};
                properties["steps"]=new {type="integer",minimum=1,maximum=20};
                properties["normalizedPosition"]=new {type="number",minimum=0,maximum=1};
                properties["groupType"]=new {type="string",@enum=new[]{"Spell","Ability","Item"}};
                properties["visible"]=new {type="boolean"};
                properties["instance"]=new {type="string",minLength=1,maxLength=128};
                properties["role"]=new {type="string",@enum=new[]{"hero","party","companion"}};
                properties["index"]=new {type="integer",minimum=0,maximum=15};
                properties["method"]=new {type="string",@enum=new[]{"world","portrait"}};
                properties["width"]=new {type="integer",minimum=800,maximum=7680};
                properties["height"]=new {type="integer",minimum=600,maximum=4320};
                properties["restore"]=new {type="boolean"};
            }
            if (name=="mod_toggle") {
                properties["modId"]=new {type="string",pattern="^[A-Za-z0-9._-]{1,64}$"};
                properties["desiredState"]=new {type="string",@enum=new[]{"on","off","toggle"}};
            }
            foreach (var k in Fields[name]) {
                if (k=="guids") properties[k]=new { type="array", minItems=1, maxItems=48, uniqueItems=true,
                    items=new {type="string", pattern="^[0-9a-f]{32}$"} };
                if (k is "transitionId" or "previous" or "destination" or "campId" or "dialog" or "cue" or "answer" or "abilityGuid" or "classGuid" or "featureGuid" or "unitGuid" or "objectGuid") properties[k]=new {type="string",pattern="^[0-9a-f]{32}$"};
                if (k=="desiredState") properties[k]=new {type="string",@enum=new[]{"on","off","toggle"}};
                if (k is "x" or "y" or "z") properties[k]=new {type="number"};
                if (k=="angle") properties[k]=new {type="number",minimum=-360,maximum=360};
                if (k=="distance") properties[k]=new {type="number",minimum=0,maximum=1,description="Normalized distance, 0 is closest."};
                if (k=="angles") properties[k]=new {type="array",minItems=1,maxItems=12,items=new {type="number",minimum=-360,maximum=360}};
            }
            var help=name switch {
                "area_exits" => "List local exits and their destination GUIDs. Lab includes global map exits. ",
                "area_confirm" => "Lab only. Confirm a completed dialog transition to area from previous, without moving the player. ",
                "area_map" => "Lab only. Capture and close the native local map. Check the image, title, marker count and map sound event. ",
                "party_move" => "Lab only. Move all controllable party members up to 40 m in formation. Returns sampled paths. ",
                "object_state" => "Lab only. Inspect one dynamic area object by blueprint GUID, including its instance and contents. ",
                "object_use" => "Lab only. Walk to the specified dynamic object and start its native interaction. ",
                "object_loot" => "Lab only. Collect all items in the open, single matching loot window. ",
                "world_routes" => "Lab only. List reachable, revealed locations on the current world map. ",
                "world_army" => "Lab only. Select a crusader army or return to the party on a stationary world map. ",
                "world_enter" => "Lab only. Enter the single local area at the current revealed point. Use world_routes.entrance as destination. ",
                "world_prepare" => "Lab fixture. Open the last active world map area at a saved point, without moving the party. ",
                "world_travel" => "Lab only. Travel to a revealed map point and observe party barks until arrival or interruption. ",
                "area_enter" => "Walk the party through the specified exit and confirm arrival. ",
                "area_return" => "Use an exit back to the previous area. ",
                "resume_after_transition" => "Resume only a confirmed load pause. Use transitionId from the successful local transition, plus a fresh actionId. ",
                "camp" => "Prepare a campsite near the hero. This does not confirm rest. ",
                "rest" => "Start resting at the prepared camp. Use its actionId as campId. ",
                "cancel_camp" => "Cancel a prepared camp before sleep. ",
                "dialog_open" => "Lab only. Start a blueprint dialog directly with a party member. ",
                "story_view" => "Lab only. Observe the current story or book page and its available answers. Call before the first page. ",
                "story_select" => "Lab only. Select one observed answer at a matching story cue. Read story_view again. ",
                "finale_prepare" => "Lab fixture only. Begin GrandFinalStart on an isolated chapter-six Threshold copy, once. ",
                "km_dialog_state" => "Read the active Kingmaker dialogue and available answers. ",
                "km_dialog_select" => "Choose an observed Kingmaker answer, including continue or exit, by GUID. ",
                "dialog_state" => "Read cue and selectable answers for the initial speaker. ",
                "dialog_select" => "Choose an available answer at the observed cue. Check active and next cue. ",
                "dialog_close" => "Stop the matching dialog at the observed cue. ",
                "ability_toggle" => "Toggle an activatable ability on a unit via ActivatableAbility.IsOn and confirm buff state. ",
                "companion_talk" => "Lab only. Cast the companion's personal Talk ability and verify the resulting speaker and dialog. ",
                "combat_state" => "Read a live party member, ability sources and target. Supply query.expect to check the save, class, stats, equipment and features before combat. ",
                "class_level" => "Lab only. Advance a party companion in its starting class using earned XP and native selections. Supply previous class level, archetypeGuid (or base), attribute (or none), and ordered feature GUIDs. An incomplete plan blocks the commit. ",
                "companion_level" => "Lab only. Use earned XP for one level with one feature, preferring the starting build's skills. ",
                "reserve_slot" => "Lab preparation only. Move one identified non-hero member of a full group to reserve. ",
                "story_facts" => "Read native campaign, quest, objective, unit, flag, inventory and dialogue facts by GUID. Null is unknown. ",
                "model_preview" => "Lab only. Render an isolated humanoid at this angle with its current equipment, returning a PNG and JSON. ",
                "model_walk" => "Lab only. Move a controllable party member up to 40 m and capture isolated animation frames on the way. Check frames and path. ",
                "ui_probe" => "Read-only Unity UI/HUD inspection (RectTransform, Canvas, ScrollRect, maskable, overlap, selection). Allowed during pause and combat. ",
                "ui_act" => "Safe HUD/UI action (drag, scroll, actionbar_group, select_unit, set_resolution) on Unity main thread. Allowed during pause and combat. ",
                "mod_toggle" => "Toggle an external UMM mod Enabled/Active on Unity main thread (PathfinderBridge is protected). Allowed during pause and combat. ",
                _ => ""
            };
            yield return new {
                name, description=help+(name.StartsWith("km_") ? "Use session.key and session.area from a verified Kingmaker run. " :
                    "Isolated WotR drive session only. Use the session and area from the Drive console. ")+
                    "Supply a new 32-hex actionId per action. Poll with identical arguments. Never retry an uncertain action with a new ID.",
                inputSchema=new { type="object", additionalProperties=false, required=Keys(name), properties }
            };
        }
    }

    internal static object Invoke(string root, string name, JsonElement args)
    {
        var keys=Keys(name);
        if (name=="screenshot" && args.TryGetProperty("locale",out var locale)) {
            if (locale.ValueKind!=JsonValueKind.String || locale.GetString() is not ("ruRU" or "enGB"))
                throw new ToolkitErrorException("invalid_arguments","locale");
            keys=[..keys,"locale"];
        }
        if (name=="world_army" && (!args.TryGetProperty("army",out var army) ||
            army.ValueKind is not (JsonValueKind.True or JsonValueKind.False)))
            throw new ToolkitErrorException("invalid_arguments","army");
        if (name=="world_travel" && args.TryGetProperty("fast",out var fast)) {
            if (fast.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
                throw new ToolkitErrorException("invalid_arguments","fast");
            keys=[..keys,"fast"];
        }
        if (name == "ui_act") {
            foreach (var k in keys)
                if (!args.TryGetProperty(k, out _))
                    throw new ToolkitErrorException("invalid_arguments", "Missing " + k);
            foreach (var prop in args.EnumerateObject())
                if (!keys.Contains(prop.Name) && !UiActOptional.Contains(prop.Name))
                    throw new ToolkitErrorException("invalid_arguments", "Unknown field " + prop.Name);
        } else if (args.EnumerateObject().Count()!=keys.Length || keys.Any(k=>!args.TryGetProperty(k,out _))) {
            throw new ToolkitErrorException("invalid_arguments","Expected "+string.Join(", ",keys));
        }

        string Hex(string key) => args.GetProperty(key) is {ValueKind:JsonValueKind.String} s &&
            Regex.IsMatch(s.GetString()!,@"\A[a-f0-9]{32}\z") ? s.GetString()! :
            throw new ToolkitErrorException("invalid_arguments",key);
        var session=Hex("session");
        var area=Hex("area");
        var id=Hex("actionId");

        if (name=="class_level") {
            var picks=args.GetProperty("choices");
            var level=args.GetProperty("before");
            if (picks.ValueKind!=JsonValueKind.Array || picks.GetArrayLength()>8 ||
                picks.EnumerateArray().Any(v=>v.ValueKind!=JsonValueKind.String || !Regex.IsMatch(v.GetString()!,@"\A[a-f0-9]{32}\z")) ||
                level.ValueKind!=JsonValueKind.Number || !level.TryGetInt32(out int n) || n is <1 or >39 ||
                args.GetProperty("attribute").ToString() is not ("none" or "Strength" or "Dexterity" or "Constitution" or "Intelligence" or "Wisdom" or "Charisma"))
                throw new ToolkitErrorException("invalid_arguments","Expected a bounded class level plan");
            if (args.GetProperty("archetypeGuid").ToString()!="base") Hex("archetypeGuid");
        }

        if (name == "mod_toggle") {
            var mid = args.GetProperty("modId");
            if (mid.ValueKind != JsonValueKind.String || !SafeModId.IsMatch(mid.GetString()!) ||
                mid.GetString()!.Contains("..") || string.Equals(mid.GetString(), "PathfinderBridge", StringComparison.OrdinalIgnoreCase))
                throw new ToolkitErrorException("invalid_arguments", "modId");
        }
        if (name == "ui_probe") {
            var sel = args.GetProperty("selector");
            if (sel.ValueKind != JsonValueKind.Object || sel.EnumerateObject().Count() == 0)
                throw new ToolkitErrorException("invalid_arguments", "selector");
        }
        if (name == "ui_act") {
            var act = args.GetProperty("action");
            if (act.ValueKind != JsonValueKind.String || act.GetString() is not ("drag" or "scroll" or "actionbar_group" or "select_unit" or "set_resolution"))
                throw new ToolkitErrorException("invalid_arguments", "action");
        }
        foreach (var key in Fields[name]) {
            if (key=="guids") {
                var refs=args.GetProperty(key);
                if (refs.ValueKind!=JsonValueKind.Array || refs.GetArrayLength() is < 1 or > 48 ||
                    refs.EnumerateArray().Any(s=>s.ValueKind!=JsonValueKind.String || !Regex.IsMatch(s.GetString()!,@"\A[a-f0-9]{32}\z")) ||
                    refs.EnumerateArray().Select(s=>s.GetString()).Distinct().Count()!=refs.GetArrayLength())
                    throw new ToolkitErrorException("invalid_arguments",key);
            }
            if (key is "transitionId" or "previous" or "destination" or "campId" or "dialog" or "cue" or "answer" or "abilityGuid" or "classGuid" or "featureGuid" or "unitGuid" or "objectGuid") Hex(key);
            if (key=="desiredState" && (args.GetProperty(key).ValueKind!=JsonValueKind.String ||
                args.GetProperty(key).GetString() is not ("on" or "off" or "toggle")))
                throw new ToolkitErrorException("invalid_arguments","desiredState");
        }

        bool combat=name=="combat_state";
        string? query=combat ? CombatCheck.Query(args.GetProperty("query"),session) : null;
        bool km=name is "km_dialog_state" or "km_dialog_select";
        var dir=km ? PathGuard.ResolveInside(root,"artifacts","kingmaker","bridge") : PathGuard.ResolveInside(root,"artifacts","bridge");
        if (!File.Exists(Path.Combine(dir,"run.json")) || !File.Exists(PathGuard.ResolveInside(dir,session,"ready.json")))
            throw new ToolkitErrorException("offline","No live control session");
        using var journal=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"run.json")));
        var run=journal.RootElement;
        string Get(string k)=>run.GetProperty(k).GetString()!;
        if (Get("key")!=session || (km ? Get("adapter")!="Kingmaker" : Get("adapter")!="WotR" || Get("drive") is not ("route" or "lab")))
            throw new ToolkitErrorException("wrong_session","Control owner mismatch");
        if (!run.TryGetProperty("start",out var ticks) || string.IsNullOrEmpty(ticks.GetString()) ||
            !SceneSnapshot.IsProcessMatching(run.GetProperty("process").GetInt32(),ticks.GetString()!,km?"Kingmaker":"Wrath"))
            throw new ToolkitErrorException("offline","Control process exited or changed");
        var payloadDict = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var prop in args.EnumerateObject()) payloadDict[prop.Name] = prop.Value;
        var payload=JsonSerializer.Serialize(payloadDict);
        if (!combat && payload.Length>2048) throw new ToolkitErrorException("invalid_arguments","Request too long");
        var psi=new ProcessStartInfo("dotnet") {UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,StandardOutputEncoding=System.Text.Encoding.UTF8};
        foreach(var arg in new[]{ Path.Combine(root,"src","Client","bin","Release","net8.0-windows","Client.dll"),
            combat ? name : km ? name[3..] : "control",run.GetProperty("process").GetInt32().ToString(),session,
            run.GetProperty("hashes").GetProperty("PathfinderBridge.dll").GetString()!,"6000",
            combat ? query! : km ? string.Join("|",keys.Skip(1).Select(Hex)) : $"2|{Get("drive")}|{Get("saveId")}|{name}|{payload}" }) psi.ArgumentList.Add(arg);
        using var process=Process.Start(psi)!;
        var output=process.StandardOutput.ReadToEndAsync();
        if (!process.WaitForExit(10000)) {process.Kill(); throw new ToolkitErrorException("unknown","Poll the same actionId");}
        using var response=JsonDocument.Parse(output.GetAwaiter().GetResult());
        var value=response.RootElement;
        bool travel=name is "area_enter" or "area_return" or "world_prepare" or "world_enter";
        if ((travel || name=="rest") && process.ExitCode==0 && value.GetProperty("state").GetString() is "loading" or "saving" &&
            value.GetProperty("isolated").GetBoolean()) return new {status="running",actionId=id};
        if (process.ExitCode!=0 || value.GetProperty("state").GetString()!="area_ready" ||
            !value.GetProperty("isolated").GetBoolean() || (!travel && name!="resume_after_transition" && value.GetProperty("area").GetString()!=area) ||
            !value.TryGetProperty(combat ? "combat" : "control",out var control) || control.ValueKind!=JsonValueKind.String)
            throw new ToolkitErrorException("control_unavailable","No confirmed result. Check session and poll with original arguments.");
        var data=JsonSerializer.Deserialize<JsonElement>(control.GetString()!);
        if (combat && args.GetProperty("query").TryGetProperty("expect",out var expected))
            return CombatCheck.Profile(data,expected);
        return data;
    }
}
