using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

// Unity 2020.3 LTS. A new project per build prevents material search from picking up unrelated files.
public static class CompanionAssets
{
    [Serializable] public class Source
    {
        public string id, file;
        public bool skin, needsUV;
        public float scale;
        public string[] materials;
    }
    [Serializable] public class Job
    {
        public string owner;
        public Source[] models, textures;
        public Room room;
    }
    [Serializable] public class Room
    {
        public string guid;
        public float[] size, entry;
        public Piece[] blocks, lights;
    }
    [Serializable] public class Piece
    {
        public float[] size, position;
        public string color;
        public float range, intensity;
    }

    static void CheckScene(Scene scene, string key, Room room)
    {
        var roots = scene.GetRootGameObjects();
        var anchor = roots.SingleOrDefault(o => o.name == key);
        int count = (room.blocks?.Length ?? 0) + 1;
        if (!anchor || !anchor.transform.Find("Entry") || !anchor.transform.Find("Floor") ||
            anchor.GetComponentsInChildren<BoxCollider>().Length != count ||
            anchor.GetComponentsInChildren<Light>().Length != (room.lights?.Length ?? 0) + 1)
            throw new InvalidDataException("Room hierarchy missing in " + scene.path + " roots " +
                string.Join(",", roots.Select(o => o.name)) + " expected " + count + " boxes");
        Debug.Log("PF_ROOM " + scene.path + " boxes=" + count + " children=" + anchor.transform.childCount);
    }

    [UnityEditor.Callbacks.PostProcessScene]
    static void CheckBuild()
    {
        var scene = SceneManager.GetActiveScene();
        if (!scene.path.EndsWith("room.unity")) return;
        var job = JsonUtility.FromJson<Job>(File.ReadAllText("import.json"));
        CheckScene(scene, job.owner + "room", job.room);
    }

    // Only our own new, prefab-free scene is normalized. Unity assigns fresh random file IDs on SaveScene.
    static void StoreScene(Scene source, string path, string guid)
    {
        var ids = new Dictionary<string, int>();
        void Assign(UnityEngine.Object obj)
        {
            var id = GlobalObjectId.GetGlobalObjectIdSlow(obj).targetObjectId;
            if (id == 0) throw new InvalidDataException("Unserialized object " + obj.name);
            ids.Add(id.ToString(), 100000 + ids.Count);
        }
        foreach (var item in source.GetRootGameObjects().Single().GetComponentsInChildren<Transform>(true)
                     .OrderBy(t => t.name, StringComparer.Ordinal))
        {
            Assign(item.gameObject);
            foreach (var part in item.GetComponents<Component>()) Assign(part);
        }
        var text = File.ReadAllText(source.path).Replace("\r\n", "\n");
        if (!text.StartsWith("%YAML")) throw new InvalidDataException("ForceText required for generated scene");
        var docs = Regex.Split(text, @"(?m)(?=^--- !u!)");
        var sorted = new SortedDictionary<int,string>();
        foreach (var doc in docs.Skip(1))
        {
            var old = Regex.Match(doc, @"^--- !u!\d+ &(\d+)").Groups[1].Value;
            int key = ids.TryGetValue(old, out var id) ? id : int.Parse(old);
            // External asset references have an explicit GUID and must keep their own file IDs.
            sorted.Add(key, Regex.Replace(doc, @"(?m)(^--- !u!\d+ &|fileID: )(\d+)(?=\n|})",
                m => ids.TryGetValue(m.Groups[2].Value, out int local) ? m.Groups[1].Value + local : m.Value));
        }
        if (sorted.Keys.Count(k => k >= 100000) != ids.Count)
            throw new InvalidDataException("Unexpected scene content");
        File.WriteAllText(path, docs[0] + string.Concat(sorted.Values));
        File.WriteAllText(path + ".meta", "fileFormatVersion: 2\nguid: " + guid + "\nDefaultImporter:\n  externalObjects: {}\n");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
    }

