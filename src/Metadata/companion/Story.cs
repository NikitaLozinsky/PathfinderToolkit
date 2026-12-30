using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.Etudes;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.BarkBanters;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Area;
using Kingmaker.Blueprints.Items;
using Kingmaker.Blueprints.Quests;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.Enums;
using Kingmaker.Globalmap.Blueprints;
using Kingmaker.Localization;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace CompanionMod;

public static partial class Entry
{
    static readonly Dictionary<string, string> Reports = new();
    static IEnumerable<JProperty> Entries(JToken node) => (node as JObject)?.Properties() ?? Enumerable.Empty<JProperty>();
    static string GuidOf(string key) => (string)Content["ids"][key] ?? key;
    static T Lookup<T>(string key) where T : BlueprintScriptableObject =>
        ResourcesLibrary.TryGetBlueprint<T>(GuidOf(key)) ?? throw new InvalidOperationException($"Missing {typeof(T).Name} {key}");
    static string InternalName(string key) => mod.Info.Id + "_" + key;
    static partial void CustomBlueprints(List<BlueprintScriptableObject> authored);
    static partial void CustomInstalled();
    static LocalizedString StoryText(string key) => new LocalizedString { Key = Prefix + "Story." + key };

    static partial void ContentInstalled()
    {
        InstallBanters();
        InstallReactions();
        InstallInsertions();
        InstallEnding();
        CustomInstalled();
    }

    static partial void StoryStrings(LocalizationPack pack, string lang)
    {
        if (Ambush != null)
        {
            pack.PutString(StoryText("RoadWitness.title").Key, (string)Ambush["witness"]["title"][lang]);
            foreach (var field in new[] { "title", "description" })
                pack.PutString(StoryText("RoadEncounter." + field).Key, (string)Ambush[field][lang]);
        }
        if (Room != null) pack.PutString(StoryText("RoomArea.title").Key, (string)Room["title"][lang]);
        foreach (var row in Entries(Story["items"]).Concat(Entries(Story["objects"])).Concat(Entries(Room?["npcs"])))
            foreach (var field in new[] { "title", "description" })
                if (row.Value[field] != null)
                    pack.PutString(StoryText(row.Name + "." + field).Key, (string)row.Value[field][lang]);
        foreach (var ending in Entries(Story["endings"]))
            pack.PutString(StoryText(ending.Name).Key, (string)ending.Value["text"][lang]);
        foreach (var row in Entries(Story["events"]))
        {
            if (row.Value["marker"] is JObject mark)
                pack.PutString(StoryText("map." + row.Name).Key, (string)mark["title"][lang]);
            int i = 0;
            foreach (var line in row.Value["lines"] ?? new JArray())
                pack.PutString(StoryText("line." + row.Name + "." + i++).Key, (string)line["text"][lang]);
        }
        foreach (var line in Entries(Story["banters"]))
            foreach (var field in new[] { "text", "reply" })
                pack.PutString(StoryText(line.Name + "." + field).Key, (string)line.Value[field][lang]);
        foreach (var quest in Entries(Story["quests"]))
        {
            foreach (var field in new[] { "title", "description", "completion" })
                pack.PutString(StoryText(quest.Name + "." + field).Key, (string)quest.Value[field][lang]);
            foreach (var goal in Entries(quest.Value["objectives"]))
                foreach (var field in new[] { "title", "description" })
                    pack.PutString(StoryText(goal.Name + "." + field).Key, (string)(goal.Value[field] ?? goal.Value["title"])[lang]);
        }
    }

    static partial void StoryIds(List<string> ids)
    {
        if (Room != null)
        {
            ids.Add(Id("RoomArea"));
            ids.Add(Id("RoomEntry"));
            ids.AddRange(Entries(Room["npcs"]).Select(row => Id(row.Name)));
        }
        if (Ambush != null) ids.AddRange(new[] { Id("RoadEncounter"), Id("RoadWitness") });
        ids.AddRange(Entries(Story["items"]).Concat(Entries(Story["objects"])).Select(o => Id(o.Name)));
        ids.AddRange(Entries(Story["custom"]).Select(row => Id(row.Name)));
        if (Entries(Story["endings"]).Any())
        {
            ids.Add(Id("EndingPage"));
            ids.AddRange(Entries(Story["endings"]).Select(e => Id(e.Name)));
        }
        ids.AddRange(Content["flagKeys"].Values<string>().Select(Id));
        ids.AddRange(Entries(Story["banters"]).Select(b => Id(b.Name)));
        foreach (var quest in Entries(Story["quests"]))
        {
            ids.Add(Id(quest.Name));
            ids.AddRange(Entries(quest.Value["objectives"]).Select(o => Id(o.Name)));
        }
    }

