using System.Diagnostics;
using System.Text.Json;

namespace PathfinderToolkit;

// The CLI, MCP and scenario runner share one session slot. No user content or command arguments here.
internal sealed class SessionTrace
{
    private sealed record Confirmed(DateTime utc,int frame,string state,string mode,string area,string loadTag,
        bool? loadingScreen,bool? paused,bool? inCombat,bool? umm);
    private sealed record Step(string session,int pid,string start,string command,string actionId,DateTime utc,
        long elapsedMs,string state,string reason,string phase,string next,Confirmed lastConfirmed,
        bool writePending,bool choicePending,string pendingId,string recheck,string actionStatus,DateTime startedUtc);
    private readonly string folder, session, start;
    private readonly int pid;
    private readonly Stopwatch timer=Stopwatch.StartNew();
    private Step last;
    private bool resolvingChoice;
    private string file => Path.Combine(folder,"last-step.json");

    private SessionTrace() { } // In-memory protocol test.

    internal SessionTrace(Process game,string adapter,string key,string hash)
    {
        session=key;
        pid=game.Id;
        start=game.StartTime.ToUniversalTime().Ticks.ToString();
        string root=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"../../../../../artifacts",
            adapter==Wire.Km?"kingmaker":"","bridge"));
        var path=Path.Combine(root,"run.json");
        if (!File.Exists(path)) return; // standalone protocol test
        using var doc=JsonDocument.Parse(File.ReadAllText(path));
        var run=doc.RootElement;
        if (run.GetProperty("process").GetInt32()!=pid || run.GetProperty("key").GetString()!=key ||
            run.GetProperty("adapter").GetString()!=adapter || run.GetProperty("start").GetString()!=start ||
            run.GetProperty("hashes").GetProperty("PathfinderBridge.dll").GetString()!=hash)
            throw new InvalidOperationException("session_changed");
        folder=Path.Combine(root,key);
        if ((File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0) throw new IOException("linked_session");
        if (File.Exists(file))
        {
            last=JsonSerializer.Deserialize<Step>(File.ReadAllText(file));
            if (last?.session!=key || last.pid!=pid || last.start!=start) throw new IOException("wrong_journal");
        }
    }

    internal static string Phase(Wire r) => r.state switch {
        "offline"=>"process_exit", "timeout" when r.reason=="frame"=>"waiting_for_frame",
        "timeout" or "connecting" or "unknown"=>"contact_unconfirmed",
        "saving"=>"saving", "loading"=>"loading", "cancelled"=>"cancelled",
        _ when r.umm==true || r.reason=="umm"=>"umm",
        _ when r.loadingScreen==true=>"loading",
        _ when r.mode=="Cutscene"=>"cutscene",
        _ when r.paused==true=>"paused",
        _ when r.inCombat==true=>"combat",
        _ when r.mode=="Dialog"=>"dialog",
        _=>r.state
    };

    internal static (string command,string actionId) Operation(string command,string arg)
    {
        if (arg==null) return (command,null);
        var p=arg.Split('|',5);
        if (command=="dialog_select" && p.Length==5 && Guid.TryParseExact(p[1],"N",out _)) return (command,p[1]);
        if (command!="control" || p.Length!=5 || p[0]!="2") return (command,null);
        using var data=JsonDocument.Parse(p[4]);
        if (data.RootElement.TryGetProperty("actionId",out var id) && Guid.TryParseExact(id.GetString(),"N",out _))
            return (p[3],id.GetString());
        return (command,null);
    }

    internal string Guard(string command,string actionId)
    {
        if (command=="save" && (last?.writePending==true || last?.lastConfirmed?.state=="saved")) return "write_already_requested";
        if ((command is "dialog_select" or "story_select") && last?.choicePending==true &&
            (actionId==null || last.pendingId!=actionId)) return "choice_unconfirmed";
        return null;
    }

    internal void Record(string command,string actionId,Wire result,Wire probe=null)
    {
        var r=probe??result;
        bool confirmed=r.frame>0 && r.state is not ("timeout" or "unknown" or "offline");
        bool write=last?.writePending==true || command=="save" || r.state=="saving";
        if (confirmed && (r.state is "saved" or "failed" || r.saveRequested==false && r.state=="area_ready" || command=="save" && r.state=="blocked" && probe==null))
            write=false;
        string actionStatus=null;
        bool conflict=false;
        if (actionId!=null && result.control?.StartsWith("{")==true)
        {
            using var doc=JsonDocument.Parse(result.control);
            if (doc.RootElement.TryGetProperty("status",out var status)) actionStatus=status.GetString();
            conflict=actionStatus=="id_conflict" || doc.RootElement.TryGetProperty("reason",out var reason) &&
                reason.ValueKind==JsonValueKind.String && reason.GetString()=="action_conflict";
        }
        bool choice=last?.choicePending==true;
        string pending=last?.pendingId;
        if (command is "dialog_select" or "story_select")
        {
            if (result.state=="in_flight") resolvingChoice=choice;
            choice=result.frame<=0 || result.state is "unknown" or "timeout" or "loading";
            if (actionStatus!=null) choice=conflict && resolvingChoice || actionStatus is "running" or "unknown";
            pending=choice?actionId:null;
        }
        var now=DateTime.UtcNow;
        var point=confirmed ? new Confirmed(now,r.frame,r.state,r.mode,r.area,r.loadTag,
            r.loadingScreen,r.paused,r.inCombat,r.umm) : last?.lastConfirmed;
        var phase=result.reason=="frame" && r.frame<=0?"waiting_for_frame":Phase(r);
        bool poll=actionId!=null && (actionStatus is "running" or "unknown" || !confirmed || r.state=="loading" || probe!=null);
        if (poll && phase=="area_ready") phase="action_pending";
        var started=last!=null && last.command==command && last.actionId==actionId && (actionId!=null || phase==last.phase)
            ?last.startedUtc:now-timer.Elapsed;
        var next=phase=="process_exit"?"restore":write?"observe_write_only":choice?
            (pending==null?"verify_choice_no_replay":"poll_same_action_id"):
            poll?"poll_same_action_id":phase=="umm" && !command.StartsWith("dismiss",StringComparison.Ordinal)?"dismiss_once":
            phase is "umm" or "loading" or "cutscene" or "waiting_for_frame" or "contact_unconfirmed"?"status_only":
            phase=="paused"?"verify_pause_source":command is "save" or "dialog_select" or "story_select"?"verify_result":"inspect";
        last=new Step(session,pid,start,command,actionId,now,timer.ElapsedMilliseconds,result.state,result.reason,
            phase,next,point,write,choice,pending,probe?.state,actionStatus,started);
        if (folder==null) return;
        var row=JsonSerializer.Serialize(last);
        var tmp=file+"."+Environment.ProcessId;
        File.WriteAllText(tmp,row);
        File.Move(tmp,file,true);
        File.AppendAllText(Path.Combine(folder,"steps.jsonl"),row+"\n");
    }

    internal static void Test()
    {
        var t=new SessionTrace();
        var ready=new Wire { state="area_ready",frame=11,saveRequested=false };
        var timeout=new Wire { state="timeout",reason="frame" };
        t.Record("status",null,ready);
        t.Record("save",null,timeout,timeout);
        t.Record("cancel",null,new Wire { state="cancelled" });
        if (t.Guard("save",null)==null || t.last.next!="observe_write_only" || t.last.lastConfirmed.frame!=11)
            throw new Exception("lost pending write");
        t.Record("status",null,new Wire { state="saved",frame=12 });
        if (t.last.writePending || t.Guard("save",null)==null) throw new Exception("duplicate write");
        t=new SessionTrace();
        t.Record("dialog_select","a",timeout,ready);
        if (t.Guard("dialog_select","b")==null || t.Guard("dialog_select","a")!=null ||
            t.last.next!="poll_same_action_id") throw new Exception("lost pending choice");
        t.Record("dialog_select","a",new Wire { state="in_flight" });
        t.Record("dialog_select","a",new Wire { state="area_ready",frame=12,control="""{"status":"id_conflict"}""" });
        if (t.Guard("dialog_select","b")==null) throw new Exception("choice conflict cleared");
        t.Record("dialog_select","a",new Wire { state="area_ready",frame=13,control="""{"status":"ok"}""" });
        if (t.Guard("dialog_select","b")!=null) throw new Exception("confirmed choice blocked");
        t.Record("dialog_select","a",new Wire { state="in_flight" });
        t.Record("dialog_select","a",new Wire { state="area_ready",frame=14,control="""{"status":"blocked","reason":"action_conflict"}""" });
        if (t.Guard("dialog_select","b")!=null) throw new Exception("rejected reuse blocked next choice");
        t.Record("dialog_select",null,timeout,ready);
        if (t.Guard("dialog_select",null)==null || t.last.next!="verify_choice_no_replay")
            throw new Exception("unkeyed choice replay");
        t.Record("status",null,new Wire { state="offline" });
        if (t.last.next!="restore") throw new Exception("stale process");
    }
}
