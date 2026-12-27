// D180: stress of proxy destruction on several threads, against packed wrapper packages.
//
// Up to 8.0.1-preview.16 a generated proxy destructor (CSharp_OCCT_delete_<T>) freed the native proxy, only then removed it
// from the owner registry, and then refreshed the deleted proxy's call frame when its address was registered. A proxy that
// another thread allocated at the freed address in between was then read as the deleted type: a TDF_Label refresh followed a
// garbage label node (access violation), a handle refresh of another type iterated garbage (a hang), or the other thread's
// registration was erased. Cadoryx found this in its integration dumps of 2026-12-03 (its tools/OwnerRegistryRaceProbe; this
// probe follows the same design without Cadoryx code). tests/NativeOwnership/ConcurrentDeleteCases.cxx is the deterministic
// native test of the same orderings.
//
// Label threads and geometry threads share no OCCT object, only the wrapper's process-wide registry and the heap:
// - serial: both kinds of work interleaved on one thread (control: nothing runs between a free and its refresh);
// - one-core: all threads on processor 0, geometry threads at a higher priority waking every millisecond, so they preempt a
//   label thread at arbitrary points and take the block it just freed;
// - concurrent: plain threads on all processors.
// --under-cdb runs each child under cdb, which gives it Windows' debug heap: a freed block goes to the next allocation of
// its size, so the race shows within seconds before the fix.
//
//   OwnerRaceProbe <new output directory> [rounds=3] [seconds=60] [--modes serial,one-core,concurrent] [--under-cdb <cdb.exe>]
//   OwnerRaceProbe --child serial|one-core|concurrent <seconds> <label threads> <geometry threads>
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Text.Json;
using OCCT;

if (args is ["--child", var childMode, var childSeconds, var childLabels, var childGeometry])
    return Child(childMode, Parse(childSeconds), Parse(childLabels), Parse(childGeometry));

const string Usage = "Usage: OwnerRaceProbe <new output directory> [rounds=3] [seconds=60] [--modes serial,one-core,concurrent] [--under-cdb <cdb.exe>]";
string[] modes = ["serial", "one-core", "concurrent"];
string? cdb = null;
var positional = new List<string>();
for (int index = 0; index < args.Length; index++)
{
    if (args[index] == "--modes" && index + 1 < args.Length)
    {
        modes = args[++index].Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (modes.Length == 0 || modes.Any(mode => mode is not ("serial" or "one-core" or "concurrent"))) throw new ArgumentException(Usage);
    }
    else if (args[index] == "--under-cdb" && index + 1 < args.Length)
    {
        cdb = Path.GetFullPath(args[++index]);
        if (!File.Exists(cdb)) throw new FileNotFoundException("cdb was not found.", cdb);
    }
    else if (args[index].StartsWith("--", StringComparison.Ordinal)) throw new ArgumentException(Usage);
    else positional.Add(args[index]);
}
if (positional.Count is < 1 or > 3) throw new ArgumentException(Usage);
string output = Path.GetFullPath(positional[0]);
int rounds = positional.Count > 1 ? Parse(positional[1]) : 3;
int seconds = positional.Count > 2 ? Parse(positional[2]) : 60;
if (rounds < 1 || seconds < 1) throw new ArgumentOutOfRangeException(nameof(args), "Rounds and seconds must be positive.");
if (Directory.Exists(output)) throw new InvalidOperationException("Evidence already exists: " + output);
Directory.CreateDirectory(output);

string? cdbScript = null;
if (cdb is not null)
{
    // On a first-chance access violation: registers and stack, then quit (which ends the child).
    cdbScript = Path.Combine(output, "child.cdb");
    File.WriteAllLines(cdbScript, [".sympath \"\"", "sxe -c \".echo ==== FIRST-CHANCE AV; r; kn 16; .echo ==== END; q\" av", "g"]);
}
int perGroup = Math.Max(2, Environment.ProcessorCount / 4);
var results = new List<RoundResult>();
// Modes alternate within each round, so a machine-wide disturbance cannot favour one of them.
for (int round = 1; round <= rounds; round++)
    foreach (string mode in modes)
    {
        int threads = mode == "concurrent" ? perGroup : 1;
        results.Add(RunChild(output, round, mode, seconds, threads, threads, cdb, cdbScript));
    }
