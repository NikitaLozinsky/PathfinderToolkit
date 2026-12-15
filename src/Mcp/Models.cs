using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace PathfinderToolkit.Mcp;

public sealed class RunRecord
{
    public string runId { get; set; } = "";
    public string scenario { get; set; } = "";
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
        _repoRoot = PathGuard.AssertLocalPath(repoRoot);
        string artifacts = PathGuard.ResolveInside(_repoRoot, "artifacts");
        Directory.CreateDirectory(artifacts);
        _storeDir = PathGuard.ResolveInside(artifacts, "mcp");
        Directory.CreateDirectory(_storeDir);
        _storePath = PathGuard.ResolveInside(_storeDir, "runs.json");
        _mutexName = @"Local\pfkit-mcp-" + PathGuard.ShortSha256(_repoRoot);
    }

    public T WithLock<T>(Func<RunStoreDocument, T> action)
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
            SaveUnsafe(doc);
            _ = dirty;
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
        return WithLock(doc => doc);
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
        string indexPath = Path.Combine(scenarioDir, "index.json");
        string cancelPath = Path.Combine(scenarioDir, "CANCEL");
        bool changed = false;

        if (File.Exists(cancelPath) && rec.cancelRequestedUtc is null)
        {
            rec.cancelRequestedUtc = DateTime.UtcNow.ToString("O");
            changed = true;
        }

        string? diskStatus = null;
        string? diskError = null;
        if (File.Exists(indexPath))
        {
            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(indexPath));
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

        if (rec.status == "running" && !IsProcessAlive(rec.pid, rec.startTicks))
        {
            // Re-read index.json once in case runner finished writing right as it exited.
            if (File.Exists(indexPath))
            {
                try
                {
                    using var doc = JsonDocument.Parse(File.ReadAllText(indexPath));
                    if (doc.RootElement.TryGetProperty("status", out var st) && st.ValueKind == JsonValueKind.String)
                    {
                        string? finalSt = st.GetString();
                        if (finalSt is "passed" or "assertion_failed" or "infrastructure_failed" or "cancelled")
                        {
                            rec.status = finalSt;
                            rec.updatedUtc = DateTime.UtcNow.ToString("O");
                            return true;
                        }
                    }
                }
                catch { /* fall through */ }
            }

            if (File.Exists(cancelPath))
            {
                rec.status = "cancelled";
                rec.error = "cancelled_before_completion";
            }
            else
            {
                rec.status = "infrastructure_failed";
                rec.error = "runner_exited_unexpectedly";
            }
            rec.updatedUtc = DateTime.UtcNow.ToString("O");
            changed = true;
        }

        return changed;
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
        if (!File.Exists(_storePath))
            return new RunStoreDocument();
        string raw = File.ReadAllText(_storePath);
        if (string.IsNullOrWhiteSpace(raw))
            return new RunStoreDocument();
        return JsonSerializer.Deserialize<RunStoreDocument>(raw) ?? new RunStoreDocument();
    }

    private void SaveUnsafe(RunStoreDocument doc)
    {
        string tmp = _storePath + "." + Guid.NewGuid().ToString("N") + ".tmp";
        File.WriteAllText(tmp, JsonSerializer.Serialize(doc, JsonOptions));
        File.Move(tmp, _storePath, overwrite: true);
    }
}
