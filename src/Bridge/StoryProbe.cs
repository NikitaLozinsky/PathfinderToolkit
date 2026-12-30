using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.Etudes;
using Kingmaker.Assets.Designers.EventConditionActionSystem.Conditions;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem.Blueprints;

namespace PathfinderToolkit;

internal static class StoryProbe
{
    internal static readonly bool Enabled = Array.Exists(
        Environment.GetCommandLineArgs(),
        a => string.Equals(a, "-pfstory", StringComparison.Ordinal));

    internal static bool IsStoryCommand(string cmd) =>
        cmd == "dialog_open" || cmd == "dialog_state" || cmd == "dialog_select" || cmd == "dialog_close";

    internal static bool Available(BlueprintAnswer a) =>
        a != null && a.CanShow() && a.CanSelect() &&
        a.CharacterSelection.SelectionType != Kingmaker.DialogSystem.CharacterSelection.Type.Manual;

    private static bool prepared;

    // This lab step supplies one missing DialogSeen prerequisite without executing unrelated FinishActions.
    internal static void Prepare(Wire r, string arg, string profile)
    {
        void Block(string reason) { r.state="blocked"; r.reason=reason; }
        if (!Enabled || !r.isolated || !Environment.GetCommandLineArgs().Contains("-pfdrive=lab") ||
            !Environment.GetCommandLineArgs().Contains("-pfstorylab"))
        { Block("lab_required"); return; }
        if (prepared) { Block("lab_already_attempted"); return; }
        var p=(arg??"").Split('|');
        if (p.Length!=7 || p[1]!=profile || p.Where((_,i)=>i!=1).Any(s=>!Guid.TryParseExact(s,"N",out _)))
        { Block("invalid_lab_context"); return; }
        var game=Game.Instance;
        var dc=game.DialogController;
        if (r.area!=p[2] || dc.Dialog?.AssetGuid.ToString()!=p[3] || dc.CurrentCue?.AssetGuid.ToString()!=p[4] ||
            game.Player.IsInCombat || game.IsPaused || game.CurrentMode!=Kingmaker.GameModes.GameModeType.Dialog)
        { Block("lab_scene_changed"); return; }
        var answer=ResourcesLibrary.TryGetBlueprint<BlueprintAnswer>(p[5]);
        var prerequisite=ResourcesLibrary.TryGetBlueprint<BlueprintDialog>(p[6]);
        if (answer==null || prerequisite==null || !dc.CurrentCue.Answers.Any(item=>
            item.Get() is BlueprintAnswersList list && dc.LocalShownAnswerLists.Contains(list) &&
            list.Answers.Any(a=>a.Get()==answer)) || dc.Answers.Contains(answer) ||
            game.Player.Dialog.SelectedAnswers.Contains(answer) || game.Player.Dialog.ShownDialogs.Contains(prerequisite))
        { Block("lab_precondition"); return; }
        var conditions=answer.ShowConditions;
        var missing=conditions?.Conditions?.Where(c=>!c.Check()).ToArray();
        if (conditions?.Operation!=Kingmaker.ElementsSystem.Operation.And || missing?.Length!=1 ||
            !(missing[0] is DialogSeen seen) || seen.Not || seen.Dialog!=prerequisite)
        { Block("lab_other_requirements"); return; }
        prepared=true;
        StoryTimeline.Fixture(p[6],new {actionId=p[0],kind="mark_dialog_seen",target=p[5]});
        if (!game.Player.Dialog.ShownDialogs.Add(prerequisite) || !conditions.Check())
        { Block("lab_unconfirmed"); return; }
        r.control=Newtonsoft.Json.JsonConvert.SerializeObject(new {actionId=p[0],kind="mark_dialog_seen",
            guid=p[6],before=false,after=true,target=p[5],mode="lab"});
    }

