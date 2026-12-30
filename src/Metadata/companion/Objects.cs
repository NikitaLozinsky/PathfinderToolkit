using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Area;
using Kingmaker.Blueprints.Items;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Kingmaker.View.MapObjects;
using Newtonsoft.Json.Linq;
using UnityEngine;
using Object = UnityEngine.Object;

namespace CompanionMod;

public static partial class Entry
{
    // The game recreates the view from the saved dynamic blueprint before the first mod update.
    static GameObject templates;
    static JProperty[] placements = Array.Empty<JProperty>();
    static readonly Dictionary<string, DynamicMapObjectView.EntityData> placed = new();

    static SharedStringAsset LabelFor(string key)
    {
        var label = ScriptableObject.CreateInstance<SharedStringAsset>();
        label.String = StoryText(key + ".title");
        return label;
    }

    // Interactive colliders must be on Selectable. Decorations outside the interaction use the scene layer.
    static GameObject InteractiveProp(string key, JToken spec)
    {
        var stand = new GameObject(InternalName(key));
        stand.transform.SetParent(templates.transform, false);
        stand.layer = 10;
        stand.AddComponent<DynamicMapObjectView>();
        void Block(string name, Vector3 center, Vector3 scale, Color color, float angle = 0)
        {
            var part = GameObject.CreatePrimitive(PrimitiveType.Cube);
            part.name = name;
            part.transform.SetParent(stand.transform, false);
            part.transform.localPosition = center;
            part.transform.localRotation = Quaternion.Euler(angle, 0, 0);
            part.transform.localScale = scale;
            part.layer = 10;
            part.GetComponent<Renderer>().sharedMaterial = Solid(color);
        }
        var oak = new Color(.27f, .13f, .05f);
        var iron = new Color(.20f, .28f, .34f);
        var brass = new Color(.87f, .56f, .21f);
        switch ((string)spec["kind"])
        {
            case "door":
                int width = (int?)spec["width"] ?? 2;
                for (int i = 0; i <= width * 4; i++)
                    Block("Bar", new Vector3(i * .25f - width * .5f, 1.1f, 0), new Vector3(.11f, 2.2f, .12f), iron);
                foreach (float height in new[] {.24f, 1.85f})
                    Block("Band", Vector3.up * height, new Vector3(width, .18f, .22f), brass);
                return stand;
            case "lever":
                Block("Plinth", Vector3.up * .25f, new Vector3(.75f,.5f,.65f), iron);
                Block("Pivot", Vector3.up * .6f, new Vector3(.5f,.22f,.23f), brass);
                Block("Handle", new Vector3(0,.95f,.24f), new Vector3(.15f,1,.15f), brass, 35);
                return stand;
            case "exit":
                foreach (float x in new[] { -.72f, .72f })
                    Block("Post", new Vector3(x,1.1f,0), new Vector3(.28f,2.2f,.3f), iron);
                Block("Arch", Vector3.up * 2.3f, new Vector3(1.9f,.3f,.4f), brass);
                Block("Portal", Vector3.up * 1.1f, new Vector3(1.2f,2.2f,.08f), new Color(.04f,.22f,.28f));
                return stand;
        }
        Block("Base", new Vector3(0,.07f,0), new Vector3(.65f,.14f,.55f), oak);
        Block("Post", new Vector3(0,.49f,0), new Vector3(.17f,.9f,.17f), oak);
        Block("Desk", new Vector3(0,.97f,0), new Vector3(.93f,.12f,.73f), oak, -18);
        Block("Letter", new Vector3(0,1.04f,-.025f), new Vector3(.49f,.02f,.6f),
            new Color(1f,.85f,.53f), -18);
        Block("Seal", new Vector3(0,1.005f,-.19f), new Vector3(.09f,.03f,.09f), Color.red, -18);
        return stand;
    }

    static void BuildObjects(List<BlueprintScriptableObject> blueprints)
    {
        foreach (var row in Entries(Story["items"]))
        {
            var item = new BlueprintItem { name = InternalName(row.Name), AssetGuid = BlueprintGuid.Parse(Id(row.Name)) };
            Set(item, "m_DisplayNameText", StoryText(row.Name + ".title"));
            Set(item, "m_DescriptionText", StoryText(row.Name + ".description"));
            Set(item, "m_FlavorText", new LocalizedString());
            Set(item, "m_NonIdentifiedNameText", new LocalizedString());
            Set(item, "m_NonIdentifiedDescriptionText", new LocalizedString());
            Set(item, "m_ShardItem", new BlueprintItemReference());
            Set(item, "m_Icon", Lookup<BlueprintItem>((string)row.Value["icon"]).Icon);
            Set(item, "m_Cost", 0);
            blueprints.Add(item);
        }
        foreach (var row in Entries(Story["objects"]))
        {
            if (!templates)
            {
                templates = new GameObject(InternalName("Templates"));
                templates.SetActive(false);
                Object.DontDestroyOnLoad(templates);
            }
            var bp = new BlueprintDynamicMapObject {
                name = InternalName(row.Name), AssetGuid = BlueprintGuid.Parse(Id(row.Name))
            };
            if ((string)row.Value["kind"] != "chest")
            {
                var stand = InteractiveProp(row.Name, row.Value);
                stand.GetComponent<DynamicMapObjectView>().Blueprint = bp;
                var settings = new InteractionSettings {
                    ProximityRadius = 1.6f, ShowHighlight = true, ShowOvertip = true, NotInCombat = true
                };
                if (row.Value["dialog"] != null)
                {
                    Set(settings, "m_Dialog", Ref<BlueprintDialogReference>(Id((string)row.Value["dialog"])));
                    stand.AddComponent<InteractionDialog>().Settings = settings;
                }
                else stand.AddComponent<InteractionButton>().Settings = settings;
                bp.Prefab = stand;
                blueprints.Add(bp);
                continue;
            }
            var source = Lookup<BlueprintDynamicMapObject>("12faa3cb6c83432d93d09f85dd19a170");
            var prefab = Object.Instantiate(source.Prefab, templates.transform, false);
            prefab.name = bp.name;
            prefab.GetComponent<DynamicMapObjectView>().Blueprint = bp;
            var loot = prefab.GetComponent<InteractionLoot>();
            if (!loot) throw new InvalidOperationException("Missing chest interaction: " + row.Name);
            // Use only the native mesh and interaction. Never inherit the source reward or its triggers.
            var label = LabelFor(row.Name);
            InteractionLootSettings.TriggerData Empty() => new() { Action = new ActionsReference() };
            loot.Settings = new InteractionLootSettings {
                ProximityRadius = 1.5f, ShowHighlight = true, ShowOvertip = true, NotInCombat = true,
                DisplayName = label, MapMarkerName = label, IsPullEnable = false,
                TakeItemTrigger = Empty(), PutItemTrigger = Empty(), CloseTrigger = Empty()
            };
            bp.Prefab = prefab;
            blueprints.Add(bp);
        }
    }

