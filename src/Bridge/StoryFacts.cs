using System;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.Etudes;
using Kingmaker.BarkBanters;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Items;
using Kingmaker.Blueprints.Quests;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.UnitLogic.Parts;
using Newtonsoft.Json.Linq;

namespace PathfinderToolkit;

internal static partial class Control
{
    // Query native state, independently of any companion's implementation or diagnostics.
    static void StoryFacts(ActionState job)
    {
        if (job.Args["guids"] is not JArray list || list.Count is < 1 or > 48 ||
            list.Any(t => t.Type != JTokenType.String || !Guid.TryParseExact((string)t, "N", out _)) ||
            list.Values<string>().Distinct(StringComparer.OrdinalIgnoreCase).Count() != list.Count)
            throw new ArgumentException("invalid_guids");
        var game = Game.Instance;
        var player = game.Player;
        object Read(string id)
        {
            var bp = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(id));
            object State()
            {
                switch (bp)
                {
                    case BlueprintBarkBanter banter:
                        return new { played = player.Camping.PlayedBanters.TryGetValue(banter, out int when),
                            last = when, camps = player.Camping.OverallCampsCount };
                    case BlueprintUnlockableFlag flag: return new { unlocked = flag.IsUnlocked, value = flag.Value };
                    case BlueprintQuest q: return player.QuestBook.GetQuestState(q).ToString();
                    case BlueprintQuestObjective goal: return player.QuestBook.GetObjectiveState(goal).ToString();
                    case BlueprintCue cue: return player.Dialog.ShownCues.Contains(cue);
                    case BlueprintAnswer answer: return player.Dialog.SelectedAnswers.Contains(answer);
                    case BlueprintItem item: return player.Inventory.Count(item);
                    case BlueprintEtude e: return player.EtudesSystem.EtudeIsCompleted(e) ? "Completed" :
                        player.EtudesSystem.EtudeIsStarted(e) ? "Started" : "None";
                    case BlueprintUnit unit:
                        return player.AllCrossSceneUnits.Where(u => !u.DestroyMark && u.OriginalBlueprint == unit)
                            .Select(u => new { instance = u.UniqueId, role = u.Get<UnitPartCompanion>()?.State.ToString(),
                                alive = !u.Descriptor.State.IsDead, inGame = u.IsInGame, view = u.View != null }).ToArray();
                    default: return null;
                }
            }
            object journal = null;
            if (bp is BlueprintQuest quest)
                journal = new { title = quest.Title?.ToString(), description = quest.Description?.ToString(),
                    completion = quest.CompletionText?.ToString(), group = quest.Group.ToString() };
            else if (bp is BlueprintQuestObjective objective)
                journal = new { title = objective.Title?.ToString(), description = objective.Description?.ToString(),
                    final = objective.IsFinishParent };
            var local = bp is BlueprintUnit actor ? game.LoadedAreaState.AllEntityData.OfType<UnitEntityData>()
                .Where(u => !u.DestroyMark && u.OriginalBlueprint == actor && !player.AllCrossSceneUnits.Contains(u))
                .Take(20).Select(u => new { instance = u.UniqueId, alive = !u.Descriptor.State.IsDead, inGame = u.IsInGame,
                    view = u.View != null, enemy = u.IsPlayersEnemy }).ToArray() : null;
            return new { id, kind = bp?.GetType().Name, name = bp?.name, state = State(), journal, local };
        }
        job.Finish("ok", new { chapter = player.Chapter, money = player.Money, alignment = player.Alignment.ToString(),
            mythic = player.MainCharacter.Value.Progression.LastMythicClass?.AssetGuid.ToString(),
            mode = game.CurrentMode.ToString(), encounter = game.LoadedAreaState.Encounter?.Blueprint?.AssetGuid.ToString(),
            dialog = game.DialogController.Dialog?.AssetGuid.ToString(),
            cue = game.DialogController.CurrentCue?.AssetGuid.ToString(), facts = list.Values<string>().Select(Read).ToArray() });
    }
}