    static AssetBundleBuild BuildScene(Job job)
    {
        var room = job.room;
        string name = job.owner + "room";
        string path = "Assets/" + name + ".unity";
        EditorSettings.serializationMode = SerializationMode.ForceText;
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        SceneManager.SetActiveScene(scene);
        var root = new GameObject(name);
        SceneManager.MoveGameObjectToScene(root, scene);
        Vector3 V(float[] p) => new Vector3(p[0], p[1], p[2]);
        GameObject Place(string key, Vector3 at, Vector3? size = null)
        {
            var item = size.HasValue ? GameObject.CreatePrimitive(PrimitiveType.Cube) : new GameObject();
            item.name = key;
            item.transform.SetParent(root.transform, false);
            item.transform.localPosition = at;
            if (size.HasValue) item.transform.localScale = size.Value;
            return item;
        }
        Place("Entry", V(room.entry));
        Place("Floor", Vector3.down * .25f, new Vector3(room.size[0], .5f, room.size[1]));
        int i = 0;
        foreach (var block in room.blocks ?? Array.Empty<Piece>())
            Place("Block" + i++, V(block.position), V(block.size));
        var sun = Place("Sun", Vector3.up * 6).AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.lightmapBakeType = LightmapBakeType.Realtime;
        sun.transform.rotation = Quaternion.Euler(55, -35, 0);
        sun.intensity = .7f;
        i = 0;
        foreach (var light in room.lights ?? Array.Empty<Piece>())
        {
            var lamp = Place("Light" + i++, V(light.position)).AddComponent<Light>();
            lamp.type = LightType.Point;
            lamp.lightmapBakeType = LightmapBakeType.Realtime;
            lamp.range = light.range;
            lamp.intensity = light.intensity;
            if (!ColorUtility.TryParseHtmlString(light.color, out var color)) throw new InvalidDataException("Light color");
            lamp.color = color;
        }
        CheckScene(scene, name, room);
        EditorSceneManager.MarkSceneDirty(scene);
        if (!EditorSceneManager.SaveScene(scene, "Assets/Authoring.unity")) throw new IOException("Cannot save " + path);
        StoreScene(scene, path, room.guid);
        CheckScene(EditorSceneManager.OpenScene(path, OpenSceneMode.Single), name, room);
        return new AssetBundleBuild { assetBundleName = name + ".scenes", assetNames = new[] { path } };
    }

    static void Check(Source source, GameObject model)
    {
        if (!model) throw new InvalidDataException("Missing model " + source.id);
        var slots = new HashSet<string>();
        var bones = new HashSet<string>();
        var meshes = model.GetComponentsInChildren<Renderer>(true);
        if (meshes.Length == 0) throw new InvalidDataException(source.id + ": empty model");
        foreach (var render in meshes)
        {
            var skin = render as SkinnedMeshRenderer;
            var mesh = skin ? skin.sharedMesh : render.GetComponent<MeshFilter>()?.sharedMesh;
            if (!mesh || !mesh.isReadable || mesh.vertexCount == 0 || mesh.triangles.Length == 0 ||
                !(mesh.bounds.size.magnitude > 1e-6f) || float.IsInfinity(mesh.bounds.size.magnitude))
                throw new InvalidDataException(source.id + ": invalid or empty mesh " + render.name);
            if (source.needsUV && mesh.uv.Length != mesh.vertexCount)
                throw new InvalidDataException(source.id + ": missing texture coordinates");
            if ((skin != null) != source.skin) throw new InvalidDataException(source.id + ": wrong skin type");
            if (skin)
            {
                if (skin.bones.Length == 0 || skin.bones.Any(b => !b) || skin.bones.Length != mesh.bindposes.Length ||
                    mesh.boneWeights.Length != mesh.vertexCount || skin.bones.Select(b => b.name).Distinct().Count() != skin.bones.Length)
                    throw new InvalidDataException(source.id + ": invalid imported bones or weights");
                foreach (var bone in skin.bones) bones.Add(bone.name);
            }
            foreach (var slot in render.sharedMaterials)
                if (slot) slots.Add(slot.name);
        }
        var missing = source.materials.Except(slots).ToArray();
        if (missing.Length != 0) throw new InvalidDataException(source.id + ": unknown material " +
            string.Join(", ", missing) + ". Available: " + string.Join(", ", slots));
        Debug.Log("PF_MODEL " + source.id + " materials=" + string.Join(",", slots) + " bones=" + string.Join(",", bones));
    }

