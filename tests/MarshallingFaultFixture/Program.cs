using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 4 || args[0] is not ("output" or "input" or "default" or "allocation")) return 2;
if (File.Exists(args[1]) || File.Exists(args[2]) || File.Exists(args[1] + ".before.json")) throw new IOException("Use new marshalling-fault report paths.");
if (OperatingSystem.IsWindows()) NativeDiagnostics.SetErrorMode(0x0001 | 0x0002 | 0x8000);
var jsonOptions = new JsonSerializerOptions { WriteIndented = true };
OCCTFoundation.OcctWrapperBeginMemberTrace();
using (var anchor = new NestedFixture_Consumer(0))
using (var input = new NestedFixture_FaultValue(7))
{
    File.WriteAllText(args[1] + ".before.json", JsonSerializer.Serialize(new { status = "before_fault", mode = args[0] }, jsonOptions));
    for (int iteration = 0; iteration < 10; iteration++)
    {
        if (args[0] == "allocation")
        {
            NestedFixture_FaultValue.ArmAllocationFailure(true);
            for (int stage = 0; stage < 3; stage++)
            {
                NestedFixture_FaultValue.Reset(stage == 0 ? 2 : stage == 1 ? 1 : 0,stage == 2);
                bool caught = false;
                try
                {
                    if (stage == 0) { using var invalid = NestedFixture_FaultValue.Make(17); }
                    else if (stage == 1) { NestedFixture_FaultValue.Consume(input); }
                    else { using var invalid = new NestedFixture_FaultValue(); }
                }
                catch (OutOfMemoryException) { caught = true; }
                if (!caught) throw new InvalidOperationException("A controlled std::bad_alloc was not translated at stage " + stage);
            }
            NestedFixture_FaultValue.ArmAllocationFailure(false);
        }
        else if (args[0] == "default")
        {
            NestedFixture_FaultValue.Reset(0,true);
            // These operations require copying, never default construction.
            if (NestedFixture_FaultValue.Consume(input) != 7) throw new InvalidOperationException("Value input changed.");
            using var made = NestedFixture_FaultValue.Make(13);
            if (made.Number() != 13) throw new InvalidOperationException("Value result changed.");
            bool caught = false;
            try { using var invalid = new NestedFixture_FaultValue(); }
            catch (ApplicationException error) when (error.Message.Contains("fault-default", StringComparison.Ordinal)) { caught = true; }
            if (!caught) throw new InvalidOperationException("Actual default-constructor failure was not translated.");
        }
        else
        {
            NestedFixture_FaultValue.Reset(args[0] == "output" ? 2 : 1,false);
            bool caught = false;
            try
            {
                if (args[0] == "output") { using var invalid = NestedFixture_FaultValue.Make(17); }
                else { NestedFixture_FaultValue.Consume(input); }
            }
            catch (ApplicationException error) when (error.Message.Contains("fault-copy-or-assign", StringComparison.Ordinal)) { caught = true; }
            if (!caught) throw new InvalidOperationException("Native copy failure was not translated: " + args[0]);
        }
        NestedFixture_FaultValue.Reset(0,false);
        using (var recovered = NestedFixture_FaultValue.Make(23))
            if (recovered.Number() != 23 || NestedFixture_FaultValue.Consume(input) != 7)
                throw new InvalidOperationException("A pending exception contaminated the next call.");
        if (NestedFixture_FaultValue.Live() != 1) throw new InvalidOperationException("Failed value marshalling leaked or double-destroyed a native object.");
    }
}
if (NestedFixture_FaultValue.Live() != 0) throw new InvalidOperationException("The input value did not release its native object.");
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll")
    .ToDictionary(p => Path.GetFileName(p) ?? throw new InvalidOperationException("Missing artifact name."),
                  p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
File.WriteAllText(args[1],JsonSerializer.Serialize(new { abi = args[3],binding_artifacts = artifacts,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios", results = new[] {
        new { name = "native-value-marshalling-fault-" + args[0],status = "passed",binding_ids =
            OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries) } } },jsonOptions));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (!(name.StartsWith("OCCT.Wrapper.",StringComparison.OrdinalIgnoreCase) && name.EndsWith(".Native.dll",StringComparison.OrdinalIgnoreCase)) &&
        !name.StartsWith("TK",StringComparison.OrdinalIgnoreCase)) continue;
    if (!string.Equals(Path.GetDirectoryName(module.FileName),AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar),StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("Fault fixture loaded a nonlocal native image: " + name);
    modules.Add(new { file = name,path = module.FileName,sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
File.WriteAllText(args[2],JsonSerializer.Serialize(new { status = "passed",modules },jsonOptions));
Console.WriteLine("PASS native value marshalling fault, recovery and scoped live count: " + args[0]);
return 0;

static class NativeDiagnostics
{
    [DllImport("kernel32.dll")]
    internal static extern uint SetErrorMode(uint mode);
}
