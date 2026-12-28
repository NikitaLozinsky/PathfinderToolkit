using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Controllers.Dialog;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Kingmaker.PubSubSystem;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    const string CompanionsSequence = "fec3b6f28610c8a48a239f148ed3ed60";
    static readonly string[] FinalIds = { Id_FinalFriend, Id_FinalLove, Id_FinalLeft, Id_FinalPage, Id_FinalPreview };
    static BlueprintBookPage finalPage;
    static BlueprintDialog preview;
    static BlueprintCueSequence companions;

    static void FinalStrings(LocalizationPack pack, bool ru)
    {
        pack.PutString(Prefix + Id_FinalFriend, ru ?
            "Дозорная учила новобранцев распознавать поддельные печати. Каждый год в день окончания похода она встречалась с командором за кружкой эля. О службе в этот вечер друзья не говорили." :
            "The sentry taught recruits to spot forged seals. Every year on the anniversary of the campaign’s end she met the Commander for an ale. The friends never talked shop that evening.");
        pack.PutString(Prefix + Id_FinalLove, ru ?
            "Первое письмо командору Дозорная запечатала знакомой печатью. К зиме письма стали не нужны. В их общем доме у окна стояли два кресла и полка с книгами." :
            "The sentry sealed her first letter to the Commander with a familiar stamp. By winter they had no need of letters. Their home had two chairs by the window and a shelf of books.");
        pack.PutString(Prefix + Id_FinalLeft, ru ?
            "После ухода Дозорной на её пост заступил другой страж. Спустя годы караванщики всё ещё вспоминали женщину, которая проверяла каждую печать на дороге в Кенабрес." :
            "Another guard took the sentry’s post when she left. Years later, caravan drivers still remembered a woman who checked every seal on the road to Kenabres.");
    }

    static string Ending()
    {
        var units = Game.Instance.Player.AllCrossSceneUnits.Where(u => u.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion).Take(2).ToArray();
        if (units.Length != 1) return null;
        var state = units[0].Get<UnitPartCompanion>()?.State;
        if (state == CompanionState.ExCompanion) return Id_FinalLeft;
        if (state != CompanionState.Remote && state != CompanionState.InParty || units[0].Descriptor.State.IsDead) return null;
        var (stage, trust, rest) = Relationship();
        if (!rest || trust != 2 || stage == null) return null;
        return stage.Name switch {
            "Дружба" => Id_FinalFriend,
            "Роман" or "Примирение" => Id_FinalLove,
            _ => null
        };
    }

    sealed class HasEnding : Condition
    {
        public string Id;
        protected override string GetConditionCaption() => Id ?? "Sentry ending";
        protected override bool CheckCondition() => Id == null ? Ending() != null : Ending() == Id;
    }

    static ConditionsChecker EndingCondition(string id = null) =>
        new ConditionsChecker { Conditions = new Condition[] { new HasEnding { Id = id } } };

    static IEnumerable<BlueprintScriptableObject> FinalBlueprints()
    {
        var names = new[] { Name_FinalFriend, Name_FinalLove, Name_FinalLeft };
        for (int i = 0; i < names.Length; i++)
            yield return new BlueprintCue {
                name = names[i], AssetGuid = BlueprintGuid.Parse(FinalIds[i]),
                Text = new LocalizedString { Key = Prefix + FinalIds[i] }, Speaker = new DialogSpeaker { NoSpeaker = true },
                Conditions = EndingCondition(FinalIds[i]), OnShow = new ActionList(), OnStop = new ActionList(),
                Continue = new CueSelection(), Answers = new List<BlueprintAnswerBaseReference>()
            };
        // Use the native companion page navigation and background, without another companion's portrait.
        var model = (BlueprintBookPage)ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse("8534fc624cc202148add7b96510d7842"));
        yield return finalPage = new BlueprintBookPage {
            name = Name_FinalPage, AssetGuid = BlueprintGuid.Parse(Id_FinalPage), Title = new LocalizedString { Key = Prefix + "Name" },
            OnShow = new ActionList(), Conditions = EndingCondition(), ImageLink = model.ImageLink,
            Cues = FinalIds.Take(3).Select(Ref<BlueprintCueBaseReference>).ToList(),
            Answers = model.Answers.ToList()
        };
        yield return preview = new BlueprintDialog {
            name = Name_FinalPreview, AssetGuid = BlueprintGuid.Parse(Id_FinalPreview), Type = DialogType.Epilogue,
            FirstCue = new CueSelection { Cues = new List<BlueprintCueBaseReference> { Ref<BlueprintCueBaseReference>(Id_FinalPage) } },
            Conditions = new ConditionsChecker(), StartActions = new ActionList(), FinishActions = new ActionList(), ReplaceActions = new ActionList()
        };
    }

    static void InstallFinalPage()
    {
        companions = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(CompanionsSequence)) as BlueprintCueSequence;
        if (companions == null) { mod.Logger.Log("Missing companion epilogue sequence"); return; }
        companions.Cues.Add(Ref<BlueprintCueBaseReference>(Id_FinalPage));
    }

    sealed class PageObserver : IBookPageHandler
    {
        public int Count;
        public string Cue, Text;
        public void HandleOnBookPageShow(BlueprintBookPage page, List<CueShowData> cues, List<BlueprintAnswer> answers)
        {
            if (page != finalPage) return;
            Count++;
            var line = cues.Single().Cue;
            Cue = line.AssetGuid.ToString();
            Text = line.DisplayText;
        }
    }

    static PageObserver observed;
    static int stepIndex;
    // Isolated chapter-six rehearsal only. No saves and no changes to campaign quest IDs.
    static string FinalStep(string action)
    {
        var game = Game.Instance;
        var p = game.Player;
        var dc = game.DialogController;
        if (companions.Cues.Count(c => c.GetBlueprint() == finalPage) != 1) throw new InvalidOperationException("page_conflict");
        if (action == "close" && dc.Dialog == preview)
        {
            dc.StopDialog();
            EventBus.Unsubscribe(observed);
        }
        else if (action != "read")
        {
            if (dc.Dialog != null || new[] { "prepare", "friend", "love", "left" }.ElementAtOrDefault(stepIndex) != action)
                throw new InvalidOperationException("unexpected_final_step");
            stepIndex++;
            BlueprintAnswer Answer(string key) => (BlueprintAnswer)ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(BondIds[key]));
            if (action == "prepare")
            {
                if (p.AllCrossSceneUnits.Any(u=>u.OriginalBlueprint?.AssetGuid.ToString()==Id_Companion) ||
                    Seen(bookRest) || Relationship().trust != 0 || finalPage.CanShow() ||
                    p.QuestBook.GetQuestState(seal) != Kingmaker.AreaLogic.QuestSystem.QuestState.None ||
                    BondIds.Keys.Any(k=>p.Dialog.SelectedAnswers.Contains(Answer(k)))) throw new InvalidOperationException("dirty_fixture");
                var unit = game.EntityCreator.SpawnUnit((BlueprintUnit)ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(Id_Companion)),
                    p.MainCharacter.Value.Position, UnityEngine.Quaternion.identity, p.CrossSceneState);
                unit.Ensure<UnitPartCompanion>().SetState(CompanionState.Remote);
                unit.IsInGame = false;
                return JsonConvert.SerializeObject(new { action, p.Chapter, unit.UniqueId });
            }
            if (action == "friend")
            {
                if (Sentry().Get<UnitPartCompanion>()?.State != CompanionState.Remote)
                    throw new InvalidOperationException("fixture_not_in_reserve");
                p.Dialog.ShownCues.Add(bookRest);
                p.Dialog.SelectedAnswers.Add(Answer("BondFriends"));
                if (finalPage.CanShow()) throw new InvalidOperationException("early_slide");
                for (int i = 0; i < 3; i++) p.QuestBook.CompleteObjective(goals[i]);
            }
            else if (action == "love")
            {
                p.Dialog.SelectedAnswers.Remove(Answer("BondFriends"));
                p.Dialog.SelectedAnswers.Add(Answer("BondFlirt"));
                p.Dialog.SelectedAnswers.Add(Answer("BondCourt"));
            }
            else Sentry().Get<UnitPartCompanion>().SetState(CompanionState.ExCompanion);
            var sequence = new CueSequence(companions);
            BlueprintCueBase next;
            do { next = sequence.PollNextCue(); } while (next != null && next != finalPage);
            if (next != finalPage) throw new InvalidOperationException("no_ending_" + Relationship());
            observed = new PageObserver();
            EventBus.Subscribe(observed);
            dc.StartDialogWithoutTarget(preview, null, p.MainCharacter.Value);
        }
        return JsonConvert.SerializeObject(new { action, p.Chapter, selected = Ending(), observed.Count, observed.Cue, observed.Text,
            active = dc.Dialog == preview, sequence = companions.CanShow(), state = Sentry().Get<UnitPartCompanion>().State.ToString() });
    }
}
