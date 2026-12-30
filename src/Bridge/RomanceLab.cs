using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.Designers.EventConditionActionSystem.Conditions;
using Kingmaker.GameModes;
using Kingmaker.UnitLogic.Alignments;
using Newtonsoft.Json;
#if KINGMAKER
using Kingmaker.Blueprints.Items;
using Kingmaker.Blueprints.Root;
#else
using Kingmaker.AreaLogic.Etudes;
#endif

namespace PathfinderToolkit;

// Technical comparison only. The test replaces the lead-in and stops after the immediate
// reply. Native answers, their checks and the approved actions run in DialogController.
internal static class RomanceLab
{
    private static readonly HashSet<string> Used = new();
    private static readonly bool Enabled=Environment.GetCommandLineArgs().Contains("-pfromancelab");

    private static T Load<T>(string id) where T : BlueprintScriptableObject =>
        ResourcesLibrary.TryGetBlueprint<T>(id) ?? throw new InvalidOperationException("missing_lab_blueprint "+id);

    // Only edit transient copies. Preserve GUIDs for the controller's history and save serializer.
    private static T Copy<T>(T bp) where T : BlueprintScriptableObject
    {
#if KINGMAKER
        var copy=UnityEngine.Object.Instantiate(bp);
        copy.AssetGuid=bp.AssetGuid;
        return copy;
#else
        return (T)AccessTools.Method(typeof(object),"MemberwiseClone").Invoke(bp,null);
#endif
    }

#if KINGMAKER
    private static void Add(CueSelection s,BlueprintCue cue) => s.Cues.Add(cue);
    private static List<BlueprintAnswerBase> Answers(params BlueprintAnswerBase[] items) => items.ToList();
    private static IEnumerable<BlueprintAnswerBase> Resolve(List<BlueprintAnswerBase> items) => items;
#else
    private static T Ref<T>(BlueprintScriptableObject item) where T : BlueprintReferenceBase,new()
    {
        var r=BlueprintReferenceBase.CreateTyped<T>(item);
        AccessTools.Property(typeof(BlueprintReferenceBase),"Cached").SetValue(r,item,null);
        return r;
    }
    private static void Add(CueSelection s,BlueprintCue cue) => s.Cues.Add(Ref<BlueprintCueBaseReference>(cue));
    private static List<BlueprintAnswerBaseReference> Answers(params BlueprintAnswerBase[] items) =>
        items.Select(Ref<BlueprintAnswerBaseReference>).ToList();
    private static IEnumerable<BlueprintAnswerBase> Resolve(List<BlueprintAnswerBaseReference> items) =>
        items.Select(r=>r.Get());
#endif

#if !KINGMAKER
    private static readonly HashSet<string> Roots=new(){
        "ArueshalaeRomance","DaeranRomance","GalfreyRomance","UlbrigRomance",
        "LannRomance","CamelliaRomance","SosielRomance","WenduagRomance"
    };
    private static bool CanSeed(string name) => Roots.Contains(name) || name=="CamelliaRomance_Start" ||
        name=="ArueshalaeRomance_Fail" || (name.EndsWith("_Active",StringComparison.Ordinal) && Roots.Contains(name.Substring(0,name.Length-7)));
#endif
    private static bool Allowed(GameAction a)
    {
#if KINGMAKER
        if (a is Conditional c)
            return new[]{c.IfTrue,c.IfFalse}.All(list=>list?.Actions==null||list.Actions.All(Allowed));
        if (a is UnlockFlag u) return u.flag!=null && (u.flag.name.EndsWith("RomanceCounterValue") ||
            u.flag.name.EndsWith("RomanceLowerCutOff") || u.flag.name.EndsWith("RomanceUpperCutOff"));
        return a is RomanceLock || a is RomanceSetMinimum || a is RomanceSetMaximum ||
               a is RomanceIncrease || a is RomanceDecrease;
#else
        if (a is UpdateEtudes) return true;
        var e=a is StartEtude s && !s.Evaluate?s.Etude?.Get():
              a is CompleteEtude c && !c.Evaluate?c.Etude?.Get():null;
        return e!=null && (CanSeed(e.name) || e.name is "SosielConfidence_Flower" or "GalfreyRomance_Finished"
            or "DaeranRomance_LetsHideTrue" or "LannRomance_LannTrue1" or "ArueshalaeNexus_RomanceBark"
            or "LannRomance_DateWithLann");
#endif
    }

