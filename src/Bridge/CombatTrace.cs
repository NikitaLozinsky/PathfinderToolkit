using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Runtime.CompilerServices;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.PubSubSystem;
using Kingmaker.RuleSystem;
using Kingmaker.RuleSystem.Rules;
using Kingmaker.RuleSystem.Rules.Abilities;
using Kingmaker.RuleSystem.Rules.Damage;
using Kingmaker.UI.Models.Log.CombatLog_ThreadSystem;
using Kingmaker.UnitLogic;
using Kingmaker.UnitLogic.Buffs;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Mechanics;
using Newtonsoft.Json.Linq;
using UniRx;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class CombatLab
{
    static Recorder trace;
    static readonly string[] options=Environment.GetCommandLineArgs();
    static readonly string TrialMode=options.Count(v=>v.StartsWith("-pfcombat=",StringComparison.Ordinal))!=1 ||
        options.Any(v=>v=="-pfrecipe" || v.StartsWith("-pfdrive=",StringComparison.Ordinal) || v=="-pfstory" ||
            v.StartsWith("-pftoken=",StringComparison.Ordinal)) ? null :
        options.Contains("-pfcombat=manual") ? "manual" : options.Contains("-pfcombat=recipe") ? "recipe" : null;
    internal static bool InTrial => TrialMode!=null;
    static readonly bool canObserve=options.Contains("-pfdrive=lab") || options.Contains("-pfdrive=route") || TrialMode!=null;

    internal static void Stop(string reason="unload")
    {
        trace?.Close(reason);
        command=null;
    }

    internal static void Tick()
    {
        if (trace==null || trace.Closed!=null) return;
        try
        {
            var game=Game.Instance;
            if (game==null || game.IsLoadingSave || game.LoadedAreaState==null ||
                game.CurrentlyLoadedArea!=game.LoadedAreaState.Blueprint || !ReferenceEquals(scene?.Target,game.LoadedAreaState) ||
                !ReferenceEquals(player?.Target,game.Player)) { Stop("scene_changed"); return; }
            if (Time.realtimeSinceStartup-trace.Started>180) {Stop("deadline"); return;}
            trace.Poll();
            ObserveAction();
            trace.Checkpoint();
        }
        catch (Exception ex) { Stop("capture_error"); UnityEngine.Debug.LogException(ex); }
    }

    static object TraceRequest(Wire reply,JObject q,string save)
    {
        string id=(string)q["trace"], op=(string)q["op"];
        if (!canObserve || !Guid.TryParseExact(id,"N",out _))
            return new {ok=false,reason="observation_unavailable"};
        if (op=="open")
        {
            if (trace?.Id==id)
                return JToken.DeepEquals(trace.Query,q) ? trace.Before : new {ok=false,reason="trace_conflict"};
            if (trace!=null && trace.Closed==null) return new {ok=false,reason="already_recording"};
            var state=Snapshot(reply,q,save,out var actor,out var target,out var skill);
            if (actor==null || skill==null) return new {ok=false,reason="select_ability",state};
            string until=(string)q["until"];
            if (until!=null && until!="delivery" && !Guid.TryParseExact(until,"N",out _))
                return new {ok=false,reason="invalid_stop_condition"};
            trace=new Recorder(id,q,actor,target,skill,save,reply.pid);
            trace.GuardToken=(string)JObject.FromObject(state)["guard"];
            trace.Before=new {ok=true,trace=id,state};
            trace.Open();
            return trace.Before;
        }
        if (trace==null || id!=trace.Id) return new {ok=false,reason="unknown_trace"};
        if (op=="result") return new {trace=trace.Id,closed=trace.Closed,state=trace.After,
            action=actionTrace==id ? ActionReport() : null};
        if (op=="close") Stop("closed");
        else if (op!="page") return new {ok=false,reason="invalid_operation"};
        return trace.Page((int?)q["cursor"] ?? 0);
    }

    // One subscription per capture, independent of the client connection. The queue holds only value snapshots.
    sealed class Recorder : IGlobalRulebookHandler<RuleCastSpell>, IGlobalRulebookHandler<RuleSavingThrow>,
        IGlobalRulebookHandler<RuleSpellResistanceCheck>, IGlobalRulebookHandler<RuleCalculateDamage>,
        IGlobalRulebookHandler<RuleDealDamage>, IGlobalRulebookHandler<RuleCanApplyBuff>,
        IGlobalRulebookHandler<RuleAttackRoll>,
        IUnitBuffHandler, IUnitAbilityResourceHandler, IUnitCommandEndHandler
    {
        internal readonly string Id;
        internal readonly JObject Query;
        internal readonly int Generation=generation;
        internal readonly float Started=Time.realtimeSinceStartup;
        internal readonly int Frame=Time.frameCount;
        internal string Closed;
        internal object Before, After;
        internal string GuardToken;
        int endFrame;
        float endTime;
        readonly List<IDisposable> subscriptions=new();
        readonly Queue<object> entries=new();
        readonly ConditionalWeakTable<object,Key> ids=new();
        sealed class Key { public int Number; }
        int identity, seq, lost, callbacks;
        long ticks;
        string error;
        const int Capacity=256, PageSize=16;

        readonly string actorId, targetId, neighborId, bookId, abilityId, variantId, until, save;
        int unrelatedBuffEvents;
        readonly int pid;
        bool ended;
        readonly int slot;
        int slots;

        internal Recorder(string id,JObject q,UnitEntityData actor,UnitEntityData target,Kingmaker.UnitLogic.Abilities.AbilityData skill,string save,int pid)
        {
            Id=id;
            Query=q;
            actorId=actor.UniqueId;
            targetId=target?.UniqueId;
            neighborId=(string)q["neighbor"];
            abilityId=skill.Blueprint.AssetGuid.ToString();
            variantId=VariantId(skill);
            until=(string)q["until"];
            this.save=save;
            this.pid=pid;
            if (skill.IsSpontaneous)
            {
                bookId=skill.Spellbook.Blueprint.AssetGuid.ToString();
                slot=skill.SpellLevel;
                slots=skill.Spellbook.GetSpontaneousSlots(slot);
            }
        }

        internal void Open()
        {
            try
            {
                subscriptions.Add(EventBus.Subscribe(this));
                foreach (var thread in LogThreadService.Instance.AllThreads)
                {
                    var name=thread.GetType().Name;
                    subscriptions.Add(thread.ObserveAdd().Subscribe(e=>Record(()=> {
                        var text=e.Value?.Message;
                        if (text!=null) Emit("log","added",null,null,null,null,new {
                            channel=name,text=text.Substring(0,Math.Min(640,text.Length)),shortened=text.Length>640
                        });
                    })));
                }
            }
            catch { Close("subscription_failed"); throw; }
        }

        // Finish on a real event, before the next client poll can bring in the rest of the fight.
        // Buff removal callbacks run before stat modifiers are detached. Read back on the next Update.
        internal void Checkpoint()
        {
            if (!ended || (actionTrace==Id && command!=null)) return;
            var game=Game.Instance;
            var header=new Wire { pid=pid,gameId=game.Player.GameId,area=game.CurrentlyLoadedArea.AssetGuid.ToString(),
                mode=game.CurrentMode.ToString(),paused=game.IsPaused,inCombat=game.Player.IsInCombat,
                frame=Time.frameCount,isolated=true };
            After=Snapshot(header,Query,save,out _,out _,out _);
            Close("closed");
        }

        internal void Close(string reason)
        {
            if (Closed!=null) return;
            Closed=reason;
            endFrame=Time.frameCount;
            endTime=Time.realtimeSinceStartup;
            foreach (var link in subscriptions)
                try { link.Dispose(); }
                catch (Exception e) { error="dispose_"+e.GetType().Name; }
            subscriptions.Clear();
            flying.Clear();
        }

        int? KeyOf(object value) => value==null ? null : ids.GetValue(value,_=>new Key {Number=++identity}).Number;

        void Record(Action read)
        {
            if (Closed!=null) return;
            long start=Stopwatch.GetTimestamp();
            try {read();}
            catch (Exception ex) {error ??= ex.GetType().Name+":"+ex.Message;}
            finally {callbacks++; ticks+=Stopwatch.GetTimestamp()-start;}
        }

        void Emit(string kind,string phase,UnitEntityData who,UnitEntityData to,object rule,MechanicsContext ctx,
            object data,RulebookEvent parent=null)
        {
            // Entering combat refreshes auras on the entire map. Keep all effects on monitored units
            // and all applications of the selected ability, including unexpected fourth targets.
            if (kind is "buff" or "buffCheck" && to!=null && to.UniqueId!=actorId &&
                to.UniqueId!=targetId && to.UniqueId!=neighborId && ctx?.SourceAbility?.AssetGuid.ToString()!=abilityId)
            { unrelatedBuffEvents++; return; }
            if (entries.Count==Capacity) { entries.Dequeue(); lost++; }
            entries.Enqueue(new {seq=++seq,frame=Time.frameCount,time=Game.Instance.Player.GameTime.TotalSeconds,
                kind,phase,actor=who?.UniqueId,target=to?.UniqueId,eventId=KeyOf(rule),parent=ReferenceEquals(rule,parent) ? null : KeyOf(parent),
                root=KeyOf(ctx?.SourceAbilityContext),source=ctx?.SourceAbility?.AssetGuid.ToString(),data});
        }

        internal object Page(int cursor)
        {
            if (cursor<0 || cursor>seq) throw new ArgumentException("invalid_cursor");
            var page=entries.Skip(Math.Max(0,cursor-lost)).Take(PageSize).ToArray();
            return new {trace=Id,session,generation=Generation,closed=Closed,action=Id==actionTrace ? ActionReport() : null,cursor,next=Math.Max(cursor,lost)+page.Length,
                last=seq,lost,unrelatedBuffEvents,gap=cursor<lost,error,events=page,callbacks,microseconds=1e6*ticks/Stopwatch.Frequency,
                frames=(Closed==null ? Time.frameCount : endFrame)-Frame,seconds=(Closed==null ? Time.realtimeSinceStartup : endTime)-Started};
        }

        static object Values(IEnumerable<DamageValue> values)
        {
            if (values==null) return null;
            var list=values.Take(17).Select(v=>{
                var src=v.Source;
                var dice=src.Dice.ModifiedValue;
                return new {kind=src is EnergyDamage e ? e.EnergyType.ToString() : src.Type.ToString(),
                    dice=dice.Dice.ToString(),rolls=dice.Rolls,roll=v.RollResult,bonus=src.Bonus,extra=src.BonusTargetRelated,
                    plus=v.RollAndBonusValue,beforeReduction=v.ValueWithoutReduction,resistance=(int)src.ReductionBecauseResistance,
                    bypass=src.IgnoreReduction,reduction=v.Reduction,value=v.FinalValue,immune=src.Immune,decline=src.Decline.Value.ToString(),
                    percent=src.BonusPercent,preRolled=src.PreRolledValue,half=(bool)src.Half,
                    source=src.SourceFact?.Blueprint?.AssetGuid.ToString()};
            }).ToArray();
            if (list.Length>16) throw new InvalidOperationException("damage_component_limit");
            return list;
        }

        void Cast(RuleCastSpell e,bool after) => Record(()=> {
            Emit("cast",after?"after":"before",e.Initiator,e.SpellTarget?.Unit,e,e.Context,new {
                ability=e.Spell.Blueprint.AssetGuid.ToString(),variant=VariantId(e.Spell),meta=Meta(e.Spell),
                success=after ? (bool?)e.Success : null,level=e.Context.Params?.CasterLevel,dc=e.Context.Params?.DC,
                resource=Resource(e.Spell),duplicate=e.IsDuplicateSpellApplied,
                point=e.SpellTarget==null ? null : new[]{e.SpellTarget.Point.x,e.SpellTarget.Point.y,e.SpellTarget.Point.z}
            },e.Reason?.Rule);
            if (after && e.Result!=null)
            {
                if (flying.Count>=32) error="delivery_limit";
                else flying.Add(e);
            }
        });
        // Active execution processes are inspected on the game thread, never serialized or queued.
        readonly List<RuleCastSpell> flying=new();
        internal void Poll()
        {
            if (bookId!=null)
            {
                var actor=Game.Instance.Player.Party.FirstOrDefault(u=>u.UniqueId==actorId);
                var book=actor?.Spellbooks.SingleOrDefault(b=>b.Blueprint.AssetGuid.ToString()==bookId);
                if (book==null) {error="spellbook_lost"; return;}
                int count=book.GetSpontaneousSlots(slot);
                if (count!=slots)
                {
                    Emit("resource","changed",actor,actor,null,null,new {id=bookId,level=slot,old=slots,count});
                    slots=count;
                }
            }
            if (flying.Count==0) return;
            Record(()=> {
                for (int i=flying.Count-1;i>=0;i--)
                {
                    var e=flying[i];
                    if (!e.Result.IsEnded) continue;
                    Emit("delivery","ended",e.Initiator,e.SpellTarget?.Unit,e,e.Context,new {resource=Resource(e.Spell)},e);
                    if (until=="delivery" && e.Initiator.UniqueId==actorId && e.Spell.Blueprint.AssetGuid.ToString()==abilityId &&
                        VariantId(e.Spell)==variantId) ended=true;
                    flying.RemoveAt(i);
                }
            });
        }

        void Save(RuleSavingThrow e,bool after) => Record(()=> Emit("save",after?"after":"before",e.Initiator,e.Initiator,
            e,e.Reason?.Context,new {type=e.Type.ToString(),dc=e.DifficultyClass,stat=after ? (int?)e.StatValue : null,
                roll=after && e.D20!=null ? (int?)((int)e.D20) : null,bonus=e.SuccessBonus,auto=e.AutoPass,
                passed=after ? (bool?)e.IsPassed : null,evasion=e.Evasion,improved=e.ImprovedEvasion},e.Reason?.Rule));
        void Resist(RuleSpellResistanceCheck e,bool after) => Record(()=> Emit("sr",after?"after":"before",e.Initiator,e.Target,
            e,e.Context,new {roll=after && e.Roll!=null ? (int?)((int)e.Roll) : null,penetration=e.SpellPenetration,
                resistance=e.SpellResistance,immune=e.TargetIsImmune,resisted=after ? (bool?)e.IsSpellResisted : null},e.Reason?.Rule));
        void Calculate(RuleCalculateDamage e,bool after) => Record(()=> Emit("calculate",after?"after":"before",
            e.Initiator,e.Target,e,e.ParentRule.Reason?.Context,new {parts=after ? Values(e.CalculatedDamage) : null},e.ParentRule));
        void Deal(RuleDealDamage e,bool after) => Record(()=> Emit("deal",after?"after":"before",e.Initiator,e.Target,
            e,e.Reason?.Context,new {vitals=Vitals(e.Target),parts=after ? Values(e.ResultList) : null,
                result=after ? (int?)e.Result : null,beforeDifficulty=e.DamageBeforeDifficulty,difficulty=e.DifficultyModifier,
                half=e.Half,halfSave=e.HalfBecauseSavingThrow,redirect=e.RedirectionTarget.UniqueId,
                fake=e.IsFake,ignoreReduction=e.IgnoreDamageReduction,limit=e.MinHPAfterDamage,
                ability=e.SourceAbility?.AssetGuid.ToString()},e.Reason?.Rule));
        void Permit(RuleCanApplyBuff e,bool after) => Record(()=> Emit("buffCheck",after?"after":"before",e.Context?.MaybeCaster,
            e.Initiator,e,e.Context,new {guid=e.Blueprint.AssetGuid.ToString(),allowed=after ? (bool?)e.CanApply : null,
                duration=e.Duration?.TotalSeconds},e.Reason?.Rule));
        void Effect(Buff b,string phase) => Record(()=> Emit("buff",phase,b.Context?.MaybeCaster,b.Owner,null,b.Context,
            new {guid=b.Blueprint.AssetGuid.ToString(),id=b.UniqueId,rank=b.Rank,left=b.TimeLeft.TotalSeconds,
                vitals=Vitals(b.Owner)}));
        public void HandleAbilityResourceChange(UnitEntityData unit,UnitAbilityResource resource,int oldAmount) =>
            Record(()=>Emit("resource","changed",unit,unit,null,null,new {id=resource.Blueprint.AssetGuid.ToString(),
                old=oldAmount,count=resource.Amount}));
        public void HandleUnitCommandDidEnd(UnitCommand order)
        {
            if (order.Executor?.UniqueId!=actorId || order is not Kingmaker.UnitLogic.Commands.UnitUseAbility cast ||
                cast.Ability.Blueprint.AssetGuid.ToString()!=abilityId || VariantId(cast.Ability)!=variantId) return;
            Record(()=>Emit("command","end",order.Executor,order.TargetUnit,order,null,new {
                ability=cast.Ability.Blueprint.AssetGuid.ToString(),variant=VariantId(cast.Ability),
                result=order.Result.ToString(), started=order.IsStarted,acted=order.IsActed,
                interrupt=order.Result==UnitCommand.ResultType.Interrupt ?
                    new StackTrace().GetFrames()?.Select(f=>f.GetMethod())
                        .Where(m=>m?.DeclaringType?.Namespace?.StartsWith("Kingmaker.",StringComparison.Ordinal)==true)
                        .Take(12).Select(m=>m.DeclaringType.Name+"."+m.Name).ToArray() : null
            }));
        }
        public void HandleBuffDidAdded(Buff b) => Effect(b,"added");
        public void HandleBuffDidRemoved(Buff b)
        {
            Effect(b,"removed");
            if (until!=null && until==b.Blueprint.AssetGuid.ToString() && b.Context?.MaybeCaster?.UniqueId==actorId &&
                b.Context.SourceAbility?.AssetGuid.ToString()==abilityId && b.Owner.Unit.UniqueId==actorId) ended=true;
        }
        public void OnEventAboutToTrigger(RuleAttackRoll e) =>
            Record(()=>Emit("attack","before",e.Initiator,e.Target,e,e.Reason?.Context,null,e.Reason?.Rule));
        public void OnEventDidTrigger(RuleAttackRoll e) =>
            Record(()=>Emit("attack","after",e.Initiator,e.Target,e,e.Reason?.Context,new {
                hit=e.IsHit, result=e.Result.ToString(),fake=e.IsFake
            },e.Reason?.Rule));
        public void OnEventAboutToTrigger(RuleCastSpell e) => Cast(e,false);
        public void OnEventDidTrigger(RuleCastSpell e) => Cast(e,true);
        public void OnEventAboutToTrigger(RuleSavingThrow e) => Save(e,false);
        public void OnEventDidTrigger(RuleSavingThrow e) => Save(e,true);
        public void OnEventAboutToTrigger(RuleSpellResistanceCheck e) => Resist(e,false);
        public void OnEventDidTrigger(RuleSpellResistanceCheck e) => Resist(e,true);
        public void OnEventAboutToTrigger(RuleCalculateDamage e) => Calculate(e,false);
        public void OnEventDidTrigger(RuleCalculateDamage e) => Calculate(e,true);
        public void OnEventAboutToTrigger(RuleDealDamage e) => Deal(e,false);
        public void OnEventDidTrigger(RuleDealDamage e) => Deal(e,true);
        public void OnEventAboutToTrigger(RuleCanApplyBuff e) => Permit(e,false);
        public void OnEventDidTrigger(RuleCanApplyBuff e) => Permit(e,true);
    }
}
