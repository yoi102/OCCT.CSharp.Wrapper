using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

// This executable is a child-process diagnostic. The current OCCT destructor
// calls Tcl_Exit; the parent must check both reports, not only the exit code.
if (args.Length != 3) return 2;
if (args.Any(File.Exists)) throw new IOException("Use new Draw fixture report paths.");
Draw_Interpretor? interpreter = null;
try
{
    OCCTFoundation.OcctWrapperBeginMemberTrace();
    interpreter = new Draw_Interpretor();
    interpreter.Init();
    void Evaluate(string script)
    {
        if (interpreter.Eval(script) != 0)
            throw new InvalidOperationException("Tcl evaluation failed: " + script);
    }
    Evaluate("if {[expr {6 * 7}] != 42} {error {arithmetic failed}}");
    var factories = new (string Type, string Command, Action<Draw_Interpretor> Register)[]
    {
        (nameof(XSDRAWDE), "ReadFile", XSDRAWDE.Factory),
        (nameof(XSDRAWGLTF), "readgltf", XSDRAWGLTF.Factory),
        (nameof(XSDRAWIGES), "igesread", XSDRAWIGES.Factory),
        (nameof(XSDRAWOBJ), "readobj", XSDRAWOBJ.Factory),
        (nameof(XSDRAWPLY), "writeply", XSDRAWPLY.Factory),
        (nameof(XSDRAWSTEP), "stepread", XSDRAWSTEP.Factory),
        (nameof(XSDRAWVRML), "loadvrml", XSDRAWVRML.Factory),
    };
    foreach (var factory in factories)
        Evaluate($"if {{[llength [info commands {factory.Command}]] != 0}} {{error {{command already exists}}}}");
    foreach (var factory in factories)
    {
        factory.Register(interpreter);
        Evaluate($"if {{[llength [info commands {factory.Command}]] != 1}} {{error {{factory did not register command}}}}");
    }
    var modules = new List<object>();
    var artifacts = new Dictionary<string, string>();
    foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
    {
        string name = Path.GetFileName(module.FileName);
        bool bridge = name.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase) &&
            name.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase);
        if (!name.StartsWith("TK", StringComparison.OrdinalIgnoreCase) &&
            !bridge &&
            !name.Equals("tcl86t.dll", StringComparison.OrdinalIgnoreCase)) continue;
        if (!string.Equals(Path.GetDirectoryName(module.FileName),
            AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Draw loaded an image outside the current deployment: " + name);
        modules.Add(new { file = name, path = module.FileName,
            sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
    }
    foreach (string path in Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll"))
        artifacts[Path.GetFileName(path)] = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    var options = new JsonSerializerOptions { WriteIndented = true };
    File.WriteAllText(args[0], JsonSerializer.Serialize(new
    {
        status = "passed_factory_calls_before_disposal_only",
        abi = args[2],
        binding_artifacts = artifacts,
        member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
        results = new[] { new { name = "seven-real-draw-factories", status = "passed",
            binding_ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries) } },
        factories = factories.Select(f => new { native = f.Type, registered_command = f.Command }).ToArray(),
        modules,
        disposal = "about_to_invoke_native_destructor_in_this_child_process",
    }, options));
    Console.WriteLine("DRAW_FACTORY_CALLS_COMPLETED_BEFORE_DISPOSAL");
    Console.Out.Flush();
    interpreter.Dispose();
    File.WriteAllText(args[1], "Native Draw destructor returned to managed code.");
    return 0;
}
catch (Exception error)
{
    File.WriteAllText(args[0] + ".failure.txt", error.ToString());
    Console.Error.WriteLine(error);
    Console.Error.Flush();
    Environment.Exit(23);
    return 23;
}
finally
{
    GC.KeepAlive(interpreter);
}
