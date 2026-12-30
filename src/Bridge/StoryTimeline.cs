using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using HarmonyLib;
using Kingmaker;
using Kingmaker.AreaLogic.QuestSystem;
using Kingmaker.Blueprints;
using Kingmaker.Controllers.Dialog;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.PubSubSystem;
using Newtonsoft.Json;
#if !KINGMAKER
using Kingmaker.AreaLogic.Etudes;
#endif

namespace PathfinderToolkit;

// One writer in the isolated game, independent of the number/lifetime of CLI clients.
internal sealed class StoryTimeline : IDialogStartHandler, IDialogFinishHandler, IDialogCueHandler,
    ISelectAnswerHandler, IQuestHandler, IQuestObjectiveHandler, IUnlockHandler, IUnlockValueHandler
{
    private static StoryTimeline live;
    private static string lost;
    private readonly Harmony patches = new Harmony("PathfinderToolkit.StoryTimeline");
    private readonly JsonSerializer json = new JsonSerializer { NullValueHandling = NullValueHandling.Ignore };
    private IDisposable subscription;
    private StreamWriter log;
    private string session;
    private int seq;
    private bool loading = true, saving;
    private string dialog, cue, answer, openDialog, lastCue;
    private string[] lists;
    private int? during;

    internal static void Start(string root)
    {
        Interlocked.Exchange(ref lost, null);
        var t = live = new StoryTimeline { session = Path.GetFileName(root) };
        try
        {
            t.log = new StreamWriter(new FileStream(root + ".timeline.jsonl", FileMode.CreateNew,
                FileAccess.Write, FileShare.Read), new UTF8Encoding(false)) { AutoFlush = true };
            t.Emit("load_start");
            t.Emit("gap", value:"loading");
            t.subscription = EventBus.Subscribe(t);
            t.patches.Patch(AccessTools.Method(typeof(DialogController), nameof(DialogController.SelectAnswer)),
                prefix:new HarmonyMethod(typeof(StoryTimeline), nameof(BeforeChoice)),
                finalizer:new HarmonyMethod(typeof(StoryTimeline), nameof(AfterChoice)));
#if !KINGMAKER
            t.patches.Patch(AccessTools.Method(typeof(EtudeChangedEvent), nameof(EtudeChangedEvent.Raise)),
                prefix:new HarmonyMethod(typeof(StoryTimeline), nameof(EtudeChanged)));
#endif
        }
        catch (Exception ex)
        {
            t.Emit("gap", value:ex.GetType().Name);
            UnityEngine.Debug.LogException(ex);
            Stop();
        }
    }

    internal static void Fixture(string id, object details=null) => live?.Emit("lab", id, details ?? "staged_speakers");

    internal static void Disconnect(string reason) => Interlocked.Exchange(ref lost, reason);

    internal static void Tick()
    {
        var t = live;
        if (t == null) return;
        var reason = Interlocked.Exchange(ref lost, null);
        if (reason != null) t.Emit("gap", value:reason);
        var process = LoadingProcess.Instance;
        if (process.IsLoadingInProcess && process.CurrentProcessTag == LoadingProcessTag.Save)
        {
            if (!t.saving) t.Emit("save_start");
            t.saving = true;
            return;
        }
        if (t.saving) { t.saving = false; t.Emit("save_end"); }
        bool busy = process.IsLoadingInProcess || Game.Instance?.CurrentlyLoadedArea == null;
        if (busy == t.loading) return;
        t.loading = busy;
        t.openDialog = t.lastCue = null;
        t.ClearChoice();
        t.Emit(busy ? "load_start" : "load_end");
        if (busy) t.Emit("gap", value:"loading");
    }

    internal static void Stop()
    {
        var t = live;
        live = null;
        if (t == null) return;
        try
        {
            t.subscription?.Dispose();
            t.patches.UnpatchAll(t.patches.Id);
            t.Emit("stop");
        }
        catch (Exception ex) { UnityEngine.Debug.LogException(ex); }
        finally { t.log?.Dispose(); }
    }

    private void Emit(string kind, string guid=null, object value=null)
    {
        if (log == null) return;
        try
        {
            var game = Game.Instance;
            using var row = new StringWriter();
            json.Serialize(row, new {
                session, adapter=Entry.Adapter, seq=++seq, kind, guid, value, during,
                utc=DateTime.UtcNow.ToString("O"), frame=UnityEngine.Time.frameCount,
                gameTime=game?.Player?.GameTime.ToString("c"), area=game?.CurrentlyLoadedArea?.AssetGuid.ToString(),
                dialog=dialog ?? game?.DialogController?.Dialog?.AssetGuid.ToString() ?? openDialog,
                cue=cue ?? game?.DialogController?.CurrentCue?.AssetGuid.ToString() ?? lastCue, answer, lists
            });
            log.WriteLine(row.ToString());
        }
        catch (Exception ex)
        {
            UnityEngine.Debug.LogException(ex);
            log?.Dispose();
            log = null;
        }
    }

    // OnSelect can close the dialog before HandleSelectAnswer. Only the latter confirms a choice.
    private static void BeforeChoice(DialogController __instance, BlueprintAnswer answer)
    {
        var t = live;
        if (t == null || t.loading || answer == null) return;
        try
        {
            t.dialog = __instance.Dialog?.AssetGuid.ToString();
            t.cue = __instance.CurrentCue?.AssetGuid.ToString();
            t.answer = answer.AssetGuid.ToString();
#if KINGMAKER
            t.lists = __instance.CurrentCue?.Answers.OfType<BlueprintAnswersList>()
                .Where(x => __instance.LocalShownAnswerLists.Contains(x) && x.Answers.Contains(answer))
#else
            t.lists = __instance.CurrentCue?.Answers.Select(a => a.Get()).OfType<BlueprintAnswersList>()
                .Where(x => __instance.LocalShownAnswerLists.Contains(x) && x.Answers.Any(a => a.Get() == answer))
#endif
                .Select(x => x.AssetGuid.ToString()).ToArray();
            t.Emit("attempt");
            t.during = t.seq;
        }
        catch (Exception ex) { t.ClearChoice(); t.Emit("gap", value:ex.GetType().Name); }
    }

    private void ClearChoice()
    {
        dialog = cue = answer = null;
        lists = null;
        during = null;
    }

    private static void AfterChoice(Exception __exception)
    {
        if (__exception != null) live?.Emit("gap", value:"choice_interrupted");
        live?.ClearChoice();
    }
    private void Record(string kind, string guid, object value=null)
    {
        if (!loading) Emit(kind, guid, value);
    }

    public void HandleSelectAnswer(BlueprintAnswer selected) => Record("choice", selected.AssetGuid.ToString());
    public void HandleOnCueShow(CueShowData data) => Record("cue", lastCue=data.Cue.AssetGuid.ToString());
    // StopDialog can clear the controller before the finish notification.
    private void FinishDialog(bool success)
    {
        Record("dialog_end", openDialog ?? dialog, success);
        openDialog = lastCue = null;
    }
#if KINGMAKER
    public void HandleDialogStarted() => Record("dialog_start", openDialog=Game.Instance.DialogController.Dialog?.AssetGuid);
    public void HandleDialogFinished(bool success) => FinishDialog(success);
#else
    public void HandleDialogStarted(BlueprintDialog bp) => Record("dialog_start", openDialog=bp?.AssetGuid.ToString());
    public void HandleDialogFinished(BlueprintDialog bp, bool success) => FinishDialog(success);
    private static void EtudeChanged(Etude etude)
    {
        if (live == null || live.loading || etude?.Blueprint == null) return;
        live.Record("etude", etude.Blueprint.AssetGuid.ToString(), etude.IsCompleted ? "Completed" :
            etude.CompletionInProgress ? "CompletionInProgress" : etude.IsPlaying ? "Playing" : "Started");
    }
#endif
    public void HandleUnlock(BlueprintUnlockableFlag flag) => Record("unlock", flag.AssetGuid.ToString());
    public void HandleLock(BlueprintUnlockableFlag flag) => Record("lock", flag.AssetGuid.ToString());
    public void HandleFlagValue(BlueprintUnlockableFlag flag, int value) => Record("flag", flag.AssetGuid.ToString(), value);
    public void HandleQuestStarted(Quest q) => Record("quest", q.Blueprint.AssetGuid.ToString(), "Started");
    public void HandleQuestCompleted(Quest q) => Record("quest", q.Blueprint.AssetGuid.ToString(), "Completed");
    public void HandleQuestFailed(Quest q) => Record("quest", q.Blueprint.AssetGuid.ToString(), "Failed");
    public void HandleQuestObjectiveStarted(QuestObjective q) => Record("objective", q.Blueprint.AssetGuid.ToString(), "Started");
    public void HandleQuestObjectiveBecameVisible(QuestObjective q) => Record("objective", q.Blueprint.AssetGuid.ToString(), "Visible");
    public void HandleQuestObjectiveCompleted(QuestObjective q) => Record("objective", q.Blueprint.AssetGuid.ToString(), "Completed");
    public void HandleQuestObjectiveFailed(QuestObjective q) => Record("objective", q.Blueprint.AssetGuid.ToString(), "Failed");
}
