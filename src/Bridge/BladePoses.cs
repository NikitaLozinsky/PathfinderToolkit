using System;
using System.Collections;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Visual.Animation;
using Kingmaker.Visual.Animation.Kingmaker;
using Newtonsoft.Json;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using Kingmaker.ElementsSystem;
using Kingmaker.Items;

namespace PathfinderToolkit;

// Only in a disposable WotR profile. Never issue combat commands or save the equipment change.
internal static class BladePoses
{
    const string Blade = "c82273d736bd4e38a149cde7e2ad71ca";
    static bool started;

    internal static void Start(string root)
    {
        if (started) return;
        var rig = Game.Instance.UI.GetCameraRig();
        var dir = Directory.CreateDirectory(Path.Combine(root, "poses")).FullName;
        started = true;
        rig.StartCoroutine(Guard(dir, Run(dir)));
    }

    static IEnumerator Guard(string dir, IEnumerator run)
    {
        string error = null;
        while (true)
        {
            try { if (!run.MoveNext()) break; }
            catch (Exception ex) { error = ex.ToString(); break; }
            yield return run.Current;
        }
        var path = Path.Combine(dir, "result.json");
        File.WriteAllText(path + ".tmp", JsonConvert.SerializeObject(new { error }));
        File.Move(path + ".tmp", path);
    }

    static IEnumerator Run(string dir)
    {
        var game = Game.Instance;
        var hero = game.Player.MainCharacter.Value;
        var item = hero.Body.PrimaryHand.MaybeItem;
        if (game.Player.IsInCombat || item?.Blueprint.AssetGuid.ToString() != Blade)
            throw new InvalidOperationException("Expected SingingBlade in primary hand outside combat");
        var other = game.Player.Party.FirstOrDefault(u => u.Gender != hero.Gender && u.View?.HandsEquipment != null && !u.IsPet);
        var rig = game.UI.GetCameraRig();
        var end = new WaitForEndOfFrame();
        game.IsPaused = false;
        foreach (var unit in new[] { other, hero })
        {
            if (unit == null) continue; // The report lists each unavailable pose.
            if (unit != hero)
            {
                // Same scoped test equip as Owlcat WeaponCheckerTask. Leave the hero's item alone.
                using (ContextData<ItemEntity.CanBeEquippedForce>.Request())
                    if (!unit.Body.PrimaryHand.InsertItem(item.Blueprint.CreateEntity()))
                        throw new InvalidOperationException("test_equip_unavailable");
            }
            else
            {
                // Mirror images and blur can mask the actual grip despite a visible renderer.
                foreach (var buff in hero.Buffs.Enumerable.Where(b => b.Active &&
                    (b.Blueprint.AssetGuid.ToString() == "98dc7e7cc6ef59f4abe20c65708ac623" ||
                     b.Blueprint.AssetGuid.ToString() == "dd3ad347240624d46a11a092b4dd4674")).ToArray())
                    buff.Remove();
            }
            var hands = unit.View.HandsEquipment;
            var manager = unit.View.AnimationManager;
            rig.ScrollToImmediately(unit.Position);
            var prefix = unit == hero ? "hero" : "second";
            foreach (var pose in new[] { "belt", "idle", "attack" })
            {
                hands.ForceSwitch(pose != "belt");
                manager.IsInCombat = pose != "belt";
                manager.ActiveMainHandWeaponStyle = hands.ActiveMainHandWeaponStyle;
                UnitAnimationActionHandle attack = null;
                if (pose == "attack")
                {
                    attack = manager.CreateHandle(UnitAnimationType.MainHandAttack);
                    if (attack == null) throw new InvalidOperationException("attack_unavailable");
                    attack.AttackWeaponStyle = hands.ActiveMainHandWeaponStyle;
                    attack.SpeedScale = .35f;
                    manager.Execute(attack);
                }
                var until = Time.realtimeSinceStartup + 15;
                var count = 0;
                for (int i = 0; Time.realtimeSinceStartup < until; i++)
                {
                    yield return end;
                    var active = (attack ?? manager.LocoMotionHandle)?.ActiveAnimation;
                    if (active == null || !active.GetActiveClip()) continue;
                    float phase;
                    if (attack == null)
                    {
                        if (i < 18) continue;
                        if (active is PlayableInfo info && info.Playable.IsPlayableOfType<AnimatorControllerPlayable>())
                        {
                            var controller = (AnimatorControllerPlayable)info.Playable;
                            int layer = Enumerable.Range(0, controller.GetLayerCount()).OrderByDescending(controller.GetLayerWeight).First();
                            if (controller.IsInTransition(layer)) continue;
                            phase = Mathf.Repeat(controller.GetCurrentAnimatorStateInfo(layer).normalizedTime, 1);
                        }
                        else phase = Mathf.Repeat(active.GetTime() / active.GetActiveClip().length, 1);
                    }
                    else
                    {
                        phase = active.GetTime() / active.GetActiveClip().length;
                        if (phase < .22f + count * .23f || phase >= .95f || active.GetWeight() < .4f) continue;
                    }
                    var file = Path.Combine(dir, prefix + "-" + pose + count);
                    string clip = active.GetActiveClip().name;
                    if (!Capture(file, unit, pose, clip, phase, 18))
                        Capture(file, unit, pose, clip, phase, 6);
                    if (++count == (attack == null ? 1 : 3)) break;
                }
                if (count == 0) File.WriteAllText(Path.Combine(dir, prefix + "-" + pose + ".skip"), "no active clip in capture window");
            }
            manager.StopActions(UnitAnimationType.MainHandAttack);
            hands.ForceSwitch(false);
        }
    }


