using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.State;
using Kingmaker.Globalmap.View;
using Kingmaker.PubSubSystem;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    // Fixture only. Preserve the position actually recorded in the copy, without triggering a journey.
    static void PrepareWorld(ActionState job)
    {
        var game=Game.Instance;
        var previous=game.Player.GlobalMap.LastActivated;
        var entry=previous?.Blueprint.GlobalMapEnterPoint;
        string from=game.CurrentlyLoadedArea.AssetGuid.ToString(), target=(string)job.Args["destination"];
        if (mode!="lab" || entry?.Area==null || !entry.Area.IsGlobalMap || game.CurrentlyLoadedArea.IsGlobalMap ||
            entry.Area.AssetGuid.ToString()!=target || previous.PlayerPosition?.Location==null ||
            previous.Player.TravelData!=null || game.Player.CapitalPartyMode || game.Player.IsInCombat)
            throw new InvalidOperationException("no_saved_map_position");
        var location=previous.PlayerPosition.Location;
        job.LongAction=true;
        Begin(job,()=>{
            if (game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess || game.CurrentlyLoadedArea==null ||
                game.LoadedAreaState?.Blueprint!=game.CurrentlyLoadedArea || game.CurrentlyLoadedArea.AssetGuid.ToString()==from)
                return false;
            var area=game.CurrentlyLoadedArea.AssetGuid.ToString();
            if (area==target && !GlobalMapView.Instance) return false;
            if (area!=target || GlobalMapView.Instance.State.PlayerPosition.Location!=location) {
                job.Finish("conflict",new {from,target,area});
                return true;
            }
            scene=game.LoadedAreaState;
            job.Finish("ok",new {from,area,prepared=true,location=location.AssetGuid.ToString()});
            return true;
        },null);
        game.LoadArea(entry,AutoSaveMode.None);
    }

    static float[] MapXZ(Vector3 position) => new[] {position.x,position.z};

    sealed class RoadObserver : IBarkUIHandler
    {
        public GlobalMapTravelData Route;
        public string Action;
        public readonly List<object> Lines = new();
        public void HandleOnShowBark(EntityDataBase entity,string text)
        {
            var map=GlobalMapView.Instance;
            if (!(entity is UnitEntityData unit) || !map || !map.PartyInTravel ||
                !ReferenceEquals(map.State.Player.TravelData,Route) || Lines.Count>=12) return;
            var file=Path.Combine(Folder,Action+"-road-"+Lines.Count+".png");
            Lines.Add(new {unit=unit.OriginalBlueprint.AssetGuid.ToString(),instance=unit.UniqueId,text,
                distance=Route.WalkedDistance,xz=MapXZ(map.PlayerPawn.Position),frame=Time.frameCount,image=file});
            ScreenCapture.CaptureScreenshot(file);
        }
    }

    static void WorldMap(ActionState job,string command)
    {
        var game=Game.Instance;
        var map=GlobalMapView.Instance;
        if (mode!="lab" || !map || !game.CurrentlyLoadedArea.IsGlobalMap)
            throw new InvalidOperationException("map_unavailable");
        var state=map.State;
        var mapGuid=map.Blueprint.AssetGuid.ToString();
        var party=state.Player;
        string Location()=>party.Position?.Location?.AssetGuid.ToString();
        var from=Location();
        var points=state.Points.Values.Where(p=>p.IsRevealed && !p.IsClosed && !p.IsFake && p.View &&
            p.Blueprint.AssetGuid.ToString()!=from).ToArray();
        string Entrance()
        {
            var here=party.Location;
            if (here==null || !state.Points.TryGetValue(here,out var point) || !point.IsRevealed || point.IsClosed || point.IsFake ||
                point.AreaEntrance?.Area==null || map.PreviewLocationEntryType(here)!=GlobalMapView.LocationEntranceType.Area) return null;
            return point.AreaEntrance?.Area?.AssetGuid.ToString();
        }
        if (command=="world_routes") {
            // GetLength includes travel speed modifiers. WalkedDistance uses the actual splines.
            var routes=points.Select(p=>{
                var route=map.CalculatePlayerPathToLocation(p.Blueprint);
                var distance=route?.Path.Select((edge,index)=>{
                    float begin=index==0 && route.From.Edge!=null ? route.From.EdgePosition : edge.Direction>0 ? 0 : 1;
                    float end=index==route.Path.Count-1 && route.To.Edge!=null ? route.To.EdgePosition : edge.Direction>0 ? 1 : 0;
                    return Math.Abs(end-begin)*map.GetEdgeView(edge.Blueprint).Spline.WorldLength;
                }).Sum();
                return new {id=p.Blueprint.AssetGuid.ToString(),name=p.Blueprint.name,
                    xz=MapXZ(p.View.transform.position),explored=p.IsExplored,length=route?.GetLength(false),distance};
            })
                .Where(p=>p.length>0).OrderBy(p=>p.length).ToArray();
            var roads=state.Edges.Values.Where(e=>e.Revealed && !e.IsLocked && e.View)
                .Select(e=>new {id=e.Blueprint.AssetGuid.ToString(),a=e.Blueprint.Point1.AssetGuid.ToString(),
                    b=e.Blueprint.Point2.AssetGuid.ToString()}).ToArray();
            job.Finish("ok",new {from,mapGuid,entrance=Entrance(),xz=MapXZ(map.PlayerPawn.Position),routes,roads,gameMode=game.CurrentMode.ToString(),travelling=map.PartyInTravel,
                paused=game.IsPaused,army=game.GlobalMapController.SelectedArmy!=null,ui=game.IsFullScreenUI});
            return;
        }
        if (game.CurrentMode!=GameModeType.GlobalMap || game.IsPaused || game.IsFullScreenUI ||
            game.DialogController.Dialog!=null || map.PartyInTravel)
            throw new InvalidOperationException("traveler_busy");
        var controller=game.GlobalMapController;
        if (party.CurrentEncounterData!=null || game.Player.Dialog.Scheduled!=null)
            throw new InvalidOperationException("encounter_busy");
        if (command=="world_army") {
            if (job.Args["army"]?.Type!=Newtonsoft.Json.Linq.JTokenType.Boolean)
                throw new InvalidOperationException("invalid_army_mode");
            controller.SwitchArmyMode((bool)job.Args["army"]);
            job.Finish("ok",new {army=controller.SelectedArmy!=null,mapGuid,xz=MapXZ(map.PlayerPawn.Position)});
            return;
        }
        // A dialog pauses travel mid-edge. The next player click replaces that route.
        if (controller.SelectedArmy!=null || party.TravelData!=null && !controller.TravelsPaused)
            throw new InvalidOperationException("traveler_busy");
        string destination=(string)job.Args["destination"];
        if (command=="world_enter") {
            var origin=game.CurrentlyLoadedArea.AssetGuid.ToString();
            if (string.IsNullOrEmpty(destination) || destination!=Entrance() || destination==origin ||
                party.TravelData!=null || state.GetPointState(party.Location).AreaEntrance.Area.IsGlobalMap)
                throw new InvalidOperationException("entrance_unavailable");
            WatchArrival(job,destination);
            job.LongAction=true;
            Begin(job,()=>{
                if (game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess || game.CurrentlyLoadedArea==null ||
                    game.LoadedAreaState?.Blueprint!=game.CurrentlyLoadedArea) return false;
                var area=game.CurrentlyLoadedArea.AssetGuid.ToString();
                if (area==origin && game.DialogController.Dialog==null && !game.Player.IsInCombat) return false;
                if (area!=destination || game.Player.GameId!=knownGame || game.Player.MainCharacter.Value?.UniqueId!=knownHero) {
                    job.Finish("conflict",new {from=origin,area});
                    return true;
                }
                if (AwaitArrivalPause(game)) return false;
                scene=game.LoadedAreaState;
                returnArea=origin;
                job.Finish("ok",new {from=origin,area,location=from,paused=game.IsPaused,transitionId=job.Id,
                    pauseSource=arrival?.Confirmed==true?"TeleportParty":null});
                return true;
            },null);
            map.EnterLocation();
            return;
        }
        var target=points.SingleOrDefault(p=>p.Blueprint.AssetGuid.ToString()==destination);
        var route=target==null ? null : map.CalculatePlayerPathToLocation(target.Blueprint);
        if (route==null || route.GetLength(false)<=0) throw new InvalidOperationException("route_unavailable");
        if (job.Args["fast"] is { } fast && fast.Type!=Newtonsoft.Json.Linq.JTokenType.Boolean)
            throw new InvalidOperationException("invalid_speed_option");
        var blueprint=map.Blueprint;
        float normal=blueprint.PartySpeedFactor;
        bool accelerated=(bool?)job.Args["fast"]==true;
        var observer=new RoadObserver {Route=route,Action=job.Id};
        job.LongAction=true;
        EventBus.Subscribe(observer);
        float start=party.MilesTravelled, last=start;
        var samples=new List<object>();
        float nextSample=0;
        Begin(job,()=>{
            bool changed=!map || !ReferenceEquals(scene,game.LoadedAreaState);
            if (!changed) {
                last=party.MilesTravelled;
                if (route.WalkedDistance>=nextSample && samples.Count<96) {
                    samples.Add(new {distance=route.WalkedDistance,xz=MapXZ(map.PlayerPawn.Position),frame=Time.frameCount,
                        edge=route.CurrentEdge?.Blueprint.AssetGuid.ToString(),progress=route.EdgePosition});
                    nextSample=route.WalkedDistance+0.5f;
                }
            }
            if (!changed && ReferenceEquals(party.TravelData,route) && map.PartyInTravel &&
                game.CurrentMode==GameModeType.GlobalMap && !game.Player.IsInCombat) return false;
            var to=changed ? null : Location();
            var arrived=to==destination && last>start;
            job.Finish(arrived?"ok":"interrupted",new {from,to,destination,mapGuid,samples,accelerated,miles=last-start,
                distance=route.WalkedDistance,lines=observer.Lines,changed,mode=game.CurrentMode.ToString(),
                paused=game.IsPaused,ui=game.IsFullScreenUI,combat=game.Player.IsInCombat});
            return true;
        },()=>{
            if (accelerated && blueprint.PartySpeedFactor==normal*3) blueprint.PartySpeedFactor=normal;
            EventBus.Unsubscribe(observer);
            if (map && ReferenceEquals(scene,game.LoadedAreaState) && ReferenceEquals(party.TravelData,route) &&
                map.PartyInTravel) game.GlobalMapController.PauseTravels();
        });
        if (accelerated) blueprint.PartySpeedFactor=normal*3;
        party.StartTravel(route,fromClick:true);
    }
}
