// Authored extension hooks for LanternWarden.
// This file is created once by companion_scaffold.py and is NEVER overwritten on regeneration.
using Kingmaker.Blueprints;
using Kingmaker.Localization;

namespace LanternWarden;

public static partial class Entry
{
    static partial void OnLocalizeCustom(LocalizationPack pack, bool isRussian)
    {
        pack.PutString(StoryText("PrismLight").Key, isRussian ? "Свет призмы" : "Prism light");
        pack.PutString(StoryText("PrismHelp").Key, isRussian
            ? "Пока походная призма у отряда, Мира может направить её свет на скрытые детали и получить бонус проницательности +2 к Вниманию."
            : "While the party carries the prism, Mira can focus its light on hidden details for a +2 insight bonus to Perception.");
    }

    static partial void OnUnitBuilt(BlueprintUnit unit, bool isCompanion)
    {
        // Customize unit facts, visual overrides or components here.
    }
}