    public static void Build()
    {
        var job = JsonUtility.FromJson<Job>(File.ReadAllText("import.json"));
        var sources = new List<string>();
        var names = new List<string>();
        foreach (var model in job.models)
        {
            var path = "Assets/" + model.id + ".fbx";
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            if (!importer) throw new InvalidDataException("FBX import failed: " + path);
            importer.globalScale = model.scale;
            importer.useFileScale = true;
            importer.importAnimation = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.animationType = model.skin ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            importer.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            importer.isReadable = true;
            importer.materialName = ModelImporterMaterialName.BasedOnMaterialName;
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.SaveAndReimport();
            Check(model, AssetDatabase.LoadAssetAtPath<GameObject>(path));
            sources.Add(path);
            names.Add("models/" + model.id.ToLowerInvariant());
        }
        foreach (var image in job.textures)
        {
            var path = "Assets/" + image.file;
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (!importer) throw new InvalidDataException("Texture importer missing " + path);
            importer.textureType = TextureImporterType.Default;
            importer.textureShape = TextureImporterShape.Texture2D;
            importer.sRGBTexture = true;
            importer.SaveAndReimport();
            if (!AssetDatabase.LoadAssetAtPath<Texture2D>(path))
                throw new InvalidDataException("Invalid texture " + image.file + " type=" + AssetDatabase.GetMainAssetTypeAtPath(path));
            sources.Add(path);
            names.Add("textures/" + image.id.ToLowerInvariant());
        }
        var builds = new List<AssetBundleBuild>();
        if (sources.Count != 0) builds.Add(new AssetBundleBuild {
            assetBundleName = job.owner + ".models", assetNames = sources.ToArray(), addressableNames = names.ToArray()
        });
        if (!string.IsNullOrEmpty(job.room?.guid)) builds.Add(BuildScene(job));
        Directory.CreateDirectory("Bundles");
        var options = BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.ChunkBasedCompression
            | BuildAssetBundleOptions.StrictMode | BuildAssetBundleOptions.DeterministicAssetBundle;
        if (!BuildPipeline.BuildAssetBundles("Bundles", builds.ToArray(), options, BuildTarget.StandaloneWindows64))
            throw new InvalidDataException("AssetBundle build failed");
        foreach (var build in builds)
        {
            var pack = AssetBundle.LoadFromFile(Path.GetFullPath("Bundles/" + build.assetBundleName));
            if (!pack) throw new InvalidDataException("Cannot reopen " + build.assetBundleName);
            try
            {
                if (build.assetBundleName.EndsWith(".scenes"))
                {
                    if (!pack.GetAllScenePaths().SequenceEqual(build.assetNames))
                        throw new InvalidDataException("Unexpected scene names");
                    continue;
                }
                foreach (var m in job.models) Check(m, pack.LoadAsset<GameObject>("models/" + m.id.ToLowerInvariant()));
                foreach (var t in job.textures)
                    if (!pack.LoadAsset<Texture2D>("textures/" + t.id.ToLowerInvariant()))
                        throw new InvalidDataException("Missing texture " + t.id);
            }
            finally { pack.Unload(true); }
        }
        Debug.Log("PF_ASSETS_OK " + Application.unityVersion);
    }
}
