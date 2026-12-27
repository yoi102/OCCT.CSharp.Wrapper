using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 4) return 2;
string suffix = args[0].EndsWith("-occt-memory", StringComparison.Ordinal) ? "-occt-memory" : args[0].EndsWith("-range", StringComparison.Ordinal) ? "-range" : args[0].EndsWith("-runtime", StringComparison.Ordinal) ? "-runtime" : "";
string mode = suffix.Length == 0 ? args[0] : args[0][..^suffix.Length];
bool registryMode = mode.StartsWith("registry-", StringComparison.Ordinal);
int registryAllocation = mode.EndsWith("-second", StringComparison.Ordinal) ? 2 : 1;
if (registryMode && registryAllocation == 2) mode = mode[..^7];
if (mode is not ("constructor" or "input" or "output" or "ownership" or "refresh-copy" or "refresh-constructor" or "refresh-scalar" or "double" or "registry-constructor" or "registry-output" or "registry-copy")) return 2;
int failureKind = args[0].EndsWith("-occt-memory", StringComparison.Ordinal) ? 3 : args[0].EndsWith("-range", StringComparison.Ordinal) ? 1 : args[0].EndsWith("-runtime", StringComparison.Ordinal) ? 2 : 0;
Type expected = mode == "double" ? typeof(ApplicationException) : failureKind == 1 ? typeof(ArgumentOutOfRangeException) : failureKind == 2 ? typeof(ApplicationException) : typeof(OutOfMemoryException);
if (File.Exists(args[1]) || File.Exists(args[2]) || File.Exists(args[1] + ".before.json")) throw new IOException("Use new fault receipt paths.");
if (OperatingSystem.IsWindows()) NativeDiagnostics.SetErrorMode(0x0001 | 0x0002 | 0x8000);
var options = new JsonSerializerOptions { WriteIndented = true };
if (OCCTFoundation.OwnerFaultAbi() != args[3]) throw new InvalidOperationException("Fault fixture ABI differs.");
void Counts(int expected, int nativeOwners = -1)
{
    if (OwnerFaultControl.Live() != expected || OwnerFaultControl.Proxies() != expected ||
        OwnerFaultControl.Identities() != expected || OwnerFaultControl.Owners() != expected ||
        OwnerFaultControl.NativeOwners() != (nativeOwners < 0 ? expected : nativeOwners))
        throw new InvalidOperationException("Fault leaked native values, registry proxies, identities or retained owners.");
}
Counts(0);
OCCTFoundation.OcctWrapperBeginMemberTrace();
OwnerFaultControl.SetFailureKind(failureKind);
int Fail(string message, Exception? actual)
{
    File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "failed", mode = args[0], expected = expected.FullName,
        actual = actual?.GetType().FullName, message, detail = actual?.Message, native_live = OwnerFaultControl.Live(),
        proxies = OwnerFaultControl.Proxies(), identities = OwnerFaultControl.Identities(), owners = OwnerFaultControl.Owners(),
        native_owners = OwnerFaultControl.NativeOwners() }, options));
    return 1;
}
void Recovery(TrackedFault sourceProxy)
{
    OwnerFaultControl.ArmRegistryFault(0);
    if (OwnerFaultControl.RegistryFaultCalls() != 0) throw new InvalidOperationException("Registry allocator fault state did not reset.");
    OwnerFaultControl.ArmRefreshFault(sourceProxy, false);
    int before = OwnerFaultControl.NativeCalls();
    using (var recovered = TrackedFault.Make(23))
    using (var copied = new TrackedFault(recovered))
    {
        if (recovered.Number() != 23 || copied.Number() != 23 || TrackedFault.Consume(sourceProxy) != 7 || recovered.MaybeFail(false) != 23)
            throw new InvalidOperationException("A pending exception contaminated normal recovery calls.");
        using (var snapshot = recovered.Snapshot())
        {
            if (snapshot.Number() != 23) throw new InvalidOperationException("Normal instance value return changed.");
        }
        bool nativeError = false;
        try { recovered.MaybeFail(true); }
        catch (ApplicationException error) when (error.Message.Contains("controlled-action-failure", StringComparison.Ordinal)) { nativeError = true; }
        if (!nativeError || recovered.Number() != 23) throw new InvalidOperationException("An ordinary action failure invalidated a successfully refreshed proxy.");
        Counts(3, 2);
        recovered.Dispose();
        Counts(2);
        if (copied.Number() != 23) throw new InvalidOperationException("Copied tracked result lost its native owner after source disposal.");
        copied.Dispose();
        copied.Dispose();
        bool rejected = false;
        try { TrackedFault.Consume(copied); } catch (ObjectDisposedException) { rejected = true; }
        if (!rejected) throw new InvalidOperationException("Disposed tracked argument was accepted.");
    }
    if (OwnerFaultControl.NativeCalls() <= before) throw new InvalidOperationException("No native recovery calls were observed.");
    Counts(1);
}
File.WriteAllText(args[1] + ".before.json", JsonSerializer.Serialize(new { mode = args[0], status = "before_fault" }, options));
if (registryMode)
{
    using var input = new TrackedFault(7);
    for (int iteration = 0; iteration < 10; iteration++)
    {
        OwnerFaultControl.ArmRegistryFault(registryAllocation);
        Exception? actual = null;
        try
        {
            if (mode == "registry-constructor") { using var invalid = new TrackedFault(11); }
            else if (mode == "registry-copy") { using var invalid = new TrackedFault(input); }
            else { using var invalid = TrackedFault.Make(13); }
        }
        catch (Exception error) { actual = error; }
        int allocations = OwnerFaultControl.RegistryFaultCalls();
        OwnerFaultControl.ArmRegistryFault(0);
        OwnerFaultControl.Reset(0, false);
        if (actual?.GetType() != typeof(OutOfMemoryException) || allocations != registryAllocation)
            return Fail("A real measured registry allocation failure did not reach C# as OutOfMemoryException", actual);
        Counts(1);
        Recovery(input);
    }
}
else if (mode.StartsWith("refresh-", StringComparison.Ordinal) || mode == "double")
{
    for (int iteration = 0; iteration < 10; iteration++)
    {
        using (var input = new TrackedFault(7))
        {
            OwnerFaultControl.ArmRefreshFault(input, true);
            Exception? actual = null;
            try
            {
                if (mode == "refresh-copy") { using var invalid = input.Snapshot(); }
                else if (mode == "refresh-constructor") { using var invalid = new TrackedFault(input); }
                else if (mode == "refresh-scalar") { input.Number(); }
                else { input.MaybeFail(true); }
            }
            catch (Exception error) { actual = error; }
            finally { OwnerFaultControl.Reset(0, false); }
            if (actual is null || actual.GetType() != expected) return Fail("Wrong refresh error type", actual);
            try { Counts(1); }
            catch (InvalidOperationException error) { return Fail(error.Message, actual); }
            if (mode == "double" && (!actual.Message.Contains("controlled-action-failure", StringComparison.Ordinal) ||
                !(actual.Message.Contains("controlled-owner-", StringComparison.Ordinal) || actual.Message.Contains("bad allocation", StringComparison.Ordinal))))
                return Fail("The combined error lost an action or owner-refresh cause", actual);
            int before = OwnerFaultControl.NativeCalls();
            bool receiver = false, parameter = false, constructor = false;
            try { input.Number(); } catch (InvalidOperationException) { receiver = true; }
            try { TrackedFault.Consume(input); } catch (InvalidOperationException) { parameter = true; }
            try { using var invalidCopy = new TrackedFault(input); } catch (InvalidOperationException) { constructor = true; }
            if (!receiver || !parameter || !constructor || before != OwnerFaultControl.NativeCalls())
                return Fail("An owner-invalidated proxy reached native code", actual);
            input.Dispose();
            input.Dispose();
        }
        Counts(0);
        using (var fresh = new TrackedFault(7)) { Recovery(fresh); }
        Counts(0);
    }
}
else
{
    using var input = new TrackedFault(7);
    Counts(1);
    for (int iteration = 0; iteration < 10; iteration++)
    {
        OwnerFaultControl.Reset(mode == "input" ? 1 : mode == "output" ? 2 : 0, mode is "constructor" or "ownership");
        Exception? actual = null;
        try
        {
            if (mode == "constructor") { using var invalid = new TrackedFault(11); }
            else if (mode == "input") { TrackedFault.Consume(input); }
            else { using var invalid = TrackedFault.Make(13); }
        }
        catch (Exception error) { actual = error; }
        finally { OwnerFaultControl.Reset(0, false); }
        if (actual is null || actual.GetType() != expected) return Fail("Wrong copy or acquisition error type", actual);
        Counts(1);
        Recovery(input);
    }
}
Counts(0);
var bindingIds = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll")
    .ToDictionary(p => Path.GetFileName(p) ?? throw new InvalidOperationException("Missing artifact name."),
                  p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (name != "TKernel.dll" && name != "OCCT.Wrapper.Foundation.Native.dll") continue;
    if (!string.Equals(Path.GetDirectoryName(module.FileName), AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("A nonlocal fixture dependency was loaded.");
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
File.WriteAllText(args[2], JsonSerializer.Serialize(new { status = "passed", modules }, options));
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", mode = args[0], iterations = 10,
    native_live = OwnerFaultControl.Live(), proxies = OwnerFaultControl.Proxies(), identities = OwnerFaultControl.Identities(), owners = OwnerFaultControl.Owners(), native_owners = OwnerFaultControl.NativeOwners(),
    abi = args[3], binding_artifacts = artifacts, member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    results = new[] { new { name = "tracked-allocation-fault-" + args[0], status = "passed", binding_ids = bindingIds } } }, options));
Console.WriteLine("PASS tracked native " + args[0] + " allocation failure, recovery and exact registry/live counts");
return 0;

static class NativeDiagnostics
{
    [DllImport("kernel32.dll")]
    internal static extern uint SetErrorMode(uint flags);
}
