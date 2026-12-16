using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.BundlesLoading;
using Kingmaker.Modding;
using Kingmaker.SharedTypes;
using UnityEngine;
using UnityEngine.Rendering;

namespace PathfinderToolkit;

internal static class AssetProbe
{
    internal static readonly bool Enabled = Array.Exists(
        Environment.GetCommandLineArgs(),
        a => string.Equals(a, "-pfassets", StringComparison.Ordinal));

    internal static bool IsAssetCommand(string cmd) => cmd == "asset_probe";

    internal static void Observe(Wire r, string arg)
    {
        if (!IsAssetCommand(r.command)) return;
        if (!Enabled)
        {
            r.state = "blocked";
            r.reason = "assets_disabled";
            return;
        }

        var parts = (arg ?? "").Split('|');
        string mode = parts.Length > 0 ? parts[0].Trim() : "";
        r.assetMode = mode;

        try
        {
            if (mode == "bundle")
            {
                if (parts.Length < 3) { Fail(r, "invalid_bundle_arg"); return; }
                ProbeBundle(r, parts[1].Trim(), parts[2].Trim(), parts.Length > 3 ? parts[3].Trim() : "");
            }
            else if (mode == "obj")
            {
                if (parts.Length < 2) { Fail(r, "invalid_obj_arg"); return; }
                ProbeObj(r, parts[1].Trim(), parts.Length > 2 ? parts[2].Trim() : "", parts.Length > 3 ? parts[3].Trim() : "");
            }
            else if (mode == "resource" || mode == "scene" || mode == "missing_texture")
            {
                if (mode != "resource" && (!r.isolated || r.state != "area_ready" || r.tokenCount != 1))
                { Fail(r, "token_area_required"); return; }
                if (parts.Length < 4) { Fail(r, "invalid_resource_arg"); return; }
                ProbeResource(r, parts[1].Trim(), parts[2].Trim(), parts[3].Trim(), parts.Length > 4 ? parts[4].Trim() : "");
            }
            else
            {
                Fail(r, "unknown_asset_mode");
            }
        }
        catch (Exception ex)
        {
            r.assetOk = false;
            r.assetDetail = ex.GetType().Name + ": " + ex.Message;
            r.state = "failed";
            r.reason = "asset_probe_exception";
        }
    }

    private static void Fail(Wire r, string reason)
    {
        r.assetOk = false;
        r.state = "blocked";
        r.reason = reason;
    }

    private static void ProbeBundle(Wire r, string bundlePath, string assetGuid, string snapshotPath)
    {
        r.assetGuid = assetGuid;
        if (!File.Exists(bundlePath)) { Fail(r, "bundle_missing"); return; }

        AssetBundle bundle = null;
        GameObject instance = null;
        try
        {
            bundle = AssetBundle.LoadFromFile(bundlePath);
            if (bundle == null)
            {
                r.assetOk = false;
                r.assetDetail = "AssetBundle.LoadFromFile returned null";
                return;
            }

            var matContainer = bundle.LoadAllAssets<OwlcatModificationMaterialsInBundleAsset>().FirstOrDefault();
            int patchedMats = 0;
            if (matContainer?.Materials != null)
            {
                patchedMats = PatchShadersFromLoadedShadersBundle(matContainer.Materials);
            }

            var prefab = bundle.LoadAsset<GameObject>(assetGuid);
            if (prefab == null)
            {
                var names = bundle.GetAllAssetNames();
                r.assetOk = false;
                r.assetDetail = "LoadAsset<GameObject> returned null; allAssets=[" + string.Join(",", names) + "]";
                return;
            }

            instance = UnityEngine.Object.Instantiate(prefab);
            instance.name = "PfKit_BundleProbe";
            // Patch renderer materials as fallback if bundle did not include MaterialsInBundle asset
            var renderers = instance.GetComponentsInChildren<MeshRenderer>(true);
            foreach (var mr in renderers)
            {
                if (mr.sharedMaterials != null)
                    PatchShadersFromLoadedShadersBundle(mr.sharedMaterials);
            }

            InspectAndSnapshot(r, instance, snapshotPath, $"patchedMats={patchedMats};allAssets={bundle.GetAllAssetNames().Length}");
        }
        finally
        {
            if (instance != null) UnityEngine.Object.DestroyImmediate(instance);
            if (bundle != null) bundle.Unload(true);
        }
    }

