using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Kingmaker.UI.MVVM._VM.Dialog.Interchapter;

namespace CompanionMod;

public static partial class Entry
{
    // The vanilla fallback is the main character. Override only our own page.
    [HarmonyPostfix, HarmonyPatch(typeof(InterchapterVM), "SetMirror")]
    static void EndingPortrait(InterchapterVM __instance, BlueprintBookPage page)
    {
        if (stopped || !__instance.IsEpilogue || page?.AssetGuid.ToString() != (string)Content["ids"]["EndingPage"]) return;
        try
        {
            var portrait = Companion()?.Portrait?.FullLengthPortrait;
            if (portrait) __instance.Mirror.Value = portrait;
            else Report("ending.portrait", "blocked", "No full-length portrait");
        }
        catch (Exception e) { Report("ending.portrait", "failed", e.Message); }
    }

    sealed class HasEnding : Condition
    {
        public string Key;
        protected override string GetConditionCaption() => Key ?? "Companion epilogue";
        protected override bool CheckCondition()
        {
            try
            {
                var actor = Lookup<BlueprintUnit>("Companion");
                if (Game.Instance.Player.AllCrossSceneUnits.Count(u => !u.DestroyMark && u.OriginalBlueprint == actor) != 1)
                {
                    Report("ending", "blocked", "No unique companion");
                    return false;
                }
                var best = Entries(Story["endings"]).Where(e => Entry.Check("ending." + e.Name, e.Value["when"]))
                    .GroupBy(e => (int?)e.Value["priority"] ?? 0).OrderByDescending(g => g.Key).FirstOrDefault();
                var candidates = best?.Select(e => e.Name).ToArray() ?? Array.Empty<string>();
                if (candidates.Length != 1)
                {
                    Report("ending", candidates.Length == 0 ? "blocked" : "conflict", string.Join(", ", candidates));
                    return false;
                }
                Report("ending", "available", candidates[0]);
                return Key == null || candidates[0] == Key;
            }
            catch (Exception e) { Report("ending", "unknown", e.Message); return false; }
        }
    }

    static void BuildEnding(List<BlueprintScriptableObject> blueprints)
    {
        var endings = Entries(Story["endings"]).ToArray();
        if (endings.Length == 0) return;
        ConditionsChecker Filter(string key = null) => new() { Conditions = new Condition[] { new HasEnding { Key = key } } };
        var model = Lookup<BlueprintBookPage>("8534fc624cc202148add7b96510d7842");
        var background = ResourcesLibrary.TryGetBlueprint<BlueprintBookPage>((string)Story["epilogue"]["background"]);
        if (background == null) Report("ending.background", "failed", "Using default background");
        foreach (var ending in endings)
            blueprints.Add(new BlueprintCue {
                name = InternalName(ending.Name), AssetGuid = BlueprintGuid.Parse(Id(ending.Name)),
                Text = StoryText(ending.Name), Speaker = new DialogSpeaker { NoSpeaker = true },
                Conditions = Filter(ending.Name), OnShow = new ActionList(), OnStop = new ActionList(),
                Continue = new CueSelection(), Answers = new List<BlueprintAnswerBaseReference>()
            });
        blueprints.Add(new BlueprintBookPage {
            name = InternalName("EndingPage"), AssetGuid = BlueprintGuid.Parse(Id("EndingPage")),
            Title = new LocalizedString { Key = Prefix + "Name" }, OnShow = new ActionList(), Conditions = Filter(),
            ImageLink = background?.ImageLink ?? model.ImageLink, Answers = model.Answers.ToList(),
            Cues = endings.Select(e => Ref<BlueprintCueBaseReference>(Id(e.Name))).ToList()
        });
    }

    static void InstallEnding()
    {
        if (!Entries(Story["endings"]).Any()) return;
        try
        {
            var sequence = (string)Story["epilogue"]["sequence"];
            var anchor = (string)Story["epilogue"]["before"];
            var pages = Lookup<BlueprintCueSequence>(sequence).Cues;
            var page = Id("EndingPage");
            if (pages.Any(c => c?.Guid.ToString() == page)) return;
            if (pages.Count(c => c?.Guid.ToString() == anchor) != 1)
            {
                Report("ending.install", "conflict", "Missing or ambiguous anchor " + anchor);
                return;
            }
            pages.Insert(pages.FindIndex(c => c?.Guid.ToString() == anchor), Ref<BlueprintCueBaseReference>(page));
            Report("ending.install", "applied", sequence);
        }
        catch (Exception e) { Report("ending.install", "failed", e.Message); }
    }
}
