using System;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using Newtonsoft.Json;
using UnityEngine;
using UnityModManagerNet;
#if !KINGMAKER
using Kingmaker.UI.MVVM._PCView.MainMenu;
using Kingmaker.UI.MVVM._PCView.Common.MessageModal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
#endif

namespace PathfinderToolkit;

public static class Entry
{
#if KINGMAKER
    internal const string Adapter = Wire.Km;
    private static readonly string[] Commands = Wire.KmCommands;
#else
    internal const string Adapter = Wire.Wotr;
    private static readonly string[] Commands = Wire.WotrCommands;
#endif
    private static volatile bool stopped;
    private sealed class Request
    {
        public Wire Reply;
        public string Arg;
        public readonly System.Threading.Tasks.TaskCompletionSource<bool> Done = new System.Threading.Tasks.TaskCompletionSource<bool>();
    }
    private static Request pending;
    private static string error;
    private static bool dismissed;

    public static bool Load(UnityModManager.ModEntry mod)
    {
        const string prefix = "-pfkit=";
        var arg = Array.Find(Environment.GetCommandLineArgs(),a => a.StartsWith(prefix,StringComparison.Ordinal));
        string session = arg?.Substring(prefix.Length);
        if (!Guid.TryParseExact(session,"N",out _))
        {
            mod.Logger.Log("Inactive: no test session");
            return true;
        }
        SaveProfile.Initialize(session);
#if !KINGMAKER
        Control.Initialize(session);
        CombatLab.Initialize(session);
#endif
        var dll = typeof(Entry).Assembly;
        string hash;
        using (var sha = SHA256.Create())
            hash = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(Path.Combine(mod.Path,"PathfinderBridge.dll")))).Replace("-","");
        int pid = Process.GetCurrentProcess().Id;
        string build = dll.GetName().Version.ToString();
        mod.OnUpdate = Tick;
        mod.OnUnload = _ => { Stop(); return true; };
        Application.quitting += Stop;
        new Thread(() => Listen("pfkit-" + session,pid,hash,build)) { IsBackground=true, Name="PathfinderBridge" }.Start();
        mod.Logger.Log($"Started {build} PID={pid} SHA256={hash}");
        return true;
    }

    private static void Stop()
    {
        stopped = true;
        Application.quitting -= Stop;
        StoryTimeline.Stop();
#if !KINGMAKER
        CombatLab.Stop();
        Control.RestoreOnQuit();
#endif
        Interlocked.Exchange(ref pending,null)?.Done.TrySetResult(false);
    }

    // One worker, one outstanding request. No Unity objects leave the frame callback.
    private static void Listen(string name,int pid,string hash,string build)
    {
        while (!stopped)
        {
            try
            {
                using var pipe = new NamedPipeClientStream(".",name,PipeDirection.InOut);
                try { pipe.Connect(250); }
                catch (System.ComponentModel.Win32Exception e) when (e.NativeErrorCode == 2 || e.NativeErrorCode == 231)
                {
                    // Unity Mono reports a missing or busy pipe instead of TimeoutException.
                    Thread.Sleep(150);
                    continue;
                }
                using var reader = new StreamReader(pipe,Encoding.UTF8,false,1024,true);
                string line = reader.ReadLine();
                if (line == null) { StoryTimeline.Disconnect("transport_closed"); continue; }
                // Kingmaker sets an opt-in resolver for saves. Keep the wire format independent.
                var json = new JsonSerializer();
                using var input = new JsonTextReader(new StringReader(line));
                var request = json.Deserialize<Wire>(input);
                if (request == null || request.version != Wire.Protocol ||
                    !Guid.TryParseExact(request.id,"N",out _) ||
                    request.adapter!=Adapter || Array.IndexOf(Commands,request.command)<0) continue;
                var reply = new Wire { adapter=Adapter, capabilities=Commands, version=Wire.Protocol, pid=pid, build=build, hash=hash,
                    id=request.id, command=request.command };
                var job = new Request { Reply=reply, Arg=request.arg };
                Interlocked.Exchange(ref pending,job);
                if (!job.Done.Task.Wait(3500))
                {
                    StoryTimeline.Disconnect("frame_timeout");
                    Interlocked.CompareExchange(ref pending,null,job);
                    reply = new Wire { adapter=Adapter, capabilities=Commands, version=Wire.Protocol, pid=pid, hash=hash, id=request.id, state="timeout", reason="frame" };
                }
                if (stopped) return;
                using var output = new StringWriter();
                json.Serialize(output,reply);
                byte[] bytes = Encoding.UTF8.GetBytes(output.ToString()+"\n");
                pipe.Write(bytes,0,bytes.Length);
            }
            catch (TimeoutException) { }
            catch (IOException) { StoryTimeline.Disconnect("transport_lost"); Thread.Sleep(100); }
            catch (Exception e) { Interlocked.CompareExchange(ref error,e.ToString(),null); Thread.Sleep(1000); }
        }
    }

    private static void Tick(UnityModManager.ModEntry mod,float dt)
    {
        StoryTimeline.Tick();
        string failure = Interlocked.Exchange(ref error,null);
        if (failure != null) mod.Logger.Error(failure);
#if !KINGMAKER
        Control.Tick();
        CombatLab.Tick();
#endif
        var job = Interlocked.Exchange(ref pending,null);
        if (job == null) return;
        var r = job.Reply;
        try
        {
#if KINGMAKER
            r.game = Kingmaker.GameVersion.GetVersion();
#else
            r.game = Application.version;
#endif
            r.frame = Time.frameCount;
            r.thread = Thread.CurrentThread.ManagedThreadId;
            r.umm = UnityModManager.UI.Instance?.Opened;
            if (!SaveProfile.Observe(r, job.Arg)) {
                Observe(r);
                if (r.state=="menu_ready") SaveProfile.AtMenu(r);
            }
#if !KINGMAKER
            if (AssetProbe.IsAssetCommand(r.command) && (r.state == "menu_ready" || r.state == "area_ready"))
                AssetProbe.Observe(r, job.Arg);
            if (r.command == "blueprint_state" && (r.state == "menu_ready" || r.state == "area_ready"))
                BlueprintProbe.Read(r, job.Arg);
            if (r.command == "mod_state" && (r.state == "menu_ready" || r.state == "area_ready"))
                ModProbe.Read(r, job.Arg);
            if (r.command == "ui_probe" && (r.state == "menu_ready" || r.state == "area_ready"))
                UiProbe.Read(r, job.Arg);
#endif
        }
        catch (Exception e) { r.state="unknown"; r.reason=e.Message; mod.Logger.Error(e.ToString()); }
        finally { job.Done.TrySetResult(true); }
    }

    private static void Observe(Wire r)
    {
        void Set(string state,string reason) { r.state=state; r.reason=reason; }
#if KINGMAKER
        var menu=UnityEngine.Object.FindObjectOfType<Kingmaker.MainMenu>();
        if (!menu || !menu.isActiveAndEnabled || Kingmaker.EntitySystem.Persistence.LoadingProcess.Instance.IsLoadingInProcess)
        { Set("loading","menu"); return; }
#else
        var scene = SceneManager.GetActiveScene();
        if ((scene.name!="MainMenuView" && scene.name!="UI_MainMenu_Scene") ||
            !SceneManager.GetSceneByName("MainMenuView").isLoaded ||
            !SceneManager.GetSceneByName("UI_MainMenu_Scene").isLoaded ||
            SceneManager.GetSceneByName("Start").isLoaded)
        { Set("loading","scene:"+scene.name); return; }
        var menu = Object.FindObjectOfType<MainMenuPCView>();
        var bar = Object.FindObjectOfType<MainMenuSideBarPCView>();
        if (!menu || !menu.isActiveAndEnabled || !menu.IsBinded ||
            !bar || !bar.isActiveAndEnabled || !bar.IsBinded)
        { Set("loading",$"binding menu={menu?.IsBinded} sidebar={bar?.IsBinded}"); return; }
        if (r.isolated && !TokenProbe.CheckBuild(r)) return;
#endif
        if (UnityModManager.UI.Instance?.Opened == true)
        {
            if (r.command=="dismiss" && !dismissed)
            {
                dismissed=true;
                UnityModManager.UI.Instance.ToggleWindow(false);
            }
            Set("blocked","umm"); return;
        }
#if !KINGMAKER
        if (Object.FindObjectOfType<MessageModalPCView>()?.IsBinded == true) { Set("blocked","modal"); return; }
        if (Object.FindObjectOfType<MarketingMessagePCView>()?.IsBinded == true) { Set("blocked","marketing"); return; }
        if (Object.FindObjectOfType<Kingmaker.UI.MVVM._PCView.NewGame.NewGamePCView>()?.IsBinded == true)
        { Set("blocked","new_game"); return; }
        if (menu.TermOfUse && menu.TermOfUse.gameObject.activeInHierarchy) { Set("blocked","terms"); return; }
#endif
        Set("menu_ready","bound");
    }
}
