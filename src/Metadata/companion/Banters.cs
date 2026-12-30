using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.BarkBanters;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Root;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Newtonsoft.Json.Linq;

namespace CompanionMod;

public static partial class Entry
{
    sealed class AtCamp : Condition
    {
        public string Key;
        protected override string GetConditionCaption() => Key;
        protected override bool CheckCondition()
        {
            var row = Story["banters"][Key];
            var states = Game.Instance.Player.Camping;
            int interval = (int?)row["interval"] ?? 0;
            if (interval > 0 && states.PlayedBanters.TryGetValue(Lookup<BlueprintBarkBanter>(Key), out var previous) &&
                states.OverallCampsCount - previous < interval) return false;
            return Entry.Check(Key, row["when"]);
        }
    }

    static void BuildBanters(List<BlueprintScriptableObject> blueprints)
    {
        foreach (var row in Entries(Story["banters"]))
        {
            var key = row.Name;
            var data = row.Value;
            var reply = new BlueprintBarkBanter.BanterResponseEntry {
                Response = StoryText(key + ".reply"), ResponseCondition = new ConditionsChecker { Conditions = Array.Empty<Condition>() }
            };
            Set(reply, "m_Unit", Ref<BlueprintUnitReference>(GuidOf((string)data["respondent"])));
            var banter = new BlueprintBarkBanter {
                name = InternalName(key), AssetGuid = BlueprintGuid.Parse(Id(key)),
                FirstPhrase = new[] { StoryText(key + ".text") }, Responses = new[] { reply },
                Conditions = new BanterConditions {
                    Trigger = BanterTrigger.Always, ResponseRequired = true, Unique = (bool?)data["unique"] ?? true,
                    ExtraConditions = new ConditionsChecker { Conditions = new Condition[] {
                        new AtCamp { Key = key, name = "$Camp" + key }
                    }}
                }
            };
            Set(banter, "m_Unit", Ref<BlueprintUnitReference>(GuidOf((string)data["speaker"])));
            Set(banter, "m_Weight", (float?)data["weight"] ?? 1f);
            blueprints.Add(banter);
        }
    }

    static void InstallBanters()
    {
        var ids = Entries(Story["banters"]).Select(p => Id(p.Name)).ToArray();
        if (ids.Length == 0) return;
        var root = BlueprintRoot.Instance.Camping;
        var field = AccessTools.Field(typeof(CampingRoot), "m_AllBanters");
        var list = ((BlueprintBarkBanterReference[])field.GetValue(root)).ToList();
        foreach (string id in ids)
            if (!list.Any(b => b?.Guid.ToString() == id)) list.Add(Ref<BlueprintBarkBanterReference>(id));
        field.SetValue(root, list.ToArray());
    }

}