    private static ActionList Actions(ActionList source,List<string> skipped)
    {
        var actions=source?.Actions??Array.Empty<GameAction>();
        skipped.AddRange(actions.Where(a=>!Allowed(a)).Select(a=>a.GetType().Name));
        return new ActionList {Actions=actions.Where(Allowed).ToArray()};
    }

    private static BlueprintCue Line(BlueprintCue original,bool first,List<string> skipped)
    {
        var cue=Copy(original);
        cue.Speaker=new DialogSpeaker{NoSpeaker=true,MoveCamera=false};
        cue.Animation=default;
        cue.AlignmentShift=new AlignmentShift();
        cue.Answers=Answers();
        cue.Continue=new CueSelection();
#if KINGMAKER
        cue.Listener=null;
#else
        cue.Experience=DialogExperience.NoExperience;
#endif
        if (first)
        {
            cue.ShowOnce=cue.ShowOnceCurrentDialog=false;
            cue.Conditions=new ConditionsChecker();
            cue.OnShow=new ActionList();
            cue.OnStop=new ActionList();
        }
        else
        {
            cue.OnShow=Actions(original.OnShow,skipped);
            cue.OnStop=Actions(original.OnStop,skipped);
        }
        return cue;
    }

    private static BlueprintAnswer Answer(BlueprintAnswer original,List<string> skipped)
    {
        var answer=Copy(original);
        answer.AlignmentShift=new AlignmentShift();
#if !KINGMAKER
        answer.Experience=DialogExperience.NoExperience;
#endif
        answer.OnSelect=Actions(original.OnSelect,skipped);
        answer.NextCue=new CueSelection {Strategy=original.NextCue.Strategy};
        foreach(var next in original.NextCue.Cues)
        {
#if KINGMAKER
            var bp=next;
#else
            var bp=next.Get();
#endif
            if (!(bp is BlueprintCue cue)) throw new InvalidOperationException("unsupported_lab_cue");
            Add(answer.NextCue,Line(cue,false,skipped));
        }
        return answer;
    }

    // Recreate only historical prerequisites referenced by the two actual options. Never
    // insert the choices under test, or infer that the player reached this menu naturally.
    private static string[] PriorHistory(BlueprintAnswer[] pair)
    {
        var history=Game.Instance.Player.Dialog;
        var added=new List<string>();
        void Include(ConditionsChecker group)
        {
            foreach (var c in group?.Conditions??Array.Empty<Condition>())
            {
                if (c.Not) continue;
                if (c is AnswerSelected a && !a.CurrentDialog && a.Answer!=null && !pair.Contains(a.Answer))
                {
                    if (history.SelectedAnswers.Add(a.Answer)) added.Add(a.Answer.AssetGuid.ToString());
                }
                else if (c is CueSeen q && !q.CurrentDialog && q.Cue!=null)
                {
                    if (history.ShownCues.Add(q.Cue)) added.Add(q.Cue.AssetGuid.ToString());
                }
                else if (c is OrAndLogic nested) Include(nested.ConditionsChecker);
                else continue;
                if (group.Operation==Operation.Or) break;
            }
        }
        foreach (var a in pair) Include(a.ShowConditions);
#if !KINGMAKER
        // Galfrey's two refusals require a conjunction of four earlier reactions.
        foreach (var a in pair)
            foreach (var next in a.NextCue.Cues)
                if (next.Get() is BlueprintCue q && q.Conditions?.Conditions?.Length==4 &&
                    q.Conditions.Conditions.All(c=>c is CueSeen && !c.Not) &&
                    q.OnStop.Actions.Concat(q.OnShow.Actions).OfType<CompleteEtude>().Any(c=>c.Etude?.Get()?.name=="GalfreyRomance"))
                    Include(q.Conditions);
#endif
        return added.ToArray();
    }

