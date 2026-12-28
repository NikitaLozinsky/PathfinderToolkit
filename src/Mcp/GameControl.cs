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
        ["camp"]=[], ["rest"]=["campId"], ["cancel_camp"]=["campId"],
        ["dialog_open"]=["instance","dialog"], ["dialog_state"]=["instance","dialog"],
        ["dialog_select"]=["instance","dialog","cue","answer"], ["dialog_close"]=["instance","dialog","cue"],
        ["move_to"]=["x","y","z"], ["move_to_unit"]=["instance"], ["interact"]=["instance"],
        ["ability_toggle"]=["instance","abilityGuid","desiredState"],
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
            if (name=="pfkit_control") properties["operation"]=new {type="string", @enum=new[]{"status","cancel","units"}};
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
                if (k is "destination" or "campId" or "dialog" or "cue" or "answer" or "abilityGuid") properties[k]=new {type="string",pattern="^[0-9a-f]{32}$"};
                if (k=="desiredState") properties[k]=new {type="string",@enum=new[]{"on","off","toggle"}};
                if (k is "x" or "y" or "z") properties[k]=new {type="number"};
                if (k=="angle") properties[k]=new {type="number",minimum=-360,maximum=360};
                if (k=="distance") properties[k]=new {type="number",minimum=0,maximum=1,description="Normalized distance, 0 is closest."};
                if (k=="angles") properties[k]=new {type="array",minItems=1,maxItems=12,items=new {type="number",minimum=-360,maximum=360}};
            }
            var help=name switch {
                "area_exits" => "List local exits and their destination GUIDs. ",
                "area_enter" => "Walk the party through the specified exit and confirm arrival. ",
                "area_return" => "Use an exit back to the previous area. ",
                "camp" => "Prepare a campsite near the hero. This does not confirm rest. ",
                "rest" => "Start resting at the prepared camp. Use its actionId as campId. ",
                "cancel_camp" => "Cancel a prepared camp before sleep. ",
                "dialog_open" => "Lab only. Start a blueprint dialog directly with a party member. ",
                "km_dialog_state" => "Read the active Kingmaker dialogue and available answers. ",
                "km_dialog_select" => "Choose an observed Kingmaker answer, including continue or exit, by GUID. ",
                "dialog_state" => "Read cue and selectable answers for the initial speaker. ",
                "dialog_select" => "Choose an available answer at the observed cue. Check active and next cue. ",
                "dialog_close" => "Stop the matching dialog at the observed cue. ",
                "ability_toggle" => "Toggle an activatable ability on a unit via ActivatableAbility.IsOn and confirm buff state. ",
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
            if (key is "destination" or "campId" or "dialog" or "cue" or "answer" or "abilityGuid") Hex(key);
            if (key=="desiredState" && (args.GetProperty(key).ValueKind!=JsonValueKind.String ||
                args.GetProperty(key).GetString() is not ("on" or "off" or "toggle")))
                throw new ToolkitErrorException("invalid_arguments","desiredState");
        }

        bool km=name is "km_dialog_state" or "km_dialog_select";
        var dir=km ? PathGuard.ResolveInside(root,"artifacts","kingmaker","bridge") : PathGuard.ResolveInside(root,"artifacts","bridge");
        if (!File.Exists(Path.Combine(dir,"run.json")) || !File.Exists(PathGuard.ResolveInside(dir,session,"ready.json")))
            throw new ToolkitErrorException("offline","No live control session");
        using var journal=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"run.json")));
        var run=journal.RootElement;
        string Get(string k)=>run.GetProperty(k).GetString()!;
        if (Get("key")!=session || (km ? Get("adapter")!="Kingmaker" : Get("adapter")!="WotR" || Get("drive") is not ("route" or "lab")))
            throw new ToolkitErrorException("wrong_session","Control owner mismatch");
        var payloadDict = new Dictionary<string, JsonElement>(StringComparer.Ordinal);
        foreach (var prop in args.EnumerateObject()) payloadDict[prop.Name] = prop.Value;
        var payload=JsonSerializer.Serialize(payloadDict);
        if (payload.Length>2048) throw new ToolkitErrorException("invalid_arguments","Request too long");
        var psi=new ProcessStartInfo("dotnet") {UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,StandardOutputEncoding=System.Text.Encoding.UTF8};
        foreach(var arg in new[]{ Path.Combine(root,"src","Client","bin","Release","net8.0-windows","Client.dll"),
            km ? name[3..] : "control",run.GetProperty("process").GetInt32().ToString(),session,
            run.GetProperty("hashes").GetProperty("PathfinderBridge.dll").GetString()!,"6000",
            km ? string.Join("|",keys.Skip(1).Select(Hex)) : $"2|{Get("drive")}|{Get("saveId")}|{name}|{payload}" }) psi.ArgumentList.Add(arg);
        using var process=Process.Start(psi)!;
        var output=process.StandardOutput.ReadToEndAsync();
        if (!process.WaitForExit(10000)) {process.Kill(); throw new ToolkitErrorException("unknown","Poll the same actionId");}
        using var response=JsonDocument.Parse(output.GetAwaiter().GetResult());
        var value=response.RootElement;
        bool travel=name is "area_enter" or "area_return";
        if (travel && process.ExitCode==0 && value.GetProperty("state").GetString()=="loading" &&
            value.GetProperty("isolated").GetBoolean()) return new {status="running",actionId=id};
        if (process.ExitCode!=0 || value.GetProperty("state").GetString()!="area_ready" ||
            !value.GetProperty("isolated").GetBoolean() || (!travel && value.GetProperty("area").GetString()!=area) ||
            !value.TryGetProperty("control",out var control) || control.ValueKind!=JsonValueKind.String)
            throw new ToolkitErrorException("control_unavailable","No confirmed result. Check session and poll with original arguments.");
        return JsonSerializer.Deserialize<JsonElement>(control.GetString()!);
    }
}
