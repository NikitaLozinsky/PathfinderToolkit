using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.Items;
using Kingmaker.UI.MVVM._PCView.Party;

namespace PathfinderToolkit;

internal static class PartyProbe
{
    // UnitBody.CollectAllSlots stores hand pairs, worn items, then quick slots.
    private static readonly string[] Worn = { "Armor", "Shirt", "Belt", "Head", "Glasses", "Feet",
        "Gloves", "Neck", "Ring1", "Ring2", "Wrist", "Shoulders" };

    private static string SlotName(UnitBody body, int index)
    {
        int hands = body.HandsEquipmentSets.Count * 2;
        if (index < hands) return (index % 2 == 0 ? "PrimaryHand" : "SecondaryHand") + index / 2;
        index -= hands;
        return index < Worn.Length ? Worn[index] : "Quick" + (index - Worn.Length);
    }

    internal static void Read(Wire reply)
    {
        var player = Game.Instance.Player;
        var issues = new List<string>();
        var rows = new List<PartyMember>();
        void Add(UnitEntityData unit, string role)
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
                Add(unit, unit == player.MainCharacter.Value ? "hero" : "party");
        }
        catch (Exception ex) { issues.Add("party:" + ex.GetType().Name); }
        try
        {
            foreach (var unit in player.RemoteCompanions)
                if (!unit.IsPet) Add(unit, "reserve");
        }
        catch (Exception ex) { issues.Add("reserve:" + ex.GetType().Name); }
        reply.roster = rows.ToArray();
        try
        {
            var views = UnityEngine.Object.FindObjectsOfType<PartyCharacterPCView>()
                .Where(v => v.isActiveAndEnabled && v.HasUnit && !v.UnitEntityData.IsPet)
                .Select(v => v.UnitEntityData.UniqueId).ToArray();
            if (views.Length == 0) issues.Add("portraits_unavailable");
            else reply.portraits = views;
        }
        catch (Exception ex) { issues.Add("portraits:" + ex.GetType().Name); }
        reply.partyIssues = issues.ToArray();
    }
}
