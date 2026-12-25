#nullable enable
using dnlib.DotNet;
using dnlib.DotNet.Emit;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;

try
{
    if (args is ["--references", var file])
    {
        using var mod = ModuleDefMD.Load(File.ReadAllBytes(file));
        Console.WriteLine(JsonSerializer.Serialize(mod.GetMemberRefs().Select(m => new {
            assembly = m.DeclaringType?.DefinitionAssembly?.Name.String,
            owner = m.DeclaringType?.FullName, name = m.Name.String,
            signature = m.FullName, token = m.MDToken.ToString()
        })));
        return 0;
    }
    if (args is ["--harmony-targets", var modFile])
    {
        using var mod = ModuleDefMD.Load(File.ReadAllBytes(modFile));
        Console.WriteLine(JsonSerializer.Serialize(ExtractHarmonyTargets(mod)));
        return 0;
    }
    if (args is ["--harmony-map", var mapFile])
    {
        var raw = File.ReadAllBytes(mapFile);
        using var pe = new PEReader(new MemoryStream(raw));
        var mdReader = System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
        var mvid = mdReader.GetGuid(mdReader.GetModuleDefinition().Mvid).ToString();
        var sha256 = Convert.ToHexString(SHA256.HashData(raw));
        using var mod = ModuleDefMD.Load(raw);
        Console.WriteLine(JsonSerializer.Serialize(ExtractHarmonyMap(mod, mvid, sha256)));
        return 0;
    }
    if (args.Length >= 1 && args[0] == "--harmony-map-batch")
    {
        var batch = new List<object>();
        for (int idx = 1; idx < args.Length; idx++)
        {
            var p = args[idx];
            try
            {
                var raw = File.ReadAllBytes(p);
                using var pe = new PEReader(new MemoryStream(raw));
                var mdReader = System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
                var mvid = mdReader.GetGuid(mdReader.GetModuleDefinition().Mvid).ToString();
                var sha256 = Convert.ToHexString(SHA256.HashData(raw));
                using var mod = ModuleDefMD.Load(raw);
                batch.Add(new { path = p, ok = true, data = ExtractHarmonyMap(mod, mvid, sha256) });
            }
            catch (Exception ex)
            {
                batch.Add(new { path = p, ok = false, error = $"{ex.GetType().Name}: {ex.Message}" });
            }
        }
        Console.WriteLine(JsonSerializer.Serialize(batch));
        return 0;
    }
    foreach (var path in args)
    {
        var bytes = File.ReadAllBytes(path);
        using var pe = new PEReader(new MemoryStream(bytes));
        var reader = System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
        using var module = ModuleDefMD.Load(bytes);
        var remaining = reader.TypeDefinitions.ToDictionary(
            h => System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(h),
            h => reader.GetString(reader.GetTypeDefinition(h).Name));
        foreach (var type in module.GetTypes())
        {
            if (!remaining.Remove(type.MDToken.ToInt32(), out var name) || name != type.Name)
                throw new InvalidDataException($"Unexpected type {type.FullName}");
        }
        if (remaining.Count != 0)
            throw new InvalidDataException("Skipped types: " + string.Join(", ", remaining.Values));
        Console.WriteLine(JsonSerializer.Serialize(new {
            assembly = module.Assembly.FullName, sha256 = Convert.ToHexString(SHA256.HashData(bytes)),
            types = reader.TypeDefinitions.Count, methods = reader.MethodDefinitions.Count
        }));
        foreach (var type in module.GetTypes())
        {
            Console.WriteLine(JsonSerializer.Serialize(new {
                name = type.FullName, ns = type.Namespace.String, flags = type.Attributes.ToString(),
                attributes = Attributes(type), generics = Generics(type),
                parent = type.BaseType?.FullName, parentType = type.BaseType?.ScopeType?.FullName, parentAssembly = type.BaseType?.DefinitionAssembly?.Name.String,
                interfaces = type.Interfaces.Select(i => i.Interface.FullName),
                methods = type.Methods.Select(m => new {
                    name = m.Name.String, signature = m.FullName, flags = m.Attributes.ToString(),
                    returns = m.ReturnType.FullName, attributes = Attributes(m), generics = Generics(m),
                    parameters = m.Parameters.Where(p => !p.IsHiddenThisParameter).Select(p => new {
                        name = p.Name, type = p.Type.FullName, flags = p.ParamDef?.Attributes.ToString(),
                        mode = !p.Type.IsByRef ? "value" : p.ParamDef?.IsOut == true ? "out" :
                            p.ParamDef?.IsIn == true ? "in" : "ref"
                    })
                }),
                properties = type.Properties.Select(p => new {
                    name = p.Name.String, signature = p.FullName, attributes = Attributes(p),
                    getter = p.GetMethod?.Attributes.ToString(), setter = p.SetMethod?.Attributes.ToString()
                }),
                fields = type.Fields.Select(f => new {
                    name = f.Name.String, signature = f.FullName, flags = f.Attributes.ToString(),
                    attributes = Attributes(f)
                })
            }));
        }
    }
}
catch (Exception e)
{
    Console.Error.WriteLine($"{e.GetType().Name}: {e.Message}");
    return 1;
}
return 0;


