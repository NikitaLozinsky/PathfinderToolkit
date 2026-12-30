using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Area;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.Enums;
using Kingmaker.GameModes;
using Kingmaker.Modding;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.UnitLogic.Abilities.Blueprints;
using Kingmaker.Visual.Particles;
using Kingmaker.Visual.Particles.FxSpawnSystem;
using Kingmaker.View;
using Newtonsoft.Json.Linq;
using Pathfinding;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace CompanionMod;

public static partial class Entry
{
    static JToken Room => Story["room"];
    static string SceneName => mod.Info.Id.ToLowerInvariant() + "room";
    static string SceneFile => SceneName + ".scenes";
    static BlueprintArea roomArea;
    static BlueprintAreaEnterPoint roomDoor;
    static AssetBundle roomBundle;
    static string doorFlag;
    static bool gateWalkable;
    static RecastGraph pathMesh;
    static GridGraph combatGrid;
    static Action journey;
    static RoomEffect[] roomEffects = Array.Empty<RoomEffect>();

    static AssetBundle RoomBundle()
    {
        if (roomBundle) return roomBundle;
        if (OwlcatModificationsManager.Instance.GetBundleNameForAsset(SceneName) != null)
            throw new InvalidOperationException("Scene name conflict " + SceneName);
        roomBundle = AssetBundle.LoadFromFile(System.IO.Path.Combine(mod.Path, "Bundles", SceneFile));
        if (!roomBundle) throw new IOException("Missing or unreadable " + SceneFile);
        if (!roomBundle.GetAllScenePaths().SequenceEqual(new[] { "Assets/" + SceneName + ".unity" }))
        {
            roomBundle.Unload(true);
            throw new InvalidDataException("Unexpected scene in " + SceneFile);
        }
        return roomBundle;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(OwlcatModificationsManager), nameof(OwlcatModificationsManager.TryLoadBundle))]
    static void ResolveRoom(string bundleName, ref AssetBundle __result)
    {
        if (roomArea && bundleName == SceneFile && !__result) __result = RoomBundle();
    }

    static void BuildRoom(List<BlueprintScriptableObject> blueprints)
    {
        var size = Room["size"];
        roomArea = new BlueprintArea {
            name = InternalName("RoomArea"), AssetGuid = BlueprintGuid.Parse(Id("RoomArea")),
            AreaName = StoryText("RoomArea.title"),
            Setting = (AreaSetting)Enum.Parse(typeof(AreaSetting), (string)Room["setting"] ?? "Underground"),
            StaticScene = new SceneReference(SceneName), LightScene = new SceneReference(),
            GraphCache = new Kingmaker.ResourceLinks.TextAssetLink(),
            CampingSettings = new CampingSettings { CampingAllowed = false },
            RandomEncounterSettings = new RandomEncounterSettings { AreRandomEncountersEnabled = false },
            LoadingScreenSprites = new List<Kingmaker.ResourceLinks.SpriteLink>()
        };
        var bounds = ScriptableObject.CreateInstance<AreaPartBounds>();
        bounds.DefaultBounds = new Bounds(Vector3.zero, new Vector3((int)size[0], 10, (int)size[1]));
        Set(roomArea, "m_Bounds", bounds);
        roomArea.DynamicScene = roomArea.StaticScene;
        Set(roomArea, "m_Parts", new List<BlueprintAreaPartReference>());
        Set(roomArea, "m_HotAreas", Array.Empty<BlueprintAreaReference>());
        roomDoor = new BlueprintAreaEnterPoint {
            name = InternalName("RoomEntry"), AssetGuid = BlueprintGuid.Parse(Id("RoomEntry")),
            Area = roomArea, AreaPart = roomArea
        };
        blueprints.Add(roomArea);
        blueprints.Add(roomDoor);
        doorFlag = (string)Entries(Story["objects"]).SingleOrDefault(o => (string)o.Value["kind"] == "door")?.Value["state"];
        foreach (var row in Entries(Room["npcs"]))
            blueprints.Add(StoryNpc(row.Name, row.Value));
    }

    static BlueprintUnit StoryNpc(string key, JToken spec)
    {
        var basis = Lookup<BlueprintUnit>((string)spec["template"]);
        // Only borrow visual references. Do not inherit a story unit's click actions or death triggers.
        var unit = MakeUnit(false);
        unit.name = InternalName(key);
        unit.AssetGuid = BlueprintGuid.Parse(Id(key));
        unit.LocalizedName = LabelFor(key);
        unit.Prefab = basis.Prefab;
        unit.Gender = basis.Gender;
        unit.Body = basis.Body;
        if (basis.Race) Set(unit, "m_Race", basis.Race.ToReference<BlueprintRaceReference>());
        unit.PortraitSafe = basis.PortraitSafe;
        Set(unit.GetComponent<DialogOnClick>(), "m_Dialog", Ref<BlueprintDialogReference>(Id((string)spec["dialog"])));
        return unit;
    }

    static void PopulateRoom(Game game)
    {
        foreach (var row in Entries(Room["npcs"]))
        {
            var spec = (JObject)row.Value;
            var actor = Speaker(game, row.Name) ?? game.EntityCreator.SpawnUnit(Lookup<BlueprintUnit>(row.Name),
                Point(spec["position"]), Quaternion.identity, game.LoadedAreaState.MainState);
            if (!actor.Descriptor.State.IsDead) Place(actor, spec);
            mod.Logger.Log($"PFRoom {row.Name} {actor.UniqueId}");
        }
    }

    static string JourneyBlocked(bool entering)
    {
        var game = Game.Instance;
        if (!roomArea || game.Player.IsInCombat) return "Room unavailable";
        if (!entering) return game.CurrentlyLoadedArea == roomArea ? null : "Outside room";
        if (game.CurrentlyLoadedArea.AssetGuid.ToString() != (string)Room["sourceArea"]) return "Outside source area";
        return Evaluate(Room["access"]);
    }

    static void QueueJourney(bool entering)
    {
        var game = Game.Instance;
        var area = game.LoadedAreaState;
        var player = game.Player;
        var until = Time.realtimeSinceStartup + 20;
        if (journey != null) throw new InvalidOperationException("Journey already pending");
        journey = () => {
            if (!ReferenceEquals(game, Game.Instance) || !ReferenceEquals(area, game.LoadedAreaState) ||
                !ReferenceEquals(player, game.Player) || Time.realtimeSinceStartup > until || JourneyBlocked(entering) != null)
            {
                journey = null;
                Report("room.travel", "cancelled", "Context changed");
                return;
            }
            // OnSelect executes before the native dialog UI and mode have closed.
            if (game.DialogController?.Dialog != null || game.CurrentMode != GameModeType.Default) return;
            journey = null;
            var back = Lookup<BlueprintAreaEnterPoint>((string)Room["returnPoint"]);
            if (back.Area?.AssetGuid.ToString() != (string)Room["sourceArea"])
                throw new InvalidOperationException("Room return point no longer matches source area");
            if (entering) RoomBundle();
            mod.Logger.Log("PFRoom travel " + (entering ? "enter" : "return"));
            game.LoadArea(entering ? roomDoor : back, AutoSaveMode.None);
        };
    }

    static void TryJourney()
    {
        try { journey(); }
        catch (Exception e) { journey = null; mod.Logger.Error("Room transition failed " + e); }
    }

    // Spawn only the linked visual. Applying an ability area would also run somebody else's combat rules.
    sealed class RoomEffect : MonoBehaviour
    {
        internal JToken spec;
        IFxHandle visual;
        bool active;

        internal void Refresh()
        {
            bool show = Evaluate(spec["when"]) == null;
            if (active == show) return;
            if (!show) { Clear(); return; }
            active = true;
            string key = (string)spec["template"];
            try
            {
                var fx = Lookup<BlueprintAbilityAreaEffect>(key).Fx?.Load();
                if (!fx) throw new InvalidDataException("Missing area visual " + key);
                var point = Point(spec["position"]);
                visual = FxHelper.SpawnFxOnPoint(fx, point, false,
                    Quaternion.Euler(0, (float?)spec["yaw"] ?? 0, 0));
                visual.RunAfterSpawn(obj => mod.Logger.Log($"PFRoom effect {key} at {point} {obj.name}"));
            }
            catch (Exception ex) { Report("effect." + key, "failed", ex.ToString()); }
        }

        void OnDisable() => Clear();

        void Clear()
        {
            active = false;
            if (visual != null && !visual.IsDestroyed) FxHelper.Destroy(visual, true);
            visual = null;
        }
    }

    [HarmonyPrefix, HarmonyPatch(typeof(NavMeshManager), nameof(NavMeshManager.SetNavMesh))]
    static void PrepareRoom(BlueprintAreaPart part)
    {
        if (!roomArea || part != roomArea || AreaEnterPoint.FindAreaEnterPointOnScene(roomDoor)) return;
        var root = SceneManager.GetSceneByName(SceneName).GetRootGameObjects().Single(o => o.name == SceneName).transform;
        void Tint(string key, string color)
        {
            if (!ColorUtility.TryParseHtmlString(color, out var tint)) throw new FormatException(key + ": " + color);
            root.Find(key).GetComponent<Renderer>().sharedMaterial = Solid(tint);
        }
        roomEffects = (Room["effects"] ?? new JArray()).Select(row => {
            var effect = root.gameObject.AddComponent<RoomEffect>();
            effect.spec = row;
            return effect;
        }).ToArray();
        Tint("Floor", (string)Room["floor"]);
        int i = 0;
        foreach (var block in Room["blocks"] ?? new JArray())
        {
            var key = "Block" + i++;
            Tint(key, (string)block["color"]);
            if ((bool?)block["obstacle"] == false) root.Find(key).GetComponent<BoxCollider>().enabled = false;
        }
        foreach (var decor in Room["decor"] ?? new JArray())
        {
            var model = CreateModel((string)decor["model"], root);
            model.transform.localPosition = Point(decor["position"]);
            model.transform.localRotation = Quaternion.Euler(0, (float?)decor["yaw"] ?? 0, 0) * model.transform.localRotation;
        }
        if (AstarPath.active || Object.FindObjectOfType<NavMeshManager>())
            throw new InvalidOperationException("Room navigation conflicts with an active scene");
        var navigation = new GameObject(InternalName("Navigation"));
        navigation.SetActive(false);
        navigation.transform.SetParent(root, false);
        var astar = navigation.AddComponent<AstarPath>();
        astar.scanOnStartup = false;
        navigation.AddComponent<NavMeshManager>();
        navigation.SetActive(true);
        pathMesh = (RecastGraph)astar.data.AddGraph(typeof(RecastGraph));
        pathMesh.forcedBoundsSize = roomArea.Bounds.DefaultBounds.size;
        pathMesh.useTiles = false;
        pathMesh.scanEmptyGraph = true;
        combatGrid = (GridGraph)astar.data.AddGraph(typeof(GridGraph));
        combatGrid.SetDimensions((int)Room["size"][0], (int)Room["size"][1], 1f);
        combatGrid.collision = new GraphCollision { collisionCheck = false, heightCheck = false };
        astar.Scan();
        RebuildRoom(doorFlag != null && Lookup<BlueprintUnlockableFlag>(doorFlag).Value != 0);
        var start = root.Find("Entry");
        var home = ObstacleAnalyzer.GetNearestNode(start.position);
        if (home.node == null || Vector3.Distance(home.position, start.position) > .4f)
            throw new InvalidOperationException("Room entry off navmesh");
        start.gameObject.AddComponent<AreaEnterPoint>().Blueprint = roomDoor;
    }

    static void RefreshRoom()
    {
        foreach (var effect in roomEffects)
            if (effect && effect.isActiveAndEnabled) effect.Refresh();
        if (doorFlag == null) return;
        bool open = Lookup<BlueprintUnlockableFlag>(doorFlag).Value != 0;
        if (gateWalkable != open) RebuildRoom(open);
    }

    static void RebuildRoom(bool open)
    {
        var grid = Room["grid"].Values<string>().ToArray();
        int w = grid[0].Length, h = grid.Length;
        var points = new Int3[(w + 1) * (h + 1)];
        var faces = new List<int>();
        bool Free(int x, int z) => grid[z][x] == '.' || open && grid[z][x] == '+';
        for (int z = 0; z <= h; ++z)
            for (int x = 0; x <= w; ++x)
            {
                int index = z * (w + 1) + x;
                points[index] = (Int3)new Vector3(x * .5f, -roomArea.Bounds.DefaultBounds.min.y, z * .5f);
                if (x == w || z == h || !Free(x, z)) continue;
                faces.AddRange(new[] { index, index + w + 1, index + w + 2, index, index + w + 2, index + 1 });
            }
        var astar = AstarPath.active;
        astar.AddWorkItem(() => {
            pathMesh.ReplaceTile(0, 0, points, faces.ToArray());
            for (int z = 0; z < h / 2; ++z)
                for (int x = 0; x < w / 2; ++x)
                    combatGrid.GetNode(x, z).Walkable = Free(x * 2, z * 2) && Free(x * 2 + 1, z * 2) &&
                        Free(x * 2, z * 2 + 1) && Free(x * 2 + 1, z * 2 + 1);
            for (int z = 0; z < h / 2; ++z)
                for (int x = 0; x < w / 2; ++x) combatGrid.CalculateConnections(x, z);
        });
        astar.FlushWorkItems();
        gateWalkable = open;
        mod.Logger.Log($"PFRoom navigation {pathMesh.CountNodes()} triangles, gate={open}");
    }
}
