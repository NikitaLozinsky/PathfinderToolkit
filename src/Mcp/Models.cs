using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace PathfinderToolkit.Mcp;

public sealed class RunRecord
{
    public string runId { get; set; } = "";
    public string scenario { get; set; } = "";
    public string? recipeHash { get; set; }
    public string saveId { get; set; } = "";
    public int maxAttempts { get; set; } = 1;
    public bool negative { get; set; }
    public string? requestKey { get; set; }
    public string owner { get; set; } = "default";
    public string status { get; set; } = "running";
    public int pid { get; set; }
    public long startTicks { get; set; }
    public string createdUtc { get; set; } = "";
    public string updatedUtc { get; set; } = "";
    public string? cancelRequestedUtc { get; set; }
    public string? error { get; set; }
    public string directory { get; set; } = "";

    public bool MatchesRequest(string scenarioName, string save, int attempts, bool isNegative, string reqOwner) =>
        string.Equals(scenario, scenarioName, StringComparison.Ordinal) &&
        string.Equals(saveId, save, StringComparison.Ordinal) &&
        maxAttempts == attempts &&
        negative == isNegative &&
        string.Equals(owner, reqOwner, StringComparison.Ordinal);
}

public sealed class RunStoreDocument
{
    public int schema { get; set; } = 1;
    public List<RunRecord> runs { get; set; } = [];
}

public sealed class RunStore
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        WriteIndented = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    private readonly string _repoRoot;
    private readonly string _storeDir;
    private readonly string _storePath;
    private readonly string _mutexName;

    public RunStore(string repoRoot)
    {
        _repoRoot = Path.TrimEndingDirectorySeparator(PathGuard.AssertLocalPath(repoRoot));
        string artifacts = PathGuard.ResolveInside(_repoRoot, "artifacts");
        Directory.CreateDirectory(artifacts);
        _storeDir = PathGuard.ResolveInside(artifacts, "mcp");
        Directory.CreateDirectory(_storeDir);
        _storePath = PathGuard.ResolveInside(_storeDir, "runs.json");
        _mutexName = @"Local\pfkit-mcp-" + PathGuard.ShortSha256(_repoRoot);
    }

    public T WithLock<T>(Func<RunStoreDocument, T> action, bool readOnly = false)
    {
        using var mutex = new Mutex(false, _mutexName);
        bool acquired = false;
        try
        {
            try
            {
                acquired = mutex.WaitOne(TimeSpan.FromSeconds(15));
            }
            catch (AbandonedMutexException)
            {
                acquired = true;
            }

            if (!acquired)
                throw new ToolkitErrorException("busy", "Timed out waiting for toolkit registry lock.");

            RunStoreDocument doc = LoadUnsafe();
            bool dirty = ReconcileAll(doc);
            T result = action(doc);
            if (dirty || !readOnly) SaveUnsafe(doc);
            return result;
        }
        finally
        {
            if (acquired)
            {
                try { mutex.ReleaseMutex(); } catch { /* ignore */ }
            }
        }
    }

    public RunStoreDocument ReadSnapshot()
    {
        return WithLock(doc => doc, readOnly: true);
    }

    public bool IsProcessAlive(int pid, long startTicks)
    {
        if (pid <= 0) return false;
        try
        {
            using var proc = Process.GetProcessById(pid);
            if (proc.HasExited) return false;
            if (startTicks > 0)
            {
                long actual = proc.StartTime.ToUniversalTime().Ticks;
                if (Math.Abs(actual - startTicks) > TimeSpan.FromSeconds(2).Ticks)
                    return false;
            }
            return true;
        }
        catch
        {
            return false;
        }
    }

    public bool Reconcile(RunRecord rec)
    {
        string scenarioDir = PathGuard.ResolveInside(_repoRoot, "artifacts", "scenario", rec.runId);
        string indexPath = PathGuard.ResolveInside(scenarioDir, "index.json");
        string cancelPath = PathGuard.ResolveInside(scenarioDir, "CANCEL");
        bool changed = false;

        if (File.Exists(cancelPath) && rec.cancelRequestedUtc is null)
        {
            rec.cancelRequestedUtc = DateTime.UtcNow.ToString("O");
            changed = true;
        }

        // Check liveness first so an exit during the read is picked up on the next poll.
        bool alive = IsProcessAlive(rec.pid, rec.startTicks);
        string? diskStatus = null;
        string? diskError = null;
        if (File.Exists(indexPath))
        {
            try
            {
                using var doc = ReadIndex(indexPath);
                if (doc.RootElement.TryGetProperty("status", out var st) && st.ValueKind == JsonValueKind.String)
                    diskStatus = st.GetString();
                if (doc.RootElement.TryGetProperty("attempts", out var attempts) &&
                    attempts.ValueKind == JsonValueKind.Array && attempts.GetArrayLength() > 0)
                {
                    var last = attempts[attempts.GetArrayLength() - 1];
                    if (last.TryGetProperty("error", out var err) && err.ValueKind == JsonValueKind.String)
                        diskError = err.GetString();
                }
            }
            catch
            {
                // Partial write in progress; leave current state until next poll.
            }
        }

        if (diskStatus is "passed" or "assertion_failed" or "infrastructure_failed" or "cancelled")
        {
            if (rec.status != diskStatus || rec.error != diskError)
            {
                rec.status = diskStatus;
                rec.error = diskError;
                rec.updatedUtc = DateTime.UtcNow.ToString("O");
                changed = true;
            }
            return changed;
        }

        if (rec.status == "running" && !alive)
        {
            // CANCEL records intent only. Only a final index can confirm cancellation.
            rec.status = "infrastructure_failed";
            rec.error = "runner_exited_unexpectedly";
            rec.updatedUtc = DateTime.UtcNow.ToString("O");
            changed = true;
        }

        return changed;
    }

    internal static JsonDocument ReadIndex(string path)
    {
        // Allow atomic replacement by RunToken while this snapshot is being read.
        using var stream = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete);
        return JsonDocument.Parse(stream);
    }

    private bool ReconcileAll(RunStoreDocument doc)
    {
        bool dirty = false;
        foreach (var rec in doc.runs)
        {
            if (rec.status == "running")
                dirty |= Reconcile(rec);
        }
        return dirty;
    }

    private RunStoreDocument LoadUnsafe()
    {
        PathGuard.AssertLocalPath(_storePath);
        if (!File.Exists(_storePath))
            return new RunStoreDocument();
        string raw = File.ReadAllText(_storePath);
        try
        {
            using var json = JsonDocument.Parse(raw);
            if (json.RootElement.ValueKind == JsonValueKind.Object &&
                json.RootElement.TryGetProperty("runs", out var runs) && runs.ValueKind == JsonValueKind.Array &&
                json.Deserialize<RunStoreDocument>() is { schema: 1 } doc)
                return doc;
        }
        catch (JsonException) { }
        throw new ToolkitErrorException("invalid_registry", "Check artifacts/mcp/runs.json before starting another run.");
    }

    private void SaveUnsafe(RunStoreDocument doc)
    {
        string tmp = _storePath + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            File.WriteAllText(tmp, JsonSerializer.Serialize(doc, JsonOptions));
            File.Move(tmp, _storePath, overwrite: true);
        }
        finally { File.Delete(tmp); }
    }
}
