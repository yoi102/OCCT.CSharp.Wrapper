using System.Collections.Immutable;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;

// Read metadata as data. Never Assembly.Load, execute initializers or invoke P/Invoke.
string? requiredFramework = null;
int argIndex = 0;
if (args.Length >= 2 && args[0] == "--framework")
{
    requiredFramework = args[1];
    argIndex = 2;
}
if (args.Length - argIndex < 2)
    throw new ArgumentException("Usage: ManagedContract [--framework <tfm>] <new-report.json> <assembly.dll> [...]");
string[] allowedTargetFrameworks = requiredFramework is null
    ? [".NETCoreApp,Version=v6.0", ".NETCoreApp,Version=v7.0", ".NETCoreApp,Version=v8.0", ".NETCoreApp,Version=v9.0", ".NETCoreApp,Version=v10.0", ".NETCoreApp,Version=v11.0", ".NETStandard,Version=v2.0"]
    : [requiredFramework switch
    {
        "net6.0" => ".NETCoreApp,Version=v6.0",
        "net7.0" => ".NETCoreApp,Version=v7.0",
        "net8.0" => ".NETCoreApp,Version=v8.0",
        "net9.0" => ".NETCoreApp,Version=v9.0",
        "net10.0" => ".NETCoreApp,Version=v10.0",
        "net11.0" => ".NETCoreApp,Version=v11.0",
        "netstandard2.0" => ".NETStandard,Version=v2.0",
        _ => throw new ArgumentException("Unsupported --framework value: " + requiredFramework),
    }];
string output = Path.GetFullPath(args[argIndex]);
if (File.Exists(output)) throw new IOException("Use a new contract report path.");
var assemblies = new SortedDictionary<string, object>(StringComparer.Ordinal);
foreach (string input in args.Skip(argIndex + 1))
{
    string path = Path.GetFullPath(input);
    using FileStream stream = File.OpenRead(path);
    string hash = Convert.ToHexString(SHA256.HashData(stream));
    stream.Position = 0;
    using var pe = new PEReader(stream);
    if (!pe.HasMetadata || pe.PEHeaders.CorHeader is not { } cor || (cor.Flags & CorFlags.ILOnly) == 0
        || (cor.Flags & (CorFlags.Requires32Bit | CorFlags.Prefers32Bit)) != 0)
        throw new BadImageFormatException("Expected a platform-neutral IL wrapper assembly.", path);
    MetadataReader reader = pe.GetMetadataReader();
    if (!reader.IsAssembly) throw new BadImageFormatException("Expected an assembly, not a netmodule.", path);
    var contract = new Contract(reader, allowedTargetFrameworks);
    AssemblyDefinition definition = reader.GetAssemblyDefinition();
    string name = reader.GetString(definition.Name);
    var rows = contract.Read();
    if (!assemblies.TryAdd(name, new { path, sha256 = hash, name, version = definition.Version.ToString(), target_framework = contract.ObservedTargetFramework, rows,
        binding_evidence = BindingEvidence.Read(pe, reader, contract.Member) }))
        throw new InvalidOperationException("Duplicate assembly identity: " + name);
}
Directory.CreateDirectory(Path.GetDirectoryName(output)!);
using (var stream = new FileStream(output, FileMode.CreateNew, FileAccess.Write, FileShare.Read))
    JsonSerializer.Serialize(stream, new { schema_version = 1, status = "metadata_read_only", assemblies,
        scope = "Contract rows: all signatures, constants, attributes, layout, references and P/Invoke; no MVID/debug/IL equality. Separate binding_evidence records attributed compiled methods and reachable PInvoke calls from decoded IL; it is not runtime coverage.",
        runtime = "not_run" }, new JsonSerializerOptions { WriteIndented = true });
return 0;

