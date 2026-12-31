using System.Diagnostics;
using System.Text.Json;
using OCCT;

if (args.Length == 4 && args[0] == "--expect-deployment-error")
    return DeploymentCases.ExpectError(args[1], args[2], args[3]);
if (SweepCases.IsChild(args))
    return SweepCases.Child(args);
// Every case but the sweep runs while another thread collects and finalizes without a pause: a proxy that the native side still
// needs, but that nothing keeps alive, is then finalized in the middle of the case.
bool collecting = args.Length == 3 && args[2] == "--collect-continuously";
bool noSweep = args.Length == 3 && args[2] == "--no-sweep";
if (args.Length != 2 && !collecting && !noSweep)
{
    Console.Error.WriteLine("Usage: Production.Consumer <new-result.json> <work-directory> [--collect-continuously | --no-sweep]");
    return 2;
}
string report = Path.GetFullPath(args[0]);
if (File.Exists(report)) throw new IOException("Use a new report path; previous evidence must be retained.");
string work = Path.GetFullPath(args[1]);
Directory.CreateDirectory(work);
Directory.CreateDirectory(Path.GetDirectoryName(report)!);
var results = new List<object>();
var bindingArtifacts = new Dictionary<string, string>();
string[] bridgeAbiChecks = [];
bool failed = false;
void Save() => File.WriteAllText(report, JsonSerializer.Serialize(new
{
    schema_version = 1,
    process_architecture = System.Runtime.InteropServices.RuntimeInformation.ProcessArchitecture.ToString(),
    os_architecture = System.Runtime.InteropServices.RuntimeInformation.OSArchitecture.ToString(),
    os_description = System.Runtime.InteropServices.RuntimeInformation.OSDescription,
    framework = System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,
    application_directory = AppContext.BaseDirectory,
    working_directory = Environment.CurrentDirectory,
    abi = OcctRuntime.AbiFingerprint,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    collect_continuously = collecting,
    sweep_skipped = collecting || noSweep,
    collections = GC.CollectionCount(2),
    binding_artifacts = bindingArtifacts,
    bridge_abi_checks = bridgeAbiChecks,
    results,
}, new JsonSerializerOptions { WriteIndented = true }));
void Run(string name, Action action, bool trace = true)
{
    using var process = Process.GetCurrentProcess();
    object MemorySnapshot()
    {
        process.Refresh();
        return new { private_bytes = process.PrivateMemorySize64, working_set_bytes = process.WorkingSet64,
                     managed_heap_bytes = GC.GetTotalMemory(false), managed_allocated_bytes = GC.GetTotalAllocatedBytes(),
                     generation_collections = new[] { GC.CollectionCount(0), GC.CollectionCount(1), GC.CollectionCount(2) } };
    }
    object memoryBefore = MemorySnapshot();
    int position = results.Count;
    results.Add(new { name, status = "running" });
    Save(); // A native crash must leave the specific case marked running.
    var watch = Stopwatch.StartNew();
    bool tracing = false;
    try
    {
        if (trace) { OCCTFoundation.OcctWrapperBeginMemberTrace(); tracing = true; }
        action();
        string[] bindings = trace ? [.. OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries)
                                        .Concat(SweepCases.TakeChildBindings()).Distinct(StringComparer.Ordinal)] : [];
        tracing = false;
        results[position] = new { name, status = "passed", elapsed_ms = watch.Elapsed.TotalMilliseconds, binding_ids = bindings,
                                 memory_before = memoryBefore, memory_after = MemorySnapshot(),
                                 memory_scope = "process_and_managed_observations_not_native_leak_proof" };
    }
    catch (Exception error)
    {
        failed = true;
        if (tracing)
        {
            try { OCCTFoundation.OcctWrapperEndMemberTrace(); }
            catch (Exception traceError) { error = new AggregateException(error, traceError); }
        }
        results[position] = new { name, status = "failed", error = error.ToString(), elapsed_ms = watch.Elapsed.TotalMilliseconds,
                                 memory_before = memoryBefore, memory_after = MemorySnapshot() };
    }
    Save();
}

