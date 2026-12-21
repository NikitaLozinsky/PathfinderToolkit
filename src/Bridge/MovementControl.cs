using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.View.MapObjects;
using Kingmaker.EntitySystem.Entities;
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

    static void Move(ActionState job,string command)
    {
        var game=Game.Instance;
        var hero=game.Player.MainCharacter.Value;
        if (hero?.View==null || !hero.IsDirectlyControllable || hero.IsInCombat ||
            hero.View.IsMoving() || !hero.Commands.Empty) throw new InvalidOperationException("hero_busy");
        var args=job.Args;
        var unit=command=="move_to" ? null : Unit(args);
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
            if (hero!=game.Player.MainCharacter.Value || hero.View==null || (unit!=null && Unit(args)!=unit))
                throw new InvalidOperationException("actor_changed");
            var now=hero.Position;
            if (Vector3.Distance(now,last)>0.2f) {
                last=now;
                progress=Time.realtimeSinceStartup;
                if (path.Count<256) path.Add(Sample());
            }
            var remaining=Vector3.Distance(now,unit?.Position ?? point);
            var dialog=game.DialogController;
            bool opened=talk && dialog.Dialog!=null && dialog.FirstSpeaker==unit;
            bool arrived=!talk && remaining<=radius && !hero.View.IsMoving();
            bool stalled=Time.realtimeSinceStartup-progress>6;
            if (!opened && !arrived && !stalled && (!cmd.IsFinished || (talk && cmd.Result==UnitCommand.ResultType.Success))) return false;
            path.Add(Sample());
            job.Finish(opened || arrived ? "ok" : "unreachable",new {path,remaining,result=cmd.Result.ToString(),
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
