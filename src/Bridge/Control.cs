using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    internal sealed class ActionState
    {
        public string Id, Request, Result;
        public JObject Args;
        public bool LongAction;
        public bool UiAction;
        public void Finish(string status, object data=null)
        {
            Result=JsonConvert.SerializeObject(new {actionId=Id,status,data});
            File.AppendAllText(Path.Combine(Folder,"actions.jsonl"),Result+"\n");
        }
    }

    static readonly Dictionary<string,ActionState> Actions=new();
    static string owner, mode;
    internal static string Folder;
    static object scene;
    static string knownArea, knownHero, knownGame;
    static ActionState active;

    internal static void Initialize(string session)
    {
        var args=Environment.GetCommandLineArgs();
        mode=args.Contains("-pfdrive=lab") ? "lab" : args.Contains("-pfdrive=route") ? "route" : null;
        owner=session;
        Folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"PathfinderToolkit","Control",session);
    }

    static string Blocked(Game game)
    {
        if (game==null || game.IsLoadingSave || game.LoadedAreaState==null ||
            game.LoadedAreaState.Blueprint!=game.CurrentlyLoadedArea || !ReferenceEquals(scene,game.LoadedAreaState))
            return "scene_changed";
        return Wire.ControlBlock(game.Player.IsInCombat,game.IsPaused,game.CurrentMode.ToString(),
            game.IsFullScreenUI,game.DialogController.Dialog!=null);
    }

    internal static void Handle(Wire r,string raw,string profile)
    {
        r.control="{\"status\":\"blocked\"}";
        var p=raw?.Split(new[]{'|'},5);
        if (mode==null || !r.isolated || p==null || p.Length!=5 || p[0]!="2" || p[1]!=mode || p[2]!=profile || raw.Length>2300) return;
        var args=JObject.Parse(p[4]);
        var id=(string)args["actionId"];
        if ((string)args["session"]!=owner || !Guid.TryParseExact(id,"N",out _)) return;
        if (Actions.TryGetValue(id,out var previous)) {
            r.control=previous.Request==raw ? previous.Result : "{\"status\":\"id_conflict\"}";
            return;
        }
        if ((string)args["area"]!=r.area && p[3]!="resume_after_transition") return;
        if (Actions.Count>=1024) {r.control="{\"status\":\"session_limit\"}";return;}
        var game=Game.Instance;
        scene ??= game.LoadedAreaState;
        if (ReferenceEquals(scene,game.LoadedAreaState) && game.Player?.MainCharacter.Value!=null) {
            knownArea=r.area;
            knownHero=game.Player.MainCharacter.Value.UniqueId;
            knownGame=game.Player.GameId;
        }
        var job=new ActionState {Id=id,Request=raw,Args=args,Result="{\"status\":\"unknown\"}"};
        Actions.Add(id,job);
        Directory.CreateDirectory(Folder);
        job.Finish("accepted",new {operation=p[3],mode,area=r.area,frame=r.frame,args});
        job.Result="{\"status\":\"unknown\"}";
        var reason=IsUiCommand(p[3]) ? UiBlocked(game) : Blocked(game);
        if (p[3]=="pfkit_control" && (string)args["operation"]=="status")
            job.Finish("ok",new {mode,reason=Blocked(game),uiReason=UiBlocked(game),frame=r.frame,active=active?.Id,camera=CameraInfo()});
        else if (p[3]=="resume_after_transition") Start(job,p[3]);
        else if (p[3]=="area_confirm" && mode=="lab" && active==null) {
            // A dialog can transfer the party without going through area_enter. Require both ends and the same player.
            if (reason!="scene_changed" || knownArea==null || knownArea==r.area || knownArea!=(string)args["previous"] ||
                game.IsLoadingSave || game.LoadedAreaState?.Blueprint!=game.CurrentlyLoadedArea ||
                game.Player?.GameId!=knownGame || game.Player?.MainCharacter.Value?.UniqueId!=knownHero ||
                game.Player.IsInCombat || game.DialogController.Dialog!=null || game.CurrentlyLoadedArea.IsGlobalMap)
                job.Finish("blocked",new {reason="unexpected_transition",expectedFrom=knownArea,observed=r.area,
                    dialog=game.DialogController.Dialog?.AssetGuid.ToString(),mode=game.CurrentMode.ToString(),
                    paused=game.IsPaused, inCombat=game.Player?.IsInCombat});
            else {
                scene=game.LoadedAreaState;
                returnArea=knownArea;
                knownArea=r.area;
                job.Finish("ok",new {from=returnArea,area=r.area,reason=Blocked(game),paused=game.IsPaused});
            }
        }
        else if (p[3] is "story_view" or "story_select" && mode=="lab" && active==null && game.Player!=null)
            Start(job,p[3]);
        else if (p[3]=="story_facts" && reason!="scene_changed" && game.Player!=null)
            Start(job,p[3]);
        else if (p[3] is "object_state" or "object_loot" && reason!="scene_changed" && active==null && game.Player!=null)
            Start(job,p[3]);
        else if (p[3] is "world_routes" or "world_travel" or "world_enter" or "world_army" or "camera_zoom" or "camera_reset" or "screenshot" && mode=="lab" && reason!="scene_changed" &&
                 active==null && game.CurrentlyLoadedArea.IsGlobalMap && !game.Player.IsInCombat)
            Start(job,p[3]);
        else if (p[3]=="pfkit_control" && (string)args["operation"]=="units" && reason==null)
            job.Finish("ok",Units());
        else if (p[3]=="pfkit_control" && (string)args["operation"]=="cancel") {
            Stop("cancelled");
            job.Finish("ok");
        }
        else if (p[3] is "rest" or "cancel_camp" && active==null && ManagingCamp(game))
            Start(job,p[3]);
        else if (StoryProbe.IsStoryCommand(p[3]) && active==null &&
                 (reason==null || (reason=="mode_Dialog" && p[3]!="dialog_open")))
            Start(job,p[3]);
        else if (reason!=null || active!=null) job.Finish("blocked",reason ?? "busy");
        else Start(job,p[3]);
        r.control=job.Result;
    }

    static Func<bool> step;
    static Action cleanup;
    static float deadline;

    static void Begin(ActionState job, Func<bool> next, Action reset)
    {
        active=job;
        step=next;
        cleanup=reset;
        deadline=Time.realtimeSinceStartup+(job.LongAction ? 180 : 45);
        job.Result=JsonConvert.SerializeObject(new {status="running",actionId=job.Id});
    }

    static void Start(ActionState job,string command)
    {
        try {
            if (command is "move_to" or "model_walk" or "move_to_unit" or "interact") Move(job,command);
            else if (command=="party_move") MoveParty(job);
            else if (StoryProbe.IsStoryCommand(command)) DialogAction(job,command);
            else if (command=="resume_after_transition") ResumeArrival(job);
            else if (command is "area_exits" or "area_enter" or "area_return") Travel(job,command);
            else if (command is "world_routes" or "world_travel" or "world_enter" or "world_army") WorldMap(job,command);
            else if (command=="world_prepare") PrepareWorld(job);
            else if (command is "camp" or "rest" or "cancel_camp") Camp(job,command);
            else if (command is "ability_toggle") AbilityAction(job,command);
            else if (command=="companion_talk") TalkCommand(job);
            else if (command is "companion_level" or "class_level") CompanionLevel(job,command=="class_level");
            else if (command == "reserve_slot") ReserveSlot(job);
            else if (command == "story_facts") StoryFacts(job);
            else if (command is "object_state" or "object_use" or "object_loot") ObjectAction(job,command);
            else if (command is "story_view" or "story_select" or "finale_prepare") StoryView(job,command);
            else if (command is "ui_probe" or "ui_act" or "mod_toggle") UiCommand(job,command);
            else {
                if (command == "screenshot") job.UiAction = true;
                CameraAction(job,command);
            }
        }
        catch (Exception ex) {
            if (active==job) Stop("failed");
            else job.Finish("blocked",ex.Message);
        }
    }

    static void Stop(string why)
    {
        var job=active;
        if (job==null) return;
        active=null;
        awaitingDialog=false;
        step=null;
        try { cleanup?.Invoke(); }
        catch (Exception ex) {job.Finish("restore_failed",ex.Message); return;}
        finally {cleanup=null;}
        if (why!=null) job.Finish(why);
    }

    internal static void Tick()
    {
        if (active==null) return;
        try {
            if (active.LongAction) {
                if (Time.realtimeSinceStartup>deadline) Stop("timeout");
                else if (step()) Stop(null);
                return;
            }
            string reason=active.UiAction ? UiBlocked(Game.Instance) : Blocked(Game.Instance);
            if (reason=="mode_Dialog" && awaitingDialog) reason=null;
            if (reason!=null || Time.realtimeSinceStartup>deadline) Stop(reason ?? "timeout");
            else if (step()) Stop(null);
        } catch (Exception ex) {
            Debug.LogException(ex);
            Stop("failed");
        }
    }
}