Run("deployment-and-bridge-abi", () =>
{
    OcctRuntime.Initialize();
    OcctRuntime.CheckModuleAbi("Foundation", OCCTFoundation.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("Geometry", OCCTGeometry.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("Topology", OCCTTopology.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("Modeling", OCCTModeling.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("Mesh", OCCTMesh.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("Visualization", OCCTVisualization.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("OCAF", OCCTOCAF.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("DataExchange", OCCTDataExchange.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("STEP", OCCTSTEP.OcctWrapperAbiFingerprint());
    OcctRuntime.CheckModuleAbi("XDE", OCCTXDE.OcctWrapperAbiFingerprint());
    bridgeAbiChecks = DeploymentCases.CheckAllBridgeAbis();
}, trace: false);
if (failed) return 1;
foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies().Where(a => a.GetName().Name?.StartsWith("OCCT.Wrapper.", StringComparison.Ordinal) == true))
    bindingArtifacts[Path.GetFileName(assembly.Location)] = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(assembly.Location)));
string nativeDirectory = Path.Combine(AppContext.BaseDirectory, "occt", "native");
string bridgeSearchDir = Directory.Exists(nativeDirectory) ? nativeDirectory : AppContext.BaseDirectory;
foreach (string library in Directory.EnumerateFiles(bridgeSearchDir, "*OCCT.Wrapper.*.Native.*"))
    bindingArtifacts[Path.GetFileName(library)] = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(library)));
if (collecting)
    new Thread(() =>
    {
        while (true)
        {
            GC.Collect();
            GC.WaitForPendingFinalizers();
        }
    }) { IsBackground = true, Name = "Continuous collection" }.Start();
foreach ((string name, Action action) in FoundationCases.All()) Run(name, action);
foreach ((string name, Action action) in LifetimeCases.All()) Run(name, action);
foreach ((string name, Action action) in ContainerCases.All()) Run(name, action);
foreach ((string name, Action action) in GeometryCases.All()) Run(name, action);
foreach ((string name, Action action) in IntersectionCases.All()) Run(name, action);
foreach ((string name, Action action) in ReviewedInputCases.All()) Run(name, action);
foreach ((string name, Action action) in RetainedTextCases.All()) Run(name, action);
foreach ((string name, Action action) in EvaluatorCases.All()) Run(name, action);
foreach ((string name, Action action) in BaseViewCases.All()) Run(name, action);
foreach ((string name, Action action) in Full05Cases.All()) Run(name, action);
foreach ((string name, Action action) in KeptReferenceCases.All()) Run(name, action);
foreach ((string name, Action action) in ModelingCases.All(work)) Run(name, action);
foreach ((string name, Action action) in OcafCases.All(work)) Run(name, action);
foreach ((string name, Action action) in XdeCases.All(work)) Run(name, action);
foreach ((string name, Action action) in MeshCases.All()) Run(name, action);
foreach ((string name, Action action) in MeshIteratorCases.All()) Run(name, action);
foreach ((string name, Action action) in DocumentCursorCases.All()) Run(name, action);
foreach ((string name, Action action) in CoverageRuleCases.All()) Run(name, action);
foreach ((string name, Action action) in ModuleRuntimeCases.All(work)) Run(name, action);
foreach ((string name, Action action) in RuleRuntimeCases.All(work)) Run(name, action);
foreach ((string name, Action action) in WorkflowCases.All(work)) Run(name, action);
foreach ((string name, Action action) in RenderCases.All()) Run(name, action);
if (!collecting && !noSweep)
    foreach ((string name, Action action) in SweepCases.All(work)) Run(name, action);
Run("actual-loaded-native-modules", () => DeploymentCases.CheckLoadedModules(Path.Combine(work, "loaded-native-modules.json")));
return failed ? 1 : 0;
