using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

internal static class SceneSnapshot
{
    private const int ProtocolVersion = 1;
    private const int DefaultLimit = 32;
    private const int MaxLimit = 64;
    private const int MaxFilterItems = 32;
    private const int MaxPayloadBytes = 65536;
    private const int MaxAreaPages = 64;
    private const float MoveEpsilon = 0.01f;
    private const float AngleEpsilon = 0.5f;

    private static readonly Regex Hex32 = new(@"\A[0-9a-f]{32}\z", RegexOptions.Compiled);
    private static readonly Regex InstanceSafe = new(@"\A[a-zA-Z0-9._:-]{1,128}\z", RegexOptions.Compiled);

    internal static object ToolDefinition() => new
    {
        name = "pfkit_snapshot",
        description = "Read-only WotR scene snapshots and before/after comparison. capture reads party_state and area_units from a live isolated Bridge session; get reloads a saved snapshot with live staleness flags; compare diffs party, equipment and area units between two snapshots.",
        annotations = new { readOnlyHint = true, destructiveHint = false, idempotentHint = true, openWorldHint = false },
        inputSchema = new
        {
            type = "object",
            additionalProperties = false,
            required = new[] { "action", "session" },
            properties = new
            {
                action = new { type = "string", @enum = new[] { "capture", "get", "compare" } },
                session = new { type = "string", pattern = "^[0-9a-f]{32}$", description = "32-char lowercase hex Bridge session key." },
                snapshotId = new { type = "string", pattern = "^[0-9a-f]{32}$", description = "Snapshot ID for action=get." },
                before = new { type = "string", pattern = "^[0-9a-f]{32}$", description = "Earlier snapshot ID for action=compare." },
                after = new { type = "string", pattern = "^[0-9a-f]{32}$", description = "Later snapshot ID for action=compare." },
                afterSession = new { type = "string", pattern = "^[0-9a-f]{32}$", description = "Optional session key for after snapshot (cross-reload compare)." },
                guids = new { type = "array", minItems = 1, maxItems = MaxFilterItems, items = new { type = "string", pattern = "^[0-9a-f]{32}$" } },
                instances = new { type = "array", minItems = 1, maxItems = MaxFilterItems, items = new { type = "string", minLength = 1, maxLength = 128 } },
                includeParty = new { type = "boolean", @default = true },
                includeArea = new { type = "boolean", @default = true },
                checkLive = new { type = "boolean", @default = true },
                limit = new { type = "integer", minimum = 1, maximum = MaxLimit, @default = DefaultLimit }
            },
            oneOf = new object[]
            {
                new { properties = new { action = new { @const = "capture" }, snapshotId = false, before = false, after = false, afterSession = false, checkLive = false } },
                new { required = new[] { "snapshotId" }, properties = new { action = new { @const = "get" }, before = false, after = false, afterSession = false, guids = false, instances = false, includeParty = false, includeArea = false } },
                new { required = new[] { "before", "after" }, properties = new { action = new { @const = "compare" }, snapshotId = false, includeParty = false, includeArea = false } }
            }
        }
    };

    internal static object Invoke(string repoRoot, JsonElement args)
    {
        if (args.ValueKind != JsonValueKind.Object)
            throw new ToolkitErrorException("invalid_arguments", "Arguments must be a JSON object.");

        string action = RequireString(args, "action");
        return action switch
        {
            "capture" => Capture(repoRoot, args),
            "get" => Get(repoRoot, args),
            "compare" => Compare(repoRoot, args),
            _ => throw new ToolkitErrorException("invalid_arguments", "action must be capture, get, or compare.")
        };
    }

    private static object Capture(string repoRoot, JsonElement args)
    {
        RejectUnknown(args, "action", "session", "guids", "instances", "includeParty", "includeArea", "limit");
        string session = RequireHex32(args, "session");
        var guidFilter = OptionalHexList(args, "guids");
        var instanceFilter = OptionalInstanceList(args, "instances");
        bool includeParty = OptionalBool(args, "includeParty", true);
        bool includeArea = OptionalBool(args, "includeArea", true);
        int limit = OptionalInt(args, "limit", DefaultLimit, 1, MaxLimit);

        if (!includeParty && !includeArea)
            throw new ToolkitErrorException("invalid_arguments", "At least one of includeParty or includeArea must be true.");

        var run = LoadActiveBridgeSession(repoRoot, session);
        var issues = new List<string>();
        string? gameVersion = null;
        string? bridgeBuild = null;
        string? area = null;
        string? gameId = null;
        int? partyFrame = null;
        int? areaFrame = null;

        SavedParty? savedParty = null;
        if (includeParty)
        {
            var pResp = CallBridge(repoRoot, run, "party_state", null);
            ValidateLiveAreaReply(pResp, run, "party_state");
            gameVersion = GetStr(pResp, "game");
            bridgeBuild = GetStr(pResp, "build");
            area = GetStr(pResp, "area");
            gameId = GetStr(pResp, "gameId");
            partyFrame = GetInt(pResp, "frame");
            savedParty = ParseParty(pResp, issues);
        }

        SavedArea? savedArea = null;
        if (includeArea)
        {
            var first = CallBridge(repoRoot, run, "area_units", null);
            ValidateLiveAreaReply(first, run, "area_units");
            string? firstArea = GetStr(first, "area");
            string? firstGameId = GetStr(first, "gameId");
            if (area != null && firstArea != area) issues.Add("area_changed_during_capture");
            if (gameId != null && firstGameId != gameId) issues.Add("save_changed_during_capture");
            gameVersion ??= GetStr(first, "game");
            bridgeBuild ??= GetStr(first, "build");
            area ??= firstArea;
            gameId ??= firstGameId;
            savedArea = ReadAllAreaUnits(repoRoot, run, first, issues, out areaFrame);
        }

        string snapshotId = Guid.NewGuid().ToString("N");
        var snapDir = PathGuard.ResolveInside(repoRoot, "artifacts", "bridge", session, "snapshots");
        Directory.CreateDirectory(snapDir);
        string snapPath = PathGuard.ResolveInside(snapDir, snapshotId + ".json");

        var stored = new StoredSnapshot
        {
            snapshotId = snapshotId,
            protocolVersion = ProtocolVersion,
            adapter = "WotR",
            gameVersion = gameVersion,
            bridgeBuild = bridgeBuild,
            bridgeHash = run.Hash,
            session = session,
            saveId = run.SaveId,
            area = area,
            gameId = gameId,
            partyFrame = partyFrame,
            areaFrame = areaFrame,
            capturedAtUtc = DateTime.UtcNow.ToString("O"),
            partial = issues.Count > 0,
            issues = issues.Distinct(StringComparer.Ordinal).ToArray(),
            party = savedParty,
            areaUnits = savedArea
        };

