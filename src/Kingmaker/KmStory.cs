using System;
using System.Linq;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Quests;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.GameModes;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.UnitLogic.Commands.Base;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.UnitLogic.Parts;
using Kingmaker.Designers.TempMapCode.Capital;
using Kingmaker.View.MapObjects.SriptZones;
using Kingmaker.View.MapObjects;
using Kingmaker.UI.MapObjectOvertip;
using Kingmaker.UI.Loot;
using HarmonyLib;
using Newtonsoft.Json;
using UnityEngine;

namespace PathfinderToolkit;

internal static class KmStory
{
    private const string Twins = "cc84ee93d2f328c48a7747e7e8e8a234";
    private const string Offer = "513cdc5f931714c45b288beed47871da";
    private static UnitCommand move;
    private static readonly string[] Doors = {
        "701b008c59927bb44959b88e3d1e0fa3", "0d023b445bb2d234c9d0631123e8437f",
        "aa795a9ca0fa9304d8fe28b1ec682a2e", "8e5021de559a44d459b7eec54094d47f"
    };
    private static readonly System.Collections.Generic.Dictionary<string,string> Moves=new();
    private static string moveRequest;
    private static bool leftLoot;
    private static readonly System.Reflection.FieldInfo OnScreen=AccessTools.Field(typeof(MapObjectOvertipController),"m_IsVisible");
    private static readonly System.Reflection.FieldInfo LootExit=AccessTools.Field(typeof(LootWindowController),"m_AreaTransition");
    private static GroupCommand Group => (move as UnitAreaTransition)?.GroupCommand;
    internal static bool Moving => move!=null && (!move.IsFinished || Group?.IsFinished==false);

