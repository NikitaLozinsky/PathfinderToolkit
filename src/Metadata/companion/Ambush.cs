using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Area;
using Kingmaker.Designers;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.View;
using Kingmaker.PubSubSystem;
using Kingmaker.RandomEncounters;
using Kingmaker.RandomEncounters.Settings;
using Kingmaker.View;
using Newtonsoft.Json.Linq;
using Pathfinding;
using UnityEngine;

namespace CompanionMod;

public static partial class Entry
{
    static JToken Ambush => Story["ambush"];
    static BlueprintRandomEncounter encounter;
    static BlueprintUnlockableFlag Battle => Lookup<BlueprintUnlockableFlag>("RoadBattle");
    static BlueprintUnit Bandit => Lookup<BlueprintUnit>((string)Ambush["enemy"]);
    static string order;
    static object orderArea, preparedArea;
    const int StartedFight = 1, WitnessDead = 2, BanditDead = 4;

    static bool Battlefield(Game game) => encounter != null &&
        game?.LoadedAreaState?.Encounter?.Blueprint?.AssetGuid == encounter.AssetGuid &&
        game.CurrentlyLoadedArea == encounter.AreaEntrance.Area;

    static bool Settled() => Marker((string)Ambush["saved"]).IsUnlocked || Marker((string)Ambush["lost"]).IsUnlocked;

    static void BuildAmbush(List<BlueprintScriptableObject> blueprints)
    {
        encounter = new BlueprintRandomEncounter {
            name = InternalName("RoadEncounter"), AssetGuid = BlueprintGuid.Parse(Id("RoadEncounter")),
            ExcludeFromREList = true, Type = EncounterType.Custom, AvoidType = EncounterAvoidType.Disabled,
            DisableAutoSave = true, Name = StoryText("RoadEncounter.title"), Description = StoryText("RoadEncounter.description"),
            Conditions = new ConditionsChecker { Conditions = Array.Empty<Condition>() }, OnEnter = new ActionList()
        };
        Set(encounter, "m_AreaEntrance", Ref<BlueprintAreaEnterPointReference>((string)Ambush["entry"]));
        blueprints.Add(encounter);
        blueprints.Add(StoryNpc("RoadWitness", Ambush["witness"]));
        foreach (var choice in new[] { "intervene", "cover", "rush" })
        {
            var answer = blueprints.OfType<BlueprintAnswer>().Single(b => b.AssetGuid.ToString() == Id((string)Ambush[choice]));
            answer.OnSelect.Actions = answer.OnSelect.Actions.Append(new ChooseAmbush {
                name = "$Road" + choice, Choice = choice }).ToArray();
        }
        EventBus.Subscribe(new AmbushDeaths());
    }

    sealed class AmbushDeaths : IUnitFinallyDeadHandler
    {
        public void HandleUnitBecameFinallyDead(UnitEntityData unit)
        {
            if (stopped || !Battlefield(Game.Instance) || !Battle.IsUnlocked || Settled()) return;
            if (unit.OriginalBlueprint == Bandit) Battle.Value |= BanditDead;
            if (unit.OriginalBlueprint == Lookup<BlueprintUnit>("RoadWitness")) Battle.Value |= WitnessDead;
        }
    }

    sealed class ChooseAmbush : GameAction
    {
        public string Choice;
        public override string GetCaption() => Choice;
        public override void RunAction()
        {
            var game = Game.Instance;
            if (order != null || Settled()) return;
            var dialog = game.DialogController;
            bool valid = Choice == "intervene" ?
                game.CurrentlyLoadedArea.IsGlobalMap && roadDialog != null && dialog.Dialog == roadDialog &&
                roadDialog == Lookup<BlueprintDialog>((string)Story["events"][(string)Ambush["zone"]]["roadDialog"]) :
                Battlefield(game) && dialog.FirstSpeaker?.OriginalBlueprint == Lookup<BlueprintUnit>("RoadWitness") &&
                (Battle.Value & StartedFight) == 0;
            if (!valid) { Report("ambush", "blocked", "wrong speaker or location"); return; }
            // GlobalMapView.HandleDialogFinished clears the current encounter. Wait until it has run.
            orderArea = game.LoadedAreaState;
            order = Choice;
        }
    }

    static UnitEntityData FindLocal(Game game, BlueprintUnit blueprint) =>
        game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>()
            .SingleOrDefault(u => !u.DestroyMark && u.OriginalBlueprint == blueprint);

    static Vector3 OpenSpot(Game game, Vector3 centre, float distance)
    {
        var home = ObstacleAnalyzer.GetNearestNode(game.Player.MainCharacter.Value.Position);
        for (int i = 0; i < 16; i++)
        {
            var pos = centre + Quaternion.Euler(0, i * 45, 0) * Vector3.forward * (i < 8 ? distance : distance / 2);
            var node = ObstacleAnalyzer.GetNearestNode(pos);
            if (home.node != null && node.node != null && Vector3.Distance(pos, node.position) < 2f &&
                Vector3.Distance(node.position, centre) >= 1.5f && PathUtilities.IsPathPossible(home.node, node.node) &&
                game.Player.Party.All(u => Vector3.Distance(u.Position, node.position) > 1.2f)) return node.position;
        }
        throw new InvalidOperationException("No reachable encounter spawn position");
    }

