using System;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.UI.MVVM._PCView.ActionBar;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using UnityModManagerNet;

namespace PathfinderToolkit;

internal static partial class Control
{
    private static readonly FieldInfo AbGroupTypeField = AccessTools.Field(typeof(ActionBarGroupPCView), "m_GroupType");
    private static readonly FieldInfo AbVisibleStateField = AccessTools.Field(typeof(ActionBarGroupPCView), "VisibleState");

    private static (int width, int height, FullScreenMode mode)? baselineResolution;

    internal static void RestoreOnQuit()
    {
        pauseEvents?.Dispose();
        pauseHook?.UnpatchAll(pauseHook.Id);
        if (book != null)
        {
            Kingmaker.PubSubSystem.EventBus.Unsubscribe(book);
            book = null;
        }
        if (baselineResolution is { } res)
        {
            try
            {
                if (Screen.width != res.width || Screen.height != res.height)
                    Screen.SetResolution(res.width, res.height, res.mode);
            }
            catch { /* ignore on shutdown */ }
            finally { baselineResolution = null; }
        }
    }

    static bool IsUiCommand(string command) =>
        command is "ui_probe" or "ui_act" or "mod_toggle" or "screenshot";

    static string UiBlocked(Game game)
    {
        if (game == null || game.IsLoadingSave || game.LoadedAreaState == null ||
            game.LoadedAreaState.Blueprint != game.CurrentlyLoadedArea || !ReferenceEquals(scene, game.LoadedAreaState))
            return "scene_changed";
        var currentMode = game.CurrentMode.ToString();
        if (currentMode is "Cutscene" or "GameOver" or "BugReport")
            return "mode_" + currentMode;
        return null;
    }

    private static Transform ResolveUiTarget(JObject targetObj, bool requireActive)
    {
        if (targetObj == null) throw new ArgumentException("missing_target");
        string name = (string)targetObj["name"];
        string namePrefix = (string)targetObj["namePrefix"];
        string path = (string)targetObj["path"];
        string component = (string)targetObj["component"];
        int index = targetObj["index"]?.Type == JTokenType.Integer ? (int)targetObj["index"] : 0;
        var matched = UiProbe.FindUiObjects(name, namePrefix, path, component, includeInactive: !requireActive);
        if (index < 0 || index >= matched.Count) return null;
        return matched[index];
    }

    static void UiCommand(ActionState job, string command)
    {
        job.UiAction = true;
        var args = job.Args;

        if (command == "ui_probe")
        {
            var filter = args["selector"] as JObject ?? args;
            job.Finish("ok", UiProbe.BuildSnapshot(filter));
            return;
        }

        if (command == "mod_toggle")
        {
            ModToggleAction(job, args);
            return;
        }

        if (command != "ui_act") throw new ArgumentException("unsupported");
        string action = (string)args["action"];
        switch (action)
        {
            case "drag":
                UiDragAction(job, args);
                break;
            case "scroll":
                UiScrollAction(job, args);
                break;
            case "actionbar_group":
                UiActionBarGroupAction(job, args);
                break;
            case "select_unit":
                UiSelectUnitAction(job, args);
                break;
            case "set_resolution":
                UiSetResolutionAction(job, args);
                break;
            default:
                throw new ArgumentException("unsupported_ui_action");
        }
    }