    static partial void StoryBlueprints(List<BlueprintScriptableObject> blueprints)
    {
        if (Room != null) BuildRoom(blueprints);
        if (Ambush != null) BuildAmbush(blueprints);
        BuildObjects(blueprints);
        BuildBanters(blueprints);
        BuildEnding(blueprints);
        var authored = new List<BlueprintScriptableObject>();
        CustomBlueprints(authored);
        foreach (var row in Entries(Story["custom"]))
        {
            var item = authored.SingleOrDefault(bp => bp.AssetGuid.ToString() == Id(row.Name));
            if (item?.GetType().Name != (string)row.Value)
                throw new InvalidOperationException($"Missing or wrong type for {row.Name}: expected {row.Value}");
        }
        if (authored.Count != Entries(Story["custom"]).Count())
            throw new InvalidOperationException("Undeclared custom blueprints");
        blueprints.AddRange(authored);
        foreach (var key in Content["flagKeys"].Values<string>())
            blueprints.Add(new BlueprintUnlockableFlag { name = InternalName(key), AssetGuid = BlueprintGuid.Parse(Id(key)) });
        foreach (var row in Entries(Story["quests"]))
        {
            var key = row.Name;
            var goals = Entries(row.Value["objectives"]).ToList();
            var quest = new BlueprintQuest {
                name = InternalName(key), AssetGuid = BlueprintGuid.Parse(Id(key)), Title = StoryText(key + ".title"),
                Description = StoryText(key + ".description"), CompletionText = StoryText(key + ".completion"),
                OnSetAutoKingdom = new ActionList()
            };
            Set(quest, "m_Group", QuestGroupId.CompanionQuests);
            Set(quest, "m_Objectives", goals.Select(o => Ref<BlueprintQuestObjectiveReference>(Id(o.Name))).ToList());
            blueprints.Add(quest);
            foreach (var goal in goals)
            {
                var obj = new BlueprintQuestObjective {
                    name = InternalName(goal.Name), AssetGuid = BlueprintGuid.Parse(Id(goal.Name)),
                    Title = StoryText(goal.Name + ".title"), Description = StoryText(goal.Name + ".description"),
                    Locations = new List<BlueprintGlobalMapPoint.Reference>(),
                    MultiEntranceEntries = new List<BlueprintMultiEntranceEntry.Reference>()
                };
                Set(obj, "m_Quest", Ref<BlueprintQuestReference>(Id(key)));
                Set(obj, "m_FinishParent", (bool?)goal.Value["final"] ?? false);
                blueprints.Add(obj);
            }
        }
        foreach (var row in Entries(Story["events"]))
        {
            var node = (string)row.Value["node"];
            if (node == null) continue;
            var target = blueprints.Single(b => b.AssetGuid.ToString() == Id(node));
            var guard = new EventCondition { name = "$Check" + row.Name, Key = row.Name };
            var check = new ConditionsChecker { Conditions = new Condition[] { guard } };
            ActionList list;
            switch (target)
            {
                case BlueprintAnswer answer:
                    guard.Original = answer.ShowConditions; answer.ShowConditions = check;
                    list = answer.OnSelect; break;
                case BlueprintCue cue:
                    guard.Original = cue.Conditions; cue.Conditions = check;
                    list = cue.OnShow; break;
                case BlueprintDialog talk:
                    guard.Original = talk.Conditions; talk.Conditions = check;
                    list = talk.StartActions; break;
                default: throw new InvalidOperationException("Unsupported story node " + node);
            }
            list.Actions = (list.Actions ?? Array.Empty<GameAction>()).Append(
                new RunEvent { name = "$Apply" + row.Name, Key = row.Name }).ToArray();
        }
    }

    sealed class EventCondition : Condition
    {
        public string Key;
        public ConditionsChecker Original;
        protected override string GetConditionCaption() => Key;
        protected override bool CheckCondition() => (Original == null || Original.Check()) && Available(Key);
    }

    sealed class RunEvent : GameAction
    {
        public string Key;
        public override string GetCaption() => Key;
        public override void RunAction() => Fire(Key);
    }

    static void Report(string key, string status, string detail = null)
    {
        string message = status + " " + detail;
        if (Reports.TryGetValue(key, out var old) && old == message) return;
        Reports[key] = message;
        mod.Logger.Log("PFStory " + JsonConvert.SerializeObject(new { owner = mod.Info.Id, key, status, detail }));
    }

    static partial void PostAllowed(JObject post, ref bool allowed) =>
        allowed = Check("post." + Content["posts"].Children().ToList().IndexOf(post), post["when"]);

    static bool Check(string key, JToken rule)
    {
        try
        {
            string why = Evaluate(rule);
            Report(key, why == null ? "available" : "blocked", why);
            return why == null;
        }
        catch (Exception e) { Report(key, "unknown", e.Message); return false; }
    }