    static void StartRoadEncounter(Game game)
    {
        var map = GlobalMapView.Instance;
        var point = encounter.AreaEntrance;
        if (!map || game.CurrentMode != GameModeType.GlobalMap || map.PartyInTravel ||
            game.GlobalMapController.SelectedArmy != null || map.State.Player.CurrentEncounterData != null ||
            !Available((string)Ambush["zone"]) || !point?.Area || point.Area.IsGlobalMap ||
            point.Area.GetComponent<CombatRandomEncounterAreaSettings>() == null || !Bandit)
        {
            Report("ambush", "blocked", "encounter unavailable, retry on a new crossing");
            return;
        }
        var data = new CombatRandomEncounterData(encounter, map.PlayerPawn.Position) {
            AvoidanceCheckResult = RandomEncounterAvoidanceCheckResult.Fail
        };
        try
        {
            map.State.Player.StartEncounter(data);
            Report("ambush", "started", point.Area.name);
        }
        catch
        {
            if (ReferenceEquals(map.State.Player.CurrentEncounterData, data)) map.State.Player.ClearCurrentEncounter();
            throw;
        }
    }

    static bool UpdateAmbush(Game game, bool entered)
    {
        if (entered)
        {
            preparedArea = null;
            if (game.CurrentlyLoadedArea == encounter.AreaEntrance?.Area)
                Report("ambush", "arrival", $"{game.CurrentMode} encounter={game.LoadedAreaState.Encounter?.Blueprint?.AssetGuid}");
        }
        if (order != null && !ReferenceEquals(orderArea, game.LoadedAreaState))
        {
            order = null;
            orderArea = null;
        }
        if (order == null && (!Battlefield(game) || Settled())) return false;
        if (game.DialogController.Dialog != null || game.Player.Dialog.Scheduled != null || game.Player.IsInCombat ||
            game.CurrentMode != GameModeType.Default && game.CurrentMode != GameModeType.GlobalMap) return false;
        var choice = order;
        order = null;
        orderArea = null;
        try
        {
            if (choice == "intervene")
            {
                StartRoadEncounter(game);
                return true;
            }
            if (!Battlefield(game) || Settled()) return false;
            if (choice == null && !Battle.IsUnlocked && ReferenceEquals(preparedArea, game.LoadedAreaState)) return false;
            var blueprint = Lookup<BlueprintUnit>("RoadWitness");
            var witness = FindLocal(game, blueprint);
            var hero = game.Player.MainCharacter.Value;
            if ((Battle.Value & StartedFight) == 0)
            {
                // The first tick of this area may still be in the loading or cutscene mode.
                if (witness == null && !ReferenceEquals(preparedArea, game.LoadedAreaState))
                {
                    witness = game.EntityCreator.SpawnUnit(blueprint, OpenSpot(game, hero.Position, 5f),
                        Quaternion.identity, game.LoadedAreaState.MainState);
                    if (witness == null) throw new InvalidOperationException("No witness");
                    game.EntityCreator.Tick();
                    Report("ambush", "waiting", witness.UniqueId);
                }
                preparedArea = game.LoadedAreaState;
                if (choice == null || witness == null) return false;
                if (FindLocal(game, Bandit) != null) throw new InvalidOperationException("Enemy already present in encounter");
                // CutsceneNeutrals are protected by GameHelper.IsAttackingGreenNPC. Only the exposed witness can be hit.
                var exposed = choice == "rush" ? Lookup<BlueprintFaction>("6e3318c9f3f1b044c8e72823ba2f9000") : null;
                var raider = game.EntityCreator.SpawnUnit(Bandit, OpenSpot(game, witness.Position, 4f),
                    Quaternion.identity, game.LoadedAreaState.MainState);
                if (raider == null) throw new InvalidOperationException("No enemy");
                game.EntityCreator.Tick();
                Battle.Unlock();
                Battle.Value = StartedFight;
                Report("ambush", "attack", $"{choice} {raider.UniqueId} -> {witness.UniqueId}");
                if (exposed != null)
                {
                    witness.Descriptor.SwitchFactions(exposed);
                    var before = witness.HPLeft;
                    GameHelper.DealDirectDamage(raider, witness, (int)Ambush["openingDamage"]);
                    Report("ambush", "opening", $"{before} -> {witness.HPLeft}");
                }
                GameHelper.BeginAttack(raider, hero);
                return true;
            }
            var enemy = FindLocal(game, Bandit);
            if (enemy?.Descriptor.State.IsDead == true) Battle.Value |= BanditDead;
            if (witness?.Descriptor.State.IsDead == true) Battle.Value |= WitnessDead;
            if ((Battle.Value & BanditDead) == 0 || enemy?.IsInCombat == true ||
                witness == null && (Battle.Value & WitnessDead) == 0) return false;
            var outcome = (string)Ambush[(Battle.Value & WitnessDead) == 0 ? "saved" : "lost"];
            if (Fire(outcome)) Report("ambush", "resolved", outcome);
        }
        catch (Exception e) { Report("ambush", "failed", e.ToString()); }
        return false;
    }
}