internal sealed class Contract(MetadataReader reader, string[] allowedTargetFrameworks) : ISignatureTypeProvider<string, object?>
{
    private readonly SortedDictionary<string, string> rows = new(StringComparer.Ordinal);
    internal string? ObservedTargetFramework { get; private set; }
    private static string Json(object value) => JsonSerializer.Serialize(value);
    private string Blob(BlobHandle handle) => handle.IsNil ? "" : Convert.ToHexString(reader.GetBlobBytes(handle));
    private string Text(StringHandle handle) => reader.GetString(handle);
    private static string Typed(string name, byte kind) => kind == 0 ? name : "kind" + kind + ":" + name;
    private static string Signature(MethodSignature<string> signature) =>
        $"{signature.Header.RawValue}:{signature.GenericParameterCount}:{signature.RequiredParameterCount}:{signature.ReturnType}({string.Join(",", signature.ParameterTypes)})";

    internal SortedDictionary<string, string> Read()
    {
        var assembly = reader.GetAssemblyDefinition();
        var attributes = Attributes(assembly.GetCustomAttributes());
        string? observedFramework = null;
        foreach (var handle in assembly.GetCustomAttributes())
        {
            var attribute = reader.GetCustomAttribute(handle);
            if (!Member(attribute.Constructor).Contains("System.Runtime.Versioning.TargetFrameworkAttribute::.ctor", StringComparison.Ordinal)) continue;
            var value = reader.GetBlobReader(attribute.Value);
            if (value.ReadUInt16() == 1)
                observedFramework = value.ReadSerializedString();
        }
        if (observedFramework is null || !allowedTargetFrameworks.Contains(observedFramework, StringComparer.Ordinal))
            throw new InvalidOperationException($"Unsupported wrapper assembly target framework {observedFramework ?? "<missing>"}; admitted: {string.Join(", ", allowedTargetFrameworks)}.");
        ObservedTargetFramework = observedFramework;
        rows.Add("Assembly", Json(new { name = Text(assembly.Name), version = assembly.Version.ToString(), culture = Text(assembly.Culture),
            flags = (int)assembly.Flags, public_key = Blob(assembly.PublicKey), attributes }));
        // The wrapper currently uses external OCCT resources, not embedded managed
        // resources. Do not silently compare just names of a new embedded payload.
        if (reader.ManifestResources.Count != 0 || reader.AssemblyFiles.Count != 0 || reader.ExportedTypes.Count != 0)
            throw new InvalidOperationException("Embedded resources, multifile assemblies and type forwarders require an explicit contract rule.");
        foreach (var handle in reader.AssemblyReferences)
        {
            var reference = reader.GetAssemblyReference(handle);
            rows.Add("AssemblyReference|" + Text(reference.Name), Json(new { version = reference.Version.ToString(), culture = Text(reference.Culture),
                flags = (int)reference.Flags, key = Blob(reference.PublicKeyOrToken), attributes = Attributes(reference.GetCustomAttributes()) }));
        }
        foreach (var handle in reader.TypeDefinitions)
        {
            var type = reader.GetTypeDefinition(handle);
            string name = Type(handle);
            var layout = type.GetLayout();
            rows.Add("Type|" + name, Json(new { flags = (int)type.Attributes, base_type = Type(type.BaseType),
                interfaces = type.GetInterfaceImplementations().Select(item => Type(reader.GetInterfaceImplementation(item).Interface)).Order(StringComparer.Ordinal).ToArray(),
                packing = layout.PackingSize, size = layout.Size, generics = Generics(type.GetGenericParameters()), attributes = Attributes(type.GetCustomAttributes()) }));
            foreach (var methodHandle in type.GetMethods())
            {
                var method = reader.GetMethodDefinition(methodHandle);
                var import = method.GetImport();
                var parameters = method.GetParameters().Select(parameterHandle =>
                {
                    var parameter = reader.GetParameter(parameterHandle);
                    return new { sequence = parameter.SequenceNumber, name = Text(parameter.Name), flags = (int)parameter.Attributes,
                        constant = Constant(parameter.GetDefaultValue()), marshal = Blob(parameter.GetMarshallingDescriptor()), attributes = Attributes(parameter.GetCustomAttributes()) };
                }).OrderBy(item => item.sequence).ToArray();
                rows.Add("Method|" + Member(methodHandle), Json(new { flags = (int)method.Attributes, implementation = (int)method.ImplAttributes,
                    parameters, generics = Generics(method.GetGenericParameters()), attributes = Attributes(method.GetCustomAttributes()),
                    import = import.Module.IsNil ? null : new { library = Text(reader.GetModuleReference(import.Module).Name), entry_point = Text(import.Name), flags = (int)import.Attributes } }));
            }
            foreach (var fieldHandle in type.GetFields())
            {
                var field = reader.GetFieldDefinition(fieldHandle);
                if (field.GetRelativeVirtualAddress() != 0)
                    throw new InvalidOperationException("Static field data needs an explicit payload comparison: " + name + "::" + Text(field.Name));
                rows.Add("Field|" + name + "::" + Text(field.Name), Json(new { type = field.DecodeSignature(this, null), flags = (int)field.Attributes,
                    constant = Constant(field.GetDefaultValue()), marshal = Blob(field.GetMarshallingDescriptor()), offset = field.GetOffset(), attributes = Attributes(field.GetCustomAttributes()) }));
            }
            foreach (var propertyHandle in type.GetProperties())
            {
                var property = reader.GetPropertyDefinition(propertyHandle);
                var accessors = property.GetAccessors();
                string signature = Signature(property.DecodeSignature(this, null));
                rows.Add("Property|" + name + "::" + Text(property.Name) + "|" + signature, Json(new { flags = (int)property.Attributes,
                    constant = Constant(property.GetDefaultValue()), getter = Member(accessors.Getter), setter = Member(accessors.Setter),
                    others = accessors.Others.Select(item => Member(item)).Order(StringComparer.Ordinal).ToArray(), attributes = Attributes(property.GetCustomAttributes()) }));
            }
            foreach (var eventHandle in type.GetEvents())
            {
                var item = reader.GetEventDefinition(eventHandle);
                var accessors = item.GetAccessors();
                rows.Add("Event|" + name + "::" + Text(item.Name), Json(new { type = Type(item.Type), flags = (int)item.Attributes,
                    adder = Member(accessors.Adder), remover = Member(accessors.Remover), raiser = Member(accessors.Raiser),
                    others = accessors.Others.Select(method => Member(method)).Order(StringComparer.Ordinal).ToArray(), attributes = Attributes(item.GetCustomAttributes()) }));
            }
            foreach (var implementationHandle in type.GetMethodImplementations())
            {
                var implementation = reader.GetMethodImplementation(implementationHandle);
                rows.Add("MethodImplementation|" + name + "|" + Member(implementation.MethodDeclaration), Member(implementation.MethodBody));
            }
        }
        return rows;
    }

