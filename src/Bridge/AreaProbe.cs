using System;
using System.Collections.Generic;
using System.Linq;
using Kingmaker;
using Kingmaker.EntitySystem.Entities;

namespace PathfinderToolkit;

internal static class AreaProbe
{
    private const int PageSize = 32;
    private static AreaPage current;
    private static WeakReference area;
    private static WeakReference player;

    internal static void Read(Wire reply, string arg)
    {
        var game = Game.Instance;
        var loaded = game.LoadedAreaState;
        void Block(string reason) { reply.state = "blocked"; reply.reason = reason; }
        if (loaded == null || loaded.Blueprint != game.CurrentlyLoadedArea)
        {
            Block("area_unavailable");
            return;
        }
        int offset = 0;
        string instance = null;
        if (string.IsNullOrEmpty(arg))
        {
            current = null;
            var rows = new List<AreaUnit>();
            int skipped = 0;
            string issue = null;
            foreach (var unit in loaded.AllEntityData.OfType<UnitEntityData>())
            {
                if (rows.Count == 2048)
                {
                    issue = "snapshot_limit";
                    break;
                }
                try
                {
                    if (unit.Blueprint == null || string.IsNullOrEmpty(unit.UniqueId))
                    {
                        skipped++;
                        issue = "missing_identity";
                        continue;
                    }
                    var position = unit.Position;
                    rows.Add(new AreaUnit {
                        originalGuid = unit.OriginalBlueprint?.AssetGuid.ToString(),
                        guid = unit.Blueprint.AssetGuid.ToString(), instance = unit.UniqueId,
                        x = position.x, y = position.y, z = position.z,
                        orientation = unit.Orientation, active = unit.IsInGame,
                        playerFaction = unit.IsPlayerFaction
                    });
                }
                catch (Exception ex)
                {
                    skipped++;
                    issue = "unit_unavailable:" + ex.GetType().Name;
                }
            }
            area = new WeakReference(loaded);
            player = new WeakReference(game.Player);
            current = new AreaPage {
                snapshot = Guid.NewGuid().ToString("N"), frame = reply.frame,
                total = rows.Count, items = rows.ToArray(), skipped = skipped, issue = issue
            };
        }
        else
        {
            var parts = arg.Split(new[] {'|'}, 3);
            if (parts.Length != 3 || !Guid.TryParseExact(parts[1], "N", out _))
            {
                Block("invalid_area_request");
                return;
            }
            if (current == null || current.snapshot != parts[1] ||
                !ReferenceEquals(area.Target, loaded) || !ReferenceEquals(player.Target, game.Player))
            {
                Block("stale_snapshot");
                return;
            }
            if (parts[0] == "get" && parts[2].Length > 0)
                instance = parts[2];
            else if (parts[0] != "page" || !int.TryParse(parts[2], out offset) ||
                     offset < 0 || offset >= current.total || offset % PageSize != 0)
            {
                Block("invalid_area_request");
                return;
            }
        }
        var items = instance == null ? current.items.Skip(offset).Take(PageSize).ToArray()
            : current.items.Where(u => u.instance == instance).Take(2).ToArray();
        if (instance != null && items.Length != 1)
        {
            Block(items.Length == 0 ? "instance_missing" : "ambiguous_instance");
            return;
        }
        reply.units = new AreaPage {
            snapshot = current.snapshot, frame = current.frame, total = current.total,
            skipped = current.skipped, issue = current.issue, items = items,
            next = instance == null && offset + items.Length < current.total
                ? $"page|{current.snapshot}|{offset + items.Length}" : null
        };
    }
}