static IEnumerable<string> Attributes(IHasCustomAttribute item) =>
    item.CustomAttributes.Select(a => a.TypeFullName);

static object Generics(ITypeOrMethodDef item) =>
    item.GenericParameters.Select(g => new {
        name = g.Name.String, flags = g.Flags.ToString(),
        constraints = g.GenericParamConstraints.Select(c => c.Constraint.FullName)
    });

static List<object> ExtractHarmonyTargets(ModuleDefMD mod)
{
    var results = new List<object>();

    static string StripGenericArgs(string fullName)
    {
        int lt = fullName.IndexOf('<');
        return lt >= 0 ? fullName[..lt] : fullName;
    }

    static (string? asm, string? typeName) UnwrapTypeSig(TypeSig? sig)
    {
        if (sig == null) return (null, null);
        sig = sig.RemovePinnedAndModifiers();
        if (sig is GenericInstSig gi) sig = gi.GenericType;
        var td = sig.ToTypeDefOrRef();
        if (td == null) return (null, null);
        return (td.DefinitionAssembly?.Name.String, StripGenericArgs(td.FullName));
    }

    static string MapMethodType(int mt) => mt switch
    {
        1 => "getter",
        2 => "setter",
        3 => "ctor",
        4 => "cctor",
        _ => "method"
    };

    static void ParsePatchAttrs(IEnumerable<CustomAttribute> attrs, ref string? asm, ref string? typeName, ref string? memberName, ref string memberKind)
    {
        foreach (var ca in attrs)
        {
            if (ca.TypeFullName != "HarmonyLib.HarmonyPatch") continue;
            foreach (var arg in ca.ConstructorArguments)
            {
                if (arg.Value is TypeSig ts)
                {
                    var (a, t) = UnwrapTypeSig(ts);
                    if (t != null) { asm = a; typeName = t; }
                }
                else if (arg.Value is UTF8String s)
                {
                    memberName = s.String;
                }
                else if (arg.Value is string str)
                {
                    memberName = str;
                }
                else if (arg.Type.FullName == "HarmonyLib.MethodType" && arg.Value is int mt)
                {
                    memberKind = MapMethodType(mt);
                }
            }
            foreach (var na in ca.NamedArguments)
            {
                if (na.Name == "declaringType" && na.Value is TypeSig ts)
                {
                    var (a, t) = UnwrapTypeSig(ts);
                    if (t != null) { asm = a; typeName = t; }
                }
                else if (na.Name == "methodName")
                {
                    if (na.Value is UTF8String u) memberName = u.String;
                    else if (na.Value is string s) memberName = s;
                }
                else if (na.Name == "methodType" && na.Value is int mt)
                {
                    memberKind = MapMethodType(mt);
                }
            }
        }
    }

    foreach (var type in mod.GetTypes())
    {
        string? classAsm = null, classTarget = null, classMember = null;
        string classKind = "method";
        ParsePatchAttrs(type.CustomAttributes, ref classAsm, ref classTarget, ref classMember, ref classKind);

        if (classTarget != null && (classMember != null || classKind is "ctor" or "cctor"))
        {
            results.Add(new {
                kind = "harmony_patch",
                api = "HarmonyPatch",
                source = type.FullName,
                token = type.MDToken.ToString(),
                targetAssembly = classAsm,
                targetType = classTarget,
                memberName = classKind == "ctor" ? ".ctor" : classKind == "cctor" ? ".cctor" : classMember,
                memberKind = classKind
            });
        }

        foreach (var method in type.Methods)
        {
            string? mAsm = classAsm, mTarget = classTarget, mMember = null;
            string mKind = classKind;
            bool hasMethodPatch = method.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyPatch");
            if (hasMethodPatch)
            {
                ParsePatchAttrs(method.CustomAttributes, ref mAsm, ref mTarget, ref mMember, ref mKind);
                if (mTarget != null && (mMember != null || mKind is "ctor" or "cctor"))
                {
                    results.Add(new {
                        kind = "harmony_patch",
                        api = "HarmonyPatch",
                        source = method.FullName,
                        token = method.MDToken.ToString(),
                        targetAssembly = mAsm,
                        targetType = mTarget,
                        memberName = mKind == "ctor" ? ".ctor" : mKind == "cctor" ? ".cctor" : mMember,
                        memberKind = mKind
                    });
                }
            }

            if (!method.HasBody || !method.Body.HasInstructions) continue;
            var instrs = method.Body.Instructions;
            // Track recent constant typeof(T) and string literals across a tiny rolling window.
            (string? asm, string? typeName)? lastType = null;
            (string? asm, string? typeName)? traverseType = null;
            string? lastStr = null;
            int sinceType = 999, sinceStr = 999, sinceTraverse = 999;

            for (int i = 0; i < instrs.Count; i++)
            {
                var ins = instrs[i];
                sinceType++; sinceStr++; sinceTraverse++;

                if (ins.OpCode == OpCodes.Ldtoken && ins.Operand is ITypeDefOrRef tdRef &&
                    i + 1 < instrs.Count && instrs[i + 1].Operand is IMethod gm &&
                    gm.Name == "GetTypeFromHandle")
                {
                    lastType = (tdRef.DefinitionAssembly?.Name.String, StripGenericArgs(tdRef.FullName));
                    sinceType = 0;
                    continue;
                }
                if (ins.OpCode == OpCodes.Ldstr && ins.Operand is string literal)
                {
                    lastStr = literal;
                    sinceStr = 0;
                    continue;
                }
                if (ins.OpCode != OpCodes.Call && ins.OpCode != OpCodes.Callvirt) continue;
                if (ins.Operand is not IMethod callee) continue;

                string? ownerName = callee.DeclaringType?.FullName;
                string calleeName = callee.Name.String;

                if (ownerName == "HarmonyLib.AccessTools")
                {
                    if (calleeName is "FieldRefAccess" or "StaticFieldRefAccess" &&
                        callee is MethodSpec ms && ms.GenericInstMethodSig?.GenericArguments.Count >= 1 &&
                        lastStr != null && sinceStr <= 3)
                    {
                        var (ta, tt) = UnwrapTypeSig(ms.GenericInstMethodSig.GenericArguments[0]);
                        if (tt != null)
                        {
                            results.Add(new {
                                kind = "access_tools",
                                api = "AccessTools." + calleeName,
                                source = method.FullName,
                                token = method.MDToken.ToString(),
                                targetAssembly = ta,
                                targetType = tt,
                                memberName = lastStr,
                                memberKind = "field"
                            });
                        }
                    }
                    else if (calleeName is "Field" or "DeclaredField" or "Method" or "DeclaredMethod"
                             or "Property" or "DeclaredProperty" or "PropertyGetter" or "DeclaredPropertyGetter"
                             or "PropertySetter" or "DeclaredPropertySetter")
                    {
                        if (lastType is { typeName: not null } lt && lastStr != null && sinceType <= 8 && sinceStr <= 6)
                        {
                            string mk = calleeName.Contains("Field") ? "field"
                                : calleeName.Contains("Getter") ? "getter"
                                : calleeName.Contains("Setter") ? "setter"
                                : calleeName.Contains("Property") ? "property"
                                : "method";
                            results.Add(new {
                                kind = "access_tools",
                                api = "AccessTools." + calleeName,
                                source = method.FullName,
                                token = method.MDToken.ToString(),
                                targetAssembly = lt.asm,
                                targetType = lt.typeName,
                                memberName = lastStr,
                                memberKind = mk
                            });
                        }
                    }
                    else if (calleeName == "TypeByName" && lastStr != null && sinceStr <= 3)
                    {
                        results.Add(new {
                            kind = "access_tools",
                            api = "AccessTools.TypeByName",
                            source = method.FullName,
                            token = method.MDToken.ToString(),
                            targetAssembly = (string?)null,
                            targetType = lastStr,
                            memberName = (string?)null,
                            memberKind = "type"
                        });
                    }
                }
                else if (ownerName == "HarmonyLib.Traverse")
                {
                    if (calleeName == "Create")
                    {
                        if (callee is MethodSpec tms && tms.GenericInstMethodSig?.GenericArguments.Count == 1)
                        {
                            var (ta, tt) = UnwrapTypeSig(tms.GenericInstMethodSig.GenericArguments[0]);
                            if (tt != null) { traverseType = (ta, tt); sinceTraverse = 0; }
                        }
                        else if (lastType is { typeName: not null } lt && sinceType <= 4)
                        {
                            traverseType = lt;
                            sinceTraverse = 0;
                        }
                    }
                    else if (calleeName is "Field" or "Property" or "Method" &&
                             traverseType is { typeName: not null } tr && lastStr != null &&
                             sinceTraverse <= 12 && sinceStr <= 4)
                    {
                        string mk = calleeName == "Field" ? "field" : calleeName == "Property" ? "property" : "method";
                        results.Add(new {
                            kind = "traverse",
                            api = "Traverse." + calleeName,
                            source = method.FullName,
                            token = method.MDToken.ToString(),
                            targetAssembly = tr.asm,
                            targetType = tr.typeName,
                            memberName = lastStr,
                            memberKind = mk
                        });
                    }
                }
            }
        }
    }

    return results;
}

