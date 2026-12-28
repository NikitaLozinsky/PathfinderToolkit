using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Area;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.Localization;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json;
using UnityEngine;
using static PathfinderToolkit.Generated.BlueprintIds;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    static readonly Vector3 Post = new Vector3(118.7f, 39.81f, 153.57f);

    static IEnumerable<BlueprintScriptableObject> CampBlueprints()
    {
        yield return new BlueprintCue {
            name = Name_CampCue, AssetGuid = BlueprintGuid.Parse(Id_CampCue),
            Text = new LocalizedString { Key = Prefix + "CampCue" }, Speaker = new DialogSpeaker(),
            Conditions = new ConditionsChecker(), OnShow = new ActionList(), OnStop = new ActionList(),
            Answers = SealAnswers.Take(SealAnswers.Length - 1).Concat(BondIds.Values).Append(Id_SealLater).Select(Ref<BlueprintAnswerBaseReference>).ToList(), Continue = new CueSelection()
        };
        yield return new BlueprintDialog {
            name = Name_CampDialog, AssetGuid = BlueprintGuid.Parse(Id_CampDialog),
            FirstCue = new CueSelection { Strategy = Strategy.First, Cues = new List<BlueprintCueBaseReference> { Ref<BlueprintCueBaseReference>(Id_CampCue) } },
            Conditions = new ConditionsChecker(), StartActions = new ActionList(), FinishActions = new ActionList(),
            ReplaceActions = new ActionList(), TurnPlayer = true, TurnFirstSpeaker = true
        };
    }

    sealed class CampTalk : DialogOnClick
    {
        public override bool IsAvailable(UnitEntityData user, UnitEntityData target) =>
            target.IsInGame && target.Get<UnitPartCompanion>()?.State == CompanionState.Remote &&
            Game.Instance.CurrentlyLoadedArea?.AssetGuid.ToString() == Area && base.IsAvailable(user, target);
    }

    static UnitEntityData Sentry() => Game.Instance.Player.AllCrossSceneUnits.Single(u =>
        u.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion);

    static void Place(UnitEntityData unit, Vector3 point)
    {
        unit.Position = point;
        if (!unit.View) unit.AttachToViewOnLoad(null);
        unit.IsInGame = true;
        if (!unit.View) throw new InvalidOperationException("missing_view");
    }

    static void AtPost(UnitEntityData unit) => Place(unit, Post);

    // Called by Bridge only in a dedicated isolated lifecycle session.
    public static string RosterStep(string command)
    {
        var game = Game.Instance;
        var player = game.Player;
        var area = game.CurrentlyLoadedArea.AssetGuid.ToString();
        if (stopped || npc == null || !Environment.GetCommandLineArgs().Contains("-pfroster") ||
            game.IsLoadingSave || game.LoadedAreaState.Blueprint != game.CurrentlyLoadedArea)
            throw new InvalidOperationException("roster_not_ready");
        if (command.StartsWith("decor_", StringComparison.Ordinal) && !player.IsInCombat && game.DialogController.Dialog == null)
            return EditBeacon(command.Substring(6));
        if (command == "room_travel_read" ||
            (command.StartsWith("room_", StringComparison.Ordinal) && !player.IsInCombat && game.DialogController.Dialog == null))
            return RoomStep(command.Substring(5));
        if (command.StartsWith("final_", StringComparison.Ordinal) && player.Chapter == 6 && !player.IsInCombat)
            return FinalStep(command.Substring(6));
        var u = Sentry();
        var part = u.Get<UnitPartCompanion>();
        var hero = player.MainCharacter.Value;
        var click = u.OriginalBlueprint.GetComponent<DialogOnClick>();
        var dc = game.DialogController;
        var before = part.State;
        void Check()
        {
            if (u.DestroyMark || u.IsPet || u == hero ||
                player.PartyCharacters.Count(x => x.Value == u) != (part.State == CompanionState.InParty ? 1 : 0) ||
                player.RemoteCompanions.Contains(u) != (part.State == CompanionState.Remote) ||
                game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>().Any(x => !x.DestroyMark && x.OriginalBlueprint == npc))
                throw new InvalidOperationException("roster_conflict");
        }
        Check();
        if (command.StartsWith("book_", StringComparison.Ordinal) && area == Area && !player.IsInCombat)
            return BookStep(command.Substring(5), u);
        if (command.StartsWith("seal_", StringComparison.Ordinal) && before == CompanionState.Remote &&
            area == Area && !player.IsInCombat) return SealStep(command.Substring(5), u, click);
        if (command != "inspect" && (player.IsInCombat || (dc.Dialog != null && command != "close")))
            throw new InvalidOperationException("busy");
        string outcome = "ok";
        switch (command)
        {
            case "inspect": break;
            case "reserve" when before == CompanionState.InParty && area == Area:
                player.RemoveCompanion(u, stayInGame: true);
                AtPost(u);
                break;
            case "return":
                if (before != CompanionState.Remote) outcome = "blocked_" + before;
                else if (player.PartyCharacters.Count >= 6) outcome = "full";
                else
                {
                    player.AddCompanion(u);
                    Place(u, hero.Position + Vector3.right);
                }
                break;
            case "detach" when before == CompanionState.InParty:
                player.DetachPartyMember(u);
                break;
            case "attach" when before == CompanionState.InPartyDetached && player.PartyCharacters.Count < 6:
                player.AttachPartyMember(u);
                break;
            case "talk" when click.IsAvailable(hero, u):
                click.Interact(hero, u);
                break;
            case "close" when dc.Dialog == click.Dialog && dc.FirstSpeaker == u:
                dc.StopDialog();
                break;
            case "leave" when before == CompanionState.InParty || before == CompanionState.Remote:
                new Unrecruit { CompanionBlueprint = u.OriginalBlueprint, OnUnrecruit = new ActionList() }.RunAction();
                break;
            case "travel" when before == CompanionState.Remote && area == Area:
                // Caves_To_Neathholm_Transition.m_exitPositon. The similarly named preset entry is absent from the scene.
                var point = ResourcesLibrary.TryGetBlueprint<BlueprintAreaEnterPoint>(BlueprintGuid.Parse("ecc903da7e2d71b4e96a31a4f155d20d"));
                if (point?.Area?.AssetGuid.ToString() != "61fcf2a352daa394ebae399b1348ba62") throw new InvalidOperationException("entry_missing");
                u.IsInGame = false;
                game.LoadArea(point, AutoSaveMode.None);
                break;
            default: throw new InvalidOperationException("invalid_transition");
        }
        if (command != "travel") Check();
        var p = u.Position;
        return JsonConvert.SerializeObject(new {
            command, outcome, area, instance = u.UniqueId, from = before.ToString(), state = part.State.ToString(),
            active = player.Party.Contains(u), reserve = player.RemoteCompanions.Contains(u),
            inGame = u.IsInGame, view = u.View != null, x = p.x, y = p.y, z = p.z,
            available = u.View != null && click.IsAvailable(hero, u), cue = dc.CurrentCue?.AssetGuid.ToString(),
            canRecruit = !AlreadyRecruited()
        });
    }
}
