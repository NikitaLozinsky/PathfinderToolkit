using System;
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

    internal static void Observe(Wire r)
    {
        if (Expected == null || !CheckBuild(r)) return;
        const string id = "94c78aad3d124516bd300efd60b86fb2";
        var item = ResourcesLibrary.TryGetBlueprint<BlueprintItem>(id);
        if (item == null || item.AssetGuid.ToString() != id)
        {
            r.state = "blocked";
            r.reason = "token_missing";
            return;
        }
        var inventory = Game.Instance.Player.Inventory;
        r.tokenLocale = LocalizationManager.CurrentPack.Locale.ToString();
        r.tokenName = item.Name;
        r.tokenDescription = item.Description;
        r.tokenIcon = item.Icon != null;
        r.tokenCount = inventory.Count(item);
        r.tokenStacks = inventory.Items.Where(i => i.Blueprint.AssetGuid.ToString() == id)
            .Select(i => i.Count).ToArray();
    }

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
