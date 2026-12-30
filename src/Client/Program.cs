using System.Diagnostics;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Text.Json;
using Microsoft.Win32.SafeHandles;
using PathfinderToolkit;

[DllImport("kernel32.dll", SetLastError = true)]
static extern bool GetNamedPipeClientProcessId(SafePipeHandle pipe, out uint pid);

if (args is ["search" or "companion" or "save-diff" or "compare-games", ..])
{
    string script = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../Metadata",
        args[0] switch { "search" => "discovery.py", "save-diff" => "save_story.py",
            "compare-games" => "game_compare.py", _ => "companion.py" }));
    var launcher = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(script)!, "../../pfkit.exe"));
    bool portable = File.Exists(launcher) && File.Exists(script + "c");
    var start = new ProcessStartInfo(portable ? launcher : "py.exe") { UseShellExecute = false };
    string[] prefix = portable ? [Path.GetFileNameWithoutExtension(script)] : ["-3.13", "-E", "-s", "-B", "-X", "utf8", script];
    foreach (string arg in prefix.Concat(args.Skip(1)))
        start.ArgumentList.Add(arg);
    using var worker = Process.Start(start)!;
    worker.WaitForExit();
    return worker.ExitCode;
}

if (args is ["test"])
{
    SessionTrace.Test();
    var sample = JsonSerializer.Deserialize<Wire>("""{"version":1,"id":"a","pid":42,"hash":"abcd","state":"loading"}""");
    sample.Validate("a",42,"ABCD");
    foreach (var error in new[]{"protocol","session","build"})
    {
        sample.version = error == "protocol" ? 2 : 1;
        try { sample.Validate(error == "session" ? "b" : "a",42,error == "build" ? "bad" : "abcd"); }
        catch (InvalidOperationException e) when (e.Message == error) { continue; }
        throw new Exception("accepted invalid " + error);
    }
    var partial = JsonSerializer.Deserialize<Wire>("""
        {"partyIssues":["portraits_unavailable","slot:unit:0"],"roster":[{"equipment":[{},{"occupied":false}]}]}
        """);
    if (partial.portraits != null || partial.partyIssues.Length != 2 ||
        partial.roster[0].equipment[0].occupied != null || partial.roster[0].equipment[1].occupied != false ||
        Wire.KmCommands.Contains("party_state") || !Wire.WotrCommands.Contains("party_state"))
        throw new Exception("invalid party snapshot contract");
    if (Wire.ControlBlock(true,false,"Default",false,false)!="combat" ||
        Wire.ControlBlock(false,false,"Cutscene",false,false)!="mode_Cutscene" ||
        Wire.ControlBlock(false,true,"Default",false,false)!="paused" ||
        Wire.ControlBlock(false,false,"Default",false,false)!=null || Wire.KmCommands.Contains("control"))
        throw new Exception("invalid drive guard");
    if (Wire.ResumeBlock(false,false,false,false,true,"Pause",true)!=null ||
        Wire.ResumeBlock(false,false,false,false,true,"Pause",false)!="unconfirmed_pause" ||
        Wire.ResumeBlock(false,false,false,false,true,"Default",true)!="unconfirmed_pause" ||
        Wire.ResumeBlock(false,false,false,false,false,"Default",true)!="not_paused" ||
        Wire.ResumeBlock(true,false,false,false,true,"Pause",true)!="combat" ||
        Wire.ResumeBlock(false,true,false,false,true,"Pause",true)!="dialog" ||
        Wire.ResumeBlock(false,false,true,false,true,"Pause",true)!="cutscene" ||
        Wire.ResumeBlock(false,false,false,true,true,"Pause",true)!="ui")
        throw new Exception("unsafe arrival resume");
    var bpWire = JsonSerializer.Deserialize<Wire>("""
        {"blueprint":{"guid":"b1cae77a29e4503438dc200b6b8a007e","found":true,"inPack":true,"provenance":"vanilla_pack","issues":[]}}
        """);
    if (bpWire.blueprint?.found != true || bpWire.blueprint.inPack != true ||
        bpWire.blueprint.provenance != "vanilla_pack" ||
        Wire.KmCommands.Contains("blueprint_state") || !Wire.WotrCommands.Contains("blueprint_state"))
        throw new Exception("invalid blueprint snapshot contract");
    var unitWire = JsonSerializer.Deserialize<Wire>("""
        {"unit":{"instance":"u1","raceGuid":"fd188bb7bb0002e49863aec93bfb9d99","portrait":{"id":"custom1","customId":"custom1","isCustom":true,"hasSmallSprite":true,"uiMatchesUnit":true},"buffs":[{"guid":"ee6c7f5437a57ad48aaf47320129df33","name":"KitsunePolymorphBuff","hasIcon":true,"isCustomIcon":true}],"activatableAbilities":[{"guid":"4252c9d9a25549146b8683c5ea45e14e","isOn":true,"isStarted":true,"isAvailable":true,"hasIcon":true,"isCustomIcon":true}],"matchedCount":1,"issues":[]},"modInfo":{"id":"KitsunePortrait","found":true,"active":true,"version":"0.1.7","mvid":"11111111-1111-1111-1111-111111111111"}}
        """);
    if (unitWire.unit?.raceGuid != "fd188bb7bb0002e49863aec93bfb9d99" ||
        unitWire.unit.portrait?.isCustom != true ||
        unitWire.unit.buffs?.Length != 1 || unitWire.unit.buffs[0].isCustomIcon != true ||
        unitWire.unit.activatableAbilities?.Length != 1 || unitWire.unit.activatableAbilities[0].isOn != true ||
        unitWire.modInfo?.found != true || unitWire.modInfo.active != true ||
        Wire.KmCommands.Contains("unit_state") || !Wire.WotrCommands.Contains("unit_state") ||
        Wire.KmCommands.Contains("mod_state") || !Wire.WotrCommands.Contains("mod_state"))
        throw new Exception("invalid unit_state or mod_state contract");
    var uiWire = JsonSerializer.Deserialize<Wire>("""
        {"ui":{"screenWidth":1920,"screenHeight":1080,"fullScreen":false,"selectedUnitId":"u1","firstSelectedUnitId":"u1","selectedUnitsCount":1,"cursorResize":false,"matchedCount":1,"items":[{"name":"AbilityPanelResize_ResizeRight","path":"Canvas/ActionBar/AbilityPanelResize_ResizeRight","activeSelf":true,"activeInHierarchy":true,"siblingIndex":3,"childCount":0,"width":10,"height":200,"sizeDeltaX":10,"sizeDeltaY":200,"maskableTrue":5,"maskableFalse":0,"overlapsTarget":false}],"issues":[]}}
        """);
    if (uiWire.ui?.matchedCount != 1 || uiWire.ui.items?[0].maskableFalse != 0 ||
        uiWire.ui.cursorResize != false || Wire.KmCommands.Contains("ui_probe") || !Wire.WotrCommands.Contains("ui_probe"))
        throw new Exception("invalid ui_probe contract");
    if (new[]{"combat_state","combat_trace","ability.use"}.Any(c=>!Wire.WotrCommands.Contains(c) || Wire.KmCommands.Contains(c)))
        throw new Exception("combat capability");
    Console.WriteLine("PASS protocol session build and drive guards");
    return 0;
}
if (args.Length < 4 || (args[0] != "cancel" && !Wire.WotrCommands.Contains(args[0]) && !Wire.KmCommands.Contains(args[0]))
    || !int.TryParse(args[1], out var pid) || !Guid.TryParseExact(args[2],"N",out _))
{
    Console.Error.WriteLine("status|dismiss|cancel|load|save|inspect|control|combat_state|combat_trace|ability.use|grant|inventory|filter|capture|dialog_open|dialog_state|dialog_select|dialog_close|story_move|story_prepare|asset_probe|area_units|party_state|unit_state|mod_state|ui_probe|blueprint_state|quest_complete|auto_check PID SESSION SHA256 [timeoutMs] [arg]");
    return 2;
}
int Fail(string state, string reason)
{
    Console.WriteLine(JsonSerializer.Serialize(new {state,reason,pid}));
    return 1;
}
Process game;
try { game = Process.GetProcessById(pid); }
catch (ArgumentException) { return Fail("offline","missing"); }
using var owner = game;
var adapter = game.ProcessName switch { "Wrath" => Wire.Wotr, "Kingmaker" => Wire.Km, _ => null };
if (adapter == null) return Fail("offline","wrong_process");
if (args[0] != "cancel" && !(adapter == Wire.Km ? Wire.KmCommands : Wire.WotrCommands).Contains(args[0]))
    return Fail("blocked","unsupported_command");