var report = new
{
    probe = "OwnerRaceProbe",
    started = results[0].Started,
    machine = new { Environment.ProcessorCount, os = Environment.OSVersion.VersionString },
    package = PackageInfo(),
    secondsPerRound = seconds,
    threadsPerGroup = perGroup,
    modes,
    underCdb = cdb,
    rounds = results,
    endings = results.GroupBy(row => row.Mode).ToDictionary(group => group.Key,
        group => group.GroupBy(row => row.Ending).ToDictionary(item => item.Key, item => item.Count())),
};
string json = JsonSerializer.Serialize(report, new JsonSerializerOptions
{
    WriteIndented = true,
    Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
});
File.WriteAllText(Path.Combine(output, "result.json"), json);
Console.WriteLine(json);
// Exit 0 only when every round of every mode ran to its deadline and returned normally.
return results.All(row => row.Ending == "completed") ? 0 : 1;

static int Parse(string value) => int.Parse(value, CultureInfo.InvariantCulture);

static object PackageInfo() => new
{
    version = typeof(Handle_TDF_Data).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion,
    abi = OCCTFoundation.OcctWrapperAbiFingerprint(),
    occt = OCCTFoundation.OcctVersion(),
};

static RoundResult RunChild(string output, int round, string mode, int seconds, int labels, int geometry, string? cdb, string? cdbScript)
{
    string name = $"round-{round:D2}-{mode}";
    var start = new ProcessStartInfo(cdb ?? Environment.ProcessPath!)
    {
        RedirectStandardOutput = true,
        RedirectStandardError = true,
        UseShellExecute = false,
        WorkingDirectory = AppContext.BaseDirectory,
    };
    if (cdb is not null)
        foreach (string argument in (string[])["-G", "-cf", cdbScript!, Environment.ProcessPath!]) start.ArgumentList.Add(argument);
    foreach (string argument in (string[])["--child", mode, $"{seconds}", $"{labels}", $"{geometry}"]) start.ArgumentList.Add(argument);
    var started = DateTimeOffset.Now;
    var watch = Stopwatch.StartNew();
    using var process = Process.Start(start)!;
    var stdout = process.StandardOutput.ReadToEndAsync();
    var stderr = process.StandardError.ReadToEndAsync();
    // A finished round returns within seconds of its deadline; a refresh looping over garbage never does.
    bool exited = process.WaitForExit(TimeSpan.FromSeconds(seconds + 120));
    if (!exited)
    {
        process.Kill(true);
        process.WaitForExit();
    }
    string outText = stdout.GetAwaiter().GetResult(), errText = stderr.GetAwaiter().GetResult();
    File.WriteAllText(Path.Combine(output, name + (cdb is null ? ".stdout.txt" : ".cdb.txt")), outText);
    File.WriteAllText(Path.Combine(output, name + ".stderr.txt"), errText);
    int code = exited ? process.ExitCode : -1;
    string[] lines = outText.Split('\n').Select(line => line.TrimEnd('\r')).ToArray();
    int fault = Array.FindIndex(lines, line => line.StartsWith("==== FIRST-CHANCE AV", StringComparison.Ordinal));
    string ending = fault >= 0 ? "access-violation" : !exited ? "hang" : code == 0 ? "completed" : unchecked((uint)code) switch
    {
        0xC0000005 => "access-violation",
        0xE0434352 => "unhandled-exception",
        var other => "exit-" + other.ToString("X8", CultureInfo.InvariantCulture),
    };
    string? counts = lines.Select(line => line.Trim()).LastOrDefault(line => line.StartsWith("{\"mode\"", StringComparison.Ordinal));
    string? details = fault >= 0
        ? string.Join("\n", lines.Skip(fault).TakeWhile(line => !line.StartsWith("==== END", StringComparison.Ordinal)).Take(40))
        : errText.Length == 0 ? null : string.Join(" | ", errText.Split('\n').Select(line => line.TrimEnd()).Where(line => line.Length > 0).Take(8));
    var row = new RoundResult(round, mode, labels, geometry, started, Math.Round(watch.Elapsed.TotalSeconds, 1), ending,
        exited ? unchecked((uint)code).ToString("X8", CultureInfo.InvariantCulture) : null, counts, details);
    Console.Error.WriteLine($"{name}: {ending} after {row.Seconds:F1}s");
    return row;
}