        string tmpPath = snapPath + ".tmp";
        File.WriteAllText(tmpPath, JsonSerializer.Serialize(stored, ToolkitEngine.JsonOptions), new UTF8Encoding(false));
        File.Move(tmpPath, snapPath, overwrite: true);

        var live = EvaluateFreshness(repoRoot, stored, checkLive: false, liveNow: true);
        return BuildSnapshotView(repoRoot, stored, live, guidFilter, instanceFilter, limit);
    }

    private static object Get(string repoRoot, JsonElement args)
    {
        RejectUnknown(args, "action", "session", "snapshotId", "checkLive", "limit");
        string session = RequireHex32(args, "session");
        string snapshotId = RequireHex32(args, "snapshotId");
        bool checkLive = OptionalBool(args, "checkLive", true);
        int limit = OptionalInt(args, "limit", DefaultLimit, 1, MaxLimit);

        var stored = LoadStoredSnapshot(repoRoot, session, snapshotId);
        var live = EvaluateFreshness(repoRoot, stored, checkLive: checkLive, liveNow: false);
        return BuildSnapshotView(repoRoot, stored, live, null, null, limit);
    }

    private static object Compare(string repoRoot, JsonElement args)
    {
        RejectUnknown(args, "action", "session", "before", "after", "afterSession", "guids", "instances", "checkLive", "limit");
        string beforeSession = RequireHex32(args, "session");
        string beforeId = RequireHex32(args, "before");
        string afterId = RequireHex32(args, "after");
        string afterSession = OptionalHex32(args, "afterSession") ?? beforeSession;
        var guidFilter = OptionalHexList(args, "guids");
        var instanceFilter = OptionalInstanceList(args, "instances");
        bool checkLive = OptionalBool(args, "checkLive", true);
        int limit = OptionalInt(args, "limit", DefaultLimit, 1, MaxLimit);

        var before = LoadStoredSnapshot(repoRoot, beforeSession, beforeId);
        var after = LoadStoredSnapshot(repoRoot, afterSession, afterId);

        var beforeLive = EvaluateFreshness(repoRoot, before, checkLive: checkLive, liveNow: false);
        var afterLive = EvaluateFreshness(repoRoot, after, checkLive: checkLive, liveNow: false);

        var warnings = new List<string>();
        if (before.partial) warnings.Add("before_partial");
        if (after.partial) warnings.Add("after_partial");
        if (beforeLive.stale) warnings.Add("before_stale");
        if (afterLive.stale) warnings.Add("after_stale");
        if (!string.Equals(before.session, after.session, StringComparison.Ordinal)) warnings.Add("different_session");
        if (!string.Equals(before.area, after.area, StringComparison.Ordinal)) warnings.Add("different_area");
        if (!string.Equals(before.gameId, after.gameId, StringComparison.Ordinal)) warnings.Add("different_game_id");
        if (before.session == after.session && before.areaFrame.HasValue && after.areaFrame.HasValue &&
            after.areaFrame.Value < before.areaFrame.Value)
            warnings.Add("frame_reordered");

        bool truncated = false;
        object? partyDiff = null;
        if (before.party != null && after.party != null)
        {
            partyDiff = DiffParty(before.party, after.party, warnings, limit, ref truncated);
        }
        else if (before.party != null || after.party != null)
        {
            warnings.Add("party_missing_in_one_snapshot");
        }

        object? unitsDiff = null;
        if (before.areaUnits != null && after.areaUnits != null)
        {
            unitsDiff = DiffUnits(before.areaUnits, after.areaUnits, guidFilter, instanceFilter, limit, ref truncated);
        }
        else if (before.areaUnits != null || after.areaUnits != null)
        {
            warnings.Add("area_units_missing_in_one_snapshot");
        }

        var result = new
        {
            action = "compare",
            protocolVersion = ProtocolVersion,
            sameSession = string.Equals(before.session, after.session, StringComparison.Ordinal),
            sameArea = string.Equals(before.area, after.area, StringComparison.Ordinal),
            sameGameId = string.Equals(before.gameId, after.gameId, StringComparison.Ordinal),
            partial = before.partial || after.partial || truncated || warnings.Any(w => w.Contains("missing")),
            truncated,
            warnings = warnings.Distinct(StringComparer.Ordinal).ToArray(),
            before = BuildSummary(before, beforeLive),
            after = BuildSummary(after, afterLive),
            partyDiff,
            unitsDiff
        };

        EnforceSizeLimit(result);
        return result;
    }

    private static object BuildSummary(StoredSnapshot s, FreshnessState live) => new
    {
        snapshotId = s.snapshotId,
        session = s.session,
        gameVersion = s.gameVersion,
        area = s.area,
        gameId = s.gameId,
        frames = new { party = s.partyFrame, area = s.areaFrame },
        capturedAtUtc = s.capturedAtUtc,
        partial = s.partial,
        issues = s.issues,
        live
    };

    private static object BuildSnapshotView(
        string repoRoot,
        StoredSnapshot stored,
        FreshnessState live,
        HashSet<string>? guidFilter,
        HashSet<string>? instanceFilter,
        int limit)
    {
        object? areaView = null;
        bool truncated = false;
        if (stored.areaUnits != null)
        {
            IEnumerable<SavedUnit> seq = stored.areaUnits.items ?? [];
            if (guidFilter is { Count: > 0 })
                seq = seq.Where(u => (u.guid != null && guidFilter.Contains(u.guid.ToLowerInvariant())) ||
                                     (u.originalGuid != null && guidFilter.Contains(u.originalGuid.ToLowerInvariant())));
            if (instanceFilter is { Count: > 0 })
                seq = seq.Where(u => u.instance != null && instanceFilter.Contains(u.instance));
            var matched = seq.ToList();
            if (matched.Count > limit) truncated = true;
            areaView = new
            {
                bridgeSnapshot = stored.areaUnits.bridgeSnapshot,
                totalInArea = stored.areaUnits.total,
                matched = matched.Count,
                returned = Math.Min(matched.Count, limit),
                skipped = stored.areaUnits.skipped,
                issue = stored.areaUnits.issue,
                items = matched.Take(limit).ToArray()
            };
        }

        string relPath = Path.GetRelativePath(repoRoot,
            Path.Combine(repoRoot, "artifacts", "bridge", stored.session, "snapshots", stored.snapshotId + ".json"))
            .Replace('\\', '/');

        var result = new
        {
            snapshotId = stored.snapshotId,
            protocolVersion = stored.protocolVersion,
            adapter = stored.adapter,
            gameVersion = stored.gameVersion,
            bridgeBuild = stored.bridgeBuild,
            bridgeHash = stored.bridgeHash,
            session = stored.session,
            saveId = stored.saveId,
            area = stored.area,
            gameId = stored.gameId,
            frames = new { party = stored.partyFrame, area = stored.areaFrame },
            capturedAtUtc = stored.capturedAtUtc,
            partial = stored.partial,
            truncated,
            issues = stored.issues,
            live,
            party = stored.party,
            areaUnits = areaView,
            path = relPath
        };

        EnforceSizeLimit(result);
        return result;
    }