int timeout = 6000;
if (args.Length > 6 || (args.Length >= 5 && (!int.TryParse(args[4],out timeout) || timeout < 1)))
    return Fail("unknown","invalid_timeout");
string cmdArg = args.Length == 6 ? args[5] : null;
using var slot = new EventWaitHandle(false,EventResetMode.ManualReset,"Local\\pfkit-slot-"+args[2],out bool first);
if (!first) return Fail("busy","request_in_progress");
SessionTrace trace;
(string command,string actionId) op;
try
{
    trace=new SessionTrace(game,adapter,args[2],args[3]);
    op=SessionTrace.Operation(args[0],cmdArg);
    var refusal=trace.Guard(op.command,op.actionId);
    if (refusal!=null) return Fail("blocked",refusal);
}
catch (Exception e) {return Fail("blocked","journal:"+e.Message);}

using var exited=new CancellationTokenSource();
game.Exited += (_,_) => { try { exited.Cancel(); } catch (ObjectDisposedException) { /* request finished */ } };
game.EnableRaisingEvents=true;
async Task<(Wire response,string raw)> Exchange(string command,string arg,int milliseconds)
{
    using var stop=CancellationTokenSource.CreateLinkedTokenSource(exited.Token);
    stop.CancelAfter(milliseconds);
    bool connected=false;
    (Wire,string) Error(string state,string reason) => (new Wire {state=state,reason=reason,pid=pid},null);
    try
    {
        using var pipe=new NamedPipeServerStream("pfkit-"+args[2],PipeDirection.InOut,1,
            PipeTransmissionMode.Byte,PipeOptions.CurrentUserOnly | PipeOptions.Asynchronous);
        await pipe.WaitForConnectionAsync(stop.Token);
        connected=true;
        if (!GetNamedPipeClientProcessId(pipe.SafePipeHandle,out var peer) || peer!=pid)
            return Error("unknown","wrong_peer");
        string id=Guid.NewGuid().ToString("N");
        var request=new Wire {adapter=adapter,version=Wire.Protocol,id=id,command=command=="cancel"?"status":command,arg=arg};
        await pipe.WriteAsync(JsonSerializer.SerializeToUtf8Bytes(request).Concat(new byte[]{10}).ToArray(),stop.Token);
        if (command=="cancel") return Error("cancelled","client");
        using var reader=new StreamReader(pipe);
        string line=await reader.ReadLineAsync(stop.Token) ?? throw new IOException("disconnect");
        var response=JsonSerializer.Deserialize<Wire>(line) ?? throw new IOException("empty");
        response.Validate(id,pid,args[3]);
        if (response.adapter!=adapter) return Error("blocked","wrong_adapter");
        if (game.HasExited) return Error("offline","exit");
        return (response,line);
    }
    catch (OperationCanceledException) {return game.HasExited?Error("offline","exit"):Error(connected?"timeout":"connecting","deadline");}
    catch (Exception e) {return Error(game.HasExited?"offline":"unknown",e.Message);}
}

