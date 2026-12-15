using System;
using HarmonyLib;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using UnityModManagerNet;

namespace PathfinderToken;

[HarmonyPatch]
public static class Entry
{
    private const string NameKey = "PathfinderToolkit.Token.Name";
    private const string DescriptionKey = "PathfinderToolkit.Token.Description";
    private static UnityModManager.ModEntry mod;
    private static BlueprintItem token;

    public static bool Load(UnityModManager.ModEntry entry)
    {
        const string prefix = "-pfkit=";
        var arg = Array.Find(Environment.GetCommandLineArgs(), s => s.StartsWith(prefix, StringComparison.Ordinal));
        if (!Array.Exists(Environment.GetCommandLineArgs(), a => a.StartsWith("-pfprofile=", StringComparison.Ordinal)) ||
            !Guid.TryParseExact(arg?.Substring(prefix.Length), "N", out _))
        {
            entry.Logger.Log("Inactive: no test session");
            return true;
        }
        mod = entry;
        var harmony = new Harmony(entry.Info.Id);
        try
        {
            harmony.PatchAll(typeof(Entry).Assembly);
            Localize(LocalizationManager.CurrentPack);
            return true;
        }
        catch (Exception e)
        {
            entry.Logger.Error(e.ToString());
            harmony.UnpatchAll(entry.Info.Id);
            return false;
        }
    }

    [HarmonyPostfix, HarmonyPatch(typeof(LocalizationManager), nameof(LocalizationManager.LoadPack),
        new[] { typeof(Locale) })]
    private static void Localize(LocalizationPack __result)
    {
        if (__result == null || __result.Locale == Locale.Sound) return;
        bool ru = __result.Locale == Locale.ruRU;
        __result.PutString(NameKey, ru ? "Жетон исследователя" : "Explorer's Token");
        __result.PutString(DescriptionKey, ru ? "Памятный жетон экспедиции." : "A souvenir from the expedition.");
    }

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache), nameof(BlueprintsCache.Init))]
    private static void Register()
    {
        try
        {
            var id = BlueprintGuid.Parse("94c78aad3d124516bd300efd60b86fb2");
            var old = ResourcesLibrary.TryGetBlueprint(id);
            if (old != null)
            {
                if (ReferenceEquals(old, token)) return;
                throw new InvalidOperationException("Blueprint GUID conflict: " + id);
            }
            var agate = ResourcesLibrary.TryGetBlueprint<BlueprintItem>("b1cae77a29e4503438dc200b6b8a007e");
            if (agate?.Icon == null) throw new InvalidOperationException("Missing Agate icon");
            var item = new BlueprintItem { name = "PathfinderToken", AssetGuid = id };
            void Set(string field, object value) => AccessTools.Field(typeof(BlueprintItem), field).SetValue(item, value);
            Set("m_DisplayNameText", new LocalizedString { Key = NameKey });
            Set("m_DescriptionText", new LocalizedString { Key = DescriptionKey });
            Set("m_FlavorText", new LocalizedString());
            Set("m_NonIdentifiedNameText", new LocalizedString());
            Set("m_NonIdentifiedDescriptionText", new LocalizedString());
            Set("m_ShardItem", new BlueprintItemReference());
            Set("m_Icon", agate.Icon);
            Set("m_Cost", 0);
            item.OnEnable();
            ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(id, item);
            token = item;
            mod.Logger.Log($"Registered {id}, MVID {typeof(Entry).Module.ModuleVersionId}");
        }
        catch (Exception e)
        {
            mod.Logger.Error(e.ToString());
        }
    }
}
