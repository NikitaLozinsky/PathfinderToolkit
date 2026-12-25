using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Kingmaker;
using Kingmaker.UI;
using Kingmaker.UI.MVVM._PCView.ActionBar;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace PathfinderToolkit;

internal static class UiProbe
{
    private static readonly FieldInfo GroupTypeField = AccessTools.Field(typeof(ActionBarGroupPCView), "m_GroupType");
    private static readonly FieldInfo VisibleStateField = AccessTools.Field(typeof(ActionBarGroupPCView), "VisibleState");
    private static readonly FieldInfo SlotsListField = AccessTools.Field(typeof(ActionBarGroupPCView), "m_SlotsList");

    internal static string GetHierarchyPath(Transform t)
    {
        if (t == null) return "";
        var stack = new Stack<string>();
        for (var cur = t; cur != null; cur = cur.parent)
            stack.Push(cur.name);
        return string.Join("/", stack);
    }

    internal static bool TryGetScreenRect(RectTransform rt, out Rect screenRect, out Canvas canvas, out Camera cam)
    {
        screenRect = default;
        canvas = null;
        cam = null;
        if (rt == null) return false;
        canvas = rt.GetComponentInParent<Canvas>();
        var rootCanvas = canvas != null ? canvas.rootCanvas : null;
        if (rootCanvas != null) canvas = rootCanvas;
        cam = (canvas != null && canvas.renderMode != RenderMode.ScreenSpaceOverlay) ? canvas.worldCamera : null;
        var corners = new Vector3[4];
        rt.GetWorldCorners(corners);
        float minX = float.MaxValue, minY = float.MaxValue, maxX = float.MinValue, maxY = float.MinValue;
        for (int i = 0; i < 4; i++)
        {
            Vector2 sp = RectTransformUtility.WorldToScreenPoint(cam, corners[i]);
            if (sp.x < minX) minX = sp.x;
            if (sp.y < minY) minY = sp.y;
            if (sp.x > maxX) maxX = sp.x;
            if (sp.y > maxY) maxY = sp.y;
        }
        if (float.IsNaN(minX) || float.IsInfinity(minX)) return false;
        screenRect = Rect.MinMaxRect(minX, minY, maxX, maxY);
        return true;
    }

    private static float ComputeOverlapArea(Rect a, Rect b)
    {
        float x = Math.Max(0f, Math.Min(a.xMax, b.xMax) - Math.Max(a.xMin, b.xMin));
        float y = Math.Max(0f, Math.Min(a.yMax, b.yMax) - Math.Max(a.yMin, b.yMin));
        return x * y;
    }

    internal static List<Transform> FindUiObjects(string name, string namePrefix, string pathSuffix, string componentName, bool includeInactive)
    {
        var matches = new List<(string path, Transform t)>();
        var all = Resources.FindObjectsOfTypeAll<Transform>();
        for (int i = 0; i < all.Length; i++)
        {
            var t = all[i];
            if (t == null) continue;
            var go = t.gameObject;
            if (go == null || !go.scene.IsValid() || !go.scene.isLoaded) continue;
            if (!includeInactive && !go.activeInHierarchy) continue;

            if (!string.IsNullOrEmpty(name) && !string.Equals(go.name, name, StringComparison.Ordinal))
                continue;
            if (!string.IsNullOrEmpty(namePrefix) && !go.name.StartsWith(namePrefix, StringComparison.Ordinal))
                continue;

            if (!string.IsNullOrEmpty(componentName))
            {
                bool hasComp = false;
                var comps = go.GetComponents<Component>();
                for (int c = 0; c < comps.Length; c++)
                {
                    if (comps[c] != null && string.Equals(comps[c].GetType().Name, componentName, StringComparison.Ordinal))
                    {
                        hasComp = true;
                        break;
                    }
                }
                if (!hasComp) continue;
            }

            string path = GetHierarchyPath(t);
            if (!string.IsNullOrEmpty(pathSuffix) && !path.EndsWith(pathSuffix, StringComparison.Ordinal))
                continue;

            matches.Add((path, t));
        }

        matches.Sort((a, b) => string.CompareOrdinal(a.path, b.path));
        return matches.Select(m => m.t).ToList();
    }

