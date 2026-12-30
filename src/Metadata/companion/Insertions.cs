using System;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json.Linq;

namespace CompanionMod;

public static partial class Entry
{
    // Preserve the game's fallback and let later patches take precedence on an unexpected branch.
    sealed class AtAnchor : Condition
    {
        internal string Key;
        internal ConditionsChecker Original;
        protected override string GetConditionCaption() => Key;
        internal bool Matches(bool installed)
        {
            var row = Story["insertions"][Key];
            string anchor = (string)row["anchor"];
            string resume = (string)row["resume"];
            var selection = Lookup<BlueprintAnswer>(anchor).NextCue;
            var group = Lookup<BlueprintAnswersList>((string)row["group"]);
            string[] expected = installed && row["comment"] != null ?
                new[] { Id((string)row["comment"]), resume } : new[] { resume };
            var actual = selection.Cues.Select(c => c?.Guid.ToString()).ToArray();
            if (selection.Strategy == Strategy.First && actual.SequenceEqual(expected) &&
                group.Answers.Count(a => a?.Guid.ToString() == anchor) == 1) return true;
            Report("insert." + Key, "conflict", $"{anchor}: expected {string.Join(",", expected)}, game {selection.Strategy} {string.Join(",",actual)}");
            return false;
        }

        protected override bool CheckCondition()
        {
            try
            {
                var game = Game.Instance;
                var row = Story["insertions"][Key];
                if (game.DialogController.Dialog?.AssetGuid.ToString() != (string)row["dialog"] || !Matches(true))
                    return false;
                var actor = Companion();
                if (State(actor) != CompanionState.InParty || !game.Player.PartyCharacters.Contains(actor) ||
                    !CanSpeak(game, actor) || actor.Descriptor.State.IsUnconscious)
                {
                    Report("insert." + Key, "blocked", "companion not in active party");
                    return false;
                }
                return Entry.Check("insert." + Key, row["when"]) && (Original == null || Original.Check());
            }
            catch (Exception e) { Report("insert." + Key, "conflict", e.Message); return false; }
        }
    }

    static void InstallInsertions()
    {
        foreach (var animation in Entries(Story["animations"]))
            Lookup<BlueprintCue>(animation.Name).Animation = (DialogAnimation)Enum.Parse(typeof(DialogAnimation), (string)animation.Value);
        foreach (var speaker in Entries(Story["speakers"]))
            Set(Lookup<BlueprintCue>(speaker.Name).Speaker, "m_Blueprint",
                Ref<BlueprintUnitReference>(GuidOf((string)speaker.Value)));
        foreach (var entry in Entries(Story["insertions"]))
        {
            var key = entry.Name;
            var row = entry.Value;
            try
            {
                var guard = new AtAnchor { Key = key, name = "$Insert" + key };
                if (!guard.Matches(false)) continue;
                var group = Lookup<BlueprintAnswersList>((string)row["group"]);
                var anchor = Lookup<BlueprintAnswer>((string)row["anchor"]);
                var resume = Lookup<BlueprintCue>((string)row["resume"]);
                var comment = row["comment"] == null ? null : Lookup<BlueprintCue>((string)row["comment"]);
                var choice = row["choice"] == null ? null : Lookup<BlueprintAnswer>((string)row["choice"]);
                foreach (var node in Content["insertionExits"][key].Values<string>())
                {
                    var bp = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(Id(node)));
                    var next = bp is BlueprintCue line ? line.Continue : ((BlueprintAnswer)bp).NextCue;
                    if (next.Cues.Count != 0) throw new InvalidOperationException("Unexpected continuation " + node);
                    next.Cues.Add(Ref<BlueprintCueBaseReference>(resume.AssetGuid.ToString()));
                }
                if (choice != null)
                {
                    choice.ShowConditions = new ConditionsChecker { Conditions = new Condition[] {
                        new AtAnchor { Key = key, name = "$Choice" + key, Original = choice.ShowConditions }
                    }};
                    group.Answers.Insert(group.Answers.FindIndex(a => a?.Guid == anchor.AssetGuid),
                        Ref<BlueprintAnswerBaseReference>(choice.AssetGuid.ToString()));
                }
                if (comment != null)
                {
                    guard.Original = comment.Conditions;
                    comment.Conditions = new ConditionsChecker { Conditions = new Condition[] { guard } };
                    anchor.NextCue.Cues.Insert(0, Ref<BlueprintCueBaseReference>(comment.AssetGuid.ToString()));
                }
                Report("insert." + key, "installed");
            }
            catch (Exception e) { Report("insert." + key, "conflict", e.Message); }
        }
    }
}