static object ExtractHarmonyMap(ModuleDefMD mod, string mvid, string sha256)
{
    static string StripGenericArgs(string fullName)
    {
        int lt = fullName.IndexOf('<');
        return lt >= 0 ? fullName[..lt] : fullName;
    }

    static (string? asm, string? typeName) UnwrapTypeSig(TypeSig? sig)
    {
        if (sig == null) return (null, null);
        sig = sig.RemovePinnedAndModifiers();
        if (sig is GenericInstSig gi) sig = gi.GenericType;
        var td = sig.ToTypeDefOrRef();
        if (td == null) return (null, null);
        return (td.DefinitionAssembly?.Name.String, StripGenericArgs(td.FullName));
    }

    static string FormatArgTypeSig(TypeSig? sig)
    {
        if (sig == null) return "";
        sig = sig.RemovePinnedAndModifiers();
        return sig.FullName;
    }

    static string MapMethodType(int mt) => mt switch
    {
        1 => "getter",
        2 => "setter",
        3 => "ctor",
        4 => "cctor",
        5 => "enumerator",
        6 => "async",
        _ => "method"
    };

    static string MapArgVariation(int av) => av switch
    {
        1 => "ref",
        2 => "out",
        3 => "pointer",
        _ => "value"
    };

    static string? ReadStringArg(object? val) => val switch
    {
        UTF8String u => u.String,
        string s => s,
        CAArgument ca => ReadStringArg(ca.Value),
        _ => null
    };

