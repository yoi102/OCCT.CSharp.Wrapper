using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
#if NETSTANDARD2_0
using JsonDocument = OCCT.MinimalJsonDocument;
using JsonElement = OCCT.MinimalJsonElement;
#else
using System.Text.Json;
#endif

namespace OCCT;

/// <summary>Checks a packaged deployment and explicitly initializes OCCT resource locations.</summary>
public static class OcctRuntime
{
    private static readonly object Sync = new();
    private static string? initializedDirectory;
    private static string? initializedNativeDirectory;
    private static string? abiFingerprint;
    private static IReadOnlyDictionary<string, string> moduleVersions = new Dictionary<string, string>();

    public static bool IsInitialized { get { lock (Sync) return initializedDirectory is not null; } }
    public static string? AbiFingerprint { get { lock (Sync) return abiFingerprint; } }
    public static string? NativeDirectory { get { lock (Sync) return initializedNativeDirectory; } }

    /// <summary>Call before OCCT operations. Does not install prerequisites or change DLL search paths.</summary>
    public static void Initialize(string? applicationDirectory = null)
    {
        string directory = Path.GetFullPath(applicationDirectory ?? AppContext.BaseDirectory).TrimEnd(Path.DirectorySeparatorChar);
        lock (Sync)
        {
            if (initializedDirectory is not null)
            {
                if (!PathEquals(initializedDirectory, directory))
                    throw new InvalidOperationException("OCCT was already initialized from another application directory.");
                return;
            }
            string manifests = Path.Combine(directory, "occt", "manifests");
            if (!Directory.Exists(manifests))
                throw new FileNotFoundException("OCCT deployment manifests are missing. Consume the module nupkg files with their transitive resources.", manifests);
            var files = Directory.GetFiles(manifests, "*.json").OrderBy(static file => file, StringComparer.Ordinal).ToArray();
            if (files.Length == 0)
                throw new InvalidOperationException("No OCCT deployment manifests were found.");
            string? expectedAbi = null, expectedVersion = null;
            var versions = new Dictionary<string, string>(StringComparer.Ordinal);
            var dependencies = new Dictionary<string, string[]>(StringComparer.Ordinal);
            var environments = new Dictionary<string, string>(StringComparer.Ordinal);
            var declaredFiles = new Dictionary<string, string>(IsWindows ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal);
            var bridgePaths = new List<string>();
            foreach (string file in files)
            {
                using JsonDocument document = JsonDocument.Parse(File.ReadAllText(file));
                JsonElement manifest = DeploymentManifest.Select(document.RootElement, CurrentRid());
                string module = manifest.GetProperty("module").GetString()!;
                string version = manifest.GetProperty("version").GetString()!;
                string abi = manifest.GetProperty("abi_fingerprint").GetString()!;
                string rid = manifest.GetProperty("rid").GetString()!;
                if (rid != CurrentRid())
                    throw new BadImageFormatException($"OCCT module {module} targets {rid}; this process requires {CurrentRid()}.");
                expectedAbi ??= abi;
                expectedVersion ??= version;
                if (abi != expectedAbi || version != expectedVersion || versions.ContainsKey(module))
                    throw new InvalidOperationException($"Mixed or duplicate OCCT module: {module} {version}, ABI {abi}.");
                versions[module] = version;
                dependencies.Add(module, manifest.GetProperty("depends_on").EnumerateArray().Select(item => item.GetString()!).ToArray());
                bool hasFrameworkTaggedManaged = false;
                bool matchedFrameworkTaggedManaged = false;
                foreach (JsonElement asset in manifest.GetProperty("files").EnumerateArray())
                {
                    string kind = asset.GetProperty("kind").GetString()!;
                    if (kind == "managed" && asset.TryGetProperty("framework", out JsonElement assetFramework))
                    {
                        hasFrameworkTaggedManaged = true;
                        if (!MatchesCurrentRuntimeFramework(assetFramework.GetString()))
                            continue;
                        matchedFrameworkTaggedManaged = true;
                    }
                    string relative = asset.GetProperty("runtime_path").GetString()!;
                    string expected = asset.GetProperty("sha256").GetString()!;
                    string path = ContainedPath(directory, relative);
                    if (declaredFiles.ContainsKey(path))
                        throw new InvalidOperationException($"File {relative} has multiple module owners.");
                    declaredFiles[path] = module;
                    if (!File.Exists(path))
                        throw new FileNotFoundException($"OCCT module {module} is missing {relative}.", path);
                    using FileStream stream = File.OpenRead(path);
                    if (kind is "bridge" or "toolkit" or "third_party")
                        NativeImageArchitecture.Validate(stream, path);
                    if (kind == "bridge")
                        bridgePaths.Add(path);
                    string actual = ComputeSha256Hex(stream);
                    if (!actual.Equals(expected, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidOperationException($"OCCT file differs from its package: {relative}. Expected {expected}, found {actual}.");
                }
                if (hasFrameworkTaggedManaged && !matchedFrameworkTaggedManaged)
                    throw new InvalidOperationException($"OCCT module {module} has no managed assembly entry for the current runtime framework.");
                foreach (JsonElement resource in manifest.GetProperty("resources").EnumerateArray())
                {
                    string path = ContainedPath(directory, resource.GetProperty("path").GetString()!);
                    string variable = resource.GetProperty("environment").GetString()!;
                    if (!Directory.Exists(path))
                        throw new DirectoryNotFoundException($"OCCT resource {variable} is missing: {path}");
                    if (environments.TryGetValue(variable, out string? previous) && !PathEquals(previous, path))
                        throw new InvalidOperationException($"Conflicting resource paths for {variable}.");
                    environments[variable] = path;
                }
            }
            if (!versions.ContainsKey("Foundation"))
                throw new InvalidOperationException("The Foundation deployment manifest is required.");
            var visiting = new HashSet<string>(StringComparer.Ordinal);
            var visited = new HashSet<string>(StringComparer.Ordinal);
            void Visit(string module)
            {
                if (visited.Contains(module)) return;
                if (!visiting.Add(module)) throw new InvalidOperationException($"Cyclic OCCT deployment dependency: {module}.");
                foreach (string dependency in dependencies[module])
                {
                    if (!dependencies.ContainsKey(dependency))
                        throw new InvalidOperationException($"OCCT module {module} requires missing deployment module {dependency}.");
                    Visit(dependency);
                }
                visiting.Remove(module);
                visited.Add(module);
            }
            foreach (string module in versions.Keys) Visit(module);
            foreach (KeyValuePair<string, string> entry in environments)
            {
                string? existing = Environment.GetEnvironmentVariable(entry.Key);
                if (existing is not null && !PathEquals(Path.GetFullPath(existing), entry.Value))
                    throw new InvalidOperationException($"{entry.Key} points outside this deployment: {existing}. Clear it before initializing this package group.");
            }
            // Apply only after all files and environment conflicts have been checked.
            string nativeDirectory = Path.Combine(directory, "occt", "native");
            bool hasNativeDirectory = Directory.Exists(nativeDirectory);
            if (IsWindows && hasNativeDirectory)
                ConfigureWindowsNativeSearchDirectory(nativeDirectory, bridgePaths);
            foreach (KeyValuePair<string, string> entry in environments)
                Environment.SetEnvironmentVariable(entry.Key, entry.Value, EnvironmentVariableTarget.Process);
            initializedDirectory = directory;
            initializedNativeDirectory = hasNativeDirectory ? nativeDirectory : null;
            abiFingerprint = expectedAbi;
            moduleVersions = versions;
        }
    }

#if !NETSTANDARD2_0
    [EditorBrowsable(EditorBrowsableState.Never)]
    public static IntPtr ResolveNativeLibrary(string libraryName, Assembly assembly, DllImportSearchPath? searchPath)
    {
        if (!IsWrapperBridgeLibraryName(libraryName))
            return IntPtr.Zero;
        string fileName = NativeLibraryFileName(libraryName);
        string? nativeDir;
        lock (Sync)
            nativeDir = initializedNativeDirectory;
        string candidateDir = nativeDir ?? Path.Combine(AppContext.BaseDirectory, "occt", "native");
        string candidatePath = Path.Combine(candidateDir, fileName);
        if (File.Exists(candidatePath))
            return NativeLibrary.Load(candidatePath);
        string fallbackPath = Path.Combine(AppContext.BaseDirectory, fileName);
        if (File.Exists(fallbackPath))
            return NativeLibrary.Load(fallbackPath);
        return IntPtr.Zero;
    }

    private static bool IsWrapperBridgeLibraryName(string libraryName) =>
        libraryName.StartsWith("OCCT.Wrapper.", StringComparison.Ordinal)
        && (libraryName.EndsWith(".Native", StringComparison.Ordinal)
            || libraryName.EndsWith(".Native.dll", StringComparison.Ordinal));

    private static string NativeLibraryFileName(string libraryName)
    {
        string baseName = libraryName.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)
            ? libraryName.Substring(0, libraryName.Length - 4)
            : libraryName;
        if (IsWindows)
            return baseName + ".dll";
        if (RuntimeInformation.IsOSPlatform(OSPlatform.OSX))
            return "lib" + baseName + ".dylib";
        return "lib" + baseName + ".so";
    }
#endif

    private static void ConfigureWindowsNativeSearchDirectory(string nativeDirectory, List<string> bridgePaths)
    {
        try
        {
            _ = AddDllDirectory(nativeDirectory);
        }
        catch (EntryPointNotFoundException)
        {
        }
        if (GetDllDirectoryW(0, IntPtr.Zero) == 0)
        {
            if (!SetDllDirectoryW(nativeDirectory))
                throw new InvalidOperationException($"Failed to configure OCCT native search directory '{nativeDirectory}' (Win32 error {Marshal.GetLastWin32Error()}).");
        }
        else
        {
#if NETSTANDARD2_0
            // Host already set SetDllDirectoryW; preload validated bridges by full path with
            // LOAD_WITH_ALTERED_SEARCH_PATH so Win32 registers their basenames and resolves
            // static PE imports directly from occt/native/.
            foreach (string bridgePath in bridgePaths)
            {
                IntPtr handle = LoadLibraryExW(bridgePath, IntPtr.Zero, LoadWithAlteredSearchPath);
                if (handle == IntPtr.Zero)
                    throw new DllNotFoundException($"Failed to load OCCT native bridge '{bridgePath}' (Win32 error {Marshal.GetLastWin32Error()}).");
            }
#endif
        }
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr AddDllDirectory(string newDirectory);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern uint GetDllDirectoryW(uint bufferLength, IntPtr buffer);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetDllDirectoryW(string? pathName);

#if NETSTANDARD2_0
    private const uint LoadWithAlteredSearchPath = 0x00000008;

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr LoadLibraryExW(string fileName, IntPtr fileHandle, uint flags);
#endif

    public static void CheckModuleAbi(string module, string nativeFingerprint)
    {
        lock (Sync)
        {
            if (initializedDirectory is null)
                throw new InvalidOperationException("Call OcctRuntime.Initialize before validating a native module.");
            if (!moduleVersions.ContainsKey(module) || nativeFingerprint != abiFingerprint)
                throw new InvalidOperationException($"Loaded OCCT bridge {module} does not match the deployment ABI.");
        }
    }

    private static bool IsWindows => RuntimeInformation.IsOSPlatform(OSPlatform.Windows);

    private static bool MatchesCurrentRuntimeFramework(string? framework)
    {
        if (string.IsNullOrEmpty(framework))
            return false;
#if NETSTANDARD2_0
        return string.Equals(framework, "netstandard2.0", StringComparison.Ordinal);
#else
        return framework.StartsWith("net", StringComparison.Ordinal) && !framework.StartsWith("netstandard", StringComparison.Ordinal);
#endif
    }

    private static string ContainedPath(string directory, string relative)
    {
        string path = Path.GetFullPath(Path.Combine(directory, relative.Replace('/', Path.DirectorySeparatorChar)));
        if (!path.StartsWith(directory + Path.DirectorySeparatorChar, IsWindows ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal))
            throw new InvalidOperationException($"Invalid OCCT deployment path: {relative}");
        return path;
    }

    private static bool PathEquals(string left, string right) =>
        string.Equals(left.TrimEnd(Path.DirectorySeparatorChar), right.TrimEnd(Path.DirectorySeparatorChar),
            IsWindows ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);

    private static string ComputeSha256Hex(Stream stream)
    {
        using SHA256 sha = SHA256.Create();
#if NETSTANDARD2_0
        return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", string.Empty);
#else
        return Convert.ToHexString(sha.ComputeHash(stream));
#endif
    }

    private static string CurrentRid()
    {
        string os = IsWindows ? "win"
            : RuntimeInformation.IsOSPlatform(OSPlatform.Linux) ? "linux"
            : RuntimeInformation.IsOSPlatform(OSPlatform.OSX) ? "osx"
            : throw new PlatformNotSupportedException();
        string architecture = RuntimeInformation.ProcessArchitecture switch
        {
            Architecture.X64 => "x64", Architecture.Arm64 => "arm64",
            _ => throw new PlatformNotSupportedException("OCCT packages require a separately built 64-bit RID."),
        };
        return $"{os}-{architecture}";
    }
}
