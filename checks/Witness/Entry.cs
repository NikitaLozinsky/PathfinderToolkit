using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.View;
using Kingmaker.UI.MVVM._PCView.MainMenu;
using Kingmaker.UnitLogic.Commands;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityModManagerNet;

namespace PathfinderToolkit;

// A single-use acceptance driver. No control endpoint, companion reference or author code.
public static class Entry
{
    internal const string Adapter = "WotR";
    static JObject permit;
    static string report, stage, instance;
    static UnitEntityData actor;
    static float next, deadline, miles;
    static bool reserve;
    static string Key(string name) => (string)permit[name];

    public static bool Load(UnityModManager.ModEntry mod)
    {
        using var process = Process.GetCurrentProcess();
        var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "PathfinderToolkit", Adapter);
        var file = Path.Combine(dir, $"approve-{process.Id}.json");
        if (!File.Exists(file) || File.GetLastWriteTimeUtc(file) < process.StartTime.ToUniversalTime() ||
            DateTime.UtcNow - File.GetLastWriteTimeUtc(file) > TimeSpan.FromSeconds(90)) return false;
        permit = JObject.Parse(File.ReadAllText(file));
        var session = Key("session");
        if (!Guid.TryParseExact(session, "N", out _) || (int)permit["pid"] != process.Id ||
            !System.Text.RegularExpressions.Regex.IsMatch(Key("copy"), "^[A-F0-9]{64}$") ||
            Key("step") is not ("hire" or "road" or "reload") ||
            Key("step") == "road" && !Guid.TryParseExact(Key("destination"), "N", out _) ||
            Environment.GetCommandLineArgs().Any(a => a.StartsWith("-pf", StringComparison.OrdinalIgnoreCase)))
            return false;
        report = Path.Combine(dir, session + ".result.json");
        File.Move(file, Path.Combine(dir, session + ".used.json"));
        SaveProfile.Initialize(session, Key("copy"));
        stage = "menu";
        deadline = Time.realtimeSinceStartup + 360;
        mod.OnUpdate = Tick;
        return true;
    }

    static void Finish(UnityModManager.ModEntry mod, bool ok, string detail)
    {
        mod.OnUpdate = null;
        mod.Logger.Log($"{stage} {ok} {detail}");
        var result = new JObject { ["ok"] = ok, ["stage"] = stage, ["detail"] = detail,
            ["session"] = Key("session"), ["instance"] = instance, ["pid"] = (int)permit["pid"] };
        File.WriteAllText(report + ".tmp", result.ToString());
        File.Move(report + ".tmp", report);
    }

    static void Tick(UnityModManager.ModEntry mod, float delta)
    {
        if (Time.realtimeSinceStartup < next) return;
        next = Time.realtimeSinceStartup + 0.25f;
        try
        {
            if (next > deadline) throw new TimeoutException(stage);
            if (AppDomain.CurrentDomain.GetAssemblies().Any(a => a.GetName().Name == "PathfinderBridge"))
                throw new InvalidOperationException("Unexpected Bridge");
            var game = Game.Instance;
            if (game?.SaveManager == null) return;
            var wire = new Wire { command = stage == "menu" ? "load" : stage == "save" ? "save" : "status" };
            if (stage == "menu")
            {
                if (LoadingProcess.Instance.IsLoadingInProcess ||
                    UnityEngine.Object.FindObjectOfType<MainMenuPCView>()?.IsBinded != true ||
                    UnityEngine.Object.FindObjectOfType<MainMenuSideBarPCView>()?.IsBinded != true) return;
                if (UnityModManager.UI.Instance?.Opened == true) { UnityModManager.UI.Instance.ToggleWindow(false); return; }
            }
            SaveProfile.Observe(wire);
            if (!wire.isolated) throw new InvalidOperationException(wire.reason);
            if (stage == "menu")
            {
                SaveProfile.AtMenu(wire);
                if (wire.reason == "selected_copy") stage = "area";
            }
            if (wire.state is "blocked" or "failed") throw new InvalidOperationException(wire.reason);
            if (wire.state == "saved") { Finish(mod, true, wire.output); return; }
            if (wire.state != "area_ready") return;
            if (wire.area != Key("area") || wire.heroId != Key("hero") || wire.gameId != Key("game") ||
                game.Player.IsInCombat) throw new InvalidOperationException("Unexpected game state");
            if (stage == "area")
            {
                stage = Key("step") == "hire" ? "meet" : Key("step");
                next += 2;
                return;
            }
            var companion = game.Player.AllCrossSceneUnits.SingleOrDefault(u => !u.DestroyMark &&
                u.OriginalBlueprint?.AssetGuid.ToString() == Key("unit"));
            var dc = game.DialogController;
            if (stage == "road")
            {
                var map = GlobalMapView.Instance;
                if (!map || companion != null || game.CurrentMode != GameModeType.GlobalMap || game.IsPaused ||
                    game.IsFullScreenUI || game.GlobalMapController.SelectedArmy != null || map.PartyInTravel ||
                    map.State.Player.CurrentEncounterData != null || game.Player.Dialog.Scheduled != null || dc.Dialog != null)
                    throw new InvalidOperationException("Expected a stationary party before recruitment");
                var point = map.State.Points.Values.Single(p => p.IsRevealed && !p.IsClosed && !p.IsFake && p.View &&
                    p.Blueprint.AssetGuid.ToString() == Key("destination"));
                var route = map.CalculatePlayerPathToLocation(point.Blueprint);
                if (route == null || route.GetLength(false) <= 0) throw new InvalidOperationException("No road");
                miles = map.State.Player.MilesTravelled;
                reserve = game.Player.PartyCharacters.Count >= 6;
                stage = "dialog";
                map.State.Player.StartTravel(route, fromClick: true);
            }
            else if (stage == "meet")
            {
                if (companion != null || dc.Dialog != null) throw new InvalidOperationException("Not a fresh meeting");
                actor = game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u =>
                    u.IsInGame && !u.DestroyMark && u.OriginalBlueprint?.AssetGuid.ToString() == Key("npc"));
                var hero = game.Player.MainCharacter.Value;
                if (actor?.View == null || !hero.Commands.Empty || game.IsPaused) return;
                if (Vector3.Distance(hero.Position, actor.Position) > 12) throw new InvalidOperationException("NPC too far");
                hero.Commands.Run(new UnitInteractWithUnit(actor));
                stage = "dialog";
            }
            else if (stage == "dialog")
            {
                if (dc.Dialog == null || dc.CurrentCue == null) return;
                if (Key("step") == "road")
                {
                    var map = GlobalMapView.Instance;
                    actor = dc.FirstSpeaker;
                    if (!map || map.PartyInTravel || map.State.Player.MilesTravelled <= miles ||
                        actor?.OriginalBlueprint?.AssetGuid.ToString() != Key("npc"))
                        throw new InvalidOperationException("Not a road meeting");
                }
                if (dc.Dialog.AssetGuid.ToString() != Key("dialog") || dc.FirstSpeaker != actor ||
                    dc.CurrentCue.AssetGuid.ToString() != Key("cue")) throw new InvalidOperationException("Wrong dialogue");
                var choice = dc.Answers.Single(a => a.AssetGuid.ToString() == Key("choice") && a.CanShow() &&
                    a.CanSelect() && a.CharacterSelection.SelectionType != Kingmaker.DialogSystem.CharacterSelection.Type.Manual);
                dc.SelectAnswer(choice);
                stage = "joined";
                next += 2;
            }
            else if (stage is "joined" or "reload")
            {
                if (dc.Dialog != null) return;
                if (Key("step") == "road")
                {
                    if (companion == null || game.CurrentMode != GameModeType.GlobalMap || GlobalMapView.Instance.PartyInTravel ||
                        game.Player.Party.Contains(companion) == reserve || game.Player.RemoteCompanions.Contains(companion) != reserve ||
                        actor != null && !actor.DestroyMark && actor.IsInGame)
                        throw new InvalidOperationException("Incorrect road recruitment");
                    instance = companion.UniqueId;
                    Finish(mod, true, reserve ? "joined reserve on road" : "joined party on road");
                    return;
                }
                if (companion?.View == null || !game.Player.Party.Contains(companion))
                    throw new InvalidOperationException("Missing party member");
                instance = companion.UniqueId;
                if (stage == "reload")
                {
                    if (instance != Key("expected")) throw new InvalidOperationException("Identity changed");
                    Finish(mod, true, "same actor in party");
                }
                else stage = "save";
            }
        }
        catch (Exception e) { Finish(mod, false, e.ToString()); }
    }
}
