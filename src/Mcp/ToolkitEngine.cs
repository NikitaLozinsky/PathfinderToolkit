using System.Diagnostics;
using System.IO.Compression;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;

namespace PathfinderToolkit.Mcp;

public sealed class ToolError
{
    public string code { get; set; } = "";
    public string message { get; set; } = "";
    public object? details { get; set; }
}

public sealed class ToolResult
{
    public bool ok { get; set; }
    public string tool { get; set; } = "";
    public object? data { get; set; }
    public ToolError? error { get; set; }
}

public sealed class ToolkitEngine
{
    public static readonly JsonSerializerOptions JsonOptions = new()
    {
        WriteIndented = false,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    private static readonly HashSet<string> KnownScenarios = new(StringComparer.Ordinal) { "token" };

    private readonly string _repoRoot;
    private readonly string _artifactsDir;
    private readonly string _savesDir;
    private readonly string _scenariosDir;
    private readonly string _bridgeRunJson;
    private readonly string _pwshPath;
    private readonly RunStore _store;

    public string RepoRoot => _repoRoot;

    public ToolkitEngine(string repoRoot, string? pwshPath = null)
    {
        _repoRoot = PathGuard.AssertLocalPath(repoRoot);
        _artifactsDir = PathGuard.ResolveInside(_repoRoot, "artifacts");
        Directory.CreateDirectory(_artifactsDir);
        _savesDir = Path.Combine(_artifactsDir, "saves");
        _scenariosDir = Path.Combine(_artifactsDir, "scenario");
        _bridgeRunJson = Path.Combine(_artifactsDir, "bridge", "run.json");
        _pwshPath = ResolvePwsh(pwshPath);
        _store = new RunStore(_repoRoot);
    }

    public static string ResolvePwsh(string? explicitPath)
    {
        if (!string.IsNullOrWhiteSpace(explicitPath))
            return PathGuard.AssertLocalPath(explicitPath);

        string? envPath = Environment.GetEnvironmentVariable("PFKIT_PWSH");
        if (!string.IsNullOrWhiteSpace(envPath) && File.Exists(envPath))
            return PathGuard.AssertLocalPath(envPath);

        string localApps = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Microsoft", "WindowsApps", "pwsh.exe");
        string[] candidates =
        [
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "PowerShell", "7", "pwsh.exe"),
            localApps
        ];
        foreach (string c in candidates)
        {
            if (File.Exists(c))
                return c;
        }

        string? pathVar = Environment.GetEnvironmentVariable("PATH");
        if (!string.IsNullOrWhiteSpace(pathVar))
        {
            foreach (string dir in pathVar.Split(Path.PathSeparator, StringSplitOptions.RemoveEmptyEntries))
            {
                string candidate = Path.Combine(dir.Trim(), "pwsh.exe");
                if (File.Exists(candidate))
                    return candidate;
            }
        }

        return "pwsh.exe";
    }

    public ToolResult Invoke(string toolName, JsonElement? arguments)
    {
        try
        {
            JsonElement obj = EnsureObjectOrEmpty(arguments);
            object data = toolName switch
            {
                "pfkit_status" => HandleStatus(obj),
                "pfkit_list" => HandleList(obj),
                "pfkit_run" => HandleRun(obj),
                "pfkit_wait" => HandleWait(obj),
                "pfkit_cancel" => HandleCancel(obj),
                "pfkit_report" => HandleReport(obj),
                _ => throw new ToolkitErrorException("unknown_tool", $"Unknown tool: {toolName}")
            };

            return new ToolResult { ok = true, tool = toolName, data = data };
        }
        catch (ToolkitErrorException ex)
        {
            return new ToolResult
            {
                ok = false,
                tool = toolName,
                error = new ToolError { code = ex.Code, message = ex.Message, details = ex.Details }
            };
        }
        catch (Exception ex)
        {
            return new ToolResult
            {
                ok = false,
                tool = toolName,
                error = new ToolError { code = "internal_error", message = ex.Message }
            };
        }
    }

