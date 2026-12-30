using System;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.ActivatableAbilities;
using Kingmaker.UnitLogic.Buffs.Blueprints;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    static void TalkCommand(ActionState job)
    {
        var game=Game.Instance;
        var unit=Unit(job.Args);
        var hero=game.Player.MainCharacter.Value;
        string id=(string)job.Args["abilityGuid"], expected=(string)job.Args["dialog"];
        var candidates=unit.Abilities.Enumerable.Where(a=>a.Blueprint.AssetGuid.ToString()==id).ToArray();
        var skill=candidates.SingleOrDefault()?.Data;
        if (mode!="lab" || unit==hero || !game.Player.Party.Contains(unit) || !unit.Commands.Empty ||
            !hero.Commands.Empty || skill==null || !skill.Blueprint.name.EndsWith("_TalkAbility",StringComparison.Ordinal) ||
            skill.Blueprint.Range!=AbilityRange.Personal || !skill.IsAvailable || !skill.CanTarget(unit))
            throw new InvalidOperationException("talk_unavailable");
        var action=UnitUseAbility.CreateCastCommand(skill,unit);
        action.CreatedByPlayer=true;
        awaitingDialog=true;
        Begin(job,()=>{
            var talk=game.DialogController;
            if (talk.Dialog==null || talk.CurrentCue==null) return false;
            var actual=talk.Dialog.AssetGuid.ToString();
            job.Finish(actual==expected && talk.FirstSpeaker==unit ? "ok" : "conflict",
                new {instance=unit.UniqueId,abilityGuid=id,count=candidates.Length,icon=skill.Blueprint.Icon?.name,
                    command=action.Result.ToString(),dialog=actual,cue=talk.CurrentCue.AssetGuid.ToString()});
            return true;
        },()=>{
            if (!action.IsFinished && unit.Commands.Raw.Contains(action)) action.Interrupt();
        });
        unit.Commands.Run(action);
    }

    private static object BuildAbilityResult(UnitEntityData unit, ActivatableAbility ability, BlueprintBuff expectedBuff,
        string desiredState, bool targetOn, bool changed, string reason = null)
    {
        bool? hasBuff = expectedBuff != null ? unit.Buffs.GetBuff(expectedBuff) != null : (bool?)null;
        var portraitBp = unit.UISettings?.PortraitBlueprint?.AssetGuid.ToString();
        var portraitCustom = unit.UISettings?.Portrait?.CustomId;
        var icon = ability.Icon;
        return new
        {
            instance = unit.UniqueId,
            abilityGuid = ability.Blueprint?.AssetGuid.ToString(),
            perception = unit.Stats.SkillPerception.ModifiedValue,
            desiredState,
            targetOn,
            changed,
            reason,
            isOn = ability.IsOn,
            isStarted = ability.IsStarted,
            isAvailable = ability.IsAvailable,
            buffGuid = expectedBuff?.AssetGuid.ToString(),
            hasBuff,
            iconName = icon?.name,
            isCustomIcon = icon != null && !ReferenceEquals(icon, ability.Blueprint?.Icon),
            iconId = icon != null ? icon.GetInstanceID() : (int?)null,
            portraitId = !string.IsNullOrEmpty(portraitBp) ? portraitBp : portraitCustom
        };
    }

    static void AbilityAction(ActionState job, string command)
    {
        if (command != "ability_toggle") throw new ArgumentException("unsupported");
        var args = job.Args;
        var unit = Unit(args);
        var abilityGuid = (string)args["abilityGuid"];
        var desiredState = (string)args["desiredState"];
        if (string.IsNullOrEmpty(abilityGuid) || !Guid.TryParseExact(abilityGuid, "N", out _))
            throw new ArgumentException("invalid_ability_guid");
        if (desiredState is not ("on" or "off" or "toggle"))
            throw new ArgumentException("invalid_desired_state");

        var ability = unit.ActivatableAbilities?.Enumerable
            .FirstOrDefault(a => a?.Blueprint != null &&
                string.Equals(a.Blueprint.AssetGuid.ToString(), abilityGuid, StringComparison.OrdinalIgnoreCase));
        if (ability == null)
        {
            job.Finish("blocked", "ability_missing");
            return;
        }

        bool targetOn = desiredState switch
        {
            "on" => true,
            "off" => false,
            _ => !ability.IsOn
        };

        BlueprintBuff expectedBuff = ability.Blueprint.Buff;
        bool HasBuff() => expectedBuff != null && unit.Buffs.GetBuff(expectedBuff) != null;
        bool Settled() => targetOn
            ? (ability.IsOn && ability.IsStarted && (expectedBuff == null || HasBuff()))
            : (!ability.IsOn && !ability.IsStarted && (expectedBuff == null || !HasBuff()));

        if (Settled())
        {
            job.Finish("ok", BuildAbilityResult(unit, ability, expectedBuff, desiredState, targetOn, changed: false));
            return;
        }

        if (targetOn && !ability.IsAvailable)
        {
            job.Finish("blocked", "ability_unavailable");
            return;
        }

        if (targetOn && ability.Blueprint.IsTargeted)
        {
            job.Finish("blocked", "targeted_ability_unsupported");
            return;
        }

        int startFrame = Time.frameCount;
        int settledFrame = -1;
        ability.IsOn = targetOn;

        Begin(job, () =>
        {
            if (unit == null || unit.DestroyMark || !unit.IsInGame)
            {
                job.Finish("failed", "unit_lost");
                return true;
            }
            if (Settled())
            {
                if (settledFrame < 0)
                {
                    settledFrame = Time.frameCount;
                    return false;
                }
                if (Time.frameCount > settledFrame)
                {
                    job.Finish("ok", BuildAbilityResult(unit, ability, expectedBuff, desiredState, targetOn, changed: true));
                    return true;
                }
                return false;
            }
            settledFrame = -1;
            if (targetOn && !ability.IsOn && Time.frameCount > startFrame)
            {
                job.Finish("failed", BuildAbilityResult(unit, ability, expectedBuff, desiredState, targetOn, changed: false, reason: "activation_reverted"));
                return true;
            }
            return false;
        }, null);
    }
}