    static List<string> ReadStringArray(object? val)
    {
        var list = new List<string>();
        if (val is IList<CAArgument> arr)
        {
            foreach (var elem in arr)
            {
                var s = ReadStringArg(elem.Value);
                if (!string.IsNullOrEmpty(s)) list.Add(s);
            }
        }
        else if (ReadStringArg(val) is { Length: > 0 } single)
        {
            list.Add(single);
        }
        return list;
    }

    static void ApplyPatchAttributes(IEnumerable<CustomAttribute> attrs, PatchTargetSpec spec)
    {
        foreach (var ca in attrs)
        {
            if (ca.TypeFullName != "HarmonyLib.HarmonyPatch") continue;
            var args = ca.ConstructorArguments;
            // Special 3-arg overload: HarmonyPatch(string typeName, string methodName, MethodType methodType = Normal)
            if (args.Count == 3 &&
                args[0].Type.FullName == "System.String" &&
                args[1].Type.FullName == "System.String" &&
                args[2].Type.FullName == "HarmonyLib.MethodType")
            {
                var tStr = ReadStringArg(args[0].Value);
                var mStr = ReadStringArg(args[1].Value);
                if (!string.IsNullOrEmpty(tStr)) { spec.TargetAssembly = null; spec.TargetType = tStr; }
                if (!string.IsNullOrEmpty(mStr)) spec.MemberName = mStr;
                if (args[2].Value is int mt3) spec.MemberKind = MapMethodType(mt3);
            }
            else
            {
                foreach (var arg in args)
                {
                    var argTypeName = arg.Type.FullName;
                    if (arg.Value is TypeSig ts)
                    {
                        var (a, t) = UnwrapTypeSig(ts);
                        if (t != null) { spec.TargetAssembly = a; spec.TargetType = t; }
                    }
                    else if (argTypeName == "System.String")
                    {
                        var s = ReadStringArg(arg.Value);
                        if (s != null) spec.MemberName = s;
                    }
                    else if (argTypeName == "HarmonyLib.MethodType" && arg.Value is int mt)
                    {
                        spec.MemberKind = MapMethodType(mt);
                    }
                    else if (argTypeName == "System.Type[]" && arg.Value is IList<CAArgument> typeArr)
                    {
                        spec.HasArgTypes = true;
                        spec.ArgTypes.Clear();
                        foreach (var elem in typeArr)
                        {
                            var esig = elem.Value as TypeSig ?? (elem.Value is CAArgument inner ? inner.Value as TypeSig : null);
                            spec.ArgTypes.Add(FormatArgTypeSig(esig));
                        }
                    }
                    else if (argTypeName == "HarmonyLib.ArgumentType[]" && arg.Value is IList<CAArgument> varArr)
                    {
                        spec.ArgVariations.Clear();
                        foreach (var elem in varArr)
                        {
                            var rawV = elem.Value is CAArgument inner ? inner.Value : elem.Value;
                            spec.ArgVariations.Add(rawV is int iv ? MapArgVariation(iv) : "value");
                        }
                    }
                }
            }

            foreach (var na in ca.NamedArguments)
            {
                if (na.Name == "declaringType" && na.Value is TypeSig ts)
                {
                    var (a, t) = UnwrapTypeSig(ts);
                    if (t != null) { spec.TargetAssembly = a; spec.TargetType = t; }
                }
                else if (na.Name == "methodName")
                {
                    var s = ReadStringArg(na.Value);
                    if (s != null) spec.MemberName = s;
                }
                else if (na.Name == "methodType" && na.Value is int mt)
                {
                    spec.MemberKind = MapMethodType(mt);
                }
                else if (na.Name == "argumentTypes" && na.Value is IList<CAArgument> typeArr)
                {
                    spec.HasArgTypes = true;
                    spec.ArgTypes.Clear();
                    foreach (var elem in typeArr)
                    {
                        var esig = elem.Value as TypeSig ?? (elem.Value is CAArgument inner ? inner.Value as TypeSig : null);
                        spec.ArgTypes.Add(FormatArgTypeSig(esig));
                    }
                }
                else if (na.Name == "argumentVariations" && na.Value is IList<CAArgument> varArr)
                {
                    spec.ArgVariations.Clear();
                    foreach (var elem in varArr)
                    {
                        var rawV = elem.Value is CAArgument inner ? inner.Value : elem.Value;
                        spec.ArgVariations.Add(rawV is int iv ? MapArgVariation(iv) : "value");
                    }
                }
            }
        }
    }