    private static object DiffParty(SavedParty before, SavedParty after, List<string> warnings, int limit, ref bool truncated)
    {
        var bMap = (before.roster ?? []).Where(m => !string.IsNullOrEmpty(m.instance)).ToDictionary(m => m.instance!, StringComparer.Ordinal);
        var aMap = (after.roster ?? []).Where(m => !string.IsNullOrEmpty(m.instance)).ToDictionary(m => m.instance!, StringComparer.Ordinal);

        var joined = new List<object>();
        var left = new List<object>();
        var roleChanged = new List<object>();
        var blueprintChanged = new List<object>();
        var equipmentChanged = new List<object>();
        var portraitChanged = new List<object>();
        var buffsChanged = new List<object>();
        var abilitiesChanged = new List<object>();

        foreach (var kv in aMap.OrderBy(k => k.Key, StringComparer.Ordinal))
        {
            if (!bMap.TryGetValue(kv.Key, out var bm))
            {
                joined.Add(new { kv.Value.instance, kv.Value.guid, kv.Value.originalGuid, kv.Value.name, kv.Value.role, kv.Value.raceGuid });
                continue;
            }
            var am = kv.Value;
            if (!string.Equals(bm.role, am.role, StringComparison.Ordinal))
                roleChanged.Add(new { instance = kv.Key, am.name, beforeRole = bm.role, afterRole = am.role });
            if (!string.Equals(bm.guid, am.guid, StringComparison.OrdinalIgnoreCase) ||
                !string.Equals(bm.originalGuid, am.originalGuid, StringComparison.OrdinalIgnoreCase))
            {
                blueprintChanged.Add(new
                {
                    instance = kv.Key,
                    am.name,
                    beforeGuid = bm.guid,
                    afterGuid = am.guid,
                    beforeOriginalGuid = bm.originalGuid,
                    afterOriginalGuid = am.originalGuid
                });
            }
            var slotDiffs = DiffEquipment(bm, am);
            if (slotDiffs.Count > 0 || bm.handSet != am.handSet)
            {
                equipmentChanged.Add(new
                {
                    instance = kv.Key,
                    am.name,
                    beforeHandSet = bm.handSet,
                    afterHandSet = am.handSet,
                    slots = slotDiffs
                });
            }
            if (bm.portrait != null || am.portrait != null)
            {
                if (!string.Equals(bm.portrait?.id, am.portrait?.id, StringComparison.Ordinal) ||
                    bm.portrait?.isCustom != am.portrait?.isCustom ||
                    bm.portrait?.uiSpriteId != am.portrait?.uiSpriteId)
                {
                    portraitChanged.Add(new
                    {
                        instance = kv.Key,
                        am.name,
                        beforeId = bm.portrait?.id,
                        afterId = am.portrait?.id,
                        beforeCustom = bm.portrait?.isCustom,
                        afterCustom = am.portrait?.isCustom,
                        beforeUiSpriteId = bm.portrait?.uiSpriteId,
                        afterUiSpriteId = am.portrait?.uiSpriteId
                    });
                }
            }
            if (bm.buffs != null && am.buffs != null)
            {
                var bDiff = DiffBuffs(bm.buffs, am.buffs);
                if (bDiff != null)
                    buffsChanged.Add(new { instance = kv.Key, am.name, diff = bDiff });
            }
            if (bm.activatableAbilities != null && am.activatableAbilities != null)
            {
                var aDiff = DiffAbilities(bm.activatableAbilities, am.activatableAbilities);
                if (aDiff.Count > 0)
                    abilitiesChanged.Add(new { instance = kv.Key, am.name, changed = aDiff });
            }
        }

        foreach (var kv in bMap.OrderBy(k => k.Key, StringComparer.Ordinal))
        {
            if (!aMap.ContainsKey(kv.Key))
                left.Add(new { kv.Value.instance, kv.Value.guid, kv.Value.originalGuid, kv.Value.name, kv.Value.role });
        }

        object? portraitsDiff = null;
        if (before.portraits != null && after.portraits != null)
        {
            var bSet = new HashSet<string>(before.portraits, StringComparer.Ordinal);
            var aSet = new HashSet<string>(after.portraits, StringComparer.Ordinal);
            portraitsDiff = new
            {
                added = aSet.Where(id => !bSet.Contains(id)).OrderBy(x => x, StringComparer.Ordinal).ToArray(),
                removed = bSet.Where(id => !aSet.Contains(id)).OrderBy(x => x, StringComparer.Ordinal).ToArray()
            };
        }
        else
        {
            warnings.Add("portraits_unavailable");
        }

        if (joined.Count > limit || left.Count > limit || roleChanged.Count > limit ||
            blueprintChanged.Count > limit || equipmentChanged.Count > limit ||
            portraitChanged.Count > limit || buffsChanged.Count > limit || abilitiesChanged.Count > limit)
            truncated = true;

        bool changed = joined.Count > 0 || left.Count > 0 || roleChanged.Count > 0 ||
                       blueprintChanged.Count > 0 || equipmentChanged.Count > 0 ||
                       portraitChanged.Count > 0 || buffsChanged.Count > 0 || abilitiesChanged.Count > 0 ||
                       (portraitsDiff != null && (
                           ((string[])portraitsDiff.GetType().GetProperty("added")!.GetValue(portraitsDiff)!).Length > 0 ||
                           ((string[])portraitsDiff.GetType().GetProperty("removed")!.GetValue(portraitsDiff)!).Length > 0));

        return new
        {
            changed,
            joined = joined.Take(limit).ToArray(),
            left = left.Take(limit).ToArray(),
            roleChanged = roleChanged.Take(limit).ToArray(),
            blueprintChanged = blueprintChanged.Take(limit).ToArray(),
            equipmentChanged = equipmentChanged.Take(limit).ToArray(),
            portraitChanged = portraitChanged.Take(limit).ToArray(),
            buffsChanged = buffsChanged.Take(limit).ToArray(),
            abilitiesChanged = abilitiesChanged.Take(limit).ToArray(),
            portraitsDiff
        };
    }

