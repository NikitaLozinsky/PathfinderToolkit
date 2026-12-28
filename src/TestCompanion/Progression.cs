using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.Blueprints.Classes.Selection;
using Kingmaker.Blueprints.Items.Armors;
using Kingmaker.Blueprints.Items.Weapons;
using Kingmaker.Blueprints.Root;
using Kingmaker.Designers;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.UnitLogic;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.UnitLogic.Abilities.Components.TargetCheckers;
using Kingmaker.UnitLogic.Class.LevelUp;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    const string FighterClassGuid = "48ac8db94d5de7645906c7d0ad3bcfbd";
    const string FighterFeatSelectionGuid = "41c8486641f7d6d4283ca9dae4147a9f";
    const string CleaveFeatGuid = "d809b6c4ff2aaff4fa70d712a70f7d7b";
    const string GreatswordGuid = "2fff2921851568a4d80ed52f76cccdb6";
    const string BreastplateGuid = "9809987cc12d94545a64ff20e6fdb216";
    const string RaiseDeadGuid = "a0fc99f0933d01643b2b8fe570caa4c5";

    static bool CanRaiseDead(UnitEntityData hero, UnitEntityData target)
    {
        var spell = ResourcesLibrary.TryGetBlueprint<BlueprintAbility>(BlueprintGuid.Parse(RaiseDeadGuid));
        var checker = spell?.GetComponent<AbilityTargetIsDeadCompanion>();
        if (checker == null) throw new InvalidOperationException("raise_dead_missing");
        return checker.IsTargetRestrictionPassed(hero, target);
    }

    // Called by Bridge only in a dedicated isolated progression/survival session (-pfprogression).
    public static string ProgressionStep(string command)
    {
        var game = Game.Instance;
        var player = game.Player;
        if (stopped || npc == null || !Environment.GetCommandLineArgs().Contains("-pfprogression") ||
            game.IsLoadingSave || game.LoadedAreaState.Blueprint != game.CurrentlyLoadedArea)
            throw new InvalidOperationException("progression_not_ready");

        var matches = player.AllCrossSceneUnits
            .Where(x => x.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion)
            .ToList();
        if (matches.Count != 1)
            throw new InvalidOperationException($"companion_count_{matches.Count}");

        var u = matches[0];
        var hero = player.MainCharacter.Value;
        var part = u.Get<UnitPartCompanion>();
        if (part == null || u.DestroyMark || u.IsPet || u == hero)
            throw new InvalidOperationException("progression_invalid_unit");

        if (command != "inspect" && (player.IsInCombat || game.DialogController.Dialog != null))
            throw new InvalidOperationException("busy");

        string outcome = "ok";
        switch (command)
        {
            case "inspect":
                break;

            case "levelup":
            {
                if (u.Progression.CharacterLevel != 1)
                    throw new InvalidOperationException($"unexpected_level_{u.Progression.CharacterLevel}");
                int targetXp = BlueprintRoot.Instance.Progression.XPTable.GetBonus(2);
                if (u.Progression.Experience < targetXp)
                    u.Progression.AdvanceExperienceTo(targetXp, log: false);

                var fighter = ResourcesLibrary.TryGetBlueprint<BlueprintCharacterClass>(BlueprintGuid.Parse(FighterClassGuid));
                if (fighter == null) throw new InvalidOperationException("fighter_class_missing");

                var ctrl = LevelUpController.Start(u, LevelUpState.CharBuildMode.LevelUp, instantCommit: false);
                try
                {
                    if (!ctrl.SelectClass(fighter))
                        throw new InvalidOperationException("select_class_failed");

                    var featSelection = ctrl.State.Selections.FirstOrDefault(s =>
                        s.Selection is BlueprintFeatureSelection bfs &&
                        bfs.AssetGuid.ToString() == FighterFeatSelectionGuid);
                    if (featSelection == null)
                        throw new InvalidOperationException("fighter_feat_selection_missing");

                    var cleaveItem = featSelection.Selection.ExtractSelectionItems(ctrl.Preview, null)
                        .FirstOrDefault(i => i.Feature?.AssetGuid.ToString() == CleaveFeatGuid);
                    if (cleaveItem == null)
                        throw new InvalidOperationException("cleave_item_missing");

                    if (!ctrl.SelectFeature(featSelection, cleaveItem))
                        throw new InvalidOperationException("select_cleave_failed");

                    StatType[] preferredSkills =
                    {
                        StatType.SkillAthletics,
                        StatType.SkillPerception,
                        StatType.SkillMobility,
                        StatType.SkillPersuasion,
                        StatType.SkillLoreNature,
                        StatType.SkillKnowledgeWorld,
                        StatType.SkillStealth,
                        StatType.SkillThievery
                    };
                    for (int pass = 0; pass < 4 && ctrl.State.SkillPointsRemaining > 0; pass++)
                    {
                        bool spentAny = false;
                        foreach (var skill in preferredSkills)
                        {
                            if (ctrl.State.SkillPointsRemaining <= 0) break;
                            if (ctrl.SpendSkillPoint(skill)) spentAny = true;
                        }
                        if (!spentAny) break;
                    }

                    if (!ctrl.State.IsComplete())
                        throw new InvalidOperationException($"levelup_incomplete_sp={ctrl.State.SkillPointsRemaining}");

                    ctrl.Commit();
                }
                catch
                {
                    if (Game.Instance.LevelUpController == ctrl) ctrl.Stop();
                    throw;
                }
                break;
            }

            case "equip":
            {
                var weaponBp = ResourcesLibrary.TryGetBlueprint<BlueprintItemWeapon>(BlueprintGuid.Parse(GreatswordGuid));
                var armorBp = ResourcesLibrary.TryGetBlueprint<BlueprintItemArmor>(BlueprintGuid.Parse(BreastplateGuid));
                if (weaponBp == null || armorBp == null)
                    throw new InvalidOperationException("equip_blueprint_missing");

                var weapon = u.Inventory.Add(weaponBp);
                var armor = u.Inventory.Add(armorBp);
                if (weapon == null || armor == null)
                    throw new InvalidOperationException("equip_item_create_failed");
                if (!u.Body.PrimaryHand.InsertItem(weapon))
                    throw new InvalidOperationException("equip_weapon_failed");
                if (!u.Body.Armor.InsertItem(armor))
                    throw new InvalidOperationException("equip_armor_failed");
                break;
            }

            case "resurrect_blocked_alive":
            {
                if (u.State.IsDead)
                    throw new InvalidOperationException("expected_alive");
                if (CanRaiseDead(hero, u))
                    throw new InvalidOperationException("unexpected_resurrect_allowed_alive");
                outcome = "blocked_alive";
                break;
            }

            case "kill":
            {
                if (u.State.IsDead)
                    throw new InvalidOperationException("already_dead");
                GameHelper.KillUnit(u, hero);
                Kingmaker.Controllers.Units.UnitLifeController.ForceTickOnUnit(u);
                if (!u.State.IsDead)
                    throw new InvalidOperationException("kill_failed");
                break;
            }

            case "resurrect_blocked_petrified":
            {
                if (!u.State.IsDead)
                    throw new InvalidOperationException("expected_dead");
                u.State.AddCondition(UnitCondition.Petrified);
                if (CanRaiseDead(hero, u))
                    throw new InvalidOperationException("unexpected_resurrect_allowed_petrified");
                outcome = "blocked_petrified";
                break;
            }

            case "resurrect":
            {
                if (!u.State.IsDead || !CanRaiseDead(hero, u))
                    throw new InvalidOperationException("resurrect_not_allowed");
                u.Descriptor.ResurrectAndFullRestore(hero);
                if (u.State.IsDead || !u.State.IsConscious)
                    throw new InvalidOperationException("resurrect_failed");
                break;
            }

            default:
                throw new InvalidOperationException("unknown_progression_command");
        }

        int finalCount = player.AllCrossSceneUnits.Count(x => x.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion);
        if (finalCount != 1)
            throw new InvalidOperationException($"duplicate_companion_{finalCount}");

        var fighterClass = ResourcesLibrary.TryGetBlueprint<BlueprintCharacterClass>(BlueprintGuid.Parse(FighterClassGuid));
        var cleaveFeat = ResourcesLibrary.TryGetBlueprint<BlueprintFeature>(BlueprintGuid.Parse(CleaveFeatGuid));
        var area = game.CurrentlyLoadedArea.AssetGuid.ToString();

        return JsonConvert.SerializeObject(new
        {
            command,
            outcome,
            area,
            instance = u.UniqueId,
            blueprint = u.Blueprint?.AssetGuid.ToString(),
            originalBlueprint = u.OriginalBlueprint?.AssetGuid.ToString(),
            name = u.CharacterName,
            gender = u.Gender.ToString(),
            portrait = u.Descriptor.UISettings?.PortraitBlueprint?.AssetGuid.ToString(),
            prefab = u.OriginalBlueprint?.Prefab?.AssetId,
            companionState = part.State.ToString(),
            active = player.Party.Contains(u),
            unitCount = finalCount,
            level = u.Progression.CharacterLevel,
            xp = u.Progression.Experience,
            fighterLevel = fighterClass != null ? u.Progression.GetClassLevel(fighterClass) : 0,
            hasCleave = cleaveFeat != null && u.Progression.Features.HasFact(cleaveFeat),
            athleticsRank = u.Stats.SkillAthletics.BaseValue,
            primaryHand = u.Body.PrimaryHand.MaybeItem?.Blueprint?.AssetGuid.ToString(),
            armor = u.Body.Armor.MaybeItem?.Blueprint?.AssetGuid.ToString(),
            lifeState = u.State.LifeState.ToString(),
            isDead = u.State.IsDead,
            isConscious = u.State.IsConscious,
            hp = u.HPLeft,
            maxHp = u.MaxHP,
            petrified = u.State.HasCondition(UnitCondition.Petrified),
            canRaiseDead = CanRaiseDead(hero, u)
        });
    }
}
