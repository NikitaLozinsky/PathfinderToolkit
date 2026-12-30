using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.View;
using Kingmaker.Items;
using Kingmaker.PubSubSystem;
using Kingmaker.UI.Overtip;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Parts;
using Kingmaker.View.MapObjects;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace CompanionMod;

public static partial class Entry
{
    static JProperty[] reactions;
    static readonly HashSet<string> activeTriggers = new();
    static readonly HashSet<string> signals = new();
    static readonly Queue<JProperty> pending = new();
    static JProperty conversation;
    static int lineIndex;
    static IBarkHandle speaking;
    static object lastTrip;
    static bool arrival;

    sealed class StorySignals : IItemsCollectionHandler, IDialogFinishHandler, IDialogStartHandler, IInteractionHandler
    {
        string startedDialog;
        object startedArea;

        public void OnBeforeInteract(UnitEntityData unit, InteractionPart interaction) { }
        public void OnInteractionRestricted(UnitEntityData unit, InteractionPart interaction) { }
        public void OnInteract(UnitEntityData unit, InteractionPart interaction)
        {
            if (!(interaction is InteractionButtonPart) || !ReferenceEquals(handled, Game.Instance.LoadedAreaState)) return;
            foreach (var row in placements)
                if (row.Value["state"] != null && placed.TryGetValue(row.Name, out var obj) && obj?.View &&
                    ReferenceEquals(obj.Get<InteractionButtonPart>(), interaction))
                    SetButton(obj, row.Value, true);
        }

        public void HandleItemsAdded(ItemsCollection collection, ItemEntity item, int count)
        {
            if (collection == Game.Instance.Player?.Inventory && count > 0)
                Notify("acquire", "item", item.Blueprint.AssetGuid.ToString());
        }
        public void HandleItemsRemoved(ItemsCollection collection, ItemEntity item, int count) { }
        public void HandleDialogFinished(BlueprintDialog dialog, bool success)
        {
            // StopDialog clears Dialog immediately. The queued StopMode emits the finish event on the next tick.
            string id = dialog?.AssetGuid.ToString() ?? startedDialog;
            if (roadDialog != null && roadDialog.AssetGuid.ToString() == id) EndMeeting();
            if (!success && id != startedDialog) return;
            bool sameArea = ReferenceEquals(startedArea, Game.Instance.LoadedAreaState);
            startedArea = null;
            startedDialog = null;
            if (success && sameArea && id != null) Notify("dialogEnd", "dialog", id);
        }
        public void HandleDialogStarted(BlueprintDialog dialog)
        {
            startedDialog = dialog?.AssetGuid.ToString();
            startedArea = Game.Instance.LoadedAreaState;
            if (scheduled == null) return;
            var key = conversation.Name;
            var expected = scheduled;
            ClearConversation();
            if (dialog == expected && ReferenceEquals(handled, Game.Instance.LoadedAreaState)) Fire(key);
            else Report(key, "interrupted", "another dialogue started");
        }
        static void Notify(string kind, string field, string guid)
        {
            var game = Game.Instance;
            if (game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess ||
                !ReferenceEquals(game.LoadedAreaState, handled)) return;
            foreach (var row in reactions)
            {
                var spec = row.Value["trigger"];
                if ((string)spec["kind"] == kind && GuidOf((string)spec[field]) == guid) signals.Add(row.Name);
            }
        }
    }

    static readonly StorySignals listener = new();
    static void InstallReactions()
    {
        reactions = Entries(Story["events"]).Where(e => e.Value["trigger"] != null).ToArray();
        InstallRoad();
        if (Entries(Story["objects"]).Any(o => o.Value["state"] != null) ||
            reactions.Any(e => e.Value["scene"] != null || e.Value["roadDialog"] != null || (string)e.Value["trigger"]["kind"] is "acquire" or "dialogEnd"))
            EventBus.Subscribe(listener);
    }

    static bool Triggered(JProperty row, Game game)
    {
        var trigger = row.Value["trigger"];
        switch ((string)trigger["kind"])
        {
            case "zone": return roadHits.Contains(row.Name);
            case "enter": return arrival && !game.CurrentlyLoadedArea.IsGlobalMap;
            case "condition": return !game.CurrentlyLoadedArea.IsGlobalMap;
            case "near":
                if (game.CurrentlyLoadedArea.AssetGuid.ToString() != GuidOf((string)trigger["area"])) return false;
                var p = trigger["position"];
                var point = new Vector3((float)p[0], (float)p[1], (float)p[2]);
                return Vector3.Distance(game.Player.MainCharacter.Value.Position, point) <= ((float?)trigger["radius"] ?? 2f);
            case "travel":
                var map = GlobalMapView.Instance;
                return game.CurrentMode == GameModeType.GlobalMap && map && map.PartyInTravel &&
                    map.State.Player.TravelData.WalkedDistance >= ((float?)trigger["distance"] ?? 0.01f);
            default: return signals.Contains(row.Name);
        }
    }

    static UnitEntityData Speaker(Game game, string key)
    {
        if (key == "Hero") return game.Player.MainCharacter.Value;
        var bp = Lookup<BlueprintUnit>(key);
        if (Room?["npcs"]?[key] != null)
            return game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>()
                .SingleOrDefault(u => !u.DestroyMark && u.OriginalBlueprint == bp);
        return game.Player.AllCrossSceneUnits.SingleOrDefault(u => !u.DestroyMark && u.OriginalBlueprint == bp);
    }

    static bool CanSpeak(Game game, UnitEntityData unit) => unit != null && !unit.Descriptor.State.IsDead &&
        (game.CurrentlyLoadedArea.IsGlobalMap ? game.Player.PartyCharacters.Contains(unit) : unit.IsInGame && unit.View);

