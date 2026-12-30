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
    private static bool staged;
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
            lists=dc.CurrentCue?.Answers.OfType<BlueprintAnswersList>().Where(x=>dc.LocalShownAnswerLists.Contains(x)).Select(x=>x.AssetGuid).ToArray(),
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
            bool kanerah=arg=="3b3494309e81a3e489767449ed22d2f9|actors";
            if (kanerah) arg=arg.Split('|')[0];
            if (!kanerah && arg!="0d62b704677dbda4f9c1cb173ce0aa4b") throw new InvalidOperationException("fixture_blocked");
            if (game.Player.IsInCombat) throw new InvalidOperationException("fixture_combat");
            if (dc.Dialog!=null || game.Player.Dialog.Scheduled!=null) throw new InvalidOperationException("fixture_dialog_busy");
            if (game.CurrentMode!=GameModeType.Default)
                throw new InvalidOperationException("fixture_mode_"+game.CurrentMode);
            var dialog=ResourcesLibrary.TryGetBlueprint<BlueprintDialog>(arg);
            if (!dialog) throw new InvalidOperationException("fixture_missing");
            var hero=game.Player.MainCharacter.Value;
            if (kanerah)
            {
                if (staged) throw new InvalidOperationException("fixture_already_attempted");
                staged=true;
                StoryTimeline.Fixture(arg);
                // Isolated read-only lab. Keep the real Cue.CanShow distance and speaker checks.
                int side=1;
                foreach (string speakerId in new[]{"f1c0b181a534f4940ae17f243a5968ec","e0449cfcf8ad6084ebfc161fb73e9a27"})
                {
                    var bp=ResourcesLibrary.TryGetBlueprint<BlueprintUnit>(speakerId);
                    if (!bp) throw new InvalidOperationException("speaker_missing");
                    if (!game.State.Units.Any(u=>u.Blueprint==bp && u.IsInGame && !u.Descriptor.State.IsDead &&
                        UnityEngine.Vector3.Distance(u.Position,hero.Position)<game.BlueprintRoot.Dialog.SpeakerRange))
                        game.EntityCreator.SpawnUnit(bp,hero.Position+UnityEngine.Vector3.right*side,
                            UnityEngine.Quaternion.identity,game.State.LoadedAreaState.MainState);
                    side=-1;
                }
            }
            dc.StartDialogWithoutTarget(dialog,null,hero);
            return "scheduled";
        }
        var p=(arg??"").Split('|');
        if (p.Length!=(command=="dialog_select"?5:2) || p.Any(x=>!Guid.TryParseExact(x,"N",out _)) || p[0]!=area)
            throw new InvalidOperationException("invalid_dialog_context");
        var id=p[1];
        bool pending=(bool)Scheduled.GetValue(dc) || (dc.Dialog!=null && game.CurrentMode==GameModeType.Cutscene);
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
