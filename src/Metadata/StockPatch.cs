using System;
using System.Collections.Generic;
using HarmonyLib;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Enums;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.ResourceLinks;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityModManagerNet;

namespace StockPatch;

[HarmonyPatch]
public static class Entry
{
    static readonly JObject Data = JObject.Parse(/*SPEC*/null);
    static JObject Edits => (JObject)Data["changes"];
    static UnityModManager.ModEntry mod;
    static bool applied;
    static string Label => mod.Info.Id + ".Name";

    public static bool Load(UnityModManager.ModEntry entry)
    {
        mod = entry;
        new Harmony(entry.Info.Id).PatchAll(typeof(Entry).Assembly);
        Localize(LocalizationManager.CurrentPack);
        return true;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(LocalizationManager), nameof(LocalizationManager.LoadPack), new[] { typeof(Locale) })]
    static void Localize(LocalizationPack __result)
    {
        if (__result == null || __result.Locale == Locale.Sound || Edits["name"] == null) return;
        __result.PutString(Label, (string)Edits["name"][__result.Locale == Locale.ruRU ? "ru" : "en"]);
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache), nameof(BlueprintsCache.Init))]
    static void Apply()
    {
        if (applied) return;
        var undo = new Stack<Action>();
        try
        {
            var unit = ResourcesLibrary.TryGetBlueprint<BlueprintUnit>((string)Data["targetGuid"]);
            if (unit == null || unit.name != (string)Data["target"]) throw new InvalidOperationException("Companion changed");
            void Set(object target, string field, object value)
            {
                var prop = AccessTools.Field(target.GetType(), field);
                var old = prop.GetValue(target);
                prop.SetValue(target, value);
                undo.Push(() => prop.SetValue(target, old));
            }
            void Reference<T>(object target, string field, string key) where T : BlueprintReferenceBase, new()
            {
                if (Edits[key] == null) return;
                var guid = BlueprintGuid.Parse((string)Edits[key]);
                if (ResourcesLibrary.TryGetBlueprint(guid) == null) throw new InvalidOperationException(key);
                var reference = new T();
                AccessTools.Field(typeof(BlueprintReferenceBase), "deserializedGuid").SetValue(reference, guid);
                Set(target, field, reference);
            }
            if (Edits["name"] != null)
            {
                var label = ScriptableObject.CreateInstance<SharedStringAsset>();
                label.String = new LocalizedString { Key = Label };
                Set(unit, "LocalizedName", label);
            }
            if (Edits["prefabAssetId"] != null)
                Set(unit, "Prefab", new UnitViewLink { AssetId = (string)Edits["prefabAssetId"] });
            if (Edits["alignment"] != null) Set(unit, "Alignment", Enum.Parse(typeof(Alignment), (string)Edits["alignment"]));
            if (Edits["stats"] is JObject stats)
                foreach (var stat in stats.Properties())
                    Set(unit, char.ToUpperInvariant(stat.Name[0]) + stat.Name.Substring(1), (int)stat.Value);
            Reference<BlueprintPortraitReference>(unit, "m_Portrait", "portraitGuid");
            Reference<BlueprintUnitAsksListReference>(unit.Visual, "m_Barks", "voiceGuid");
            Reference<BlueprintItemEquipmentHandReference>(unit.Body, "m_PrimaryHand", "primaryHandGuid");
            Reference<BlueprintItemEquipmentHandReference>(unit.Body, "m_SecondaryHand", "secondaryHandGuid");
            Reference<BlueprintItemArmorReference>(unit.Body, "m_Armor", "armorGuid");
            applied = true;
            mod.Logger.Log($"Applied {Edits.Count} changes to {unit.name} {unit.AssetGuid}");
        }
        catch (Exception e)
        {
            while (undo.Count != 0) undo.Pop()();
            mod.Logger.Error(e.ToString());
        }
    }
}
