using System.Diagnostics;
using System.Runtime.InteropServices;

// Acceptance-only OS introspection. This does not install a resolver or load OCCT.
internal static class LoadedNativeModules
{
    internal sealed record Image(string Path, string Source);

    internal static IReadOnlyList<Image> Snapshot()
    {
        if (OperatingSystem.IsWindows())
        {
            using Process process = Process.GetCurrentProcess();
            return process.Modules.Cast<ProcessModule>()
                .Where(module => !string.IsNullOrEmpty(module.FileName))
                .Select(module => new Image(module.FileName!, "Process.Modules")).ToArray();
        }
        if (OperatingSystem.IsLinux()) return LinuxSnapshot();
        if (OperatingSystem.IsMacOS()) return MacSnapshot();
        throw new PlatformNotSupportedException("No native module collector for this OS.");
    }

    private static IReadOnlyList<Image> LinuxSnapshot()
    {
        var images = new List<Image>();
        Exception? failure = null;
        Linux.IterateCallback callback = (info, size, _) =>
        {
            // dl_phdr_info starts with Elf64_Addr dlpi_addr, const char* dlpi_name
            // on both supported glibc 64-bit architectures. No later fields used.
            try
            {
                if (IntPtr.Size != 8 || size < (nuint)(2 * IntPtr.Size))
                    throw new InvalidOperationException("Unsupported dl_phdr_info layout.");
                nint namePointer = Marshal.ReadIntPtr(info, IntPtr.Size);
                string? name = Marshal.PtrToStringUTF8(namePointer);
                if (!string.IsNullOrEmpty(name)) images.Add(new Image(name, "dl_iterate_phdr"));
                return 0;
            }
            catch (Exception error)
            {
                failure = error; // Never unwind a managed exception into the loader.
                return 1;
            }
        };
        int result = Linux.Iterate(callback, 0);
        GC.KeepAlive(callback);
        if (failure is not null) throw new InvalidOperationException("Native image enumeration failed.", failure);
        if (result != 0) throw new InvalidOperationException($"dl_iterate_phdr returned {result}.");
        return images;
    }

    private static IReadOnlyList<Image> MacSnapshot()
    {
        // The consumer calls this after all synchronous OCCT work. If dyld's
        // image count changes during enumeration, do not accept a partial list.
        for (int attempt = 0; attempt < 3; attempt++)
        {
            uint count = Mac.Count();
            var images = new List<Image>();
            bool changed = false;
            for (uint index = 0; index < count; index++)
            {
                nint pointer = Mac.Name(index);
                if (pointer == 0) { changed = true; break; }
                string? name = Marshal.PtrToStringUTF8(pointer);
                if (string.IsNullOrEmpty(name)) { changed = true; break; }
                images.Add(new Image(name, "dyld"));
            }
            if (!changed && count == Mac.Count()) return images;
        }
        throw new InvalidOperationException("dyld image set changed during all snapshots.");
    }

    internal static string PhysicalPath(string path)
    {
        if (!System.IO.Path.IsPathFullyQualified(path))
            throw new InvalidOperationException($"Loader reported a relative OCCT path: {path}");
        if (OperatingSystem.IsWindows()) return System.IO.Path.GetFullPath(path);
        // Resolve all symlinked path components, including /var -> /private/var
        // on macOS. realpath allocates when its second argument is null.
        nint pointer = OperatingSystem.IsLinux() ? Linux.RealPath(path, 0) : Mac.RealPath(path, 0);
        if (pointer == 0) throw new IOException($"Cannot resolve loaded path {path}; errno {Marshal.GetLastPInvokeError()}.");
        try { return Marshal.PtrToStringUTF8(pointer) ?? throw new IOException("realpath returned an empty path."); }
        finally
        {
            if (OperatingSystem.IsLinux()) Linux.Free(pointer); else Mac.Free(pointer);
        }
    }

    internal static bool IsOcctImage(string name)
    {
        string native = name.StartsWith("lib", StringComparison.Ordinal) ? name[3..] : name;
        bool extension = native.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)
            || native.EndsWith(".dylib", StringComparison.Ordinal) || native.EndsWith(".so", StringComparison.Ordinal)
            || native.Contains(".so.", StringComparison.Ordinal);
        return extension && (native.StartsWith("TK", StringComparison.Ordinal)
            || (native.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase) && native.Contains(".Native", StringComparison.Ordinal)));
    }

    private static class Linux
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        internal delegate int IterateCallback(nint info, nuint size, nint data);
        [DllImport("libc.so.6", EntryPoint = "dl_iterate_phdr", CallingConvention = CallingConvention.Cdecl)]
        internal static extern int Iterate(IterateCallback callback, nint data);
        [DllImport("libc.so.6", EntryPoint = "realpath", CallingConvention = CallingConvention.Cdecl, SetLastError = true)]
        internal static extern nint RealPath([MarshalAs(UnmanagedType.LPUTF8Str)] string path, nint buffer);
        [DllImport("libc.so.6", EntryPoint = "free", CallingConvention = CallingConvention.Cdecl)]
        internal static extern void Free(nint pointer);
    }

    private static class Mac
    {
        [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "_dyld_image_count", CallingConvention = CallingConvention.Cdecl)]
        internal static extern uint Count();
        [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "_dyld_get_image_name", CallingConvention = CallingConvention.Cdecl)]
        internal static extern nint Name(uint index);
        [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "realpath", CallingConvention = CallingConvention.Cdecl, SetLastError = true)]
        internal static extern nint RealPath([MarshalAs(UnmanagedType.LPUTF8Str)] string path, nint buffer);
        [DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "free", CallingConvention = CallingConvention.Cdecl)]
        internal static extern void Free(nint pointer);
    }
}
