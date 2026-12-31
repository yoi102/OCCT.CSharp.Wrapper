using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

namespace OCCT;

// Shared by generated assemblies through the generated friend-assembly graph.
internal static class Utf8Interop
{
    private static readonly UTF8Encoding StrictUtf8 = new(false, true);

#if NETSTANDARD2_0
    internal const int MaxArrayLength = 0X7FFFFFC7;
#else
    internal static int MaxArrayLength => Array.MaxLength;
#endif

    private static byte[] AllocateBytes(int length)
    {
#if NETSTANDARD2_0
        return new byte[length];
#else
        return GC.AllocateUninitializedArray<byte>(length);
#endif
    }

    private static void WriteUInt64LittleEndian(byte[] buffer, ulong value)
    {
        for (int index = 0; index < sizeof(ulong); index++)
            buffer[index] = (byte)(value >> (index * 8));
    }

    internal static byte[] Encode(string? value)
    {
        if (value is null) throw new ArgumentNullException(nameof(value));
        int length = StrictUtf8.GetByteCount(value);
        byte[] packet = AllocateBytes(checked(sizeof(ulong) + length));
        WriteUInt64LittleEndian(packet, (ulong)length);
        StrictUtf8.GetBytes(value, 0, value.Length, packet, sizeof(ulong));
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
        byte[] bytes = AllocateBytes((int)length);
        Marshal.Copy(IntPtr.Add(packet, sizeof(ulong)), bytes, 0, bytes.Length);
        return StrictUtf8.GetString(bytes);
    }

    internal static byte[] DecodeBytes(IntPtr packet)
    {
        if (packet == IntPtr.Zero) throw new InvalidOperationException("Native stream byte result is null without an exception.");
        ulong length = 0;
        for (int index = 0; index < sizeof(ulong); index++)
            length |= (ulong)Marshal.ReadByte(packet, index) << (index * 8);
        if (length > (ulong)MaxArrayLength) throw new InvalidDataException("Native stream byte result exceeds the managed array limit.");
        if (length == 0) return Array.Empty<byte>();
        byte[] bytes = AllocateBytes((int)length);
        Marshal.Copy(IntPtr.Add(packet, sizeof(ulong)), bytes, 0, bytes.Length);
        return bytes;
    }

    internal static byte[] EncodeBytes(byte[]? value)
    {
        if (value is null) throw new ArgumentNullException(nameof(value));
        byte[] packet = AllocateBytes(checked(sizeof(ulong) + value.Length));
        WriteUInt64LittleEndian(packet, (ulong)value.Length);
        Buffer.BlockCopy(value, 0, packet, sizeof(ulong), value.Length);
        return packet;
    }

    internal static byte[] EncodeNullTerminated(string? value)
    {
        if (value is null) throw new ArgumentNullException(nameof(value));
        if (value.IndexOf('\0') >= 0)
            throw new ArgumentException("Native UTF-8 strings cannot contain embedded NUL characters.", nameof(value));
        int length = StrictUtf8.GetByteCount(value);
        byte[] bytes = AllocateBytes(checked(length + 1));
        StrictUtf8.GetBytes(value, 0, value.Length, bytes, 0);
        bytes[length] = 0;
        return bytes;
    }

    internal static string? PtrToStringUtf8(IntPtr pointer)
    {
        if (pointer == IntPtr.Zero) return null;
#if NETSTANDARD2_0
        int length = 0;
        while (Marshal.ReadByte(pointer, length) != 0)
            length++;
        if (length == 0) return string.Empty;
        byte[] bytes = new byte[length];
        Marshal.Copy(pointer, bytes, 0, length);
        return Encoding.UTF8.GetString(bytes);
#else
        return Marshal.PtrToStringUTF8(pointer);
#endif
    }

    internal static string Validate(string? value)
    {
        if (value is null) throw new ArgumentNullException(nameof(value));
        if (value.IndexOf('\0') >= 0)
            throw new ArgumentException("Native UTF-8 strings cannot contain embedded NUL characters.", nameof(value));
        _ = StrictUtf8.GetByteCount(value);
        return value;
    }
}
