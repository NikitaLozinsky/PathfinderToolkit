using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints.Root;
using Kingmaker.Controllers.Rest;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.PubSubSystem;
using Kingmaker.UI.MapObjectOvertip;
using Kingmaker.UI.Overtip;
using Kingmaker.Localization;
using Kingmaker.UI.MVVM;
using Kingmaker.UI.MVVM._VM.Loot;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.View.MapObjects;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    static string returnArea, campId;

    static void Travel(ActionState job,string command)
    {
        var game=Game.Instance;
        var hero=game.Player.MainCharacter.Value;
        var from=game.CurrentlyLoadedArea.AssetGuid.ToString();
        var exits=game.LoadedAreaState.AllEntityData.OfType<MapObjectEntityData>()
            .Where(o=>o.IsInGame && o.View!=null)
            .Select(o=>new {obj=o,part=o.Get<AreaTransitionPart>()})
            .Where(e=>e.part?.AreaEnterPoint?.Area!=null && (mode=="lab" || !e.part.AreaEnterPoint.Area.IsGlobalMap) &&
                e.part.AreaEnterPoint.Area!=game.CurrentlyLoadedArea)
            .Select(e=>new {instance=e.obj.UniqueId, destination=e.part.AreaEnterPoint.Area.AssetGuid.ToString(),
                entry=e.part.AreaEnterPoint.AssetGuid.ToString(),distance=Vector3.Distance(hero.Position,e.obj.Position),
                world=e.part.AreaEnterPoint.Area.IsGlobalMap,e.part}).OrderBy(e=>e.distance).ToArray();
        if (command=="area_exits") {
            job.Finish("ok",new {from,returnArea,exits=exits.Select(e=>new {e.instance,e.destination,e.entry,e.distance,e.world})});
            return;
        }
        var target=(string)job.Args["destination"];
        var exit=exits.SingleOrDefault(e=>e.instance==(string)job.Args["instance"] && e.destination==target);
        if (exit==null || AreaTransitionController.CanNotMove(exit.part,true))
            throw new InvalidOperationException("exit_unavailable");
        if (command=="area_return" && target!=returnArea) throw new InvalidOperationException("wrong_return");
        var point=exit.part.View.transform.position;
        var party=game.Player.GetPartyCharactersForGroupCommand(point);
        if (!party.Contains(hero) || party.Any(u=>!u.Commands.Empty || u.IsInCombat))
            throw new InvalidOperationException("party_busy");
        LootVM Loot() => RootUIContext.Instance.InGameVM?.StaticPartVM?.LootContextVM.LootVM.Value;
        if (Loot()!=null) throw new InvalidOperationException("loot_open");
        bool leftLoot=false, acceptedGroup=false;
        var originalParty=game.Player.PartyCharacters.Select(u=>u.UniqueId).OrderBy(x=>x).ToArray();
        WatchArrival(job,exit.world?null:target);
        var group=new AreaTransitionGroupCommand(party,exit.part);
        var moves=party.Select(u=>(unit:u,cmd:new UnitAreaTransition(group,point){CreatedByPlayer=true})).ToList();
        job.LongAction=true;
        Begin(job,()=>{
            if (exit.world && !acceptedGroup &&
                RootUIContext.Instance.InGameVM?.StaticPartVM?.GroupChangerContextVM?.GroupChangerVM.Value is { } groupVm) {
                if (!groupVm.AcceptEnabled.Value ||
                    !originalParty.SequenceEqual(groupVm.PartyCharacter.Select(c=>c.UnitRef.UniqueId).OrderBy(x=>x))) {
                    job.Finish("conflict",new {from,target,reason="party_selection"});
                    return true;
                }
                acceptedGroup=true;
                groupVm.Go();
                return false;
            }
            if (game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess || game.CurrentlyLoadedArea==null ||
                game.LoadedAreaState?.Blueprint!=game.CurrentlyLoadedArea || game.Player?.MainCharacter.Value==null) return false;
            var area=game.CurrentlyLoadedArea.AssetGuid.ToString();
            if (area==from) {
                if (game.Player.IsInCombat || game.DialogController.Dialog!=null || !exit.part.Owner.IsInGame) {
                    job.Finish("interrupted",new {from,target,exit.instance});
                    return true;
                }
                // Same as Leave on the exit loot screen, without collecting or destroying items.
                if (!leftLoot && Loot() is {Mode:LootContextVM.LootWindowMode.ZoneExit} loot) {
                    leftLoot=true;
                    loot.LeaveZone();
                }
                return false;
            }
            if (area!=target) {job.Finish("conflict",new {from,target,area});return true;}
            if (AwaitArrivalPause(game)) return false;
            scene=game.LoadedAreaState;
            returnArea=from;
            job.Finish("ok",new {from,area,exit.instance,exit.entry,leftLoot,acceptedGroup,paused=game.IsPaused,
                transitionId=job.Id,pauseSource=arrival?.Confirmed==true?"TeleportParty":null});
            return true;
        },()=>{
            if (game.CurrentlyLoadedArea?.AssetGuid.ToString()!=from || LoadingProcess.Instance.IsLoadingInProcess) return;
            foreach (var move in moves)
                if (!move.cmd.IsFinished && move.unit.Commands.Raw.Contains(move.cmd)) move.cmd.Interrupt();
        });
        foreach (var move in moves) move.unit.Commands.Run(move.cmd);
    }

    sealed class RestObserver : IRestFinishedHandler
    {
        public RestStatus Result;
        public void HandleRestFinished(RestStatus status) => Result=status;
        public readonly List<object> Lines = new();
        IBarkHandle last;
        public string Error;
        public void Sample(RestController rest, string action)
        {
            if (Error!=null || rest.CurrentPhase!=RestPhase.AnimationsAndBarks) return;
            try {
                object Field(object target, string key) => AccessTools.Field(target.GetType(), key).GetValue(target);
                var player=Field(rest,"m_BanterPlayer");
                if (player==null || !(Field(player,"m_CurrentBark") is IBarkHandle handle) ||
                    ReferenceEquals(handle,last) || !handle.IsPlayingBark()) return;
                var index=(int)Field(player,"m_NextEntryIndex")-1;
                var line=((IList)Field(player,"m_Entries"))[index];
                var unit=Field(line,"Speaker") as UnitEntityData;
                var text=(LocalizedString)Field(line,"Text");
                string image=null;
                if (mode=="lab") {
                    image=Path.Combine(Folder,action+"-rest-"+Lines.Count+".png");
                    ScreenCapture.CaptureScreenshot(image);
                }
                Lines.Add(new {phase=rest.CurrentPhase.ToString(), key=text.Key, instance=unit?.UniqueId,
                    unit=unit?.OriginalBlueprint?.AssetGuid.ToString(), frame=Time.frameCount,image});
                last=handle;
            } catch (Exception ex) { Error=ex.GetType().Name+": "+ex.Message; }
        }
    }

    static bool ManagingCamp(Game game) => campId!=null && ReferenceEquals(scene,game.LoadedAreaState) &&
        !game.Player.IsInCombat && game.CurrentMode==GameModeType.Rest && game.RestController.CurrentPhase==RestPhase.Manage;

    static void Camp(ActionState job,string command)
    {
        var game=Game.Instance;
        var rest=game.RestController;
        var hero=game.Player.MainCharacter.Value;
        if (command=="camp") {
            if (!RestHelper.CanRest() || game.CurrentlyLoadedArea.IsGlobalMap || !hero.Commands.Empty)
                throw new InvalidOperationException("camp_unavailable");
            var point=hero.Position;
            bool found=false;
            for (int i=0;i<=10 && !found;i++)
                for (int j=0;j<=10 && !found;j++) {
                    point=hero.Position+new Vector3((i%2==0?1:-1)*(i/2)*2,0,(j%2==0?1:-1)*(j/2)*2);
                    found=game.PlaceRestMarkerHandler.CanPlace(point);
                }
            if (!found || game.State.Units.Any(u=>!u.Descriptor.State.IsDead && u.IsPlayersEnemy &&
                u.DistanceTo(point)<=BlueprintRoot.Instance.Camping.CampEnemiesRadius) || !RestHelper.TryStartRest())
                throw new InvalidOperationException("camp_unavailable");
            game.ClickEventsController.ClearPointerMode();
            RestHelper.SpawnCampPlace(point);
            var place=CampPlaceView.PlayerPlacedInstance;
            if (!place || place.GetRestStatus()!=null) throw new InvalidOperationException("camp_not_ready");
            job.LongAction=true;
            bool started=false;
            Begin(job,()=>{
                if (game.Player.IsInCombat || !ReferenceEquals(scene,game.LoadedAreaState)) throw new InvalidOperationException();
                if (!started) {
                    started=true;
                    rest.Start(place);
                    return false;
                }
                if (game.CurrentMode!=GameModeType.Rest || rest.CurrentPhase!=RestPhase.Manage)
                    throw new InvalidOperationException("camp_interrupted");
                campId=job.Id;
                job.Finish("ok",new {campId,phase="Manage",rested=false});
                return true;
            },null);
            return;
        }
        if (!ManagingCamp(game) || (string)job.Args["campId"]!=campId) throw new InvalidOperationException("camp_changed");
        campId=null;
        var observer=new RestObserver();
        var before=game.Player.GameTime;
        var cancel=command=="cancel_camp";
        job.LongAction=true;
        EventBus.Subscribe(observer);
        Begin(job,()=>{
            observer.Sample(rest,job.Id);
            if (observer.Result!=null) {
                var status=observer.Result;
                var hours=(game.Player.GameTime-before).TotalHours;
                bool rested=!cancel && status.RestSucceeded && status.Result==RestResult.Success && hours>0;
                job.Finish(rested?"ok":"interrupted",new {rested,hours,result=status.Result.ToString(),
                    lines=observer.Lines,observationError=observer.Error});
                return true;
            }
            if (!ReferenceEquals(scene,game.LoadedAreaState) || game.Player.IsInCombat || game.CurrentMode!=GameModeType.Rest) {
                job.Finish("interrupted",new {rested=false});
                return true;
            }
            if (!cancel && rest.CurrentPhase==RestPhase.ShowingResults) rest.FinishRest();
            return false;
        },()=>EventBus.Unsubscribe(observer));
        if (cancel) EventBus.RaiseEvent<IRestRequestEvents>(h=>h.HandleRestCloseRequest());
        else if (!rest.StartCamp()) Stop("interrupted");
    }
}
