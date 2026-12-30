using System;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Visual.Animation;
using Kingmaker.Visual.Animation.Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem.Blueprints;

namespace PathfinderToolkit;

internal static partial class Control
{
    static void DialogAction(ActionState job,string command)
    {
        var game=Game.Instance;
        var dc=game.DialogController;
        var args=job.Args;
        string GuidArg(string key) => Guid.TryParseExact((string)args[key],"N",out var value)
            ? value.ToString("N") : throw new ArgumentException("invalid_"+key);
        var dialog=GuidArg("dialog");
        var unit=Unit(args);
        var hero=game.Player.MainCharacter.Value;
        bool Matches() => dc.Dialog?.AssetGuid.ToString()==dialog && dc.FirstSpeaker==unit;
        string Cue() => dc.CurrentCue?.AssetGuid.ToString();
        string Clip() => (AccessTools.Field(dc.GetType(),"m_CurrentSpeakerAnimation")?.GetValue(dc)
            as UnitAnimationActionHandle)?.ActiveAnimation?.GetActiveClip()?.name;
        object Snapshot() => new {instance=unit.UniqueId,dialog,active=dc.Dialog!=null,cue=Cue(),
            speaker=dc.CurrentSpeaker?.UniqueId,
            animation=dc.CurrentCue?.Animation.ToString(),clip=Clip(),
            position=dc.CurrentSpeaker==null ? null :
                new[]{dc.CurrentSpeaker.Position.x,dc.CurrentSpeaker.Position.y,dc.CurrentSpeaker.Position.z},
            next=dc.Dialog?.GetContinueAnswer()?.AssetGuid.ToString(),
            exit=dc.Dialog?.GetExitAnswer()?.AssetGuid.ToString(),
            answers=dc.Dialog==null ? Array.Empty<string>() : dc.Answers.Where(StoryProbe.Available)
                .Select(a=>a.AssetGuid.ToString()).ToArray()};
        var before=Cue();
        var opening=command=="dialog_open";
        var closing=command=="dialog_close";
        if (opening) {
            if (mode!="lab" || dc.Dialog!=null || hero?.View==null || hero==unit ||
                !game.Player.Party.Contains(unit) || !hero.Commands.Empty || hero.View.IsMoving())
                throw new InvalidOperationException("dialog_open_blocked");
            var blueprint=ResourcesLibrary.TryGetBlueprint<BlueprintDialog>(dialog)
                ?? throw new ArgumentException("dialog_not_found");
            dc.StartDialogWithUnit(blueprint,unit,hero);
        } else {
            if (!Matches()) throw new InvalidOperationException("dialog_changed");
            if (command=="dialog_state") {job.Finish("ok",Snapshot());return;}
            if (before!=GuidArg("cue")) throw new InvalidOperationException("cue_changed");
            if (closing) dc.StopDialog();
            else {
                var answer=GuidArg("answer");
                var choice=dc.Answers.SingleOrDefault(a=>a?.AssetGuid.ToString()==answer);
                if (!StoryProbe.Available(choice)) throw new InvalidOperationException("answer_unavailable");
                dc.SelectAnswer(choice);
            }
        }
        // Only observe on subsequent frames. Never reissue a choice on timeout or poll.
        awaitingDialog=true;
        Begin(job,()=>{
            if (dc.Dialog==null) {
                if (opening) return false;
            } else {
                if (!Matches()) throw new InvalidOperationException("dialog_changed");
                if (closing || Cue()==null || Cue()==before) return false;
            }
            job.Finish("ok",Snapshot());
            return true;
        },null);
    }
}