    private static void ModToggleAction(ActionState job, JObject args)
    {
        string modId = ((string)args["modId"])?.Trim();
        string desired = (string)args["desiredState"];
        if (string.IsNullOrEmpty(modId) || string.Equals(modId, "PathfinderBridge", StringComparison.OrdinalIgnoreCase))
        {
            job.Finish("blocked", "protected_mod");
            return;
        }
        if (desired is not ("on" or "off" or "toggle"))
            throw new ArgumentException("invalid_desired_state");

        var mod = UnityModManager.FindMod(modId);
        if (mod == null)
        {
            job.Finish("blocked", "mod_missing");
            return;
        }
        if (!mod.Toggleable)
        {
            job.Finish("blocked", "mod_not_toggleable");
            return;
        }

        bool beforeEnabled = mod.Enabled;
        bool beforeActive = mod.Active;
        bool target = desired switch { "on" => true, "off" => false, _ => !beforeActive };

        if (beforeActive == target && beforeEnabled == target)
        {
            job.Finish("ok", new
            {
                modId,
                beforeEnabled,
                beforeActive,
                enabled = mod.Enabled,
                active = mod.Active,
                changed = false,
                version = mod.Info?.Version,
                mvid = mod.Assembly?.ManifestModule?.ModuleVersionId.ToString()
            });
            return;
        }

        mod.Enabled = target;
        mod.Active = target;
        int waitUntil = Time.frameCount + 5;
        Begin(job, () =>
        {
            if (Time.frameCount < waitUntil) return false;
            job.Finish("ok", new
            {
                modId,
                beforeEnabled,
                beforeActive,
                enabled = mod.Enabled,
                active = mod.Active,
                changed = mod.Active != beforeActive || mod.Enabled != beforeEnabled,
                version = mod.Info?.Version,
                mvid = mod.Assembly?.ManifestModule?.ModuleVersionId.ToString()
            });
            return true;
        }, null);
    }

    private static void UiDragAction(ActionState job, JObject args)
    {
        var target = ResolveUiTarget(args["target"] as JObject, requireActive: true);
        if (target == null || target is not RectTransform rt)
        {
            job.Finish("blocked", "ui_target_missing");
            return;
        }
        if (!UiProbe.TryGetScreenRect(rt, out var rect, out _, out var cam))
        {
            job.Finish("blocked", "ui_rect_unavailable");
            return;
        }
        var es = EventSystem.current;
        if (es == null)
        {
            job.Finish("blocked", "event_system_missing");
            return;
        }

        float dx = Number(args["deltaX"], -2000f, 2000f);
        float dy = Number(args["deltaY"], -2000f, 2000f);
        int steps = args["steps"]?.Type == JTokenType.Integer ? Math.Max(1, Math.Min(20, (int)args["steps"])) : 4;

        Vector2 start = rect.center;
        Vector2 end = start + new Vector2(dx, dy);
        var go = target.gameObject;
        var ptr = new PointerEventData(es)
        {
            button = PointerEventData.InputButton.Left,
            position = start,
            pressPosition = start,
            delta = Vector2.zero,
            pointerPress = go,
            pointerDrag = go,
            pointerEnter = go,
            dragging = false
        };
        var raycaster = go.GetComponentInParent<GraphicRaycaster>();
        if (cam != null || raycaster != null)
        {
            var rcr = new RaycastResult { gameObject = go, module = raycaster, screenPosition = start };
            ptr.pointerPressRaycast = rcr;
            ptr.pointerCurrentRaycast = rcr;
        }

        bool downSent = false;
        bool finishedCleanly = false;
        int currentStep = 0;

        void ReleasePointer()
        {
            if (!downSent || finishedCleanly) return;
            finishedCleanly = true;
            try
            {
                if (go != null)
                {
                    ptr.dragging = false;
                    ExecuteEvents.Execute(go, ptr, ExecuteEvents.endDragHandler);
                    ExecuteEvents.Execute(go, ptr, ExecuteEvents.pointerUpHandler);
                    ExecuteEvents.Execute(go, ptr, ExecuteEvents.pointerExitHandler);
                }
            }
            catch { /* ensure release never throws */ }
        }

        Begin(job, () =>
        {
            if (go == null || !go.activeInHierarchy)
            {
                ReleasePointer();
                job.Finish("failed", "ui_target_deactivated");
                return true;
            }
            if (!downSent)
            {
                downSent = true;
                ExecuteEvents.Execute(go, ptr, ExecuteEvents.pointerEnterHandler);
                ExecuteEvents.Execute(go, ptr, ExecuteEvents.pointerDownHandler);
                ExecuteEvents.Execute(go, ptr, ExecuteEvents.beginDragHandler);
                return false;
            }
            if (currentStep < steps)
            {
                currentStep++;
                float t = (float)currentStep / steps;
                Vector2 next = Vector2.Lerp(start, end, t);
                ptr.delta = next - ptr.position;
                ptr.position = next;
                ptr.dragging = true;
                ExecuteEvents.Execute(go, ptr, ExecuteEvents.dragHandler);
                return false;
            }
            ReleasePointer();
            cleanup = null;
            UiProbe.TryGetScreenRect(rt, out var afterRect, out _, out _);
            job.Finish("ok", new
            {
                action = "drag",
                target = go.name,
                startX = Math.Round(start.x, 2),
                startY = Math.Round(start.y, 2),
                endX = Math.Round(end.x, 2),
                endY = Math.Round(end.y, 2),
                afterScreenX = Math.Round(afterRect.x, 2),
                afterScreenY = Math.Round(afterRect.y, 2)
            });
            return true;
        }, ReleasePointer);
    }

