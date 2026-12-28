using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class RoomBuild
{
    public static void Build()
    {
        const string path = "Assets/PfKitRoom21.unity";
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var root = new GameObject("PfKitRoom21");
        foreach (string point in new[] { "Entry", "Exit" }) {
            var marker = new GameObject(point);
            marker.transform.parent = root.transform;
            marker.transform.position = new Vector3(point == "Entry" ? -3 : 3, 0, 0);
        }
        var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
        floor.name = "Floor";
        floor.transform.parent = root.transform;
        floor.transform.position = Vector3.down * .25f;
        floor.transform.localScale = new Vector3(12,.5f,8);
        var light = new GameObject("RoomLight").AddComponent<Light>();
        light.transform.parent = root.transform;
        light.type = LightType.Directional;
        light.transform.rotation = Quaternion.Euler(55, -35, 0);
        if (!EditorSceneManager.SaveScene(scene,path)) throw new Exception("scene save failed");
        Directory.CreateDirectory("Bundles");
        var build = new AssetBundleBuild { assetBundleName="pfkitroom21.scenes", assetNames=new[]{path} };
        var lamp = new GameObject("CaveBeacon");
        void Stone(string name, float y, float width, float height) {
            var block = GameObject.CreatePrimitive(PrimitiveType.Cube);
            UnityEngine.Object.DestroyImmediate(block.GetComponent<Collider>());
            block.name = name;
            block.transform.parent = lamp.transform;
            block.transform.localPosition = Vector3.up * y;
            block.transform.localScale = new Vector3(width, height, width);
        }
        Stone("Foot", .1f, .85f, .2f);
        Stone("Shaft", .65f, .42f, .9f);
        Stone("Rim", 1.2f, .72f, .2f);
        Stone("Cap", 1.36f, .56f, .12f);
        var glow = new GameObject("Ember").AddComponent<Light>();
        glow.transform.parent = lamp.transform;
        glow.transform.localPosition = Vector3.up * 1.75f;
        glow.type = LightType.Point;
        glow.color = new Color(1f,.48f,.16f);
        glow.range = 4;
        glow.intensity = 2;
        const string prefab = "Assets/CaveBeacon.prefab";
        if (!PrefabUtility.SaveAsPrefabAsset(lamp, prefab)) throw new Exception("beacon save failed");
        var decor = new AssetBundleBuild { assetBundleName="pfkitbeacon.assets", assetNames=new[]{prefab} };
        if (!BuildPipeline.BuildAssetBundles("Bundles",new[]{build,decor},BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))
            throw new Exception("scene bundle failed");
        var bundle = AssetBundle.LoadFromFile(Path.GetFullPath("Bundles/" + build.assetBundleName));
        if (!bundle) throw new Exception("Editor cannot load room bundle");
        try {
            var paths = bundle.GetAllScenePaths();
            if (paths.Length != 1 || paths[0] != path)
                throw new Exception("Unexpected room paths: " + string.Join(", ", paths));
        } finally {
            bundle.Unload(true);
        }
        Debug.Log("ROOM_OK " + Application.unityVersion);
    }
}
