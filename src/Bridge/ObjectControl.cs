using System;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints.Area;
using Kingmaker.UI.MVVM;
using Kingmaker.UI.MVVM._VM.Loot;
using Kingmaker.UnitLogic.Commands;
using Kingmaker.View.MapObjects;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    // Restrict the target to one dynamic object. Never collect nearby or area-transition loot.
    static void ObjectAction(ActionState job, string command)
    {
        var game = Game.Instance;
        string guid = (string)job.Args["objectGuid"];
        if (mode != "lab" || !Guid.TryParseExact(guid, "N", out _) ||
            game.Player.IsInCombat || game.IsLoadingSave || !ReferenceEquals(scene, game.LoadedAreaState))
            throw new InvalidOperationException("object_unavailable");
        var field = AccessTools.Field(typeof(DynamicMapObjectView.EntityData), "m_Blueprint");
        var obj = game.LoadedAreaState.AllEntityData.OfType<DynamicMapObjectView.EntityData>().SingleOrDefault(o =>
            !o.DestroyMark && (field.GetValue(o) as BlueprintDynamicMapObject)?.AssetGuid.ToString() == guid);
        if (obj == null)
        {
            if (command != "object_state") throw new InvalidOperationException("object_missing");
            job.Finish("ok", new { guid, exists = false });
            return;
        }
        var hero = game.Player.MainCharacter.Value;
        var loot = obj.Get<InteractionLootPart>();
        var reading = obj.Get<InteractionDialogPart>();
        var button = obj.Get<InteractionButtonPart>();
        var dialog = reading?.Settings.Dialog;
        LootVM Window() => RootUIContext.Instance.InGameVM?.StaticPartVM?.LootContextVM.LootVM.Value;
        bool Own(LootVM vm) => loot?.Loot != null && vm != null && vm.ContextLoot.Count == 1 &&
            ReferenceEquals(vm.ContextLoot[0].ItemsCollection, loot.Loot);
        float[] XYZ(Vector3 v) => new[] {v.x, v.y, v.z};
        var camera = game.UI.GetCameraRig()?.Camera;
        object Snapshot() => new {
            guid, exists = true, instance = obj.UniqueId, inGame = obj.IsInGame, view = obj.View != null,
            active = obj.View && obj.View.gameObject.activeInHierarchy,
            clickable = obj.View && obj.View.IsClickable,
            position = obj.View ? XYZ(obj.View.transform.position) : null, actor = XYZ(hero.Position),
            colliders = obj.View ? obj.View.GetComponentsInChildren<Collider>().Count(c => c.enabled && c.gameObject.layer == 10) : 0,
            parts = obj.View ? obj.View.GetComponentsInChildren<Renderer>(true).Take(28).Select(r => new {
                r.name, r.enabled, r.forceRenderingOff, active = r.gameObject.activeInHierarchy,
                layer = r.gameObject.layer, shader = r.sharedMaterial?.shader?.name,
                visible = r.isVisible, center = XYZ(r.bounds.center),
                viewport = camera ? XYZ(camera.WorldToViewportPoint(r.bounds.center)) : null
            }).ToArray() : null,
            distance = obj.View ? Vector3.Distance(obj.View.transform.position, hero.Position) : -1,
            fog = obj.IsInFogOfWar, revealed = obj.IsRevealed,
            available = obj.IsInGame && obj.View && obj.Interactions.Any(i => i.CanInteract()),
            open = Own(Window()), viewed = loot?.IsViewed, buttonEnabled = button?.Enabled,
            dialog = dialog?.AssetGuid.ToString(), reading = dialog != null && game.DialogController.Dialog == dialog,
            contents = loot?.Loot?.Items.Select(i => new { guid = i.Blueprint.AssetGuid.ToString(), count = i.Count }).ToArray()
        };
        if (command == "object_state") { job.Finish("ok", Snapshot()); return; }
        if ((string)job.Args["instance"] != obj.UniqueId || !obj.IsInGame || !obj.View ||
            obj.IsInFogOfWar || !obj.IsRevealed) throw new InvalidOperationException("object_changed");
        if (command == "object_loot")
        {
            var window = Window();
            if (!Own(window) || !window.HasItemsToLoot) throw new InvalidOperationException("wrong_loot_window");
            window.CollectAll();
            if (loot.Loot.HasLoot || Own(Window())) throw new InvalidOperationException("loot_incomplete");
            job.Finish("ok", Snapshot());
            return;
        }
        InteractionPart interaction = (InteractionPart)loot ?? (InteractionPart)reading ?? button;
        if (Window() != null || !hero.Commands.Empty || !interaction || !interaction.CanInteract() ||
            (loot && !loot.Loot.HasLoot) || (reading && !dialog))
            throw new InvalidOperationException("object_disabled");
        var action = new UnitInteractWithObject(interaction) { CreatedByPlayer = true };
        job.LongAction = true;
        var until = Time.realtimeSinceStartup + 35;
        Begin(job, () => {
            if (game.IsLoadingSave || !ReferenceEquals(scene, game.LoadedAreaState) || game.Player.IsInCombat)
                throw new InvalidOperationException("scene_changed");
            if (Own(Window()) || dialog != null && game.DialogController.Dialog == dialog || button && !button.Enabled)
            {
                job.Finish("ok", Snapshot());
                return true;
            }
            if (Window() != null || game.DialogController.Dialog != null || Time.realtimeSinceStartup > until)
            {
                job.Finish("blocked", "interaction_not_opened");
                return true;
            }
            return false;
        }, () => {
            if (ReferenceEquals(scene, game.LoadedAreaState) && !action.IsFinished &&
                hero.Commands.Raw.Contains(action) && !Own(Window())) action.Interrupt();
        });
        hero.Commands.Run(action);
    }
}
