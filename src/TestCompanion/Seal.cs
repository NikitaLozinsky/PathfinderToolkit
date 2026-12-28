using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.Blueprints.Area;
using Kingmaker.Globalmap.Blueprints;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Quests;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Enums;
using Kingmaker.Localization;
using Kingmaker.UnitLogic.Interaction;
using Newtonsoft.Json;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    static readonly string[] SealAnswers = { Id_AcceptSeal, Id_StudySeal, Id_WarnAnswer, Id_HoldAnswer, Id_BreakAnswer, Id_SealLater };
    static readonly string[] Objectives = { Id_FindSeal, Id_ReportSeal, Id_WarnGate, Id_HoldPost, Id_BreakSeal };
    static IEnumerable<string> SealIds => Objectives.Concat(SealAnswers).Append(Id_SealQuest);
    static readonly string[] Choices = { "accept", "study", "warn", "hold", "break", "later" };
    static BlueprintQuest seal;
    static BlueprintQuestObjective[] goals;

    static void SealStrings(LocalizationPack pack, bool ru)
    {
        void Put(string key, string russian, string english) => pack.PutString(Prefix + key, ru ? russian : english);
        Put(Id_SealLater, "До встречи.", "Farewell.");
        Put(Id_SealQuest, "Оттиск на воске", "A Mark in Wax");
        Put("SealIntro", "Дозорная нашла пропуск с подозрительной печатью. За помощь она обещала 25 монет.", "The sentry offers 25 coins to check a suspicious seal on a pass.");
        Put("SealDone", "Подлог раскрыт. Дозорная выплатила 25 монет.", "Forgery exposed. The sentry paid 25 coins.");
        Put(Id_FindSeal, "Осмотреть восковую печать на пропуске Дозорной", "Examine the wax seal on the sentry’s pass");
        Put(Id_ReportSeal, "Обсудить с Дозорной зеркальный оттиск. Предупредить ворота или устроить засаду?", "Discuss the reversed stamp. Warn the gate or set an ambush?");
        Put(Id_WarnGate, "Стража у ворот получила предупреждение. Награда — 25 монет.", "Gate guards warned. Reward — 25 coins.");
        Put(Id_HoldPost, "Дозорная осталась в засаде. Награда — 25 монет.", "The sentry waits in ambush. Reward — 25 coins.");
        Put(Id_BreakSeal, "Печать уничтожена. Доказательство утрачено.", "The seal was destroyed. The evidence is lost.");
        Put(Id_AcceptSeal, "Ты сомневаешься в подлинности пропуска? Давай проверим.", "You suspect a forged pass? Let’s check.");
        Put(Id_StudySeal, "[Осмотреть печать] Буквы на воске вырезаны задом наперёд. Это подделка!", "[Examine the seal] The letters are reversed. A forgery!");
        Put(Id_WarnAnswer, "Пошли гонца к воротам. Пусть сменят пароль.", "Send word to the gate. Change the password.");
        Put(Id_HoldAnswer, "Останься на посту. Возьмём подделывателя с поличным.", "Hold your post. Catch the forger in the act.");
        Put(Id_BreakAnswer, "[Стереть оттиск] Забудь об этом.", "[Smear the seal] Forget it.");
    }

    static IEnumerable<BlueprintScriptableObject> SealBlueprints()
    {
        LocalizedString Text(string key) => new LocalizedString { Key = Prefix + key };
        seal = new BlueprintQuest {
            name = Name_SealQuest, AssetGuid = BlueprintGuid.Parse(Id_SealQuest), Title = Text(Id_SealQuest),
            Description = Text("SealIntro"), CompletionText = Text("SealDone"), OnSetAutoKingdom = new ActionList()
        };
        Set(seal, "m_Group", QuestGroupId.CompanionQuests);
        Set(seal, "m_Objectives", Objectives.Select(Ref<BlueprintQuestObjectiveReference>).ToList());
        yield return seal;
        goals = new BlueprintQuestObjective[Objectives.Length];
        for (int i = 0; i < goals.Length; i++)
        {
            var id = Objectives[i];
            var goal = goals[i] = new BlueprintQuestObjective {
                name = new[] { Name_FindSeal, Name_ReportSeal, Name_WarnGate, Name_HoldPost, Name_BreakSeal }[i], AssetGuid = BlueprintGuid.Parse(id), Title = Text(id), Description = Text(id),
                Locations = new List<BlueprintGlobalMapPoint.Reference>(),
                MultiEntranceEntries = new List<BlueprintMultiEntranceEntry.Reference>()
            };
            Set(goal, "m_Quest", Ref<BlueprintQuestReference>(Id_SealQuest));
            Set(goal, "m_FinishParent", i >= 2);
            yield return goal;
        }
        for (int i = 0; i < SealAnswers.Length; i++)
        {
            bool farewell = SealAnswers[i] == Id_SealLater;
            yield return new BlueprintAnswer {
                name = new[] { Name_AcceptSeal, Name_StudySeal, Name_WarnAnswer, Name_HoldAnswer, Name_BreakAnswer, Name_SealLater }[i], AssetGuid = BlueprintGuid.Parse(SealAnswers[i]), Text = Text(SealAnswers[i]),
                ShowConditions = farewell ? new ConditionsChecker() : new ConditionsChecker { Conditions = new Condition[] { new SealAvailable { Index = i } } },
                SelectConditions = new ConditionsChecker(), NextCue = new CueSelection(), AddToHistory = true,
                ShowCheck = new ShowCheck(), CharacterSelection = new CharacterSelection(), FakeChecks = Array.Empty<CheckData>(),
                OnSelect = farewell ? new ActionList() : new ActionList { Actions = new GameAction[] { new SealDecision { Index = i } } }
            };
        }
    }

    static string[] SealStates() => goals.Select(g => Game.Instance.Player.QuestBook.GetObjectiveState(g).ToString()).ToArray();

    static bool Available(int index)
    {
        var book = Game.Instance.Player.QuestBook;
        if (book.GetQuestState(seal) != (index == 0 ? QuestState.None : QuestState.Started)) return false;
        for (int i = 0; i < goals.Length; i++)
        {
            var expected = QuestObjectiveState.None;
            if (index == 1 && i == 0) expected = QuestObjectiveState.Started;
            if (index >= 2 && i == 0) expected = QuestObjectiveState.Completed;
            if (index >= 2 && i == 1) expected = QuestObjectiveState.Started;
            if (book.GetObjectiveState(goals[i]) != expected) return false;
        }
        return true;
    }

    sealed class SealAvailable : Condition
    {
        public int Index;
        protected override string GetConditionCaption() => Choices[Index];
        protected override bool CheckCondition() => Available(Index);
    }

    sealed class SealDecision : GameAction
    {
        public int Index;
        public override string GetCaption() => Choices[Index];
        public override void RunAction()
        {
            if (!Available(Index)) throw new InvalidOperationException("seal_conflict");
            var player = Game.Instance.Player;
            var book = player.QuestBook;
            if (Index > 0) book.CompleteObjective(goals[Index == 1 ? 0 : 1]);
            book.GiveObjective(goals[Index]);
            if (Index < 2) return;
            if (Index == 4) book.FailObjective(goals[Index]);
            else
            {
                book.CompleteObjective(goals[Index]);
                if (book.GetQuestState(seal) != QuestState.Completed) throw new InvalidOperationException("seal_incomplete");
                player.GainMoney(25);
            }
        }
    }

    static string SealStep(string action, UnitEntityData unit, DialogOnClick click)
    {
        var game = Game.Instance;
        var dc = game.DialogController;
        var player = game.Player;
        bool Open() => dc.Dialog == click.Dialog && dc.FirstSpeaker == unit && dc.CurrentCue?.AssetGuid.ToString() == Id_CampCue;
        if (action == "open" && dc.Dialog == null && click.IsAvailable(player.MainCharacter.Value, unit))
            click.Interact(player.MainCharacter.Value, unit);
        else if (action != "read")
        {
            if (!Open()) throw new InvalidOperationException("camp_closed");
            var answer = dc.Answers.Single(a => CampChoice(a) == action);
            if (!answer.CanShow()) throw new InvalidOperationException("camp_choice_changed");
            dc.SelectAnswer(answer);
        }
        var book = player.QuestBook;
        return JsonConvert.SerializeObject(new {
            action, unit.UniqueId, player.Money, open = Open(), busy = dc.Dialog != null,
            answers = Open() ? dc.Answers.Select(CampChoice).ToArray() : Array.Empty<string>(),
            bond = BondStatus(), journal = book.Quests.Count(q => q.Blueprint == seal), state = book.GetQuestState(seal).ToString(), goals = SealStates()
        });
    }
}
