using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace PathfinderToolkit.Mcp;

public sealed class ToolkitErrorException : Exception
{
    public string Code { get; }
    public object? Details { get; }

    public ToolkitErrorException(string code, string message, object? details = null)
        : base(message)
    {
        Code = code;
        Details = details;
    }
}

public static partial class PathGuard
{
    [GeneratedRegex(@"^[a-f0-9]{32}\z")]
    private static partial Regex RunIdRegex();

    [GeneratedRegex(@"^[A-F0-9]{64}\z")]
    private static partial Regex SaveIdRegex();

    [GeneratedRegex(@"^[a-zA-Z0-9._-]{1,64}\z")]
    private static partial Regex IdentifierRegex();

    public static string ValidateRunId(string? value)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new ToolkitErrorException("invalid_arguments", "Missing runId.");
        if (ContainsPathSyntax(value))
            throw new ToolkitErrorException("path_violation", "Path characters are not allowed in runId.");
        if (!RunIdRegex().IsMatch(value))
            throw new ToolkitErrorException("invalid_arguments", "runId must be 32 lowercase hex characters.");
        return value;
    }

    public static string ValidateSaveId(string? value)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new ToolkitErrorException("invalid_arguments", "Missing saveId.");
        if (ContainsPathSyntax(value))
            throw new ToolkitErrorException("path_violation", "Path characters are not allowed in saveId.");
        if (!SaveIdRegex().IsMatch(value))
            throw new ToolkitErrorException("invalid_arguments", "saveId must be a 64-character uppercase SHA256 hex string.");
        return value;
    }

    public static string ValidateIdentifier(string? value, string fieldName)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new ToolkitErrorException("invalid_arguments", $"Invalid {fieldName}.");
        if (ContainsPathSyntax(value))
            throw new ToolkitErrorException("path_violation", $"Path characters are not allowed in {fieldName}.");
        if (!IdentifierRegex().IsMatch(value))
            throw new ToolkitErrorException("invalid_arguments", $"{fieldName} must match ^[a-zA-Z0-9._-]{{1,64}}$.");
        return value;
    }

    public static bool ContainsPathSyntax(string value) =>
        value.Contains('/') || value.Contains('\\') || value.Contains(':') || value.Contains("..");

    public static string AssertLocalPath(string path)
    {
        if (string.IsNullOrWhiteSpace(path) || !Path.IsPathFullyQualified(path) || path.StartsWith(@"\\", StringComparison.Ordinal))
            throw new ToolkitErrorException("path_violation", $"Unsafe or non-local path: {path}");

        string full = Path.GetFullPath(path);
        for (var info = new DirectoryInfo(full); info is not null; info = info.Parent)
        {
            if (info.Exists && (info.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new ToolkitErrorException("path_violation", $"Linked directory is not allowed: {info.FullName}");
        }

        if (File.Exists(full) && (File.GetAttributes(full) & FileAttributes.ReparsePoint) != 0)
            throw new ToolkitErrorException("path_violation", $"Linked file is not allowed: {full}");

        return full;
    }

    public static string ResolveInside(string root, params string[] segments)
    {
        string normalizedRoot = AssertLocalPath(root).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        string current = normalizedRoot;
        foreach (string seg in segments)
        {
            if (string.IsNullOrWhiteSpace(seg) || seg == "." || seg == ".." ||
                seg.Contains('/') || seg.Contains('\\') || seg.Contains(':'))
            {
                throw new ToolkitErrorException("path_violation", $"Invalid path segment: {seg}");
            }

            current = Path.GetFullPath(Path.Combine(current, seg));
            string prefix = normalizedRoot + Path.DirectorySeparatorChar;
            if (!current.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                throw new ToolkitErrorException("path_violation", "Path escapes allowed artifacts directory.");

            if (Directory.Exists(current) && (File.GetAttributes(current) & FileAttributes.ReparsePoint) != 0)
                throw new ToolkitErrorException("path_violation", $"Linked directory is not allowed: {current}");
            if (File.Exists(current) && (File.GetAttributes(current) & FileAttributes.ReparsePoint) != 0)
                throw new ToolkitErrorException("path_violation", $"Linked file is not allowed: {current}");
        }

        return current;
    }

    public static string ToRelativeUnixPath(string root, string target)
    {
        string rel = Path.GetRelativePath(root, target).Replace('\\', '/');
        if (rel.StartsWith("../", StringComparison.Ordinal) || rel == "..")
            throw new ToolkitErrorException("path_violation", "Relative path escapes repository root.");
        return rel;
    }

    public static string ShortSha256(string text)
    {
        byte[] hash = SHA256.HashData(Encoding.UTF8.GetBytes(text.ToLowerInvariant()));
        return Convert.ToHexString(hash)[..16].ToLowerInvariant();
    }
}
