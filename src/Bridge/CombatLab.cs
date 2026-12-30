using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Controllers.Units;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.UnitLogic.Abilities;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.Utility;
using Kingmaker.UnitLogic.Abilities.Components.TargetCheckers;
using Kingmaker.UnitLogic.Commands.Base;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using TurnBased.Controllers;
using UnityEngine;

namespace PathfinderToolkit;

// Resolved objects live only for this main-thread request. Reports contain values, never Unity objects.
internal static partial class CombatLab
{
    static string session;
    static WeakReference scene, player;
    static int generation;

    internal static void Initialize(string key) => session=key;

    internal static void Handle(Wire reply, string raw, string save)
    {
        if (!reply.isolated || string.IsNullOrEmpty(raw) || raw.Length>4096)
        { reply.state="blocked"; reply.reason="combat_request"; return; }
        var args=JObject.Parse(raw);
        if (args["v"]?.Type!=JTokenType.Integer || (int)args["v"]!=Wire.CombatProtocol || (string)args["session"]!=session)
        { reply.state="blocked"; reply.reason="combat_protocol_or_session"; return; }
        var game=Game.Instance;
        var loaded=game.LoadedAreaState;
        if (game.IsLoadingSave || loaded==null || loaded.Blueprint!=game.CurrentlyLoadedArea || game.Player==null)
        { reply.state="blocked"; reply.reason="scene_changed"; return; }
        if (!ReferenceEquals(scene?.Target,loaded) || !ReferenceEquals(player?.Target,game.Player))
        {
            Stop("scene_changed");
            generation++;
            scene=new WeakReference(loaded);
            player=new WeakReference(game.Player);
        }
        object report=reply.command=="combat_trace" ? TraceRequest(reply,args,save) :
            reply.command=="ability.use" ? Use(reply,args,save) :
            Snapshot(reply,args,save,out _,out _,out _);
        reply.combat=JsonConvert.SerializeObject(report);
        if (reply.combat.Length>196608)
        { reply.combat=null; reply.state="blocked"; reply.reason="snapshot_limit"; }
    }

    static string Id(UnitEntityData u) => u?.Blueprint?.AssetGuid.ToString();

    static object Identity(UnitEntityData u) => new {
        instance=u.UniqueId, guid=Id(u), originalGuid=u.OriginalBlueprint?.AssetGuid.ToString(),
        active=u.IsInGame, dead=u.State.IsDead, enemy=u.IsPlayersEnemy,
        hidden=u.InStealthFor(Game.Instance.Player.MainCharacter.Value.Group), party=Game.Instance.Player.Party.Contains(u),
        x=u.Position.x, y=u.Position.y, z=u.Position.z
    };

    static object Vitals(UnitEntityData u) => new {
        hp=u.HPLeft, temp=u.Descriptor.TemporaryHP, max=u.Stats.HitPoints.ModifiedValue,
        attack=u.Stats.AdditionalAttackBonus.ModifiedValue
    };

    static object UnitInfo(UnitEntityData u,bool details)
    {
        var attack=u.Stats.AdditionalAttackBonus;
        var modifiers=attack.Modifiers.Take(129).Select(m=>new {
            descriptor=m.ModDescriptor.ToString(),value=m.ModValue,stacks=m.Stacks,
            source=m.Source?.Blueprint?.AssetGuid.ToString(),id=m.Source?.UniqueId,
            item=m.ItemSource?.Blueprint?.AssetGuid.ToString()
        }).ToArray();
        if (modifiers.Length>128) throw new InvalidOperationException("modifier_limit");
        var effects=u.Buffs.Enumerable.Where(b=>b.Active).Take(129).Select(b=>new {
            guid=b.Blueprint.AssetGuid.ToString(), id=b.UniqueId, rank=b.Rank,
            caster=b.Context?.MaybeCaster?.UniqueId, ability=b.Context?.SourceAbility?.AssetGuid.ToString(),
            source=b.SourceFact?.Blueprint?.AssetGuid.ToString(), item=b.SourceItem?.Blueprint?.AssetGuid.ToString(),
            left=b.TimeLeft.TotalSeconds
        }).ToArray();
        if (effects.Length>128) throw new InvalidOperationException("effect_limit");
        return new {
            identity=Identity(u), vitals=Vitals(u), effects, attackBase=attack.BaseValue, attackModifiers=modifiers,
            level=u.Progression.CharacterLevel, canLevel=u.Progression.CanLevelUpNormal,
            classes=u.Progression.Classes.Select(c=>new {guid=c.CharacterClass.AssetGuid.ToString(),level=c.Level,
                archetypes=c.Archetypes.Select(a=>a.AssetGuid.ToString()).ToArray()}).ToArray(),
            stats=new {strength=u.Stats.Strength.ModifiedValue, dexterity=u.Stats.Dexterity.ModifiedValue,
                constitution=u.Stats.Constitution.ModifiedValue, intelligence=u.Stats.Intelligence.ModifiedValue,
                intBonus=u.Stats.Intelligence.Bonus, wisdom=u.Stats.Wisdom.ModifiedValue, charisma=u.Stats.Charisma.ModifiedValue},
            facts=!details ? null : u.Progression.Features.Enumerable.Take(513).Select(f=>new {
                guid=f.Blueprint.AssetGuid.ToString(), rank=f.Rank, active=f.Active, level=f.SourceLevel,
                sourceClass=f.SourceClass?.AssetGuid.ToString(), progression=f.SourceProgression?.AssetGuid.ToString(),
                source=f.SourceFact?.Blueprint?.AssetGuid.ToString(), item=f.SourceItem?.Blueprint?.AssetGuid.ToString()
            }).ToArray(),
            equipment=!details ? null : u.Body.EquipmentSlots.Select((s,i)=>new {
                slot=PartyProbe.SlotName(u.Body,i), guid=s.MaybeItem?.Blueprint?.AssetGuid.ToString()
            }).ToArray(),
            hand=u.Body.CurrentHandEquipmentSetIndex
        };
    }

