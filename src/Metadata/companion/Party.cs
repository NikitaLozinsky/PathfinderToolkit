// Compiled into the author's own UMM assembly.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Localization;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json.Linq;
using UnityEngine;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace CompanionMod;

public static partial class Entry
{
    static readonly JObject Content = JObject.Parse(ContentJson);
    static JObject Identity => (JObject)Content["identity"];
    static JObject Story => (JObject)Content["story"];
    static string Id(string key) => (string)Content["ids"][key] ?? throw new ArgumentException(key);
    static BlueprintCompanionStory biography;
    static float nextCheck;
    static string lastStatus;
    static JObject currentPost;
    static UnitEntityData meetingActor;
    static partial void CustomRoster(UnitEntityData actor);
    static UnitEntityData Companion() => Game.Instance.Player.AllCrossSceneUnits.SingleOrDefault(u =>
        !u.DestroyMark && u.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion);
    static CompanionState? State(UnitEntityData u) => u?.Get<UnitPartCompanion>()?.State;

    static partial void ContentStrings(LocalizationPack pack, bool ru)
    {
        var lang = ru ? "ru" : "en";
        pack.PutString(Prefix + "Title", (string)(Identity["description"] ?? Identity["name"])[lang]);
        pack.PutString(Prefix + "Biography", (string)(Identity["biography"] ?? Identity["name"])[lang]);
        pack.PutString(StoryText("Talk").Key, (ru ? "Поговорить · " : "Talk · ") + (string)Identity["name"][lang]);
        pack.PutString(StoryText("TalkDescription").Key, ru ? "Командир подойдёт к спутнику и начнёт личный разговор."
            : "The Commander approaches this companion for a private conversation.");
        pack.PutString(StoryText("TalkUnavailable").Key, ru ? "Дождитесь, пока командир свободен вне боя."
            : "Wait until the Commander is free outside combat.");
        StoryStrings(pack, lang);
    }

    static partial void StoryStrings(LocalizationPack pack, string lang);
    static partial void StoryIds(List<string> ids);
    static partial void StoryBlueprints(List<BlueprintScriptableObject> blueprints);
    static partial void StoryTick(Game game, UnitEntityData unit, bool entered);
    static partial void PostAllowed(JObject post, ref bool allowed);

    static partial void ContentIds(List<string> ids)
    {
        ids.Add(Id_Biography);
        ids.Add(Id("TalkAbility"));
        if ((bool)Content["portraits"]) ids.Add(Id_CustomPortrait);
        StoryIds(ids);
    }

    // The stock custom portrait manager otherwise always searches the user's Portraits folder.
    [HarmonyPrefix, HarmonyPatch(typeof(CustomPortraitsManager), nameof(CustomPortraitsManager.GetPortraitFolderPath))]
    static bool PortraitFolder(string id, ref string __result)
    {
        if (id != Id_CustomPortrait || !(bool)Content["portraits"] || stopped) return true;
        __result = Path.Combine(mod.Path, "Portraits");
        return false;
    }

    static partial void ContentBlueprints(List<BlueprintScriptableObject> blueprints)
    {
        var companion = blueprints.OfType<BlueprintUnit>().Single(bp => bp.AssetGuid.ToString() == Id_Companion);
        biography = new BlueprintCompanionStory {
            name = Name_Biography, AssetGuid = BlueprintGuid.Parse(Id_Biography), Gender = companion.Gender,
            Title = new LocalizedString { Key = Prefix + "Title" },
            Description = new LocalizedString { Key = Prefix + "Biography" }
        };
        Set(biography, "m_Companion", Ref<BlueprintUnitReference>(Id_Companion));
        blueprints.Add(biography);
        blueprints.Add(CreateTalk());
        if ((bool)Content["portraits"])
        {
            var portrait = new BlueprintPortrait { name = Name_CustomPortrait,
                AssetGuid = BlueprintGuid.Parse(Id_CustomPortrait), Data = new PortraitData(Id_CustomPortrait) };
            blueprints.Insert(0, portrait);
            foreach (var u in blueprints.OfType<BlueprintUnit>())
                Set(u, "m_Portrait", Ref<BlueprintPortraitReference>(Id_CustomPortrait));
        }
        foreach (var option in ((JObject)Story["roster"] ?? new JObject()).Properties())
        {
            var answer = blueprints.OfType<BlueprintAnswer>().Single(a => a.AssetGuid.ToString() == Id(option.Name));
            var command = (string)option.Value;
            answer.ShowConditions = new ConditionsChecker { Conditions = new Condition[] {
                new RosterChoice { name = "$RosterShow" + option.Name, Command = command, Original = answer.ShowConditions }
            }};
            answer.OnSelect.Actions = answer.OnSelect.Actions.Append(
                new ChangeRoster { name = "$RosterDo" + option.Name, Command = command }).ToArray();
        }
        StoryBlueprints(blueprints);
    }

    static partial void AfterJoin()
    {
        var unit = Companion();
        if (unit == null) throw new InvalidOperationException("Companion missing after Recruit");
        biography.Unlock();
        mod.Logger.Log($"Recruited {unit.UniqueId} {State(unit)}");
        lastStatus = null;
    }

    static bool Can(string command, UnitEntityData u)
    {
        var game = Game.Instance;
        if (u == null || game.Player.IsInCombat || game.DialogController.FirstSpeaker != u) return false;
        var state = State(u);
        return command switch {
            "reserve" => state == CompanionState.InParty && FindPost(game, "camp") != null,
            "return" => state == CompanionState.Remote && game.Player.PartyCharacters.Count < 6,
            "leave" => state == CompanionState.Remote || state == CompanionState.InParty,
            _ => false
        };
    }

