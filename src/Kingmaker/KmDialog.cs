using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Root;
using Kingmaker.Controllers.Dialog;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.GameModes;
using Kingmaker.PubSubSystem;
using Newtonsoft.Json;

namespace PathfinderToolkit;

internal sealed class KmDialog : ISelectAnswerHandler
{
    private static readonly Dictionary<string,KmDialog> Choices = new();
    private static KmDialog pendingChoice;
    private static readonly System.Reflection.FieldInfo Scheduled = AccessTools.Field(typeof(DialogController),"m_CuePlayScheduled");
    private readonly string request;
    private BlueprintAnswer choice;
    private bool confirmed;
    private string result;

    private KmDialog(string request)
    {
        this.request=request;
    }

    public void HandleSelectAnswer(BlueprintAnswer answer)
    {
        if (answer==choice) confirmed=true;
    }

    private static string Block(BlueprintAnswer answer)
    {
        if (answer.CharacterSelection.SelectionType==CharacterSelection.Type.Manual) return "participant_required";
        if (!answer.IsAlignmentRequirementSatisfied) return "alignment";
        return answer.CanSelect() ? null : "select_conditions";
    }

    private static string Snapshot(string id, string status, string reason=null, string selected=null)
    {
        var dc=Game.Instance.DialogController;
        var answers=dc.Answers.Select(a=>{
            var blocked=Block(a);
            return new {guid=a.AssetGuid,text=a.DisplayText,kind=a.IsContinue()?"continue":a.IsExit()?"exit":"answer",
                available=blocked==null,reason=blocked,requiresParticipant=blocked=="participant_required"};
        }).ToArray();
        // Kingmaker's global save serializer omits anonymous properties.
        using var output=new System.IO.StringWriter();
        new JsonSerializer().Serialize(output,new {actionId=id,status,reason,selected,active=dc.Dialog!=null,
            dialog=dc.Dialog?.AssetGuid,cue=dc.CurrentCue?.AssetGuid,text=dc.CurrentCue?.DisplayText,
            historyCount=Game.Instance.Player.Dialog.SelectedAnswers.Count,answers});
        return output.ToString();
    }

    internal static string Handle(string command,string arg,string area)
    {
        var game=Game.Instance;
        var dc=game.DialogController;
        // CLI fixture only. A direct start is not evidence of story reachability.
        if (command=="dialog_open")
        {
            if (arg!="0d62b704677dbda4f9c1cb173ce0aa4b" || game.CurrentMode!=GameModeType.Default ||
                game.Player.IsInCombat || dc.Dialog!=null || game.Player.Dialog.Scheduled!=null)
                throw new InvalidOperationException("fixture_blocked");
            var dialog=ResourcesLibrary.TryGetBlueprint<BlueprintDialog>(arg);
            if (!dialog) throw new InvalidOperationException("fixture_missing");
            dc.StartDialogWithoutTarget(dialog,null,game.Player.MainCharacter.Value);
            return "scheduled";
        }
        var p=(arg??"").Split('|');
        if (p.Length!=(command=="dialog_select"?5:2) || p.Any(x=>!Guid.TryParseExact(x,"N",out _)) || p[0]!=area)
            throw new InvalidOperationException("invalid_dialog_context");
        var id=p[1];
        bool pending=(bool)Scheduled.GetValue(dc);
        if (!pending && pendingChoice!=null)
        {
            var completed=pendingChoice;
            pendingChoice=null;
            completed.result=Snapshot(completed.request.Split('|')[1],"ok",selected:completed.choice.AssetGuid);
        }
        if (command=="dialog_state")
            return Snapshot(id,pending?"running":dc.Dialog==null?"closed":"ok");
        if (Choices.TryGetValue(id,out var prior))
        {
            if (prior.request!=arg) return Snapshot(id,"blocked","action_conflict");
            if (prior.result!=null) return prior.result;
            return prior==pendingChoice ? Snapshot(id,"running") : Snapshot(id,"unknown","selection_unconfirmed");
        }
        if (Choices.Count>=1024) return Snapshot(id,"blocked","session_limit");
        var action=new KmDialog(arg);
        Choices.Add(id,action);
        string Reject(string reason) => action.result=Snapshot(id,"blocked",reason);
        if (dc.Dialog?.AssetGuid!=p[2]) return Reject("dialog_changed");
        if (dc.CurrentCue?.AssetGuid!=p[3]) return Reject("cue_changed");
        if (pending || !game.IsModeActive(GameModeType.Dialog) || game.Player.IsInCombat)
            return Reject("dialog_busy");
        var answer=dc.Answers.FirstOrDefault(a=>a.AssetGuid==p[4]);
        if (!answer) return Reject("answer_unavailable");
        var reason=Block(answer);
        if (reason!=null) return Reject(reason);
        action.choice=answer;
        using (EventBus.Subscribe(action)) dc.SelectAnswer(answer);
        if (!action.confirmed) return action.result=Snapshot(id,"unknown","selection_unconfirmed");
        if (dc.Dialog==null) return action.result=Snapshot(id,"ok",selected:p[4]);
        pendingChoice=action;
        return Snapshot(id,"running");
    }
}