    internal static UiProbeSnapshot BuildSnapshot(JObject filter)
    {
        var issues = new List<string>();
        string name = (string)filter?["name"];
        string namePrefix = (string)filter?["namePrefix"];
        string pathSuffix = (string)filter?["path"];
        string componentName = (string)filter?["component"];
        string overlapWith = (string)filter?["overlapWith"];
        bool includeInactive = filter?["includeInactive"]?.Type == JTokenType.Boolean ? (bool)filter["includeInactive"] : true;
        int limit = filter?["limit"]?.Type == JTokenType.Integer ? Math.Max(1, Math.Min(32, (int)filter["limit"])) : 16;

        bool hasFilter = !string.IsNullOrEmpty(name) || !string.IsNullOrEmpty(namePrefix) ||
                         !string.IsNullOrEmpty(pathSuffix) || !string.IsNullOrEmpty(componentName);
        if (!hasFilter)
        {
            issues.Add("missing_filter");
            return BaseSnapshot(issues, 0, Array.Empty<UiElementInfo>());
        }

        Rect? overlapRect = null;
        if (!string.IsNullOrEmpty(overlapWith))
        {
            var ov = FindUiObjects(null, null, null, overlapWith, includeInactive: false);
            if (ov.Count == 0) ov = FindUiObjects(overlapWith, null, null, null, includeInactive: false);
            if (ov.Count > 0 && ov[0] is RectTransform ovRt && TryGetScreenRect(ovRt, out var or, out _, out _))
                overlapRect = or;
            else
                issues.Add("overlap_target_inactive_or_missing");
        }

        var matched = FindUiObjects(name, namePrefix, pathSuffix, componentName, includeInactive);
        var items = new List<UiElementInfo>();
        for (int i = 0; i < Math.Min(matched.Count, limit); i++)
        {
            items.Add(InspectTransform(matched[i], overlapRect, issues));
        }
        return BaseSnapshot(issues, matched.Count, items.ToArray());
    }

    private static UiProbeSnapshot BaseSnapshot(List<string> issues, int matchedCount, UiElementInfo[] items)
    {
        string selectedUnitId = null, firstSelectedUnitId = null;
        int selectedUnitsCount = 0;
        bool cursorResize = false;
        try
        {
            var sel = Game.Instance?.SelectionCharacter;
            if (sel != null)
            {
                selectedUnitId = sel.SelectedUnit?.Value.Value?.UniqueId;
                firstSelectedUnitId = sel.FirstSelectedUnit?.UniqueId;
                selectedUnitsCount = sel.SelectedUnits?.Count ?? 0;
            }
        }
        catch (Exception ex) { issues.Add("selection:" + ex.GetType().Name); }
        try { cursorResize = CursorController.IsResizeCursor; }
        catch { /* ignore */ }

        return new UiProbeSnapshot
        {
            screenWidth = Screen.width,
            screenHeight = Screen.height,
            fullScreen = Screen.fullScreen,
            selectedUnitId = selectedUnitId,
            firstSelectedUnitId = firstSelectedUnitId,
            selectedUnitsCount = selectedUnitsCount,
            cursorResize = cursorResize,
            matchedCount = matchedCount,
            items = items,
            issues = issues.ToArray()
        };
    }