    internal static void Observe(Wire r, string arg)
    {
        if (!IsStoryCommand(r.command)) return;
        if (!Enabled)
        {
            r.state = "blocked";
            r.reason = "story_disabled";
            return;
        }

        var dc = Game.Instance?.DialogController;
        var player = Game.Instance?.Player;
        if (dc == null || player == null)
        {
            r.state = "blocked";
            r.reason = "dialog_controller_missing";
            return;
        }

        if (r.command == "dialog_open")
        {
            var parts = (arg ?? "").Split('|');
            if (parts.Length != 2 || parts[0].Length != 32 || parts[1].Length != 32)
            {
                r.state = "blocked";
                r.reason = "invalid_dialog_arg";
                return;
            }
            var dialog = ResourcesLibrary.TryGetBlueprint<BlueprintDialog>(parts[0]);
            if (dialog == null)
            {
                r.state = "blocked";
                r.reason = "dialog_not_found";
                return;
            }
            var unit = player.Party.FirstOrDefault(u =>
                u?.Blueprint != null &&
                string.Equals(u.Blueprint.AssetGuid.ToString(), parts[1], StringComparison.OrdinalIgnoreCase))
                ?? Game.Instance.LoadedAreaState?.AllEntityData?.OfType<Kingmaker.EntitySystem.Entities.UnitEntityData>().FirstOrDefault(u =>
                    u != null && u.IsInGame && !u.DestroyMark &&
                    (string.Equals(u.OriginalBlueprint?.AssetGuid.ToString(), parts[1], StringComparison.OrdinalIgnoreCase) ||
                     string.Equals(u.Blueprint?.AssetGuid.ToString(), parts[1], StringComparison.OrdinalIgnoreCase)));
            if (unit == null)
            {
                r.state = "blocked";
                r.reason = "companion_not_in_party";
                return;
            }
            if (dc.Dialog != null)
            {
                r.state = "blocked";
                r.reason = "dialog_already_open";
                return;
            }
            dc.StartDialogWithUnit(dialog, unit, player.MainCharacter.Value);
            FillDialogState(r, dc, player, null);
            return;
        }

        if (r.command == "dialog_select")
        {
            string targetGuid = (arg ?? "").Trim();
            if (targetGuid.Length != 32)
            {
                r.state = "blocked";
                r.reason = "invalid_answer_guid";
                return;
            }
            if (dc.Dialog == null || dc.CurrentCue == null)
            {
                r.state = "blocked";
                r.reason = "no_active_dialog";
                return;
            }
            var answer = dc.Answers?.FirstOrDefault(a =>
                a != null && string.Equals(a.AssetGuid.ToString(), targetGuid, StringComparison.OrdinalIgnoreCase));
            if (!Available(answer))
            {
                FillDialogState(r, dc, player, null);
                r.state = "blocked";
                r.reason = "answer_unavailable";
                return;
            }
            // Invoke the real game controller once so SelectedAnswers and OnSelect run natively.
            dc.SelectAnswer(answer);
            FillDialogState(r, dc, player, null);
            return;
        }

        if (r.command == "dialog_close")
        {
            if (dc.Dialog != null)
                dc.StopDialog();
            FillDialogState(r, dc, player, null);
            return;
        }

        // dialog_state
        FillDialogState(r, dc, player, arg);
    }

    private static void FillDialogState(Wire r, Kingmaker.Controllers.Dialog.DialogController dc, Player player, string arg)
    {
        r.dialogActive = dc.Dialog != null;
        r.dialogGuid = dc.Dialog?.AssetGuid.ToString();
        r.cueGuid = dc.CurrentCue?.AssetGuid.ToString();
        r.answerLists = dc.CurrentCue?.Answers == null
            ? Array.Empty<string>()
            : dc.CurrentCue.Answers
                .Select(a => a?.Get()?.AssetGuid.ToString())
                .Where(g => !string.IsNullOrEmpty(g))
                .ToArray();
        r.answers = dc.Answers == null
            ? Array.Empty<string>()
            : dc.Answers
                .Where(a => a != null && a.CanShow())
                .Select(a => a.AssetGuid.ToString())
                .ToArray();

        // arg format for dialog_state: "etudeGuid1,etudeGuid2|answerGuid1,answerGuid2"
        var sections = (arg ?? "").Split('|');
        var etudeGuids = sections.Length > 0
            ? sections[0].Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries)
            : Array.Empty<string>();
        var checkAnswerGuids = sections.Length > 1
            ? sections[1].Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries)
            : Array.Empty<string>();

        if (etudeGuids.Length > 0)
        {
            r.etudeStates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (string eg in etudeGuids)
            {
                string g = eg.Trim();
                if (g.Length != 32) continue;
                var bp = ResourcesLibrary.TryGetBlueprint<BlueprintEtude>(g);
                r.etudeStates[g] = bp == null ? "Missing" : ReadEtudeState(player.EtudesSystem, bp);
            }
        }

        if (checkAnswerGuids.Length > 0)
        {
            var selectedSet = new HashSet<string>(
                player.Dialog.SelectedAnswers.Where(a => a != null).Select(a => a.AssetGuid.ToString()),
                StringComparer.OrdinalIgnoreCase);
            r.selectedHistory = checkAnswerGuids
                .Select(x => x.Trim())
                .Where(x => x.Length == 32 && selectedSet.Contains(x))
                .ToArray();
        }

        r.questStates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var q in player.QuestBook.Quests)
        {
            if (q?.Blueprint == null) continue;
            r.questStates[q.Blueprint.AssetGuid.ToString()] = q.State.ToString();
        }
    }

    private static string ReadEtudeState(EtudesSystem sys, BlueprintEtude bp)
    {
        if (sys.EtudeIsNotStarted(bp)) return "NotStarted";
        if (sys.EtudeIsCompleted(bp)) return "Completed";
        var fact = sys.Etudes.GetFact(bp);
        if (fact == null || (!fact.IsPlaying && !fact.CompletionInProgress)) return "Started";
        if (fact.CompletionInProgress) return "CompletionInProgress";
        if (fact.IsPlaying) return "Playing";
        return "Started";
    }
}
