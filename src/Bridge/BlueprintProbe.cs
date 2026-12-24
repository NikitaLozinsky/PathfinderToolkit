using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Blueprints.JsonSystem.Converters;
using Kingmaker.ElementsSystem;
using Kingmaker.Localization;
using Kingmaker.Modding;
using Newtonsoft.Json;
using UnityModManagerNet;

namespace PathfinderToolkit;

internal static class BlueprintProbe
{
    private const int MaxDataJsonChars = 2 * 1024 * 1024;
    private static readonly FieldInfo LoadedField =
        AccessTools.Field(typeof(BlueprintsCache), "m_LoadedBlueprints");

    internal static void Read(Wire reply, string arg)
    {
        if (!reply.isolated)
        {
            reply.state = "blocked";
            reply.reason = "isolation_required";
            return;
        }
        string raw = arg?.Trim();
        if (string.IsNullOrEmpty(raw) || raw.Length != 32 || !Guid.TryParseExact(raw, "N", out _))
        {
            reply.state = "blocked";
            reply.reason = "invalid_blueprint_request";
            return;
        }
        string norm = raw.ToLowerInvariant();
        var issues = new List<string>();
        var evidence = new List<BlueprintEvidence>();

        var modAssemblies = BuildAssemblyIndex(out var ummMods, out var ommMods);
        bool? inPack = null;
        bool? wasLoaded = null;
        uint packOffset = 0;

        TryReadCacheEntry(norm, out bool cacheOk, out bool inCacheBefore, out packOffset, out bool loadedBefore);
        if (!cacheOk) issues.Add("cache_reflection_unavailable");
        else if (inCacheBefore)
        {
            inPack = packOffset > 0;
            wasLoaded = loadedBefore;
        }

        SimpleBlueprint bp;
        try
        {
            bp = ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(norm));
        }
        catch (Exception ex)
        {
            reply.state = "blocked";
            reply.reason = "blueprint_load_failed:" + ex.GetType().Name;
            return;
        }

        if (bp == null)
        {
            CollectOmmEvidence(norm, evidence);
            reply.blueprint = new BlueprintSnapshot
            {
                guid = norm,
                found = false,
                inPack = inPack,
                wasLoaded = wasLoaded,
                provenance = "missing",
                evidence = evidence.ToArray(),
                components = Array.Empty<BlueprintComponentInfo>(),
                loadedUmmMods = ummMods,
                loadedOmmMods = ommMods,
                issues = issues.ToArray()
            };
            return;
        }

        if (cacheOk && inPack == null)
        {
            TryReadCacheEntry(norm, out bool cacheAfterOk, out bool inCacheAfter, out uint offsetAfter, out _);
            if (cacheAfterOk && inCacheAfter)
            {
                packOffset = offsetAfter;
                inPack = packOffset > 0;
                wasLoaded = false;
            }
        }

        if (inPack == true)
        {
            evidence.Add(new BlueprintEvidence
            {
                kind = "pack_offset",
                detail = "offset=" + packOffset
            });
        }
        else if (inPack == false)
        {
            evidence.Add(new BlueprintEvidence
            {
                kind = "in_memory_cache_entry",
                detail = "offset=0"
            });
        }

        CollectOmmEvidence(norm, evidence);

        var bpType = bp.GetType();
        var bpAsm = bpType.Assembly;
        if (!IsGameAssembly(bpAsm))
        {
            modAssemblies.TryGetValue(bpAsm, out var owner);
            evidence.Add(new BlueprintEvidence
            {
                kind = "blueprint_type_assembly",
                modId = owner.ModId,
                modVersion = owner.ModVersion,
                assembly = bpAsm.GetName().Name,
                typeName = bpType.FullName
            });
        }