    static void SetButton(DynamicMapObjectView.EntityData obj, JToken spec, bool use)
    {
        var part = obj.Get<InteractionButtonPart>();
        var state = Lookup<BlueprintUnlockableFlag>((string)spec["state"]);
        bool ready = spec["requires"] == null || Lookup<BlueprintUnlockableFlag>((string)spec["requires"]).Value != 0;
        if (use && ready && state.Value == 0)
        {
            state.Value = 1;
            mod.Logger.Log($"PFObject {obj.UniqueId} {state.name}=1");
        }
        bool done = state.Value != 0;
        part.Enabled = ready && !done;
        var root = obj.View.transform;
        if ((string)spec["kind"] == "door")
        {
            // Keep the saved entity in place. Remove the bars and their colliders from the passage.
            foreach (Transform piece in root)
                if (piece.name is "Bar" or "Band") piece.gameObject.SetActive(!done);
        }
        else
        {
            var handle = root.Find("Handle");
            handle.localRotation = Quaternion.Euler(done ? -35 : 35, 0, 0);
            handle.localPosition = new Vector3(0,.95f,done ? -.24f : .24f);
        }
    }

    static void UpdateObjects(Game game, bool entered)
    {
        if (entered)
        {
            placed.Clear();
            placements = Entries(Story["objects"]).Where(o =>
                GuidOf((string)o.Value["area"]) == game.CurrentlyLoadedArea.AssetGuid.ToString()).ToArray();
        }
        foreach (var row in placements)
        {
            var key = row.Name;
            var spec = row.Value;
            bool visible = Check("object." + key, spec["when"]);
            try
            {
                if (!placed.TryGetValue(key, out var obj) || obj == null && visible)
                {
                    var bp = Lookup<BlueprintDynamicMapObject>(key);
                    obj = game.LoadedAreaState.AllEntityData.OfType<DynamicMapObjectView.EntityData>()
                        .SingleOrDefault(o => !o.DestroyMark &&
                            ReferenceEquals(AccessTools.Field(o.GetType(), "m_Blueprint").GetValue(o), bp));
                    if (obj == null && !visible) { placed[key] = null; continue; }
                    var xyz = spec["position"];
                    var position = new Vector3((float)xyz[0], (float)xyz[1], (float)xyz[2]);
                    var rot = Quaternion.Euler(0, (float?)spec["yaw"] ?? 0, 0);
                    if (obj == null && spec["loot"] == null)
                        obj = game.EntityCreator.SpawnMapObject(bp, position, rot, game.LoadedAreaState.MainState);
                    else if (obj == null)
                    {
                        var marker = Lookup<BlueprintUnlockableFlag>("Stocked_" + key);
                        var items = Entries(spec["loot"]).Select(p => (bp: Lookup<BlueprintItem>(p.Name), n: (int)p.Value)).ToArray();
                        obj = game.EntityCreator.SpawnMapObject(bp, position, rot, game.LoadedAreaState.MainState);
                        var loot = obj.Get<InteractionLootPart>() ?? throw new InvalidOperationException("Missing chest state");
                        if (!marker.IsUnlocked)
                        {
                            marker.Unlock();
                            foreach (var item in items) loot.Loot.Add(item.bp, item.n);
                            loot.Enabled = true;
                        }
                        else Report("place." + key, "restored_empty", "Missing stocked entity, reward suppressed");
                    }
                    if (obj.View) obj.View.transform.SetPositionAndRotation(position, rot);
                    placed[key] = obj;
                    mod.Logger.Log($"PFObject {key} {obj.UniqueId} live={visible}");
                }
                if (obj != null && !obj.DestroyMark && obj.IsInGame != visible) obj.IsInGame = visible;
                if (obj != null && obj.View && visible && spec["state"] != null) SetButton(obj, spec, false);
            }
            catch (Exception ex) { Report("place." + key, "failed", ex.ToString()); }
        }
    }
}