    static IEnumerable<AbilityData> Variants(UnitEntityData u,string ability)
    {
        foreach (var fact in u.Abilities.Enumerable)
            if (fact.Blueprint.AssetGuid.ToString()==ability) yield return fact.Data;
        foreach (var book in u.Spellbooks)
            foreach (var spell in book.GetAllKnownSpells().Concat(book.GetAllCustomSpells()))
                if (spell.Blueprint.AssetGuid.ToString()==ability) yield return spell;
    }

    // GetConversions constructs a fresh AbilityData. The source slot ID survives a second lookup.
    static string VariantId(AbilityData a) => a.ConvertedFrom?.UniqueId ?? a.UniqueId;
    static IEnumerable<AbilityData> Options(UnitEntityData u,string guid,string from) =>
        from==null ? Variants(u,guid) : Variants(u,from)
            .SelectMany(a=>a.GetConversions() ?? Enumerable.Empty<AbilityData>())
            .Where(v=>v.Blueprint.AssetGuid.ToString()==guid && v.ConvertedFrom?.Blueprint.AssetGuid.ToString()==from);

    static object Resource(AbilityData a)
    {
        if (a.Spellbook!=null)
        {
            var b=a.Spellbook;
            int level=a.SpellLevel;
            return new {kind=a.IsSpontaneous ? "spontaneous" : "unsupported", id=b.Blueprint.AssetGuid.ToString(),
                level, count=a.IsSpontaneous ? (int?)b.GetSpontaneousSlots(level) : null, cost=a.SpellSlotCost};
        }
        var res=a.Resource;
        if (res==null) return new { kind=a.SourceItem==null ? "none" : "unsupported" };
        var pool=a.Caster.Resources;
        return new {kind=pool.ContainsResource(res) ? "pool" : "missing", id=res.AssetGuid.ToString(),
            count=pool.ContainsResource(res) ? (int?)pool.GetResourceAmount(res) : null, cost=a.ResourceCost};
    }

    // For ground spells the cursor is on the floor. Passing the unit's view would attach
    // the invisible creature to the order and turn an area cast into an interrupted chase.
    static bool Ground(AbilityData a) => a.TargetAnchor==AbilityTargetAnchor.Point;
    static TargetWrapper Aim(AbilityData a,UnitEntityData target) => Ground(a)
        ? Game.Instance.SelectedAbilityHandler.GetTarget(null,target.Position,a) : new TargetWrapper(target);

    static string Meta(AbilityData a) => a.MetamagicData?.MetamagicMask.ToString() ?? "None";
    static object Variant(AbilityData a) => new {
        guid=a.Blueprint.AssetGuid.ToString(), id=VariantId(a), fromAbility=a.ConvertedFrom?.Blueprint.AssetGuid.ToString(),
        book=a.Spellbook?.Blueprint.AssetGuid.ToString(),
        item=a.SourceItem?.Blueprint?.AssetGuid.ToString(), metamagic=Meta(a), casterLevel=a.Spellbook?.CasterLevel,
        source=a.Fact?.SourceFact?.Blueprint?.AssetGuid.ToString(), resource=Resource(a),
        slots=a.IsSpontaneous ? Enumerable.Range(0,11).Select(a.Spellbook.GetSpontaneousSlots).ToArray() : null,
        available=a.IsAvailable, casts=a.GetAvailableForCastCount(), point=Ground(a)
    };

    static object Snapshot(Wire r,JObject q,string save,out UnitEntityData actor,out UnitEntityData target,out AbilityData ability)
    {
        var game=Game.Instance;
        bool turnBased=CombatController.IsInTurnBasedCombat();
        var turn=game.TurnBasedCombatController;
        var unsupported=new List<string>();
        if (!turnBased) unsupported.Add("turn");
        var reason=(string)null;
        void Block(string code) => reason ??= code;