    internal static void Preview(string file, UnitEntityData unit, float angle, string clip = null, float phase = 0)
    {
        if (unit.View?.Pelvis == null || unit.View.HandsEquipment == null)
            throw new InvalidOperationException("missing_humanoid_view");
        if (!Capture(file, unit, "model", clip, phase, 18, angle) && !Capture(file, unit, "model", clip, phase, 6, angle))
            throw new InvalidOperationException("no_visible_geometry");
    }

    // Compare the stock bind pose to the live pose in the same unit-local frame.
    static object SkinInfo(Transform root, SkinnedMeshRenderer skin, Mesh baked)
    {
        float[] Point(Vector3 p) => new[] { p.x, p.y, p.z };
        var bind = skin.sharedMesh.bindposes;
        var local = root.worldToLocalMatrix * skin.transform.localToWorldMatrix;
        var bones = skin.bones.Select((t,i) => new {
            name = t?.name, parent = t?.parent?.name,
            rest = i < bind.Length ? Point((local * bind[i].inverse).MultiplyPoint3x4(Vector3.zero)) : null,
            live = t ? Point(root.InverseTransformPoint(t.position)) : null
        }).ToArray();
        if (baked) baked.RecalculateBounds();
        else baked = skin.sharedMesh;
        return new {
            name = skin.name, mesh = skin.sharedMesh.name, vertices = baked.vertexCount, bones,
            root = skin.rootBone?.name, min = Point(baked.bounds.min), max = Point(baked.bounds.max)
        };
    }

    static object ModelInfo(Transform root, Renderer part, Mesh mesh)
    {
        float[] Vec(Vector3 p) => new[] { p.x, p.y, p.z };
        var local = root.worldToLocalMatrix * part.transform.localToWorldMatrix;
        var box = mesh.bounds;
        return new {
            part.name, center = Vec(local.MultiplyPoint3x4(box.center)),
            x = Vec(local.MultiplyVector(Vector3.right * box.size.x)),
            y = Vec(local.MultiplyVector(Vector3.up * box.size.y)),
            z = Vec(local.MultiplyVector(Vector3.forward * box.size.z)),
            materials = part.sharedMaterials.Select(m => m ? new { m.name, shader = m.shader?.name, supported = m.shader && m.shader.isSupported } : null).ToArray()
        };
    }