    private object HandleStatus(JsonElement args)
    {
        RejectUnknownProperties(args, "runId");
        string? runId = GetOptionalString(args, "runId");
        if (runId is not null)
            runId = PathGuard.ValidateRunId(runId);

        var snapshot = _store.ReadSnapshot();
        var active = snapshot.runs.LastOrDefault(r => r.status == "running");
        bool gameRunning = Process.GetProcessesByName("Wrath").Length > 0;
        object? bridgeInfo = ReadBridgeSession();

        object? targetRun = null;
        if (runId is not null)
        {
            var rec = snapshot.runs.LastOrDefault(r => r.runId == runId);
            targetRun = rec is not null ? BuildRunView(rec) : ReadExternalScenarioStatus(runId);
            if (targetRun is null)
                throw new ToolkitErrorException("not_found", $"Run not found: {runId}");
        }

        return new
        {
            gameRunning,
            bridgeActive = bridgeInfo is not null,
            bridgeSession = bridgeInfo,
            activeRun = active is not null ? BuildRunView(active) : null,
            run = targetRun
        };
    }

    private object HandleList(JsonElement args)
    {
        RejectUnknownProperties(args, "limit", "offset");
        int limit = GetOptionalInt(args, "limit", 20, 1, 100);
        int offset = GetOptionalInt(args, "offset", 0, 0, int.MaxValue);

        var scenarios = new[]
        {
            new
            {
                id = "token",
                script = "checks/RunToken.ps1",
                description = "Build, deploy, inspect (ruRU/enGB), cold-reload, screenshot, and package PathfinderToken."
            }
        };

        var allSaves = new List<object>();
        if (Directory.Exists(_savesDir))
        {
            PathGuard.ResolveInside(_artifactsDir, "saves");
            var files = Directory.GetFiles(_savesDir, "*.zks", SearchOption.TopDirectoryOnly)
                .OrderBy(Path.GetFileName, StringComparer.OrdinalIgnoreCase);

            foreach (string file in files)
            {
                string fileName = Path.GetFileName(file);
                string stem = Path.GetFileNameWithoutExtension(file);
                if (stem.Length != 64 || !stem.All(c => (c >= '0' && c <= '9') || (c >= 'A' && c <= 'F')))
                    continue;
                if ((File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0)
                    continue;

                allSaves.Add(ReadSaveHeaderSummary(file, stem, fileName));
            }
        }

        int total = allSaves.Count;
        var page = allSaves.Skip(offset).Take(limit).ToList();
        bool hasMore = offset + page.Count < total;

        return new
        {
            scenarios,
            saves = page,
            total,
            count = page.Count,
            offset,
            hasMore,
            nextOffset = hasMore ? offset + page.Count : (int?)null
        };
    }

    private object HandleRun(JsonElement args)
    {
        RejectUnknownProperties(args, "scenario", "saveId", "maxAttempts", "negative", "requestKey", "owner");
        string scenario = GetRequiredString(args, "scenario");
        if (!KnownScenarios.Contains(scenario))
            throw new ToolkitErrorException("unknown_scenario", $"Unknown scenario: {scenario}. Allowed: token.");

        string saveId = PathGuard.ValidateSaveId(GetRequiredString(args, "saveId"));
        int maxAttempts = GetOptionalInt(args, "maxAttempts", 1, 1, 2);
        bool negative = GetOptionalBool(args, "negative", false);
        string? requestKey = GetOptionalString(args, "requestKey");
        if (requestKey is not null)
            requestKey = PathGuard.ValidateIdentifier(requestKey, "requestKey");
        string owner = GetOptionalString(args, "owner") ?? "default";
        owner = PathGuard.ValidateIdentifier(owner, "owner");

        string savePath = PathGuard.ResolveInside(_artifactsDir, "saves", saveId + ".zks");
        if (!File.Exists(savePath))
            throw new ToolkitErrorException("not_found", $"Verified save copy not found in artifacts/saves: {saveId}");

