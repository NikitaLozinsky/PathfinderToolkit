using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.View.Equipment;
using Newtonsoft.Json.Linq;
using UnityEngine;
using Object = UnityEngine.Object;

namespace CompanionMod;

public static partial class Entry
{
    static AssetBundle models;
    static JToken Assets => Content["assets"];
    static readonly Dictionary<string, Material> surfaces = new();
    static readonly List<Wear> wearing = new();
    static Transform equippedView;
    static GameObject equippedWeapon;
    static SkinnedMeshRenderer equippedBody;
    static Mesh equippedMesh;
    static string armor;

    static Vector3 Point(JToken value) => value == null ? Vector3.zero :
        new Vector3((float)value[0], (float)value[1], (float)value[2]);

    static T ModelAsset<T>(string name) where T : Object
    {
        var file = mod.Info.Id.ToLowerInvariant() + ".models";
        if (!models) models = AssetBundle.LoadFromFile(Path.Combine(mod.Path, "Bundles", file));
        if (!models) throw new IOException("Cannot open " + file);
        var asset = models.LoadAsset<T>(name.ToLowerInvariant());
        return asset ? asset : throw new InvalidDataException("Missing asset " + name);
    }

    static Material Surface(string key, Material source)
    {
        var slot = source.name;
        var id = key + "/" + slot;
        if (surfaces.TryGetValue(id, out var cached)) return cached;
        var config = Assets["models"][key]["materials"]?[slot];
        var shader = LitShader();
        Color Read(string name, Color fallback) =>
            ColorUtility.TryParseHtmlString((string)config?[name] ?? "", out var value) ? value : fallback;
        var tint = Read("color", source.HasProperty("_Color") ? source.color : Color.white);
        var texture = (string)config?["texture"];
        var map = texture == null ? Texture2D.whiteTexture : ModelAsset<Texture2D>("textures/" + texture);
        return MakeSurface(id, shader, tint, map, config, Read("emission", Color.black));
    }

    static Shader LitShader()
    {
        var shader = Shader.Find("Owlcat/Lit");
        if (!shader || !shader.isSupported)
            shader = Resources.FindObjectsOfTypeAll<Material>().Select(m => m.shader)
                .First(s => s && s.isSupported && s.name == "Owlcat/Lit");
        return shader;
    }

    static Material Solid(Color tint)
    {
        string id = "solid:" + ColorUtility.ToHtmlStringRGB(tint);
        if (surfaces.TryGetValue(id, out var known)) return known;
        return MakeSurface(id, LitShader(), tint, Texture2D.whiteTexture, null, Color.black);
    }

    static Material MakeSurface(string id, Shader shader, Color tint, Texture2D map, JToken config, Color emission)
    {
        var mat = new Material(shader) { name = InternalName(id) };
        foreach (var property in new[] {"_Color","_BaseColor"}) if (mat.HasProperty(property)) mat.SetColor(property, tint);
        foreach (var property in new[] {"_MainTex","_BaseMap"}) if (mat.HasProperty(property)) mat.SetTexture(property, map);
        if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", (float?)config?["metallic"] ?? .05f);
        if (mat.HasProperty("_Roughness")) mat.SetFloat("_Roughness", 1 - ((float?)config?["smoothness"] ?? .25f));
        if (config?["emission"] != null && mat.HasProperty("_EmissionColor"))
        {
            mat.SetColor("_EmissionColor", emission);
            mat.EnableKeyword("_EMISSION");
        }
        surfaces[id] = mat;
        return mat;
    }

    static GameObject CreateModel(string key, Transform parent)
    {
        var spec = Assets["models"][key];
        var model = Object.Instantiate(ModelAsset<GameObject>("models/" + key), parent, false);
        try
        {
            model.name = InternalName(key);
            model.transform.localRotation = Quaternion.Euler(Point(spec["rotation"])) * model.transform.localRotation;
            foreach (var anim in model.GetComponentsInChildren<Animator>(true)) anim.enabled = false;
            foreach (var renderer in model.GetComponentsInChildren<Renderer>(true))
            {
                renderer.name = model.name;
                renderer.sharedMaterials = renderer.sharedMaterials.Select(s => Surface(key, s)).ToArray();
                if ((string)spec["collider"] == "box") renderer.gameObject.AddComponent<BoxCollider>();
                if ((string)spec["collider"] == "mesh")
                    renderer.gameObject.AddComponent<MeshCollider>().sharedMesh = renderer.GetComponent<MeshFilter>().sharedMesh;
            }
            return model;
        }
        catch { Object.Destroy(model); throw; }
    }

    // These objects and meshes belong to the view. Never edit the blueprint, an imported mesh or a shared material.
    sealed class Wear : MonoBehaviour
    {
        internal readonly List<Mesh> meshes = new();
        internal Renderer[] replaced = Array.Empty<Renderer>();
        internal Renderer[] custom = Array.Empty<Renderer>();
        internal bool[] previous = Array.Empty<bool>();
        internal bool weapon;
        internal UnitViewHandSlotData slot;
        internal Vector3 grip, offset;
        internal Quaternion drawn, stored;
        internal Transform actor;
        internal void LateUpdate()
        {
            if (!weapon || replaced.Length == 0) return;
            if (slot != null && actor && transform.parent)
            {
                // Offset is relative to the actor. The weapon sockets on the back and in hand have different axes.
                transform.localPosition = slot.IsInHand ? grip :
                    grip + transform.parent.InverseTransformVector(actor.TransformVector(offset));
                transform.localRotation = slot.IsInHand ? drawn : stored;
            }
            bool visible = replaced.Any(r => r && r.enabled && r.gameObject.activeInHierarchy);
            foreach (var renderer in custom) if (renderer) renderer.enabled = visible;
        }
        public void Restore()
        {
            for (int i = 0; i < previous.Length; i++)
                if (replaced[i]) replaced[i].forceRenderingOff = previous[i];
            previous = Array.Empty<bool>();
        }
        void OnDestroy()
        {
            Restore();
            foreach (var mesh in meshes) if (mesh) Object.Destroy(mesh);
        }
    }

