using System;
using UnityEditor;
using UnityEngine;

public static class TokenCheck
{
    public static void Run()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/token.obj");
        if (!prefab) throw new Exception("Missing token.obj");
        var filters = prefab.GetComponentsInChildren<MeshFilter>(true);
        int triangles = 0;
        foreach (var filter in filters) triangles += filter.sharedMesh.triangles.Length / 3;
        if (triangles != 144) throw new Exception("Unexpected triangles: " + triangles);
        Debug.Log("TOKEN_OK " + Application.unityVersion + " triangles=" + triangles);
    }
}
