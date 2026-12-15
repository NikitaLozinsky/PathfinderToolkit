using System.Collections.Concurrent;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Story;

public sealed class BlueprintEntry
{
    public string Guid { get; init; } = "";
    public string Name { get; init; } = "";
    public string RelativePath { get; init; } = "";
    public string FullPath { get; init; } = "";
    public string TypeName { get; init; } = "";
}

public sealed partial class BlueprintIndex
{
    [GeneratedRegex("\"AssetId\"\\s*:\\s*\"([a-fA-F0-9]{32})\"")]
    private static partial Regex AssetIdRegex();

    [GeneratedRegex("\"\\$type\"\\s*:\\s*\"[^\",]+,\\s*([^\"]+)\"")]
    private static partial Regex TypeNameRegex();

    private readonly string _rootDir;
    private readonly Dictionary<string, BlueprintEntry> _byGuid = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, JsonElement> _docCache = new(StringComparer.OrdinalIgnoreCase);
    private bool _fullScanDone;

    public string RootDir => _rootDir;
    public int Count => _byGuid.Count;

    public BlueprintIndex(string rootDir, string? cachePath = null, bool worldOnlyFirst = true)
    {
        if (string.IsNullOrWhiteSpace(rootDir) || !Directory.Exists(rootDir))
            throw new DirectoryNotFoundException($"Blueprint directory not found: {rootDir}");
        _rootDir = Path.GetFullPath(rootDir);

        if (cachePath is not null && TryLoadCache(cachePath))
            return;

        string worldDir = Path.Combine(_rootDir, "blueprints", "World");
        if (worldOnlyFirst && Directory.Exists(worldDir))
        {
            ScanDirectory(worldDir);
            foreach (string extra in new[] { Path.Combine("blueprints", "Root"), Path.Combine("blueprints", "DLC"), "Root" })
            {
                string p = Path.Combine(_rootDir, extra);
                if (Directory.Exists(p))
                    ScanDirectory(p);
            }
        }
        else
        {
            ScanDirectory(_rootDir);
            _fullScanDone = true;
        }

        if (cachePath is not null)
            SaveCache(cachePath);
    }

    public static string NormalizeGuid(string? raw)
    {
        if (string.IsNullOrWhiteSpace(raw)) return "";
        string s = raw.Trim();
        if (s.StartsWith("!bp_", StringComparison.OrdinalIgnoreCase))
            s = s[4..];
        return s.ToLowerInvariant();
    }

    public BlueprintEntry? Find(string? rawGuid)
    {
        string guid = NormalizeGuid(rawGuid);
        if (guid.Length != 32) return null;
        if (_byGuid.TryGetValue(guid, out var entry))
            return entry;

        if (!_fullScanDone)
        {
            ScanDirectory(_rootDir);
            _fullScanDone = true;
            if (_byGuid.TryGetValue(guid, out entry))
                return entry;
        }
        return null;
    }

    public bool TryGetData(string? rawGuid, out BlueprintEntry? entry, out JsonElement data)
    {
        entry = Find(rawGuid);
        data = default;
        if (entry is null) return false;
        if (_docCache.TryGetValue(entry.Guid, out data))
            return true;

        using var doc = JsonDocument.Parse(File.ReadAllText(entry.FullPath));
        if (!doc.RootElement.TryGetProperty("Data", out var d))
            return false;
        data = d.Clone();
        _docCache[entry.Guid] = data;
        return true;
    }

    public IReadOnlyList<BlueprintEntry> FindReferencesTo(string targetGuid, string? underRelativePrefix = null, int maxResults = 32)
    {
        string norm = NormalizeGuid(targetGuid);
        string needle = "!bp_" + norm;
        var results = new List<BlueprintEntry>();
        foreach (var entry in _byGuid.Values)
        {
            if (underRelativePrefix is not null &&
                !entry.RelativePath.StartsWith(underRelativePrefix, StringComparison.OrdinalIgnoreCase))
                continue;
            if (entry.Guid == norm) continue;
            string text = File.ReadAllText(entry.FullPath);
            if (text.Contains(needle, StringComparison.OrdinalIgnoreCase) ||
                text.Contains($"\"{norm}\"", StringComparison.OrdinalIgnoreCase))
            {
                results.Add(entry);
                if (results.Count >= maxResults) break;
            }
        }
        return results;
    }

    private void ScanDirectory(string dir)
    {
        var files = Directory.EnumerateFiles(dir, "*.jbp", SearchOption.AllDirectories);
        var bag = new ConcurrentBag<BlueprintEntry>();
        Parallel.ForEach(files, file =>
        {
            var entry = ReadHeader(file);
            if (entry is not null)
                bag.Add(entry);
        });

        foreach (var entry in bag)
            _byGuid[entry.Guid] = entry;
    }

    private BlueprintEntry? ReadHeader(string file)
    {
        try
        {
            using var reader = new StreamReader(file);
            string? guid = null;
            string typeName = "";
            for (int i = 0; i < 12; i++)
            {
                string? line = reader.ReadLine();
                if (line is null) break;
                if (guid is null)
                {
                    var m = AssetIdRegex().Match(line);
                    if (m.Success) guid = m.Groups[1].Value.ToLowerInvariant();
                }
                if (typeName.Length == 0)
                {
                    var t = TypeNameRegex().Match(line);
                    if (t.Success) typeName = t.Groups[1].Value.Trim();
                }
                if (guid is not null && typeName.Length > 0) break;
            }

            if (guid is null) return null;
            return new BlueprintEntry
            {
                Guid = guid,
                Name = Path.GetFileNameWithoutExtension(file),
                RelativePath = Path.GetRelativePath(_rootDir, file).Replace('\\', '/'),
                FullPath = file,
                TypeName = typeName
            };
        }
        catch
        {
            return null;
        }
    }

    private sealed class CacheDoc
    {
        public int schema { get; set; } = 1;
        public string root { get; set; } = "";
        public bool fullScan { get; set; }
        public List<BlueprintEntry> entries { get; set; } = [];
    }

    private bool TryLoadCache(string cachePath)
    {
        try
        {
            if (!File.Exists(cachePath)) return false;
            var doc = JsonSerializer.Deserialize<CacheDoc>(File.ReadAllText(cachePath));
            if (doc is null || doc.schema != 1 || !string.Equals(doc.root, _rootDir, StringComparison.OrdinalIgnoreCase))
                return false;
            foreach (var e in doc.entries)
                _byGuid[e.Guid] = e;
            _fullScanDone = doc.fullScan;
            return _byGuid.Count > 0;
        }
        catch
        {
            return false;
        }
    }

    private void SaveCache(string cachePath)
    {
        try
        {
            string? dir = Path.GetDirectoryName(cachePath);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            var doc = new CacheDoc
            {
                root = _rootDir,
                fullScan = _fullScanDone,
                entries = _byGuid.Values.OrderBy(e => e.Guid, StringComparer.Ordinal).ToList()
            };
            string tmp = cachePath + "." + Guid.NewGuid().ToString("N") + ".tmp";
            File.WriteAllText(tmp, JsonSerializer.Serialize(doc));
            File.Move(tmp, cachePath, overwrite: true);
        }
        catch
        {
            // Cache is optional.
        }
    }
}
