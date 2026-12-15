using System;
using HarmonyLib;
using Kingmaker.Localization.Shared;
using Kingmaker.PubSubSystem;
using Kingmaker.UI.MVVM._PCView.ServiceWindows.Inventory;
using Kingmaker.UI.MVVM._PCView.Slots;
using UnityEngine;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.Localization;
using UnityModManagerNet;

namespace PathfinderToolkit;

internal static class TokenProbe
{
    private const string Prefix = "-pftoken=";
    private static readonly string Expected = Array.Find(Environment.GetCommandLineArgs(),
        a => a.StartsWith(Prefix, StringComparison.Ordinal))?.Substring(Prefix.Length);

    internal static bool Enabled => Expected != null;
    private const string Id = "94c78aad3d124516bd300efd60b86fb2";

    internal static void Observe(Wire r, string root)
    {
        if (!Enabled && r.command != "inspect") return;
        if (!CheckBuild(r)) return;
        var inventory = Game.Instance.Player.Inventory;
        var item = ResourcesLibrary.TryGetBlueprint<BlueprintItem>(Id);
        r.tokenRegistered = item != null && item.AssetGuid.ToString() == Id;
        r.tokenLocale = LocalizationManager.CurrentPack.Locale.ToString();
        var stacks = inventory.Items.Where(i => i.Blueprint.AssetGuid.ToString() == Id).ToArray();
        r.tokenStacks = stacks.Select(i => i.Count).ToArray();
        r.tokenCount = item == null ? 0 : inventory.Count(item);
        if (!Enabled)
        {
            r.tokenActive = UnityModManager.FindMod("PathfinderToken")?.Active == true;
            return;
        }
        if (!r.tokenRegistered) { Block(r,"token_missing"); return; }
        if (r.command == "grant")
        {
            if (stacks.Length == 0 && r.tokenCount == 0)
            {
                inventory.Add(item, 1);
                stacks = inventory.Items.Where(i => i.Blueprint.AssetGuid.ToString() == Id).ToArray();
                r.tokenStacks = stacks.Select(i => i.Count).ToArray();
                r.tokenCount = inventory.Count(item);
            }
            if (r.tokenCount != 1 || stacks.Length != 1 || stacks[0].Count != 1)
            { Block(r,"token_count"); return; }
        }
        r.tokenName = item.Name;
        r.tokenDescription = item.Description;
        r.tokenIcon = item.Icon != null;
        if (r.command == "inspect")
        {
            var original = LocalizationManager.CurrentPack;
            string[] Read(Locale locale)
            {
                // Resolve the real item properties synchronously without changing persisted settings.
                var pack = original.Locale == locale ? original :
                    (LocalizationPack)AccessTools.Method(typeof(LocalizationManager), "LoadPack",
                        new[] { typeof(Locale) }).Invoke(null, new object[] { locale });
                if (pack == null || pack.Locale != locale) throw new InvalidOperationException("Missing pack " + locale);
                try
                {
                    LocalizationManager.CurrentPack = pack;
                    return new[] { item.Name, item.Description, stacks.FirstOrDefault()?.Name };
                }
                finally
                {
                    LocalizationManager.CurrentPack = original;
                    if (pack != original) pack.Dispose();
                }
            }
            r.tokenRu = Read(Locale.ruRU);
            r.tokenEn = Read(Locale.enGB);
            r.localeRestored = LocalizationManager.CurrentPack == original && item.Name == r.tokenName;
        }
        if (r.command == "inventory")
            EventBus.RaiseEvent<INewServiceWindowUIHandler>(h => h.HandleOpenInventory());
        if (r.command != "filter" && r.command != "capture") return;
        var view = UnityEngine.Object.FindObjectOfType<InventoryPCView>();
        if (!view || !view.IsBinded || stacks.Length != 1) { Block(r,"inventory_pending"); return; }
        var filter = view.GetComponentInChildren<ItemsFilterPCView>(true);
        if (!filter || !filter.IsBinded) { Block(r,"filter_pending"); return; }
        if (r.command == "filter")
            AccessTools.Method(typeof(ItemsFilterPCView),"SetSearchBarVisible").Invoke(filter,new object[]{true});
        var search = filter.GetComponentInChildren<ItemsFilterSearchPCView>();
        if (!search) { Block(r,"search_pending"); return; }
        var input = (TMPro.TMP_InputField)AccessTools.Field(typeof(ItemsFilterSearchPCView),"m_InputField").GetValue(search);
        if (r.command == "filter") input.text = item.Name;
        else if (input.text == item.Name)
        {
            r.output = "inventory.png";
            ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(root,r.output));
        }
        else Block(r,"filter_mismatch");
    }

    private static void Block(Wire r, string reason) { r.state = "blocked"; r.reason = reason; }

    internal static bool CheckBuild(Wire r)
    {
        if (Expected == null) return true;
        var mod = UnityModManager.FindMod("PathfinderToken");
        var assembly = mod?.Assembly;
        r.tokenActive = mod?.Active == true;
        r.tokenVersion = assembly?.GetName().Version.ToString(3);
        r.tokenMvid = assembly?.ManifestModule.ModuleVersionId.ToString();
        if (r.tokenActive && r.tokenMvid == Expected) return true;
        r.state = "blocked";
        r.reason = !r.tokenActive ? "token_inactive" : "token_mvid";
        return false;
    }
}
