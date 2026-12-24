using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.Blueprints.Items.Equipment;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.Designers.EventConditionActionSystem.Evaluators;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.Enums;
using Kingmaker.Inspect;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.ResourceLinks;
using Kingmaker.UnitLogic.Interaction;
using UnityEngine;
using UnityModManagerNet;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

[HarmonyPatch]
public static class Entry
{
    public const int CurrentStateVersion = 2;
    const string Prefix = "PathfinderTestCompanion.";
    const string Area = "bad465e5404604346bdf71ef50b3299a";
    const string FullPartyArea = "8217b05e37078414981d994151f0ffb1";
    const string RetiredDeclineGuid = "c990f2d0a96d4c6c887925c895c9c800";
    const string MigrationRingGuid = "f333bf86cd122974792162cbcd27c9ed"; // RingOfProtection1
#if BROKEN_COMPANION_GUID
    const string RuntimeCompanionGuid = "4000eeeec53b4122aa8e8b893e3ca999";
#else
    const string RuntimeCompanionGuid = Id_Companion;
#endif

    static bool openMeeting;
    static string meetingArea = Area;
    static UnityModManager.ModEntry mod;
    static BlueprintUnit npc;
    static BlueprintUnit companionBp;
    static BlueprintDialog dialog;
    static BlueprintAnswer retiredDeclineTombstone;
    static BlueprintUnlockableFlag stateFlag;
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
        __result.PutString(Prefix + "Name", ru ? "Дозорный" : "Sentry");
        __result.PutString(Prefix + "Join", ru ? "Вступай в отряд" : "Join the party");
        __result.PutString(Prefix + "Greeting", ru ? "Привет. Я держу дозор у прохода." : "Hello. I guard this passage.");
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

    static UnitEntityData FindRecruitedCompanion() =>
        Game.Instance.Player.AllCharacters.FirstOrDefault(u => u?.OriginalBlueprint?.AssetGuid.ToString() == RuntimeCompanionGuid);