        string scriptPath = PathGuard.ResolveInside(_repoRoot, "checks", "RunToken.ps1");
        if (!File.Exists(scriptPath))
            throw new ToolkitErrorException("not_found", "Scenario runner script checks/RunToken.ps1 is missing.");

        return _store.WithLock<object>(doc =>
        {
            if (requestKey is not null)
            {
                var existing = doc.runs.LastOrDefault(r => string.Equals(r.requestKey, requestKey, StringComparison.Ordinal));
                if (existing is not null)
                {
                    if (!existing.MatchesRequest(scenario, saveId, maxAttempts, negative, owner))
                    {
                        throw new ToolkitErrorException(
                            "conflict",
                            $"requestKey '{requestKey}' was already used with different parameters.",
                            new { existingRunId = existing.runId, requestKey });
                    }

                    return new
                    {
                        runId = existing.runId,
                        scenario = existing.scenario,
                        saveId = existing.saveId,
                        maxAttempts = existing.maxAttempts,
                        negative = existing.negative,
                        requestKey = existing.requestKey,
                        owner = existing.owner,
                        status = existing.status,
                        pid = existing.pid,
                        reused = true,
                        directory = existing.directory
                    };
                }
            }

            var active = doc.runs.LastOrDefault(r => r.status == "running");
            if (active is not null)
            {
                throw new ToolkitErrorException(
                    "busy",
                    $"Another toolkit run is already active: {active.runId}",
                    new { activeRunId = active.runId, status = active.status });
            }

            if (File.Exists(_bridgeRunJson))
            {
                throw new ToolkitErrorException(
                    "busy",
                    "Bridge session is already active (artifacts/bridge/run.json exists).");
            }

            if (Process.GetProcessesByName("Wrath").Length > 0)
            {
                throw new ToolkitErrorException(
                    "busy",
                    "Wrath.exe is already running. Close the game before starting an automated run.");
            }

            string runId = Guid.NewGuid().ToString("N");
            Directory.CreateDirectory(_scenariosDir);
            string scenarioDir = PathGuard.ResolveInside(_scenariosDir, runId);
            Directory.CreateDirectory(scenarioDir);
            string logPath = PathGuard.ResolveInside(scenarioDir, "runner.log");

            var (pid, startTicks) = StartRunnerProcess(scriptPath, saveId, maxAttempts, negative, runId, logPath);

            string now = DateTime.UtcNow.ToString("O");
            var record = new RunRecord
            {
                runId = runId,
                scenario = scenario,
                saveId = saveId,
                maxAttempts = maxAttempts,
                negative = negative,
                requestKey = requestKey,
                owner = owner,
                status = "running",
                pid = pid,
                startTicks = startTicks,
                createdUtc = now,
                updatedUtc = now,
                directory = PathGuard.ToRelativeUnixPath(_repoRoot, scenarioDir)
            };
            doc.runs.Add(record);

            return new
            {
                runId = record.runId,
                scenario = record.scenario,
                saveId = record.saveId,
                maxAttempts = record.maxAttempts,
                negative = record.negative,
                requestKey = record.requestKey,
                owner = record.owner,
                status = record.status,
                pid = record.pid,
                reused = false,
                directory = record.directory
            };
        });
    }

    private object HandleWait(JsonElement args)
    {
        RejectUnknownProperties(args, "runId", "timeoutSeconds");
        string runId = PathGuard.ValidateRunId(GetRequiredString(args, "runId"));
        int timeoutSeconds = GetOptionalInt(args, "timeoutSeconds", 5, 1, 30);

        var deadline = DateTime.UtcNow.AddSeconds(timeoutSeconds);
        while (true)
        {
            var snapshot = _store.ReadSnapshot();
            var rec = snapshot.runs.LastOrDefault(r => r.runId == runId);
            if (rec is null)
            {
                object? external = ReadExternalScenarioStatus(runId);
                if (external is null)
                    throw new ToolkitErrorException("not_found", $"Run not found: {runId}");
                return new
                {
                    runId,
                    timedOut = false,
                    external = true,
                    run = external
                };
            }

            if (rec.status != "running")
            {
                return BuildWaitView(rec, timedOut: false);
            }

            if (DateTime.UtcNow >= deadline)
            {
                // Timeout is never cancellation.
                return BuildWaitView(rec, timedOut: true);
            }

            Thread.Sleep(200);
        }
    }

