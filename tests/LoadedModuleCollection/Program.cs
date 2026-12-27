using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 1) throw new ArgumentException("Usage: LoadedModuleCollection <new-result.json>");
string report = Path.GetFullPath(args[0]);
if (File.Exists(report)) throw new IOException("Use a new result path.");
Directory.CreateDirectory(Path.GetDirectoryName(report)!);
var results = new List<object>();
bool failed = false;
void Run(string name, Action action)
{
    try { action(); results.Add(new { name, status = "passed" }); }
    catch (Exception error) { failed = true; results.Add(new { name, status = "failed", error = error.ToString() }); }
    File.WriteAllText(report, JsonSerializer.Serialize(new { runtime = RuntimeInformation.FrameworkDescription,
        architecture = RuntimeInformation.ProcessArchitecture.ToString(), results }, new JsonSerializerOptions { WriteIndented = true }));
}

Run("actual-coreclr-loader-path-and-hash", () =>
{
    string library = OperatingSystem.IsWindows() ? "coreclr.dll" : OperatingSystem.IsLinux() ? "libcoreclr.so" : "libcoreclr.dylib";
    var images = LoadedNativeModules.Snapshot().Where(image => Path.GetFileName(image.Path).Equals(library, StringComparison.OrdinalIgnoreCase)).ToArray();
    if (images.Length != 1) throw new InvalidOperationException($"Expected one loaded {library}, observed {images.Length}.");
    string actual = LoadedNativeModules.PhysicalPath(images[0].Path);
    string expected = LoadedNativeModules.PhysicalPath(Path.Combine(RuntimeEnvironment.GetRuntimeDirectory(), library));
    var comparer = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;
    if (!comparer.Equals(actual, expected)) throw new InvalidOperationException($"Loader path differs: {actual} / {expected}");
    using FileStream left = File.OpenRead(actual), right = File.OpenRead(expected);
    if (!SHA256.HashData(left).SequenceEqual(SHA256.HashData(right))) throw new InvalidOperationException("Loaded CLR hash differs from the runtime directory.");
});

if (!OperatingSystem.IsWindows()) Run("physical-path-resolves-directory-and-file-symlinks", () =>
{
    string directory = Path.Combine(Path.GetTempPath(), "occt-loaded-images-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(directory);
    try
    {
        string real = Directory.CreateDirectory(Path.Combine(directory, "real")).FullName;
        string original = Path.Combine(real, "image");
        File.WriteAllText(original, "Path-resolution fixture, not a shared library.");
        Directory.CreateSymbolicLink(Path.Combine(directory, "linked-directory"), real);
        File.CreateSymbolicLink(Path.Combine(real, "linked-file"), original);
        string actual = LoadedNativeModules.PhysicalPath(Path.Combine(directory, "linked-directory", "linked-file"));
        if (actual != LoadedNativeModules.PhysicalPath(original)) throw new InvalidOperationException("Path components were not resolved.");
    }
    finally { Directory.Delete(directory, recursive: true); }
});

return failed ? 1 : 0;