try
{
    if (op.command is "save" or "dialog_select" or "story_select")
        trace.Record(op.command,op.actionId,new Wire {state="in_flight"});
    if (args[0] is "combat_state" or "combat_trace" or "ability.use")
    {
        // v1 wire stays compatible. A v1 bridge without this capability must only see a status read.
        var info=(await Exchange("status",null,timeout)).response;
        if (info.capabilities?.Contains(args[0])!=true) return Fail("blocked","combat_capability_missing");
        if (!info.isolated || info.state!="area_ready") return Fail("blocked","isolated_area_required");
    }
    var (result,raw)=await Exchange(args[0],cmdArg,timeout);
    Wire probe=null;
    // A newer status can explain a timeout but cannot confirm a lost choice or save reply.
    if ((result.state=="timeout" || result.state=="connecting" && args[0]!="status" ||
         result.state=="unknown" && result.reason=="disconnect") && !game.HasExited)
        probe=(await Exchange("status",null,2000)).response;
    trace.Record(op.command,op.actionId,result,probe);
    if (args[0]=="dismiss" && probe?.state=="blocked" && probe.reason=="umm" && probe.umm==true)
    {
        (result,raw)=await Exchange("dismiss",null,1400);
        trace.Record("dismiss_retry",null,result);
    }
    if (raw==null) return Fail(result.state,result.reason);
    if (args[0] is "control" or "combat_state" or "combat_trace" or "ability.use" or "dialog_state" or "dialog_select" or "blueprint_state" or "unit_state" or "mod_state" or "ui_probe" or "party_state") Console.OutputEncoding=new System.Text.UTF8Encoding(false);
    Console.WriteLine(raw);
    return 0;
}
catch (Exception e) {return Fail("unknown","journal:"+e.Message);}
