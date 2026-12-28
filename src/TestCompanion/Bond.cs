using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Newtonsoft.Json;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    sealed class Stage
    {
        public string Name { get; set; }
        public string[] History { get; set; }
        public Dictionary<string,int> Options { get; set; }
    }

    sealed class BondRules
    {
        public Dictionary<string,string[]> Lines { get; set; }
        public Stage[] Stages { get; set; }
    }

    static readonly Dictionary<string,string> BondIds = new Dictionary<string,string> {
        ["BondFlirt"] = Id_BondFlirt, ["BondFriends"] = Id_BondFriends,
        ["BondCourt"] = Id_BondCourt, ["BondPromise"] = Id_BondPromise,
        ["BondChoose"] = Id_BondChoose, ["BondBreak"] = Id_BondBreak,
        ["BondReconcile"] = Id_BondReconcile, ["BondGoodbye"] = Id_BondGoodbye
    };
    static readonly BondRules Bond = ReadRules();

    static BondRules ReadRules()
    {
        using var reader = new StreamReader(typeof(Entry).Assembly.GetManifestResourceStream("bond.json"));
        return JsonConvert.DeserializeObject<BondRules>(reader.ReadToEnd());
    }

    static string CampChoice(BlueprintAnswer answer)
    {
        var id = answer.AssetGuid.ToString();
        int index = Array.IndexOf(SealAnswers, id);
        return index >= 0 ? Choices[index] : BondIds.Single(x => x.Value == id).Key;
    }

    static (Stage stage, int trust, bool rest) Relationship()
    {
        var player = Game.Instance.Player;
        bool rest = Seen(bookRest);
        int trust = (rest ? 1 : 0) + (player.QuestBook.GetQuestState(seal) == QuestState.Completed ? 1 : 0);
        var history = new HashSet<string>(player.Dialog.SelectedAnswers.Where(a => a != null)
            .Select(a => a.AssetGuid.ToString()).Where(BondIds.ContainsValue));
        var stage = Bond.Stages.SingleOrDefault(s => history.SetEquals(s.History.Select(key => BondIds[key])));
        return (stage, trust, rest);
    }

    static object BondStatus()
    {
        var (stage, trust, rest) = Relationship();
        return new { stage = stage?.Name ?? "invalid", trust, rest };
    }

    sealed class BondAvailable : Condition
    {
        public string Key;
        protected override string GetConditionCaption() => Key;
        protected override bool CheckCondition()
        {
            var (stage, trust, rest) = Relationship();
            return rest && stage != null && stage.Options.TryGetValue(Key, out int threshold) && trust >= threshold;
        }
    }

    static IEnumerable<BlueprintScriptableObject> BondBlueprints()
    {
        foreach (var pair in BondIds)
            yield return new BlueprintAnswer {
                name = "PathfinderTestCompanion_" + pair.Key, AssetGuid = BlueprintGuid.Parse(pair.Value),
                Text = new LocalizedString { Key = Prefix + pair.Key }, AddToHistory = true,
                ShowConditions = new ConditionsChecker { Conditions = new Condition[] { new BondAvailable { Key = pair.Key } } },
                SelectConditions = new ConditionsChecker(), NextCue = new CueSelection(), OnSelect = new ActionList(),
                ShowCheck = new ShowCheck(), CharacterSelection = new CharacterSelection(), FakeChecks = Array.Empty<CheckData>()
            };
    }
}
