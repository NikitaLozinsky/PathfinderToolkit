using System;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.Blueprints.Classes.Selection;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.UnitLogic.Class.LevelUp;
using Kingmaker.UnitLogic.Parts;

namespace PathfinderToolkit;

internal static partial class Control
{
    // Preparation only, on a laboratory copy. Release one slot without unrecruiting a story character.
    static void ReserveSlot(ActionState job)
    {
        var player = Game.Instance.Player;
        var unit = Unit(job.Args);
        if (mode != "lab" || player.CapitalPartyMode || unit == player.MainCharacter.Value || unit.IsPet ||
            !unit.Commands.Empty || player.PartyCharacters.Count != 6 || !player.Party.Contains(unit) ||
            unit.Get<UnitPartCompanion>()?.State != CompanionState.InParty || unit.Pets.Any() ||
            unit.Descriptor.State.IsDead || unit.OriginalBlueprint.AssetGuid.ToString() != (string)job.Args["unitGuid"])
            throw new InvalidOperationException("bench_unavailable");
        player.RemoveCompanion(unit);
        job.Finish(player.PartyCharacters.Count == 5 && player.RemoteCompanions.Contains(unit) ? "ok" : "failed",
            new { instance = unit.UniqueId, state = unit.Get<UnitPartCompanion>().State.ToString(),
                count = player.PartyCharacters.Count });
    }

    // Use the game's action order to avoid rebuilding a view with a partially applied selection.
    static void CompanionLevel(ActionState job,bool plan)
    {
        var game = Game.Instance;
        var unit = Unit(job.Args);
        if (mode != "lab" || game.LevelUpController != null || unit == game.Player.MainCharacter.Value ||
            !game.Player.Party.Contains(unit) || unit.Get<UnitPartCompanion>()?.State != CompanionState.InParty ||
            unit.IsPet || !unit.Progression.CanLevelUpNormal)
            throw new InvalidOperationException("companion_level_unavailable");
        var build = unit.OriginalBlueprint.GetComponent<AddClassLevels>();
        var features = plan ? (job.Args["choices"] as Newtonsoft.Json.Linq.JArray)?.Select(v => (string)v).ToArray()
                            : new[] {(string)job.Args["featureGuid"]};
        if (features == null || features.Length > 8 || features.Any(f => !Guid.TryParseExact(f,"N",out _)))
            throw new InvalidOperationException("invalid_features");
        if (build?.CharacterClass == null || build.CharacterClass.AssetGuid.ToString() != (string)job.Args["classGuid"])
            throw new InvalidOperationException("companion_class_mismatch");
        var before = unit.Progression.CharacterLevel;
        if (plan)
        {
            var current = unit.Progression.Classes.SingleOrDefault(c => c.CharacterClass == build.CharacterClass);
            var archetype = (string)job.Args["archetypeGuid"];
            if (current == null || (int?)job.Args["before"] != current.Level ||
                (archetype == "base" ? current.Archetypes.Count != 0 :
                 current.Archetypes.Count != 1 || current.Archetypes[0].AssetGuid.ToString() != archetype))
                throw new InvalidOperationException("level_or_archetype_mismatch");
        }
        var spent = new System.Collections.Generic.List<string>();
        var ctrl = LevelUpController.Start(unit, LevelUpState.CharBuildMode.LevelUp, instantCommit: false);
        try
        {
            if (!ctrl.SelectClass(build.CharacterClass)) throw new InvalidOperationException("select_class_failed");
            if (plan && (string)job.Args["attribute"] != "none")
            {
                if (!Enum.TryParse<StatType>((string)job.Args["attribute"],out var attribute) ||
                    !StatTypeHelper.Attributes.Contains(attribute) || !ctrl.SpendAttributePoint(attribute))
                    throw new InvalidOperationException("attribute_rejected");
            }
            var skills = build.Skills.Concat(StatTypeHelper.Skills).Distinct().ToArray();
            while (ctrl.State.SkillPointsRemaining > 0)
            {
                var points = ctrl.State.SkillPointsRemaining;
                foreach (var skill in skills)
                {
                    if (ctrl.State.SkillPointsRemaining <= 0) break;
                    if (ctrl.SpendSkillPoint(skill)) spent.Add(skill.ToString());
                }
                if (ctrl.State.SkillPointsRemaining >= points) break;
            }
            foreach (var guid in features)
            {
                var feature = BlueprintGuid.Parse(guid);
                var choices = ctrl.State.Selections.Where(s => !s.Selected && s.Selection is BlueprintFeatureSelection)
                    .SelectMany(s => s.Selection.ExtractSelectionItems(ctrl.Preview, null)
                        .Where(i => i.Feature?.AssetGuid == feature).Select(i => (selection: s, item: i))).Take(2).ToArray();
                if (choices.Length != 1) throw new InvalidOperationException(
                    (choices.Length == 0 ? "feature_missing_" : "feature_ambiguous_") + guid);
                if (!ctrl.SelectFeature(choices[0].selection, choices[0].item))
                    throw new InvalidOperationException("feature_rejected_" + guid);
            }
            if (!ctrl.State.IsComplete()) throw new InvalidOperationException(
                $"level_plan_incomplete_skills_{ctrl.State.SkillPointsRemaining}_attributes_{ctrl.State.AttributePoints}" +
                $"_choices_{ctrl.State.Selections.Count(s => !s.Selected)}_spells_{ctrl.State.SpellSelections.Count()}");
            ctrl.Commit();
        }
        finally
        {
            if (game.LevelUpController == ctrl) ctrl.Stop();
        }
        var level = unit.Progression.CharacterLevel;
        job.Finish(level == before + 1 ? "ok" : "failed", new { instance = unit.UniqueId, before, level,
            feature = features.FirstOrDefault(), features, skills = spent });
    }
}
