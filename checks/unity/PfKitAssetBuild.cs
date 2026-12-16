using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class PfKitAssetBuild
{
    public const string ModName = "PathfinderTokenAssets";
    public const string ModRoot = "Assets/Modifications/" + ModName;
    public const string ContentDir = ModRoot + "/Content";
    public const string ObjPath = ContentDir + "/ExplorerToken.obj";
    public const string AlbedoPath = ContentDir + "/ExplorerToken_Albedo.png";
    public const string MaskPath = ContentDir + "/ExplorerToken_Mask.png";
    public const string IconPath = ContentDir + "/ExplorerToken_Icon.png";
    public const string IconPrefabPath = ContentDir + "/ExplorerToken_Icon.prefab";
    public const string MaterialPath = ContentDir + "/ExplorerToken.mat";
    public const string PrefabPath = ContentDir + "/ExplorerToken.prefab";
    public const string ModAssetPath = ModRoot + "/" + ModName + ".asset";
    public const string ShaderPath = "Assets/RenderPipeline/OwlcatShaders/Shaders/Lit/Lit.shader";

    public const string PrefabGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01";
    public const string MaterialGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b02";
    public const string IconPrefabGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b03";
    public const string AlbedoGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b04";
    public const string MaskGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b05";
    public const string ObjGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b06";
    public const string IconPngGuid = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b07";

    public static void BuildPackage()
    {
        try
        {
            Debug.Log("PFKIT_ASSET_BUILD_START unity=" + Application.unityVersion);

            // 1. Setup Owlcat render pipeline via template ToolsMenu
            var tm = FindType("OwlcatModification.Editor.ToolsMenu");
            var rpMethod = tm?.GetMethod("SetupRenderPipeline", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
            if (rpMethod == null) throw new Exception("ToolsMenu.SetupRenderPipeline not found");
            rpMethod.Invoke(null, null);

            // 2. Configure importers for OBJ (no materials), PBR textures, and UI Sprite icon
            var modelImporter = AssetImporter.GetAtPath(ObjPath) as ModelImporter;
            if (modelImporter == null) throw new Exception("Missing ModelImporter for " + ObjPath);
            modelImporter.materialImportMode = ModelImporterMaterialImportMode.None;
            modelImporter.importNormals = ModelImporterNormals.Import;
            modelImporter.isReadable = true;
            modelImporter.SaveAndReimport();

            ConfigureTexture(AlbedoPath, srgb: true, isSprite: false);
            ConfigureTexture(MaskPath, srgb: false, isSprite: false);
            ConfigureTexture(IconPath, srgb: true, isSprite: true);

            // 3. Create separate Material with Owlcat/Lit + PBR textures, then pin deterministic GUID
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath) ?? Shader.Find("Owlcat/Lit");
            if (shader == null || !shader.isSupported)
                throw new Exception("Owlcat/Lit shader missing or unsupported");

            var albedoTex = AssetDatabase.LoadAssetAtPath<Texture2D>(AlbedoPath);
            var maskTex = AssetDatabase.LoadAssetAtPath<Texture2D>(MaskPath);
            var iconSprite = AssetDatabase.LoadAssetAtPath<Sprite>(IconPath);
            if (albedoTex == null || maskTex == null || iconSprite == null)
                throw new Exception($"Missing imported textures/sprite: albedo={albedoTex != null} mask={maskTex != null} icon={iconSprite != null}");

            var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (mat == null)
            {
                mat = new Material(shader) { name = "ExplorerToken" };
                AssetDatabase.CreateAsset(mat, MaterialPath);
            }
            else
            {
                mat.shader = shader;
            }
            if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", albedoTex);
            if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", albedoTex);
            if (mat.HasProperty("_MasksMap")) mat.SetTexture("_MasksMap", maskTex);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", Color.white);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", Color.white);
            if (mat.HasProperty("_Roughness")) mat.SetFloat("_Roughness", 1.0f);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 1.0f);
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssets();

            PinMetaGuid(MaterialPath, MaterialGuid);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // Reload pinned material before wiring prefab so prefab references the stable MaterialGuid
            mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            var objModel = AssetDatabase.LoadAssetAtPath<GameObject>(ObjPath);
            var mesh = objModel?.GetComponentsInChildren<MeshFilter>(true).Select(f => f.sharedMesh).FirstOrDefault(m => m != null);
            if (mesh == null) throw new Exception("No mesh found in " + ObjPath);

            // 4. Create Prefab & Icon Prefab & pin deterministic GUIDs
            var tempGo = new GameObject("ExplorerToken");
            try
            {
                tempGo.AddComponent<MeshFilter>().sharedMesh = mesh;
                tempGo.AddComponent<MeshRenderer>().sharedMaterial = mat;
                PrefabUtility.SaveAsPrefabAsset(tempGo, PrefabPath);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(tempGo);
            }

            var iconGo = new GameObject("ExplorerToken_Icon");
            try
            {
                iconGo.AddComponent<SpriteRenderer>().sprite = iconSprite;
                PrefabUtility.SaveAsPrefabAsset(iconGo, IconPrefabPath);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(iconGo);
            }
            AssetDatabase.SaveAssets();

            PinMetaGuid(PrefabPath, PrefabGuid);
            PinMetaGuid(IconPrefabPath, IconPrefabGuid);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // Verify pinned GUIDs, mesh metrics, UVs, and material
            string actualPrefabGuid = AssetDatabase.AssetPathToGUID(PrefabPath);
            string actualMatGuid = AssetDatabase.AssetPathToGUID(MaterialPath);
            string actualIconPrefabGuid = AssetDatabase.AssetPathToGUID(IconPrefabPath);
            string actualIconPngGuid = AssetDatabase.AssetPathToGUID(IconPath);
            string actualAlbedoGuid = AssetDatabase.AssetPathToGUID(AlbedoPath);
            string actualMaskGuid = AssetDatabase.AssetPathToGUID(MaskPath);
            string actualObjGuid = AssetDatabase.AssetPathToGUID(ObjPath);

            if (actualPrefabGuid != PrefabGuid || actualMatGuid != MaterialGuid || actualIconPrefabGuid != IconPrefabGuid ||
                actualIconPngGuid != IconPngGuid || actualAlbedoGuid != AlbedoGuid || actualMaskGuid != MaskGuid || actualObjGuid != ObjGuid)
            {
                throw new Exception($"GUID pin mismatch: prefab={actualPrefabGuid} mat={actualMatGuid} iconPrefab={actualIconPrefabGuid} iconPng={actualIconPngGuid} albedo={actualAlbedoGuid} mask={actualMaskGuid} obj={actualObjGuid}");
            }

            var loadedPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
            var pfMesh = loadedPrefab.GetComponent<MeshFilter>().sharedMesh;
            var pfMat = loadedPrefab.GetComponent<MeshRenderer>().sharedMaterial;
            int tris = pfMesh.triangles.Length / 3;
            var sz = pfMesh.bounds.size;
            if (tris < 20 || pfMesh.uv == null || pfMesh.uv.Length != pfMesh.vertexCount || pfMat == null || pfMat.GetTexture("_BaseMap") == null)
                throw new Exception($"Prefab validation failed: tris={tris} uvs={pfMesh.uv?.Length} verts={pfMesh.vertexCount} mat={pfMat?.name}");

            Debug.Log(string.Format(CultureInfo.InvariantCulture,
                "PFKIT_ASSET_VERIFIED unity={0} tris={1} verts={2} uvs={3} size={4:F4}x{5:F4}x{6:F4} shader={7} icon={8}x{9} prefabGuid={10} matGuid={11} iconPrefabGuid={12}",
                Application.unityVersion, tris, pfMesh.vertexCount, pfMesh.uv.Length,
                sz.x, sz.y, sz.z, pfMat.shader.name,
                (int)iconSprite.rect.width, (int)iconSprite.rect.height,
                actualPrefabGuid, actualMatGuid, actualIconPrefabGuid));

            // 5. Build OMM package via official OwlcatModification Builder
            var modType = FindType("OwlcatModification.Editor.Modification");
            var builderType = FindType("OwlcatModification.Editor.Build.Builder");
            if (modType == null || builderType == null) throw new Exception("OwlcatModification.Editor types missing");

            var modAsset = AssetDatabase.LoadAssetAtPath(ModAssetPath, modType);
            if (modAsset == null)
            {
                modAsset = ScriptableObject.CreateInstance(modType);
                var manifestObj = modType.GetField("Manifest").GetValue(modAsset);
                var mt = manifestObj.GetType();
                mt.GetField("UniqueName")?.SetValue(manifestObj, ModName);
                mt.GetField("Version")?.SetValue(manifestObj, "0.1.0");
                mt.GetField("DisplayName")?.SetValue(manifestObj, "PathfinderToken Assets");
                mt.GetField("Description")?.SetValue(manifestObj, "Explorer Token 3D prefab, Owlcat/Lit material and UI icon");
                mt.GetField("Author")?.SetValue(manifestObj, "PathfinderToolkit");
                AssetDatabase.CreateAsset(modAsset, ModAssetPath);
                EditorUtility.SetDirty(modAsset);
                AssetDatabase.SaveAssets();
            }

            Directory.CreateDirectory(ModRoot + "/Blueprints");
            Directory.CreateDirectory(ModRoot + "/Localization");
            Directory.CreateDirectory(ModRoot + "/Scripts");

            var rc = builderType.GetMethod("Build", new[] { modType }).Invoke(null, new object[] { modAsset });
            Debug.Log("PFKIT_ASSET_OMM_BUILD returnCode=" + rc);
            if (!string.Equals(rc?.ToString(), "Success", StringComparison.OrdinalIgnoreCase))
                throw new Exception("OMM Builder.Build failed: " + rc);
        }
        catch (Exception ex)
        {
            Debug.LogError("PFKIT_ASSET_BUILD_FATAL " + ex);
            EditorApplication.Exit(1);
        }
    }

    private static void ConfigureTexture(string path, bool srgb, bool isSprite)
    {
        var ti = AssetImporter.GetAtPath(path) as TextureImporter;
        if (ti == null) throw new Exception("Missing TextureImporter for " + path);
        ti.sRGBTexture = srgb;
        ti.alphaIsTransparency = true;
        ti.textureCompression = TextureImporterCompression.Uncompressed;
        if (isSprite)
        {
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Single;
            ti.mipmapEnabled = false;
        }
        else
        {
            ti.textureType = TextureImporterType.Default;
            ti.mipmapEnabled = true;
        }
        ti.SaveAndReimport();
    }

    private static void PinMetaGuid(string assetPath, string guid)
    {
        string metaPath = assetPath + ".meta";
        if (!File.Exists(metaPath)) throw new Exception("Missing meta file: " + metaPath);
        string text = File.ReadAllText(metaPath);
        string replaced = Regex.Replace(text, @"(?m)^guid:\s*[0-9a-fA-F]{32}\s*$", "guid: " + guid);
        if (replaced == text && !text.Contains("guid: " + guid))
            throw new Exception("Could not replace guid in " + metaPath);
        File.WriteAllText(metaPath, replaced);
    }

    private static Type FindType(string fullName)
    {
        foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
        {
            var t = asm.GetType(fullName, false);
            if (t != null) return t;
        }
        return null;
    }
}
