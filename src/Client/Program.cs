using System.Diagnostics;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Text.Json;
using Microsoft.Win32.SafeHandles;
using PathfinderToolkit;

[DllImport("kernel32.dll", SetLastError = true)]
static extern bool GetNamedPipeClientProcessId(SafePipeHandle pipe, out uint pid);

if (args is ["test"])
{
    var sample = JsonSerializer.Deserialize<Wire>("""{"version":1,"id":"a","pid":42,"hash":"abcd","state":"loading"}""");
    sample.Validate("a",42,"ABCD");
    foreach (var error in new[]{"protocol","session","build"})
    {
        sample.version = error == "protocol" ? 2 : 1;
        try { sample.Validate(error == "session" ? "b" : "a",42,error == "build" ? "bad" : "abcd"); }
        catch (InvalidOperationException e) when (e.Message == error) { continue; }
        throw new Exception("accepted invalid " + error);
    }
    Console.WriteLine("PASS protocol session build");
    return 0;
}
if (args.Length < 4 || args[0] is not ("status" or "dismiss" or "cancel" or "load" or "save" or "inspect" or "grant" or "inventory" or "filter" or "capture")
    || !int.TryParse(args[1], out var pid) || !Guid.TryParseExact(args[2],"N",out _))
{
    Console.Error.WriteLine("status|dismiss|cancel|load|save|inspect|grant|inventory|filter|capture PID SESSION SHA256 [timeoutMs]");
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
if (game.ProcessName != "Wrath") return Fail("offline","wrong_process");
int timeout = 6000;
if (args.Length > 5 || (args.Length == 5 && (!int.TryParse(args[4],out timeout) || timeout < 1)))
    return Fail("unknown","invalid_timeout");
using var slot = new EventWaitHandle(false,EventResetMode.ManualReset,"Local\\pfkit-slot-"+args[2],out bool first);
if (!first) return Fail("busy","request_in_progress");
using var stop = new CancellationTokenSource(timeout);
game.Exited += (_,_) => { try { stop.Cancel(); } catch (ObjectDisposedException) { /* request finished */ } };
game.EnableRaisingEvents = true;
bool connected = false;
try
{
    using var pipe = new NamedPipeServerStream("pfkit-" + args[2], PipeDirection.InOut, 1,
        PipeTransmissionMode.Byte, PipeOptions.CurrentUserOnly | PipeOptions.Asynchronous);
    await pipe.WaitForConnectionAsync(stop.Token);
    connected = true;
    if (!GetNamedPipeClientProcessId(pipe.SafePipeHandle,out var peer) || peer != pid)
        return Fail("unknown","wrong_peer");
    string id = Guid.NewGuid().ToString("N");
    var request = new Wire { version=Wire.Protocol, id=id, command=args[0]=="cancel" ? "status" : args[0] };
    await pipe.WriteAsync(JsonSerializer.SerializeToUtf8Bytes(request).Concat(new byte[]{10}).ToArray(),stop.Token);
    if (args[0]=="cancel") return Fail("cancelled","client");
    using var reader = new StreamReader(pipe);
    string line = await reader.ReadLineAsync(stop.Token) ?? throw new IOException("disconnect");
    var response = JsonSerializer.Deserialize<Wire>(line) ?? throw new IOException("empty");
    response.Validate(id,pid,args[3]);
    if (game.HasExited) return Fail("offline","exit");
    Console.WriteLine(line);
    return 0;
}
catch (OperationCanceledException) { return game.HasExited ? Fail("offline","exit") : Fail(connected ? "timeout" : "connecting","deadline"); }
catch (Exception e) { return Fail(game.HasExited ? "offline" : "unknown",e.Message); }