    private static object? DiffBuffs(UnitBuffInfo[] before, UnitBuffInfo[] after)
    {
        var bMap = before.Where(b => !string.IsNullOrEmpty(b.guid))
            .GroupBy(b => b.guid!, StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
        var aMap = after.Where(b => !string.IsNullOrEmpty(b.guid))
            .GroupBy(b => b.guid!, StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
        var added = aMap.Keys.Where(k => !bMap.ContainsKey(k)).OrderBy(x => x, StringComparer.OrdinalIgnoreCase)
            .Select(k => new { aMap[k].guid, aMap[k].name, aMap[k].iconName, aMap[k].isCustomIcon }).ToArray();
        var removed = bMap.Keys.Where(k => !aMap.ContainsKey(k)).OrderBy(x => x, StringComparer.OrdinalIgnoreCase)
            .Select(k => new { bMap[k].guid, bMap[k].name }).ToArray();
        var iconChanged = aMap.Keys.Where(k => bMap.ContainsKey(k)).OrderBy(x => x, StringComparer.OrdinalIgnoreCase)
            .Where(k => bMap[k].isCustomIcon != aMap[k].isCustomIcon || !string.Equals(bMap[k].iconName, aMap[k].iconName, StringComparison.Ordinal) || bMap[k].iconId != aMap[k].iconId)
            .Select(k => new { guid = k, aMap[k].name, beforeCustom = bMap[k].isCustomIcon, afterCustom = aMap[k].isCustomIcon, beforeIconName = bMap[k].iconName, afterIconName = aMap[k].iconName, beforeIconId = bMap[k].iconId, afterIconId = aMap[k].iconId }).ToArray();
        if (added.Length == 0 && removed.Length == 0 && iconChanged.Length == 0) return null;
        return new { added, removed, iconChanged };
    }

    private static List<object> DiffAbilities(UnitActivatableAbilityInfo[] before, UnitActivatableAbilityInfo[] after)
    {
        var bMap = before.Where(a => !string.IsNullOrEmpty(a.guid))
            .GroupBy(a => a.guid!, StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
        var aMap = after.Where(a => !string.IsNullOrEmpty(a.guid))
            .GroupBy(a => a.guid!, StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
        var diffs = new List<object>();
        foreach (string k in bMap.Keys.Union(aMap.Keys, StringComparer.OrdinalIgnoreCase).OrderBy(x => x, StringComparer.OrdinalIgnoreCase))
        {
            bMap.TryGetValue(k, out var ba);
            aMap.TryGetValue(k, out var aa);
            if (ba == null || aa == null || ba.isOn != aa.isOn || ba.isStarted != aa.isStarted ||
                ba.isAvailable != aa.isAvailable || ba.isCustomIcon != aa.isCustomIcon ||
                !string.Equals(ba.iconName, aa.iconName, StringComparison.Ordinal) || ba.iconId != aa.iconId)
            {
                diffs.Add(new
                {
                    guid = k,
                    name = aa?.name ?? ba?.name,
                    beforeIsOn = ba?.isOn,
                    afterIsOn = aa?.isOn,
                    beforeIsAvailable = ba?.isAvailable,
                    afterIsAvailable = aa?.isAvailable,
                    beforeCustomIcon = ba?.isCustomIcon,
                    afterCustomIcon = aa?.isCustomIcon,
                    beforeIconId = ba?.iconId,
                    afterIconId = aa?.iconId
                });
            }
        }
        return diffs;
    }

    private static List<object> DiffEquipment(SavedPartyMember before, SavedPartyMember after)
    {
        var bSlots = (before.equipment ?? []).Where(s => !string.IsNullOrEmpty(s.slot)).ToDictionary(s => s.slot!, StringComparer.Ordinal);
        var aSlots = (after.equipment ?? []).Where(s => !string.IsNullOrEmpty(s.slot)).ToDictionary(s => s.slot!, StringComparer.Ordinal);
        var diffs = new List<object>();
        foreach (string slot in bSlots.Keys.Union(aSlots.Keys, StringComparer.Ordinal).OrderBy(x => x, StringComparer.Ordinal))
        {
            bSlots.TryGetValue(slot, out var bs);
            aSlots.TryGetValue(slot, out var aslot);
            if (bs?.occupied != aslot?.occupied || !string.Equals(bs?.guid, aslot?.guid, StringComparison.OrdinalIgnoreCase))
            {
                diffs.Add(new
                {
                    slot,
                    beforeOccupied = bs?.occupied,
                    afterOccupied = aslot?.occupied,
                    beforeGuid = bs?.guid,
                    afterGuid = aslot?.guid
                });
            }
        }
        return diffs;
    }

    private static object DiffUnits(
        SavedArea before,
        SavedArea after,
        HashSet<string>? guidFilter,
        HashSet<string>? instanceFilter,
        int limit,
        ref bool truncated)
    {
        bool Matches(SavedUnit u)
        {
            if (guidFilter is { Count: > 0 } &&
                !(u.guid != null && guidFilter.Contains(u.guid.ToLowerInvariant())) &&
                !(u.originalGuid != null && guidFilter.Contains(u.originalGuid.ToLowerInvariant())))
                return false;
            if (instanceFilter is { Count: > 0 } && (u.instance == null || !instanceFilter.Contains(u.instance)))
                return false;
            return true;
        }

        var bMap = (before.items ?? []).Where(u => !string.IsNullOrEmpty(u.instance) && Matches(u))
            .GroupBy(u => u.instance!, StringComparer.Ordinal).ToDictionary(g => g.Key, g => g.First(), StringComparer.Ordinal);
        var aMap = (after.items ?? []).Where(u => !string.IsNullOrEmpty(u.instance) && Matches(u))
            .GroupBy(u => u.instance!, StringComparer.Ordinal).ToDictionary(g => g.Key, g => g.First(), StringComparer.Ordinal);

        var spawned = new List<object>();
        var despawned = new List<object>();
        var changed = new List<object>();
        int unchangedCount = 0;

        foreach (var kv in aMap.OrderBy(k => k.Key, StringComparer.Ordinal))
        {
            var au = kv.Value;
            if (!bMap.TryGetValue(kv.Key, out var bu))
            {
                spawned.Add(new
                {
                    au.instance,
                    au.guid,
                    au.originalGuid,
                    au.active,
                    au.playerFaction,
                    position = new { au.x, au.y, au.z },
                    au.orientation
                });
                continue;
            }

            float dx = au.x - bu.x, dy = au.y - bu.y, dz = au.z - bu.z;
            float dist = MathF.Sqrt(dx * dx + dy * dy + dz * dz);
            float dAngle = MathF.Abs(au.orientation - bu.orientation);
            if (dAngle > 180f) dAngle = 360f - dAngle;

            bool activeChanged = bu.active != au.active;
            bool factionChanged = bu.playerFaction != au.playerFaction;
            bool guidChanged = !string.Equals(bu.guid, au.guid, StringComparison.OrdinalIgnoreCase);
            bool origChanged = !string.Equals(bu.originalGuid, au.originalGuid, StringComparison.OrdinalIgnoreCase);
            bool moved = dist > MoveEpsilon;
            bool rotated = dAngle > AngleEpsilon;

            if (!activeChanged && !factionChanged && !guidChanged && !origChanged && !moved && !rotated)
            {
                unchangedCount++;
                continue;
            }

            changed.Add(new
            {
                instance = kv.Key,
                guid = au.guid,
                originalGuid = au.originalGuid,
                beforeGuid = guidChanged ? bu.guid : null,
                beforeOriginalGuid = origChanged ? bu.originalGuid : null,
                active = activeChanged ? new { before = bu.active, after = au.active } : null,
                playerFaction = factionChanged ? new { before = bu.playerFaction, after = au.playerFaction } : null,
                moved = moved ? new { distance = MathF.Round(dist, 3), before = new { bu.x, bu.y, bu.z }, after = new { au.x, au.y, au.z } } : null,
                rotated = rotated ? new { before = MathF.Round(bu.orientation, 2), after = MathF.Round(au.orientation, 2) } : null
            });
        }

        foreach (var kv in bMap.OrderBy(k => k.Key, StringComparer.Ordinal))
        {
            if (!aMap.ContainsKey(kv.Key))
            {
                var bu = kv.Value;
                despawned.Add(new
                {
                    bu.instance,
                    bu.guid,
                    bu.originalGuid,
                    bu.active,
                    bu.playerFaction,
                    position = new { bu.x, bu.y, bu.z },
                    bu.orientation
                });
            }
        }

        if (spawned.Count > limit || despawned.Count > limit || changed.Count > limit)
            truncated = true;

        return new
        {
            changed = spawned.Count > 0 || despawned.Count > 0 || changed.Count > 0,
            spawnedTotal = spawned.Count,
            despawnedTotal = despawned.Count,
            changedTotal = changed.Count,
            unchangedCount,
            spawned = spawned.Take(limit).ToArray(),
            despawned = despawned.Take(limit).ToArray(),
            changedItems = changed.Take(limit).ToArray()
        };
    }

    private sealed class BridgeSessionInfo
    {
        public string Key { get; init; } = "";
        public int Pid { get; init; }
        public string StartTicks { get; init; } = "";
        public string Hash { get; init; } = "";
        public string SaveId { get; init; } = "";
    }

    private static BridgeSessionInfo LoadActiveBridgeSession(string repoRoot, string expectedSession)
    {
        string bridgeDir = PathGuard.ResolveInside(repoRoot, "artifacts", "bridge");
        string runPath = Path.Combine(bridgeDir, "run.json");
        if (!File.Exists(runPath))
            throw new ToolkitErrorException("offline", "No active Bridge session (artifacts/bridge/run.json missing).");

        using var doc = JsonDocument.Parse(File.ReadAllBytes(runPath));
        var root = doc.RootElement;
        string? key = GetStr(root, "key");
        string? adapter = GetStr(root, "adapter");
        string? saveId = GetStr(root, "saveId");
        int pid = GetInt(root, "process") ?? 0;
        string startTicks = GetStr(root, "start") ?? "";
        string? hash = root.TryGetProperty("hashes", out var hashes) && hashes.ValueKind == JsonValueKind.Object
            ? GetStr(hashes, "PathfinderBridge.dll")
            : null;

        if (!string.Equals(key, expectedSession, StringComparison.Ordinal))
            throw new ToolkitErrorException("wrong_session", "Bridge session key mismatch.");
        if (!string.Equals(adapter, "WotR", StringComparison.Ordinal))
            throw new ToolkitErrorException("wrong_adapter", "pfkit_snapshot supports WotR sessions only.");
        if (string.IsNullOrEmpty(saveId))
            throw new ToolkitErrorException("isolation_required", "Bridge session has no isolated save profile.");
        if (pid <= 0 || string.IsNullOrEmpty(hash))
            throw new ToolkitErrorException("offline", "Bridge session is not ready.");
        if (!IsProcessMatching(pid, startTicks))
            throw new ToolkitErrorException("offline", "WotR process for this session is not running.");

        return new BridgeSessionInfo { Key = key!, Pid = pid, StartTicks = startTicks, Hash = hash!, SaveId = saveId! };
    }

    internal static bool IsProcessMatching(int pid, string startTicks, string processName="Wrath")
    {
        try
        {
            using var proc = Process.GetProcessById(pid);
            if (proc.HasExited) return false;
            if (!string.Equals(proc.ProcessName, processName, StringComparison.OrdinalIgnoreCase)) return false;
            if (!string.IsNullOrEmpty(startTicks) &&
                proc.StartTime.ToUniversalTime().Ticks.ToString() != startTicks)
                return false;
            return true;
        }
        catch
        {
            return false;
        }
    }

    private static FreshnessState EvaluateFreshness(string repoRoot, StoredSnapshot snap, bool checkLive, bool liveNow)
    {
        if (liveNow)
        {
            return new FreshnessState
            {
                activeSession = true,
                sameSession = true,
                processAlive = true,
                areaMatches = true,
                stale = false,
                staleReasons = []
            };
        }

        var reasons = new List<string>();
        string bridgeDir = PathGuard.ResolveInside(repoRoot, "artifacts", "bridge");
        string runPath = Path.Combine(bridgeDir, "run.json");
        if (!File.Exists(runPath))
        {
            reasons.Add("session_ended");
            return new FreshnessState { activeSession = false, sameSession = false, processAlive = false, stale = true, staleReasons = reasons.ToArray() };
        }

        BridgeSessionInfo? liveRun = null;
        bool sameSession = false;
        bool processAlive = false;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(runPath));
            var root = doc.RootElement;
            string? key = GetStr(root, "key");
            sameSession = string.Equals(key, snap.session, StringComparison.Ordinal);
            if (!sameSession)
            {
                reasons.Add("session_replaced");
            }
            else
            {
                int pid = GetInt(root, "process") ?? 0;
                string startTicks = GetStr(root, "start") ?? "";
                string? hash = root.TryGetProperty("hashes", out var hashes) && hashes.ValueKind == JsonValueKind.Object
                    ? GetStr(hashes, "PathfinderBridge.dll") : null;
                processAlive = pid > 0 && IsProcessMatching(pid, startTicks);
                if (!processAlive)
                {
                    reasons.Add("game_exited");
                }
                else if (!string.IsNullOrEmpty(hash))
                {
                    liveRun = new BridgeSessionInfo { Key = key!, Pid = pid, StartTicks = startTicks, Hash = hash!, SaveId = GetStr(root, "saveId") ?? "" };
                }
            }
        }
        catch
        {
            reasons.Add("session_unreadable");
        }

        bool? areaMatches = null;
        int? currentFrame = null;
        string? currentState = null;

        if (checkLive && liveRun != null)
        {
            try
            {
                var status = CallBridge(repoRoot, liveRun, "status", null);
                currentState = GetStr(status, "state");
                currentFrame = GetInt(status, "frame");
                if (currentState is "offline" or "timeout" or "connecting" or "unknown")
                {
                    reasons.Add("bridge_disconnected:" + currentState);
                }
                else if (currentState != "area_ready")
                {
                    areaMatches = false;
                    reasons.Add("area_unloaded:" + (currentState ?? "unknown"));
                }
                else
                {
                    string? curArea = GetStr(status, "area");
                    string? curGameId = GetStr(status, "gameId");
                    areaMatches = string.Equals(curArea, snap.area, StringComparison.Ordinal);
                    if (areaMatches == false) reasons.Add("area_changed");
                    if (!string.Equals(curGameId, snap.gameId, StringComparison.Ordinal)) reasons.Add("save_changed");
                }
            }
            catch
            {
                reasons.Add("bridge_disconnected");
            }
        }

        return new FreshnessState
        {
            activeSession = sameSession && processAlive,
            sameSession = sameSession,
            processAlive = processAlive,
            areaMatches = areaMatches,
            currentState = currentState,
            currentFrame = currentFrame,
            stale = reasons.Count > 0,
            staleReasons = reasons.ToArray()
        };
    }

    private static JsonElement CallBridge(string repoRoot, BridgeSessionInfo run, string command, string? arg)
    {
        string clientDll = Path.Combine(repoRoot, "src", "Client", "bin", "Release", "net8.0-windows", "Client.dll");
        if (!File.Exists(clientDll))
            throw new ToolkitErrorException("client_missing", "Client.dll Release build is missing.");

        var psi = new ProcessStartInfo("dotnet")
        {
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8
        };
        psi.ArgumentList.Add(clientDll);
        psi.ArgumentList.Add(command);
        psi.ArgumentList.Add(run.Pid.ToString());
        psi.ArgumentList.Add(run.Key);
        psi.ArgumentList.Add(run.Hash);
        psi.ArgumentList.Add("6000");
        if (!string.IsNullOrEmpty(arg)) psi.ArgumentList.Add(arg);

        using var proc = Process.Start(psi) ?? throw new ToolkitErrorException("internal_error", "Failed to start Client.dll.");
        var stdoutTask = proc.StandardOutput.ReadToEndAsync();
        if (!proc.WaitForExit(10000))
        {
            try { proc.Kill(true); } catch { }
            throw new ToolkitErrorException("timeout", $"Bridge command {command} timed out.");
        }
        string raw = stdoutTask.GetAwaiter().GetResult().Trim();
        if (string.IsNullOrEmpty(raw))
            throw new ToolkitErrorException("bridge_unavailable", $"Empty response from Bridge command {command}.");

        using var doc = JsonDocument.Parse(raw);
        return doc.RootElement.Clone();
    }

    private static void ValidateLiveAreaReply(JsonElement reply, BridgeSessionInfo run, string command)
    {
        string? state = GetStr(reply, "state");
        string? reason = GetStr(reply, "reason");
        if (state != "area_ready")
            throw new ToolkitErrorException("snapshot_unavailable", $"{command} returned state={state} reason={reason}");
        if (!reply.TryGetProperty("isolated", out var iso) || iso.ValueKind != JsonValueKind.True)
            throw new ToolkitErrorException("isolation_required", $"{command} did not confirm isolated profile.");
        if (GetInt(reply, "version") != ProtocolVersion)
            throw new ToolkitErrorException("protocol_mismatch", $"Unexpected Bridge protocol version for {command}.");
        if (GetInt(reply, "pid") != run.Pid || !string.Equals(GetStr(reply, "hash"), run.Hash, StringComparison.OrdinalIgnoreCase))
            throw new ToolkitErrorException("wrong_session", $"Bridge identity mismatch for {command}.");
    }

    private static SavedParty ParseParty(JsonElement reply, List<string> issues)
    {
        var partyIssues = new List<string>();
        if (reply.TryGetProperty("partyIssues", out var pi) && pi.ValueKind == JsonValueKind.Array)
        {
            foreach (var item in pi.EnumerateArray())
            {
                if (item.ValueKind == JsonValueKind.String && !string.IsNullOrEmpty(item.GetString()))
                {
                    partyIssues.Add(item.GetString()!);
                    issues.Add("party:" + item.GetString()!);
                }
            }
        }

        string[]? portraits = null;
        if (reply.TryGetProperty("portraits", out var pEl) && pEl.ValueKind == JsonValueKind.Array)
            portraits = pEl.EnumerateArray().Where(e => e.ValueKind == JsonValueKind.String).Select(e => e.GetString()!).ToArray();

        var roster = new List<SavedPartyMember>();
        if (reply.TryGetProperty("roster", out var rEl) && rEl.ValueKind == JsonValueKind.Array)
        {
            foreach (var m in rEl.EnumerateArray())
            {
                var eq = new List<SavedEquipmentSlot>();
                if (m.TryGetProperty("equipment", out var eqEl) && eqEl.ValueKind == JsonValueKind.Array)
                {
                    foreach (var s in eqEl.EnumerateArray())
                    {
                        bool? occ = s.TryGetProperty("occupied", out var oEl) && oEl.ValueKind is JsonValueKind.True or JsonValueKind.False
                            ? oEl.GetBoolean() : null;
                        eq.Add(new SavedEquipmentSlot
                        {
                            slot = GetStr(s, "slot"),
                            occupied = occ,
                            guid = GetStr(s, "guid")
                        });
                    }
                }
                UnitPortraitInfo? portrait = m.TryGetProperty("portrait", out var ptEl) && ptEl.ValueKind == JsonValueKind.Object
                    ? JsonSerializer.Deserialize<UnitPortraitInfo>(ptEl.GetRawText()) : null;
                UnitBuffInfo[]? buffs = m.TryGetProperty("buffs", out var bfEl) && bfEl.ValueKind == JsonValueKind.Array
                    ? JsonSerializer.Deserialize<UnitBuffInfo[]>(bfEl.GetRawText()) : null;
                UnitActivatableAbilityInfo[]? abilities = m.TryGetProperty("activatableAbilities", out var abEl) && abEl.ValueKind == JsonValueKind.Array
                    ? JsonSerializer.Deserialize<UnitActivatableAbilityInfo[]>(abEl.GetRawText()) : null;
                roster.Add(new SavedPartyMember
                {
                    role = GetStr(m, "role"),
                    name = GetStr(m, "name"),
                    guid = GetStr(m, "guid"),
                    originalGuid = GetStr(m, "originalGuid"),
                    instance = GetStr(m, "instance"),
                    raceGuid = GetStr(m, "raceGuid"),
                    portrait = portrait,
                    buffs = buffs,
                    activatableAbilities = abilities,
                    handSet = GetInt(m, "handSet"),
                    equipment = eq.ToArray()
                });
            }
        }

        return new SavedParty
        {
            heroId = GetStr(reply, "heroId"),
            count = roster.Count,
            portraits = portraits,
            roster = roster.ToArray(),
            issues = partyIssues.ToArray()
        };
    }

    private static SavedArea ReadAllAreaUnits(string repoRoot, BridgeSessionInfo run, JsonElement firstReply, List<string> issues, out int? areaFrame)
    {
        areaFrame = null;
        if (!firstReply.TryGetProperty("units", out var uEl) || uEl.ValueKind != JsonValueKind.Object)
        {
            issues.Add("area_units_missing");
            return new SavedArea { items = [] };
        }

        string? snapToken = GetStr(uEl, "snapshot");
        areaFrame = GetInt(uEl, "frame") ?? GetInt(firstReply, "frame");
        int total = GetInt(uEl, "total") ?? 0;
        int skipped = GetInt(uEl, "skipped") ?? 0;
        string? issue = GetStr(uEl, "issue");
        if (skipped > 0) issues.Add("area_units_skipped:" + skipped);
        if (!string.IsNullOrEmpty(issue)) issues.Add("area_units:" + issue);

        var items = new List<SavedUnit>();
        AppendUnits(uEl, items);

        string? next = GetStr(uEl, "next");
        int pageCount = 1;
        while (!string.IsNullOrEmpty(next))
        {
            if (pageCount >= MaxAreaPages)
            {
                issues.Add("area_pages_limit");
                break;
            }
            var pageReply = CallBridge(repoRoot, run, "area_units", next);
            string? pState = GetStr(pageReply, "state");
            if (pState != "area_ready")
            {
                issues.Add("area_page_interrupted:" + (pState ?? "unknown") + ":" + (GetStr(pageReply, "reason") ?? ""));
                break;
            }
            if (!pageReply.TryGetProperty("units", out var pu) || pu.ValueKind != JsonValueKind.Object)
            {
                issues.Add("area_page_missing_units");
                break;
            }
            if (GetStr(pu, "snapshot") != snapToken || GetInt(pu, "frame") != areaFrame)
            {
                issues.Add("area_snapshot_inconsistent");
                break;
            }
            AppendUnits(pu, items);
            next = GetStr(pu, "next");
            pageCount++;
        }

        if (items.Count != total)
            issues.Add($"area_count_mismatch:{items.Count}/{total}");

        return new SavedArea
        {
            bridgeSnapshot = snapToken,
            total = total,
            skipped = skipped,
            issue = issue,
            items = items.ToArray()
        };
    }

    private static void AppendUnits(JsonElement unitsObj, List<SavedUnit> target)
    {
        if (!unitsObj.TryGetProperty("items", out var arr) || arr.ValueKind != JsonValueKind.Array) return;
        foreach (var item in arr.EnumerateArray())
        {
            target.Add(new SavedUnit
            {
                guid = GetStr(item, "guid"),
                originalGuid = GetStr(item, "originalGuid"),
                instance = GetStr(item, "instance"),
                x = GetFloat(item, "x"),
                y = GetFloat(item, "y"),
                z = GetFloat(item, "z"),
                orientation = GetFloat(item, "orientation"),
                active = item.TryGetProperty("active", out var a) && a.ValueKind == JsonValueKind.True,
                playerFaction = item.TryGetProperty("playerFaction", out var pf) && pf.ValueKind == JsonValueKind.True
            });
        }
    }

    private static StoredSnapshot LoadStoredSnapshot(string repoRoot, string session, string snapshotId)
    {
        string path = PathGuard.ResolveInside(repoRoot, "artifacts", "bridge", session, "snapshots", snapshotId + ".json");
        if (!File.Exists(path))
            throw new ToolkitErrorException("not_found", $"Snapshot not found: {session}/{snapshotId}");
        try
        {
            var snap = JsonSerializer.Deserialize<StoredSnapshot>(File.ReadAllBytes(path))
                ?? throw new ToolkitErrorException("invalid_snapshot", "Empty snapshot file.");
            if (snap.protocolVersion != ProtocolVersion || !string.Equals(snap.session, session, StringComparison.Ordinal))
                throw new ToolkitErrorException("invalid_snapshot", "Snapshot metadata mismatch.");
            return snap;
        }
        catch (JsonException ex)
        {
            throw new ToolkitErrorException("invalid_snapshot", "Corrupted snapshot JSON: " + ex.Message);
        }
    }

    private static void EnforceSizeLimit(object payload)
    {
        int size = Encoding.UTF8.GetByteCount(JsonSerializer.Serialize(payload, ToolkitEngine.JsonOptions));
        if (size > MaxPayloadBytes)
            throw new ToolkitErrorException("result_too_large", $"Snapshot response ({size} bytes) exceeds limit ({MaxPayloadBytes}). Narrow guids/instances or reduce limit.");
    }

    private static void RejectUnknown(JsonElement obj, params string[] allowed)
    {
        var set = new HashSet<string>(allowed, StringComparer.Ordinal);
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var p in obj.EnumerateObject())
        {
            if (!seen.Add(p.Name))
                throw new ToolkitErrorException("invalid_arguments", $"Duplicate argument: {p.Name}");
            if (!set.Contains(p.Name))
                throw new ToolkitErrorException("invalid_arguments", $"Unknown argument: {p.Name}");
        }
    }

