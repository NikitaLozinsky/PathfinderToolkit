using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.Designers.EventConditionActionSystem.Evaluators;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.Enums;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.ResourceLinks;
using Kingmaker.UnitLogic.Interaction;
using UnityEngine;
using UnityModManagerNet;
using static PathfinderToolkit.Generated.BlueprintIds;
using PathfinderToolkit.Generated;

namespace PathfinderTestCompanion;

[HarmonyPatch]
public static partial class Entry
{
    const string Prefix = "PathfinderTestCompanion.";
    const string Area = "bad465e5404604346bdf71ef50b3299a";
    const string FullPartyArea = "8217b05e37078414981d994151f0ffb1";
    static bool openMeeting;
    static string meetingArea = Area;
    static UnityModManager.ModEntry mod;
    static BlueprintUnit npc;
    static BlueprintDialog dialog;
    static object handled;
    static bool stopped;

    public static bool Load(UnityModManager.ModEntry entry)
    {
        var args = Environment.GetCommandLineArgs();
        if (!args.Any(a => a.StartsWith("-pfkit=") && Guid.TryParseExact(a.Substring(7), "N", out _)) ||
            !args.Any(a => a.StartsWith("-pfprofile=") && a.Length == 75)) return true;
        openMeeting = args.Contains("-pfmeeting") && args.Contains("-pfstory");
        if (args.Contains("-pffullparty")) meetingArea = FullPartyArea;
        mod = entry;
        new Harmony(entry.Info.Id).PatchAll(typeof(Entry).Assembly);
        Localize(LocalizationManager.CurrentPack);
        entry.OnUpdate = Update;
        return true;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(LocalizationManager), nameof(LocalizationManager.LoadPack), new[] { typeof(Locale) })]
    static void Localize(LocalizationPack __result)
    {
        if (__result == null || __result.Locale == Locale.Sound) return;
        bool ru = __result.Locale == Locale.ruRU;
        __result.PutString(Prefix + "Name", ru ? "Дозорная" : "Sentry");
        __result.PutString(Prefix + "CampCue", ru ? "В лагере всё спокойно. Я останусь на посту." : "All quiet in camp. I'll stay on watch.");
        __result.PutString(Prefix + "RoomArea", ru ? "Караульная" : "Guardroom");
        SealStrings(__result, ru);
        FinalStrings(__result, ru);
        foreach (var line in Bond.Lines)
            __result.PutString(Prefix + line.Key, line.Value[ru ? 0 : 1]);
        __result.PutString(Prefix + "BookReaction", ru ? "Погоди, дай угадаю. Опять устав караульной службы?" : "Wait, let me guess. The watch manual again?");
        __result.PutString(Prefix + "BookRest", ru ? "Помнишь, мы спросили, что читает Клэйм? А я ведь всерьёз думала, что это устав. Завтра попрошу у него эту книгу. Хочу узнать, о чём писала святая." : "Remember asking what Claime was reading? I really thought it was the watch manual. Tomorrow I’ll borrow that book. I want to know what the saint wrote.");
        GeneratedDialogs.RegisterLocalizations(__result);
    }

    static T Ref<T>(string id) where T : BlueprintReferenceBase, new()
    {
        var result = new T();
        AccessTools.Field(typeof(BlueprintReferenceBase), "deserializedGuid").SetValue(result, BlueprintGuid.Parse(id));
        return result;
    }

    static void Set(object owner, string field, object value) =>
        AccessTools.Field(owner.GetType(), field).SetValue(owner, value);

    static SelectionEntry Choice(string selection, params string[] choices)
    {
        var row = new SelectionEntry();
        Set(row, "m_Selection", Ref<BlueprintFeatureSelectionReference>(selection));
        Set(row, "m_Features", choices.Select(Ref<BlueprintFeatureReference>).ToArray());
        return row;
    }

    static bool AlreadyRecruited() =>
        Game.Instance.Player.AllCrossSceneUnits.Any(u => u.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion);

    sealed class JoinParty : Recruit
    {
        public override void RunAction()
        {
            var game = Game.Instance;
            var speaker = game.DialogController.FirstSpeaker;
            if (stopped || game.DialogController.Dialog != dialog || speaker?.View == null ||
                speaker.OriginalBlueprint != npc || !speaker.IsInGame ||
                game.CurrentlyLoadedArea?.AssetGuid.ToString() != meetingArea || AlreadyRecruited())
            {
                mod.Logger.Error("Recruitment refused: invalid speaker, area or roster");
                return;
            }
            // Recruit removes the newcomer to reserve before its overflow check.
            AddToParty = game.Player.Party.Count < 6;
            base.RunAction();
            // ChangeUnitBlueprint transfers the view before the old NPC is removed from the active pool.
            if (speaker.DestroyMark && speaker.View == null)
                speaker.IsInGame = false;
        }
    }

    static GameAction MakeRecruitAction(string companionGuid, bool matchPlayerXpExactly)
    {
        var data = new Recruit.RecruitData { NPCUnit = new DialogFirstSpeaker() };
        Set(data, "m_CompanionBlueprint", Ref<BlueprintUnitReference>(companionGuid));
        return new JoinParty
        {
            Recruited = new[] { data },
            MatchPlayerXpExactly = matchPlayerXpExactly,
            OnRecruit = new ActionList(),
            OnRecruitImmediate = new ActionList()
        };
    }

    static BlueprintUnit MakeUnit(bool companion)
    {
        var label = ScriptableObject.CreateInstance<SharedStringAsset>();
        label.String = new LocalizedString { Key = Prefix + "Name" };
        var unit = new BlueprintUnit
        {
            name = companion ? Name_Companion : Name_MeetingNpc,
            AssetGuid = BlueprintGuid.Parse(companion ? Id_Companion : Id_MeetingNpc),
            LocalizedName = label,
            Prefab = new UnitViewLink { AssetId = "1088cee2dc6a9144fbc95e84efa273b2" },
            // BlueprintUnit.PreloadResources calls Preload even for unused effects.
            Visual = new UnitVisualParams
            {
                ArmorFx = new PrefabLink(),
                BloodPuddleFx = new PrefabLink(),
                DismemberFx = new PrefabLink(),
                RipLimbsApartFx = new PrefabLink()
            },
            Skills = new BlueprintUnit.UnitSkills(),
            FactionOverrides = new FactionOverrides(),
            Gender = Gender.Female,
            Strength = 15,
            Dexterity = 12,
            Constitution = 14,
            Intelligence = 8,
            Wisdom = 13
        };
        Set(unit, "m_Faction", Ref<BlueprintFactionReference>(companion ? "72f240260881111468db610b6c37c099" : "d64258e86eeb1d8479f35a9b16f6590a"));
        Set(unit, "m_Brain", Ref<BlueprintBrainReference>(companion ? "cf986dd7ba9d4ec46ad8a3a0406d02ae" : "5abc8884c6f15204c8604cb01a2efbab"));
        Set(unit, "m_Race", Ref<BlueprintRaceReference>("0a5d473ead98b0646b94495af250fdc4"));
        Set(unit, "m_Portrait", Ref<BlueprintPortraitReference>("fffa210b164ce9549bf8ecc7f6a3fa34"));
        Set(unit, "m_AddFacts", Array.Empty<BlueprintUnitFactReference>());
        Set(unit, "m_AdditionalTemplates", Array.Empty<BlueprintUnitTemplateReference>());
        Set(unit, "m_StartingInventory", Array.Empty<BlueprintItemReference>());
        Set(unit.Body, "m_EmptyHandWeapon", Ref<BlueprintItemWeaponReference>("20375b5a0c9243d45966bd72c690ab74"));
        Set(unit.Body, "m_PrimaryHand", Ref<BlueprintItemEquipmentHandReference>("6fd0a849531617844b195f452661b2cd"));
        Set(unit.Body, "m_Armor", Ref<BlueprintItemArmorReference>("c65f6fc979d5556489b20e478189cbdd"));
        var levels = new AddClassLevels
        {
            name = "$PFKitLevel",
            Levels = 1,
            RaceStat = StatType.Strength,
            LevelsStat = StatType.Strength,
            Selections = new[]
            {
                Choice("247a4068296e8be42890143f451b4b45", "d09b20029e9abfe4480b356c92095623", "797f25d709f559546b29e7bcb181cc74"),
                Choice("41c8486641f7d6d4283ca9dae4147a9f", "9972f33f977fc724c838e59641b2fca5")
            }
        };
        Set(levels, "m_CharacterClass", Ref<BlueprintCharacterClassReference>("48ac8db94d5de7645906c7d0ad3bcfbd"));
        if (companion)
        {
            var talk = new CampTalk { name = "$PFKitCampTalk", Conditions = new ConditionsChecker(), NoDialogActions = new ActionList() };
            Set(talk, "m_Dialog", Ref<BlueprintDialogReference>(Id_CampDialog));
            unit.ComponentsArray = new BlueprintComponent[] { levels, talk };
            return unit;
        }
        var click = new DialogOnClick { name = "$PFKitTalk", Conditions = new ConditionsChecker(), NoDialogActions = new ActionList() };
        Set(click, "m_Dialog", Ref<BlueprintDialogReference>(Id_Dialog));
        unit.ComponentsArray = new BlueprintComponent[] { levels, click };
        return unit;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache), nameof(BlueprintsCache.Init))]
    static void Register()
    {
        if (stopped || npc != null) return;
        try
        {
            var allIds = new List<string> { Id_MeetingNpc, Id_Companion, Id_CampDialog, Id_CampCue, Id_BookReaction, Id_BookRest, Id_BookDialog };
            if (RoomInstalled) allIds.AddRange(new[] { Id_RoomArea, Id_RoomEntry });
            allIds.AddRange(SealIds);
            allIds.AddRange(FinalIds);
            allIds.AddRange(BondIds.Values);
            allIds.AddRange(GeneratedDialogs.AllBlueprintIds);
            foreach (var id in allIds)
                if (ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(id)) != null)
                    throw new InvalidOperationException("Conflict " + id);

            var dialogBlueprints = GeneratedDialogs.CreateAll(MakeRecruitAction, out dialog);
            var unit = MakeUnit(false);
            var toRegister = new List<BlueprintScriptableObject> { MakeUnit(true) };
            if (RoomInstalled) toRegister.AddRange(RoomBlueprints());
            toRegister.AddRange(SealBlueprints());
            toRegister.AddRange(FinalBlueprints());
            toRegister.AddRange(BondBlueprints());
            toRegister.AddRange(BookBlueprints());
            toRegister.AddRange(CampBlueprints());
            toRegister.AddRange(dialogBlueprints);
            toRegister.Add(unit);
            foreach (var bp in toRegister)
            {
                bp.OnEnable();
                ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(bp.AssetGuid, bp);
            }
            InstallBookReaction();
            InstallFinalPage();
            npc = unit;
            mod.Logger.Log($"Registered meeting, companion and authored dialog ({dialogBlueprints.Length} blueprints from {GeneratedDialogs.SourceFile})");
        }
        catch (Exception e) { Fail(e); }
    }

    static void Fail(Exception e)
    {
        stopped = true;
        mod.Logger.Error(e.ToString());
    }

    static void Update(UnityModManager.ModEntry entry, float dt)
    {
        if (stopped || npc == null) return;
        try
        {
            var game = Game.Instance;
            if (game == null || game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess) return;
            TryBookRest(game);
            if (game.CurrentlyLoadedArea?.AssetGuid.ToString() != meetingArea ||
                LoadingProcess.Instance.IsLoadingInProcess || game.Player?.MainCharacter.Value == null) return;
            var area = game.LoadedAreaState;
            if (area?.MainState == null || area.Blueprint != game.CurrentlyLoadedArea || ReferenceEquals(area, handled)) return;
            handled = area;
            PlaceBeacon();
            if (AlreadyRecruited())
            {
                var sentry = Sentry();
                if (sentry.Get<Kingmaker.UnitLogic.Parts.UnitPartCompanion>()?.State == Kingmaker.UnitLogic.Parts.CompanionState.Remote &&
                    meetingArea == Area && !game.Player.Party.Contains(sentry)) AtPost(sentry);
                return;
            }
            var existing = area.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u => u.OriginalBlueprint == npc);
            var hero = game.Player.MainCharacter.Value;
            var point = meetingArea == Area ? Post : hero.Position + Vector3.right;
            var actor = existing ?? game.EntityCreator.SpawnUnit(npc, point, Quaternion.identity, area.MainState);
            if (actor?.View == null) throw new InvalidOperationException("No meeting NPC view");
            if (openMeeting)
            {
                openMeeting = false;
                var click = npc.GetComponent<DialogOnClick>();
                if (game.DialogController.Dialog != null || !click.IsAvailable(hero, actor))
                    throw new InvalidOperationException("Meeting unavailable");
                click.Interact(hero, actor);
            }
            entry.Logger.Log($"{(existing == null ? "Spawned" : "Restored")} {actor.UniqueId} {actor.CharacterName} level={actor.Descriptor.Progression.CharacterLevel} greeting={dialog.FirstCue.Cues[0].GetBlueprint()?.name}");
        }
        catch (Exception e) { Fail(e); }
    }
}