    private object HandleCancel(JsonElement args)
    {
        RejectUnknownProperties(args, "runId", "owner");
        string runId = PathGuard.ValidateRunId(GetRequiredString(args, "runId"));
        string owner = GetOptionalString(args, "owner") ?? "default";
        owner = PathGuard.ValidateIdentifier(owner, "owner");

        return _store.WithLock<object>(doc =>
        {
            var rec = doc.runs.LastOrDefault(r => r.runId == runId);
            if (rec is null)
                throw new ToolkitErrorException("not_found", $"Run not found: {runId}");

            if (!string.Equals(rec.owner, owner, StringComparison.Ordinal))
            {
                throw new ToolkitErrorException(
                    "forbidden",
                    $"Run '{runId}' is owned by another client and cannot be cancelled by '{owner}'.",
                    new { runId });
            }

            if (rec.status != "running")
            {
                return new
                {
                    runId = rec.runId,
                    owner = rec.owner,
                    status = rec.status,
                    cancelRequested = rec.cancelRequestedUtc is not null,
                    alreadyFinished = true
                };
            }

            string scenarioDir = PathGuard.ResolveInside(_scenariosDir, runId);
            Directory.CreateDirectory(scenarioDir);
            string cancelPath = PathGuard.ResolveInside(scenarioDir, "CANCEL");
            if (!File.Exists(cancelPath))
                File.WriteAllText(cancelPath, DateTime.UtcNow.ToString("O"));

            rec.cancelRequestedUtc ??= DateTime.UtcNow.ToString("O");
            rec.updatedUtc = DateTime.UtcNow.ToString("O");

            return new
            {
                runId = rec.runId,
                owner = rec.owner,
                status = rec.status,
                cancelRequested = true,
                alreadyFinished = false
            };
        });
    }

    private object HandleReport(JsonElement args)
    {
        RejectUnknownProperties(args, "runId", "attempt");
        string runId = PathGuard.ValidateRunId(GetRequiredString(args, "runId"));
        int? requestedAttempt = HasProperty(args, "attempt") ? GetOptionalInt(args, "attempt", 1, 1, 2) : null;

        var snapshot = _store.ReadSnapshot();
        var rec = snapshot.runs.LastOrDefault(r => r.runId == runId);

        string scenarioDir = PathGuard.ResolveInside(_scenariosDir, runId);
        string indexPath = Path.Combine(scenarioDir, "index.json");
        if (!File.Exists(indexPath))
        {
            if (rec is null)
                throw new ToolkitErrorException("not_found", $"Report not found for runId: {runId}");

            return new
            {
                runId = rec.runId,
                status = rec.status,
                source = rec.saveId,
                expected = rec.negative ? 2 : 1,
                limit = rec.maxAttempts,
                attemptCount = 0,
                error = rec.error,
                cancelRequested = rec.cancelRequestedUtc is not null,
                directory = rec.directory
            };
        }

        using var indexDoc = JsonDocument.Parse(File.ReadAllText(indexPath));
        var root = indexDoc.RootElement;
        string status = GetJsonString(root, "status") ?? rec?.status ?? "unknown";
        if (rec is not null && status == "running" && rec.status != "running")
            status = rec.status;

        string? source = GetJsonString(root, "source") ?? rec?.saveId;
        int expected = GetJsonInt(root, "expected") ?? (rec?.negative == true ? 2 : 1);
        int limit = GetJsonInt(root, "limit") ?? rec?.maxAttempts ?? 1;

        int attemptCount = 0;
        if (root.TryGetProperty("attempts", out var attemptsEl))
        {
            attemptCount = attemptsEl.ValueKind == JsonValueKind.Array ? attemptsEl.GetArrayLength() :
                attemptsEl.ValueKind == JsonValueKind.Object ? 1 : 0;
        }