    private static UiElementInfo InspectTransform(Transform t, Rect? overlapRect, List<string> issues)
    {
        var go = t.gameObject;
        var comps = go.GetComponents<Component>()
            .Where(c => c != null)
            .Select(c => c.GetType().Name)
            .Distinct(StringComparer.Ordinal)
            .Take(24)
            .ToArray();

        var info = new UiElementInfo
        {
            name = go.name,
            path = GetHierarchyPath(t),
            activeSelf = go.activeSelf,
            activeInHierarchy = go.activeInHierarchy,
            siblingIndex = t.GetSiblingIndex(),
            childCount = t.childCount,
            components = comps
        };

        if (t is RectTransform rt)
        {
            var r = rt.rect;
            info.width = (float)Math.Round(r.width, 2);
            info.height = (float)Math.Round(r.height, 2);
            info.sizeDeltaX = (float)Math.Round(rt.sizeDelta.x, 2);
            info.sizeDeltaY = (float)Math.Round(rt.sizeDelta.y, 2);
            info.anchoredX = (float)Math.Round(rt.anchoredPosition.x, 2);
            info.anchoredY = (float)Math.Round(rt.anchoredPosition.y, 2);
            info.pivotX = (float)Math.Round(rt.pivot.x, 3);
            info.pivotY = (float)Math.Round(rt.pivot.y, 3);

            if (TryGetScreenRect(rt, out var sr, out var canvas, out _))
            {
                info.screenX = (float)Math.Round(sr.x, 2);
                info.screenY = (float)Math.Round(sr.y, 2);
                info.screenWidth = (float)Math.Round(sr.width, 2);
                info.screenHeight = (float)Math.Round(sr.height, 2);
                if (canvas != null)
                {
                    info.canvasScaleFactor = (float)Math.Round(canvas.scaleFactor, 4);
                    info.canvasRenderMode = canvas.renderMode.ToString();
                }
                if (overlapRect.HasValue && go.activeInHierarchy)
                {
                    float area = ComputeOverlapArea(sr, overlapRect.Value);
                    info.overlapArea = (float)Math.Round(area, 2);
                    info.overlapsTarget = area > 0.5f;
                }
            }
        }

        try
        {
            var scroll = go.GetComponent<ScrollRect>() ?? go.GetComponentInChildren<ScrollRect>(true);
            if (scroll != null)
            {
                info.scrollEnabled = scroll.enabled;
                info.scrollVertical = (float)Math.Round(scroll.verticalNormalizedPosition, 4);
                info.scrollHorizontal = (float)Math.Round(scroll.horizontalNormalizedPosition, 4);
                info.scrollbarActive = scroll.verticalScrollbar != null && scroll.verticalScrollbar.gameObject.activeInHierarchy;
            }
        }
        catch (Exception ex) { issues.Add("scroll:" + ex.GetType().Name); }

        try
        {
            var graphics = go.GetComponentsInChildren<MaskableGraphic>(true);
            int mTrue = 0, mFalse = 0;
            for (int i = 0; i < graphics.Length; i++)
            {
                if (graphics[i] == null) continue;
                if (graphics[i].maskable) mTrue++;
                else mFalse++;
            }
            info.totalGraphics = mTrue + mFalse;
            info.maskableTrue = mTrue;
            info.maskableFalse = mFalse;
        }
        catch (Exception ex) { issues.Add("maskable:" + ex.GetType().Name); }

        try
        {
            var group = go.GetComponent<ActionBarGroupPCView>();
            if (group != null)
            {
                info.groupType = GroupTypeField?.GetValue(group)?.ToString();
                if (VisibleStateField?.GetValue(group) is bool vis) info.visibleState = vis;
                if (SlotsListField?.GetValue(group) is ICollection list) info.slotCount = list.Count;
            }
        }
        catch (Exception ex) { issues.Add("group:" + ex.GetType().Name); }

        return info;
    }

    internal static void Read(Wire reply, string arg)
    {
        if (string.IsNullOrWhiteSpace(arg) || arg.Length > 1024)
        {
            reply.ui = BaseSnapshot(new List<string> { "invalid_filter" }, 0, Array.Empty<UiElementInfo>());
            return;
        }
        try
        {
            var obj = JObject.Parse(arg);
            reply.ui = BuildSnapshot(obj);
        }
        catch (Exception ex)
        {
            reply.ui = BaseSnapshot(new List<string> { "invalid_filter:" + ex.Message }, 0, Array.Empty<UiElementInfo>());
        }
    }
}
