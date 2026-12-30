using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.GameModes;
using Kingmaker.Localization;
using Kingmaker.UnitLogic;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.UnitLogic.Abilities.Components;
using Kingmaker.UnitLogic.Abilities.Components.Base;
using Kingmaker.UnitLogic.Abilities.Components.CasterCheckers;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Mechanics.Actions;
using Kingmaker.UnitLogic.Parts;
using Kingmaker.Visual.Animation.Kingmaker.Actions;

namespace CompanionMod;

public static partial class Entry
{
    // A click on a controllable ally selects the ally. Give the player a normal personal command as well.
    sealed class TalkReady : BlueprintComponent, IAbilityCasterRestriction
    {
        public bool IsCasterRestrictionPassed(UnitEntityData caster) => CanTalkNow(caster);
        public string GetAbilityCasterRestrictionUIText() => StoryText("TalkUnavailable");
    }

    static bool CanTalkNow(UnitEntityData unit)
    {
        var game = Game.Instance;
        var hero = game.Player.MainCharacter.Value;
        return !stopped && game.CurrentMode == GameModeType.Default && !game.Player.IsInCombat &&
            game.DialogController.Dialog == null && game.Player.Dialog.Scheduled == null &&
            unit?.OriginalBlueprint?.AssetGuid.ToString() == Id("Companion") && State(unit) == CompanionState.InParty &&
            game.Player.Party.Contains(unit) && CanSpeak(game, unit) && CanSpeak(game, hero) &&
            !hero.Descriptor.State.IsUnconscious && !unit.Descriptor.State.IsUnconscious &&
            hero.IsDirectlyControllable && hero.Commands.Empty;
    }

    sealed class RequestTalk : ContextAction
    {
        public override string GetCaption() => StoryText("Talk");
        public override void RunAction()
        {
            var actor = Context?.MaybeCaster;
            if (!CanTalkNow(actor)) return;
            var game = Game.Instance;
            var area = game.LoadedAreaState;
            game.ScheduleAction(() => {
                if (ReferenceEquals(area, game.LoadedAreaState) && CanTalkNow(actor))
                    game.Player.MainCharacter.Value.Commands.Run(new UnitInteractWithUnit(actor) { CreatedByPlayer = true });
            });
        }
    }

    static BlueprintAbility talkAbility;

    static BlueprintAbility CreateTalk()
    {
        var result = new BlueprintAbility {
            name = InternalName("TalkAbility"), AssetGuid = BlueprintGuid.Parse(Id("TalkAbility")),
            Type = AbilityType.Special, Range = AbilityRange.Personal, ActionType = UnitCommand.CommandType.Free,
            CanTargetSelf = true, NotOffensive = true, ShouldTurnToTarget = false,
            Animation = UnitAnimationActionCastSpell.CastAnimationStyle.Immediate,
            LocalizedDuration = new LocalizedString(), LocalizedSavingThrow = new LocalizedString(),
            ComponentsArray = new BlueprintComponent[] {
                new AbilityCasterInCombat { name = "$Peace", Not = true },
                new TalkReady { name = "$Available" },
                new AbilityEffectRunAction { name = "$Talk", Actions = new ActionList {
                    Actions = new GameAction[] { new RequestTalk { name = "$StartTalk" } }
                }}
            }
        };
        Set(result, "m_DisplayName", StoryText("Talk"));
        Set(result, "m_Description", StoryText("TalkDescription"));
        Set(result, "m_AutoUseIsForbidden", true);
        Set(result, "m_Icon", Lookup<BlueprintFeature>("86d93a5891d299d4983bdc6ef3987afd").Icon);
        return talkAbility = result;
    }

    static void EnsureTalk(UnitEntityData actor)
    {
        if (!actor.HasFact(talkAbility)) actor.AddFact(talkAbility);
    }
}
