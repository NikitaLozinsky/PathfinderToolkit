// Author module. The stock ability bar, buff and character stats own the effect and its lifetime.
using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.Enums;
using Kingmaker.Items;
using Kingmaker.PubSubSystem;
using Kingmaker.ResourceLinks;
using Kingmaker.UnitLogic;
using Kingmaker.UnitLogic.ActivatableAbilities;
using Kingmaker.UnitLogic.ActivatableAbilities.Restrictions;
using Kingmaker.UnitLogic.Buffs.Blueprints;
using Kingmaker.UnitLogic.FactLogic;
using Kingmaker.UnitLogic.Mechanics.Components;
using Kingmaker.UnitLogic.Parts;

namespace LanternWarden;

public static partial class Entry
{
    static BlueprintActivatableAbility prism;

    static bool HasLens() => Game.Instance.Player.Inventory.Count(Lookup<BlueprintItem>("OldPrism")) > 0;

    sealed class CarriesLens : ActivatableAbilityRestriction
    {
        protected override bool IsAvailable() => HasLens() && State(Companion()) == CompanionState.InParty;
    }

    sealed class RememberLight : GameAction
    {
        public override string GetCaption() => "Remember the first light";
        public override void RunAction()
        {
            var flag = Lookup<BlueprintUnlockableFlag>("PrismLit");
            if (!flag.IsUnlocked) { flag.Unlock(); flag.Value = 1; }
        }
    }

    static partial void CustomBlueprints(List<BlueprintScriptableObject> authored)
    {
        var buff = new BlueprintBuff {
            name = InternalName("PrismBuff"), AssetGuid = BlueprintGuid.Parse(Id("PrismBuff")),
            FxOnStart = new PrefabLink(), FxOnRemove = new PrefabLink(), ResourceAssetIds = Array.Empty<string>(),
            ComponentsArray = new BlueprintComponent[] {
                new AddStatBonus { name = "$KeenEye", Stat = StatType.SkillPerception, Descriptor = ModifierDescriptor.Insight, Value = 2 },
                new AddFactContextActions {
                    name = "$FirstLight",
                    Activated = new ActionList { Actions = new GameAction[] { new RememberLight { name = "$Remember" } } },
                    Deactivated = new ActionList(), NewRound = new ActionList(), Dispose = new ActionList()
                }
            }
        };
        prism = new BlueprintActivatableAbility {
            name = InternalName("PrismLight"), AssetGuid = BlueprintGuid.Parse(Id("PrismLight")),
            ActivationType = AbilityActivationType.Immediately, DeactivateIfOwnerUnconscious = true,
            ResourceAssetIds = Array.Empty<string>(),
            ComponentsArray = new BlueprintComponent[] { new CarriesLens { name = "$HasPrism" } }
        };
        Set(prism, "m_Buff", Ref<BlueprintBuffReference>(Id("PrismBuff")));
        foreach (var asset in new BlueprintScriptableObject[] { buff, prism })
        {
            Set(asset, "m_DisplayName", StoryText("PrismLight"));
            Set(asset, "m_Description", StoryText("PrismHelp"));
            Set(asset, "m_Icon", Lookup<BlueprintItem>((string)Story["items"]["OldPrism"]["icon"]).Icon);
            authored.Add(asset);
        }
    }

    static void TurnOff(UnitEntityData actor)
    {
        var light = actor?.ActivatableAbilities.Enumerable.FirstOrDefault(a => a.Blueprint == prism);
        // A parked unit can stop ticking before a pending round has removed its buff.
        if (light != null && (light.IsOn || light.IsStarted)) light.TurnOffImmediately();
    }

    sealed class LostLens : IItemsCollectionHandler
    {
        public void HandleItemsAdded(ItemsCollection collection, ItemEntity item, int count) { }
        public void HandleItemsRemoved(ItemsCollection collection, ItemEntity item, int count)
        {
            if (collection != Game.Instance.Player?.Inventory || item?.Blueprint.AssetGuid.ToString() != Id("OldPrism")) return;
            if (!HasLens()) TurnOff(Companion());
        }
    }
    static partial void CustomInstalled() => EventBus.Subscribe(new LostLens());

    static partial void CustomRoster(UnitEntityData actor)
    {
        if (actor == null) return;
        if (State(actor) != CompanionState.InParty) { TurnOff(actor); return; }
        if (!actor.HasFact(prism)) actor.AddFact(prism);
        if (!HasLens()) TurnOff(actor);
    }
}
