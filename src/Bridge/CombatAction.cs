using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.UI.UnitSettings;
using Kingmaker.UnitLogic.Abilities;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class CombatLab
{
    static string Guard(Wire r,UnitEntityData actor,UnitEntityData target,UnitEntityData neighbor,AbilityData ability)
    {
        // The frame changes between reads. Bind the actual preconditions, including loaded DLL and slot source.
        var data=new {session,r.pid,generation,r.area,r.gameId,r.mode,r.inCombat,r.paused,
            actor=Identity(actor),target=Identity(target),neighbor=neighbor==null ? null : Identity(neighbor),
            variant=Variant(ability),mod=r.modInfo?.id,mvid=r.modInfo?.mvid};
        using var sha=SHA256.Create();
        return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(data)))).Replace("-","");
    }

    static string actionId, actionTrace, actionGuard, status, result;
    static int acceptedFrame, startedFrame, finishedFrame;
    static UnitCommand command;
    static object ActionReport() => actionId==null ? null : new {
        actionId, trace=actionTrace, mode=TrialMode, status, result, acceptedFrame, startedFrame, finishedFrame
    };

    static void LogAction(string state)
    {
        status=state;
        Directory.CreateDirectory(Control.Folder);
        File.AppendAllText(Path.Combine(Control.Folder,"combat.jsonl"),JsonConvert.SerializeObject(ActionReport())+"\n");
    }

    static object Use(Wire reply,JObject q,string save)
    {
        object Block(string reason) => new {ok=false,reason};
        if (!InTrial) return Block("combat_session_required");
        string id=(string)q["actionId"], recording=(string)q["trace"], guard=(string)q["guard"];
        if (!Guid.TryParseExact(id,"N",out _)) return Block("invalid_action");
        if (actionId!=null)
            return actionId==id && actionTrace==recording && guard==actionGuard ? ActionReport() : Block("already_accepted");
        if (trace==null || recording!=trace.Id || trace.Closed!=null || trace.Generation!=generation)
            return Block("inactive_trace");
        var game=Game.Instance;
        if (game.IsPaused || game.CurrentMode.ToString()!="Default" || game.IsFullScreenUI ||
            game.DialogController.Dialog!=null || game.LevelUpController!=null || reply.umm==true)
            return Block("mode_blocked");
        var now=JObject.FromObject(Snapshot(reply,trace.Query,save,out var actor,out var target,out var ability));
        if (!(bool)now["ok"]) return Block((string)now["reason"]);
        if (guard==null || trace.GuardToken!=guard || (string)now["guard"]!=guard) return Block("preconditions_changed");
        if (ability==null || !ability.HasRequiredParams || actor!=target && !target.IsPlayersEnemy ||
            actor==target && ability.Range!=AbilityRange.Personal || (string)now["selected"]["resource"]["kind"] is not ("pool" or "spontaneous"))
            return Block("unsupported_ability");

        actionId=id;
        actionTrace=recording;
        actionGuard=guard;
        acceptedFrame=reply.frame;
        LogAction("accepted");
        try
        {
            if (TrialMode=="manual")
            {
                // Operator chooses a single action from the CLI. Use the game's action-bar and targeting handlers.
                var slot=new MechanicActionBarSlotAbility {Unit=actor,Ability=ability};
                slot.OnClick();
                if (target!=actor)
                {
                    var ui=game.SelectedAbilityHandler;
                    if (ui.SelectedAbility!=ability || !ui.OnClick(Ground(ability) ? null : target.View.gameObject,target.Position,0))
                        throw new InvalidOperationException("slot_refused");
                }
                command=actor.Commands.Raw.OfType<UnitUseAbility>().SingleOrDefault(c=>ReferenceEquals(c.Ability,ability));
            }
            else
            {
                command=UnitUseAbility.CreateCastCommand(ability,Aim(ability,target));
                if (command is not UnitUseAbility) throw new InvalidOperationException("not_a_cast");
                command.CreatedByPlayer=true;
                actor.Commands.Run(command);
            }
            LogAction(command==null ? "unconfirmed" : "queued");
            ObserveAction();
        }
        catch (Exception ex)
        {
            result=ex.Message;
            command=null;
            LogAction("unknown");
        }
        return ActionReport();
    }

    static void ObserveAction()
    {
        if (command==null) return;
        if (command.IsStarted && startedFrame==0)
        {
            startedFrame=Time.frameCount;
            LogAction("started");
        }
        if (command.IsFinished)
        {
            finishedFrame=Time.frameCount;
            result=command.Result.ToString();
            command=null;
            LogAction("finished");
        }
    }
}
