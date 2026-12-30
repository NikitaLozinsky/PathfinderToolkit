using System;
using System.IO;
using System.Collections.Generic;
using Kingmaker;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Quests;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.GameModes;
using Kingmaker.Globalmap.Blueprints;
using Kingmaker.Globalmap.View;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace CompanionMod;

public static partial class Entry
{
    static MapPin[] mapPins;
    static GUIStyle pinStyle;

    // Native objective Locations can highlight a node but cannot point at a place between nodes.
    sealed class MapPin
    {
        internal readonly string Key, LabelId;
        internal readonly JToken Spec, Zone;
        internal readonly GUIContent Label = new();
        internal Texture2D Icon;
        internal GlobalMapView Map;
        internal Vector3 World;
        internal bool Visible;

        internal MapPin(JProperty row)
        {
            Key = row.Name;
            LabelId = mod.Info.Id + "." + Key;
            Zone = row.Value["trigger"];
            Spec = row.Value["marker"];
        }

        internal void LoadIcon()
        {
            if (Spec["icon"] == null || Icon) return;
            var texture = new Texture2D(2, 2);
            try
            {
                var bytes = File.ReadAllBytes(Path.Combine(mod.Path, "MapIcons", "pin-" + Key + ".png"));
                if (!ImageConversion.LoadImage(texture, bytes, true)) throw new InvalidDataException("invalid PNG");
                Icon = texture;
            }
            catch (Exception error)
            {
                UnityEngine.Object.Destroy(texture);
                mod.Logger.Error($"Map icon {Key}: {error.Message}. Using the standard pin.");
            }
        }

        internal bool KnownRoad(GlobalMapView view)
        {
            var edge = ResourcesLibrary.TryGetBlueprint<BlueprintGlobalMapEdge>((string)Spec["edge"]);
            if (!edge)
            {
                Report("map." + Key, "blocked", "unknown road " + (string)Spec["edge"]);
                return false;
            }
            var state = view.State;
            bool Known(BlueprintGlobalMapPoint point) => state.Points.TryGetValue(point, out var p) &&
                p.IsRevealed && !p.IsClosed && !p.IsFake;
            if (!state.Edges.TryGetValue(edge, out var road) || !road.Revealed || road.IsLocked ||
                !Known(edge.Point1) || !Known(edge.Point2) || !road.View) return false;
            if (Map == view) return true;

            var line = road.View.Spline;
            var xy = Zone["xz"];
            var centre = new Vector2((float)xy[0], (float)xy[1]);
            int steps = Mathf.Clamp(Mathf.CeilToInt(line.WorldLength * 10), 8, 2048);
            float best = float.MaxValue;
            for (int i = 0; i <= steps; i++)
            {
                var p = line.EvaluatePosition((float)i / steps);
                float distance = (new Vector2(p.x, p.z) - centre).sqrMagnitude;
                if (distance >= best) continue;
                best = distance;
                World = p;
            }
            if (Mathf.Sqrt(best) > (float)Zone["radius"] + 0.06f)
            {
                Report("map." + Key, "blocked", "zone misses the selected road");
                return false;
            }
            Map = view;
            return true;
        }
    }

    static void RefreshMapPins(Game game)
    {
        var view = GlobalMapView.Instance;
        foreach (var pin in mapPins)
        {
            var spec = pin.Spec;
            bool visible = view && game.CurrentlyLoadedArea.IsGlobalMap &&
                (string)pin.Zone["map"] == view.Blueprint.AssetGuid.ToString() &&
                game.Player.QuestBook.GetObjectiveState(Lookup<BlueprintQuestObjective>((string)spec["objective"])) == QuestObjectiveState.Started &&
                Marker(pin.Key)?.IsUnlocked != true && Check("marker." + pin.Key, spec["when"]) && pin.KnownRoad(view);
            if (visible) pin.Label.text = StoryText("map." + pin.Key).ToString();
            if (visible == pin.Visible) continue;
            if (visible) pin.LoadIcon();
            pin.Visible = visible;
            Report("map." + pin.Key, visible ? "shown" : "hidden", visible ? pin.Label.text : null);
        }
    }

