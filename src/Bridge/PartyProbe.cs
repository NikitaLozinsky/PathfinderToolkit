using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Items;
using Kingmaker.UI.MVVM._PCView.Party;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace PathfinderToolkit;

internal static class PartyProbe
{
    // UnitBody.CollectAllSlots stores hand pairs, worn items, then quick slots.
    private static readonly string[] Worn = { "Armor", "Shirt", "Belt", "Head", "Glasses", "Feet",
        "Gloves", "Neck", "Ring1", "Ring2", "Wrist", "Shoulders" };

    private static readonly FieldInfo LifePortraitField = AccessTools.Field(typeof(UnitPortraitPartView), "m_LifePortrait");
    private static readonly FieldInfo DeadPortraitField = AccessTools.Field(typeof(UnitPortraitPartView), "m_DeadPortrait");

    internal static string SlotName(UnitBody body, int index)
    {
        int hands = body.HandsEquipmentSets.Count * 2;
        if (index < hands) return (index % 2 == 0 ? "PrimaryHand" : "SecondaryHand") + index / 2;
        index -= hands;
        return index < Worn.Length ? Worn[index] : "Quick" + (index - Worn.Length);
    }

    private static Dictionary<string, Sprite> ReadUiPortraitSprites(List<string> issues, out string[] portraitIds)
    {
        var map = new Dictionary<string, Sprite>(StringComparer.Ordinal);
        portraitIds = null;
        try
        {
            var views = UnityEngine.Object.FindObjectsOfType<PartyCharacterPCView>()
                .Where(v => v.isActiveAndEnabled && v.HasUnit && v.UnitEntityData != null && !v.UnitEntityData.IsPet)
                .ToArray();
            if (views.Length == 0)
            {
                issues.Add("portraits_unavailable");
                return map;
            }
            portraitIds = views.Select(v => v.UnitEntityData.UniqueId).ToArray();
            foreach (var v in views)
            {
                var uid = v.UnitEntityData.UniqueId;
                if (string.IsNullOrEmpty(uid) || map.ContainsKey(uid)) continue;
                try
                {
                    var partView = v.GetComponentInChildren<UnitPortraitPartView>(true);
                    Sprite sprite = null;
                    if (partView != null)
                    {
                        var lifeImg = LifePortraitField?.GetValue(partView) as Image;
                        if (lifeImg != null && lifeImg.gameObject.activeInHierarchy && lifeImg.sprite != null)
                            sprite = lifeImg.sprite;
                        if (sprite == null)
                        {
                            var deadImg = DeadPortraitField?.GetValue(partView) as Image;
                            if (deadImg != null && deadImg.sprite != null)
                                sprite = deadImg.sprite;
                        }
                        if (sprite == null && lifeImg != null)
                            sprite = lifeImg.sprite;
                    }
                    map[uid] = sprite;
                }
                catch (Exception ex) { issues.Add($"portrait_ui:{uid}:{ex.GetType().Name}"); }
            }
        }
        catch (Exception ex) { issues.Add("portraits:" + ex.GetType().Name); }
        return map;
    }

