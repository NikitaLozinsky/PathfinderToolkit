using System.Diagnostics;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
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

    private static readonly HashSet<string> KnownScenarios = new(StringComparer.Ordinal) { "token", "modcheck", "modcheck-story", "modcheck-companion", "recipe", "kingmaker" };

    private readonly string _repoRoot;
    private readonly string _artifactsDir;
    private string SavesDir(bool km) => km ? PathGuard.ResolveInside(_artifactsDir, "kingmaker", "saves")
        : PathGuard.ResolveInside(_artifactsDir, "saves");
    private string KmBridge => PathGuard.ResolveInside(_artifactsDir, "kingmaker", "bridge", "run.json");
    private static bool GameRunning() => Process.GetProcessesByName("Wrath").Length > 0 ||
        Process.GetProcessesByName("Kingmaker").Length > 0;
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

    public ToolResult Invoke(string toolName, JsonElement? arguments, CancellationToken token = default)
    {
        try
        {
            JsonElement obj = EnsureObjectOrEmpty(arguments);
            object data = toolName switch
            {
                _ when GameControl.Supports(toolName) => GameControl.Invoke(_repoRoot, toolName, obj),
                "pfkit_snapshot" => SceneSnapshot.Invoke(_repoRoot, obj),
                "pfkit_story" => Story(obj, token),
                "pfkit_search" => Search(obj, token),
                "pfkit_blueprints" => Blueprints(obj, token),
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

    internal static readonly string[] Sources = ["all", "localization", "blueprints", "story", "code", "libs", "mods", "installed", "api"];

    private object Search(JsonElement args, CancellationToken token)
    {
        RejectUnknownProperties(args, "game", "source", "query", "limit");
        string game = GetRequiredString(args, "game");
        string source = GetOptionalString(args, "source") ?? "all";
        string query = GetRequiredString(args, "query").Trim();
        int limit = GetOptionalInt(args, "limit", 5, 1, 20);
        if (game is not ("KM" or "WOTR") || !Sources.Contains(source) ||
            query.Length is < 1 or > 256 || query.Any(char.IsControl))
            throw new ToolkitErrorException("invalid_arguments", "Invalid search parameters.");
        return RunMetadata(["src/Metadata/discovery.py", "--source", source, "--limit", limit.ToString(),
                            "--", game, query], token);
    }

    private object Blueprints(JsonElement args, CancellationToken token)
    {
        string action = GetRequiredString(args, "action");
        if (action == "project")
        {
            RejectUnknownProperties(args, "game", "action", "project", "guid", "limit");
            string project = GetRequiredString(args, "project");
            string guid = GetRequiredString(args, "guid");
            int size = GetOptionalInt(args, "limit", 20, 1, 20);
            if (GetRequiredString(args, "game") != "WOTR" ||
                !Regex.IsMatch(project, @"\A[A-Za-z0-9_-][A-Za-z0-9_.-]{0,63}\z") || project.EndsWith('.') ||
                guid.Length != 32 || !Guid.TryParseExact(guid, "N", out _))
                throw new ToolkitErrorException("invalid_arguments", "Expected WOTR, src project name and GUID.");
            PathGuard.ResolveInside(_repoRoot, "src", project);
            return RunMetadata(["src/Metadata/project_links.py", "src/" + project, guid, "--limit", size.ToString()], token);
        }
        bool search = action is "search" or "classes" or "mechanics";
        if (action == "refs")
            RejectUnknownProperties(args, "game", "action", "guid", "direction", "depth", "candidates", "limit", "cursor", "revision");
        else
            RejectUnknownProperties(args, "game", "action", search ? "query" : "guid", "limit", "cursor", "revision");
        string game = GetRequiredString(args, "game");
        string term = GetRequiredString(args, search ? "query" : "guid");
        string direction = GetOptionalString(args, "direction") ?? "out";
        string? revision = GetOptionalString(args, "revision");
        string? cursor = GetOptionalString(args, "cursor");
        int limit = GetOptionalInt(args, "limit", 10, 1, 20);
        int depth = GetOptionalInt(args, "depth", 1, 1, 5);
        if (game is not ("KM" or "WOTR") || action is not ("search" or "get" or "refs" or "classes" or "mechanics") ||
            direction is not ("in" or "out") || term.Length > 256 || string.IsNullOrWhiteSpace(term) ||
            term.Any(char.IsControl) || (!search && !Guid.TryParseExact(term, "N", out _)) ||
            (!search && term.Length != 32) ||
            (revision != null && !Regex.IsMatch(revision, @"\A[0-9a-f]{64}\z")) ||
            (cursor != null && !Regex.IsMatch(cursor, @"\A[0-9a-f]{64}:[1-9][0-9]{0,8}\z")))
            throw new ToolkitErrorException("invalid_arguments", "Invalid blueprint parameters.");

        List<string> command = ["src/Metadata/blueprints.py", game, action, "--limit", limit.ToString()];
        if (revision != null) command.AddRange(["--revision", revision]);
        if (cursor != null) command.AddRange(["--cursor", cursor]);
        if (action == "refs")
        {
            command.AddRange(["--direction", direction, "--depth", depth.ToString()]);
            if (GetOptionalBool(args, "candidates", false)) command.Add("--candidates");
        }
        command.AddRange(["--", term]);
        return RunMetadata(command, token);
    }

    private object Story(JsonElement args, CancellationToken token)
    {
        string game = GetRequiredString(args, "game");
        string action = GetRequiredString(args, "action");
        if (game is not ("KM" or "WOTR") ||
            action is not ("catalog" or "search" or "dialog" or "quest" or "impact" or "reactivity" or "hooks" or "check_conflicts"))
            throw new ToolkitErrorException("invalid_arguments", "Invalid Story Atlas game or action.");

        string? revision = GetOptionalString(args, "revision");
        string? cursor = GetOptionalString(args, "cursor");
        string? saveId = GetOptionalString(args, "saveId");
        if (saveId is not null)
        {
            if (saveId.Contains("..") || saveId.Contains('/') || saveId.Contains('\\') || saveId.Contains(':'))
                throw new ToolkitErrorException("path_violation", "Unsafe saveId path.");
            if (!Regex.IsMatch(saveId, @"\A[A-Fa-f0-9]{64}\z"))
                throw new ToolkitErrorException("invalid_arguments", "saveId must be a 64-char hex SHA-256.");
            string savesDir = game == "WOTR"
                ? PathGuard.ResolveInside(_repoRoot, "artifacts", "saves")
                : PathGuard.ResolveInside(_repoRoot, "artifacts", "kingmaker", "saves");
            PathGuard.ResolveInside(savesDir, $"{saveId}.zks");
        }
        if ((revision != null && !Regex.IsMatch(revision, @"\A[0-9a-f]{64}\z")) ||
            (cursor != null && !Regex.IsMatch(cursor, @"\A[0-9a-f]{24}:[1-9][0-9]{0,8}\z")))
            throw new ToolkitErrorException("invalid_arguments", "Invalid revision or cursor format.");

        static void CheckClean(string? v, int maxLen)
        {
            if (v is null) return;
            if (string.IsNullOrWhiteSpace(v) || v.Length > maxLen || v.Any(char.IsControl))
                throw new ToolkitErrorException("invalid_arguments", "Invalid Story Atlas string argument.");
        }

        List<string> command = ["src/Metadata/story_atlas.py", game, action];
        if (action == "catalog")
        {
            RejectUnknownProperties(args, "game", "action", "act", "kind", "category", "query", "limit", "cursor", "revision");
            string? act = GetOptionalString(args, "act");
            string? kind = GetOptionalString(args, "kind");
            string? category = GetOptionalString(args, "category");
            string? q = GetOptionalString(args, "query");
            int limit = GetOptionalInt(args, "limit", 30, 1, 100);
            CheckClean(act, 24); CheckClean(kind, 64); CheckClean(category, 24); CheckClean(q, 256);
            if (kind is not null && kind is not ("dialog" or "book" or "quest" or "etude" or "flag" or "all"))
                throw new ToolkitErrorException("invalid_arguments", "Invalid catalog kind.");
            command.AddRange(["--limit", limit.ToString()]);
            if (act != null) command.AddRange(["--act", act]);
            if (kind != null) command.AddRange(["--kind", kind]);
            if (category != null) command.AddRange(["--reactivity", category]);
            if (q != null) command.AddRange(["--query", q]);
        }
        else if (action == "search")
        {
            RejectUnknownProperties(args, "game", "action", "query", "kind", "act", "lang", "limit", "cursor", "revision");
            string q = GetRequiredString(args, "query");
            string? kind = GetOptionalString(args, "kind");
            string? act = GetOptionalString(args, "act");
            string? lang = GetOptionalString(args, "lang");
            int limit = GetOptionalInt(args, "limit", 20, 1, 100);
            CheckClean(q, 256); CheckClean(kind, 64); CheckClean(act, 24);
            if (lang is not null && lang is not ("ru" or "en" or "both"))
                throw new ToolkitErrorException("invalid_arguments", "Invalid lang.");
            command.AddRange(["--limit", limit.ToString()]);
            if (kind != null) command.AddRange(["--kind", kind]);
            if (act != null) command.AddRange(["--act", act]);
            if (lang != null) command.AddRange(["--lang", lang]);
            if (revision != null) command.AddRange(["--revision", revision]);
            if (cursor != null) command.AddRange(["--cursor", cursor]);
            command.AddRange(["--", q]);
            return RunMetadata(command, token);
        }
        else if (action == "dialog")
        {
            RejectUnknownProperties(args, "game", "action", "guid", "rootNode", "depth", "detail", "lang", "saveId", "limit", "cursor", "revision");
            string target = GetRequiredString(args, "guid");
            string? rootNode = GetOptionalString(args, "rootNode");
            int depth = GetOptionalInt(args, "depth", 8, 1, 25);
            string detail = GetOptionalString(args, "detail") ?? "standard";
            string lang = GetOptionalString(args, "lang") ?? "both";
            int limit = GetOptionalInt(args, "limit", 40, 1, 100);
            CheckClean(target, 128); CheckClean(rootNode, 128);
            if (detail is not ("skeleton" or "standard" or "full") || lang is not ("ru" or "en" or "both"))
                throw new ToolkitErrorException("invalid_arguments", "Invalid dialog detail or lang.");
            command.AddRange(["--depth", depth.ToString(), "--detail", detail, "--lang", lang, "--limit", limit.ToString()]);
            if (rootNode != null) command.AddRange(["--root-node", rootNode]);
            if (saveId != null) command.AddRange(["--save-id", saveId]);
            if (revision != null) command.AddRange(["--revision", revision]);
            if (cursor != null) command.AddRange(["--cursor", cursor]);
            command.AddRange(["--", target]);
            return RunMetadata(command, token);
        }
        else if (action == "quest")
        {
            RejectUnknownProperties(args, "game", "action", "guid", "detail", "lang", "saveId", "limit", "cursor", "revision");
            string target = GetRequiredString(args, "guid");
            string detail = GetOptionalString(args, "detail") ?? "standard";
            string lang = GetOptionalString(args, "lang") ?? "both";
            int limit = GetOptionalInt(args, "limit", 30, 1, 100);
            CheckClean(target, 128);
            if (detail is not ("skeleton" or "standard" or "full") || lang is not ("ru" or "en" or "both"))
                throw new ToolkitErrorException("invalid_arguments", "Invalid quest detail or lang.");
            command.AddRange(["--detail", detail, "--lang", lang, "--limit", limit.ToString()]);
            if (saveId != null) command.AddRange(["--save-id", saveId]);
            if (revision != null) command.AddRange(["--revision", revision]);
            if (cursor != null) command.AddRange(["--cursor", cursor]);
            command.AddRange(["--", target]);
            return RunMetadata(command, token);
        }
        else if (action == "check_conflicts")
        {
            RejectUnknownProperties(args, "game", "action", "guids", "saveId");
            if (!args.TryGetProperty("guids", out var guidsEl) || guidsEl.ValueKind != JsonValueKind.Array)
                throw new ToolkitErrorException("invalid_arguments", "check_conflicts requires guids array (1..32).");
            var terms = new List<string>();
            foreach (var item in guidsEl.EnumerateArray())
            {
                if (item.ValueKind != JsonValueKind.String)
                    throw new ToolkitErrorException("invalid_arguments", "Each item in guids must be a string.");
                string s = item.GetString()!;
                CheckClean(s, 128);
                terms.Add(s);
            }
            if (terms.Count is < 1 or > 32)
                throw new ToolkitErrorException("invalid_arguments", "guids must have 1 to 32 items.");
            List<string> ccCmd = ["src/Metadata/story_atlas.py", game, "check-conflicts"];
            if (saveId != null) ccCmd.AddRange(["--save-id", saveId]);
            ccCmd.Add("--");
            ccCmd.AddRange(terms);
            return RunMetadata(ccCmd, token);
        }
        else if (action == "impact")
        {
            RejectUnknownProperties(args, "game", "action", "guid", "includeChildren", "limit", "cursor", "revision");
            string target = GetRequiredString(args, "guid");
            bool includeChildren = GetOptionalBool(args, "includeChildren", true);
            int limit = GetOptionalInt(args, "limit", 30, 1, 100);
            CheckClean(target, 128);
            command.AddRange(["--limit", limit.ToString()]);
            if (!includeChildren) command.Add("--no-children");
            if (revision != null) command.AddRange(["--revision", revision]);
            if (cursor != null) command.AddRange(["--cursor", cursor]);
            command.AddRange(["--", target]);
            return RunMetadata(command, token);
        }
        else if (action == "reactivity")
        {
            RejectUnknownProperties(args, "game", "action", "category", "subtype", "act", "dialog", "limit", "cursor", "revision");
            string? category = GetOptionalString(args, "category");
            string? subtype = GetOptionalString(args, "subtype");
            string? act = GetOptionalString(args, "act");
            string? dialog = GetOptionalString(args, "dialog");
            int limit = GetOptionalInt(args, "limit", 30, 1, 100);
            CheckClean(category, 24); CheckClean(subtype, 64); CheckClean(act, 24); CheckClean(dialog, 128);
            command.AddRange(["--limit", limit.ToString()]);
            if (category != null) command.AddRange(["--category", category]);
            if (subtype != null) command.AddRange(["--subtype", subtype]);
            if (act != null) command.AddRange(["--act", act]);
            if (dialog != null) command.AddRange(["--dialog", dialog]);
        }
        else if (action == "hooks")
        {
            RejectUnknownProperties(args, "game", "action", "dialog", "node", "kind", "risk", "act", "limit", "cursor", "revision");
            string? dialog = GetOptionalString(args, "dialog");
            string? node = GetOptionalString(args, "node");
            string? kind = GetOptionalString(args, "kind");
            string? risk = GetOptionalString(args, "risk");
            string? act = GetOptionalString(args, "act");
            int limit = GetOptionalInt(args, "limit", 30, 1, 100);
            CheckClean(dialog, 128); CheckClean(node, 128); CheckClean(kind, 64); CheckClean(act, 24);
            if (risk is not null && risk is not ("low" or "medium" or "high"))
                throw new ToolkitErrorException("invalid_arguments", "Invalid risk level.");
            command.AddRange(["--limit", limit.ToString()]);
            if (dialog != null) command.AddRange(["--dialog", dialog]);
            if (node != null) command.AddRange(["--node", node]);
            if (kind != null) command.AddRange(["--kind", kind]);
            if (risk != null) command.AddRange(["--risk", risk]);
            if (act != null) command.AddRange(["--act", act]);
        }

        if (revision != null) command.AddRange(["--revision", revision]);
        if (cursor != null) command.AddRange(["--cursor", cursor]);
        return RunMetadata(command, token);
    }

    private object RunMetadata(List<string> command, CancellationToken token)
    {
        bool project = command[0] == "src/Metadata/project_links.py";
        bool story = command[0] == "src/Metadata/story_atlas.py";
        bool blueprints = project || command[0] == "src/Metadata/blueprints.py";
        var python = Path.Combine(_repoRoot, "runtime", "python.exe");
        bool portable = File.Exists(python) && File.Exists(Path.Combine(_repoRoot, command[0] + "c"));
        var start = new ProcessStartInfo(portable ? python : "py.exe")
        {
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true,
            RedirectStandardInput = true, RedirectStandardError = true, WorkingDirectory = _repoRoot
        };
        if (!portable) start.ArgumentList.Add("-3.13");
        foreach (string arg in new[] { "-E", "-s", "-B", "-X", "utf8", portable ? command[0] + "c" : command[0] }.Concat(command.Skip(1)))
            start.ArgumentList.Add(arg);
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(token);
        deadline.CancelAfter(TimeSpan.FromSeconds(10));
        try
        {
            deadline.Token.ThrowIfCancellationRequested();
            using var worker = Process.Start(start)!;
            worker.StandardInput.Close();
            using var stop = deadline.Token.Register(() => {
                try { worker.Kill(entireProcessTree: true); }
                catch (InvalidOperationException) { }
            });
            var output = worker.StandardOutput.ReadToEndAsync();
            var errors = worker.StandardError.ReadToEndAsync();
            worker.WaitForExit();
            Task.WaitAll(output, errors);
            deadline.Token.ThrowIfCancellationRequested();
            if (project && worker.ExitCode != 0)
                throw new ToolkitErrorException("project_unavailable", "Check the source directory, Info.json and registry.");
            if (story && worker.ExitCode != 0)
                throw worker.ExitCode switch
                {
                    2 => new ToolkitErrorException("not_found", "Story target or save not found."),
                    4 => new ToolkitErrorException("stale_revision", "Refresh the Story Atlas revision."),
                    5 => new ToolkitErrorException("invalid_cursor", "Restart pagination for this Story Atlas query."),
                    6 => new ToolkitErrorException("path_violation", "Unsafe or outside-artifacts save path."),
                    7 => new ToolkitErrorException("invalid_save", string.IsNullOrWhiteSpace(errors.Result) ? "Invalid or incompatible .zks save." : errors.Result.Trim()),
                    1 => new ToolkitErrorException("invalid_arguments", string.IsNullOrWhiteSpace(errors.Result) ? "Invalid Story Atlas arguments." : errors.Result.Trim()),
                    _ => new ToolkitErrorException("index_unavailable", "Check Python 3.13 and the Story Atlas snapshot.")
                };
            if (blueprints && worker.ExitCode != 0)
                throw worker.ExitCode switch
                {
                    4 => new ToolkitErrorException("stale_revision", "Refresh the blueprint revision."),
                    5 => new ToolkitErrorException("invalid_cursor", "Restart pagination for this query."),
                    _ => new ToolkitErrorException("index_unavailable", "Check Python 3.13 and the blueprint snapshot.")
                };
            if (story && output.Result.Length > 65536)
                throw new ToolkitErrorException("result_too_large", "Response exceeded 64 KB. Reduce limit, depth, or use detail='skeleton'.");
            if (blueprints && output.Result.Length > 65536)
                throw new ToolkitErrorException("result_too_large", "Request a smaller page.");
            if (worker.ExitCode == 0)
                return JsonSerializer.Deserialize<JsonElement>(output.Result);
        }
        catch (OperationCanceledException)
        {
            throw new ToolkitErrorException(token.IsCancellationRequested ? "cancelled" : "timeout", "Search interrupted.");
        }
        catch (Exception ex) when (ex is System.ComponentModel.Win32Exception or IOException or JsonException) { }
        if (story)
            throw new ToolkitErrorException("index_unavailable", "Check Python 3.13 and the Story Atlas snapshot.");
        if (blueprints)
            throw new ToolkitErrorException("index_unavailable", "Check Python 3.13 and the blueprint snapshot.");
        throw new ToolkitErrorException("search_unavailable", "Check Python 3.13 and the discovery index.");
    }

    private object HandleStatus(JsonElement args)
    {
        RejectUnknownProperties(args, "runId");
        string? runId = GetOptionalString(args, "runId");
        if (runId is not null)
            runId = PathGuard.ValidateRunId(runId);

        var snapshot = _store.ReadSnapshot();
        var active = snapshot.runs.LastOrDefault(r => r.status == "running");
        bool gameRunning = GameRunning();
        object? bridgeInfo = ReadBridgeSession(out bool bridgeActive);

        object? targetRun = null;
        if (runId is not null)
        {
            var rec = snapshot.runs.LastOrDefault(r => r.runId == runId);
            targetRun = rec is not null ? BuildRunView(rec) : ReadExternalScenarioStatus(runId, out _);
            if (targetRun is null)
                throw new ToolkitErrorException("not_found", $"Run not found: {runId}");
        }

        return new
        {
            gameRunning,
            bridgeActive,
            bridgeSession = bridgeInfo,
            activeRun = active is not null ? BuildRunView(active) : null,
            run = targetRun
        };
    }

    private object HandleList(JsonElement args)
    {
        RejectUnknownProperties(args, "limit", "offset", "game");
        var game = GetOptionalString(args, "game") ?? "WotR";
        if (game is not ("WotR" or "Kingmaker"))
            throw new ToolkitErrorException("invalid_arguments", "Expected WotR or Kingmaker.");
        bool km = game == "Kingmaker";
        var savesDir = SavesDir(km);
        int limit = GetOptionalInt(args, "limit", 20, 1, 100);
        int offset = GetOptionalInt(args, "offset", 0, 0, int.MaxValue);

        var scenarios = new[]
        {
            new
            {
                id = "modcheck",
                script = "checks/RunToken.ps1",
                description = "WotR PathfinderToken v1: static checks, isolated control, grant, reload and log diagnostics."
            },
            new
            {
                id = "modcheck-story",
                script = "checks/RunToken.ps1",
                description = "Token checks followed by the separate Arueshalae Story scenario on a compatible copy."
            },
            new
            {
                id = "modcheck-companion",
                script = "checks/RunToken.ps1",
                description = "Token checks followed by the optional PathfinderTestCompanion meeting on a compatible copy."
            },
            new
            {
                id = "kingmaker",
                script = "checks/KingmakerCycle.ps1",
                description = "Read-only Kingmaker session. List saves with game=Kingmaker. Cancel to close."
            },
            new
            {
                id = "token",
                script = "checks/RunToken.ps1",
                description = "Build, deploy, inspect (ruRU/enGB), cold-reload, screenshot, and package PathfinderToken."
            }
        };

        var allSaves = new List<string>();
        if (Directory.Exists(savesDir))
        {
            var files = Directory.GetFiles(savesDir, "*.zks", SearchOption.TopDirectoryOnly)
                .OrderBy(Path.GetFileName, StringComparer.OrdinalIgnoreCase);

            foreach (string file in files)
            {
                string stem = Path.GetFileNameWithoutExtension(file);
                if (stem.Length != 64 || !stem.All(c => (c >= '0' && c <= '9') || (c >= 'A' && c <= 'F')))
                    continue;
                if ((File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0)
                    continue;

                allSaves.Add(file);
            }
        }

        int total = allSaves.Count;
        var page = allSaves.Skip(offset).Take(limit).Select(file =>
        {
            string id = Path.GetFileNameWithoutExtension(file);
            return ReadSaveHeaderSummary(file, id, kingmaker: km) ?? new { id, file = Path.GetFileName(file), status = "invalid" };
        }).ToList();
        bool hasMore = offset + page.Count < total;

        return new
        {
            game, scenarios,
            recipes = new RecipeCatalog(_repoRoot).List().Values.Select(RecipeCatalog.Describe),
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

        string scenario = GetRequiredString(args, "scenario");
        if (!KnownScenarios.Contains(scenario))
            throw new ToolkitErrorException("unknown_scenario", $"Unknown scenario: {scenario}. Allowed: token, modcheck, modcheck-story, modcheck-companion, recipe, kingmaker.");

        string saveId = PathGuard.ValidateSaveId(GetRequiredString(args, "saveId"));
        JsonElement request = default;
        string? recipeHash = null;
        bool km = scenario == "kingmaker";
        if (km)
        {
            RejectUnknownProperties(args, "scenario", "saveId", "requestKey", "owner");
        }
        else if (scenario == "recipe")
        {
            RejectUnknownProperties(args, "scenario", "saveId", "maxAttempts", "requestKey", "owner",
                "version", "revision", "recipeId", "values", "timeoutSeconds", "preview");
            var parameters = new SortedDictionary<string,JsonElement>(StringComparer.Ordinal);
            if (!args.TryGetProperty("values", out var values) || values.ValueKind != JsonValueKind.Object)
                throw new ToolkitErrorException("invalid_type", "Expected values object.");
            foreach (var value in values.EnumerateObject())
                if (!parameters.TryAdd(value.Name, value.Value))
                    throw new ToolkitErrorException("duplicate_field", value.Name);
            request = JsonSerializer.SerializeToElement(new {
                recipeId = GetRequiredString(args, "recipeId"),
                version = GetOptionalInt(args, "version", -1, 1, 2),
                revision = GetRequiredString(args, "revision"), saveId,
                timeoutSeconds = GetOptionalInt(args, "timeoutSeconds", -1, 1, RecipeCatalog.MaxTimeoutV2),
                values = parameters
            });
            recipeHash = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(request)));
        }
        else RejectUnknownProperties(args, "scenario", "saveId", "maxAttempts", "negative", "requestKey", "owner");
        int maxAttempts = GetOptionalInt(args, "maxAttempts", 1, 1, 2);
        bool negative = GetOptionalBool(args, "negative", false);
        string? requestKey = km ? GetRequiredString(args, "requestKey") : GetOptionalString(args, "requestKey");
        if (requestKey is not null)
            requestKey = PathGuard.ValidateIdentifier(requestKey, "requestKey");
        string owner = GetOptionalString(args, "owner") ?? "default";
        owner = PathGuard.ValidateIdentifier(owner, "owner");
        if (GetOptionalBool(args, "preview", false))
        {
            var preview = new RecipeCatalog(_repoRoot).Preview(request);
            if (preview.recipe.mode == "combat" && maxAttempts != 1)
                throw new ToolkitErrorException("combat_no_retry", "Combat trials require maxAttempts=1.");
            return new { plan = preview, fingerprint = preview.Fingerprint() };
        }

        string? launchMarker = null;
        var result = _store.WithLock<object>(doc =>
        {
            if (requestKey is not null)
            {
                var existing = doc.runs.LastOrDefault(r => string.Equals(r.requestKey, requestKey, StringComparison.Ordinal));
                if (existing is not null)
                {
                    if (existing.recipeHash != recipeHash || !existing.MatchesRequest(scenario, saveId, maxAttempts, negative, owner))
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

            var plan = scenario == "recipe" ? new RecipeCatalog(_repoRoot).Preview(request) : null;
            if (plan?.recipe.mode == "combat" && (maxAttempts != 1 || requestKey == null))
                throw new ToolkitErrorException("combat_no_retry", "Use one requestKey and maxAttempts=1 for a trial.");
            string savePath = PathGuard.ResolveInside(SavesDir(km), saveId + ".zks");
            if (!File.Exists(savePath))
                throw new ToolkitErrorException("not_found", $"Save copy not found in selected library: {saveId}");

            var active = doc.runs.LastOrDefault(r => r.status == "running");
            if (active is not null)
            {
                throw new ToolkitErrorException(
                    "busy",
                    $"Another toolkit run is already active: {active.runId}",
                    new { activeRunId = active.runId, status = active.status });
            }

            if (File.Exists(_bridgeRunJson) || File.Exists(KmBridge))
            {
                throw new ToolkitErrorException(
                    "busy",
                    "Bridge session is already active or awaiting restore.");
            }

            if (GameRunning())
            {
                throw new ToolkitErrorException(
                    "busy",
                    "A Pathfinder game is already running. Close the game before starting an automated run.");
            }

            if (plan is null && ReadSaveHeaderSummary(savePath, saveId, kingmaker: km) is null)
                throw new ToolkitErrorException("invalid_save", "Invalid manual save or SHA256 mismatch. Import a fresh test copy.");

            string scriptPath = PathGuard.ResolveInside(_repoRoot, "checks", km ? "KingmakerCycle.ps1" : plan is null ? "RunToken.ps1" : "RunRecipe.ps1");
            if (!File.Exists(scriptPath))
                throw new ToolkitErrorException("not_found", "Scenario runner script is missing.");

            string runId = Guid.NewGuid().ToString("N");
            string scenarioDir = PathGuard.ResolveInside(_scenariosDir, runId);
            Directory.CreateDirectory(scenarioDir);
            string logPath = PathGuard.ResolveInside(scenarioDir, "runner.log");

            launchMarker = PathGuard.ResolveInside(scenarioDir, "registered");
            if (plan is not null)
                File.WriteAllText(PathGuard.ResolveInside(scenarioDir, "request.json"), request.GetRawText());
            var (pid, startTicks) = StartRunnerProcess(scriptPath, saveId, maxAttempts, negative, runId, logPath, launchMarker, plan?.Fingerprint(), scenario);

            string now = DateTime.UtcNow.ToString("O");
            var record = new RunRecord
            {
                runId = runId,
                scenario = scenario,
                recipeHash = recipeHash,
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
        // Only release the detached process once its PID and requestKey are durable.
        if (launchMarker is not null) File.WriteAllText(launchMarker, "");
        return result;
    }

    private object HandleWait(JsonElement args)
    {
        RejectUnknownProperties(args, "runId", "timeoutSeconds");
        string runId = PathGuard.ValidateRunId(GetRequiredString(args, "runId"));
        int timeoutSeconds = GetOptionalInt(args, "timeoutSeconds", 5, 1, 30);

        var elapsed = Stopwatch.StartNew();
        var timeout = TimeSpan.FromSeconds(timeoutSeconds);
        while (true)
        {
            var snapshot = _store.ReadSnapshot();
            var rec = snapshot.runs.LastOrDefault(r => r.runId == runId);
            if (rec is not null)
            {
                if (rec.status != "running" || elapsed.Elapsed >= timeout)
                    return BuildWaitView(rec, timedOut: rec.status == "running");
            }
            else
            {
                var external = ReadExternalScenarioStatus(runId, out string status);
                if (external is null)
                    throw new ToolkitErrorException("not_found", $"Run not found: {runId}");
                if (status != "running" || elapsed.Elapsed >= timeout)
                    return new { runId, status, timedOut = status == "running", external = true, run = external };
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
        string indexPath = PathGuard.ResolveInside(scenarioDir, "index.json");
        if (!File.Exists(indexPath))
        {
            if (rec is null || requestedAttempt is not null)
                throw new ToolkitErrorException("not_found", $"Report not found for runId: {runId}");

            return new
            {
                runId = rec.runId,
                status = rec.status,
                source = rec.saveId,
                expected = rec.recipeHash is null && rec.scenario != "kingmaker" ? (int?)(rec.negative ? 2 : 1) : null,
                limit = rec.maxAttempts,
                attemptCount = 0,
                error = rec.error,
                cancelRequested = rec.cancelRequestedUtc is not null,
                directory = rec.directory
            };
        }

        using var indexDoc = RunStore.ReadIndex(indexPath);
        var root = indexDoc.RootElement;
        string status = GetJsonString(root, "status") ?? rec?.status ?? "unknown";
        if (rec is not null && status == "running" && rec.status != "running")
            status = rec.status;

        string? source = GetJsonString(root, "source") ?? rec?.saveId;
        int? expected = rec?.scenario == "kingmaker" || root.TryGetProperty("fingerprint", out _) ? null : GetJsonInt(root, "expected") ?? (rec?.negative == true ? 2 : 1);
        int limit = GetJsonInt(root, "limit") ?? rec?.maxAttempts ?? 1;

        int attemptCount = 0;
        if (root.TryGetProperty("attempts", out var attemptsEl))
        {
            attemptCount = attemptsEl.ValueKind == JsonValueKind.Array ? attemptsEl.GetArrayLength() :
                attemptsEl.ValueKind == JsonValueKind.Object ? 1 : 0;
        }

        if (requestedAttempt > attemptCount)
            throw new ToolkitErrorException("not_found", "Attempt has not started.");
        string runStatus = status;
        int attemptNum = requestedAttempt ?? Math.Max(1, attemptCount);
        string attemptDir = PathGuard.ResolveInside(scenarioDir, $"attempt-{attemptNum}");
        string reportJsonPath = Path.Combine(attemptDir, "report.json");

        JsonNode? build = null;
        JsonNode? negativeNode = null;
        JsonNode? checksNode = null;
        JsonNode? combat = null;
        string? resultSave = null;
        string? packageHash = null;
        JsonNode? validation = null;
        string? error = requestedAttempt is null ? rec?.error : null;
        int? actual = null;
        int? seconds = null;
        bool? cleanup = null;
        List<string> newExceptions = [];
        int newExceptionsCount = 0;
        var files = new Dictionary<string, string>();

        // The index is one atomic snapshot. A report file may predate final cleanup or a retry.
        if (attemptCount > 0)
        {
            var rep = attemptsEl.ValueKind == JsonValueKind.Array ? attemptsEl[attemptNum - 1] : attemptsEl;
            if (requestedAttempt is not null && GetJsonString(rep, "status") is string attemptStatus &&
                attemptStatus != "running")
                status = attemptStatus;
            if (requestedAttempt is not null || status != "running" && error is null)
                error = GetJsonString(rep, "error") ?? error;
            actual = GetJsonInt(rep, "actual");
            seconds = GetJsonInt(rep, "seconds");
            cleanup = GetJsonBool(rep, "cleanup");
            resultSave = GetJsonString(rep, "resultSave");
            packageHash = GetJsonString(rep, "packageHash");

            if (rep.TryGetProperty("validation", out var validationData))
                validation = JsonNode.Parse(validationData.GetRawText());
            if (rep.TryGetProperty("build", out var b))
                build = JsonNode.Parse(b.GetRawText());
            if (rep.TryGetProperty("negative", out var neg))
                negativeNode = JsonNode.Parse(neg.GetRawText());
            if (rep.TryGetProperty("checks", out var chk))
                checksNode = JsonNode.Parse(chk.GetRawText());
            if (rep.TryGetProperty("combat", out var trial))
            {
                combat = JsonNode.Parse(trial.GetRawText());
                AddFileIfExists(files, "combat", Path.Combine(attemptDir, "combat.json"));
                AddFileIfExists(files, "verdict", Path.Combine(attemptDir, "verdict.json"));
                AddFileIfExists(files, "action", Path.Combine(attemptDir, "action.json"));
                AddFileIfExists(files, "orders", Path.Combine(attemptDir, "orders.jsonl"));
            }
            if (rep.TryGetProperty("newExceptions", out var exEl) && exEl.ValueKind == JsonValueKind.Array)
            {
                newExceptionsCount = exEl.GetArrayLength();
                foreach (var item in exEl.EnumerateArray().Take(20))
                {
                    if (item.ValueKind == JsonValueKind.String)
                        newExceptions.Add(item.GetString()!);
                }
            }

            AddFileIfExists(files, "plan", PathGuard.ResolveInside(scenarioDir, "plan.json"));
            AddFileIfExists(files, "reportJson", reportJsonPath);
            AddFileIfExists(files, "reportMd", Path.Combine(attemptDir, "report.md"));
            AddFileIfExists(files, "staticJson", Path.Combine(attemptDir, "static.json"));
            AddFileIfExists(files, "screenshot", Path.Combine(attemptDir, "inventory.png"));
            AddFileIfExists(files, "packageZip", Path.Combine(attemptDir, "PathfinderToken.zip"));
            string shotsDir = Path.Combine(attemptDir, "screenshots");
            if (Directory.Exists(shotsDir))
            {
                foreach (string shot in Directory.EnumerateFiles(shotsDir, "*.png").Order(StringComparer.Ordinal).Take(16))
                {
                    string key = "screenshot_" + Path.GetFileNameWithoutExtension(shot);
                    AddFileIfExists(files, key, shot);
                }
            }
            if (Directory.Exists(attemptDir))
            {
                foreach (string logFile in Directory.EnumerateFiles(attemptDir, "*.logs.json").Order(StringComparer.Ordinal).Take(8))
                {
                    string key = "logs_" + Path.GetFileNameWithoutExtension(logFile).Replace(".logs", "");
                    AddFileIfExists(files, key, logFile);
                }
            }
            foreach (string phase in new[] { "control", "grant", "reload", "recipe" })
            {
                string? relJournal = GetJsonString(rep, phase + "Journal");
                if (!string.IsNullOrWhiteSpace(relJournal))
                {
                    string resolved = Path.GetFullPath(Path.Combine(attemptDir, relJournal));
                    if (resolved.StartsWith(_artifactsDir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) &&
                        Directory.Exists(resolved))
                    {
                        files[phase + "Journal"] = PathGuard.ToRelativeUnixPath(_repoRoot, PathGuard.AssertLocalPath(resolved));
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
            runStatus,
            attemptNumber = attemptNum,
            error,
            seconds,
            cleanup,
            build,
            validation,
            resultSave,
            packageHash,
            negative = negativeNode,
            checks = checksNode,
            combat,
            newExceptionsCount,
            newExceptions,
            files,
            directory = PathGuard.ToRelativeUnixPath(_repoRoot, scenarioDir)
        };
    }

    private (int Pid, long StartTicks) StartRunnerProcess(string scriptPath, string saveId, int maxAttempts, bool negative, string runId, string logPath, string launchMarker, string? fingerprint, string scenario)
    {
        static string PsQuote(string s) => "'" + s.Replace("'", "''") + "'";
        var sb = new StringBuilder();
        sb.Append("$timer=[Diagnostics.Stopwatch]::StartNew(); while (![IO.File]::Exists(")
          .Append(PsQuote(launchMarker))
          .Append(")) { if ($timer.Elapsed.TotalSeconds -gt 10) { exit 1 }; Start-Sleep -Milliseconds 100 }; ");
        sb.Append("& ").Append(PsQuote(scriptPath))
          .Append(" -SaveId ").Append(PsQuote(saveId))
          .Append(" -ScenarioId ").Append(PsQuote(runId));
        if (scenario == "kingmaker") sb.Append(" -ReadOnly");
        else sb.Append(" -MaxAttempts ").Append(maxAttempts);
        sb.Append(scenario switch
        {
            "modcheck" => " -ModCheck",
            "modcheck-story" => " -ModCheck -Extra Story",
            "modcheck-companion" => " -ModCheck -Extra Companion",
            _ => ""
        });
        if (fingerprint is not null)
        {
            sb.Append(" -Fingerprint ").Append(PsQuote(fingerprint));
            string selfDll = typeof(ToolkitEngine).Assembly.Location;
            if (!string.IsNullOrWhiteSpace(selfDll) && File.Exists(selfDll))
                sb.Append(" -McpDll ").Append(PsQuote(selfDll));
        }
        if (negative)
            sb.Append(" -Negative");
        sb.Append(" *> ").Append(PsQuote(logPath));

        string encoded = Convert.ToBase64String(Encoding.Unicode.GetBytes(sb.ToString()));
        string arguments = $"-NoProfile -ExecutionPolicy Bypass -EncodedCommand {encoded}";
        return DetachedProcess.Start(_pwshPath, arguments, _repoRoot);
    }

    private (int count, string? phase, JsonElement? session) ReadProgress(RunRecord rec)
    {
        if (rec.scenario != "kingmaker")
        {
            var (count, phase) = InspectProgressOnDisk(rec.runId);
            return (count, phase, null);
        }
        string path = PathGuard.ResolveInside(_scenariosDir, rec.runId, "index.json");
        if (!File.Exists(path)) return (0, null, null);
        using var doc = RunStore.ReadIndex(path);
        var session = doc.RootElement.GetProperty("session");
        return (1, GetJsonString(session, "phase"), session.Clone());
    }

    private object BuildRunView(RunRecord rec)
    {
        var (attemptCount, currentPhase, session) = ReadProgress(rec);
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
            session,
            error = rec.error,
            directory = rec.directory
        };
    }

    private object BuildWaitView(RunRecord rec, bool timedOut)
    {
        var (attemptCount, currentPhase, session) = ReadProgress(rec);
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
            session,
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
        string latest = PathGuard.ResolveInside(dir, $"attempt-{maxAttempt}");
        string? phase = null;
        if (File.Exists(Path.Combine(latest, "recipe.key"))) phase = "recipe";
        else if (File.Exists(Path.Combine(latest, "reload.key"))) phase = "reload";
        else if (File.Exists(Path.Combine(latest, "grant.key"))) phase = "grant";
        else if (File.Exists(Path.Combine(latest, "control.key"))) phase = "control";
        else if (File.Exists(Path.Combine(latest, "build.log"))) phase = "build";
        return (maxAttempt, phase);
    }

    private object? ReadExternalScenarioStatus(string runId, out string status)
    {
        status = "unknown";
        string dir = PathGuard.ResolveInside(_scenariosDir, runId);
        string indexPath = PathGuard.ResolveInside(dir, "index.json");
        if (!File.Exists(indexPath)) return null;
        using var doc = RunStore.ReadIndex(indexPath);
        var root = doc.RootElement;
        var (attemptCount, currentPhase) = InspectProgressOnDisk(runId);
        status = GetJsonString(root, "status") ?? "unknown";
        return new
        {
            runId,
            status,
            saveId = GetJsonString(root, "source"),
            expected = GetJsonInt(root, "expected"),
            limit = GetJsonInt(root, "limit"),
            attemptCount,
            currentPhase,
            external = true,
            directory = PathGuard.ToRelativeUnixPath(_repoRoot, dir)
        };
    }

    private object? ReadBridgeSession(out bool active)
    {
        active = false;
        var path = File.Exists(KmBridge) ? KmBridge : PathGuard.AssertLocalPath(_bridgeRunJson);
        if (!File.Exists(path)) return null;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllText(path));
            var r = doc.RootElement;
            var adapter = GetJsonString(r, "adapter");
            var key = GetJsonString(r, "key");
            int process = GetJsonInt(r, "process") ?? 0;
            string start = GetJsonString(r, "start") ?? "";
            bool km = path == KmBridge;
            if (!Guid.TryParseExact(key, "N", out _) || adapter != (km ? "Kingmaker" : "WotR"))
                return new { phase = "unknown_session" };
            active = process > 0 && start.Length > 0 &&
                SceneSnapshot.IsProcessMatching(process, start, km ? "Kingmaker" : "Wrath");
            string file = PathGuard.ResolveInside(Path.GetDirectoryName(path)!, key!, "last-step.json");
            JsonElement? step = null;
            if (File.Exists(file))
            {
                using var data = JsonDocument.Parse(File.ReadAllText(file));
                var x = data.RootElement;
                if (GetJsonString(x,"session") == key && GetJsonInt(x,"pid") == process && GetJsonString(x,"start") == start)
                    step = x.Clone();
            }
            return new
            {
                adapter, key, process, active, step,
                phase = !active ? (process > 0 ? "process_exit" : "starting") :
                    step.HasValue ? GetJsonString(step.Value,"phase") : "waiting_for_bridge",
                saveId = GetJsonString(r, "saveId"), ordinary = GetJsonBool(r, "ordinary")
            };
        }
        catch
        {
            return new { active, phase = "journal_unavailable" };
        }
    }

    internal static object? ReadSaveHeaderSummary(string path, string id, bool mainCampaignOnly = false, bool kingmaker = false)
    {
        try
        {
            using var file = File.OpenRead(path);
            if (Convert.ToHexString(SHA256.HashData(file)) != id) return null;
            file.Position = 0;
            using var zip = new ZipArchive(file, ZipArchiveMode.Read);
            var entry = zip.GetEntry("header.json");
            if (entry is null || entry.Length == 0 || entry.Length > 2_097_152 ||
                zip.GetEntry("player.json") is null || zip.GetEntry("party.json") is null)
                return null;
            using var reader = new StreamReader(entry.Open());
            using var doc = JsonDocument.Parse(reader.ReadToEnd());
            var h = doc.RootElement;
            if (h.ValueKind != JsonValueKind.Object || GetJsonString(h, "Type") != "Manual" ||
                GetJsonInt(h, "CompatibilityVersion") != (kingmaker ? 1 : 2) ||
                (kingmaker && GetJsonString(h, "CampaignDLC") != "None") || string.IsNullOrEmpty(GetJsonString(h, "GameId")) ||
                string.IsNullOrEmpty(GetJsonString(h, "Area"))) return null;
            if (mainCampaignOnly)
            {
                if (GetJsonString(h, "Campaign") != "fd2e11ebb8a14d6599450fc27f03486a")
                    throw new ToolkitErrorException("wrong_campaign", "Recipe v1 requires the WotR main campaign.");
                foreach (var member in new[] { "header.json", "player.json", "party.json" })
                    if (zip.Entries.Count(e => e.FullName == member) != 1 || zip.GetEntry(member)!.Length is <= 0 or > 134217728)
                        return null;
                using var player = zip.GetEntry("player.json")!.Open();
                using var data = JsonDocument.Parse(player, new JsonDocumentOptions { MaxDepth = 512 });
                var root = data.RootElement;
                if (root.ValueKind != JsonValueKind.Object || string.IsNullOrWhiteSpace(GetJsonString(root, "m_MainCharacter")) ||
                    !root.TryGetProperty("PartyCharacters", out var party) || party.ValueKind != JsonValueKind.Array || party.GetArrayLength() == 0 ||
                    !root.TryGetProperty("Money", out var money) || money.ValueKind != JsonValueKind.Number || !money.TryGetInt64(out _))
                    return null;
            }
            return new
            {
                id,
                file = Path.GetFileName(path),
                status = "indexed",
                name = GetJsonString(h, "Name"),
                type = GetJsonString(h, "Type"),
                area = GetJsonString(h, "Area"),
                campaign = GetJsonString(h, "Campaign"),
                gameSaveTime = GetJsonString(h, "GameSaveTime"),
                compatibilityVersion = GetJsonInt(h, "CompatibilityVersion")
            };
        }
        catch (Exception ex) when (ex is IOException or InvalidDataException or JsonException)
        {
            return null;
        }
    }

    private void AddFileIfExists(Dictionary<string, string> files, string key, string path)
    {
        if (File.Exists(path))
            files[key] = PathGuard.ToRelativeUnixPath(_repoRoot, PathGuard.AssertLocalPath(path));
    }

    private static JsonElement EnsureObjectOrEmpty(JsonElement? el)
    {
        if (el is null || el.Value.ValueKind == JsonValueKind.Undefined)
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
            if (!set.Remove(prop.Name) || prop.Value.ValueKind == JsonValueKind.Null)
                throw new ToolkitErrorException("invalid_arguments", "Unknown, duplicate or null argument.");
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
        if (!obj.TryGetProperty(name, out var v))
            return null;
        if (v.ValueKind != JsonValueKind.String)
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be a string.");
        return v.GetString();
    }

    private static int GetOptionalInt(JsonElement obj, string name, int defaultValue, int min, int max)
    {
        if (!obj.TryGetProperty(name, out var v))
            return defaultValue;
        if (v.ValueKind != JsonValueKind.Number || !v.TryGetInt32(out int val))
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be an integer.");
        if (val < min || val > max)
            throw new ToolkitErrorException("invalid_arguments", $"Argument '{name}' must be between {min} and {max}.");
        return val;
    }

    private static bool GetOptionalBool(JsonElement obj, string name, bool defaultValue)
    {
        if (!obj.TryGetProperty(name, out var v))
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