    static void Bind(Wear wear, string key, SkinnedMeshRenderer body, SkinnedMeshRenderer part)
    {
        var source = body.bones;
        var rest = body.sharedMesh.bindposes;
        var names = Assets["models"][key]["bones"];
        var map = part.bones.Select(bone => {
            var name = (string)names?[bone.name] ?? bone.name;
            int index = Array.FindIndex(source, t => t && t.name == name);
            if (index < 0 || index >= rest.Length) throw new InvalidDataException(key + ": missing host bone " + name);
            return index;
        }).ToArray();
        var mesh = Object.Instantiate(part.sharedMesh);
        wear.meshes.Add(mesh);
        mesh.name = InternalName(key);
        // Transform into the host's bind space, independent of the animation playing when the area loaded.
        var offset = body.transform.worldToLocalMatrix * part.transform.localToWorldMatrix;
        mesh.bindposes = map.Select(i => rest[i] * offset).ToArray();
        part.sharedMesh = mesh;
        part.bones = map.Select(i => source[i]).ToArray();
        part.rootBone = body.rootBone;
        part.localBounds = new Bounds(Vector3.zero, Vector3.one * 4);
    }

    static void UpdateLook(UnitEntityData actor)
    {
        if (Assets?["wear"] is not JArray choices || choices.Count == 0) return;
        try
        {
            var view = actor?.View;
            var root = view && actor.IsInGame ? view.transform : null;
            var hand = root ? view.HandsEquipment?.GetSelectedWeaponSet()?.MainHand : null;
            var weapon = hand?.VisualModel;
            var suit = root ? actor.Body.Armor.MaybeItem?.Blueprint.AssetGuid.ToString() : null;
            // Character rebuilds (e.g. a new outfit) can replace the body without changing the armor blueprint.
            if (ReferenceEquals(root, equippedView) && ReferenceEquals(weapon, equippedWeapon) && armor == suit &&
                (!root || equippedBody && equippedMesh && equippedBody.sharedMesh == equippedMesh)) return;
            foreach (var wear in wearing)
                if (wear) { wear.Restore(); wear.gameObject.SetActive(false); Object.Destroy(wear.gameObject); }
            wearing.Clear();
            equippedView = root;
            equippedWeapon = weapon;
            armor = suit;
            equippedBody = root ? root.GetComponentsInChildren<SkinnedMeshRenderer>()
                .OrderByDescending(s => s.bones.Length).FirstOrDefault() : null;
            var body = equippedBody;
            equippedMesh = body ? body.sharedMesh : null;
            if (!equippedMesh) return;
            foreach (var choice in choices)
            {
                string model = (string)choice["model"], socket = (string)choice["socket"], item = (string)choice["item"];
                bool bow = socket == "weapon";
                if (bow && (!weapon || hand.VisibleItem?.Blueprint.AssetGuid.ToString() != item)) continue;
                if (!bow && item != null && item != suit) continue;
                Transform target = bow ? weapon.transform : socket == "skin" ? root :
                    root.GetComponentsInChildren<Transform>(true).SingleOrDefault(t => t.name == socket);
                if (!target) throw new InvalidDataException("Missing socket " + socket);
                var originals = bow ? weapon.GetComponentsInChildren<Renderer>(true) : new Renderer[] { body };
                var anchor = new GameObject(InternalName("Wear_" + model));
                anchor.transform.SetParent(target, false);
                anchor.transform.localPosition = Point(choice["position"]);
                anchor.transform.localRotation = Quaternion.Euler(Point(choice["rotation"]));
                var layer = anchor.AddComponent<Wear>();
                try
                {
                    var modelRoot = CreateModel(model, anchor.transform);
                    foreach (var tr in modelRoot.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = body.gameObject.layer;
                    foreach (var skin in modelRoot.GetComponentsInChildren<SkinnedMeshRenderer>(true)) Bind(layer, model, body, skin);
                    layer.custom = modelRoot.GetComponentsInChildren<Renderer>(true);
                    layer.weapon = bow;
                    if (bow && choice["sheathed"] is JObject stowed)
                    {
                        layer.slot = hand;
                        layer.actor = root;
                        layer.grip = anchor.transform.localPosition;
                        layer.drawn = anchor.transform.localRotation;
                        layer.offset = Point(stowed["offset"]);
                        layer.stored = stowed["rotation"] != null ? Quaternion.Euler(Point(stowed["rotation"])) : layer.drawn;
                    }
                    layer.replaced = originals;
                    if ((bool?)choice["replace"] == true)
                    {
                        layer.previous = originals.Select(r => r.forceRenderingOff).ToArray();
                        foreach (var r in originals) r.forceRenderingOff = true;
                    }
                    layer.LateUpdate();
                    wearing.Add(layer);
                    Report("wear." + model, "applied", socket);
                }
                catch { layer.Restore(); Object.Destroy(anchor); throw; }
            }
        }
        catch (Exception ex) { Report("wear", "failed", ex.ToString()); }
    }
}