        var components = new List<BlueprintComponentInfo>();
        var seenTypes = new HashSet<string>(StringComparer.Ordinal);
        if (bp is BlueprintScriptableObject bso)
        {
            BlueprintComponent[] arr = null;
            try { arr = bso.ComponentsArray; }
            catch (Exception ex) { issues.Add("components_unavailable:" + ex.GetType().Name); }

            if (arr != null)
            {
                for (int i = 0; i < arr.Length; i++)
                {
                    var comp = arr[i];
                    if (comp == null)
                    {
                        issues.Add("null_component:" + i);
                        continue;
                    }
                    var ct = comp.GetType();
                    var casm = ct.Assembly;
                    string modId = null;
                    string modVersion = null;
                    if (!IsGameAssembly(casm))
                    {
                        if (modAssemblies.TryGetValue(casm, out var owner))
                        {
                            modId = owner.ModId;
                            modVersion = owner.ModVersion;
                        }
                        string dedup = "c|" + casm.GetName().Name + "|" + ct.FullName;
                        if (seenTypes.Add(dedup))
                        {
                            evidence.Add(new BlueprintEvidence
                            {
                                kind = "component_type_assembly",
                                modId = modId,
                                modVersion = modVersion,
                                assembly = casm.GetName().Name,
                                typeName = ct.FullName,
                                detail = "index=" + i + ";name=" + (comp.name ?? "")
                            });
                        }
                    }
                    components.Add(new BlueprintComponentInfo
                    {
                        index = i,
                        name = comp.name,
                        type = ct.Name,
                        typeFullName = ct.FullName,
                        typeId = GetTypeId(ct),
                        disabled = comp.Disabled,
                        assembly = casm.GetName().Name,
                        modId = modId,
                        modVersion = modVersion
                    });
                }
            }

            List<Element> elems = null;
            try { elems = bso.ElementsArray; }
            catch (Exception ex) { issues.Add("elements_unavailable:" + ex.GetType().Name); }

            if (elems != null)
            {
                foreach (var elem in elems)
                {
                    if (elem == null) continue;
                    var et = elem.GetType();
                    var easm = et.Assembly;
                    if (IsGameAssembly(easm)) continue;
                    string dedup = "e|" + easm.GetName().Name + "|" + et.FullName;
                    if (!seenTypes.Add(dedup)) continue;
                    modAssemblies.TryGetValue(easm, out var owner);
                    evidence.Add(new BlueprintEvidence
                    {
                        kind = "element_type_assembly",
                        modId = owner.ModId,
                        modVersion = owner.ModVersion,
                        assembly = easm.GetName().Name,
                        typeName = et.FullName,
                        detail = "name=" + (elem.name ?? "")
                    });
                }
            }
        }

        string provenance = DetermineProvenance(inPack, evidence);
        string dataJson = SerializeBlueprint(bp, issues);