    internal static UnitPortraitInfo ReadPortrait(UnitEntityData unit, Dictionary<string, Sprite> uiSprites, List<string> issues)
    {
        try
        {
            var uiSettings = unit?.UISettings;
            var bpGuid = uiSettings?.PortraitBlueprint?.AssetGuid.ToString();
            var portraitData = uiSettings?.Portrait;
            var customId = portraitData?.CustomId;
            var effectiveId = !string.IsNullOrEmpty(bpGuid) ? bpGuid : customId;
            var small = portraitData?.SmallPortrait;
            var crossSmall = unit?.CrossPortrait?.SmallPortrait;
            var info = new UnitPortraitInfo
            {
                id = effectiveId,
                blueprintGuid = bpGuid,
                customId = customId,
                isCustom = portraitData?.IsCustom ?? false,
                hasSmallSprite = small != null,
                smallSpriteName = small?.name,
                smallSpriteId = small != null ? small.GetInstanceID() : (int?)null
            };
            if (unit != null && uiSprites != null && !string.IsNullOrEmpty(unit.UniqueId) &&
                uiSprites.TryGetValue(unit.UniqueId, out var uiSprite))
            {
                info.uiSpriteName = uiSprite?.name;
                info.uiSpriteId = uiSprite != null ? uiSprite.GetInstanceID() : (int?)null;
                info.uiMatchesUnit = uiSprite != null &&
                    (ReferenceEquals(uiSprite, crossSmall) || ReferenceEquals(uiSprite, small));
            }
            return info;
        }
        catch (Exception ex)
        {
            issues.Add($"portrait:{unit?.UniqueId}:{ex.GetType().Name}");
            return null;
        }
    }

    internal static UnitBuffInfo[] ReadBuffs(UnitEntityData unit, List<string> issues)
    {
        var list = new List<UnitBuffInfo>();
        try
        {
            if (unit?.Buffs == null) return list.ToArray();
            foreach (var buff in unit.Buffs.Enumerable)
            {
                if (buff == null || !buff.Active) continue;
                try
                {
                    var bp = buff.Blueprint;
                    Sprite icon = buff.Icon;
                    Sprite bpIcon = bp?.Icon;
                    list.Add(new UnitBuffInfo
                    {
                        guid = bp?.AssetGuid.ToString(),
                        name = bp?.name,
                        iconName = icon?.name,
                        hasIcon = icon != null,
                        isCustomIcon = icon != null && !ReferenceEquals(icon, bpIcon),
                        iconId = icon != null ? icon.GetInstanceID() : (int?)null
                    });
                }
                catch (Exception ex) { issues.Add($"buff:{unit.UniqueId}:{ex.GetType().Name}"); }
            }
        }
        catch (Exception ex) { issues.Add($"buffs:{unit?.UniqueId}:{ex.GetType().Name}"); }
        return list.ToArray();
    }

    internal static UnitActivatableAbilityInfo[] ReadActivatableAbilities(UnitEntityData unit, List<string> issues)
    {
        var list = new List<UnitActivatableAbilityInfo>();
        try
        {
            if (unit?.ActivatableAbilities == null) return list.ToArray();
            foreach (var ab in unit.ActivatableAbilities.Enumerable)
            {
                if (ab == null) continue;
                try
                {
                    var bp = ab.Blueprint;
                    Sprite icon = ab.Icon;
                    Sprite bpIcon = bp?.Icon;
                    list.Add(new UnitActivatableAbilityInfo
                    {
                        guid = bp?.AssetGuid.ToString(),
                        name = bp?.name,
                        isOn = ab.IsOn,
                        isStarted = ab.IsStarted,
                        isAvailable = ab.IsAvailable,
                        buffGuid = bp?.Buff?.AssetGuid.ToString(),
                        iconName = icon?.name,
                        hasIcon = icon != null,
                        isCustomIcon = icon != null && !ReferenceEquals(icon, bpIcon),
                        iconId = icon != null ? icon.GetInstanceID() : (int?)null
                    });
                }
                catch (Exception ex) { issues.Add($"ability:{unit.UniqueId}:{ex.GetType().Name}"); }
            }
        }
        catch (Exception ex) { issues.Add($"abilities:{unit?.UniqueId}:{ex.GetType().Name}"); }
        return list.ToArray();
    }