    static bool AlreadyRecruited() => FindRecruitedCompanion() != null;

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
            AddToParty = game.Player.Party.Count < 6;
            base.RunAction();
            if (speaker.DestroyMark && speaker.View == null)
                speaker.IsInGame = false;
        }
    }

    static BlueprintAnswer Answer(string name, string id, string key, params GameAction[] actions) =>
        new BlueprintAnswer
        {
            name = name, AssetGuid = BlueprintGuid.Parse(id), Text = new LocalizedString { Key = Prefix + key },
            NextCue = new CueSelection(), ShowCheck = new ShowCheck(), CharacterSelection = new CharacterSelection(),
            ShowConditions = new ConditionsChecker(), SelectConditions = new ConditionsChecker(),
            FakeChecks = Array.Empty<CheckData>(), OnSelect = new ActionList { Actions = actions }
        };

    static BlueprintUnit MakeUnit(bool companion)
    {
        var label = ScriptableObject.CreateInstance<SharedStringAsset>();
        label.String = new LocalizedString { Key = Prefix + "Name" };
        var unit = new BlueprintUnit
        {
            name = companion ? Name_Companion : Name_MeetingNpc,
            AssetGuid = BlueprintGuid.Parse(companion ? RuntimeCompanionGuid : Id_MeetingNpc),
            LocalizedName = label,
            Prefab = new UnitViewLink { AssetId = "d7d34a2cbeb4c6841905e87c51d04847" },
            Visual = new UnitVisualParams
            {
                ArmorFx = new PrefabLink(), BloodPuddleFx = new PrefabLink(),
                DismemberFx = new PrefabLink(), RipLimbsApartFx = new PrefabLink()
            },
            Skills = new BlueprintUnit.UnitSkills(), FactionOverrides = new FactionOverrides(),
            Gender = Gender.Male, Strength = 15, Dexterity = 12, Constitution = 14, Intelligence = 8, Wisdom = 13
        };
        Set(unit, "m_Faction", Ref<BlueprintFactionReference>(companion ? "72f240260881111468db610b6c37c099" : "d64258e86eeb1d8479f35a9b16f6590a"));
        Set(unit, "m_Brain", Ref<BlueprintBrainReference>(companion ? "cf986dd7ba9d4ec46ad8a3a0406d02ae" : "5abc8884c6f15204c8604cb01a2efbab"));
        Set(unit, "m_Race", Ref<BlueprintRaceReference>("0a5d473ead98b0646b94495af250fdc4"));
        Set(unit, "m_Portrait", Ref<BlueprintPortraitReference>("67fd62af4daf4ab587b5ec77e96e9b7e"));
        Set(unit, "m_AddFacts", Array.Empty<BlueprintUnitFactReference>());
        Set(unit, "m_AdditionalTemplates", Array.Empty<BlueprintUnitTemplateReference>());
        Set(unit, "m_StartingInventory", Array.Empty<BlueprintItemReference>());
        Set(unit.Body, "m_EmptyHandWeapon", Ref<BlueprintItemWeaponReference>("20375b5a0c9243d45966bd72c690ab74"));
        Set(unit.Body, "m_PrimaryHand", Ref<BlueprintItemEquipmentHandReference>("6fd0a849531617844b195f452661b2cd"));
        Set(unit.Body, "m_Armor", Ref<BlueprintItemArmorReference>("c65f6fc979d5556489b20e478189cbdd"));
        if (companion)
            Set(unit.Body, "m_Ring1", Ref<BlueprintItemEquipmentRingReference>(MigrationRingGuid));
        var levels = new AddClassLevels
        {
            name = "$PFKitLevel", Levels = 1, RaceStat = StatType.Strength, LevelsStat = StatType.Strength,
            Selections = new[]
            {
                Choice("247a4068296e8be42890143f451b4b45", "d09b20029e9abfe4480b356c92095623", "797f25d709f559546b29e7bcb181cc74"),
                Choice("41c8486641f7d6d4283ca9dae4147a9f", "9972f33f977fc724c838e59641b2fca5")
            }
        };
        Set(levels, "m_CharacterClass", Ref<BlueprintCharacterClassReference>("48ac8db94d5de7645906c7d0ad3bcfbd"));
        if (companion)
        {
            unit.ComponentsArray = new BlueprintComponent[] { levels };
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
            foreach (var id in new[] { Id_MeetingNpc, Id_Dialog, Id_Greeting, RuntimeCompanionGuid, Id_Join, RetiredDeclineGuid, Id_StateVersion })
                if (ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(id)) != null)
                    throw new InvalidOperationException("Conflict " + id);

            var greeting = new BlueprintCue
            {
                name = Name_Greeting, AssetGuid = BlueprintGuid.Parse(Id_Greeting),
                Text = new LocalizedString { Key = Prefix + "Greeting" }, Speaker = new DialogSpeaker(),
                Conditions = new ConditionsChecker(), OnShow = new ActionList(), OnStop = new ActionList(), Continue = new CueSelection()
            };
            dialog = new BlueprintDialog { name = Name_Dialog, AssetGuid = BlueprintGuid.Parse(Id_Dialog), FirstCue = new CueSelection() };
            dialog.FirstCue.Cues.Add(Ref<BlueprintCueBaseReference>(Id_Greeting));
            var data = new Recruit.RecruitData { NPCUnit = new DialogFirstSpeaker() };
            Set(data, "m_CompanionBlueprint", Ref<BlueprintUnitReference>(RuntimeCompanionGuid));
            var join = Answer(Name_Join, Id_Join, "Join", new JoinParty
            {
                Recruited = new[] { data }, MatchPlayerXpExactly = true,
                OnRecruit = new ActionList(), OnRecruitImmediate = new ActionList()
            });
            // Decline is retired in 0.2.0: excluded from active greeting answers, registered only as a deserialization tombstone.
            retiredDeclineTombstone = Answer("PathfinderTestCompanion_Decline_Retired", RetiredDeclineGuid, "Join");
            greeting.Answers.Add(Ref<BlueprintAnswerBaseReference>(Id_Join));

            stateFlag = new BlueprintUnlockableFlag
            {
                name = Name_StateVersion,
                AssetGuid = BlueprintGuid.Parse(Id_StateVersion)
            };

            companionBp = MakeUnit(true);
            var unit = MakeUnit(false);
            foreach (var bp in new BlueprintScriptableObject[] { companionBp, join, retiredDeclineTombstone, greeting, dialog, unit, stateFlag })
            {
                bp.OnEnable();
                ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(bp.AssetGuid, bp);
            }
            npc = unit;
            mod.Logger.Log($"Registered 0.2.0 companion={companionBp.name} ({RuntimeCompanionGuid}), retired={RetiredDeclineGuid}, stateFlag={Id_StateVersion}");
        }
        catch (Exception e) { Fail(e); }
    }

    static void MigrateIfNeeded(Game game)
    {
        var player = game.Player;
        int ver = player.UnlockableFlags.GetFlagValue(stateFlag);
        if (ver > CurrentStateVersion)
        {
            throw new InvalidOperationException($"Unsupported future stateVersion={ver} (max={CurrentStateVersion})");
        }
        var comp = FindRecruitedCompanion();
        if (ver == CurrentStateVersion)
        {
            mod.Logger.Log($"Migration skipped: stateVersion={ver} already current, instance={comp?.UniqueId ?? "none"}, blueprintName={companionBp.name}");
            return;
        }

        int cleanedInspect = 0;
        var unitInfosField = AccessTools.Field(typeof(InspectUnitsManager), "m_UnitInfos");
        if (unitInfosField?.GetValue(player.InspectUnitsManager) is List<InspectUnitsManager.UnitInfo> unitInfos && comp != null)
        {
            cleanedInspect = unitInfos.RemoveAll(i => i?.Blueprint == npc);
        }

        int cleanedRetired = 0;
        var selectedField = AccessTools.Field(player.Dialog.GetType(), "SelectedAnswers");
        if (selectedField?.GetValue(player.Dialog) is List<BlueprintAnswer> selected && retiredDeclineTombstone != null)
        {
            cleanedRetired = selected.RemoveAll(a => a == retiredDeclineTombstone);
        }

        bool ringEquipped = false;
        if (comp != null && comp.Body.Ring1.MaybeItem == null)
        {
            var ring = ResourcesLibrary.TryGetBlueprint<BlueprintItemEquipmentRing>(MigrationRingGuid);
            if (ring == null) throw new InvalidOperationException("Missing vanilla RingOfProtection1 " + MigrationRingGuid);
            comp.Body.TryInsertItem(ring, comp.Body.Ring1);
            ringEquipped = comp.Body.Ring1.MaybeItem?.Blueprint == ring;
        }

        player.UnlockableFlags.SetFlagValue(stateFlag, CurrentStateVersion);
        mod.Logger.Log($"Migration applied: stateVersion {ver} -> {CurrentStateVersion}, hired={comp != null}, instance={comp?.UniqueId ?? "none"}, blueprintName={companionBp.name}, ringEquipped={ringEquipped}, cleanedInspect={cleanedInspect}, cleanedRetired={cleanedRetired}");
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
            if (game == null || game.IsLoadingSave || game.CurrentlyLoadedArea?.AssetGuid.ToString() != meetingArea ||
                LoadingProcess.Instance.IsLoadingInProcess || game.Player?.MainCharacter.Value == null) return;
            var area = game.LoadedAreaState;
            if (area?.MainState == null || area.Blueprint != game.CurrentlyLoadedArea || ReferenceEquals(area, handled)) return;
            handled = area;
            MigrateIfNeeded(game);
            if (AlreadyRecruited()) return;
            var existing = area.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u => u.OriginalBlueprint == npc);
            var hero = game.Player.MainCharacter.Value;
            var point = meetingArea == Area ? new Vector3(118.7f, 39.81f, 153.57f) : hero.Position + Vector3.right;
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
