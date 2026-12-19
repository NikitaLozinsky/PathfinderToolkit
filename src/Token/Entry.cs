using System;
using HarmonyLib;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.Modding;
using Kingmaker.ResourceLinks;
using PathfinderToolkit.Generated;
using UnityEngine;
using UnityModManagerNet;

namespace PathfinderToken;

public sealed class TokenVisualComponent : BlueprintComponent
{
    public PrefabLink Prefab = new PrefabLink();
}

[HarmonyPatch]
public static class Entry
{
    public const string PrefabAssetId = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01";
    public const string IconAssetId = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b03";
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
            var id = BlueprintGuid.Parse(BlueprintIds.Id_Token);
            var old = ResourcesLibrary.TryGetBlueprint(id);
            if (old != null)
            {
                if (ReferenceEquals(old, token)) return;
                throw new InvalidOperationException("Blueprint GUID conflict: " + id);
            }
            var agate = ResourcesLibrary.TryGetBlueprint<BlueprintItem>("b1cae77a29e4503438dc200b6b8a007e");
            if (agate?.Icon == null) throw new InvalidOperationException("Missing Agate icon");
            var item = new BlueprintItem { name = BlueprintIds.Name_Token, AssetGuid = id };
            void Set(string field, object value) => AccessTools.Field(typeof(BlueprintItem), field).SetValue(item, value);
            Set("m_DisplayNameText", new LocalizedString { Key = NameKey });
            Set("m_DescriptionText", new LocalizedString { Key = DescriptionKey });
            Set("m_FlavorText", new LocalizedString());
            Set("m_NonIdentifiedNameText", new LocalizedString());
            Set("m_NonIdentifiedDescriptionText", new LocalizedString());
            Set("m_ShardItem", new BlueprintItemReference());
            var customIcon = TryLoadCustomIcon();
            Set("m_Icon", customIcon ?? agate.Icon);
            Set("m_Cost", 0);
            item.ComponentsArray = new BlueprintComponent[]
            {
                new TokenVisualComponent { Prefab = new PrefabLink { AssetId = PrefabAssetId } }
            };
            item.OnEnable();
            ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(id, item);
            token = item;
            mod.Logger.Log($"Registered {id}, MVID {typeof(Entry).Module.ModuleVersionId}, customIcon={(customIcon != null ? customIcon.name : "fallback:Agate")}, prefab={PrefabAssetId}");
        }
        catch (Exception e)
        {
            mod.Logger.Error(e.ToString());
        }
    }

    [HarmonyPostfix, HarmonyPatch(typeof(OwlcatModificationsManager), nameof(OwlcatModificationsManager.Start))]
    private static void BindCustomIconAfterOmm()
    {
        try
        {
            if (token == null) return;
            var customIcon = TryLoadCustomIcon();
            if (customIcon != null)
            {
                AccessTools.Field(typeof(BlueprintItem), "m_Icon").SetValue(token, customIcon);
                mod?.Logger.Log($"Bound custom OMM icon {customIcon.name} ({IconAssetId}) to PathfinderToken");
            }
        }
        catch (Exception e)
        {
            mod?.Logger.Error(e.ToString());
        }
    }

    private static Sprite TryLoadCustomIcon()
    {
        var manager = OwlcatModificationsManager.Instance;
        try
        {
            var bundle = manager?.GetBundleNameForAsset(IconAssetId);
            if (bundle == null) return null;
            var owner = Array.Find(manager.AppliedModifications, m => m.GetBundleNameForAsset(IconAssetId) == bundle);
            if (owner == null || !owner.Bundles.Contains(bundle))
            {
                mod.Logger.Error($"Отсутствует Bundles/{bundle}. Восстановите пакет PathfinderTokenAssets и перезапустите игру. Используется иконка агата.");
                return null;
            }
            var holder = ResourcesLibrary.TryGetResource<GameObject>(IconAssetId, ignorePreloadWarning: true);
            return holder?.GetComponent<SpriteRenderer>()?.sprite ??
                ResourcesLibrary.TryGetResource<Sprite>(IconAssetId, ignorePreloadWarning: true);
        }
        catch (Exception ex)
        {
            mod.Logger.Error($"Не удалось загрузить иконку {IconAssetId}. Используется иконка агата. {ex}");
            return null;
        }
    }
}
