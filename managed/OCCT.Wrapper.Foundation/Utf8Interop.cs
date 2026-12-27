using System.Text;
using System.Buffers.Binary;
using System.Runtime.InteropServices;

namespace OCCT;

// Shared by generated assemblies through the generated friend-assembly graph.
internal static class Utf8Interop
{
    private static readonly UTF8Encoding StrictUtf8 = new(false, true);

    internal static byte[] Encode(string? value)
    {
        ArgumentNullException.ThrowIfNull(value);
        int length = StrictUtf8.GetByteCount(value);
        byte[] packet = GC.AllocateUninitializedArray<byte>(checked(sizeof(ulong) + length));
        BinaryPrimitives.WriteUInt64LittleEndian(packet, (ulong)length);
        StrictUtf8.GetBytes(value.AsSpan(), packet.AsSpan(sizeof(ulong)));
        return packet;
    }

    internal static string Decode(IntPtr packet)
    {
        if (packet == IntPtr.Zero) throw new InvalidOperationException("Native UTF-8 result is null without an exception.");
        ulong length = 0;
        for (int index = 0; index < sizeof(ulong); index++)
            length |= (ulong)Marshal.ReadByte(packet, index) << (index * 8);
        if (length > int.MaxValue) throw new InvalidDataException("Native UTF-8 result exceeds the managed string limit.");
        if (length == 0) return string.Empty;
        byte[] bytes = GC.AllocateUninitializedArray<byte>((int)length);
        Marshal.Copy(IntPtr.Add(packet, sizeof(ulong)), bytes, 0, bytes.Length);
        return StrictUtf8.GetString(bytes);
    }

    internal static byte[] DecodeBytes(IntPtr packet)
    {
        if (packet == IntPtr.Zero) throw new InvalidOperationException("Native stream byte result is null without an exception.");
        ulong length = 0;
        for (int index = 0; index < sizeof(ulong); index++)
            length |= (ulong)Marshal.ReadByte(packet, index) << (index * 8);
        if (length > (ulong)Array.MaxLength) throw new InvalidDataException("Native stream byte result exceeds the managed array limit.");
        if (length == 0) return Array.Empty<byte>();
        byte[] bytes = GC.AllocateUninitializedArray<byte>((int)length);
        Marshal.Copy(IntPtr.Add(packet, sizeof(ulong)), bytes, 0, bytes.Length);
        return bytes;
    }

    internal static byte[] EncodeBytes(byte[]? value)
    {
        ArgumentNullException.ThrowIfNull(value);
        byte[] packet = GC.AllocateUninitializedArray<byte>(checked(sizeof(ulong) + value.Length));
        BinaryPrimitives.WriteUInt64LittleEndian(packet, (ulong)value.Length);
        value.AsSpan().CopyTo(packet.AsSpan(sizeof(ulong)));
        return packet;
    }

    internal static string Validate(string? value)
    {
        ArgumentNullException.ThrowIfNull(value);
        if (value.Contains('\0'))
            throw new ArgumentException("Native UTF-8 strings cannot contain embedded NUL characters.", nameof(value));
        _ = StrictUtf8.GetByteCount(value);
        return value;
    }
}