        reply.blueprint = new BlueprintSnapshot
        {
            guid = bp.AssetGuid.ToString().ToLowerInvariant(),
            found = true,
            name = bp.name,
            type = bpType.Name,
            typeFullName = bpType.FullName,
            typeId = GetTypeId(bpType),
            assembly = bpAsm.GetName().Name,
            inPack = inPack,
            wasLoaded = wasLoaded,
            provenance = provenance,
            evidence = evidence.ToArray(),
            components = components.ToArray(),
            loadedUmmMods = ummMods,
            loadedOmmMods = ommMods,
            dataJson = dataJson,
            issues = issues.ToArray()
        };
    }

    private struct ModOwner
    {
        public string ModId;
        public string ModVersion;
    }

    private static Dictionary<Assembly, ModOwner> BuildAssemblyIndex(out string[] ummMods, out string[] ommMods)
    {
        var map = new Dictionary<Assembly, ModOwner>();
        var umm = new List<string>();
        var omm = new List<string>();
        try
        {
            if (UnityModManager.modEntries != null)
            {
                foreach (var m in UnityModManager.modEntries)
                {
                    if (m?.Info == null || !m.Active) continue;
                    umm.Add($"{m.Info.Id}@{m.Info.Version}");
                    if (m.Assembly != null && !map.ContainsKey(m.Assembly))
                        map[m.Assembly] = new ModOwner { ModId = m.Info.Id, ModVersion = m.Info.Version };
                }
            }
        }
        catch { }

        try
        {
            var applied = OwlcatModificationsManager.Instance?.AppliedModifications;
            if (applied != null)
            {
                foreach (var m in applied)
                {
                    if (m?.Manifest == null) continue;
                    omm.Add($"{m.Manifest.UniqueName}@{m.Manifest.Version}");
                    if (m.LoadedAssemblies == null) continue;
                    foreach (var asm in m.LoadedAssemblies)
                    {
                        if (asm != null && !map.ContainsKey(asm))
                            map[asm] = new ModOwner { ModId = m.Manifest.UniqueName, ModVersion = m.Manifest.Version };
                    }
                }
            }
        }
        catch { }

        umm.Sort(StringComparer.OrdinalIgnoreCase);
        omm.Sort(StringComparer.OrdinalIgnoreCase);
        ummMods = umm.ToArray();
        ommMods = omm.ToArray();
        return map;
    }

    private static bool IsGameAssembly(Assembly asm)
    {
        if (asm == null) return true;
        string name = asm.GetName().Name ?? "";
        return name.Equals("Assembly-CSharp", StringComparison.OrdinalIgnoreCase) ||
               name.Equals("Assembly-CSharp-firstpass", StringComparison.OrdinalIgnoreCase) ||
               name.Equals("mscorlib", StringComparison.OrdinalIgnoreCase) ||
               name.Equals("netstandard", StringComparison.OrdinalIgnoreCase) ||
               name.Equals("System", StringComparison.OrdinalIgnoreCase) ||
               name.StartsWith("System.", StringComparison.OrdinalIgnoreCase) ||
               name.StartsWith("Owlcat.", StringComparison.OrdinalIgnoreCase) ||
               name.StartsWith("Kingmaker.", StringComparison.OrdinalIgnoreCase) ||
               name.StartsWith("UnityEngine", StringComparison.OrdinalIgnoreCase) ||
               name.StartsWith("Unity.", StringComparison.OrdinalIgnoreCase);
    }

    private static void TryReadCacheEntry(string normGuid, out bool ok, out bool found, out uint offset, out bool loaded)
    {
        ok = false;
        found = false;
        offset = 0;
        loaded = false;
        try
        {
            var cache = ResourcesLibrary.BlueprintsCache;
            if (cache == null || LoadedField == null) return;
            var dict = LoadedField.GetValue(cache) as IDictionary;
            if (dict == null) return;
            ok = true;
            var key = BlueprintGuid.Parse(normGuid);
            if (!dict.Contains(key)) return;
            object entry = dict[key];
            if (entry == null) return;
            found = true;
            var et = entry.GetType();
            var offField = AccessTools.Field(et, "Offset");
            var bpField = AccessTools.Field(et, "Blueprint");
            if (offField != null) offset = Convert.ToUInt32(offField.GetValue(entry));
            if (bpField != null) loaded = bpField.GetValue(entry) != null;
        }
        catch
        {
            ok = false;
        }
    }

    private static void CollectOmmEvidence(string normGuid, List<BlueprintEvidence> evidence)
    {
        try
        {
            var applied = OwlcatModificationsManager.Instance?.AppliedModifications;
            if (applied == null) return;
            foreach (var mod in applied)
            {
                if (mod?.Manifest == null) continue;
                if (mod.Blueprints != null &&
                    mod.Blueprints.Any(g => string.Equals(g, normGuid, StringComparison.OrdinalIgnoreCase)))
                {
                    evidence.Add(new BlueprintEvidence
                    {
                        kind = "omm_blueprint",
                        modId = mod.Manifest.UniqueName,
                        modVersion = mod.Manifest.Version
                    });
                }
                var patches = mod.Settings?.BlueprintPatchesDictionary;
                if (patches != null)
                {
                    foreach (var kv in patches)
                    {
                        if (string.Equals(kv.Key, normGuid, StringComparison.OrdinalIgnoreCase))
                        {
                            evidence.Add(new BlueprintEvidence
                            {
                                kind = "omm_patch",
                                modId = mod.Manifest.UniqueName,
                                modVersion = mod.Manifest.Version,
                                detail = kv.Value
                            });
                        }
                    }
                }
            }
        }
        catch { }
    }

    private static string DetermineProvenance(bool? inPack, List<BlueprintEvidence> evidence)
    {
        if (evidence.Any(e => e.kind == "omm_blueprint")) return "omm_blueprint";
        if (evidence.Any(e => e.kind == "omm_patch")) return "omm_patched";
        if (inPack == false) return "in_memory";
        if (inPack == true) return "vanilla_pack";
        return "unknown";
    }

    private static string GetTypeId(Type type)
    {
        var attr = type.GetCustomAttributes(typeof(TypeIdAttribute), false)
            .Cast<TypeIdAttribute>()
            .SingleOrDefault();
        return attr?.GuidString;
    }

    private static string SerializeBlueprint(SimpleBlueprint bp, List<string> issues)
    {
        var serializer = new JsonSerializer
        {
            ContractResolver = new SafeBlueprintContractResolver(),
            TypeNameHandling = TypeNameHandling.Auto,
            PreserveReferencesHandling = PreserveReferencesHandling.None,
            DefaultValueHandling = DefaultValueHandling.Include,
            ReferenceLoopHandling = ReferenceLoopHandling.Ignore,
            Formatting = Formatting.None,
            Binder = new SafeGuidClassBinder()
        };
        foreach (var converter in Json.Serializer.Converters)
        {
            if (converter is UnityObjectConverter)
                serializer.Converters.Add(new SafeUnityObjectConverter());
            else if (converter is SharedStringConverter)
                serializer.Converters.Add(new SafeSharedStringConverter());
            else
                serializer.Converters.Add(converter);
        }
        serializer.Error += (_, args) =>
        {
            if (issues.Count < 32)
                issues.Add("serialize_error:" + args.ErrorContext.Path + ":" + args.ErrorContext.Error.GetType().Name);
            args.ErrorContext.Handled = true;
        };

        try
        {
            using var writer = new StringWriter();
            serializer.Serialize(writer, bp, typeof(SimpleBlueprint));
            string json = writer.ToString();
            if (json.Length > MaxDataJsonChars)
            {
                issues.Add("data_too_large:" + json.Length);
                return null;
            }
            return json;
        }
        catch (Exception ex)
        {
            issues.Add("serialize_failed:" + ex.GetType().Name);
            return null;
        }
    }

    private sealed class SafeBlueprintContractResolver : FieldsContractResolver
    {
        protected override List<MemberInfo> GetSerializableMembers(Type objectType)
        {
            var members = base.GetSerializableMembers(objectType);
            if (typeof(SimpleBlueprint).IsAssignableFrom(objectType))
            {
                members.RemoveAll(m => m.DeclaringType == typeof(SimpleBlueprint) && m.Name == nameof(SimpleBlueprint.AssetGuid));
            }
            return members;
        }
    }

    private sealed class SafeGuidClassBinder : Newtonsoft.Json.SerializationBinder
    {
        public override Type BindToType(string assemblyName, string typeName) => null;

        public override void BindToName(Type serializedType, out string assemblyName, out string typeName)
        {
            var attr = serializedType.GetCustomAttributes(typeof(TypeIdAttribute), false)
                .Cast<TypeIdAttribute>()
                .SingleOrDefault();
            if (attr != null)
            {
                assemblyName = serializedType.Name;
                typeName = attr.GuidString;
                return;
            }
            assemblyName = serializedType.Assembly.GetName().Name;
            typeName = serializedType.FullName;
        }
    }

    private sealed class SafeUnityObjectConverter : JsonConverter
    {
        public override bool CanRead => false;

        public override void WriteJson(JsonWriter writer, object value, JsonSerializer serializer)
        {
            var obj = value as UnityEngine.Object;
            if (!obj)
            {
                writer.WriteNull();
                return;
            }
            var tuple = UnityObjectConverter.AssetList != null
                ? UnityObjectConverter.AssetList.GetAssetId(obj)
                : null;
            if (!tuple.HasValue)
            {
                foreach (var modAssets in UnityObjectConverter.ModificationAssetLists)
                {
                    if (modAssets == null) continue;
                    tuple = modAssets.GetAssetId(obj);
                    if (tuple.HasValue) break;
                }
            }
            writer.WriteStartObject();
            if (tuple.HasValue)
            {
                writer.WritePropertyName("guid");
                writer.WriteValue(tuple.Value.Item1);
                writer.WritePropertyName("fileid");
                writer.WriteValue(tuple.Value.Item2);
            }
            else
            {
                writer.WritePropertyName("unityObject");
                writer.WriteValue(obj.name ?? "");
                writer.WritePropertyName("unityType");
                writer.WriteValue(obj.GetType().Name);
            }
            writer.WriteEndObject();
        }

        public override object ReadJson(JsonReader reader, Type objectType, object existingValue, JsonSerializer serializer)
            => throw new NotSupportedException();

        public override bool CanConvert(Type objectType)
        {
            if (!objectType.IsSubclassOf(typeof(UnityEngine.Object)) ||
                objectType.IsSubclassOf(typeof(PrototypeableObjectBase)) ||
                objectType.IsSubclassOf(typeof(ElementsScriptableObject)) ||
                objectType.IsSubclassOf(typeof(Element)))
            {
                return objectType == typeof(UnityEngine.Object);
            }
            return true;
        }
    }

    private sealed class SafeSharedStringConverter : JsonConverter
    {
        public override bool CanRead => false;

        public override void WriteJson(JsonWriter writer, object value, JsonSerializer serializer)
        {
            var asset = value as SharedStringAsset;
            if (asset == null)
            {
                writer.WriteNull();
                return;
            }
            writer.WriteStartObject();
            writer.WritePropertyName("stringkey");
            writer.WriteValue(asset.String?.Key ?? "");
            writer.WriteEndObject();
        }

        public override object ReadJson(JsonReader reader, Type objectType, object existingValue, JsonSerializer serializer)
            => throw new NotSupportedException();

        public override bool CanConvert(Type objectType) => objectType == typeof(SharedStringAsset);
    }
}
