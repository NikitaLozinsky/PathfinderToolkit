using System;
using System.IO;
using System.Collections.Generic;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.Localization;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.View;
using Pathfinding;
using static PathfinderToolkit.Generated.BlueprintIds;
using System.Linq;
using HarmonyLib;
using Kingmaker.Blueprints.Area;
using Kingmaker.EntitySystem.Persistence.Scenes;
using Kingmaker.Modding;
using Newtonsoft.Json;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    const string RoomFile = "pfkitroom21.scenes";
    static AssetBundle roomBundle;
    static BundledSceneLoader.AsyncOperation roomOperation;

    [HarmonyPostfix, HarmonyPatch(typeof(OwlcatModificationsManager), nameof(OwlcatModificationsManager.TryLoadBundle))]
    static void ResolveRoom(string bundleName, ref AssetBundle __result)
    {
        if (bundleName == RoomFile && !__result && RoomInstalled) __result = OpenRoom();
    }

    const string RoomName = "PfKitRoom21";
    const string CaveEntry = "c1e6f74927029f846b403b20c7a70d20";
    static bool RoomInstalled => Environment.GetCommandLineArgs().Contains("-pfroster") && File.Exists(System.IO.Path.Combine(mod.Path, RoomFile));
    static BlueprintArea room;
    static BlueprintAreaEnterPoint door;
    static Transform exitMarker;

    static AssetBundle OpenRoom()
    {
        if (roomBundle) return roomBundle;
        if (OwlcatModificationsManager.Instance.GetBundleNameForAsset(RoomName) != null)
            throw new InvalidOperationException("room_name_conflict");
        roomBundle = AssetBundle.LoadFromFile(System.IO.Path.Combine(mod.Path, RoomFile));
        if (!roomBundle) throw new InvalidOperationException("room_bundle_load_failed");
        if (!roomBundle.GetAllScenePaths().SequenceEqual(new[] { "Assets/PfKitRoom21.unity" })) {
            roomBundle.Unload(true);
            throw new InvalidOperationException("room_scene_path_mismatch");
        }

        return roomBundle;
    }

    static IEnumerable<BlueprintScriptableObject> RoomBlueprints()
    {
        room = new BlueprintArea {
            name = "PathfinderTestCompanion_RoomArea", AssetGuid = BlueprintGuid.Parse(Id_RoomArea),
            AreaName = new LocalizedString { Key = Prefix + "RoomArea" },
            StaticScene = new SceneReference(RoomName), LightScene = new SceneReference(),
            GraphCache = new Kingmaker.ResourceLinks.TextAssetLink(),
            CampingSettings = new CampingSettings { CampingAllowed = false },
            RandomEncounterSettings = new RandomEncounterSettings { AreRandomEncountersEnabled = false },
            LoadingScreenSprites = new List<Kingmaker.ResourceLinks.SpriteLink>()
        };
        var bounds = ScriptableObject.CreateInstance<AreaPartBounds>();
        bounds.DefaultBounds = new Bounds(Vector3.zero, new Vector3(12, 10, 8));
        Set(room, "m_Bounds", bounds);
        room.DynamicScene = room.StaticScene;
        Set(room, "m_Parts", new List<BlueprintAreaPartReference>());
        Set(room, "m_HotAreas", Array.Empty<BlueprintAreaReference>());
        yield return room;
        door = new BlueprintAreaEnterPoint {
            name = "PathfinderTestCompanion_RoomEntry", AssetGuid = BlueprintGuid.Parse(Id_RoomEntry),
            Area = room, AreaPart = room
        };
        yield return door;
    }

    [HarmonyPrefix, HarmonyPatch(typeof(NavMeshManager), nameof(NavMeshManager.SetNavMesh))]
    static void PrepareRoom(BlueprintAreaPart part)
    {
        if (room == null || part != room || AreaEnterPoint.FindAreaEnterPointOnScene(door)) return;
        var root = SceneManager.GetSceneByName(RoomName).GetRootGameObjects().Single(o => o.name == RoomName).transform;
        var start = root.Find("Entry");
        exitMarker = root.Find("Exit");
        var floor = root.Find("Floor").gameObject;
        if (AstarPath.active || UnityEngine.Object.FindObjectOfType<NavMeshManager>())
            throw new InvalidOperationException("room_navigation_conflict");
        var navigation = new GameObject("RoomNavigation");
        navigation.SetActive(false);
        navigation.transform.SetParent(root, false);
        var astar = navigation.AddComponent<AstarPath>();
        astar.scanOnStartup = false;
        navigation.AddComponent<NavMeshManager>();
        navigation.SetActive(true);
        mod.Logger.Log("Room navigation initialized");
        var data = astar.data;
        var graph = (RecastGraph)data.AddGraph(typeof(RecastGraph));
        graph.forcedBoundsSize = room.Bounds.DefaultBounds.size;
        graph.useTiles = false;
        graph.scanEmptyGraph = true;
        // SceneLoader requires both the realtime mesh and the turn-based grid.
        var grid = (GridGraph)data.AddGraph(typeof(GridGraph));
        grid.SetDimensions(11, 7, 1f);
        grid.collision = new GraphCollision { collisionCheck = false, heightCheck = false };
        astar.Scan();
        // shortcut: one flat rectangular floor, use a baked graph for rooms with obstacles.
        var box = floor.GetComponent<BoxCollider>().bounds;
        var min = box.min - room.Bounds.DefaultBounds.min + new Vector3(.4f, 0, .4f);
        var max = box.max - room.Bounds.DefaultBounds.min - new Vector3(.4f, 0, .4f);
        Int3 Corner(float x, float z) => (Int3)new Vector3(x, max.y, z);
        var corners = new[] { Corner(min.x,min.z), Corner(min.x,max.z), Corner(max.x,max.z), Corner(max.x,min.z) };
        astar.AddWorkItem(() => graph.ReplaceTile(0, 0, corners, new[] {0,1,2, 0,2,3}));
        astar.FlushWorkItems();
        var from = ObstacleAnalyzer.GetNearestNode(start.position);
        var to = ObstacleAnalyzer.GetNearestNode(exitMarker.position);
        if (from.node == null || to.node == null || !PathUtilities.IsPathPossible(from.node, to.node) ||
            Vector3.Distance(from.position, start.position) > .4f || Vector3.Distance(to.position, exitMarker.position) > .4f)
            throw new InvalidOperationException($"room_path_missing {graph.CountNodes()} {from.position} {to.position} bounds={box}");
        start.gameObject.AddComponent<AreaEnterPoint>().Blueprint = door;
        mod.Logger.Log("Room navigation ready");
    }

    static string Travel(string action)
    {
        var game = Game.Instance;
        var hero = game.Player.MainCharacter.Value;
        var inside = room && game.CurrentlyLoadedArea == room;
        var distance = inside && exitMarker ? Vector3.Distance(hero.Position, exitMarker.position) : -1;
        var target = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(CaveEntry)) as BlueprintAreaEnterPoint;
        bool canReturn = target?.Area?.AssetGuid.ToString() == Area;
        bool canEnter = RoomInstalled && door && door.Area == room && canReturn &&
            game.CurrentlyLoadedArea.AssetGuid.ToString() == Area && !SceneManager.GetSceneByName(RoomName).isLoaded;
        switch (action) {
            case "travel_enter" when canEnter:
                OpenRoom();
                game.LoadArea(door, AutoSaveMode.None);
                break;
            case "travel_exit" when inside && canReturn && distance >= 0 && distance < .8f:
                game.LoadArea(target, AutoSaveMode.None);
                break;
            case "travel_walk" when inside && distance > 1 && hero.Commands.Empty:
                hero.Commands.Run(new UnitMoveTo(exitMarker.position, .1f));
                break;
            case "travel_read": break;
            default: throw new InvalidOperationException("room_travel_blocked");
        }
        return JsonConvert.SerializeObject(new {
            action, inside, canEnter, distance, moving = hero.View && hero.View.IsMoving(),
            party = game.Player.PartyCharacters.Count(u => u.Value.IsInGame && u.Value.View &&
                (!inside || room.Bounds.DefaultBounds.Contains(u.Value.Position))),
            ready = inside && AreaEnterPoint.FindAreaEnterPointOnScene(door) && game.UI.GetCameraRig()?.Camera?.isActiveAndEnabled == true &&
                exitMarker && exitMarker.parent.Find("RoomLight").GetComponent<Light>().enabled,
            loaded = SceneManager.GetSceneByName(RoomName).isLoaded
        });
    }

    static string RoomStep(string action)
    {
        const string name = RoomName;
        if (action.StartsWith("travel_", StringComparison.Ordinal)) return Travel(action);
        var scene = SceneManager.GetSceneByName(name);
        bool loaded = scene.IsValid() && scene.isLoaded;
        bool busy = roomOperation != null && !roomOperation.IsDone;
        switch (action)
        {
            case "read": break;
            case "load" when !busy && !scene.IsValid() && !roomBundle:
                OpenRoom();
                roomOperation = BundledSceneLoader.LoadSceneAsync(name);
                break;
            case "unload" when !busy && loaded && roomBundle && Game.Instance.CurrentlyLoadedArea != room:
                roomOperation = BundledSceneLoader.UnloadSceneAsync(name);
                break;
            default: throw new InvalidOperationException("room_state_conflict");
        }
        scene = SceneManager.GetSceneByName(name);
        loaded = scene.IsValid() && scene.isLoaded;
        var roots = loaded ? scene.GetRootGameObjects() : Array.Empty<GameObject>();
        var root = roots.SingleOrDefault(x => x.name == name);
        return JsonConvert.SerializeObject(new {
            action, loaded, bundle = roomBundle != null, done = roomOperation == null || roomOperation.IsDone,
            count = Enumerable.Range(0,SceneManager.sceneCount).Count(i=>SceneManager.GetSceneAt(i).name==name),
            floor = root && root.transform.Find("Floor"), entry = root?.transform.Find("Entry")?.position.x,
            exit = root?.transform.Find("Exit")?.position.x
        });
    }
}