    static bool Capture(string file, UnitEntityData unit, string pose, string clip, float phase, int elevation, float? angle = null)
    {
        var hand = unit.View.HandsEquipment.GetSelectedWeaponSet().MainHand;
        var model = hand.VisualModel;
        var mesh = model ? model.GetComponentsInChildren<MeshFilter>().FirstOrDefault(m => m.sharedMesh && m.sharedMesh.name.Contains("SingingBlade")) : null;
        var t = model ? model.transform : null;
        const int width = 1920, height = 1440;
        var world = t ? t.position : unit.Position;
        var pos = mesh && t.parent ? t.parent.InverseTransformPoint(mesh.transform.position) : Vector3.zero;
        // A separate camera renders only the active subject. No UI, particles, party or level geometry.
        var parts = unit.View.GetComponentsInChildren<Renderer>()
            .Where(r => r.enabled && !r.forceRenderingOff && (r is MeshRenderer || r is SkinnedMeshRenderer)
                && r.GetComponentInParent<Kingmaker.View.UnitEntityView>() == unit.View).ToArray();
        const int layer = 30;
        // Keep XZ inside the explored area to avoid the game's fog of war.
        var offset = Vector3.up * elevation;
        var baked = new System.Collections.Generic.List<Mesh>();
        var rigs = new System.Collections.Generic.List<object>();
        var geometry = new System.Collections.Generic.List<object>();
        var weapons = new System.Collections.Generic.List<Renderer>();
        var stage = new GameObject("PfKit_Pose");
        var lights = UnityEngine.Object.FindObjectsOfType<Light>().ToDictionary(l => l, l => l.cullingMask);
        var studio = new GameObject("PfKit_BladeStudio");
        var materials = new System.Collections.Generic.List<Material>();
        Texture2D albedo = null;
        var previous = RenderTexture.active;
        RenderTexture rt = null;
        Texture2D image = null;
        try
        {
            var camera = studio.AddComponent<Camera>();
            camera.enabled = false;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.24f, .27f, .32f);
            camera.nearClipPlane = .1f;
            camera.farClipPlane = 12;
            camera.fieldOfView = 42;
            camera.useOcclusionCulling = false;
            camera.cullingMask = 1 << layer;
            if (angle.HasValue)
            {
                // The stock renderer otherwise applies the current area's depth of field even to a new camera.
                var features = studio.AddComponent<Owlcat.Runtime.Visual.RenderPipeline.OwlcatAdditionalCameraData>();
                features.RenderPostProcessing = false;
                features.AllowDistortion = false;
                features.AllowDecals = false;
                features.AllowIndirectRendering = false;
                features.AllowFog = false;
                features.AllowLighting = true;
                features.Dithering = false;
                features.AllowVfxPreparation = false;
                features.DisableAllFeatures();
            }
            var root = unit.View.transform;
            var center = offset + (angle.HasValue ? unit.View.Pelvis.position : Vector3.MoveTowards(world, unit.View.Pelvis.position, .65f));
            studio.transform.position = angle.HasValue
                ? center + Quaternion.AngleAxis(angle.Value, Vector3.up) * root.forward * 3.4f + Vector3.up * .22f
                : center + root.right * 2.5f + root.forward * 3.1f + Vector3.up * .8f;
            studio.transform.LookAt(center);
            // Freeze only geometry, never clone unit logic, colliders or effect scripts.
            foreach (var source in parts)
            {
                Mesh shape;
                if (source is SkinnedMeshRenderer skin)
                {
                    if (!skin.sharedMesh) continue;
                    shape = new Mesh();
                    baked.Add(shape);
                    skin.BakeMesh(shape);
                    if (angle.HasValue) rigs.Add(SkinInfo(unit.View.transform, skin, shape));
                }
                else shape = source.GetComponent<MeshFilter>()?.sharedMesh;
                if (!shape) continue;
                if (angle.HasValue) geometry.Add(ModelInfo(root, source, shape));
                var copy = new GameObject(source.name) { layer = layer };
                copy.transform.SetParent(stage.transform, false);
                copy.transform.SetPositionAndRotation(source.transform.position + offset, source.transform.rotation);
                copy.transform.localScale = source.transform.lossyScale;
                copy.AddComponent<MeshFilter>().sharedMesh = shape;
                var renderer = copy.AddComponent<MeshRenderer>();
                renderer.sharedMaterials = source.sharedMaterials;
                if (t && source.transform.IsChildOf(t)) weapons.Add(renderer);
            }
            foreach (var l in lights.Keys) l.cullingMask &= ~camera.cullingMask;
            var key = studio.AddComponent<Light>();
            key.type = LightType.Directional;
            key.intensity = angle.HasValue ? 1.15f : 2.5f;
            key.cullingMask = camera.cullingMask;
            rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
            camera.targetTexture = rt;
            camera.Render();
            var screen = camera.WorldToScreenPoint(world + offset);
            RenderTexture.active = rt;
            image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            // Verify that hiding this weapon changes the rendered image (it is not fully occluded).
            var pixels = image.GetPixels32();
            var png = image.EncodeToPNG();
            if (angle.HasValue)
            {
                stage.SetActive(false);
                camera.Render();
                RenderTexture.active = rt;
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                int visible = Difference(pixels, image.GetPixels32());
                if (visible < 1000) return false;
                File.WriteAllBytes(file + ".png", png);
                File.WriteAllText(file + ".json", JsonConvert.SerializeObject(new {
                    instance = unit.UniqueId, studio = true, angle, visible, elevation, frame = Time.frameCount, clip, phase,
                    model = unit.View.name, meshes = parts.Select(p => p.name), skinned = baked.Count, rigs, geometry,
                    hiddenRigs = unit.View.GetComponentsInChildren<SkinnedMeshRenderer>()
                        .Where(s => s.forceRenderingOff && s.sharedMesh)
                        .Select(s => SkinInfo(unit.View.transform, s, null)).ToArray(),
                    voice = unit.OriginalBlueprint.Visual.Barks?.AssetGuid.ToString(), level = unit.Progression.CharacterLevel
                }));
                return true;
            }
            foreach (var renderer in weapons) renderer.enabled = false;
            camera.Render();
            RenderTexture.active = rt;
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            var without = image.GetPixels32();
            int changed = Difference(pixels, without);
            var data = new { weaponPixels = changed, pose, clip, phase, frame = Time.frameCount, gender = unit.Gender.ToString(),
                visible = mesh && weapons.Count > 0, studio = true, elevation, layer, renderers = stage.transform.childCount,
                body = unit.View.name, left = unit.Descriptor.IsLeftHanded, hand.IsInHand, hand.IsMismatched,
                guid = hand.VisibleItem?.Blueprint.AssetGuid.ToString(), model = model?.name, mesh = mesh?.sharedMesh.name,
                bone = t?.parent?.name, attached = t && t.parent == hand.HandTransform,
                position = new[] { pos.x, pos.y, pos.z }, scale = t ? t.lossyScale.x : 0,
                screen = new[] { screen.x, screen.y, screen.z }, width, height,
                zoom = camera.fieldOfView, ambient = RenderSettings.ambientIntensity, intensity = key.intensity };
            File.WriteAllBytes(file + ".png", png);
            File.WriteAllText(file + ".json", JsonConvert.SerializeObject(data));
            // Both renders use the same frozen geometry, camera and lighting.
            var variant = Path.Combine(Path.GetDirectoryName(Path.GetDirectoryName(file)), "variant");
            var input = Path.Combine(variant, "albedo.png");
            if (File.Exists(input))
            {
                var output = Path.Combine(variant, Path.GetFileName(file));
                var meta = Newtonsoft.Json.Linq.JObject.FromObject(data);
                if (pose != "belt")
                {
                    albedo = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                    if (!albedo.LoadImage(File.ReadAllBytes(input)) || albedo.width != 2048 || albedo.height != 1024)
                        throw new InvalidDataException("Invalid albedo");
                    bool bound = false;
                    foreach (var renderer in weapons)
                    {
                        renderer.enabled = true;
                        var copies = renderer.sharedMaterials;
                        for (int i = 0; i < copies.Length; i++)
                        {
                            if (!copies[i] || !copies[i].name.Contains("SingingBlade")) continue;
                            var copy = copies[i] = new Material(copies[i]);
                            materials.Add(copy);
                            foreach (var prop in new[] { "_BaseMap", "_MainTex", "_AlbedoMap" })
                                if (copy.HasProperty(prop)) { copy.SetTexture(prop, albedo); bound = true; }
                        }
                        renderer.sharedMaterials = copies;
                    }
                    if (!bound) throw new InvalidDataException("No SingingBlade albedo slot");
                    camera.Render();
                    RenderTexture.active = rt;
                    image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                    png = image.EncodeToPNG();
                    meta["weaponPixels"] = Difference(image.GetPixels32(), without);
                }
                File.WriteAllBytes(output + ".png", png);
                File.WriteAllText(output + ".json", meta.ToString());
            }
            return changed >= 100;
        }
        finally
        {
            RenderTexture.active = previous;
            foreach (var pair in lights) if (pair.Key) pair.Key.cullingMask = pair.Value;
            UnityEngine.Object.DestroyImmediate(stage);
            foreach (var mat in materials) UnityEngine.Object.DestroyImmediate(mat);
            if (albedo) UnityEngine.Object.DestroyImmediate(albedo);
            foreach (var shape in baked) UnityEngine.Object.DestroyImmediate(shape);
            UnityEngine.Object.DestroyImmediate(studio);
            if (rt) UnityEngine.Object.DestroyImmediate(rt);
            if (image) UnityEngine.Object.DestroyImmediate(image);
        }
    }

    static int Difference(Color32[] pixels, Color32[] without)
    {
        int changed = 0;
        for (int i = 0; i < pixels.Length; i++)
            if (Math.Abs(pixels[i].r - without[i].r) + Math.Abs(pixels[i].g - without[i].g) +
                Math.Abs(pixels[i].b - without[i].b) > 36) changed++;
        return changed;
    }
}