    internal static void Read(Wire reply)
    {
        var player = Game.Instance.Player;
        var issues = new List<string>();
        var uiSprites = ReadUiPortraitSprites(issues, out var portraitIds);
        var rows = new List<PartyMember>();
        void Add(UnitEntityData unit, string role, bool includeFacts)
        {
            var row = new PartyMember { role = role };
            rows.Add(row);
            try
            {
                row.instance = unit?.UniqueId;
                row.guid = unit?.Blueprint?.AssetGuid.ToString();
                row.originalGuid = unit?.OriginalBlueprint?.AssetGuid.ToString();
                if (string.IsNullOrEmpty(row.originalGuid)) issues.Add($"original_identity:{rows.Count}");
                if (string.IsNullOrEmpty(row.instance) || string.IsNullOrEmpty(row.guid))
                    issues.Add($"identity:{rows.Count}");
                if (unit == null) return;
                row.name = unit.CharacterName;
                row.level = unit.Progression?.CharacterLevel;
                row.travelling = player.PartyCharacters.Any(r => r.Value == unit);
                row.capital = player.CapitalPartyMode;
                row.inGame = unit.IsInGame;
                row.raceGuid = unit.Progression?.Race?.AssetGuid.ToString();
                row.portrait = ReadPortrait(unit, uiSprites, issues);
                if (includeFacts)
                {
                    row.buffs = ReadBuffs(unit, issues);
                    row.activatableAbilities = ReadActivatableAbilities(unit, issues);
                }
                var body = unit.Body;
                row.handSet = body.CurrentHandEquipmentSetIndex;
                bool knownLayout = body.EquipmentSlots.Count ==
                    body.HandsEquipmentSets.Count * 2 + Worn.Length + body.QuickSlots.Length;
                if (!knownLayout) issues.Add($"slot_layout:{row.instance}");
                row.equipment = body.EquipmentSlots.Select((slot, index) =>
                {
                    var item = new EquipmentSlot { slot = knownLayout ? SlotName(body, index) : null };
                    try
                    {
                        var value = slot.MaybeItem;
                        item.occupied = value != null;
                        item.guid = value?.Blueprint?.AssetGuid.ToString();
                        if (value != null && item.guid == null) issues.Add($"item_guid:{row.instance}:{index}");
                    }
                    catch (Exception ex) { issues.Add($"slot:{row.instance}:{index}:{ex.GetType().Name}"); }
                    return item;
                }).ToArray();
            }
            catch (Exception ex) { issues.Add($"member:{rows.Count}:{ex.GetType().Name}"); }
        }

        // PartyCharacters retains the travelling party even in capital mode.
        try
        {
            foreach (var unit in player.Party)
                Add(unit, unit == player.MainCharacter.Value ? "hero" : "party", includeFacts: true);
        }
        catch (Exception ex) { issues.Add("party:" + ex.GetType().Name); }
        try
        {
            foreach (var unit in player.RemoteCompanions)
                if (!unit.IsPet) Add(unit, "reserve", includeFacts: false);
        }
        catch (Exception ex) { issues.Add("reserve:" + ex.GetType().Name); }
        reply.roster = rows.ToArray();
        reply.portraits = portraitIds;
        reply.partyIssues = issues.ToArray();
    }