    sealed class RosterChoice : Condition
    {
        internal string Command;
        internal ConditionsChecker Original;
        protected override string GetConditionCaption() => Command;
        protected override bool CheckCondition() => Can(Command, Companion()) && Original.Check();
    }

    sealed class ChangeRoster : GameAction
    {
        internal string Command;
        public override string GetCaption() => Command;
        public override void RunAction()
        {
            var player = Game.Instance.Player;
            var unit = Companion();
            if (!Can(Command, unit)) { mod.Logger.Error("Unavailable roster action " + Command); return; }
            switch (Command)
            {
                case "reserve": player.RemoveCompanion(unit, stayInGame: true); break;
                case "return": player.AddCompanion(unit); unit.IsInGame = true; break;
                case "leave":
                    new Unrecruit { CompanionBlueprint = unit.OriginalBlueprint, OnUnrecruit = new ActionList() }.RunAction();
                    unit.IsInGame = false;
                    break;
            }
            lastStatus = null;
            mod.Logger.Log($"Roster {Command} {unit.UniqueId} {State(unit)}");
        }
    }

    static JObject FindPost(Game game, string purpose)
    {
        var area = game.CurrentlyLoadedArea.AssetGuid.ToString();
        foreach (JObject post in Content["posts"])
        {
            if ((string)post["areaGuid"] != area || ((string)post["role"] != "both" && (string)post["role"] != purpose))
                continue;
            bool allowed = true;
            PostAllowed(post, ref allowed);
            if (allowed) return post;
        }
        return null;
    }

    static partial void AllowMeeting(ref bool available) => available = FindPost(Game.Instance, "meeting") != null;

    static partial void AllowTalk(UnitEntityData target, ref bool available)
    {
        var state = State(target);
        available = !Game.Instance.Player.IsInCombat && (state == CompanionState.InParty ||
            state == CompanionState.Remote && FindPost(Game.Instance, "camp") != null);
    }

    static void Place(UnitEntityData unit, JObject post)
    {
        var xyz = post["position"];
        unit.Position = new Vector3((float)xyz[0], (float)xyz[1], (float)xyz[2]);
        unit.Orientation = (float?)post["yaw"] ?? 0;
        if (!unit.View) unit.AttachToViewOnLoad(null);
        unit.IsInGame = true;
        if (!unit.View) throw new InvalidOperationException("Missing unit view " + unit.UniqueId);
    }

    static partial void ContentUpdate(Game game, ref bool custom)
    {
        custom = true;
        var area = game.LoadedAreaState;
        bool entered = !ReferenceEquals(area, handled);
        SampleRoad(game, entered);
        if (!entered && roadHits.Count == 0 && Time.realtimeSinceStartup < nextCheck) return;
        nextCheck = Time.realtimeSinceStartup + 0.4f;
        if (mapPins?.Length > 0) RefreshMapPins(game);
        if (Ambush != null && UpdateAmbush(game, entered)) return;
        if (journey != null) { TryJourney(); return; }
        if (game.DialogController?.Dialog != null || game.Player.IsInCombat)
        {
            if (Content["assets"] != null) UpdateLook(Companion() ?? meetingActor);
            if (sceneMove != null || game.Player.IsInCombat && conversation != null) ClearConversation();
            return;
        }
        var unit = Companion();
        var state = State(unit);
        var post = FindPost(game, unit == null ? "meeting" : "camp");
        bool parked = state == CompanionState.Remote || state == CompanionState.InParty && game.Player.CapitalPartyMode;
        var status = unit == null ? (post == null ? "absent" : "meeting") : state + (parked ? ".camp" : "");
        if (entered || status != lastStatus || post != currentPost ||
            (parked && post != null && !unit.IsInGame))
        {
            handled = area;
            lastStatus = status;
            currentPost = post;
            var actor = area.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u => !u.DestroyMark && u.OriginalBlueprint == npc);
            if (actor != null && (unit != null || post == null)) actor.IsInGame = false;
            if (unit == null && post != null)
            {
                var xyz = post["position"];
                actor ??= game.EntityCreator.SpawnUnit(npc, new Vector3((float)xyz[0], (float)xyz[1], (float)xyz[2]),
                    Quaternion.identity, area.MainState);
                Place(actor, post);
            }
            meetingActor = unit == null && post != null ? actor : null;
            if (parked)
            {
                if (post == null) unit.IsInGame = false;
                else Place(unit, post);
            }
            if (unit != null && state != CompanionState.ExCompanion && !game.Player.CompanionStories.IsUnlocked(biography))
                biography.Unlock();
            if (state == CompanionState.InParty) EnsureTalk(unit);
            CustomRoster(unit);
            mod.Logger.Log($"Area {area.Blueprint.AssetGuid} {status} id={(unit ?? actor)?.UniqueId} post={post != null}");
        }
        UpdateLook(unit ?? meetingActor);
        if (roomArea && game.CurrentlyLoadedArea == roomArea)
        {
            if (entered) PopulateRoom(game);
            RefreshRoom();
        }
        UpdateObjects(game, entered);
        // Keep crossings until the first free map tick if another dialog claimed this frame.
        if (roadHits.Count != 0 && (game.CurrentMode != Kingmaker.GameModes.GameModeType.GlobalMap ||
            game.Player.Dialog.Scheduled != null || game.GlobalMapController.SelectedArmy != null ||
            game.IsFullScreenUI || Kingmaker.Globalmap.View.GlobalMapView.Instance.State.Player.CurrentEncounterData != null)) return;
        if (ShowRoadDialog(game)) return;
        StoryTick(game, unit, entered);
        roadHits.Clear();
    }
}
