// Authored extension hooks for RainCourier.
// This file is created once by companion_scaffold.py and is NEVER overwritten on regeneration.
using Kingmaker.Blueprints;
using Kingmaker.Localization;

namespace RainCourier;

public static partial class Entry
{
    static partial void OnLocalizeCustom(LocalizationPack pack, bool isRussian)
    {
        // Add custom localized lines here; regeneration preserves this file.
    }

    static partial void OnUnitBuilt(BlueprintUnit unit, bool isCompanion)
    {
        // Customize unit facts, visual overrides or components here.
    }
}