    static bool Match(int actual, JToken wanted) => wanted is JObject range
        ? actual >= ((int?)range["min"] ?? int.MinValue) && actual <= ((int?)range["max"] ?? int.MaxValue)
        : actual == (int)wanted;

    static int FlagValue(string key, JToken value) => value.Type == JTokenType.String
        ? (int)Story["stages"][key][(string)value]["value"] : (int)value;

    static JProperty Stage(string key, int value) => Entries(Story["stages"]?[key])
        .SingleOrDefault(s => (int)s.Value["value"] == value);

    // A missing reference is an error even under negation.
    static string Evaluate(JToken rules)
    {
        var game = Game.Instance;
        var player = game.Player;
        foreach (var rule in Entries(rules))
        {
            var value = rule.Value;
            string Mismatch(string key, object actual, JToken expected) =>
                $"{rule.Name}.{key} = {actual}, expected {expected.ToString(Formatting.None)}";
            switch (rule.Name)
            {
                case "not":
                    if (Evaluate(value) == null) return "not " + value.ToString(Formatting.None);
                    break;
                case "any":
                    var reasons = value.Children().Select(Evaluate).ToArray();
                    if (reasons.All(r => r != null)) return string.Join(" / ", reasons);
                    break;
                case "chapter":
                    if (!Match(player.Chapter, value)) return Mismatch("player", player.Chapter, value);
                    break;
                case "alignment":
                case "area":
                case "mythic":
                    var actual = rule.Name == "alignment" ? player.MainCharacter.Value.Descriptor.Alignment.ValueRaw.ToString()
                        : rule.Name == "area" ? game.CurrentlyLoadedArea.AssetGuid.ToString()
                        : player.MainCharacter.Value.Progression.LastMythicClass?.AssetGuid.ToString() ?? "None";
                    if (actual != (rule.Name == "area" ? GuidOf((string)value) : (string)value))
                        return Mismatch("player", actual, value);
                    break;
                case "selected":
                case "shown":
                case "items":
                case "unlocked":
                case "banters":
                    foreach (string key in value.Values<string>())
                    {
                        bool found = rule.Name switch {
                            "selected" => player.Dialog.SelectedAnswers.Contains(Lookup<BlueprintAnswer>(key)),
                            "shown" => player.Dialog.ShownCues.Contains(Lookup<BlueprintCue>(key)),
                            "items" => player.Inventory.Contains(Lookup<BlueprintItem>(key)),
                            "banters" => player.Camping.PlayedBanters.ContainsKey(Lookup<BlueprintBarkBanter>(key)),
                            _ => Lookup<BlueprintUnlockableFlag>(key).IsUnlocked
                        };
                        if (!found) return rule.Name + "." + key + " absent";
                    }
                    break;
                default:
                    foreach (var pair in Entries(value))
                    {
                        string state;
                        string key = pair.Name;
                        switch (rule.Name)
                        {
                            case "flags":
                                int number = Lookup<BlueprintUnlockableFlag>(key).Value;
                                if (Story["stages"]?[key] != null)
                                {
                                    var stage = Stage(key, number) ?? throw new InvalidOperationException($"Unknown {key}={number}");
                                    if (number != FlagValue(key, pair.Value)) return Mismatch(key, stage.Name, pair.Value);
                                }
                                else if (!Match(number, pair.Value)) return Mismatch(key, number, pair.Value);
                                continue;
                            case "objectives":
                                state = player.QuestBook.GetObjectiveState(Lookup<BlueprintQuestObjective>(key)).ToString();
                                break;
                            case "quests":
                                state = player.QuestBook.GetQuestState(Lookup<BlueprintQuest>(key)).ToString();
                                break;
                            case "etudes":
                                var etude = Lookup<BlueprintEtude>(key);
                                state = player.EtudesSystem.EtudeIsCompleted(etude) ? "Completed" :
                                    player.EtudesSystem.EtudeIsStarted(etude) ? "Started" : "None";
                                break;
                            case "roster":
                                var bp = Lookup<BlueprintUnit>(key);
                                var unit = player.AllCrossSceneUnits.SingleOrDefault(u => !u.DestroyMark && u.OriginalBlueprint == bp);
                                var role = State(unit);
                                state = role?.ToString() ?? "Absent";
                                if (unit != null && role != CompanionState.ExCompanion)
                                {
                                    if ((string)pair.Value == "Present" && unit.IsInGame && unit.View && !unit.Descriptor.State.IsDead) continue;
                                    if ((string)pair.Value == (unit.Descriptor.State.IsDead ? "Dead" : "Alive")) continue;
                                }
                                break;
                            default: throw new InvalidOperationException("Unknown condition " + rule.Name);
                        }
                        if (state != (string)pair.Value) return Mismatch(key, state, pair.Value);
                    }
                    break;
            }
        }
        return null;
    }
}
