using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 3 || File.Exists(args[0]) || File.Exists(args[1])) return 2;
if (OCCTTopology.OcctWrapperAbiFingerprint() != args[2]) return 3;
OCCTFoundation.OcctWrapperBeginMemberTrace();
for (int iteration = 0; iteration < 10000; iteration++)
{
    using var empty = new BRepGraph_UsagePath();
    using var capacity = new BRepGraph_UsagePath(3UL);
    using var first = UsagePathFixture.Make(1, 2);
    using var same = UsagePathFixture.Make(1, 2);
    using var different = UsagePathFixture.Make(1, 3);
    using var shorter = UsagePathFixture.Make(1, -1);
    using var copy = new BRepGraph_UsagePath(first);
    if (!empty.IsEmpty() || empty.Size() != 0 || !empty.IsEqual(capacity) || empty.HashCode() != capacity.HashCode() ||
        first.Size() != 2 || first.IsEmpty() || !first.IsEqual(same) || !first.OperatorEqual(copy) ||
        first.IsEqual(different) || first.OperatorEqual(different) || first.IsEqual(shorter) ||
        first.HashCode() != same.HashCode() || first.HashCode() != copy.HashCode())
        throw new InvalidOperationException("OCCT usage-path comparison/hash semantics changed.");
    _ = shorter.HashCode(); // exercise the original one-step hash branch too.
    first.Clear();
    first.Dispose();
    first.Dispose();
    if (copy.Size() != 2 || !copy.IsEqual(same)) throw new InvalidOperationException("Copied path depends on disposed source.");
    bool receiver = false, argument = false;
    try { first.HashCode(); } catch (ObjectDisposedException) { receiver = true; }
    try { copy.IsEqual(first); } catch (ObjectDisposedException) { argument = true; }
    if (!receiver || !argument) throw new InvalidOperationException("Disposed usage path reached native code.");
}
var bindingIds = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll")
    .ToDictionary(p => Path.GetFileName(p)!, p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (!name.StartsWith("TK", StringComparison.Ordinal) && !name.EndsWith(".Native.dll", StringComparison.Ordinal)) continue;
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
var options = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, options));
File.WriteAllText(args[0], JsonSerializer.Serialize(new { status = "passed", iterations = 10000, abi = args[2], binding_artifacts = artifacts,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    results = new[] { new { name = "usage-path-pristine-native-definitions", status = "passed", binding_ids = bindingIds } } }, options));
Console.WriteLine("PASS OCCT usage-path native comparison/hash, independent copies and disposal; iterations=10000");
return 0;