    private static void ProbeObj(Wire r, string objPath, string texturePath, string snapshotPath)
    {
        r.assetGuid = Path.GetFileName(objPath);
        if (!File.Exists(objPath)) { Fail(r, "obj_missing"); return; }

        GameObject go = null;
        Mesh mesh = null;
        Material mat = null;
        Texture2D tex = null;
        try
        {
            mesh = ParseObj(objPath);
            if (mesh == null) { r.assetOk = false; r.assetDetail = "OBJ parse returned null"; return; }

            var shader = FindGameShader("Owlcat/Lit") ?? Shader.Find("Standard");
            mat = new Material(shader) { name = "PfKit_ObjProbeMat" };
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", new Color(0.85f, 0.65f, 0.2f, 1f));
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", new Color(0.85f, 0.65f, 0.2f, 1f));
            if (mat.HasProperty("_Roughness")) mat.SetFloat("_Roughness", 0.35f);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 0.7f);

            if (!string.IsNullOrEmpty(texturePath) && File.Exists(texturePath))
            {
                tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                if (tex.LoadImage(File.ReadAllBytes(texturePath)))
                {
                    if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", tex);
                    if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", tex);
                }
            }

            go = new GameObject("PfKit_ObjProbe");
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = mat;

            InspectAndSnapshot(r, go, snapshotPath, "source=runtime_obj");
        }
        finally
        {
            if (go != null) UnityEngine.Object.DestroyImmediate(go);
            if (mesh != null) UnityEngine.Object.DestroyImmediate(mesh);
            if (mat != null) UnityEngine.Object.DestroyImmediate(mat);
            if (tex != null) UnityEngine.Object.DestroyImmediate(tex);
        }
    }

    private static void ProbeResource(Wire r, string prefabAssetGuid, string tokenBpGuid, string vanillaBpGuid, string snapshotPath)
    {
        var appliedMods = OwlcatModificationsManager.Instance?.AppliedModifications?
            .Select(m => m?.Manifest?.UniqueName ?? "<null>").ToArray() ?? Array.Empty<string>();
        var tokenBp = ResourcesLibrary.TryGetBlueprint<BlueprintItem>(tokenBpGuid);
        var vanillaBp = ResourcesLibrary.TryGetBlueprint<BlueprintItem>(vanillaBpGuid);

        // If tokenBp carries a BlueprintComponent with a PrefabLink (TokenVisualComponent), verify its AssetId matches!
        string componentPrefabId = null;
        if (tokenBp?.ComponentsArray != null)
        {
            foreach (var c in tokenBp.ComponentsArray)
            {
                if (c == null) continue;
                var pfField = c.GetType().GetField("Prefab");
                var pfObj = pfField?.GetValue(c) as Kingmaker.ResourceLinks.WeakResourceLink;
                if (pfObj != null && !string.IsNullOrEmpty(pfObj.AssetId))
                {
                    componentPrefabId = pfObj.AssetId;
                    break;
                }
            }
        }
        string resolveGuid = !string.IsNullOrEmpty(prefabAssetGuid) ? prefabAssetGuid : componentPrefabId;
        r.assetGuid = resolveGuid;
        string bundleName = !string.IsNullOrEmpty(resolveGuid)
            ? OwlcatModificationsManager.Instance?.GetBundleNameForAsset(resolveGuid)
            : null;
        var owner = bundleName == null ? null : OwlcatModificationsManager.Instance.AppliedModifications
            .FirstOrDefault(m => m.GetBundleNameForAsset(resolveGuid) == bundleName);
        if (owner != null && !owner.Bundles.Contains(bundleName))
        {
            Fail(r, "bundle_missing");
            r.assetDetail = $"Отсутствует {owner.Manifest.UniqueName}/Bundles/{bundleName} ({resolveGuid}). Восстановите пакет и перезапустите игру.";
            return;
        }

        var prefab = !string.IsNullOrEmpty(resolveGuid)
            ? ResourcesLibrary.TryGetResource<GameObject>(resolveGuid, ignorePreloadWarning: true)
            : null;

        string bpInfo = $"appliedMods=[{string.Join(",", appliedMods)}];bundle={bundleName ?? "<null>"};" +
            $"componentPrefab={componentPrefabId ?? "<null>"};" +
            $"tokenBp={(tokenBp != null ? tokenBp.name : "<null>")};" +
            $"tokenIcon={(tokenBp?.Icon != null ? $"{tokenBp.Icon.name}:{tokenBp.Icon.texture?.width}x{tokenBp.Icon.texture?.height}" : "<null>")};" +
            $"vanillaBp={(vanillaBp != null ? vanillaBp.name : "<null>")};" +
            $"vanillaIcon={(vanillaBp?.Icon != null ? $"{vanillaBp.Icon.name}:{vanillaBp.Icon.texture?.width}x{vanillaBp.Icon.texture?.height}" : "<null>")};" +
            $"sameIcon={ReferenceEquals(tokenBp?.Icon, vanillaBp?.Icon)}";

        if (prefab == null)
        {
            r.assetOk = false;
            r.assetDetail = "ResourcesLibrary.TryGetResource returned null;" + bpInfo;
            return;
        }

        GameObject instance = null;
        try
        {
            instance = UnityEngine.Object.Instantiate(prefab);
            instance.name = "PfKit_ResourceProbe";
            var mr = instance.GetComponentInChildren<MeshRenderer>(true);
            if (r.assetMode == "missing_texture" && mr != null)
            {
                var copy = new Material(mr.sharedMaterial);
                try
                {
                    mr.sharedMaterial = copy;
                    copy.SetTexture("_BaseMap", null);
                    CheckTexture(r, mr);
                }
                finally { UnityEngine.Object.DestroyImmediate(copy); }
                return;
            }
            var baseMap = CheckTexture(r, mr);
            if (baseMap == null) return;
            bpInfo += $";baseMap={baseMap.name}:{baseMap.width}x{baseMap.height}";
            InspectAndSnapshot(r, instance, snapshotPath, bpInfo);
        }
        finally
        {
            if (instance != null) UnityEngine.Object.DestroyImmediate(instance);
        }
    }

    private static Texture CheckTexture(Wire r, MeshRenderer mr)
    {
        var baseMap = mr?.sharedMaterial != null && mr.sharedMaterial.HasProperty("_BaseMap")
                ? mr.sharedMaterial.GetTexture("_BaseMap")
                : null;
        if (baseMap == null) Fail(r, "missing_base_map");
        return baseMap;
    }

    private static void InspectAndSnapshot(Wire r, GameObject instance, string snapshotPath, string extraDetail)
    {
        var filters = instance.GetComponentsInChildren<MeshFilter>(true);
        var renderers = instance.GetComponentsInChildren<MeshRenderer>(true);
        int triangles = 0;
        Bounds combined = new Bounds(Vector3.zero, Vector3.zero);
        bool hasBounds = false;
        foreach (var mf in filters)
        {
            if (mf.sharedMesh == null) continue;
            for (int s = 0; s < mf.sharedMesh.subMeshCount; s++)
                triangles += (int)(mf.sharedMesh.GetIndexCount(s) / 3);
            if (!hasBounds) { combined = mf.sharedMesh.bounds; hasBounds = true; }
            else combined.Encapsulate(mf.sharedMesh.bounds);
        }

        var firstMat = renderers.SelectMany(mr => mr.sharedMaterials ?? Array.Empty<Material>())
            .FirstOrDefault(m => m != null);
        string shaderName = firstMat?.shader != null ? firstMat.shader.name : "<null>";
        bool shaderSupported = firstMat?.shader != null && firstMat.shader.isSupported &&
            !string.Equals(shaderName, "Hidden/InternalErrorShader", StringComparison.OrdinalIgnoreCase);

        r.assetName = instance.name;
        r.assetTriangles = triangles;
        r.assetShader = shaderName;
        r.assetShaderSupported = shaderSupported;
        r.assetBounds = string.Format(CultureInfo.InvariantCulture, "{0:F3}x{1:F3}x{2:F3}", combined.size.x, combined.size.y, combined.size.z);

        string snapInfo = "";
        if (!string.IsNullOrEmpty(snapshotPath))
        {
            snapInfo = RenderSnapshot(instance, combined, snapshotPath, r.assetMode == "scene");
            r.assetSnapshot = snapshotPath;
        }

        r.assetOk = triangles > 0 && shaderSupported;
        r.assetDetail = string.IsNullOrEmpty(snapInfo) ? extraDetail : (extraDetail + ";" + snapInfo);
    }

    private static string RenderSnapshot(GameObject instance, Bounds meshBounds, string snapshotPath, bool scene)
    {
        const int layer = 30;
        int size = scene ? 1024 : 512;
        var origin = scene ? Kingmaker.Game.Instance.Player.MainCharacter.Value.Position + new Vector3(0, .35f, -.75f)
                           : new Vector3(0f, -500f, 0f);
        instance.transform.position = origin - meshBounds.center;
        // Tilt flat XZ medallions toward camera so front face (+Y in Unity) is clearly visible
        instance.transform.rotation = meshBounds.size.y < meshBounds.size.z * 0.5f
            ? Quaternion.Euler(-72f, 0f, -8f)
            : Quaternion.Euler(20f, -35f, 0f);
        if (!scene) foreach (var tr in instance.GetComponentsInChildren<Transform>(true))
            tr.gameObject.layer = layer;

        GameObject camGo = null;
        GameObject lightGo = null;
        GameObject reference = null;
        RenderTexture rt = null;
        Texture2D tex = null;
        var prevRt = RenderTexture.active;
        try
        {
            float extent = Mathf.Max(0.1f, meshBounds.extents.magnitude);
            camGo = new GameObject("PfKit_ProbeCam");
            var cam = camGo.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.11f, 0.13f, 0.18f, 1f);
            cam.cullingMask = scene ? ~0 : 1 << layer;
            cam.nearClipPlane = 0.01f;
            cam.farClipPlane = 50f;
            cam.fieldOfView = 32f;
            camGo.transform.position = origin + new Vector3(0f, extent * 0.6f, -extent * 2.8f);
            if (scene)
            {
                reference = UnityEngine.Object.Instantiate(instance);
                instance.transform.position = origin + Vector3.left * .145f;
                reference.transform.position = origin + Vector3.right * .145f;
                instance.transform.rotation = Quaternion.identity;
                reference.transform.rotation = Quaternion.Euler(0, 0, 180);
                camGo.transform.position = origin + new Vector3(0, 1.05f, -.42f);
            }
            camGo.transform.LookAt(origin);

            // Enable gentle emission fallback on probe materials if directional light is culled by Owlcat deferred pipeline
            lightGo = new GameObject("PfKit_ProbeLight");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 2.5f;
            light.color = Color.white;
            light.cullingMask = ~0;
            lightGo.transform.rotation = Quaternion.Euler(45f, -30f, 0f);

            rt = new RenderTexture(size, size, 24, RenderTextureFormat.ARGB32);
            cam.targetTexture = rt;
            cam.Render();

            RenderTexture.active = rt;
            tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, size, size), 0, 0);
            tex.Apply();

            var pixels = tex.GetPixels32();
            int nonBg = 0;
            int magenta = 0;
            for (int i = 0; i < pixels.Length; i++)
            {
                var c = pixels[i];
                if (Mathf.Abs(c.r - 28) > 8 || Mathf.Abs(c.g - 33) > 8 || Mathf.Abs(c.b - 46) > 8)
                    nonBg++;
                if (c.r > 220 && c.g < 40 && c.b > 220)
                    magenta++;
            }

            string dir = Path.GetDirectoryName(snapshotPath);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            File.WriteAllBytes(snapshotPath, tex.EncodeToPNG());
            return $"snap={size}x{size},nonBg={nonBg},magenta={magenta}";
        }
        finally
        {
            RenderTexture.active = prevRt;
            if (reference != null) UnityEngine.Object.DestroyImmediate(reference);
            if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
            if (lightGo != null) UnityEngine.Object.DestroyImmediate(lightGo);
            if (rt != null) UnityEngine.Object.DestroyImmediate(rt);
            if (tex != null) UnityEngine.Object.DestroyImmediate(tex);
        }
    }

    private static Shader[] s_CachedGameShaders;

    private static Shader[] GetGameShaders()
    {
        if (s_CachedGameShaders != null && s_CachedGameShaders.Length > 0)
            return s_CachedGameShaders;
        var list = new List<Shader>();
        var svc = BundlesLoadService.Instance;
        if (svc != null)
        {
            var sb = svc.RequestBundle(AssetBundleNames.Shaders);
            if (sb != null)
            {
                list.AddRange(sb.LoadAllAssets<Shader>().Where(s => s != null));
                svc.UnloadBundle(AssetBundleNames.Shaders);
            }
        }
        if (list.Count == 0)
        {
            foreach (var b in AssetBundle.GetAllLoadedAssetBundles())
            {
                if (b == null || b.isStreamedSceneAssetBundle) continue;
                var sh = b.LoadAllAssets<Shader>();
                if (sh != null && sh.Length > 0) list.AddRange(sh.Where(s => s != null));
            }
        }
        s_CachedGameShaders = list.ToArray();
        return s_CachedGameShaders;
    }

    private static Shader FindGameShader(string shaderName)
    {
        var found = GetGameShaders()
            .FirstOrDefault(s => s != null && string.Equals(s.name, shaderName, StringComparison.Ordinal));
        return found ?? Shader.Find(shaderName);
    }

    private static int PatchShadersFromLoadedShadersBundle(IEnumerable<Material> materials)
    {
        var gameShaders = GetGameShaders();
        int patched = 0;
        foreach (var mat in materials)
        {
            if (mat == null || mat.shader == null) continue;
            string name = mat.shader.name;
            var match = gameShaders.FirstOrDefault(s => s != null && s.name == name) ?? Shader.Find(name);
            if (match != null)
            {
                mat.shader = match;
                patched++;
            }
        }
        return patched;
    }

    private static Mesh ParseObj(string path)
    {
        var pos = new List<Vector3>();
        var uvs = new List<Vector2>();
        var norms = new List<Vector3>();
        var outV = new List<Vector3>();
        var outUv = new List<Vector2>();
        var outN = new List<Vector3>();
        var outT = new List<int>();
        var map = new Dictionary<string, int>();
        bool hasUv = false, hasN = false;

        foreach (string raw in File.ReadLines(path))
        {
            var line = raw.Trim();
            if (line.Length < 2 || line[0] == '#') continue;
            var p = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (p[0] == "v" && p.Length >= 4)
                pos.Add(new Vector3(-F(p[1]), F(p[2]), F(p[3])));
            else if (p[0] == "vt" && p.Length >= 3)
                uvs.Add(new Vector2(F(p[1]), F(p[2])));
            else if (p[0] == "vn" && p.Length >= 4)
                norms.Add(new Vector3(-F(p[1]), F(p[2]), F(p[3])));
            else if (p[0] == "f" && p.Length >= 4)
            {
                var idx = new int[p.Length - 1];
                for (int i = 1; i < p.Length; i++)
                {
                    if (!map.TryGetValue(p[i], out int vi))
                    {
                        var sp = p[i].Split('/');
                        int iv = ResolveIdx(sp[0], pos.Count);
                        int ivt = sp.Length > 1 ? ResolveIdx(sp[1], uvs.Count) : -1;
                        int ivn = sp.Length > 2 ? ResolveIdx(sp[2], norms.Count) : -1;
                        vi = outV.Count;
                        map[p[i]] = vi;
                        outV.Add(pos[iv]);
                        if (ivt >= 0 && ivt < uvs.Count) { outUv.Add(uvs[ivt]); hasUv = true; } else outUv.Add(Vector2.zero);
                        if (ivn >= 0 && ivn < norms.Count) { outN.Add(norms[ivn]); hasN = true; } else outN.Add(Vector3.up);
                    }
                    idx[i - 1] = vi;
                }
                for (int i = 1; i + 1 < idx.Length; i++)
                {
                    outT.Add(idx[0]);
                    outT.Add(idx[i + 1]);
                    outT.Add(idx[i]);
                }
            }
        }
        if (outV.Count == 0 || outT.Count == 0) return null;
        var mesh = new Mesh
        {
            name = Path.GetFileNameWithoutExtension(path),
            indexFormat = outV.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16
        };
        mesh.SetVertices(outV);
        if (hasUv) mesh.SetUVs(0, outUv);
        if (hasN) mesh.SetNormals(outN);
        mesh.SetTriangles(outT, 0);
        if (!hasN) mesh.RecalculateNormals();
        if (hasUv) mesh.RecalculateTangents();
        mesh.RecalculateBounds();
        return mesh;
    }

    private static float F(string s) => float.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out var v) ? v : 0f;
    private static int ResolveIdx(string s, int count) => int.TryParse(s, NumberStyles.Integer, CultureInfo.InvariantCulture, out int i) ? (i < 0 ? count + i : i - 1) : -1;
}