    static UnitMoveTo sceneMove;
    static UnitEntityData movingActor;
    static BlueprintDialog scheduled;
    static int moveIndex;
    static float sceneDeadline;

    static void ClearConversation()
    {
        if (sceneMove != null && !sceneMove.IsFinished && movingActor != null && !movingActor.DestroyMark &&
            movingActor.Commands.Raw.Contains(sceneMove)) sceneMove.Interrupt();
        sceneMove = null;
        movingActor = null;
        moveIndex = 0;
        scheduled = null;
        sceneDeadline = 0;
        conversation = null;
        lineIndex = 0;
        speaking = null;
    }

    static void AdvanceScene(Game game, JToken scene)
    {
        if (sceneDeadline == 0) sceneDeadline = Time.realtimeSinceStartup + 30f;
        if (Time.realtimeSinceStartup > sceneDeadline) throw new InvalidOperationException("scene timed out");
        if (scheduled != null || game.IsPaused || game.Player.Dialog.Scheduled != null) return;
        if (scene["moves"] is JArray moves && moveIndex < moves.Count)
        {
            var step = moves[moveIndex];
            var actor = Speaker(game, (string)step["actor"]);
            if (!CanSpeak(game, actor)) throw new InvalidOperationException("actor unavailable");
            var p = step["position"];
            var target = new Vector3((float)p[0], (float)p[1], (float)p[2]);
            float distance = Vector3.Distance(actor.Position, target);
            if (sceneMove == null && distance > 0.6f)
            {
                if (!actor.Commands.Empty) return;
                movingActor = actor;
                sceneMove = new UnitMoveTo(target, 0.2f);
                actor.Commands.Run(sceneMove);
                return;
            }
            if (sceneMove != null && !sceneMove.IsFinished) return;
            if (distance > 0.8f) throw new InvalidOperationException($"move {moveIndex} interrupted at {distance}m");
            if (step["yaw"] != null) actor.Orientation = (float)step["yaw"];
            mod.Logger.Log($"PFScene {conversation.Name} move {moveIndex} actor={actor.UniqueId} distance={distance}");
            sceneMove = null;
            movingActor = null;
            moveIndex++;
            return;
        }
        var speaker = Speaker(game, (string)scene["speaker"] ?? "Companion");
        if (!CanSpeak(game, speaker)) throw new InvalidOperationException("scene speaker unavailable");
        if (!speaker.Commands.Empty || !game.Player.MainCharacter.Value.Commands.Empty) return;
        scheduled = Lookup<BlueprintDialog>((string)scene["dialog"]);
        game.DialogController.StartDialogWithUnit(scheduled, speaker, game.Player.MainCharacter.Value);
    }

    static partial void StoryTick(Game game, UnitEntityData unit, bool entered)
    {
        if (reactions == null || reactions.Length == 0) return;
        try
        {
            if (entered)
            {
                ClearConversation();
                activeTriggers.Clear();
                signals.Clear();
                pending.Clear();
                arrival = true;
            }
            if (game.CurrentMode != GameModeType.Default && game.CurrentMode != GameModeType.GlobalMap) return;
            var map = GlobalMapView.Instance;
            var trip = map ? map.State.Player.TravelData : null;
            if (!ReferenceEquals(trip, lastTrip))
            {
                lastTrip = trip;
                foreach (var row in reactions.Where(r => (string)r.Value["trigger"]["kind"] == "travel"))
                    activeTriggers.Remove(row.Name);
            }
            if (!CanSpeak(game, unit) || State(unit) == CompanionState.ExCompanion)
            {
                foreach (var keyHit in roadHits) Report(keyHit, "blocked", "companion absent or unavailable");
                pending.Clear();
                signals.Clear();
                ClearConversation();
                arrival = false;
                return;
            }
            foreach (var row in reactions)
            {
                if (Triggered(row, game) && Available(row.Name))
                {
                    if ((string)row.Value["trigger"]["kind"] == "zone" || activeTriggers.Add(row.Name)) pending.Enqueue(row);
                }
                else activeTriggers.Remove(row.Name);
            }
            arrival = false;
            signals.Clear();
            if (conversation == null && pending.Count > 0) conversation = pending.Dequeue();
            if (conversation == null) return;
            var key = conversation.Name;
            var spec = conversation.Value;
            var kind = (string)spec["trigger"]["kind"];
            if ((kind is "travel" or "near" && !Triggered(conversation, game)) || !Available(key))
            {
                ClearConversation();
                return;
            }
            if (speaking?.IsPlayingBark() == true) return;
            if (spec["lines"] is JArray lines && lineIndex < lines.Count)
            {
                var actor = Speaker(game, (string)lines[lineIndex]["speaker"]);
                if (!CanSpeak(game, actor)) { Report(key, "blocked", "speaker absent"); ClearConversation(); return; }
                var text = StoryText("line." + key + "." + lineIndex);
                speaking = game.UI.Bark(actor, text, (float?)lines[lineIndex]["duration"] ?? 4f);
                if (speaking == null) { Report(key, "blocked", "no bark view"); ClearConversation(); return; }
                mod.Logger.Log($"PFLine {key} {lineIndex} {actor.UniqueId} {game.CurrentMode} distance={trip?.WalkedDistance} frame={Time.frameCount}");
                lineIndex++;
                if (lineIndex < lines.Count || spec["scene"] != null) return;
            }
            if (spec["scene"] != null) { AdvanceScene(game, spec["scene"]); return; }
            Fire(key);
            ClearConversation();
        }
        catch (Exception ex)
        {
            Report(conversation?.Name ?? "reactions", "failed", ex.Message);
            ClearConversation();
        }
    }
}
