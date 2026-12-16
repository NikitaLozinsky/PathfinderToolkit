using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class PfKitEval
{
    public const string ModName = "PfKitProbe";
    public const string ModRoot = "Assets/Modifications/" + ModName;
    public const string ContentDir = ModRoot + "/Content";
    public const string PrefabPath = ContentDir + "/ProbeToken.prefab";
    public const string MaterialPath = ContentDir + "/ProbeToken.mat";
    public const string ObjPath = ContentDir + "/token.obj";
    public const string ModAssetPath = ModRoot + "/" + ModName + ".asset";
    public const string ShaderPath = "Assets/RenderPipeline/OwlcatShaders/Shaders/Lit/Lit.shader";

    public static void BuildProbe()
    {
        try
        {
            Debug.Log("PFKIT_EVAL_START unity=" + Application.unityVersion);

            // 1. Setup render pipeline via template ToolsMenu (reflection to tolerate compile differences)
            SetupRenderPipelineViaTemplate();

            // 2. Build ProbeToken.mat (Owlcat/Lit) and ProbeToken.prefab from token.obj
            Directory.CreateDirectory(ContentDir);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            var objModel = AssetDatabase.LoadAssetAtPath<GameObject>(ObjPath);
            if (objModel == null) throw new Exception("Failed to load " + ObjPath);
            var mesh = objModel.GetComponentsInChildren<MeshFilter>(true)
                .Select(f => f.sharedMesh)
                .FirstOrDefault(m => m != null);
            if (mesh == null) throw new Exception("No Mesh in " + ObjPath);

            var shader = AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath) ?? Shader.Find("Owlcat/Lit");
            Debug.Log("PFKIT_EVAL_SHADER name=" + (shader ? shader.name : "<null>") + " supported=" + (shader && shader.isSupported));

            var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (mat == null)
            {
                mat = new Material(shader != null ? shader : Shader.Find("Standard"));
                AssetDatabase.CreateAsset(mat, MaterialPath);
            }
            else if (shader != null)
            {
                mat.shader = shader;
            }
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", new Color(0.85f, 0.65f, 0.2f, 1f));
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", new Color(0.85f, 0.65f, 0.2f, 1f));
            if (mat.HasProperty("_Roughness")) mat.SetFloat("_Roughness", 0.35f);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 0.7f);
            EditorUtility.SetDirty(mat);

            var tempGo = new GameObject("ProbeToken");
            try
            {
                var mf = tempGo.AddComponent<MeshFilter>();
                mf.sharedMesh = mesh;
                var mr = tempGo.AddComponent<MeshRenderer>();
                mr.sharedMaterial = mat;
                PrefabUtility.SaveAsPrefabAsset(tempGo, PrefabPath);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(tempGo);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            string prefabGuid = AssetDatabase.AssetPathToGUID(PrefabPath);
            string matGuid = AssetDatabase.AssetPathToGUID(MaterialPath);
            Debug.Log("PFKIT_EVAL_ASSETS prefabGuid=" + prefabGuid + " matGuid=" + matGuid + " triangles=" + (mesh.triangles.Length / 3));

            // 3. Try official Owlcat template Builder.Build
            bool templateBuilt = false;
            string templateError = "";
            try
            {
                var modType = FindType("OwlcatModification.Editor.Modification");
                var builderType = FindType("OwlcatModification.Editor.Build.Builder");
                if (modType == null || builderType == null)
                    throw new Exception("OwlcatModification.Editor types not found (compilation errors in template?)");

                var modAsset = AssetDatabase.LoadAssetAtPath(ModAssetPath, modType);
                if (modAsset == null)
                {
                    modAsset = ScriptableObject.CreateInstance(modType);
                    var manifestField = modType.GetField("Manifest");
                    var manifestObj = manifestField.GetValue(modAsset);
                    var mt = manifestObj.GetType();
                    mt.GetField("UniqueName")?.SetValue(manifestObj, ModName);
                    mt.GetField("Version")?.SetValue(manifestObj, "0.1.0");
                    mt.GetField("DisplayName")?.SetValue(manifestObj, ModName);
                    mt.GetField("Description")?.SetValue(manifestObj, "PathfinderToolkit Unity evaluation probe");
                    mt.GetField("Author")?.SetValue(manifestObj, "PathfinderToolkit");
                    AssetDatabase.CreateAsset(modAsset, ModAssetPath);
                    EditorUtility.SetDirty(modAsset);
                    AssetDatabase.SaveAssets();
                }

                Directory.CreateDirectory(ModRoot + "/Blueprints");
                Directory.CreateDirectory(ModRoot + "/Localization");
                Directory.CreateDirectory(ModRoot + "/Scripts");

                var buildMethod = builderType.GetMethod("Build", new[] { modType });
                var rc = buildMethod.Invoke(null, new object[] { modAsset });
                Debug.Log("PFKIT_EVAL_TEMPLATE_BUILD returnCode=" + rc);
                templateBuilt = string.Equals(rc?.ToString(), "Success", StringComparison.OrdinalIgnoreCase);
                if (!templateBuilt) templateError = "ReturnCode=" + rc;
            }
            catch (Exception ex)
            {
                templateError = ex.ToString();
                Debug.LogWarning("PFKIT_EVAL_TEMPLATE_ERROR " + templateError);
            }

            // 4. Always also build a standalone AssetBundle via classic BuildPipeline for direct comparison
            string rawOut = Path.Combine(Directory.GetCurrentDirectory(), "BuildRawBundle");
            if (Directory.Exists(rawOut)) Directory.Delete(rawOut, true);
            Directory.CreateDirectory(rawOut);
            var builds = new[]
            {
                new AssetBundleBuild
                {
                    assetBundleName = "pfkitprobe_raw",
                    assetNames = new[] { PrefabPath, MaterialPath },
                    addressableNames = new[] { prefabGuid, matGuid }
                }
            };
            var manifest = BuildPipeline.BuildAssetBundles(
                rawOut,
                builds,
                BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.DeterministicAssetBundle,
                BuildTarget.StandaloneWindows64);
            bool rawBuilt = manifest != null && File.Exists(Path.Combine(rawOut, "pfkitprobe_raw"));
            Debug.Log("PFKIT_EVAL_RAW_BUILD ok=" + rawBuilt);

            Debug.Log("PFKIT_EVAL_DONE unity=" + Application.unityVersion
                + " templateBuilt=" + templateBuilt
                + " rawBuilt=" + rawBuilt
                + " prefabGuid=" + prefabGuid
                + " matGuid=" + matGuid);
        }
        catch (Exception ex)
        {
            Debug.LogError("PFKIT_EVAL_FATAL " + ex);
            EditorApplication.Exit(1);
        }
    }

    private static void SetupRenderPipelineViaTemplate()
    {
        try
        {
            var tm = FindType("OwlcatModification.Editor.ToolsMenu");
            var m = tm?.GetMethod("SetupRenderPipeline", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
            if (m != null)
            {
                m.Invoke(null, null);
                Debug.Log("PFKIT_EVAL_RP_OK asset=" + (GraphicsSettings.renderPipelineAsset ? GraphicsSettings.renderPipelineAsset.name : "<null>"));
            }
            else
            {
                Debug.LogWarning("PFKIT_EVAL_RP_SKIP ToolsMenu.SetupRenderPipeline not found");
            }
        }
        catch (Exception ex)
        {
            Debug.LogWarning("PFKIT_EVAL_RP_ERROR " + ex);
        }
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