        var mod=(string)q["modId"];
        if (mod!=null || q["mvid"]!=null)
        {
            ModProbe.Read(r,mod);
            if (r.modInfo?.active!=true || !Guid.TryParse((string)q["mvid"],out var expected) ||
                !Guid.TryParse(r.modInfo.mvid,out var live) || live!=expected) Block("mod_mvid_mismatch");
        }
        var candidates=new List<object>();
        UnitEntityData Resolve(IEnumerable<UnitEntityData> units,string field)
        {
            string id=(string)q[field], guid=(string)q[field+"Guid"];
            if (string.IsNullOrEmpty(id) && string.IsNullOrEmpty(guid)) {Block(field+"_required"); return null;}
            var found=units.Where(u=>u!=null && (id==null || id==u.UniqueId) && (guid==null || Id(u)==guid))
                .Take(33).ToArray();
            if (found.Length==1) return found[0];
            Block(field+(found.Length==0 ? "_missing" : "_ambiguous"));
            candidates.AddRange(found.Select(Identity));
            if (found.Length>32) unsupported.Add("more_candidates");
            return null;
        }
        var a=actor=Resolve(game.Player.Party,"actor");
        var t=target=q["target"]==null && q["targetGuid"]==null ? a :
            Resolve(game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>(),"target");
        var neighbor=q["neighbor"]==null ? null : Resolve(
            game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>().Union(game.Player.Party),"neighbor");
        if (a!=null && (!a.IsInGame || a.View==null || !a.IsDirectlyControllable || !a.State.CanAct)) Block("actor_unavailable");
        if (t!=null && (!t.IsInGame || t.View==null || t.State.IsDead)) Block("target_lost");
        if (neighbor!=null && (neighbor==t || neighbor==a || !neighbor.IsInGame || neighbor.State.IsDead)) Block("neighbor_unavailable");
        if (game.LevelUpController!=null) Block("incomplete_level");
        var guid=(string)q["ability"];
        var variants=a==null || guid==null ? Array.Empty<AbilityData>() : Options(a,guid,(string)q["fromAbility"]).Take(33).ToArray();
        var choices=variants.Where(v=>(q["variant"]==null || VariantId(v)==(string)q["variant"]) &&
            (q["book"]==null || v.Spellbook?.Blueprint.AssetGuid.ToString()==(string)q["book"]) &&
            (q["meta"]==null || Meta(v)==(string)q["meta"])).ToArray();
        if (variants.Length>32) Block("variant_limit");
        if (guid!=null && choices.Length!=1) Block(choices.Length==0 ? "ability_missing" : "ability_ambiguous");
        var skill=ability=choices.Length==1 ? choices[0] : null;
        float? range=null;
        if (skill!=null && reason==null)
        {
            if (turnBased) Block("turn_based_unsupported");
            if (skill.SourceItem!=null || skill.Spellbook!=null && (!skill.IsSpontaneous || skill.SpellLevel<1 || skill.IsArcanist))
                Block("resource_unsupported");
            if (skill.Resource!=null && !a.Descriptor.Resources.ContainsResource(skill.Resource)) Block("resource_missing");
            if (skill.GetAvailableForCastCount()==0) Block("resource_empty");
            if (!skill.IsAvailable) Block("ability_unavailable");
            var aim=Aim(skill,t);
            if (!a.State.CanCast || !skill.IsAvailableForCast) Block("cannot_cast");
            if (aim==null || !skill.CanTarget(aim)) Block("invalid_target");
            if (aim?.Unit!=null && a!=t && (!t.IsInState || UnitCommand.CommandTargetUntargetable(a,t) ||
                t.InStealthFor(a.Group) && a.IsEnemy(t))) Block("target_hidden");
            if (!a.Commands.Empty) Block("actor_busy");
            if (a.CombatState.HasCooldownForCommand(skill.RuntimeActionType)) Block("cooldown");
            range=skill.GetApproachDistance(aim?.Unit);
            if (!UnitCommand.IsUnitCloseEnough(t.Position,a.Position,a.EyePosition,range.Value,
                skill.Blueprint.GetComponent<ILineOfSightIgnore>()==null,0f)) Block("movement_required");
        }
        bool details=(bool?)q["details"]==true;
        if (details && a?.Progression.Features.Enumerable.Skip(512).Any()==true) Block("fact_limit");
        return new {
            v=Wire.CombatProtocol, session, r.pid, save, r.gameId, r.area, generation, r.frame, r.mode, r.paused, r.inCombat,
            time=game.Player.GameTime.TotalSeconds, realtime=Time.realtimeSinceStartup, turnBased,
            turn=turnBased ? new {round=turn.RoundNumber, unit=turn.CurrentTurn?.Rider?.UniqueId} : null,
            guard=reason==null && skill!=null ? Guard(r,a,t,neighbor,skill) : null,
            ok=reason==null, reason, unsupported, candidates,
            actor=a==null ? null : UnitInfo(a,details), target=t==null ? null : UnitInfo(t,false),
            neighbor=neighbor==null ? null : UnitInfo(neighbor,false),
            distance=a!=null && t!=null ? (float?)Vector3.Distance(a.Position,t.Position) : null, range,
            variants=variants.Select(Variant).ToArray(), selected=skill==null ? null : Variant(skill), mod=r.modInfo
        };
    }
}
