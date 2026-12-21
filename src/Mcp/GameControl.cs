using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal static class GameControl
{
    static readonly Dictionary<string,string[]> Fields = new() {
        ["pfkit_control"]=["operation"],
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
                if (k is "x" or "y" or "z") properties[k]=new {type="number"};
                if (k=="angle") properties[k]=new {type="number",minimum=-360,maximum=360};
                if (k=="distance") properties[k]=new {type="number",minimum=0,maximum=1,description="Normalized distance, 0 is closest."};
                if (k=="angles") properties[k]=new {type="array",minItems=1,maxItems=12,items=new {type="number",minimum=-360,maximum=360}};
            }
            yield return new {
                name, description="Isolated WotR drive session only. Use the session and area from the Drive console. Supply a new 32-hex actionId per action. Poll with identical arguments. Never retry an uncertain action with a new ID.",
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
        if (process.ExitCode!=0 || value.GetProperty("state").GetString()!="area_ready" ||
            !value.GetProperty("isolated").GetBoolean() || value.GetProperty("area").GetString()!=area ||
            !value.TryGetProperty("control",out var control) || control.ValueKind!=JsonValueKind.String)
            throw new ToolkitErrorException("control_unavailable","No confirmed result. Check session and poll with original arguments.");
        return JsonSerializer.Deserialize<JsonElement>(control.GetString()!);
    }
}