    // UMM calls each mod separately. Share only occupied screen rectangles for this repaint.
    static Rect LabelBounds(string id, float x, float y, float width, float height)
    {
        const string key = "PathfinderToolkit.WotR.MapPins.v1";
        var domain = AppDomain.CurrentDomain;
        var frame = domain.GetData(key) as Tuple<int, Dictionary<string, Rect>>;
        if (frame == null || frame.Item1 != Time.frameCount)
        {
            var list = frame?.Item2 ?? new Dictionary<string, Rect>();
            list.Clear();
            domain.SetData(key, frame = Tuple.Create(Time.frameCount, list));
        }
        var occupied = frame.Item2;
        if (occupied.TryGetValue(id, out var earlier)) return earlier;
        float gap = height * .4f;
        float left = x + gap;
        float top = Mathf.Max(0, y - height * 1.45f);
        for (int row = 0; row <= occupied.Count; row++)
        {
            for (int side = 1; side >= -1; side -= 2)
            {
                left = side == 1 ? x + gap : x - width - gap;
                if (left < 0 || left + width > Screen.width) continue;
                var label = new Rect(left, top, width, height);
                bool overlap = false;
                foreach (var other in occupied.Values)
                    if (other.Overlaps(label)) { overlap = true; break; }
                if (overlap) continue;
                occupied.Add(id, label);
                return label;
            }
            top -= height + 2;
            if (top < 0) break;
        }
        return default;
    }

    static void DrawMapPins()
    {
        var game = Game.Instance;
        if (stopped || !mod.Enabled || Event.current.type != EventType.Repaint || game == null ||
            game.IsLoadingSave || LoadingProcess.Instance.IsLoadingInProcess || game.IsFullScreenUI ||
            game.CurrentMode != GameModeType.GlobalMap || game.GlobalMapController.SelectedArmy != null) return;
        var camera = game.UI.GetCameraRig()?.Camera;
        if (!camera) return;
        var saved = GUI.color;
        float scale = Mathf.Clamp(Screen.height / 1080f, 0.8f, 2.4f);
        var gold = new Color(0.98f, 0.81f, 0.43f);
        void Box(float x, float y, float w, float h, Color color)
        {
            GUI.color = color;
            GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture);
        }
        try
        {
            foreach (var pin in mapPins)
            {
                if (!pin.Visible || !pin.Map || pin.Map != GlobalMapView.Instance) continue;
                var pos = camera.WorldToScreenPoint(pin.World);
                if (pos.z <= 0 || pos.x < 0 || pos.x > Screen.width || pos.y < 0 || pos.y > Screen.height) continue;
                pinStyle ??= new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter,
                    fontStyle = FontStyle.Bold, richText = false, normal = { textColor = Color.white } };
                pinStyle.fontSize = Mathf.RoundToInt(19 * scale);
                float x = pos.x, y = Screen.height - pos.y;
                float side = 32 * scale, w = pinStyle.CalcSize(pin.Label).x + 24 * scale;
                var label = LabelBounds(pin.LabelId, x, y, w + (pin.Icon ? side : 0), side);
                Box(x - 5 * scale, y - 5 * scale, 10 * scale, 10 * scale, gold);
                if (label.width == 0) continue;
                var stem = label.center.y;
                Box(x - scale, stem, 2 * scale, y - stem, gold);
                Box(Mathf.Min(x, label.xMax), stem, side * .4f + scale, 2 * scale, gold);
                Box(label.x, label.y, label.width, side, gold);
                Box(label.x + scale, label.y + scale, label.width - 2 * scale, side - 2 * scale, new Color(.12f,.08f,.06f,.98f));
                GUI.color = Color.white;
                if (pin.Icon)
                {
                    GUI.DrawTexture(new Rect(label.x + 2, label.y + 2, side - 4, side - 4), pin.Icon);
                    label.xMin += side;
                }
                GUI.Label(label, pin.Label, pinStyle);
            }
        }
        finally { GUI.color = saved; }
    }
}
