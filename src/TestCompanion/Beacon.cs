using System;
using System.IO;
using System.Linq;
using Kingmaker;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace PathfinderTestCompanion;

public static partial class Entry
{
    const string Beacon = "PfKit17.Caves1.Beacon";
    static GameObject beacon;
    static AssetBundle decorBundle;

    static GameObject beaconPreview;

    static string EditBeacon(string command)
    {
        if (!beacon || Game.Instance.CurrentlyLoadedArea.AssetGuid.ToString() != Area)
            throw new InvalidOperationException("beacon_unavailable");
        var hero = Game.Instance.Player.MainCharacter.Value.Position;
        if (command == "cancel") {
            if (beaconPreview) {
                beaconPreview.SetActive(false);
                UnityEngine.Object.Destroy(beaconPreview);
                beaconPreview = null;
            }
            beacon.SetActive(true);
        } else if (command != "read") {
            var fields = command.Split('|');
            if (fields.Length != 8 || fields[0] != "set" || fields[1] != Area || fields[2] != Beacon)
                throw new ArgumentException("wrong_placement");
            var values = fields.Skip(3).Select(v => float.Parse(v, System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            var position = new Vector3(values[0], values[1], values[2]);
            if (values.Any(v => float.IsNaN(v) || float.IsInfinity(v)) || Vector3.Distance(position, Post) > 40 ||
                Mathf.Abs(values[3]) > 360 || values[4] < .1f || values[4] > 4)
                throw new ArgumentException("invalid_pose");
            if (!beaconPreview) {
                beaconPreview = UnityEngine.Object.Instantiate(beacon);
                beaconPreview.name = Beacon + ".Preview";
                SceneManager.MoveGameObjectToScene(beaconPreview, beacon.scene);
                beacon.SetActive(false);
            }
            beaconPreview.transform.SetPositionAndRotation(position, Quaternion.Euler(0, values[3], 0));
            beaconPreview.transform.localScale = Vector3.one * values[4];
        }
        var t = (beaconPreview ? beaconPreview : beacon).transform;
        var p = t.position;
        var scale = t.localScale.x;
        var radius = .61f * scale;
        var overlap = Physics.CheckBox(p + Vector3.up * (.75f * scale),
            new Vector3(.425f,.67f,.425f) * scale, t.rotation, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
        // Check the straight approach from the hero to the sentry's post.
        var along = Post - hero;
        var nearest = hero + along * Mathf.Clamp01(Vector3.Dot(p - hero, along) / Mathf.Max(.001f, along.sqrMagnitude));
        var blocksApproach = Vector3.Distance(p, nearest) < radius + .45f;
        var approach = p + (hero - p).normalized * (radius + .65f);
        var node = Kingmaker.View.ObstacleAnalyzer.GetNearestNode(approach);
        var start = Kingmaker.View.ObstacleAnalyzer.GetNearestNode(hero);
        var reachable = node.node != null && start.node != null && Vector3.Distance(node.position, approach) < .6f &&
            Pathfinding.PathUtilities.IsPathPossible(start.node, node.node);
        return Newtonsoft.Json.JsonConvert.SerializeObject(new {
            area = Area, key = Beacon, pose = new[] {p.x,p.y,p.z,t.eulerAngles.y,scale},
            preview = beaconPreview != null, overlap, blocksApproach, reachable,
            hero = new[] {hero.x,hero.y,hero.z}
        });
    }

    static void PlaceBeacon()
    {
        if (beacon || !RoomInstalled || Game.Instance.CurrentlyLoadedArea.AssetGuid.ToString() != Area) return;
        var path = Path.Combine(mod.Path, "pfkitbeacon.assets");
        if (!File.Exists(path)) return;
        var scene = SceneManager.GetSceneByName("Prologue_Caves_1_Static");
        if (!scene.isLoaded) throw new InvalidOperationException("missing_cave_scene");
        var roots = scene.GetRootGameObjects();
        if (roots.Any(o => o.name == Beacon)) throw new InvalidOperationException("beacon_conflict");
        var stone = UnityEngine.Resources.FindObjectsOfTypeAll<Material>()
            .Where(m => m.shader && m.shader.name == "Owlcat/Lit" && m.shader.isSupported)
            .OrderByDescending(m => m.name.IndexOf("rock", StringComparison.OrdinalIgnoreCase) >= 0).First();
        decorBundle = AssetBundle.LoadFromFile(path);
        if (!decorBundle) throw new InvalidOperationException("missing_beacon_bundle");
        var prefab = decorBundle.LoadAsset<GameObject>("Assets/CaveBeacon.prefab");
        beacon = UnityEngine.Object.Instantiate(prefab, Post + Vector3.left * 1.5f, Quaternion.Euler(0, 30, 0));
        beacon.name = Beacon;
        SceneManager.MoveGameObjectToScene(beacon, scene);
        foreach (var mesh in beacon.GetComponentsInChildren<MeshRenderer>()) mesh.sharedMaterial = stone;
        SceneManager.sceneUnloaded += ReleaseBeacon;
        void ReleaseBeacon(Scene unloaded)
        {
            if (unloaded.handle != scene.handle) return;
            SceneManager.sceneUnloaded -= ReleaseBeacon;
            decorBundle.Unload(true);
            decorBundle = null;
            beacon = null;
            beaconPreview = null;
        }
    }
}