        int attemptNum = requestedAttempt ?? Math.Max(1, attemptCount);
        string attemptDir = PathGuard.ResolveInside(scenarioDir, $"attempt-{attemptNum}");
        string reportJsonPath = Path.Combine(attemptDir, "report.json");

        JsonNode? build = null;
        JsonNode? negativeNode = null;
        JsonNode? checksNode = null;
        string? resultSave = null;
        string? packageHash = null;
        string? error = rec?.error;
        int? actual = null;
        int? seconds = null;
        bool? cleanup = null;
        List<string> newExceptions = [];
        int newExceptionsCount = 0;
        var files = new Dictionary<string, string>();

        if (File.Exists(reportJsonPath))
        {
            using var repDoc = JsonDocument.Parse(File.ReadAllText(reportJsonPath));
            var rep = repDoc.RootElement;
            status = GetJsonString(rep, "status") ?? status;
            error = GetJsonString(rep, "error") ?? error;
            actual = GetJsonInt(rep, "actual");
            seconds = GetJsonInt(rep, "seconds");
            cleanup = GetJsonBool(rep, "cleanup");
            resultSave = GetJsonString(rep, "resultSave");
            packageHash = GetJsonString(rep, "packageHash");

            if (rep.TryGetProperty("build", out var b))
                build = JsonNode.Parse(b.GetRawText());
            if (rep.TryGetProperty("negative", out var neg))
                negativeNode = JsonNode.Parse(neg.GetRawText());
            if (rep.TryGetProperty("checks", out var chk))
                checksNode = JsonNode.Parse(chk.GetRawText());
            if (rep.TryGetProperty("newExceptions", out var exEl) && exEl.ValueKind == JsonValueKind.Array)
            {
                newExceptionsCount = exEl.GetArrayLength();
                foreach (var item in exEl.EnumerateArray().Take(20))
                {
                    if (item.ValueKind == JsonValueKind.String)
                        newExceptions.Add(item.GetString()!);
                }
            }

            AddFileIfExists(files, "reportJson", reportJsonPath);
            AddFileIfExists(files, "reportMd", Path.Combine(attemptDir, "report.md"));
            AddFileIfExists(files, "screenshot", Path.Combine(attemptDir, "inventory.png"));
            AddFileIfExists(files, "packageZip", Path.Combine(attemptDir, "PathfinderToken.zip"));
            foreach (string phase in new[] { "control", "grant", "reload" })
            {
                string? relJournal = GetJsonString(rep, phase + "Journal");
                if (!string.IsNullOrWhiteSpace(relJournal))
                {
                    string resolved = Path.GetFullPath(Path.Combine(attemptDir, relJournal));
                    if (resolved.StartsWith(_artifactsDir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) &&
                        Directory.Exists(resolved))
                    {
                        files[phase + "Journal"] = PathGuard.ToRelativeUnixPath(_repoRoot, resolved);
                    }
                }
            }
        }

        return new
        {
            runId,
            status,
            source,
            expected,
            actual,
            limit,
            attemptCount,
            attemptNumber = attemptNum,
            error,
            seconds,
            cleanup,
            build,
            resultSave,
            packageHash,
            negative = negativeNode,
            checks = checksNode,
            newExceptionsCount,
            newExceptions,
            files,
            directory = PathGuard.ToRelativeUnixPath(_repoRoot, scenarioDir)
        };
    }

    private (int Pid, long StartTicks) StartRunnerProcess(string scriptPath, string saveId, int maxAttempts, bool negative, string runId, string logPath)
    {
        static string PsQuote(string s) => "'" + s.Replace("'", "''") + "'";
        var sb = new StringBuilder();
        sb.Append("& ").Append(PsQuote(scriptPath))
          .Append(" -SaveId ").Append(PsQuote(saveId))
          .Append(" -MaxAttempts ").Append(maxAttempts)
          .Append(" -ScenarioId ").Append(PsQuote(runId));
        if (negative)
            sb.Append(" -Negative");
        sb.Append(" *> ").Append(PsQuote(logPath));

        string encoded = Convert.ToBase64String(Encoding.Unicode.GetBytes(sb.ToString()));
        string arguments = $"-NoProfile -ExecutionPolicy Bypass -EncodedCommand {encoded}";
        return DetachedProcess.Start(_pwshPath, arguments, _repoRoot);
    }

