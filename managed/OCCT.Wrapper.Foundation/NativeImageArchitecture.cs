using System;
using System.IO;
using System.Runtime.InteropServices;

namespace OCCT;

internal static class NativeImageArchitecture
{
    internal static void Validate(Stream stream, string path)
    {
        try
        {
            using var reader = new BinaryReader(stream, System.Text.Encoding.UTF8, leaveOpen: true);
            stream.Position = 0;
            uint magic = reader.ReadUInt32();
            Architecture architecture;
            if (RuntimeInformation.IsOSPlatform(OSPlatform.Windows) && (magic & 0xffff) == 0x5a4d)
            {
                stream.Position = 0x3c;
                uint offset = reader.ReadUInt32();
                if (offset > stream.Length - 24) throw Invalid(path, "invalid PE header offset");
                stream.Position = offset;
                if (reader.ReadUInt32() != 0x00004550) throw Invalid(path, "invalid PE signature");
                architecture = reader.ReadUInt16() switch
                {
                    0x8664 => Architecture.X64, 0xaa64 => Architecture.Arm64,
                    0x014c => Architecture.X86, _ => throw Invalid(path, "unknown PE machine"),
                };
                stream.Position = offset + 22;
                if ((reader.ReadUInt16() & 0x2000) == 0) throw Invalid(path, "PE file is not a DLL");
            }
            else if (RuntimeInformation.IsOSPlatform(OSPlatform.Linux) && magic == 0x464c457f)
            {
                if (reader.ReadByte() != 2 || reader.ReadByte() != 1) throw Invalid(path, "requires little-endian ELF64");
                stream.Position = 16;
                if (reader.ReadUInt16() != 3) throw Invalid(path, "ELF file is not a shared object");
                architecture = reader.ReadUInt16() switch
                {
                    62 => Architecture.X64, 183 => Architecture.Arm64,
                    _ => throw Invalid(path, "unknown ELF machine"),
                };
            }
            else if (RuntimeInformation.IsOSPlatform(OSPlatform.OSX) && magic == 0xfeedfacf)
            {
                architecture = reader.ReadUInt32() switch
                {
                    0x01000007 => Architecture.X64, 0x0100000c => Architecture.Arm64,
                    _ => throw Invalid(path, "unknown Mach-O CPU"),
                };
                stream.Position = 12;
                if (reader.ReadUInt32() != 6) throw Invalid(path, "Mach-O file is not a dylib");
            }
            else throw Invalid(path, "native format does not match this OS or is unsupported");
            if (architecture != RuntimeInformation.ProcessArchitecture)
                throw Invalid(path, $"actual architecture {architecture}; process requires {RuntimeInformation.ProcessArchitecture}");
        }
        catch (EndOfStreamException)
        {
            throw Invalid(path, "truncated native header");
        }
        finally { stream.Position = 0; }
    }

    private static BadImageFormatException Invalid(string path, string reason) =>
        new($"OCCT native file {Path.GetFileName(path)}: {reason}.", path);
}