    internal static void Prepare(Wire r,string arg,string profile)
    {
        void Block(string reason){r.state="blocked";r.reason=reason;}
        if (!Enabled || !r.isolated) {Block("romance_lab_required");return;}
        var p=arg.Split('|');
        var game=Game.Instance;
        if (p.Length!=9 || p[0]!="romance" || p[1]!=profile || p[2]!=r.area ||
            p.Skip(2).Take(6).Any(s=>!Guid.TryParseExact(s,"N",out _)) || p[6]==p[7] ||
            p[8].Split(',').Length>4 || p[8].Split(',').Any(s=>!Guid.TryParseExact(s,"N",out _)))
        {Block("invalid_romance_lab_request");return;}
        if (game.CurrentMode!=GameModeType.Default || game.IsPaused || game.Player.IsInCombat ||
            game.DialogController.Dialog!=null || game.Player.Dialog.Scheduled!=null || r.loadingScreen==true)
        {Block("lab_not_idle");return;}
        var skipped=new List<string>();
        var dialog=Copy(Load<BlueprintDialog>(p[3]));
        var entry=Load<BlueprintCue>(p[4]);
        var first=Line(entry,true,skipped);
        var options=Resolve(entry.Answers).ToArray();
        var group=options.OfType<BlueprintAnswersList>().SingleOrDefault(a=>a.AssetGuid.ToString()==p[5]);
        if (group!=null) options=Resolve(group.Answers).ToArray();
        else if (p[4]!=p[5]) {Block("lab_wrong_list");return;}
        var pair=options.OfType<BlueprintAnswer>().Where(a=>a.AssetGuid.ToString()==p[6]||a.AssetGuid.ToString()==p[7]).ToArray();
        string reset=null;
#if KINGMAKER
        // The surviving manual Varnhold slot is after this answer. Clear only that selection in the lab process.
        if (game.Player.StartPreset.DlcCampaign==DlcType.Varnhold &&
            p[6]=="ef3ad5e9c8b2a354986595ed280bef1a" && p[7]=="338bb9edd0de320499926e158b4094ed")
            reset=p[7];
#endif
        if (pair.Length!=2 || pair.Any(a=>a.HasShowCheck || a.CharacterSelection.SelectionType==CharacterSelection.Type.Manual ||
            (reset!=a.AssetGuid.ToString() && game.Player.Dialog.SelectedAnswers.Any(x=>x!=null && x.AssetGuid==a.AssetGuid))))
        {Block("lab_already_chosen_or_unsupported");return;}
        var answers=Answers(Answer(pair[0],skipped),Answer(pair[1],skipped));
        if (group!=null)
        {
            var list=Copy(group);
            list.Answers=answers;
            first.Answers=Answers(list);
        }
        else first.Answers=answers;
        dialog.Conditions=new ConditionsChecker();
        dialog.StartActions=new ActionList();
        dialog.FinishActions=new ActionList();
        dialog.ReplaceActions=new ActionList();
        dialog.StartPosition=null;
        dialog.FirstCue=new CueSelection();
        Add(dialog.FirstCue,first);
        if (!Used.Add(p[6])) {Block("lab_already_attempted");return;}
        var seed=p[8].Split(',');
#if KINGMAKER
        if (reset!=null) game.Player.Dialog.SelectedAnswers.Remove(Load<BlueprintAnswer>(reset));
#else
        if (seed.Any(id=>!CanSeed(Load<BlueprintEtude>(id).name))) {Block("not_romance_etude");return;}
#endif
        var prior=PriorHistory(pair);
        var details=new {kind="romance_pair",cue=p[4],parent=p[5],a=p[6],b=p[7],seed,skipped,reset,prior};
        StoryTimeline.Fixture(p[3],details);
        foreach(var id in seed)
        {
#if KINGMAKER
            var counter=Load<BlueprintRomanceCounter>(id);
            counter.UnlockFlags();
            counter.MinValueFlag.Value=1;
            counter.MaxValueFlag.Value=100;
            counter.CounterFlag.Value=50;
#else
            var stage=Load<BlueprintEtude>(id);
            var sys=game.Player.EtudesSystem;
            if (sys.EtudeIsNotStarted(stage)) sys.StartEtude(stage);
            if (sys.EtudeIsCompleted(stage)) {Block("lab_closed_at_source");return;}
#endif
        }
#if KINGMAKER
        if (p[6]=="307cfc9cfd7ec954b90030c5e3a30964")
        {
            var briar=Load<BlueprintItem>("a997311fafaaf6548be896f0a9ef24ec");
            if (game.Player.Inventory.Count(briar)==0) game.Player.Inventory.Add(briar,1);
        }
#else
        game.Player.EtudesSystem.UpdateEtudes();
#endif
        game.DialogController.StartDialogWithoutTarget(dialog,null,game.Player.MainCharacter.Value);
        using var output=new System.IO.StringWriter();
        new JsonSerializer().Serialize(output,details);
        r.control=output.ToString();
    }
}
