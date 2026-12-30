using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.AreaLogic.Cutscenes;
using Kingmaker.Blueprints;
using Kingmaker.Controllers.Dialog;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.PubSubSystem;
using Kingmaker.UI.MVVM._PCView.Dialog.Dialog;
using Kingmaker.View.Spawners;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    // The dialog controller clears the list of displayed book cues as soon as the event returns.
    sealed class BookObserver : IBookPageHandler
    {
        internal string Dialog, Page;
        internal string[] Cues, Lines;
        internal int Frame;
        public void HandleOnBookPageShow(BlueprintBookPage page, List<CueShowData> cues, List<BlueprintAnswer> answers)
        {
            Dialog = Game.Instance.DialogController.Dialog?.AssetGuid.ToString();
            Page = page.AssetGuid.ToString();
            Cues = cues.Select(row => row.Cue.AssetGuid.ToString()).ToArray();
            Lines = cues.Select(row => row.Cue.DisplayText).ToArray();
            Frame = Time.frameCount;
        }
    }

    static BookObserver book;
    static bool preparedFinale;
    const string LastFloor = "3ffcc27e3b3ccbe41973bc0edb0ecdc4";
    const string Court = "f1bc713e03c944518ae6505a11734be2";
    const string GrandFinal = "ed96392d0c4e43269ebb8958411b7476";
    const string FinaleOwner = "3efa599a-5d34-422b-855b-f31550840e0a";

    static void StoryView(ActionState job, string command)
    {
        var game = Game.Instance;
        var dc = game.DialogController;
        var area = game.CurrentlyLoadedArea.AssetGuid.ToString();
        if (mode != "lab" || game.IsLoadingSave || game.LoadedAreaState?.Blueprint != game.CurrentlyLoadedArea ||
            game.Player.IsInCombat) throw new InvalidOperationException("story_busy");
        if (book == null)
        {
            book = new BookObserver();
            EventBus.Subscribe(book);
        }
        if (command == "finale_prepare")
        {
            if (preparedFinale || game.Player.Chapter != 6 || area != LastFloor || Blocked(game) != null)
                throw new InvalidOperationException("requires_idle_chapter_six_last_floor");
            var cutscene = ResourcesLibrary.TryGetBlueprint<Cutscene>(GrandFinal)
                ?? throw new InvalidOperationException("missing_grand_final");
            // The chapter-six fixture can precede the encounter. The native dialog requires this exact spawner.
            var data = game.LoadedAreaState.AllEntityData.OfType<UnitSpawnerBase.MyData>()
                .SingleOrDefault(s => s.UniqueId == FinaleOwner && !s.DestroyMark);
            if (data?.View is not UnitSpawnerBase source || data.HasDied)
                throw new InvalidOperationException("missing_finale_owner_spawner");
            preparedFinale = true;
            bool spawned = !data.HasSpawned;
            var speaker = spawned ? source.Spawn() : source.SpawnedUnit;
            if (speaker == null || speaker.Descriptor.State.IsDead)
                throw new InvalidOperationException("missing_finale_owner");
            CutscenePlayerView.Play(cutscene);
            job.Finish("ok", new { prepared = GrandFinal, area, spawned, speaker = speaker.UniqueId });
            return;
        }
        // A stock cutscene can change area without an area_enter request. Accept only its known destination.
        if (preparedFinale && area == Court && command == "story_view") scene = game.LoadedAreaState;
        if (!ReferenceEquals(scene, game.LoadedAreaState)) throw new InvalidOperationException("scene_changed");
        var dialog = dc.Dialog?.AssetGuid.ToString();
        var cue = dc.CurrentCue?.AssetGuid.ToString();
        if (command == "story_select")
        {
            if (dialog == null || dialog != (string)job.Args["dialog"] || cue == null || cue != (string)job.Args["cue"])
                throw new InvalidOperationException("dialog_changed");
            var answer = dc.Answers.SingleOrDefault(a => a?.AssetGuid.ToString() == (string)job.Args["answer"]);
            if (!StoryProbe.Available(answer)) throw new InvalidOperationException("answer_unavailable");
            dc.SelectAnswer(answer);
            job.Finish("ok", new { dialog, cue, selected = answer.AssetGuid.ToString() });
            return;
        }
        bool shown = dialog != null && dialog == book.Dialog && cue != null && book.Cues.Contains(cue);
        job.Finish("ok", new {
            area, mode = game.CurrentMode.ToString(), frame = Time.frameCount,
            dialog, cue, line = dc.CurrentCue?.DisplayText, speaker = dc.CurrentSpeaker?.UniqueId,
            page = shown ? new { id = book.Page, cues = book.Cues, text = book.Lines, frame = book.Frame } : null,
            visible = UnityEngine.Object.FindObjectsOfType<DialogAnswerView>()
                .Where(v => v.isActiveAndEnabled && v.AnswerText && v.AnswerText.isActiveAndEnabled)
                .Select(v => v.AnswerText.text).ToArray(),
            answers = dc.Answers.Where(StoryProbe.Available).Select(a => new { id = a.AssetGuid.ToString(), text = a.DisplayText })
        });
    }
}
