using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 3 || File.Exists(args[0]) || File.Exists(args[1])) return 2;
if (OCCTFoundation.OcctWrapperAbiFingerprint() != args[2]) return 3;
OCCTFoundation.OcctWrapperBeginMemberTrace();
for (int iteration = 0; iteration < 10000; iteration++)
{
    using var box = new SubscriptBox(7, 13);
    using var read = box.OperatorIndex(0);
    using var mutable = box.OperatorIndexMutable(1);
    if (read.Number() != 7 || mutable.Number() != 13 || box.MutableCalls() != 1)
        throw new InvalidOperationException("Const or mutable native subscript was lost or redirected.");
    read.SetNumber(19);
    using (var unchanged = box.OperatorIndex(0))
        if (unchanged.Number() != 7 || box.MutableCalls() != 1) throw new InvalidOperationException("Reference result borrowed storage or const access called mutable overload.");
    box.SetValue(0, read);
    using (var changed = box.OperatorIndex(0))
        if (changed.Number() != 19) throw new InvalidOperationException("Native mutation was not visible to the subscript.");
    using var replacement = new SubscriptValue(31);
    box.SetValue(1, replacement);
    replacement.Dispose();
    bool disposedArgument = false;
    try { box.SetValue(1, replacement); } catch (ObjectDisposedException) { disposedArgument = true; }
    using (var changed = box.OperatorIndex(1))
        if (!disposedArgument || changed.Number() != 31) throw new InvalidOperationException("Indexed native value depended on a disposed input or accepted it again.");
    bool range = false;
    try { using var invalid = box.OperatorIndex(-1); } catch (ArgumentOutOfRangeException) { range = true; }
    if (!range) throw new InvalidOperationException("Native subscript exception was lost.");
    using (var afterError = box.OperatorIndexMutable(0))
        if (afterError.Number() != 19) throw new InvalidOperationException("Subscript error contaminated recovery.");
    box.Dispose();
    if (read.Number() != 19 || mutable.Number() != 13) throw new InvalidOperationException("Subscript result depended on disposed source.");
    bool disposed = false;
    try { using var invalid = box.OperatorIndex(0); } catch (ObjectDisposedException) { disposed = true; }
    if (!disposed) throw new InvalidOperationException("Disposed subscript receiver reached native code.");

    using var owner = Handle_SubscriptObject.Create(29);
    using var element = owner.OperatorIndex(0);
    using var shared = owner.OperatorIndexMutable(SubscriptKind.Share);
    using var empty = owner.OperatorIndexMutable(SubscriptKind.Empty);
    if (element.Number() != 29 || !owner.IsSameHandle(shared) || !empty.IsNull())
        throw new InvalidOperationException("Handle subscript result did not preserve value/shared/null ownership.");
    range = false;
    try { using var invalid = owner.OperatorIndexMutable(SubscriptKind.High); } catch (ArgumentOutOfRangeException) { range = true; }
    bool nullHandle = false;
    try { using var invalid = empty.OperatorIndex(0); } catch (InvalidOperationException) { nullHandle = true; }
    if (!range || !nullHandle) throw new InvalidOperationException("Wide enum or null Handle subscript guard failed.");
    owner.Dispose();
    using var sharedElement = shared.OperatorIndex(0);
    if (element.Number() != 29 || sharedElement.Number() != 29) throw new InvalidOperationException("Shared Handle or copied element lost its native owner.");

    using var stats = SubscriptFactory.MakeStats(0x8000000000000017UL, 1.25);
    using var defaults = new Graphic3d_FrameStatsDataTmp();
    using var baseDefaults = new Graphic3d_FrameStatsData();
    using var copy = new Graphic3d_FrameStatsData(stats);
    var counter = (Graphic3d_FrameStatsCounter)0;
    var timer = (Graphic3d_FrameStatsTimer)0;
    if (stats.OperatorIndexMutable(counter) != 0x8000000000000017UL || stats.OperatorIndexMutable(timer) != 1.25 ||
        copy.OperatorIndex(counter) != stats.OperatorIndexMutable(counter) || copy.OperatorIndex(timer) != stats.OperatorIndexMutable(timer) ||
        defaults.OperatorIndexMutable(counter) != 0 || baseDefaults.OperatorIndex(counter) != 0)
        throw new InvalidOperationException("Actual OCCT enum overload or scalar width changed.");
    defaults.Reset();
    baseDefaults.Reset();
    stats.Dispose();
    if (copy.OperatorIndex(counter) != 0x8000000000000017UL || copy.OperatorIndex(timer) != 1.25)
        throw new InvalidOperationException("Actual OCCT copied stats depend on disposed source.");
}
var ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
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
File.WriteAllText(args[0], JsonSerializer.Serialize(new { status = "passed", abi = args[2], iterations = 10000, binding_artifacts = artifacts,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    results = new[] { new { name = "subscript-native-value-handle-overloads", status = "passed", binding_ids = ids } } }, options));
Console.WriteLine("PASS native subscript const/mutable, independent values, shared/null Handles and actual OCCT enum overloads; iterations=10000");
return 0;