    private static void UiScrollAction(ActionState job, JObject args)
    {
        var target = ResolveUiTarget(args["target"] as JObject, requireActive: true);
        if (target == null)
        {
            job.Finish("blocked", "ui_target_missing");
            return;
        }
        var go = target.gameObject;
        var scroll = go.GetComponent<ScrollRect>() ?? go.GetComponentInChildren<ScrollRect>(true) ?? go.GetComponentInParent<ScrollRect>();
        float? beforeV = scroll != null ? (float)Math.Round(scroll.verticalNormalizedPosition, 4) : (float?)null;
        float? beforeH = scroll != null ? (float)Math.Round(scroll.horizontalNormalizedPosition, 4) : (float?)null;

        if (args["normalizedPosition"] != null)
        {
            if (scroll == null)
            {
                job.Finish("blocked", "scrollrect_missing");
                return;
            }
            float norm = Number(args["normalizedPosition"], 0f, 1f);
            scroll.verticalNormalizedPosition = norm;
        }
        else
        {
            var es = EventSystem.current;
            if (es == null)
            {
                job.Finish("blocked", "event_system_missing");
                return;
            }
            float dy = Number(args["deltaY"], -2000f, 2000f);
            float dx = args["deltaX"] != null ? Number(args["deltaX"], -2000f, 2000f) : 0f;
            var ptr = new PointerEventData(es) { scrollDelta = new Vector2(dx, dy) };
            ExecuteEvents.ExecuteHierarchy(go, ptr, ExecuteEvents.scrollHandler);
        }

        int waitUntil = Time.frameCount + 5;
        Begin(job, () =>
        {
            if (Time.frameCount < waitUntil) return false;
            float? afterV = scroll != null ? (float)Math.Round(scroll.verticalNormalizedPosition, 4) : (float?)null;
            float? afterH = scroll != null ? (float)Math.Round(scroll.horizontalNormalizedPosition, 4) : (float?)null;
            job.Finish("ok", new
            {
                action = "scroll",
                target = go.name,
                beforeVertical = beforeV,
                afterVertical = afterV,
                beforeHorizontal = beforeH,
                afterHorizontal = afterH
            });
            return true;
        }, null);
    }

    private static void UiActionBarGroupAction(ActionState job, JObject args)
    {
        string groupType = (string)args["groupType"];
        if (groupType is not ("Spell" or "Ability" or "Item"))
            throw new ArgumentException("invalid_group_type");

        var groups = Resources.FindObjectsOfTypeAll<ActionBarGroupPCView>()
            .Where(g => g != null && g.gameObject.scene.IsValid() && g.gameObject.scene.isLoaded &&
                        string.Equals(AbGroupTypeField?.GetValue(g)?.ToString(), groupType, StringComparison.Ordinal))
            .ToArray();
        var group = groups.FirstOrDefault(g => g.gameObject.activeInHierarchy) ?? groups.FirstOrDefault();
        if (group == null)
        {
            job.Finish("blocked", "actionbar_group_missing");
            return;
        }

        bool before = AbVisibleStateField?.GetValue(group) is bool b && b;
        bool desired = args["visible"]?.Type == JTokenType.Boolean ? (bool)args["visible"] : !before;
        group.SetVisible(desired, force: true);

        int waitUntil = Time.frameCount + 3;
        Begin(job, () =>
        {
            if (Time.frameCount < waitUntil) return false;
            bool after = AbVisibleStateField?.GetValue(group) is bool a && a;
            var rt = group.transform as RectTransform;
            job.Finish("ok", new
            {
                action = "actionbar_group",
                groupType,
                beforeVisible = before,
                visibleState = after,
                activeInHierarchy = group.gameObject.activeInHierarchy,
                sizeDeltaX = rt != null ? Math.Round(rt.sizeDelta.x, 2) : (double?)null,
                sizeDeltaY = rt != null ? Math.Round(rt.sizeDelta.y, 2) : (double?)null
            });
            return true;
        }, null);
    }