    static void ReadOrderingAttributes(IEnumerable<CustomAttribute> attrs, ref int? priority, List<string> before, List<string> after, ref string? category)
    {
        foreach (var ca in attrs)
        {
            switch (ca.TypeFullName)
            {
                case "HarmonyLib.HarmonyPriority":
                    if (ca.ConstructorArguments.Count >= 1 && ca.ConstructorArguments[0].Value is int p)
                        priority = p;
                    break;
                case "HarmonyLib.HarmonyBefore":
                    if (ca.ConstructorArguments.Count >= 1)
                        before.AddRange(ReadStringArray(ca.ConstructorArguments[0].Value));
                    break;
                case "HarmonyLib.HarmonyAfter":
                    if (ca.ConstructorArguments.Count >= 1)
                        after.AddRange(ReadStringArray(ca.ConstructorArguments[0].Value));
                    break;
                case "HarmonyLib.HarmonyPatchCategory":
                    if (ca.ConstructorArguments.Count >= 1)
                        category = ReadStringArg(ca.ConstructorArguments[0].Value) ?? category;
                    break;
            }
        }
    }

    static Dictionary<string, (string? origName, int? origIndex)> ReadHarmonyArgMappings(IEnumerable<CustomAttribute> attrs)
    {
        var map = new Dictionary<string, (string? origName, int? origIndex)>(StringComparer.Ordinal);
        foreach (var ca in attrs)
        {
            if (ca.TypeFullName != "HarmonyLib.HarmonyArgument") continue;
            var cargs = ca.ConstructorArguments;
            if (cargs.Count == 2)
            {
                string? newName = ReadStringArg(cargs[1].Value);
                if (string.IsNullOrEmpty(newName)) continue;
                if (cargs[0].Type.FullName == "System.Int32" && cargs[0].Value is int idx)
                    map[newName] = (null, idx);
                else if (ReadStringArg(cargs[0].Value) is { } orig)
                    map[newName] = (orig, null);
            }
        }
        return map;
    }

    static bool CanMethodReturnFalse(MethodDef m)
    {
        if (m.ReturnType.FullName != "System.Boolean") return false;
        if (!m.HasBody || !m.Body.HasInstructions) return true;
        var ins = m.Body.Instructions;
        // A pure observation prefix typically ends with `ldc.i4.1; ret` and has no `ldc.i4.0` or bool calls/loads.
        bool sawZero = false;
        bool nonConstReturn = false;
        for (int i = 0; i < ins.Count; i++)
        {
            var op = ins[i].OpCode;
            if (op == OpCodes.Ldc_I4_0 || (op == OpCodes.Ldc_I4_S && ins[i].Operand is sbyte sb && sb == 0) ||
                (op == OpCodes.Ldc_I4 && ins[i].Operand is int iv && iv == 0))
            {
                sawZero = true;
            }
            if (op == OpCodes.Ret && i > 0)
            {
                var prev = ins[i - 1].OpCode;
                if (prev != OpCodes.Ldc_I4_1)
                    nonConstReturn = true;
            }
        }
        return sawZero || nonConstReturn;
    }

    var harmonyIds = new HashSet<string>(StringComparer.Ordinal);
    var patches = new List<object>();
    var dynamicPatches = new List<object>();
    var manualPatches = new List<object>();

