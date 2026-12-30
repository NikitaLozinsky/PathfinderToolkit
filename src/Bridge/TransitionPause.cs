using System;
using System.Diagnostics;
using System.Runtime.CompilerServices;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.PubSubSystem;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    sealed class Arrival : IPauseHandler
    {
        public string Id, Area, GameId, Hero;
        public object Scene;
        public bool Deferred, Applied, Confirmed, Invalid;
        public int ReadyFrame;

        public void OnPauseToggled()
        {
            var game=Game.Instance;
            // Even the first manual unpause permanently consumes an arrival.
            if (Confirmed || !Applied || !game.IsPaused || game.PauseOnLoadPendingTicks!=0 ||
                game.CurrentlyLoadedArea?.AssetGuid.ToString()!=Area || active?.Id!=Id)
                Invalid=true;
            Confirmed=!Invalid;
            Scene=game.LoadedAreaState;
        }
    }

    static Arrival arrival;
    static IDisposable pauseEvents;
    static Harmony pauseHook;

    static void WatchArrival(ActionState job,string target)
    {
        pauseEvents?.Dispose();
        arrival=null;
        if (target==null) return;
        if (pauseHook==null) {
            pauseHook=new Harmony("PathfinderToolkit.Arrival");
            pauseHook.Patch(AccessTools.Method(typeof(Game),nameof(Game.PauseAfterLoad)),
                prefix:new HarmonyMethod(typeof(Control),nameof(ObserveDeferredPause)));
            pauseHook.Patch(AccessTools.PropertySetter(typeof(Game),nameof(Game.IsPaused)),
                prefix:new HarmonyMethod(typeof(Control),nameof(ObservePauseSetter)));
        }
        arrival=new Arrival { Id=job.Id, Area=target, GameId=knownGame, Hero=knownHero };
        pauseEvents=EventBus.Subscribe(arrival);
    }

    // Frame 0 is the observer, 1 the Harmony wrapper, 2 the actual caller in 2.7.0x.
    // Unknown stacks cannot authorize a resume. Game.Tick may defer the same request again.
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void ObserveDeferredPause()
    {
        var t=arrival;
        if (t==null || t.Invalid || t.Deferred || active?.Id!=t.Id) return;
        var game=Game.Instance;
        t.Deferred=new StackFrame(2,false).GetMethod()?.DeclaringType==typeof(TeleportParty) &&
            game.PauseOnLoadPendingTicks==0 && game.CurrentlyLoadedArea?.AssetGuid.ToString()==t.Area;
        t.Invalid=!t.Deferred;
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void ObservePauseSetter(bool __0)
    {
        var t=arrival;
        if (t==null || t.Invalid || !__0 || active?.Id!=t.Id) return;
        var caller=new StackFrame(2,false).GetMethod();
        if (!t.Deferred || caller?.DeclaringType!=typeof(Game) || caller.Name!=nameof(Game.Tick))
            t.Invalid=true;
        else t.Applied=!LoadingProcess.Instance.IsLoadingScreenActive;
    }

    static bool AwaitArrivalPause(Game game)
    {
        var t=arrival;
        if (t==null || game.IsPaused) return false;
        if (LoadingProcess.Instance.IsLoadingScreenActive) return true;
        if (t.ReadyFrame==0) t.ReadyFrame=Time.frameCount;
        // Wait through the two native ticks and the queued StartMode on the next frame.
        return Time.frameCount-t.ReadyFrame<4;
    }

    static void ResumeArrival(ActionState job)
    {
        var game=Game.Instance;
        var t=arrival;
        string area=(string)job.Args["area"];
        string transitionId=(string)job.Args["transitionId"];
        string Reason()
        {
            if (active!=null) return "busy";
            if (game.CurrentlyLoadedArea?.AssetGuid.ToString()!=area || !ReferenceEquals(scene,game.LoadedAreaState) ||
                game.LoadedAreaState?.Blueprint!=game.CurrentlyLoadedArea) return "scene_changed";
            if (game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess || LoadingProcess.Instance.IsLoadingScreenActive ||
                game.PauseOnLoadPendingTicks!=0) return "loading";
            if (t==null || t.Id!=transitionId || t.Area!=area) return "wrong_transition";
            if (game.Player?.GameId!=t.GameId || game.Player?.MainCharacter.Value?.UniqueId!=t.Hero)
                return "scene_changed";
            return Wire.ResumeBlock(game.Player.IsInCombat,game.DialogController.Dialog!=null ||
                game.IsModeActive(GameModeType.Dialog),game.IsModeActive(GameModeType.Cutscene),
                game.IsFullScreenUI || game.CurrentlyLoadedArea.IsGlobalMap,game.IsPaused,
                game.CurrentMode.ToString(),t.Confirmed && !t.Invalid && ReferenceEquals(t.Scene,scene));
        }
        string reason=Reason();
        if (reason!=null) {
            job.Finish("blocked",new {reason,area,transitionId,paused=game.IsPaused});
            return;
        }
        t.Invalid=true;
        game.IsPaused=false;
        job.LongAction=true;
        int start=Time.frameCount;
        Begin(job,()=>{
            if (game.IsPaused && Time.frameCount-start<60) return false;
            var state=Blocked(game);
            job.Finish(state==null?"ok":"interrupted",new {area,transitionId,source="TeleportParty",
                before=true,after=game.IsPaused,reason=state});
            return true;
        },null);
    }
}