    private static void UiSelectUnitAction(ActionState job, JObject args)
    {
        string method = (string)args["method"] ?? "world";
        if (method is not ("world" or "portrait"))
            throw new ArgumentException("invalid_select_method");

        var player = Game.Instance.Player;
        UnitEntityData unit = null;
        string instance = (string)args["instance"];
        if (!string.IsNullOrEmpty(instance))
        {
            unit = player.Party.FirstOrDefault(u => u != null && u.UniqueId == instance);
        }
        else
        {
            string role = (string)args["role"] ?? "hero";
            int index = args["index"]?.Type == JTokenType.Integer ? (int)args["index"] : 0;
            if (role == "hero")
                unit = player.MainCharacter.Value;
            else if (role == "party")
            {
                var list = player.Party.Where(u => u != null && u.IsInGame && !u.DestroyMark).ToList();
                if (index >= 0 && index < list.Count) unit = list[index];
            }
            else if (role == "companion")
            {
                var list = player.Party.Where(u => u != null && u != player.MainCharacter.Value && u.IsInGame && !u.DestroyMark).ToList();
                if (index >= 0 && index < list.Count) unit = list[index];
            }
        }

        if (unit == null)
        {
            job.Finish("blocked", "target_missing");
            return;
        }

        if (method == "world")
        {
            var mgr = SelectionManagerBase.Instance;
            if (mgr == null)
            {
                job.Finish("blocked", "selection_manager_missing");
                return;
            }
            mgr.SwitchSelectionUnitInGroup(unit, canAddToSelection: false);
        }
        else
        {
            Game.Instance.SelectionCharacter.SetSelected(unit);
        }

        int waitUntil = Time.frameCount + 5;
        Begin(job, () =>
        {
            if (Time.frameCount < waitUntil) return false;
            var sel = Game.Instance.SelectionCharacter;
            job.Finish("ok", new
            {
                action = "select_unit",
                method,
                targetInstance = unit.UniqueId,
                selectedUnitId = sel?.SelectedUnit?.Value.Value?.UniqueId,
                firstSelectedUnitId = sel?.FirstSelectedUnit?.UniqueId,
                selectedUnitsCount = sel?.SelectedUnits?.Count ?? 0
            });
            return true;
        }, null);
    }

    private static void UiSetResolutionAction(ActionState job, JObject args)
    {
        bool restore = args["restore"]?.Type == JTokenType.Boolean && (bool)args["restore"];
        int targetW, targetH;
        FullScreenMode targetMode;

        if (restore)
        {
            if (baselineResolution is not { } res)
            {
                job.Finish("ok", new { action = "set_resolution", restored = false, width = Screen.width, height = Screen.height });
                return;
            }
            targetW = res.width;
            targetH = res.height;
            targetMode = res.mode;
            baselineResolution = null;
        }
        else
        {
            targetW = (int)Number(args["width"], 800f, 7680f);
            targetH = (int)Number(args["height"], 600f, 4320f);
            baselineResolution ??= (Screen.width, Screen.height, Screen.fullScreenMode);
            targetMode = Screen.fullScreenMode;
        }

        int beforeW = Screen.width, beforeH = Screen.height;
        Screen.SetResolution(targetW, targetH, targetMode);
        int waitUntil = Time.frameCount + 10;
        Begin(job, () =>
        {
            if (Screen.width == targetW && Screen.height == targetH)
            {
                job.Finish("ok", new { action = "set_resolution", beforeWidth = beforeW, beforeHeight = beforeH, width = Screen.width, height = Screen.height, restored = restore });
                return true;
            }
            if (Time.frameCount < waitUntil) return false;
            job.Finish("ok", new { action = "set_resolution", beforeWidth = beforeW, beforeHeight = beforeH, width = Screen.width, height = Screen.height, restored = restore });
            return true;
        }, null);
    }
}
