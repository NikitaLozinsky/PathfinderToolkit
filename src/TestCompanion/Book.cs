using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Controllers.Rest;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.GameModes;
using Kingmaker.Localization;
using Kingmaker.PubSubSystem;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    const string Tavern = "b26580337dda58842b000e529add0de9";
    const string Greeting = "c4154dc59cc9a464baceee79f2032b76";
    const string AskBook = "1fc0fbcb974096f44acad0813bbb2506";
    const string Reply = "f401774b6096b2047b1764dcbd778e78";
    static BlueprintCue bookReaction, bookRest;
    static BlueprintDialog bookDialog;
    static BlueprintAnswer question;
    static readonly RestListener listener = new RestListener();

    static IEnumerable<BlueprintScriptableObject> BookBlueprints()
    {
        BlueprintCue Line(string id, string key)
        {
            var speaker = new DialogSpeaker();
            Set(speaker, "m_Blueprint", Ref<BlueprintUnitReference>(Id_Companion));
            return new BlueprintCue {
                name = Prefix + key, AssetGuid = BlueprintGuid.Parse(id), Speaker = speaker, ShowOnce = true,
                Text = new LocalizedString { Key = Prefix + key }, Conditions = new ConditionsChecker(),
                OnShow = new ActionList(), OnStop = new ActionList(),
                Answers = new List<BlueprintAnswerBaseReference>(), Continue = new CueSelection()
            };
        }
        bookReaction = Line(Id_BookReaction, "BookReaction");
        bookReaction.name = Name_BookReaction;
        bookReaction.Conditions.Conditions = new Condition[] { new CanComment() };
        bookReaction.Continue.Cues.Add(Ref<BlueprintCueBaseReference>(Reply));
        yield return bookReaction;
        bookRest = Line(Id_BookRest, "BookRest");
        bookRest.name = Name_BookRest;
        yield return bookRest;
        yield return bookDialog = new BlueprintDialog {
            name = Name_BookDialog, AssetGuid = BlueprintGuid.Parse(Id_BookDialog),
            FirstCue = new CueSelection { Cues = new List<BlueprintCueBaseReference> { Ref<BlueprintCueBaseReference>(Id_BookRest) } },
            Conditions = new ConditionsChecker(), StartActions = new ActionList(), FinishActions = new ActionList(),
            ReplaceActions = new ActionList()
        };
    }

    static bool Seen(BlueprintCue cue) => Game.Instance.Player.Dialog.ShownCues.Contains(cue);
    static UnitEntityData Present()
    {
        var units = Game.Instance.Player.AllCrossSceneUnits.Where(x => x.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion).Take(2).ToArray();
        if (units.Length != 1) return null;
        var u = units[0];
        return u.IsInGame && !u.DestroyMark && u.View && !u.Descriptor.State.IsDead && !u.Descriptor.State.IsUnconscious &&
            u.Get<UnitPartCompanion>()?.State == CompanionState.InParty && Game.Instance.Player.Party.Contains(u) ? u : null;
    }

    static bool OriginalPath(int offset) => question?.NextCue?.Strategy == Strategy.First &&
        question.NextCue.Cues.Count == offset + 1 && question.NextCue.Cues[offset]?.GetBlueprint()?.AssetGuid.ToString() == Reply &&
        (offset == 0 || question.NextCue.Cues[0]?.GetBlueprint() == bookReaction);

    sealed class CanComment : Condition
    {
        protected override string GetConditionCaption() => "Sentry present at the tavern conversation";
        protected override bool CheckCondition() => OriginalPath(1) && Present() != null && !Seen(bookRest) &&
            Game.Instance.DialogController.Dialog?.AssetGuid.ToString() == Tavern &&
            Game.Instance.DialogController.CurrentCue?.AssetGuid.ToString() == Greeting;
    }

    static void InstallBookReaction()
    {
        question = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(AskBook)) as BlueprintAnswer;
        if (!OriginalPath(0)) { mod.Logger.Log("Book reaction skipped: changed continuation"); return; }
        question.NextCue.Cues.Insert(0, Ref<BlueprintCueBaseReference>(Id_BookReaction));
        EventBus.Subscribe(listener);
    }

    sealed class RestListener : IRestFinishedHandler
    {
        public object Pending;
        public int Success;
        public void HandleRestFinished(RestStatus status)
        {
            if (!status.RestSucceeded || status.Result != RestResult.Success) return;
            Success++;
            if (Seen(bookReaction) && !Seen(bookRest) && Present() != null) Pending = Game.Instance.Player;
        }
    }

    static void TryBookRest(Game game)
    {
        if (listener.Pending == null) return;
        if (!ReferenceEquals(listener.Pending, game.Player) || Seen(bookRest)) { listener.Pending = null; return; }
        if (game.CurrentMode != GameModeType.Default || game.Player.IsInCombat || game.DialogController.Dialog != null ||
            game.Player.Dialog.Scheduled != null || !Seen(bookReaction)) return;
        var u = Present();
        listener.Pending = null;
        if (u != null) game.DialogController.StartDialogWithUnit(bookDialog, u, game.Player.MainCharacter.Value);
    }

    static string BookStep(string action, UnitEntityData u)
    {
        var game = Game.Instance;
        var player = game.Player;
        var dc = game.DialogController;
        var tavern = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(Tavern)) as BlueprintDialog;
        if (!OriginalPath(1) || tavern == null) throw new InvalidOperationException("changed_book_route");
        bool At(string id) => dc.Dialog == tavern && dc.CurrentCue?.AssetGuid.ToString() == id;
        switch (action)
        {
            case "read": break;
            case "open" when dc.Dialog == null && game.CurrentMode == GameModeType.Default:
                dc.StartDialogWithoutTarget(tavern, null, player.MainCharacter.Value);
                break;
            case "ask" when At(Greeting) && dc.Answers.Contains(question):
                dc.SelectAnswer(question);
                break;
            case "conflict" when At(Greeting) && dc.Answers.Contains(question):
                // Another mod inserted an alternative between our line and the original.
                var list = question.NextCue.Cues;
                var other = Ref<BlueprintCueBaseReference>(Id_CampCue);
                list.Insert(1, other);
                try { dc.SelectAnswer(question); }
                finally { list.Remove(other); }
                break;
            case "next" when dc.CurrentCue == bookReaction && dc.CurrentSpeaker == u:
                dc.SelectAnswer(tavern.GetContinueAnswer());
                break;
            case "close" when At(Reply) || At(Id_CampCue) || (dc.Dialog == bookDialog && dc.CurrentCue == bookRest):
                dc.StopDialog();
                break;
            case "rest" when dc.Dialog == null && game.CurrentMode == GameModeType.Default && Present() == u:
                player.Camping.Init();
                game.RestController.StartScripted(false, false);
                break;
            default: throw new InvalidOperationException("book_action_blocked");
        }
        return JsonConvert.SerializeObject(new {
            action, u.UniqueId, cue = dc.CurrentCue?.AssetGuid.ToString(), dialog = dc.Dialog?.AssetGuid.ToString(),
            speaker = dc.CurrentSpeaker == u, active = Present() == u, reacted = Seen(bookReaction), rested = Seen(bookRest),
            answers = dc.Answers.Select(a => a.AssetGuid.ToString()).ToArray(),
            listener.Success, hours = player.GameTime.TotalHours, mode = game.CurrentMode.ToString()
        });
    }
}
