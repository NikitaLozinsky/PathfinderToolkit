using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal static class GameControl
{
    static readonly Dictionary<string,string[]> Fields = new() {
        ["pfkit_control"]=["operation"],
        ["area_exits"]=[], ["area_enter"]=["instance","destination"], ["area_return"]=["instance","destination"],
        ["camp"]=[], ["rest"]=["campId"], ["cancel_camp"]=["campId"],
        ["dialog_open"]=["instance","dialog"], ["dialog_state"]=["instance","dialog"],
        ["dialog_select"]=["instance","dialog","cue","answer"], ["dialog_close"]=["instance","dialog","cue"],
        ["move_to"]=["x","y","z"], ["move_to_unit"]=["instance"], ["interact"]=["instance"],
        ["camera_focus"]=["instance"], ["camera_rotate"]=["angle"], ["camera_zoom"]=["distance"],
        ["camera_reset"]=[], ["screenshot"]=[], ["screenshot_turntable"]=["instance","angles"]
    };
    internal static bool Supports(string name) => Fields.ContainsKey(name);
    static string[] Keys(string name) => ["session","area","actionId",.. Fields[name]];

    internal static IEnumerable<object> Tools()
    {
        foreach (var name in Fields.Keys) {
            var properties = Keys(name).ToDictionary(k=>k, k=>(object)new {type="string"});
            if (name=="pfkit_control") properties["operation"]=new {type="string", @enum=new[]{"status","cancel","units"}};
            foreach (var k in Fields[name]) {
                if (k is "destination" or "campId" or "dialog" or "cue" or "answer") properties[k]=new {type="string",pattern="^[0-9a-f]{32}$"};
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
                "dialog_state" => "Read cue and selectable answers for the initial speaker. ",
                "dialog_select" => "Choose an available answer at the observed cue. Check active and next cue. ",
                "dialog_close" => "Stop the matching dialog at the observed cue. ",
                _ => ""
            };
            yield return new {
                name, description=help+"Isolated WotR drive session only. Use the session and area from the Drive console. Supply a new 32-hex actionId per action. Poll with identical arguments. Never retry an uncertain action with a new ID.",
                inputSchema=new { type="object", additionalProperties=false, required=Keys(name), properties }
            };
        }
    }

    internal static object Invoke(string root, string name, JsonElement args)
    {
        var keys=Keys(name);
        if (args.EnumerateObject().Count()!=keys.Length || keys.Any(k=>!args.TryGetProperty(k,out _)))
            throw new ToolkitErrorException("invalid_arguments","Expected "+string.Join(", ",keys));
        string Hex(string key) => args.GetProperty(key) is {ValueKind:JsonValueKind.String} s &&
            Regex.IsMatch(s.GetString()!,@"\A[a-f0-9]{32}\z") ? s.GetString()! :
            throw new ToolkitErrorException("invalid_arguments",key);
        var session=Hex("session");
        var area=Hex("area");
        var id=Hex("actionId");
        foreach (var key in Fields[name])
            if (key is "destination" or "campId" or "dialog" or "cue" or "answer") Hex(key);
        var dir=PathGuard.ResolveInside(root,"artifacts","bridge");
        if (!File.Exists(Path.Combine(dir,"run.json")) || !File.Exists(Path.Combine(dir,session,"ready.json")))
            throw new ToolkitErrorException("offline","No live control session");
        using var journal=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"run.json")));
        var run=journal.RootElement;
        string Get(string k)=>run.GetProperty(k).GetString()!;
        if (Get("key")!=session || Get("adapter")!="WotR" || Get("drive") is not ("route" or "lab"))
            throw new ToolkitErrorException("wrong_session","Control owner mismatch");
        var payload=JsonSerializer.Serialize(keys.ToDictionary(k=>k,k=>args.GetProperty(k)));
        if (payload.Length>2048) throw new ToolkitErrorException("invalid_arguments","Request too long");
        var psi=new ProcessStartInfo("dotnet") {UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,StandardOutputEncoding=System.Text.Encoding.UTF8};
        foreach(var arg in new[]{ Path.Combine(root,"src","Client","bin","Release","net8.0-windows","Client.dll"),
            "control",run.GetProperty("process").GetInt32().ToString(),session,
            run.GetProperty("hashes").GetProperty("PathfinderBridge.dll").GetString()!,"6000",
            $"2|{Get("drive")}|{Get("saveId")}|{name}|{payload}" }) psi.ArgumentList.Add(arg);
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
