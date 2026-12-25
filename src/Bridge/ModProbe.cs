using System;
using System.IO;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityModManagerNet;

namespace PathfinderToolkit;

internal static class ModProbe
{
    private static readonly Regex SafeModId = new Regex(@"^[A-Za-z0-9._-]{1,64}$", RegexOptions.Compiled);

    internal static void Read(Wire reply, string arg)
    {
        string modId = arg?.Trim();
        if (string.IsNullOrEmpty(modId) || !SafeModId.IsMatch(modId))
        {
            reply.modInfo = new ModStateInfo { id = modId, found = false };
            return;
        }

        var mod = UnityModManager.FindMod(modId);
        if (mod == null)
        {
            reply.modInfo = new ModStateInfo { id = modId, found = false };
            return;
        }

        var assembly = mod.Assembly;
        var assemblyName = mod.Info?.AssemblyName;
        string dllSha = null;
        try
        {
            if (!string.IsNullOrEmpty(mod.Path) && !string.IsNullOrEmpty(assemblyName) &&
                Path.GetFileName(assemblyName) == assemblyName)
            {
                string dllPath = Path.Combine(mod.Path, assemblyName);
                if (File.Exists(dllPath))
                {
                    using var sha = SHA256.Create();
                    dllSha = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(dllPath))).Replace("-", "");
                }
            }
        }
        catch { /* leave dllSha null if unreadable */ }

        reply.modInfo = new ModStateInfo
        {
            id = mod.Info?.Id ?? modId,
            found = true,
            active = mod.Active,
            enabled = mod.Enabled,
            version = mod.Info?.Version,
            assemblyName = assemblyName,
            assemblyVersion = assembly?.GetName()?.Version?.ToString(),
            mvid = assembly?.ManifestModule?.ModuleVersionId.ToString(),
            dllSha256 = dllSha
        };
    }
}