    private object? Constant(ConstantHandle handle)
    {
        if (handle.IsNil) return null;
        var value = reader.GetConstant(handle);
        return new { type = (int)value.TypeCode, bytes = Blob(value.Value) };
    }
    private string[] Attributes(CustomAttributeHandleCollection handles) => handles.Select(handle =>
    {
        var attribute = reader.GetCustomAttribute(handle);
        return Member(attribute.Constructor) + "=" + Blob(attribute.Value);
    }).Order(StringComparer.Ordinal).ToArray();
    private object[] Generics(GenericParameterHandleCollection handles) => handles.Select(handle =>
    {
        var parameter = reader.GetGenericParameter(handle);
        return new { index = parameter.Index, name = Text(parameter.Name), flags = (int)parameter.Attributes,
            constraints = parameter.GetConstraints().Select(item => Type(reader.GetGenericParameterConstraint(item).Type)).Order(StringComparer.Ordinal).ToArray(),
            attributes = Attributes(parameter.GetCustomAttributes()) };
    }).OrderBy(item => item.index).Cast<object>().ToArray();

    internal string Member(EntityHandle handle)
    {
        if (handle.IsNil) return "";
        if (handle.Kind == HandleKind.MethodDefinition)
        {
            var method = reader.GetMethodDefinition((MethodDefinitionHandle)handle);
            return Type(method.GetDeclaringType()) + "::" + Text(method.Name) + "|" + Signature(method.DecodeSignature(this, null));
        }
        if (handle.Kind == HandleKind.MemberReference)
        {
            var member = reader.GetMemberReference((MemberReferenceHandle)handle);
            return Type(member.Parent) + "::" + Text(member.Name) + "|" + Signature(member.DecodeMethodSignature(this, null));
        }
        throw new InvalidOperationException("Unsupported member handle in contract: " + handle.Kind);
    }
    private string Type(EntityHandle handle)
    {
        if (handle.IsNil) return "";
        return handle.Kind switch
        {
            HandleKind.TypeDefinition => GetTypeFromDefinition(reader, (TypeDefinitionHandle)handle, 0),
            HandleKind.TypeReference => GetTypeFromReference(reader, (TypeReferenceHandle)handle, 0),
            HandleKind.TypeSpecification => GetTypeFromSpecification(reader, null, (TypeSpecificationHandle)handle, 0),
            _ => throw new InvalidOperationException("Unsupported type handle in contract: " + handle.Kind),
        };
    }
    public string GetTypeFromDefinition(MetadataReader _, TypeDefinitionHandle handle, byte rawTypeKind)
    {
        var type = reader.GetTypeDefinition(handle);
        var declaring = type.GetDeclaringType();
        return Typed(declaring.IsNil ? (type.Namespace.IsNil ? "" : Text(type.Namespace) + ".") + Text(type.Name) : Type(declaring) + "+" + Text(type.Name), rawTypeKind);
    }
    public string GetTypeFromReference(MetadataReader _, TypeReferenceHandle handle, byte rawTypeKind)
    {
        var type = reader.GetTypeReference(handle);
        if (type.ResolutionScope.Kind == HandleKind.TypeReference) return Typed(Type(type.ResolutionScope) + "+" + Text(type.Name), rawTypeKind);
        string scope = type.ResolutionScope.Kind switch
        {
            HandleKind.AssemblyReference => Text(reader.GetAssemblyReference((AssemblyReferenceHandle)type.ResolutionScope).Name),
            HandleKind.ModuleDefinition => Text(reader.GetModuleDefinition().Name),
            HandleKind.ModuleReference => Text(reader.GetModuleReference((ModuleReferenceHandle)type.ResolutionScope).Name),
            _ => throw new InvalidOperationException("Unsupported type resolution scope."),
        };
        return Typed("[" + scope + "]" + (type.Namespace.IsNil ? "" : Text(type.Namespace) + ".") + Text(type.Name), rawTypeKind);
    }
    public string GetTypeFromSpecification(MetadataReader _, object? context, TypeSpecificationHandle handle, byte rawTypeKind) => reader.GetTypeSpecification(handle).DecodeSignature(this, context);
    public string GetPrimitiveType(PrimitiveTypeCode typeCode) => typeCode.ToString();
    public string GetArrayType(string elementType, ArrayShape shape) => elementType + "[rank=" + shape.Rank + ";sizes=" + string.Join(",", shape.Sizes) + ";lower=" + string.Join(",", shape.LowerBounds) + "]";
    public string GetByReferenceType(string elementType) => elementType + "&";
    public string GetPointerType(string elementType) => elementType + "*";
    public string GetSZArrayType(string elementType) => elementType + "[]";
    public string GetPinnedType(string elementType) => "pinned(" + elementType + ")";
    public string GetModifiedType(string modifier, string unmodifiedType, bool isRequired) => (isRequired ? "modreq(" : "modopt(") + modifier + ")" + unmodifiedType;
    public string GetGenericInstantiation(string genericType, ImmutableArray<string> typeArguments) => genericType + "<" + string.Join(",", typeArguments) + ">";
    public string GetGenericMethodParameter(object? context, int index) => "!!" + index;
    public string GetGenericTypeParameter(object? context, int index) => "!" + index;
    public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr(" + Signature(signature) + ")";
}
