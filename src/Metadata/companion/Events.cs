using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Quests;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace CompanionMod;

public static partial class Entry
{
    static readonly HashSet<string> Running = new();
    static BlueprintUnlockableFlag Marker(string key) =>
        Content["ids"]["Played_" + key] != null && Content["flagKeys"].Values<string>().Contains("Played_" + key)
            ? Lookup<BlueprintUnlockableFlag>("Played_" + key) : null;

    // Validate the entire sequence before changing the journal or granting a reward.
    static List<Action> Plan(string key, JToken spec)
    {
        var player = Game.Instance.Player;
        var book = player.QuestBook;
        var todo = new List<Action>();
        if (spec["travel"] != null)
        {
            bool entering = (string)spec["travel"] == "enter";
            todo.Add(() => QueueJourney(entering));
        }
        var goals = new Dictionary<string, QuestObjectiveState>();
        var flags = new Dictionary<string, int>();
        var finished = new HashSet<BlueprintQuest>();
        foreach (var action in spec["actions"] ?? new JArray())
        {
            var pair = Entries(action).Single();
            var arg = pair.Value;
            switch (pair.Name)
            {
                case "give":
                case "complete":
                case "fail":
                    var goal = Lookup<BlueprintQuestObjective>((string)arg);
                    var quest = goal.Quest;
                    var parent = book.GetQuestState(quest);
                    var current = goals.TryGetValue((string)arg, out var pending) ? pending : book.GetObjectiveState(goal);
                    var expected = pair.Name == "give" ? QuestObjectiveState.None : QuestObjectiveState.Started;
                    if (current != expected || finished.Contains(quest) || parent is QuestState.Completed or QuestState.Failed)
                        throw new InvalidOperationException($"{key}.{pair.Name} expects {arg}={expected}, QuestBook={current}, {quest.name}={parent}");
                    var next = pair.Name == "give" ? QuestObjectiveState.Started :
                        pair.Name == "complete" ? QuestObjectiveState.Completed : QuestObjectiveState.Failed;
                    goals[(string)arg] = next;
                    if (goal.IsFinishParent && next != QuestObjectiveState.Started) finished.Add(quest);
                    todo.Add(() => {
                        if (next == QuestObjectiveState.Started) book.GiveObjective(goal);
                        else if (next == QuestObjectiveState.Completed) book.CompleteObjective(goal);
                        else book.FailObjective(goal);
                        if (book.GetObjectiveState(goal) != next) throw new InvalidOperationException("Objective rejected " + arg);
                    });
                    break;
                case "set":
                case "add":
                    foreach (var change in Entries(arg))
                    {
                        var flag = Lookup<BlueprintUnlockableFlag>(change.Name);
                        int old = flags.TryGetValue(change.Name, out var value) ? value : flag.Value;
                        int amount = FlagValue(change.Name, change.Value);
                        int target = pair.Name == "add" ? checked(old + amount) : amount;
                        if (Story["stages"]?[change.Name] != null)
                        {
                            var previous = Stage(change.Name, old);
                            if (previous == null || (bool?)previous.Value["final"] == true && old != target ||
                                flags.ContainsKey(change.Name) && old != target)
                                throw new InvalidOperationException($"{key} requests {change.Name}={change.Value}, saved or planned {previous?.Name} ({old})");
                        }
                        flags[change.Name] = target;
                        todo.Add(() => flag.Value = target);
                    }
                    break;
                case "money": todo.Add(() => player.GainMoney((int)arg)); break;
                default: throw new InvalidOperationException(pair.Name);
            }
        }
        return todo;
    }

    static bool Available(string key)
    {
        if (Running.Contains(key)) return false;
        try
        {
            var spec = Story["events"][key];
            if (Marker(key)?.IsUnlocked == true) { Report(key, "played"); return false; }
            var reason = Evaluate(spec["when"]);
            if (reason == null && spec["travel"] != null)
                reason = JourneyBlocked((string)spec["travel"] == "enter");
            if (reason != null) { Report(key, "blocked", reason); return false; }
            Plan(key, spec);
            Report(key, "available");
            return true;
        }
        catch (Exception e) { Report(key, "conflict", e.Message); return false; }
    }

    static bool Fire(string key)
    {
        if (!Available(key) || !Running.Add(key)) return false;
        try
        {
            var spec = Story["events"][key];
            var todo = Plan(key, spec);
            // The game raises callbacks synchronously. Never issue a second reward on re-entry.
            Marker(key)?.Unlock();
            foreach (var apply in todo) apply();
            Report(key, "applied", spec["actions"]?.ToString(Formatting.None));
            return true;
        }
        catch (Exception e)
        {
            mod.Logger.Error($"Event {key} failed. Reload the previous save. {e}");
            Report(key, "failed", e.Message);
            return false;
        }
        finally { Running.Remove(key); }
    }
}
