using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.ElementsSystem;
using Kingmaker.Enums.Damage;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.RuleSystem;
using Kingmaker.Utility;
using Kingmaker.RuleSystem.Rules.Damage;
using Kingmaker.UnitLogic.Abilities;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.UnitLogic.Abilities.Components;
using Kingmaker.UnitLogic.Mechanics;
using Kingmaker.UnitLogic.Mechanics.Actions;
using UnityModManagerNet;

namespace PfKitCinder;

// A separate UMM assembly and a new GUID. Uses the caster's real Fireball slot via the native conversion list.
[HarmonyPatch]
public static class Entry
{
    const string Parent="2d81362af43aeac4387a3d4fced489c3";
    static BlueprintAbility spell;

    public static bool Load(UnityModManager.ModEntry mod)
    {
        var args=Environment.GetCommandLineArgs();
        if (args.Contains("-pfcombat=recipe") && args.Any(s=>s.StartsWith("-pfprofile=")) &&
            args.Any(s=>s.StartsWith("-pfkit=") && Guid.TryParseExact(s.Substring(7),"N",out _)))
            new Harmony(mod.Info.Id).PatchAll(typeof(Entry).Assembly);
        return true;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache),nameof(BlueprintsCache.Init))]
    static void Register()
    {
        var id=BlueprintGuid.Parse("5b1d251e975e47a8b4d3a02f737a7cb9");
        if (spell!=null) return;
        if (ResourcesLibrary.TryGetBlueprint(id)!=null) throw new InvalidOperationException("Cinder GUID collision");
        var damage=new ContextActionDealDamage {
            DamageType=new DamageTypeDescription {Type=DamageType.Energy,Energy=DamageEnergyType.Fire},
            Value=new ContextDiceValue {DiceType=DiceType.D6,DiceCountValue=3,BonusValue=2}
        };
        var effect=new AbilityEffectRunAction {name="CinderDamage",Actions=new ActionList {Actions=new GameAction[]{damage}}};
        var area=new AbilityTargetsAround {name="CinderEnemies"};
        AccessTools.Field(typeof(AbilityTargetsAround),"m_Radius").SetValue(area,new Feet(5));
        AccessTools.Field(typeof(AbilityTargetsAround),"m_TargetType").SetValue(area,TargetType.Enemy);
        AccessTools.Field(typeof(AbilityTargetsAround),"m_Condition").SetValue(area,new ConditionsChecker {Conditions=Array.Empty<Condition>()});
        AccessTools.Field(typeof(AbilityTargetsAround),"m_SpreadSpeed").SetValue(area,new Feet(25));
        spell=new BlueprintAbility {
            name="PfKitCinder", AssetGuid=id, Type=AbilityType.Spell, Range=AbilityRange.Long,
            CanTargetSelf=false, CanTargetPoint=true, CanTargetEnemies=true, SpellResistance=false,
            EffectOnEnemy=AbilityEffectOnUnit.Harmful,
            ComponentsArray=new BlueprintComponent[]{area,effect}
        };
        AccessTools.Field(typeof(BlueprintAbility),"m_DisplayName").SetValue(spell,new LocalizedString {Key="PfKitCinder.Name"});
        AccessTools.Field(typeof(BlueprintAbility),"m_Description").SetValue(spell,new LocalizedString {Key="PfKitCinder.Text"});
        spell.OnEnable();
        ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(id,spell);
        Localize(LocalizationManager.CurrentPack);
    }

    [HarmonyPostfix, HarmonyPatch(typeof(LocalizationManager),nameof(LocalizationManager.LoadPack),new[]{typeof(Locale)})]
    static void Localize(LocalizationPack __result)
    {
        if (__result==null || __result.Locale==Locale.Sound) return;
        bool ru=__result.Locale==Locale.ruRU;
        __result.PutString("PfKitCinder.Name",ru ? "Искра" : "Cinder");
        __result.PutString("PfKitCinder.Text",ru ? "3к6 + 2 урона огнём врагам в радиусе 5 футов." : "3d6 + 2 fire damage to enemies within 5 feet.");
    }

    [HarmonyPostfix, HarmonyPatch(typeof(AbilityData),nameof(AbilityData.GetConversions))]
    static void Conversions(AbilityData __instance,ref IEnumerable<AbilityData> __result)
    {
        if (spell==null || __instance.Spellbook==null || __instance.Blueprint.AssetGuid.ToString()!=Parent) return;
        __result=(__result ?? Enumerable.Empty<AbilityData>()).Concat(new[]{new AbilityData(__instance,spell)});
    }
}
