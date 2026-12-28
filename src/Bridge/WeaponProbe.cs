using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.View.Equipment;
using Newtonsoft.Json;
using UnityEngine;

namespace PathfinderToolkit;

internal static class WeaponProbe
{
    private static string Address(Transform t)
    {
        var parts = new Stack<string>();
        for (; t; t = t.parent) parts.Push($"{t.name}[{t.GetSiblingIndex()}]");
        return string.Join("/", parts);
    }

    private static float[] XYZ(Vector3 v) => new[] { v.x, v.y, v.z };

    private static object Inspect(UnitViewHandSlotData hand)
    {
        var nodes = new List<object>();
        var issues = new List<string>();
        void Visit(Transform t)
        {
            var q = t.localRotation;
            var path = Address(t);
            var renderers = t.GetComponents<Renderer>().Select(r =>
            {
                var mats = r.sharedMaterials;
                if (mats.Length == 0 || mats.Any(m => !m)) issues.Add("missing_material:" + path);
                if (mats.Any(m => m && !m.shader)) issues.Add("missing_shader:" + path);
                return new { type = r.GetType().Name, r.enabled,
                    materials = mats.Select(m => !m ? null : new { m.name,
                        shader = m.shader ? m.shader.name : null,
                        texture = m.HasProperty("_MainTex") ? m.GetTexture("_MainTex")?.name : null }).ToArray() };
            }).ToArray();
            var mesh = t.GetComponent<MeshFilter>()?.sharedMesh ?? t.GetComponent<SkinnedMeshRenderer>()?.sharedMesh;
            nodes.Add(new { path, mesh = mesh?.name, t.gameObject.activeInHierarchy,
                position = XYZ(t.localPosition), rotation = new[] { q.x, q.y, q.z, q.w }, scale = XYZ(t.localScale),
                components = t.GetComponents<Component>().Select(c => c ? c.GetType().Name : null).ToArray(), renderers });
            for (int i = 0; i < t.childCount; i++)
            {
                if (nodes.Count >= 32) { issues.Add("node_limit"); break; }
                Visit(t.GetChild(i));
            }
        }
        var model = hand.VisualModel;
        if (hand.IsMismatched) issues.Add("item_mismatch");
        if (model) Visit(model.transform);
        else issues.Add("model_unavailable");
        return new { guid = hand.VisibleItem?.Blueprint.AssetGuid.ToString(), offHand = hand.IsOff,
            attachment = model ? Address(model.transform.parent) : null, nodes, issues };
    }

    internal static void Write(string file)
    {
        var rows = new List<object>();
        foreach (var unit in Game.Instance.Player.Party)
        {
            try
            {
                var equipment = unit.View?.HandsEquipment;
                if (equipment == null || !equipment.Sets.TryGetValue(unit.Body.CurrentHandsEquipmentSet, out var set))
                    rows.Add(new { unit.UniqueId, issue = "view_or_set_unavailable" });
                else
                    foreach (var hand in new[] { set.MainHand, set.OffHand })
                        if (hand != null) rows.Add(new { unit.UniqueId, weapon = Inspect(hand) });
            }
            catch (Exception ex) { rows.Add(new { unit.UniqueId, issue = ex.GetType().Name }); }
        }
        File.WriteAllText(file, JsonConvert.SerializeObject(rows));
    }
}