    private object BuildRunView(RunRecord rec)
    {
        var (attemptCount, currentPhase) = InspectProgressOnDisk(rec.runId);
        return new
        {
            runId = rec.runId,
            scenario = rec.scenario,
            saveId = rec.saveId,
            maxAttempts = rec.maxAttempts,
            negative = rec.negative,
            requestKey = rec.requestKey,
            owner = rec.owner,
            status = rec.status,
            pid = rec.pid,
            runnerAlive = rec.status == "running" && _store.IsProcessAlive(rec.pid, rec.startTicks),
            cancelRequested = rec.cancelRequestedUtc is not null,
            attemptCount,
            currentPhase,
            error = rec.error,
            directory = rec.directory
        };
    }

    private object BuildWaitView(RunRecord rec, bool timedOut)
    {
        var (attemptCount, currentPhase) = InspectProgressOnDisk(rec.runId);
        return new
        {
            runId = rec.runId,
            status = rec.status,
            timedOut,
            owner = rec.owner,
            requestKey = rec.requestKey,
            runnerAlive = rec.status == "running" && _store.IsProcessAlive(rec.pid, rec.startTicks),
            cancelRequested = rec.cancelRequestedUtc is not null,
            attemptCount,
            currentPhase,
            error = rec.error,
            directory = rec.directory
        };
    }

    private (int attemptCount, string? currentPhase) InspectProgressOnDisk(string runId)
    {
        string dir = PathGuard.ResolveInside(_scenariosDir, runId);
        if (!Directory.Exists(dir)) return (0, null);
        int maxAttempt = 0;
        foreach (string sub in Directory.GetDirectories(dir, "attempt-*"))
        {
            string name = Path.GetFileName(sub);
            if (int.TryParse(name.AsSpan("attempt-".Length), out int n) && n > maxAttempt)
                maxAttempt = n;
        }
        if (maxAttempt == 0) return (0, null);
        string latest = Path.Combine(dir, $"attempt-{maxAttempt}");
        string? phase = null;
        if (File.Exists(Path.Combine(latest, "reload.key"))) phase = "reload";
        else if (File.Exists(Path.Combine(latest, "grant.key"))) phase = "grant";
        else if (File.Exists(Path.Combine(latest, "control.key"))) phase = "control";
        else if (File.Exists(Path.Combine(latest, "build.log"))) phase = "build";
        return (maxAttempt, phase);
    }

    private object? ReadExternalScenarioStatus(string runId)
    {
        string dir = PathGuard.ResolveInside(_scenariosDir, runId);
        string indexPath = Path.Combine(dir, "index.json");
        if (!File.Exists(indexPath)) return null;
        using var doc = JsonDocument.Parse(File.ReadAllText(indexPath));
        var root = doc.RootElement;
        var (attemptCount, currentPhase) = InspectProgressOnDisk(runId);
        return new
        {
            runId,
            status = GetJsonString(root, "status") ?? "unknown",
            saveId = GetJsonString(root, "source"),
            expected = GetJsonInt(root, "expected"),
            limit = GetJsonInt(root, "limit"),
            attemptCount,
            currentPhase,
            external = true,
            directory = PathGuard.ToRelativeUnixPath(_repoRoot, dir)
        };
    }

