using System.Buffers.Binary;
using System.Reflection;
using System.Reflection.Emit;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;

// This evidence is separate from Contract.rows: IL offsets/tokens are build
// details and must not affect the cross-RID API contract comparison.
internal static class BindingEvidence
{
    private static readonly Dictionary<ushort, OpCode> Codes = typeof(OpCodes)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Where(field => field.FieldType == typeof(OpCode))
        .Select(field => (OpCode)field.GetValue(null)!)
        .ToDictionary(code => unchecked((ushort)code.Value));

    private sealed record Import(string method, string library, string entry_point);
    private sealed record Binding(string binding_id, string method, bool @public, Import[] imports);

    internal static object[] Read(PEReader pe, MetadataReader reader, Func<EntityHandle, string> member)
    {
        var imports = new Dictionary<MethodDefinitionHandle, Import>();
        var calls = new Dictionary<MethodDefinitionHandle, HashSet<MethodDefinitionHandle>>();
        var tagged = new List<(MethodDefinitionHandle Handle, string Id)>();
        var taggedMethods = new HashSet<MethodDefinitionHandle>();
        // Calls emitted by SWIG are normally MethodDef tokens; resolve a local
        // MemberRef as well, using the complete signature rather than a name.
        var local = reader.MethodDefinitions.ToDictionary(handle => member(handle), handle => handle, StringComparer.Ordinal);
        foreach (var handle in reader.MethodDefinitions)
        {
            MethodDefinition method = reader.GetMethodDefinition(handle);
            MethodImport import = method.GetImport();
            if (!import.Module.IsNil)
                imports.Add(handle, new Import(member(handle), reader.GetString(reader.GetModuleReference(import.Module).Name), reader.GetString(import.Name)));
            foreach (var attributeHandle in method.GetCustomAttributes())
            {
                var attribute = reader.GetCustomAttribute(attributeHandle);
                string constructor = member(attribute.Constructor);
                if (!constructor.StartsWith("OCCT.Diagnostics.BindingMemberAttribute::.ctor|", StringComparison.Ordinal)
                    && !constructor.StartsWith("[OCCT.Wrapper.Foundation]OCCT.Diagnostics.BindingMemberAttribute::.ctor|", StringComparison.Ordinal)) continue;
                var value = reader.GetBlobReader(attribute.Value);
                if (value.ReadUInt16() != 1) throw new BadImageFormatException("Invalid binding attribute prolog.");
                string? id = value.ReadSerializedString();
                if (id is null || id.Length != 66 || !id.StartsWith("b_", StringComparison.Ordinal)
                    || id.AsSpan(2).ContainsAnyExcept("0123456789abcdef".AsSpan())
                    || value.ReadUInt16() != 0 || value.RemainingBytes != 0)
                    throw new BadImageFormatException("Invalid binding attribute ID or payload.");
                if (!taggedMethods.Add(handle)) throw new BadImageFormatException("Duplicate binding attribute on a method.");
                tagged.Add((handle, id));
            }
            var edges = new HashSet<MethodDefinitionHandle>();
            if (method.RelativeVirtualAddress != 0)
            {
                byte[] il = pe.GetMethodBody(method.RelativeVirtualAddress).GetILBytes()
                    ?? throw new BadImageFormatException("Method has no IL body.");
                foreach (int token in CallTokens(il))
                {
                    EntityHandle target = MetadataTokens.EntityHandle(token);
                    if (target.Kind == HandleKind.MethodSpecification)
                        target = reader.GetMethodSpecification((MethodSpecificationHandle)target).Method;
                    if (target.Kind == HandleKind.MethodDefinition)
                        edges.Add((MethodDefinitionHandle)target);
                    else if (target.Kind == HandleKind.MemberReference)
                    {
                        var reference = reader.GetMemberReference((MemberReferenceHandle)target);
                        // External calls cannot lead to a module's internal SWIG
                        // intermediary. Do not execute or resolve dependencies.
                        if (reference.Parent.Kind == HandleKind.TypeDefinition && local.TryGetValue(member(target), out var resolved))
                            edges.Add(resolved);
                    }
                    else throw new BadImageFormatException("Unsupported IL method token.");
                }
            }
            calls.Add(handle, edges);
        }
        return tagged.Select(item =>
        {
            var visited = new HashSet<MethodDefinitionHandle>();
            var pending = new Stack<MethodDefinitionHandle>();
            pending.Push(item.Handle);
            while (pending.TryPop(out var current))
            {
                if (!visited.Add(current)) continue;
                if (!calls.TryGetValue(current, out var next)) throw new BadImageFormatException("IL calls a missing method definition.");
                foreach (var target in next) pending.Push(target);
            }
            var method = reader.GetMethodDefinition(item.Handle);
            return (object)new Binding(item.Id, member(item.Handle),
                (method.Attributes & MethodAttributes.MemberAccessMask) == MethodAttributes.Public,
                visited.Where(imports.ContainsKey).Select(handle => imports[handle]).OrderBy(value => value.method, StringComparer.Ordinal).ToArray());
        }).ToArray();
    }

    // Decode instruction boundaries, never search raw IL bytes for token-shaped
    // numbers. Only call/callvirt/newobj are invocation edges; ldtoken/ldftn are not.
    private static IEnumerable<int> CallTokens(byte[] il)
    {
        int cursor = 0;
        while (cursor < il.Length)
        {
            ushort opcode = il[cursor++];
            if (opcode == 0xfe)
            {
                Require(il, cursor, 1);
                opcode = (ushort)(0xfe00 | il[cursor++]);
            }
            if (!Codes.TryGetValue(opcode, out var code)) throw new BadImageFormatException("Unknown IL opcode.");
            int size = code.OperandType switch
            {
                OperandType.InlineNone => 0,
                OperandType.ShortInlineBrTarget or OperandType.ShortInlineI or OperandType.ShortInlineVar => 1,
                OperandType.InlineVar => 2,
                OperandType.InlineBrTarget or OperandType.InlineField or OperandType.InlineI or OperandType.InlineMethod
                    or OperandType.InlineSig or OperandType.InlineString or OperandType.InlineTok or OperandType.InlineType or OperandType.ShortInlineR => 4,
                OperandType.InlineI8 or OperandType.InlineR => 8,
                OperandType.InlineSwitch => SwitchSize(il, cursor),
                _ => throw new BadImageFormatException("Unsupported IL operand encoding."),
            };
            Require(il, cursor, size);
            if (code == OpCodes.Call || code == OpCodes.Callvirt || code == OpCodes.Newobj)
                yield return BinaryPrimitives.ReadInt32LittleEndian(il.AsSpan(cursor, 4));
            cursor += size;
        }
    }

    private static int SwitchSize(byte[] il, int cursor)
    {
        Require(il, cursor, 4);
        int count = BinaryPrimitives.ReadInt32LittleEndian(il.AsSpan(cursor, 4));
        if (count < 0 || count > (il.Length - cursor - 4) / 4) throw new BadImageFormatException("Invalid IL switch table.");
        return 4 + count * 4;
    }

    private static void Require(byte[] il, int cursor, int size)
    {
        if (size < 0 || cursor < 0 || cursor > il.Length - size) throw new BadImageFormatException("Truncated IL instruction.");
    }
}
