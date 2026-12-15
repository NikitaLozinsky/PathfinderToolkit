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
using Kingmaker.UI.MVVM._PCView.MainMenu;
using Kingmaker.UI.MVVM._PCView.Common.MessageModal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace PathfinderToolkit;

public static class Entry
{
    private static volatile bool stopped;
    private sealed class Request
    {
        public Wire Reply;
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
                if (line == null) continue;
                var request = JsonConvert.DeserializeObject<Wire>(line);
                if (request == null || request.version != Wire.Protocol ||
                    !Guid.TryParseExact(request.id,"N",out _) ||
                    (request.command!="status" && request.command!="dismiss" && request.command!="load" && request.command!="save" &&
                     request.command!="inspect" && request.command!="grant" && request.command!="inventory" &&
                     request.command!="filter" && request.command!="capture")) continue;
                var reply = new Wire { version=Wire.Protocol, pid=pid, build=build, hash=hash,
                    id=request.id, command=request.command };
                var job = new Request { Reply=reply };
                Interlocked.Exchange(ref pending,job);
                if (!job.Done.Task.Wait(3500))
                {
                    Interlocked.CompareExchange(ref pending,null,job);
                    reply = new Wire { version=Wire.Protocol, pid=pid, hash=hash, id=request.id, state="timeout", reason="frame" };
                }
                if (stopped) return;
                byte[] bytes = Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(reply)+"\n");
                pipe.Write(bytes,0,bytes.Length);
            }
            catch (TimeoutException) { }
            catch (IOException) { Thread.Sleep(100); }
            catch (Exception e) { Interlocked.CompareExchange(ref error,e.ToString(),null); Thread.Sleep(1000); }
        }
    }

    private static void Tick(UnityModManager.ModEntry mod,float dt)
    {
        string failure = Interlocked.Exchange(ref error,null);
        if (failure != null) mod.Logger.Error(failure);
        var job = Interlocked.Exchange(ref pending,null);
        if (job == null) return;
        var r = job.Reply;
        try
        {
            r.game = Application.version;
            r.frame = Time.frameCount;
            r.thread = Thread.CurrentThread.ManagedThreadId;
            if (!SaveProfile.Observe(r)) {
                Observe(r);
                if (r.state=="menu_ready") SaveProfile.AtMenu(r);
            }
        }
        catch (Exception e) { r.state="unknown"; r.reason=e.Message; mod.Logger.Error(e.ToString()); }
        finally { job.Done.TrySetResult(true); }
    }

    private static void Observe(Wire r)
    {
        void Set(string state,string reason) { r.state=state; r.reason=reason; }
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
        if (UnityModManager.UI.Instance?.Opened == true)
        {
            if (r.command=="dismiss" && !dismissed)
            {
                dismissed=true;
                UnityModManager.UI.Instance.ToggleWindow(false);
            }
            Set("blocked","umm"); return;
        }
        if (Object.FindObjectOfType<MessageModalPCView>()?.IsBinded == true) { Set("blocked","modal"); return; }
        if (Object.FindObjectOfType<MarketingMessagePCView>()?.IsBinded == true) { Set("blocked","marketing"); return; }
        if (Object.FindObjectOfType<Kingmaker.UI.MVVM._PCView.NewGame.NewGamePCView>()?.IsBinded == true)
        { Set("blocked","new_game"); return; }
        if (menu.TermOfUse && menu.TermOfUse.gameObject.activeInHierarchy) { Set("blocked","terms"); return; }
        Set("menu_ready","bound");
    }
}