static int Child(string mode, int seconds, int labelThreads, int geometryThreads)
{
    if (mode is not ("serial" or "one-core" or "concurrent")) throw new ArgumentException("Mode must be serial, one-core or concurrent.", nameof(mode));
    bool oneCore = mode == "one-core";
    if (oneCore)
    {
        if (!OperatingSystem.IsWindows()) throw new PlatformNotSupportedException("one-core mode runs on the win-x64 packages.");
        using var self = Process.GetCurrentProcess();
        self.ProcessorAffinity = 1;
        // One-millisecond sleeps; Windows restores the resolution when the process ends.
        if (Winmm.timeBeginPeriod(1) != 0) throw new InvalidOperationException("The 1 ms timer resolution is not available.");
    }
    var deadline = Stopwatch.StartNew();
    var limit = TimeSpan.FromSeconds(seconds);
    long labelOps = 0, geometryOps = 0;
    // The processors the work really ran on: one-core must show exactly one.
    var processors = new System.Collections.Concurrent.ConcurrentDictionary<int, byte>();
    if (mode == "serial")
    {
        using var labels = new LabelWork();
        using var geometry = new GeometryWork();
        while (deadline.Elapsed < limit)
        {
            processors.TryAdd(Thread.GetCurrentProcessorId(), 0);
            for (int step = 0; step < 256; step++)
            {
                labels.Step(step);
                geometry.Step();
                labelOps++;
                geometryOps++;
            }
        }
    }
    else
    {
        using var ready = new Barrier(labelThreads + geometryThreads);
        var threads = new List<Thread>();
        for (int index = 0; index < labelThreads; index++)
            threads.Add(new Thread(() =>
            {
                using var work = new LabelWork();
                ready.SignalAndWait();
                long done = 0;
                while (deadline.Elapsed < limit)
                {
                    processors.TryAdd(Thread.GetCurrentProcessorId(), 0);
                    for (int step = 0; step < 256; step++, done++) work.Step(step);
                }
                Interlocked.Add(ref labelOps, done);
            }) { Name = "label" });
        for (int index = 0; index < geometryThreads; index++)
            threads.Add(new Thread(() =>
            {
                using var work = new GeometryWork();
                ready.SignalAndWait();
                long done = 0;
                while (deadline.Elapsed < limit)
                {
                    processors.TryAdd(Thread.GetCurrentProcessorId(), 0);
                    for (int step = 0; step < (oneCore ? 4 : 256); step++, done++) work.Step();
                    if (oneCore) Thread.Sleep(1);
                }
                Interlocked.Add(ref geometryOps, done);
            }) { Name = "geometry", Priority = oneCore ? ThreadPriority.Highest : ThreadPriority.Normal });
        foreach (var thread in threads) thread.Start();
        foreach (var thread in threads) thread.Join();
    }
    Console.WriteLine(JsonSerializer.Serialize(new
    {
        mode, labelThreads, geometryThreads, labelOps, geometryOps,
        processors = processors.Keys.Order().ToArray(),
        package = PackageInfo(),
    }));
    return 0;
}

internal sealed record RoundResult(int Round, string Mode, int LabelThreads, int GeometryThreads, DateTimeOffset Started, double Seconds,
    string Ending, string? ExitCode, string? Counts, string? Details);

/// <summary>A private OCAF data framework whose child labels are looked up and released: every release runs the TDF_Label proxy destructor.</summary>
internal sealed class LabelWork : IDisposable
{
    private readonly Handle_TDF_Data data = Handle_TDF_Data.Create();
    private readonly TDF_Label root;

    public LabelWork()
    {
        root = data.Root();
        for (int tag = 1; tag <= 8; tag++)
        {
            using var child = root.FindChild(tag, true);
        }
    }

    public void Step(int step)
    {
        using var child = root.FindChild(1 + (step & 7), false);
        if (child.IsNull()) throw new InvalidOperationException("A label created at start is missing.");
    }

    public void Dispose()
    {
        root.Dispose();
        data.Dispose();
    }
}

/// <summary>Private 2D lines: every creation allocates and registers an 8-byte handle proxy. The newest lines stay alive, so few
/// small heap blocks are free and a block another thread frees is soon taken by a line that stays registered for a while.</summary>
internal sealed class GeometryWork : IDisposable
{
    private const int Alive = 512;
    private readonly gp_Pnt2d point = new(1, 2);
    private readonly gp_Dir2d direction = new(1, 0);
    private readonly Queue<Handle_Geom2d_Line> lines = new();

    public void Step()
    {
        var line = Handle_Geom2d_Line.Create(point, direction);
        lines.Enqueue(line);
        if (line.IsNull()) throw new InvalidOperationException("No line was made.");
        if (lines.Count > Alive) lines.Dequeue().Dispose();
    }

    public void Dispose()
    {
        while (lines.Count > 0) lines.Dequeue().Dispose();
        point.Dispose();
        direction.Dispose();
    }
}

internal static class Winmm
{
    [System.Runtime.InteropServices.DllImport("winmm.dll")]
    internal static extern uint timeBeginPeriod(uint period);
}