    private object? ReadBridgeSession()
    {
        if (!File.Exists(_bridgeRunJson)) return null;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllText(_bridgeRunJson));
            var r = doc.RootElement;
            return new
            {
                key = GetJsonString(r, "key"),
                process = GetJsonInt(r, "process"),
                saveId = GetJsonString(r, "saveId"),
                ordinary = GetJsonBool(r, "ordinary")
            };
        }
        catch
        {
            return new { active = true };
        }
    }

    private static object ReadSaveHeaderSummary(string path, string id, string fileName)
    {
        try
        {
            using var zip = ZipFile.OpenRead(path);
            var entry = zip.GetEntry("header.json");
            if (entry is null || entry.Length == 0 || entry.Length > 2_097_152)
                return new { id, file = fileName, status = "invalid" };
            using var reader = new StreamReader(entry.Open());
            using var doc = JsonDocument.Parse(reader.ReadToEnd());
            var h = doc.RootElement;
            return new
            {
                id,
                file = fileName,
                status = "indexed",
                name = GetJsonString(h, "Name"),
                type = GetJsonString(h, "Type"),
                area = GetJsonString(h, "Area"),
                campaign = GetJsonString(h, "Campaign"),
                gameSaveTime = GetJsonString(h, "GameSaveTime"),
                compatibilityVersion = GetJsonInt(h, "CompatibilityVersion")
            };
        }
        catch
        {
            return new { id, file = fileName, status = "invalid" };
        }
    }

    private void AddFileIfExists(Dictionary<string, string> files, string key, string path)
    {
        if (File.Exists(path))
            files[key] = PathGuard.ToRelativeUnixPath(_repoRoot, path);
    }

    private static JsonElement EnsureObjectOrEmpty(JsonElement? el)
    {
        if (el is null || el.Value.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined)
        {
            using var empty = JsonDocument.Parse("{}");
            return empty.RootElement.Clone();
        }
        if (el.Value.ValueKind != JsonValueKind.Object)
            throw new ToolkitErrorException("invalid_arguments", "Tool arguments must be a JSON object.");
        return el.Value;
    }

    private static void RejectUnknownProperties(JsonElement obj, params string[] allowed)
    {
        var set = new HashSet<string>(allowed, StringComparer.Ordinal);
        foreach (var prop in obj.EnumerateObject())
        {
            if (!set.Contains(prop.Name))
                throw new ToolkitErrorException("invalid_arguments", $"Unknown argument: {prop.Name}");
        }
    }

    private static bool HasProperty(JsonElement obj, string name) =>
        obj.TryGetProperty(name, out var v) && v.ValueKind != JsonValueKind.Null;

    private static string GetRequiredString(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var v) || v.ValueKind != JsonValueKind.String)
            throw new ToolkitErrorException("invalid_arguments", $"Missing or non-string required argument: {name}");
        return v.GetString()!;
    }

    private static string? GetOptionalString(JsonElement obj, string name)
    {
        if (!obj.TryGetProperty(name, out var v) || v.ValueKind == JsonValueKind.Null)
            return null;
        if (v.ValueKind != JsonValueKind.String)
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be a string.");
        return v.GetString();
    }

    private static int GetOptionalInt(JsonElement obj, string name, int defaultValue, int min, int max)
    {
        if (!obj.TryGetProperty(name, out var v) || v.ValueKind == JsonValueKind.Null)
            return defaultValue;
        if (v.ValueKind != JsonValueKind.Number || !v.TryGetInt32(out int val))
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be an integer.");
        if (val < min || val > max)
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be between {min} and {max}.");
        return val;
    }

    private static bool GetOptionalBool(JsonElement obj, string name, bool defaultValue)
    {
        if (!obj.TryGetProperty(name, out var v) || v.ValueKind == JsonValueKind.Null)
            return defaultValue;
        if (v.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be a boolean.");
        return v.GetBoolean();
    }

    private static string? GetJsonString(JsonElement el, string name) =>
        el.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

    private static int? GetJsonInt(JsonElement el, string name) =>
        el.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetInt32(out int n) ? n : null;

    private static bool? GetJsonBool(JsonElement el, string name) =>
        el.TryGetProperty(name, out var v) && v.ValueKind is JsonValueKind.True or JsonValueKind.False ? v.GetBoolean() : null;
}
