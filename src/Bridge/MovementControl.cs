using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Formations;
using Kingmaker.View;
using Pathfinding;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.View.MapObjects;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Visual.Animation;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    static bool awaitingDialog;

    static IEnumerable<MapObjectEntityData> ClosedDoors() =>
        Game.Instance.LoadedAreaState.AllEntityData.OfType<MapObjectEntityData>()
            .Where(o=>o.IsInGame && o.View!=null && o.Get<InteractionDoorPart>()?.IsOpen==false);

    // A closed doorway on the direct approach needs a new waypoint, never an automatic unlock.
    static bool CrossesDoor(Vector3 start,Vector3 end,Vector3 door)
    {
        var delta=end-start;
        if (delta.sqrMagnitude<0.01f) return false;
        var t=Vector3.Dot(door-start,delta)/delta.sqrMagnitude;
        return t>0 && t<1 && Vector3.Distance(start+t*delta,door)<1f;
    }

    static void MoveParty(ActionState job)
    {
        var game=Game.Instance;
        if (mode!="lab" || game.CurrentlyLoadedArea.IsGlobalMap) throw new InvalidOperationException("requires_lab_area");
        float Coord(string key)=>Number(job.Args[key],-10000,10000);
        var target=new Vector3(Coord("x"),Coord("y"),Coord("z"));
        var hero=game.Player.MainCharacter.Value;
        var party=game.Player.GetPartyCharactersForGroupCommand(target,true);
        if (!party.Contains(hero) || party.Count>PartyFormationHelper.UnitsInFormationCapacity ||
            party.Any(u=>!u.View || u.IsInCombat || !u.Commands.Empty || u.View.IsMoving() ||
                Vector3.Distance(u.Position,target)>40)) throw new InvalidOperationException("party_busy_or_far");
        var goal=ObstacleAnalyzer.GetNearestNode(target);
        bool Reaches(UnitEntityData u) {
            var start=ObstacleAnalyzer.GetNearestNode(u.Position);
            return start.node!=null && goal.node!=null && Vector3.Distance(goal.position,target)<.7f &&
                PathUtilities.IsPathPossible(start.node,goal.node);
        }
        if (!party.All(Reaches)) {job.Finish("unreachable","disconnected_path");return;}
        var direction=(target-hero.Position).normalized;
        PartyFormationHelper.FillFormationPositions(target,FormationAnchor.Front,direction,party,party,
            game.Player.FormationManager.CurrentFormation);
        float[] Pos(Vector3 v)=>new[]{v.x,v.y,v.z};
        var moves=party.Select((u,i)=>{
            var point=PartyFormationHelper.ResultPositions[i];
            return new {unit=u, point, path=new List<float[]> {Pos(u.Position)},
                cmd=new UnitMoveTo(point,.3f){CreatedByPlayer=true}};
        }).ToArray();
        var sample=Time.realtimeSinceStartup;
        Begin(job,()=>{
            if (game.IsLoadingSave || !ReferenceEquals(scene,game.LoadedAreaState) || game.Player.IsInCombat ||
                game.DialogController.Dialog!=null || moves.Any(m=>!m.unit.IsInGame || !m.unit.View))
                throw new InvalidOperationException("party_interrupted");
            bool done=moves.All(m=>m.cmd.IsFinished && !m.unit.View.IsMoving());
            if (done || Time.realtimeSinceStartup-sample>.15f) {
                sample=Time.realtimeSinceStartup;
                foreach (var m in moves) m.path.Add(Pos(m.unit.Position));
            }
            if (!done) return false;
            var members=moves.Select(m=>new {instance=m.unit.UniqueId,target=Pos(m.point),m.path,
                remaining=Vector3.Distance(m.unit.Position,m.point),result=m.cmd.Result.ToString()}).ToArray();
            job.Finish(members.All(m=>m.remaining<=1.2f) ? "ok" : "unreachable",new {members});
            return true;
        },()=>{
            if (!ReferenceEquals(scene,game.LoadedAreaState)) return;
            foreach (var m in moves)
                if (!m.cmd.IsFinished && m.unit.Commands.Raw.Contains(m.cmd)) m.cmd.Interrupt();
        });
        foreach (var m in moves) m.unit.Commands.Run(m.cmd);
    }

    static void Move(ActionState job,string command)
    {
        var game=Game.Instance;
        var args=job.Args;
        bool record=command=="model_walk";
        var hero=record ? Unit(args) : game.Player.MainCharacter.Value;
        if (record && (mode!="lab" || !game.Player.Party.Contains(hero)))
            throw new InvalidOperationException("requires_lab_party_member");
        var angle=record ? Number(args["angle"]) : 0;
        var frames=record ? new List<object>() : null;
        if (hero?.View==null || !hero.IsDirectlyControllable || hero.IsInCombat ||
            hero.View.IsMoving() || !hero.Commands.Empty) throw new InvalidOperationException("hero_busy");
        var unit=record || command=="move_to" ? null : Unit(args);
        if (unit==hero) throw new ArgumentException("self");
        float Coord(string key)=>Number(args[key],-10000,10000);
        var point=unit?.Position ?? new Vector3(Coord("x"),Coord("y"),Coord("z"));
        var talk=command=="interact";
        if (talk && !(unit.SelectClickInteraction(hero) is DialogOnClick))
            throw new InvalidOperationException("no_dialog_interaction");
        float radius=unit==null ? 0.6f : 1.9f;
        var last=hero.Position;
        var distance=Vector3.Distance(last,point);
        var door=ClosedDoors().FirstOrDefault(o=>CrossesDoor(last,point,o.Position));
        if (door!=null) {job.Finish("blocked",new {reason="closed_door",instance=door.UniqueId});return;}
        if (distance>40) throw new InvalidOperationException("target_too_far");
        if (!talk && distance<=radius) {job.Finish("ok",new {distance,alreadyThere=true});return;}
        UnitCommand cmd=talk ? new UnitInteractWithUnit(unit) : new UnitMoveTo(point,unit==null ? 0.1f : 1.2f);
        float[] Sample()=>new[]{hero.Position.x,hero.Position.y,hero.Position.z};
        var path=new List<float[]> {Sample()};
        var progress=Time.realtimeSinceStartup;
        awaitingDialog=talk;
        Begin(job,()=>{
            if (hero.View==null || (record ? !game.Player.Party.Contains(hero) || Unit(args)!=hero
                                          : hero!=game.Player.MainCharacter.Value) || (unit!=null && Unit(args)!=unit))
                throw new InvalidOperationException("actor_changed");
            var now=hero.Position;
            if (Vector3.Distance(now,last)>0.2f) {
                last=now;
                progress=Time.realtimeSinceStartup;
                if (path.Count<256) path.Add(Sample());
            }
            var remaining=Vector3.Distance(now,unit?.Position ?? point);
            if (record && frames.Count<3 && hero.View.IsMoving() && remaining<distance*(.89f-.27f*frames.Count))
            {
                var anim=hero.View.AnimationManager?.LocoMotionHandle?.ActiveAnimation;
                if (anim!=null && anim.GetActiveClip())
                {
                    var clip=anim.GetActiveClip();
                    var phase=Mathf.Repeat(anim.GetTime()/Mathf.Max(.01f,clip.length),1);
                    var file=System.IO.Path.Combine(Folder,job.Id+"-"+frames.Count);
                    BladePoses.Preview(file,hero,angle,clip.name,phase);
                    frames.Add(new { clip=clip.name, phase, position=Sample(), files=new[] {file+".png",file+".json"} });
                }
            }
            var dialog=game.DialogController;
            bool opened=talk && dialog.Dialog!=null && dialog.FirstSpeaker==unit;
            bool arrived=!talk && remaining<=radius && !hero.View.IsMoving();
            bool stalled=Time.realtimeSinceStartup-progress>6;
            if (!opened && !arrived && !stalled && (!cmd.IsFinished || (talk && cmd.Result==UnitCommand.ResultType.Success))) return false;
            path.Add(Sample());
            job.Finish(opened || arrived ? "ok" : "unreachable",new {path,remaining,frames,result=cmd.Result.ToString(),
                dialog=opened ? dialog.Dialog.AssetGuid.ToString() : null});
            return true;
        },()=>{
            if (!cmd.IsFinished && hero.Commands.Raw.Contains(cmd)) {
                cmd.Interrupt();
                hero.View?.StopMoving();
            }
        });
        hero.Commands.Run(cmd);
    }
}
