using dnlib.DotNet;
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
                parent = type.BaseType?.FullName, parentType = type.BaseType?.ScopeType?.FullName, parentAssembly = type.BaseType?.DefinitionAssembly?.FullName,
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
