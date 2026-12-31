using System.Text.Json;
using System.Security.Cryptography;
using OCCT;

internal static class DeploymentCases
{
    internal static string[] CheckAllBridgeAbis()
    {
        var checkedModules = new HashSet<string>(StringComparer.Ordinal);
        string directory = Path.Combine(AppContext.BaseDirectory, "occt", "manifests");
        foreach (string file in Directory.GetFiles(directory, "*.json").OrderBy(static f => f, StringComparer.Ordinal))
        {
            using JsonDocument document = JsonDocument.Parse(File.ReadAllText(file));
            JsonElement manifest = document.RootElement;
            if (manifest.GetProperty("schema_version").GetInt32() == 2)
            {
                string os = OperatingSystem.IsWindows() ? "win" : OperatingSystem.IsLinux() ? "linux" : "osx";
                string architecture = System.Runtime.InteropServices.RuntimeInformation.ProcessArchitecture.ToString().ToLowerInvariant();
                manifest = manifest.GetProperty("variants").GetProperty(os + "-" + architecture);
            }
            int bridges = manifest.GetProperty("files").EnumerateArray()
                .Count(asset => asset.GetProperty("kind").GetString() == "bridge");
            if (bridges == 0) continue;
            string module = manifest.GetProperty("module").GetString()!;
            if (bridges != 1 || !checkedModules.Add(module))
                throw new InvalidOperationException($"Expected one unique bridge for {module}.");
            // Initialize already verified these exact packaged assembly bytes.
            // Reflection keeps the acceptance probe aligned with every module
            // in the deployment, including newly generated product modules.
            string assemblyPath = Path.Combine(AppContext.BaseDirectory, $"OCCT.Wrapper.{module}.dll");
            var assembly = System.Reflection.Assembly.LoadFrom(assemblyPath);
            Type proxy = assembly.GetType("OCCT.OCCT" + module, throwOnError: true)!;
            var method = proxy.GetMethod("OcctWrapperAbiFingerprint", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static,
                binder: null, types: Type.EmptyTypes, modifiers: null)
                ?? throw new InvalidOperationException($"Missing native ABI entry for {module}.");
            if (method.ReturnType != typeof(string) || method.Invoke(null, null) is not string fingerprint)
                throw new InvalidOperationException($"Invalid native ABI entry for {module}.");
            OcctRuntime.CheckModuleAbi(module, fingerprint);
        }
        if (checkedModules.Count == 0) throw new InvalidOperationException("No packaged bridge ABI entries were checked.");
        return checkedModules.OrderBy(static m => m, StringComparer.Ordinal).ToArray();
    }