    internal static void ReadUnit(Wire reply, string arg)
    {
        var issues = new List<string>();
        string roleFilter = null, instanceFilter = null, blueprintFilter = null, raceFilter = null;
        int index = 0;

        string raw = string.IsNullOrWhiteSpace(arg) ? "hero" : arg.Trim();
        if (raw.StartsWith("{", StringComparison.Ordinal))
        {
            try
            {
                var obj = JObject.Parse(raw);
                roleFilter = (string)obj["role"];
                instanceFilter = (string)obj["instance"];
                blueprintFilter = (string)obj["blueprintGuid"];
                raceFilter = (string)obj["raceGuid"];
                if (obj["index"] != null) index = (int)obj["index"];
            }
            catch (Exception ex)
            {
                reply.unit = new UnitStateSnapshot { matchedCount = 0, issues = new[] { "invalid_filter:" + ex.Message } };
                return;
            }
        }
        else if (raw == "hero")
        {
            roleFilter = "hero";
        }
        else if (raw.StartsWith("instance:", StringComparison.Ordinal))
        {
            instanceFilter = raw.Substring("instance:".Length);
        }
        else if (raw.StartsWith("blueprint:", StringComparison.Ordinal))
        {
            blueprintFilter = raw.Substring("blueprint:".Length);
        }
        else if (raw.StartsWith("race:", StringComparison.Ordinal))
        {
            raceFilter = raw.Substring("race:".Length);
        }
        else
        {
            reply.unit = new UnitStateSnapshot { matchedCount = 0, issues = new[] { "invalid_filter" } };
            return;
        }

        var player = Game.Instance.Player;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        var candidates = new List<(UnitEntityData Unit, string Role)>();
        void Offer(UnitEntityData u, string role)
        {
            if (u == null || string.IsNullOrEmpty(u.UniqueId) || !seen.Add(u.UniqueId)) return;
            candidates.Add((u, role));
        }

        var hero = player.MainCharacter.Value;
        Offer(hero, "hero");
        foreach (var u in player.Party) Offer(u, "party");
        foreach (var u in player.RemoteCompanions)
            if (u != null && !u.IsPet) Offer(u, "reserve");
        if (roleFilter == null || roleFilter == "area")
        {
            var areaUnits = Game.Instance.LoadedAreaState?.AllEntityData?.OfType<UnitEntityData>();
            if (areaUnits != null)
            {
                foreach (var u in areaUnits)
                    if (u != null && u.IsInGame && !u.DestroyMark) Offer(u, "area");
            }
        }

        bool Matches((UnitEntityData Unit, string Role) entry)
        {
            var u = entry.Unit;
            if (!string.IsNullOrEmpty(roleFilter))
            {
                if (roleFilter == "companion")
                {
                    if (entry.Role != "party" && entry.Role != "reserve") return false;
                }
                else if (!string.Equals(entry.Role, roleFilter, StringComparison.Ordinal))
                {
                    return false;
                }
            }
            if (!string.IsNullOrEmpty(instanceFilter) && !string.Equals(u.UniqueId, instanceFilter, StringComparison.Ordinal))
                return false;
            if (!string.IsNullOrEmpty(blueprintFilter))
            {
                var g = u.Blueprint?.AssetGuid.ToString();
                var og = u.OriginalBlueprint?.AssetGuid.ToString();
                if (!string.Equals(g, blueprintFilter, StringComparison.OrdinalIgnoreCase) &&
                    !string.Equals(og, blueprintFilter, StringComparison.OrdinalIgnoreCase))
                    return false;
            }
            if (!string.IsNullOrEmpty(raceFilter))
            {
                var rg = u.Progression?.Race?.AssetGuid.ToString();
                if (!string.Equals(rg, raceFilter, StringComparison.OrdinalIgnoreCase))
                    return false;
            }
            return true;
        }

        var matched = candidates.Where(Matches).ToList();
        if (index < 0 || index >= matched.Count)
        {
            reply.unit = new UnitStateSnapshot
            {
                matchedCount = matched.Count,
                issues = new[] { matched.Count == 0 ? "unit_not_found" : "index_out_of_range" }
            };
            return;
        }

        var uiSprites = ReadUiPortraitSprites(issues, out _);
        var target = matched[index];
        var unit = target.Unit;
        reply.unit = new UnitStateSnapshot
        {
            instance = unit.UniqueId,
            guid = unit.Blueprint?.AssetGuid.ToString(),
            originalGuid = unit.OriginalBlueprint?.AssetGuid.ToString(),
            name = unit.CharacterName,
            role = target.Role,
            raceGuid = unit.Progression?.Race?.AssetGuid.ToString(),
            portrait = ReadPortrait(unit, uiSprites, issues),
            buffs = ReadBuffs(unit, issues),
            activatableAbilities = ReadActivatableAbilities(unit, issues),
            matchedCount = matched.Count,
            issues = issues.ToArray()
        };
    }
}