    internal static void Handle(Wire r,string arg)
    {
        void Block(string reason) { r.state="blocked";r.reason=reason; }
        var p=(arg??"").Split('|');
        bool walk=r.command=="story_move";
        // Each target is single-use per story process. Retries never dispatch another command.
        bool approach=walk && p.Length==4 && p[3]=="approach" && p[2]==Doors[2];
        if ((!approach && p.Length!=3) || (walk && (p[0]!=r.area || !Guid.TryParseExact(p[1],"N",out _))))
        {Block("invalid_story_context");return;}
        var ids=walk?Array.Empty<string>():p[1].Split(new[]{','},StringSplitOptions.RemoveEmptyEntries);
        string zoneId=p[2];
        if (ids.Length>96 || ids.Any(x=>!Guid.TryParseExact(x,"N",out _)) ||
            ((walk || zoneId.Length>0) && !Guid.TryParseExact(zoneId,"N",out _)))
        {Block("invalid_story_guid");return;}
        var game=Game.Instance;
        var hero=game.Player.MainCharacter.Value;
        var dialog=game.Player.Dialog;
        object Fact(string id)
        {
            var bp=ResourcesLibrary.TryGetBlueprint<BlueprintScriptableObject>(id);
            switch (bp)
            {
                case BlueprintUnlockableFlag f: return f.IsUnlocked ? (int?)f.Value : null;
                case BlueprintAnswer a: return dialog.SelectedAnswers.Contains(a) ||
                    dialog.SelectedAnswers.Any(x=>x && x.AssetGuid==a.AssetGuid);
                case BlueprintCueBase c: return dialog.ShownCues.Contains(c);
                case BlueprintAnswersList l: return dialog.ShownAnswerLists.Contains(l);
                case BlueprintDialog d: return dialog.ShownDialogs.Contains(d);
                case BlueprintQuestObjective q: return game.Player.QuestBook.GetObjectiveState(q).ToString();
                default: throw new InvalidOperationException("unsupported_story_fact "+id);
            }
        }
        bool talk=zoneId==Twins;
        string TargetDialog(IUnitInteraction interaction) => interaction switch {
            DialogOnClick click => click.Dialog?.AssetGuid,
            CapitalCompanionLogic.OverrideDialogInteraction capital => capital.Dialog?.AssetGuid,
            _ => null
        };
        var actors=game.State.Units.Where(u=>talk && u.IsInGame && u.View && u!=hero && !u.IsInCombat &&
            !u.Descriptor.State.IsDead && u.IsVisibleForPlayer && !u.Descriptor.State.IsUntargetable &&
            !UnitPartDualCompanion.IsInactive(u) && TargetDialog(u.SelectClickInteraction(hero))==Twins).ToArray();
        // This specific follow-up has only flag conditions. General CanShow can roll a skill check.
        var offer=ids.Contains(Offer)?ResourcesLibrary.TryGetBlueprint<BlueprintAnswer>(Offer):null;
        bool door=Doors.Contains(zoneId);
        var exits=talk || door ? UnityEngine.Object.FindObjectsOfType<AreaTransition>()
            .Where(t=>t.MapObject && t.MapObject.IsInGame && t.Blueprint && Doors.Contains(t.Blueprint.AssetGuid))
            .ToArray() : Array.Empty<AreaTransition>();
        var zones=talk || door || zoneId.Length==0 ? Array.Empty<ScriptZone>() :
            UnityEngine.Object.FindObjectsOfType<ScriptZone>()
                .Where(z=>z.Data!=null && z.Blueprint?.AssetGuid==zoneId && z.IsActive).ToArray();
        var zone=zones.Length==1?zones[0]:null;
        var shape=zone?.Shapes.OrderBy(x=>Vector3.Distance(hero.Position,x.Center())).FirstOrDefault();
        if (walk)
        {
            string target=approach?"approach":zoneId;
            if (Moves.TryGetValue(target,out var prior))
            {
                if (moveRequest!=arg || prior!=arg) {Block("move_already_requested");return;}
            }
            else
            {
                if (Moving || game.CurrentMode!=GameModeType.Default || game.Player.IsInCombat || game.IsPaused ||
                    game.DialogController.Dialog!=null || dialog.Scheduled!=null || r.loadingScreen==true)
                {Block("story_not_idle");return;}
                if (approach)
                {
                    var entries=exits.Where(x=>x.Blueprint.AssetGuid==zoneId && x.MapObject.Data.IsRevealed).ToArray();
                    if (entries.Length!=1) {Block("transition_unavailable");return;}
                    var pos=Kingmaker.View.ObstacleAnalyzer.GetDeepNavmeshPoint(entries[0].transform.position,1.5f);
                    move=new UnitMoveTo(pos,1f);
                }
                else if (door)
                {
                    var targets=exits.Where(x=>x.Blueprint.AssetGuid==zoneId).ToArray();
                    if (targets.Length!=1) {Block("transition_unavailable");return;}
                    var exit=targets[0];
                    var ui=UnityEngine.Object.FindObjectsOfType<AreaTransitionController>()
                        .Where(x=>x.MapObjectView==exit.MapObject).ToArray();
                    if (ui.Length!=1 || !exit.MapObject.Data.IsRevealed || !exit.MapObject.Data.IsPerceptionCheckPassed || exit.MapObject.Data.IsInFogOfWar)
                    {Block("transition_hidden");return;}
                    // After TeleportParty the overtip can appear several frames after fog clears.
                    if (!(OnScreen?.GetValue(ui[0]) is true))
                    {
                        game.UI.GetCameraRig().ScrollToImmediately(exit.transform.position);
                        r.state="busy";r.reason="waiting_for_overtip";return;
                    }
                    leftLoot=false;
                    ui[0].StartAreaTransition();
                    move=hero.Commands.GetCommand<UnitAreaTransition>();
                    if (move==null) {Block("transition_not_started");return;}
                }
                else if (talk)
                {
                    if (actors.Length!=1) {Block("speaker_unavailable");return;}
                    move=new UnitInteractWithUnit(actors[0]) {CreatedByPlayer=true};
                }
                else
                {
                    if (zones.Length>1) {Block("ambiguous_zone");return;}
                    if (shape==null || !zone.ContainsPosition(shape.Center())) {Block("zone_unavailable");return;}
                    if (zone.ContainsUnit(hero)) {Block("already_inside");return;}
                    move=new UnitMoveTo(shape.Center(),0.3f);
                }
                Moves.Add(target,arg);
                moveRequest=arg;
                if (!door || approach) hero.Commands.Run(move);
            }
        }
        // The group can finish by opening the native zone loot window. Leave everything behind.
        var loot=door && move is UnitAreaTransition transition ?
            UnityEngine.Object.FindObjectsOfType<LootWindowController>().FirstOrDefault(x=>
                x.IsShow && x.WindowMode==LootWindowMode.ZoneExit && ReferenceEquals(LootExit?.GetValue(x),transition.AreaTransition)) : null;
        if (walk && door && loot && !leftLoot && moveRequest==arg)
        {
            leftLoot=true;
            loot.OnButtonLeaveZone();
        }
        using var output=new System.IO.StringWriter();
        new JsonSerializer().Serialize(output,new {
            campaign=game.Player.StartPreset.DlcCampaign.ToString(),preset=game.Player.StartPreset.AssetGuid,
            facts=ids.Distinct().ToDictionary(x=>x,Fact),dialog=game.DialogController.Dialog?.AssetGuid,
            cue=game.DialogController.CurrentCue?.AssetGuid,scheduled=dialog.Scheduled!=null,
            moving=Moving,moveResult=(Group?.Result??move?.Result)?.ToString(),activeZones=zones.Length,leftLoot,
            inside=zone?.ContainsUnit(hero),distance=shape==null?(float?)null:Vector3.Distance(hero.Position,shape.Center()),
            offerAllowed=offer==null || offer.HasShowCheck || offer.RequireValidCue ? (bool?)null : offer.CanShow() && offer.CanSelect(),
            exits=exits.Select(t=>new {id=t.Blueprint.AssetGuid,distance=Vector3.Distance(t.transform.position,hero.Position),
                revealed=t.MapObject.Data.IsRevealed,fog=t.MapObject.Data.IsInFogOfWar}).ToArray(),
            speakers=actors.Select(u=>new {bp=u.Blueprint.AssetGuid,distance=Vector3.Distance(u.Position,hero.Position)}).ToArray(),
            canSave=game.SaveManager.IsSaveAllowed(),actionId=walk?p[1]:null
        });
        r.control=output.ToString();
    }
}