    internal static void CheckLoadedModules(string report)
    {
        string root = Path.GetFullPath(AppContext.BaseDirectory);
        StringComparer paths = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;
        var expected = new Dictionary<string, (string RelativePath, string Hash, string Kind)>(paths);
        foreach (string manifest in Directory.GetFiles(Path.Combine(root, "occt", "manifests"), "*.json"))
        {
            using JsonDocument document = JsonDocument.Parse(File.ReadAllText(manifest));
            JsonElement manifestRoot = document.RootElement;
            if (manifestRoot.GetProperty("schema_version").GetInt32() == 2)
            {
                string os = OperatingSystem.IsWindows() ? "win" : OperatingSystem.IsLinux() ? "linux" : "osx";
                string architecture = System.Runtime.InteropServices.RuntimeInformation.ProcessArchitecture.ToString().ToLowerInvariant();
                manifestRoot = manifestRoot.GetProperty("variants").GetProperty(os + "-" + architecture);
            }
            foreach (JsonElement asset in manifestRoot.GetProperty("files").EnumerateArray())
            {
                string kind = asset.GetProperty("kind").GetString()!;
                if (kind is "bridge" or "toolkit" or "third_party")
                {
                    string relativePath = asset.GetProperty("runtime_path").GetString()!;
                    string fileName = Path.GetFileName(relativePath);
                    expected.Add(fileName, (relativePath, asset.GetProperty("sha256").GetString()!, kind));
                }
            }
        }
        var rows = new List<object>();
        var seen = new HashSet<string>(paths);
        var errors = new List<string>();
        foreach (string rootFile in Directory.EnumerateFiles(root))
        {
            string fileName = Path.GetFileName(rootFile);
            if (expected.TryGetValue(fileName, out var asset) && asset.RelativePath.Contains('/', StringComparison.Ordinal))
                errors.Add($"Native binary leaked into application root instead of {asset.RelativePath}: {fileName}");
        }
        try
        {
            string physicalRoot = LoadedNativeModules.PhysicalPath(root).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            foreach (LoadedNativeModules.Image module in LoadedNativeModules.Snapshot())
            {
                string name = Path.GetFileName(module.Path);
                if (!expected.ContainsKey(name) && !LoadedNativeModules.IsOcctImage(name)) continue;
                string physical = LoadedNativeModules.PhysicalPath(module.Path);
                if (!physical.StartsWith(physicalRoot, OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal))
                    errors.Add($"Loaded module resolves outside this deployment: {module.Path} -> {physical}");
                using FileStream stream = File.OpenRead(physical);
                using SHA256 sha = SHA256.Create();
                string hash = Convert.ToHexString(sha.ComputeHash(stream));
                rows.Add(new { file = name, path = module.Path, physical_path = physical, source = module.Source, sha256 = hash });
                if (!seen.Add(name)) errors.Add($"Duplicate loaded native basename: {name}");
                if (!expected.TryGetValue(name, out var asset)) errors.Add($"Undeclared OCCT native module: {name}");
                else
                {
                    string expectedPath = Path.Combine(root, asset.RelativePath.Replace('/', Path.DirectorySeparatorChar));
                    if (!paths.Equals(physical, LoadedNativeModules.PhysicalPath(expectedPath)))
                        errors.Add($"Loaded module path differs from {asset.RelativePath}: {module.Path}");
                    if (!hash.Equals(asset.Hash, StringComparison.OrdinalIgnoreCase)) errors.Add($"Loaded module hash differs: {name}");
                }
            }
        }
        catch (Exception error) { errors.Add($"Loaded module collection failed: {error}"); }
        foreach (var item in expected.Where(item => item.Value.Kind == "bridge"))
            if (!seen.Contains(item.Key)) errors.Add($"ABI-called bridge is absent from loaded modules: {item.Key}");
        File.WriteAllText(report, JsonSerializer.Serialize(new { status = errors.Count == 0 ? "passed" : "failed", modules = rows, errors,
            scope = "Synchronous post-consumer loader snapshot; no concurrent application native unload is supported.",
            packaged_but_not_loaded = expected.Keys.Where(name => !seen.Contains(name)).ToArray() }, new JsonSerializerOptions { WriteIndented = true }));
        if (errors.Count != 0) throw new InvalidOperationException(string.Join(Environment.NewLine, errors));
    }

    internal static int ExpectError(string report, string expectedType, string expectedMessage)
    {
        report = Path.GetFullPath(report);
        if (File.Exists(report)) throw new IOException("Use a new negative-case report path.");
        Directory.CreateDirectory(Path.GetDirectoryName(report)!);
        Exception? actual = null;
        try { OcctRuntime.Initialize(); }
        catch (Exception error) { actual = error; }
        bool passed = actual is not null && actual.GetType().Name == expectedType
            && actual.Message.Contains(expectedMessage, StringComparison.Ordinal)
            && !OcctRuntime.IsInitialized;
        File.WriteAllText(report, JsonSerializer.Serialize(new
        {
            status = passed ? "passed" : "failed",
            scenario = "deployment-negative",
            expected_type = expectedType,
            expected_message_fragment = expectedMessage,
            actual_error = actual?.ToString(),
            application_directory = AppContext.BaseDirectory,
            native_call_attempted = false,
        }, new JsonSerializerOptions { WriteIndented = true }));
        return passed ? 0 : 1;
    }
}