    foreach (var type in mod.GetTypes())
    {
        // Scan all methods for new Harmony("id") and manual Harmony.Patch(...) calls.
        foreach (var m in type.Methods)
        {
            if (!m.HasBody || !m.Body.HasInstructions) continue;
            var ins = m.Body.Instructions;
            string? prevStr = null;
            int sinceStr = 99;
            for (int i = 0; i < ins.Count; i++)
            {
                sinceStr++;
                if (ins[i].OpCode == OpCodes.Ldstr && ins[i].Operand is string s)
                {
                    prevStr = s;
                    sinceStr = 0;
                    continue;
                }
                if (ins[i].OpCode == OpCodes.Newobj && ins[i].Operand is IMethod ctor &&
                    ctor.DeclaringType?.FullName == "HarmonyLib.Harmony" && ctor.Name == ".ctor" &&
                    prevStr != null && sinceStr <= 2)
                {
                    harmonyIds.Add(prevStr);
                }
                else if ((ins[i].OpCode == OpCodes.Call || ins[i].OpCode == OpCodes.Callvirt) &&
                         ins[i].Operand is IMethod callee &&
                         callee.Name == "Patch" &&
                         callee.DeclaringType?.FullName is "HarmonyLib.Harmony" or "HarmonyLib.PatchProcessor")
                {
                    manualPatches.Add(new
                    {
                        callerType = type.FullName,
                        callerMethod = m.FullName,
                        token = m.MDToken.ToString()
                    });
                }
            }
        }

        bool classHasPatchAttr = type.CustomAttributes.Any(a =>
            a.TypeFullName is "HarmonyLib.HarmonyPatch" or "HarmonyLib.HarmonyPatchAll");
        bool anyMethodHasHarmonyAttr = type.Methods.Any(m => m.CustomAttributes.Any(a =>
            a.TypeFullName is "HarmonyLib.HarmonyPatch" or "HarmonyLib.HarmonyPrefix" or "HarmonyLib.HarmonyPostfix"
            or "HarmonyLib.HarmonyTranspiler" or "HarmonyLib.HarmonyFinalizer" or "HarmonyLib.HarmonyReversePatch"
            or "HarmonyLib.HarmonyTargetMethod" or "HarmonyLib.HarmonyTargetMethods"));

        if (!classHasPatchAttr && !anyMethodHasHarmonyAttr) continue;

        var classSpec = new PatchTargetSpec();
        ApplyPatchAttributes(type.CustomAttributes, classSpec);
        int? classPriority = null;
        var classBefore = new List<string>();
        var classAfter = new List<string>();
        string? classCategory = null;
        ReadOrderingAttributes(type.CustomAttributes, ref classPriority, classBefore, classAfter, ref classCategory);

        bool hasTargetMethod = type.Methods.Any(m =>
            m.Name == "TargetMethod" || m.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyTargetMethod"));
        bool hasTargetMethods = type.Methods.Any(m =>
            m.Name == "TargetMethods" || m.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyTargetMethods"));
        bool hasPrepare = type.Methods.Any(m =>
            m.Name == "Prepare" || m.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyPrepare"));
        bool isPatchAllClass = type.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyPatchAll");

        var patchMethods = new List<(MethodDef method, List<string> kinds)>();
        foreach (var m in type.Methods)
        {
            if (m.IsConstructor) continue;
            var kinds = new List<string>();
            foreach (var ca in m.CustomAttributes)
            {
                switch (ca.TypeFullName)
                {
                    case "HarmonyLib.HarmonyPrefix": kinds.Add("prefix"); break;
                    case "HarmonyLib.HarmonyPostfix": kinds.Add("postfix"); break;
                    case "HarmonyLib.HarmonyTranspiler": kinds.Add("transpiler"); break;
                    case "HarmonyLib.HarmonyFinalizer": kinds.Add("finalizer"); break;
                    case "HarmonyLib.HarmonyReversePatch": kinds.Add("reverse"); break;
                }
            }
            if (kinds.Count == 0 && (classHasPatchAttr || m.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyPatch")))
            {
                switch (m.Name.String)
                {
                    case "Prefix": kinds.Add("prefix"); break;
                    case "Postfix": kinds.Add("postfix"); break;
                    case "Transpiler": kinds.Add("transpiler"); break;
                    case "Finalizer": kinds.Add("finalizer"); break;
                    case "ReversePatch": kinds.Add("reverse"); break;
                }
            }
            if (kinds.Count > 0)
                patchMethods.Add((m, kinds.Distinct(StringComparer.Ordinal).ToList()));
        }

        if (patchMethods.Count == 0 && (hasTargetMethod || hasTargetMethods))
        {
            dynamicPatches.Add(new
            {
                patchClass = type.FullName,
                patchMethod = (string?)null,
                token = type.MDToken.ToString(),
                patchKinds = Array.Empty<string>(),
                reason = hasTargetMethods ? "TargetMethods" : "TargetMethod",
                targetTypeHint = classSpec.TargetType,
                memberNameHint = classSpec.MemberName,
                priority = classPriority ?? 400,
                before = classBefore.Distinct(StringComparer.Ordinal).ToArray(),
                after = classAfter.Distinct(StringComparer.Ordinal).ToArray(),
                category = classCategory,
                hasPrepare
            });
            continue;
        }

        foreach (var (m, kinds) in patchMethods)
        {
            var spec = classSpec.Clone();
            ApplyPatchAttributes(m.CustomAttributes, spec);
            int? mPriority = classPriority;
            var mBefore = new List<string>(classBefore);
            var mAfter = new List<string>(classAfter);
            string? mCategory = classCategory;
            ReadOrderingAttributes(m.CustomAttributes, ref mPriority, mBefore, mAfter, ref mCategory);

            bool methodOverridesTarget = m.CustomAttributes.Any(a => a.TypeFullName == "HarmonyLib.HarmonyPatch");
            string? effectiveMember = spec.MemberKind == "ctor" ? ".ctor"
                : spec.MemberKind == "cctor" ? ".cctor"
                : spec.MemberName;

            if ((hasTargetMethod || hasTargetMethods) && !methodOverridesTarget)
            {
                dynamicPatches.Add(new
                {
                    patchClass = type.FullName,
                    patchMethod = m.Name.String,
                    token = m.MDToken.ToString(),
                    patchKinds = kinds,
                    reason = hasTargetMethods ? "TargetMethods" : "TargetMethod",
                    targetTypeHint = spec.TargetType,
                    memberNameHint = effectiveMember,
                    priority = mPriority ?? 400,
                    before = mBefore.Distinct(StringComparer.Ordinal).ToArray(),
                    after = mAfter.Distinct(StringComparer.Ordinal).ToArray(),
                    category = mCategory,
                    hasPrepare
                });
                continue;
            }

            if (isPatchAllClass && string.IsNullOrEmpty(effectiveMember))
            {
                dynamicPatches.Add(new
                {
                    patchClass = type.FullName,
                    patchMethod = m.Name.String,
                    token = m.MDToken.ToString(),
                    patchKinds = kinds,
                    reason = "HarmonyPatchAll",
                    targetTypeHint = spec.TargetType,
                    memberNameHint = (string?)null,
                    priority = mPriority ?? 400,
                    before = mBefore.Distinct(StringComparer.Ordinal).ToArray(),
                    after = mAfter.Distinct(StringComparer.Ordinal).ToArray(),
                    category = mCategory,
                    hasPrepare
                });
                continue;
            }

            if (string.IsNullOrEmpty(spec.TargetType) || string.IsNullOrEmpty(effectiveMember))
            {
                dynamicPatches.Add(new
                {
                    patchClass = type.FullName,
                    patchMethod = m.Name.String,
                    token = m.MDToken.ToString(),
                    patchKinds = kinds,
                    reason = "unresolved_attribute_target",
                    targetTypeHint = spec.TargetType,
                    memberNameHint = effectiveMember,
                    priority = mPriority ?? 400,
                    before = mBefore.Distinct(StringComparer.Ordinal).ToArray(),
                    after = mAfter.Distinct(StringComparer.Ordinal).ToArray(),
                    category = mCategory,
                    hasPrepare
                });
                continue;
            }

            // Extract injected parameters for lost-argument and interference analysis.
            var methodArgMap = ReadHarmonyArgMappings(m.CustomAttributes);
            var injections = new List<object>();
            bool hasRunOriginalRef = false;
            bool modifiesResult = false;
            if (kinds.Contains("postfix") && m.ReturnType.FullName != "System.Void")
                modifiesResult = true;

            bool isPassthroughPostfix = kinds.Contains("postfix") && m.ReturnType.FullName != "System.Void";
            var visibleParams = m.Parameters.Where(p => !p.IsHiddenThisParameter).ToList();
            for (int pIdx = 0; pIdx < visibleParams.Count; pIdx++)
            {
                var p = visibleParams[pIdx];
                if (kinds.Contains("reverse") && kinds.Count == 1)
                    continue; // ReversePatch defines its own caller stub signature.

                string pName = p.Name ?? "";
                string pType = p.Type.FullName;
                string pBaseType = pType.TrimEnd('&');
                bool isByRef = p.Type.IsByRef;

                // Harmony 2 pass-through postfix: non-void Postfix receives current return value in its first matching parameter regardless of name.
                if (isPassthroughPostfix && pIdx == 0 && !isByRef && pType == m.ReturnType.FullName &&
                    !pName.StartsWith("__", StringComparison.Ordinal))
                {
                    injections.Add(new { kind = "passthrough_result", paramName = pName, targetName = "__result", type = pType, isByRef = false });
                    continue;
                }

                // Harmony 2 injects MethodBase, Transpiler CodeInstruction/ILGenerator, and Finalizer Exception by parameter TYPE regardless of name.
                if (pBaseType == "System.Reflection.MethodBase" ||
                    (kinds.Contains("transpiler") && (pBaseType == "System.Reflection.Emit.ILGenerator" ||
                        pBaseType == "System.Collections.Generic.IEnumerable`1<HarmonyLib.CodeInstruction>")) ||
                    (kinds.Contains("finalizer") && (pBaseType == "System.Exception" || pBaseType.EndsWith("Exception", StringComparison.Ordinal))))
                {
                    injections.Add(new { kind = "special_by_type", paramName = pName, targetName = pBaseType, type = pType, isByRef });
                    continue;
                }

                string? mappedName = null;
                int? mappedIndex = null;

                if (p.ParamDef != null)
                {
                    foreach (var pca in p.ParamDef.CustomAttributes)
                    {
                        if (pca.TypeFullName != "HarmonyLib.HarmonyArgument") continue;
                        if (pca.ConstructorArguments.Count >= 1)
                        {
                            var a0 = pca.ConstructorArguments[0];
                            if (a0.Type.FullName == "System.Int32" && a0.Value is int idx)
                                mappedIndex = idx;
                            else if (ReadStringArg(a0.Value) is { } orig)
                                mappedName = orig;
                        }
                    }
                }
                if (mappedName == null && mappedIndex == null && methodArgMap.TryGetValue(pName, out var mm))
                {
                    mappedName = mm.origName;
                    mappedIndex = mm.origIndex;
                }

                if (mappedIndex.HasValue)
                {
                    injections.Add(new { kind = "arg_index", paramName = pName, index = mappedIndex.Value, type = pType, isByRef });
                    continue;
                }
                string effectiveName = mappedName ?? pName;
                if (effectiveName.StartsWith("___", StringComparison.Ordinal) && effectiveName.Length > 3)
                {
                    injections.Add(new { kind = "field", paramName = pName, targetName = effectiveName[3..], type = pType, isByRef });
                }
                else if (effectiveName.StartsWith("__", StringComparison.Ordinal))
                {
                    if (effectiveName == "__result" && isByRef) modifiesResult = true;
                    if (effectiveName == "__resultRef") modifiesResult = true;
                    if (effectiveName == "__runOriginal" && isByRef) hasRunOriginalRef = true;
                    if (int.TryParse(effectiveName.AsSpan(2), out int posIdx) && posIdx >= 0)
                        injections.Add(new { kind = "arg_index", paramName = pName, index = posIdx, type = pType, isByRef });
                    else
                        injections.Add(new { kind = "special", paramName = pName, targetName = effectiveName, type = pType, isByRef });
                }
                else if (!string.IsNullOrEmpty(effectiveName))
                {
                    injections.Add(new { kind = "arg_name", paramName = pName, targetName = effectiveName, type = pType, isByRef });
                }
            }

            bool returnsBool = m.ReturnType.FullName == "System.Boolean";
            bool canSkipOriginal = kinds.Contains("prefix") && (hasRunOriginalRef || CanMethodReturnFalse(m));

            patches.Add(new
            {
                patchClass = type.FullName,
                patchMethod = m.Name.String,
                fullPatchMethod = m.FullName,
                token = m.MDToken.ToString(),
                patchKinds = kinds,
                targetAssembly = spec.TargetAssembly,
                targetType = spec.TargetType,
                memberName = effectiveMember,
                memberKind = spec.MemberKind,
                hasArgumentTypes = spec.HasArgTypes,
                argumentTypes = spec.ArgTypes,
                argumentVariations = spec.ArgVariations,
                priority = mPriority ?? 400,
                before = mBefore.Distinct(StringComparer.Ordinal).ToArray(),
                after = mAfter.Distinct(StringComparer.Ordinal).ToArray(),
                category = mCategory,
                hasPrepare,
                returnsBool,
                canSkipOriginal,
                modifiesResult,
                rewritesIl = kinds.Contains("transpiler"),
                injections
            });
        }
    }

    return new
    {
        assembly = mod.Assembly?.FullName ?? mod.Name.String,
        assemblyName = mod.Assembly?.Name.String ?? mod.Name.String,
        assemblyVersion = mod.Assembly?.Version?.ToString(),
        mvid,
        sha256,
        harmonyIds = harmonyIds.OrderBy(s => s, StringComparer.Ordinal).ToArray(),
        patches,
        dynamicPatches,
        manualPatches
    };
}

sealed class PatchTargetSpec
{
    public string? TargetAssembly;
    public string? TargetType;
    public string? MemberName;
    public string MemberKind = "method";
    public bool HasArgTypes;
    public List<string> ArgTypes = new();
    public List<string> ArgVariations = new();

    public PatchTargetSpec Clone() => new()
    {
        TargetAssembly = TargetAssembly,
        TargetType = TargetType,
        MemberName = MemberName,
        MemberKind = MemberKind,
        HasArgTypes = HasArgTypes,
        ArgTypes = new List<string>(ArgTypes),
        ArgVariations = new List<string>(ArgVariations)
    };
}
