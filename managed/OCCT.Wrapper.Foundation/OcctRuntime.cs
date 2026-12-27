using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

namespace OCCT;

/// <summary>Checks a packaged deployment and explicitly initializes OCCT resource locations.</summary>
public static class OcctRuntime
{
    private static readonly object Sync = new();
    private static string? initializedDirectory;
    private static string? abiFingerprint;
    private static IReadOnlyDictionary<string, string> moduleVersions = new Dictionary<string, string>();

    public static bool IsInitialized { get { lock (Sync) return initializedDirectory is not null; } }
    public static string? AbiFingerprint { get { lock (Sync) return abiFingerprint; } }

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
            var files = Directory.GetFiles(manifests, "*.json").Order(StringComparer.Ordinal).ToArray();
            if (files.Length == 0)
                throw new InvalidOperationException("No OCCT deployment manifests were found.");
            string? expectedAbi = null, expectedVersion = null;
            var versions = new Dictionary<string, string>(StringComparer.Ordinal);
            var dependencies = new Dictionary<string, string[]>(StringComparer.Ordinal);
            var environments = new Dictionary<string, string>(StringComparer.Ordinal);
            var declaredFiles = new Dictionary<string, string>(OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal);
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
                if (abi != expectedAbi || version != expectedVersion || !versions.TryAdd(module, version))
                    throw new InvalidOperationException($"Mixed or duplicate OCCT module: {module} {version}, ABI {abi}.");
                dependencies.Add(module, manifest.GetProperty("depends_on").EnumerateArray().Select(item => item.GetString()!).ToArray());
                foreach (JsonElement asset in manifest.GetProperty("files").EnumerateArray())
                {
                    string relative = asset.GetProperty("runtime_path").GetString()!;
                    string expected = asset.GetProperty("sha256").GetString()!;
                    string path = ContainedPath(directory, relative);
                    if (!declaredFiles.TryAdd(path, module))
                        throw new InvalidOperationException($"File {relative} has multiple module owners.");
                    if (!File.Exists(path))
                        throw new FileNotFoundException($"OCCT module {module} is missing {relative}.", path);
                    using FileStream stream = File.OpenRead(path);
                    if (asset.GetProperty("kind").GetString() is "bridge" or "toolkit" or "third_party")
                        NativeImageArchitecture.Validate(stream, path);
                    string actual = Convert.ToHexString(SHA256.HashData(stream));
                    if (!actual.Equals(expected, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidOperationException($"OCCT file differs from its package: {relative}. Expected {expected}, found {actual}.");
                }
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
            foreach ((string variable, string path) in environments)
            {
                string? existing = Environment.GetEnvironmentVariable(variable);
                if (existing is not null && !PathEquals(Path.GetFullPath(existing), path))
                    throw new InvalidOperationException($"{variable} points outside this deployment: {existing}. Clear it before initializing this package group.");
            }
            // Apply only after all files and environment conflicts have been checked.
            foreach ((string variable, string path) in environments)
                Environment.SetEnvironmentVariable(variable, path, EnvironmentVariableTarget.Process);
            initializedDirectory = directory;
            abiFingerprint = expectedAbi;
            moduleVersions = versions;
        }
    }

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

    private static string ContainedPath(string directory, string relative)
    {
        string path = Path.GetFullPath(Path.Combine(directory, relative.Replace('/', Path.DirectorySeparatorChar)));
        if (!path.StartsWith(directory + Path.DirectorySeparatorChar, OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal))
            throw new InvalidOperationException($"Invalid OCCT deployment path: {relative}");
        return path;
    }

    private static bool PathEquals(string left, string right) =>
        string.Equals(left.TrimEnd(Path.DirectorySeparatorChar), right.TrimEnd(Path.DirectorySeparatorChar),
            OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);

    private static string CurrentRid()
    {
        string os = OperatingSystem.IsWindows() ? "win" : OperatingSystem.IsLinux() ? "linux" : OperatingSystem.IsMacOS() ? "osx" : throw new PlatformNotSupportedException();
        string architecture = RuntimeInformation.ProcessArchitecture switch
        {
            Architecture.X64 => "x64", Architecture.Arm64 => "arm64",
            _ => throw new PlatformNotSupportedException("OCCT packages require a separately built 64-bit RID."),
        };
        return $"{os}-{architecture}";
    }
}
