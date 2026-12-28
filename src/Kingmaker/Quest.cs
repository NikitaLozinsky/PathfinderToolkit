using System;
using System.IO;
using System.Collections.Generic;
using HarmonyLib;
using Kingmaker.UI.SettingsUI;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Quests;
using Kingmaker.EntitySystem.Persistence;

namespace PathfinderToolkit;

internal static partial class SaveProfile
{
    private const string Prologue="0a89ba823d7eab045949d98cf22dcd2c";
    private const string Goal="319ba8947403b03429e749f07aeb0af4";
    private static bool changed;
    private static readonly bool ReadOnly = Array.IndexOf(Environment.GetCommandLineArgs(), "-pfkmreadonly") >= 0;

    private static bool CheckKmWrite(string ___m_FolderName)
    {
        // LoadRoutine rewrites LoadedTimes in the input header. Keep the copy immutable.
        if (loading && !requested && ___m_FolderName==InputPath) return false;
        CheckZip(___m_FolderName);
        return true;
    }

    private static bool ObserveQuest(Wire r,string arg)
    {
        var game=Game.Instance;
        if (game.Player.StartPreset?.AssetGuid!="d673702583d8ca14db0cd2f30363b7d3")
        {r.state="blocked";r.reason="wrong_campaign";return false;}
        if (ReadOnly)
        {
            if (r.command.StartsWith("dialog_",StringComparison.Ordinal))
            {
                r.control=KmDialog.Handle(r.command,arg,r.area);
                return false;
            }
            if (r.command=="save" || r.command=="quest_complete" || r.command=="auto_check")
            {r.state="blocked";r.reason="read_only";return false;}
            return true;
        }
        if (r.command.StartsWith("dialog_",StringComparison.Ordinal))
        {r.state="blocked";r.reason="wrong_profile";return false;}
        var book=game.Player.QuestBook;
        var goal=ResourcesLibrary.TryGetBlueprint<BlueprintQuestObjective>(Goal);
        if (!goal || r.area!=Prologue)
        {r.state="blocked";r.reason="wrong_campaign";return false;}
        r.objective=Goal;
        r.objectiveState=book.GetObjectiveState(goal).ToString();
        r.questState=book.GetQuestState(goal.Quest).ToString();
        if (r.command=="auto_check")
        {
            // Exercise rotation with synthetic metadata, never with the player's actual autosaves.
            var manager=new SaveManager();
            var slots=(List<SaveInfo>)AccessTools.Field(typeof(SaveManager),"m_SavedGames").GetValue(manager);
            int count=Math.Max(2,(int)Math.Ceiling(SettingsRoot.Instance.AutosaveSlots.CurrentValue));
            if (count>100) throw new InvalidOperationException("auto_limit");
            slots.Add(new SaveInfo {Type=SaveInfo.SaveType.Auto, GameId="other"});
            for (int i=count;i>0;i--)
                slots.Add(new SaveInfo {Type=SaveInfo.SaveType.Auto, GameId=r.gameId, SystemSaveTime=DateTime.MinValue.AddDays(i)});
            var auto=manager.GetNextAutoslot();
            if (auto!=slots[count] || manager.SaveRoutine(auto,true).MoveNext() ||
                auto.IsActuallySaved || Directory.GetFiles(root).Length!=1)
                throw new InvalidOperationException("auto_not_blocked");
            r.reason="auto_blocked";
        }
        if (r.command=="quest_complete")
        {
            if (arg!=Goal || r.objectiveState!="Started" || r.questState!="Started" || !game.SaveManager.IsSaveAllowed())
            {r.state="blocked";r.reason="quest_precondition";return false;}
            book.CompleteObjective(goal);
            r.objectiveState=book.GetObjectiveState(goal).ToString();
            r.questState=book.GetQuestState(goal.Quest).ToString();
            changed=r.objectiveState=="Completed";
        }
        if (r.command=="save" && (!changed || r.objectiveState!="Completed"))
        {r.state="blocked";r.reason="no_transition";return false;}
        return true;
    }
}
