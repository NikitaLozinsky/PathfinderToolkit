using System;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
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
        __result.PutString(Prefix+"Name", ru ? "Дозорный" : "Sentry");
        __result.PutString(Prefix+"Join", ru ? "Вступай в отряд" : "Join the party");
        __result.PutString(Prefix+"Decline", ru ? "Нет" : "No");
        __result.PutString(Prefix+"Greeting", ru ? "Привет. Я держу дозор у прохода." : "Hello. I guard this passage.");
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
        Set(row,"m_Selection",Ref<BlueprintFeatureSelectionReference>(selection));
        Set(row,"m_Features",choices.Select(Ref<BlueprintFeatureReference>).ToArray());
        return row;
    }

    static bool AlreadyRecruited() =>
        Game.Instance.Player.AllCharacters.Any(u=>u.OriginalBlueprint.AssetGuid.ToString()==Id_Companion);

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

    static BlueprintAnswer Answer(string name, string id, string key, params GameAction[] actions) =>
        new BlueprintAnswer {
            name=name, AssetGuid=BlueprintGuid.Parse(id), Text=new LocalizedString { Key=Prefix+key },
            NextCue=new CueSelection(), ShowCheck=new ShowCheck(), CharacterSelection=new CharacterSelection(),
            ShowConditions=new ConditionsChecker(), SelectConditions=new ConditionsChecker(),
            FakeChecks=Array.Empty<CheckData>(), OnSelect=new ActionList { Actions=actions }
        };

    static BlueprintUnit MakeUnit(bool companion)
    {
        var label = ScriptableObject.CreateInstance<SharedStringAsset>();
        label.String = new LocalizedString { Key = Prefix+"Name" };
        var unit = new BlueprintUnit {
            name=companion ? Name_Companion : Name_MeetingNpc, AssetGuid=BlueprintGuid.Parse(companion ? Id_Companion : Id_MeetingNpc), LocalizedName=label,
            Prefab=new UnitViewLink { AssetId="d7d34a2cbeb4c6841905e87c51d04847" },
            // BlueprintUnit.PreloadResources calls Preload even for unused effects.
            Visual=new UnitVisualParams {
                ArmorFx=new PrefabLink(), BloodPuddleFx=new PrefabLink(),
                DismemberFx=new PrefabLink(), RipLimbsApartFx=new PrefabLink()
            },
            Skills=new BlueprintUnit.UnitSkills(), FactionOverrides=new FactionOverrides(),
            Gender=Gender.Male, Strength=15, Dexterity=12, Constitution=14, Intelligence=8, Wisdom=13
        };
        Set(unit,"m_Faction",Ref<BlueprintFactionReference>(companion ? "72f240260881111468db610b6c37c099" : "d64258e86eeb1d8479f35a9b16f6590a"));
        Set(unit,"m_Brain",Ref<BlueprintBrainReference>(companion ? "cf986dd7ba9d4ec46ad8a3a0406d02ae" : "5abc8884c6f15204c8604cb01a2efbab"));
        Set(unit,"m_Race",Ref<BlueprintRaceReference>("0a5d473ead98b0646b94495af250fdc4"));
        Set(unit,"m_Portrait",Ref<BlueprintPortraitReference>("67fd62af4daf4ab587b5ec77e96e9b7e"));
        Set(unit,"m_AddFacts",Array.Empty<BlueprintUnitFactReference>());
        Set(unit,"m_AdditionalTemplates",Array.Empty<BlueprintUnitTemplateReference>());
        Set(unit,"m_StartingInventory",Array.Empty<BlueprintItemReference>());
        Set(unit.Body,"m_EmptyHandWeapon",Ref<BlueprintItemWeaponReference>("20375b5a0c9243d45966bd72c690ab74"));
        Set(unit.Body,"m_PrimaryHand",Ref<BlueprintItemEquipmentHandReference>("6fd0a849531617844b195f452661b2cd"));
        Set(unit.Body,"m_Armor",Ref<BlueprintItemArmorReference>("c65f6fc979d5556489b20e478189cbdd"));
        var levels = new AddClassLevels {
            name="$PFKitLevel", Levels=1, RaceStat=StatType.Strength, LevelsStat=StatType.Strength,
            Selections=new[] {
                Choice("247a4068296e8be42890143f451b4b45","d09b20029e9abfe4480b356c92095623","797f25d709f559546b29e7bcb181cc74"),
                Choice("41c8486641f7d6d4283ca9dae4147a9f","9972f33f977fc724c838e59641b2fca5")
            }
        };
        Set(levels,"m_CharacterClass",Ref<BlueprintCharacterClassReference>("48ac8db94d5de7645906c7d0ad3bcfbd"));
        if (companion) {
            unit.ComponentsArray = new BlueprintComponent[] { levels };
            return unit;
        }
        var click = new DialogOnClick { name="$PFKitTalk", Conditions=new ConditionsChecker(), NoDialogActions=new ActionList() };
        Set(click,"m_Dialog",Ref<BlueprintDialogReference>(Id_Dialog));
        unit.ComponentsArray = new BlueprintComponent[] { levels, click };
        return unit;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache), nameof(BlueprintsCache.Init))]
    static void Register()
    {
        if (stopped || npc != null) return;
        try {
            foreach (var id in new[]{Id_MeetingNpc,Id_Dialog,Id_Greeting,Id_Companion,Id_Join,Id_Decline})
                if (ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(id)) != null) throw new InvalidOperationException("Conflict "+id);
            var greeting = new BlueprintCue {
                name=Name_Greeting, AssetGuid=BlueprintGuid.Parse(Id_Greeting),
                Text=new LocalizedString { Key=Prefix+"Greeting" }, Speaker=new DialogSpeaker(),
                Conditions=new ConditionsChecker(), OnShow=new ActionList(), OnStop=new ActionList(), Continue=new CueSelection()
            };
            dialog = new BlueprintDialog { name=Name_Dialog, AssetGuid=BlueprintGuid.Parse(Id_Dialog), FirstCue=new CueSelection() };
            dialog.FirstCue.Cues.Add(Ref<BlueprintCueBaseReference>(Id_Greeting));
            var data = new Recruit.RecruitData { NPCUnit=new DialogFirstSpeaker() };
            Set(data,"m_CompanionBlueprint",Ref<BlueprintUnitReference>(Id_Companion));
            var join = Answer(Name_Join, Id_Join, "Join", new JoinParty {
                Recruited=new[]{data}, MatchPlayerXpExactly=true,
                OnRecruit=new ActionList(), OnRecruitImmediate=new ActionList()
            });
            var decline = Answer(Name_Decline, Id_Decline, "Decline");
            greeting.Answers.Add(Ref<BlueprintAnswerBaseReference>(Id_Join));
            greeting.Answers.Add(Ref<BlueprintAnswerBaseReference>(Id_Decline));
            var unit=MakeUnit(false);
            foreach (var bp in new BlueprintScriptableObject[]{MakeUnit(true),join,decline,greeting,dialog,unit}) {
                bp.OnEnable();
                ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(bp.AssetGuid,bp);
            }
            npc=unit;
            mod.Logger.Log("Registered meeting, companion, dialog and answers");
        } catch (Exception e) { Fail(e); }
    }

    static void Fail(Exception e)
    {
        stopped=true;
        mod.Logger.Error(e.ToString());
    }

    static void Update(UnityModManager.ModEntry entry, float dt)
    {
        if (stopped || npc == null) return;
        try {
            var game=Game.Instance;
            if (game == null || game.IsLoadingSave || game.CurrentlyLoadedArea?.AssetGuid.ToString()!=meetingArea ||
                LoadingProcess.Instance.IsLoadingInProcess || game.Player?.MainCharacter.Value==null) return;
            var area=game.LoadedAreaState;
            if (area?.MainState==null || area.Blueprint!=game.CurrentlyLoadedArea || ReferenceEquals(area,handled)) return;
            handled=area;
            if (AlreadyRecruited()) return;
            var existing=area.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u=>u.OriginalBlueprint==npc);
            var hero = game.Player.MainCharacter.Value;
            var point = meetingArea == Area ? new Vector3(118.7f,39.81f,153.57f) : hero.Position + Vector3.right;
            var actor=existing ?? game.EntityCreator.SpawnUnit(npc,point,Quaternion.identity,area.MainState);
            if (actor?.View==null) throw new InvalidOperationException("No meeting NPC view");
            if (openMeeting) {
                openMeeting = false;
                var click = npc.GetComponent<DialogOnClick>();
                if (game.DialogController.Dialog != null || !click.IsAvailable(hero, actor))
                    throw new InvalidOperationException("Meeting unavailable");
                click.Interact(hero, actor);
            }
            entry.Logger.Log($"{(existing==null ? "Spawned" : "Restored")} {actor.UniqueId} {actor.CharacterName} level={actor.Descriptor.Progression.CharacterLevel} greeting={dialog.FirstCue.Cues[0].Get().name}");
        } catch (Exception e) { Fail(e); }
    }
}