    private static string RequireString(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var el) || el.ValueKind != JsonValueKind.String || string.IsNullOrEmpty(el.GetString()))
            throw new ToolkitErrorException("invalid_arguments", $"Missing or invalid string: {name}");
        return el.GetString()!;
    }

    private static string RequireHex32(JsonElement obj, string name)
    {
        string value = RequireString(obj, name);
        if (value.Contains("..") || value.Contains('/') || value.Contains('\\') || value.Contains(':'))
            throw new ToolkitErrorException("path_violation", $"Unsafe identifier: {name}");
        if (!Hex32.IsMatch(value))
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be 32 lowercase hex characters.");
        return value;
    }

    private static string? OptionalHex32(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var el)) return null;
        if (el.ValueKind != JsonValueKind.String)
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be a string.");
        string value = el.GetString()!;
        if (value.Contains("..") || value.Contains('/') || value.Contains('\\') || value.Contains(':'))
            throw new ToolkitErrorException("path_violation", $"Unsafe identifier: {name}");
        if (!Hex32.IsMatch(value))
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be 32 lowercase hex characters.");
        return value;
    }

    private static HashSet<string>? OptionalHexList(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var el)) return null;
        if (el.ValueKind != JsonValueKind.Array)
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be an array.");
        var set = new HashSet<string>(StringComparer.Ordinal);
        int count = 0;
        foreach (var item in el.EnumerateArray())
        {
            count++;
            if (count > MaxFilterItems || item.ValueKind != JsonValueKind.String || !Hex32.IsMatch(item.GetString()!))
                throw new ToolkitErrorException("invalid_arguments", $"{name} must contain 1..{MaxFilterItems} 32-hex GUIDs.");
            set.Add(item.GetString()!);
        }
        if (count == 0) throw new ToolkitErrorException("invalid_arguments", $"{name} must not be empty.");
        return set;
    }

    private static HashSet<string>? OptionalInstanceList(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var el)) return null;
        if (el.ValueKind != JsonValueKind.Array)
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be an array.");
        var set = new HashSet<string>(StringComparer.Ordinal);
        int count = 0;
        foreach (var item in el.EnumerateArray())
        {
            count++;
            if (count > MaxFilterItems || item.ValueKind != JsonValueKind.String || !InstanceSafe.IsMatch(item.GetString()!))
                throw new ToolkitErrorException("invalid_arguments", $"{name} must contain 1..{MaxFilterItems} valid instance IDs.");
            set.Add(item.GetString()!);
        }
        if (count == 0) throw new ToolkitErrorException("invalid_arguments", $"{name} must not be empty.");
        return set;
    }

    private static bool OptionalBool(JsonElement obj, string name, bool fallback)
    {
        if (!obj.TryGetProperty(name, out var el)) return fallback;
        if (el.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be boolean.");
        return el.GetBoolean();
    }

    private static int OptionalInt(JsonElement obj, string name, int fallback, int min, int max)
    {
        if (!obj.TryGetProperty(name, out var el)) return fallback;
        if (el.ValueKind != JsonValueKind.Number || !el.TryGetInt32(out int v) || v < min || v > max)
            throw new ToolkitErrorException("invalid_arguments", $"{name} must be an integer in {min}..{max}.");
        return v;
    }

    private static string? GetStr(JsonElement el, string name) =>
        el.TryGetProperty(name, out var p) && p.ValueKind == JsonValueKind.String ? p.GetString() : null;

    private static int? GetInt(JsonElement el, string name) =>
        el.TryGetProperty(name, out var p) && p.ValueKind == JsonValueKind.Number && p.TryGetInt32(out int v) ? v : null;

    private static float GetFloat(JsonElement el, string name) =>
        el.TryGetProperty(name, out var p) && p.ValueKind == JsonValueKind.Number && p.TryGetSingle(out float v) ? v : 0f;

    internal sealed class StoredSnapshot
    {
        public string snapshotId { get; set; } = "";
        public int protocolVersion { get; set; }
        public string adapter { get; set; } = "";
        public string? gameVersion { get; set; }
        public string? bridgeBuild { get; set; }
        public string? bridgeHash { get; set; }
        public string session { get; set; } = "";
        public string? saveId { get; set; }
        public string? area { get; set; }
        public string? gameId { get; set; }
        public int? partyFrame { get; set; }
        public int? areaFrame { get; set; }
        public string capturedAtUtc { get; set; } = "";
        public bool partial { get; set; }
        public string[] issues { get; set; } = [];
        public SavedParty? party { get; set; }
        public SavedArea? areaUnits { get; set; }
    }

    internal sealed class SavedParty
    {
        public string? heroId { get; set; }
        public int count { get; set; }
        public string[]? portraits { get; set; }
        public SavedPartyMember[] roster { get; set; } = [];
        public string[] issues { get; set; } = [];
    }

    internal sealed class SavedPartyMember
    {
        public string? role { get; set; }
        public string? name { get; set; }
        public string? guid { get; set; }
        public string? originalGuid { get; set; }
        public string? instance { get; set; }
        public string? raceGuid { get; set; }
        public UnitPortraitInfo? portrait { get; set; }
        public UnitBuffInfo[]? buffs { get; set; }
        public UnitActivatableAbilityInfo[]? activatableAbilities { get; set; }
        public int? handSet { get; set; }
        public SavedEquipmentSlot[] equipment { get; set; } = [];
    }

    internal sealed class SavedEquipmentSlot
    {
        public string? slot { get; set; }
        public bool? occupied { get; set; }
        public string? guid { get; set; }
    }

    internal sealed class SavedArea
    {
        public string? bridgeSnapshot { get; set; }
        public int total { get; set; }
        public int skipped { get; set; }
        public string? issue { get; set; }
        public SavedUnit[] items { get; set; } = [];
    }

    internal sealed class SavedUnit
    {
        public string? guid { get; set; }
        public string? originalGuid { get; set; }
        public string? instance { get; set; }
        public float x { get; set; }
        public float y { get; set; }
        public float z { get; set; }
        public float orientation { get; set; }
        public bool active { get; set; }
        public bool playerFaction { get; set; }
    }

    internal sealed class FreshnessState
    {
        public bool activeSession { get; set; }
        public bool sameSession { get; set; }
        public bool processAlive { get; set; }
        public bool? areaMatches { get; set; }
        public string? currentState { get; set; }
        public int? currentFrame { get; set; }
        public bool stale { get; set; }
        public string[] staleReasons { get; set; } = [];
    }
}
