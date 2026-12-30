using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.State;
using Kingmaker.Globalmap.View;
using Kingmaker.PubSubSystem;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace CompanionMod;

public static partial class Entry
{
    static readonly HashSet<string> roadHits = new();
    static JProperty[] zones;
    static readonly RoadSampler road = new();

    static BlueprintDialog roadDialog;
    static UnitEntityData roadActor;

    static void EndMeeting()
    {
        if (roadActor != null && !roadActor.DestroyMark) roadActor.MarkForDestroy();
        roadActor = null;
        roadDialog = null;
    }
    static partial void AllowRoadRecruit(ref bool value)
    {
        var game = Game.Instance;
        value = roadDialog != null && game.DialogController.Dialog == roadDialog &&
            game.CurrentlyLoadedArea.IsGlobalMap && roadActor?.View != null &&
            game.DialogController.FirstSpeaker == roadActor && roadActor.OriginalBlueprint == npc &&
            game.GlobalMapController.SelectedArmy == null && !game.Player.IsInCombat;
    }

    static bool ShowRoadDialog(Game game)
    {
        if (roadDialog != null && game.Player.Dialog.Scheduled == null) EndMeeting();
        if (roadHits.Count == 0) return false;
        foreach (var row in zones)
        {
            var key = (string)row.Value["roadDialog"];
            if (key == null || !roadHits.Remove(row.Name) || !Available(row.Name)) continue;
            var dialog = Lookup<BlueprintDialog>(key);
            var speaker = Companion();
            if (speaker != null && !CanSpeak(game, speaker)) continue;
            game.GlobalMapController.PauseTravels();
            roadDialog = dialog;
            if (speaker == null)
            {
                // Despite the nullable argument, EntityCreationController.ChangeUnitBlueprint needs a live view.
                // Keep the view with the off-map party, away from the strategic pawn and road labels.
                var position = game.Player.MainCharacter.Value.Position;
                roadActor = speaker = game.EntityCreator.SpawnUnit(npc, position, Quaternion.identity, game.LoadedAreaState.MainState);
                if (speaker?.View == null)
                {
                    EndMeeting();
                    Report(row.Name, "blocked", "road speaker unavailable");
                    return false;
                }
            }
            try { game.DialogController.StartDialogWithUnit(dialog, speaker, game.Player.MainCharacter.Value); }
            catch { EndMeeting(); throw; }
            Report(row.Name, "requested", key);
            return true;
        }
        return false;
    }

    static void InstallRoad()
    {
        zones = reactions.Where(r => (string)r.Value["trigger"]["kind"] == "zone").ToArray();
        if (zones.Length > 0) EventBus.Subscribe(road);
        mapPins = zones.Where(z => z.Value["marker"] != null).Select(z => new MapPin(z)).ToArray();
        if (mapPins.Length > 0) mod.OnFixedGUI += _ => DrawMapPins();
    }

    // A fast party can enter and leave a small circle between successive Unity updates.
    static bool EnteredZone(Vector2 start, Vector2 end, Vector2 centre, float radius)
    {
        var offset = centre - start;
        var step = end - start;
        float r2 = radius * radius;
        if (offset.sqrMagnitude <= r2 || step.sqrMagnitude < 1e-12f) return false;
        float t = Mathf.Clamp01(Vector2.Dot(offset, step) / step.sqrMagnitude);
        return (offset - t * step).sqrMagnitude <= r2;
    }

    sealed class RoadSampler : IGlobalMapPlayerTravelHandler, IGlobalMapPartyTeleportationHandler
    {
        public GlobalMapTravelData Trip;
        public Vector2 Last;
        public float Distance;

        public void HandleGlobalMapPlayerTravelStarted(IGlobalMapTraveler traveler, bool fromClick)
        {
            var map = GlobalMapView.Instance;
            if (map && map.PlayerPawn && ReferenceEquals(map.State.Player, traveler))
                Sample(map, traveler.TravelData);
        }

        public void HandleGlobalMapPlayerTravelStopped(IGlobalMapTraveler traveler) { }
        public void HandleGlobalMapPartyTeleportation(IGlobalMapTraveler traveler)
        {
            Trip = null;
            roadHits.Clear();
        }

        public void Sample(GlobalMapView map, GlobalMapTravelData trip)
        {
            Trip = trip;
            Distance = trip?.WalkedDistance ?? 0;
            var p = map.PlayerPawn.Position;
            Last = new Vector2(p.x, p.z);
        }
    }

    static void SampleRoad(Game game, bool entered)
    {
        if (zones == null || zones.Length == 0) return;
        var map = GlobalMapView.Instance;
        if (entered || !map || !map.PlayerPawn || !game.CurrentlyLoadedArea.IsGlobalMap)
        {
            roadHits.Clear();
            roadActor = null;
            roadDialog = null;
            road.Trip = null;
            return;
        }
        if (game.GlobalMapController.SelectedArmy != null)
        {
            road.Trip = null;
            return;
        }
        var trip = map.State.Player.TravelData;
        var previous = road.Trip;
        if (previous == null && (trip == null || game.CurrentMode != GameModeType.GlobalMap)) return;
        var start = road.Last;
        float before = road.Distance;
        road.Sample(map, trip);
        // At the last movement step WotR clears TravelData before updating the pawn.
        if (previous == null || trip != null && !ReferenceEquals(previous, trip)) return;
        var end = road.Last;
        float delta = previous.WalkedDistance - before;
        if (delta <= 0 || (end - start).magnitude > delta + 0.25f) return;
        string guid = map.Blueprint.AssetGuid.ToString();
        foreach (var row in zones)
        {
            var trigger = row.Value["trigger"];
            if (!string.Equals((string)trigger["map"], guid, StringComparison.OrdinalIgnoreCase)) continue;
            var xz = trigger["xz"];
            var centre = new Vector2((float)xz[0], (float)xz[1]);
            if (!EnteredZone(start, end, centre, (float)trigger["radius"])) continue;
            mod.Logger.Log($"PFZone {row.Name} map={guid} from={start.ToString("F3")} to={end.ToString("F3")} frame={Time.frameCount}");
            roadHits.Add(row.Name);
        }
    }
}
