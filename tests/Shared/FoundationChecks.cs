using System.Diagnostics;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

internal static class FoundationChecks
{
    private static readonly List<object> Results = [];

    internal static int Run(string? resultPath)
    {
        Check("version", () => Equal(0x080001, OCCTFoundation.OcctVersionHex()));
        Check("point-coordinates", () => {
            using var p = new gp_Pnt(1, 2, 3);
            Equal(1, p.X()); Equal(2, p.Y()); Equal(3, p.Z());
            Equal(1, p.Coord(1)); Equal(2, p.Coord(2)); Equal(3, p.Coord(3));
            p.SetCoord(2, 7); Equal(7, p.Y());
        });
        Check("point-default", () => { using var p = new gp_Pnt(); Equal(0, p.X() + p.Y() + p.Z()); });
        Check("point-distance", () => { using var a = new gp_Pnt(); using var b = new gp_Pnt(3, 4, 0); Equal(5, a.Distance(b)); });
        Check("point-mirror-toolkit-call", () => {
            using var p = new gp_Pnt(1, 2, 3); using var center = new gp_Pnt();
            using var mirrored = p.Mirrored(center); Equal(-1, mirrored.X()); Equal(-2, mirrored.Y()); Equal(-3, mirrored.Z());
        });
        Check("vector-math", () => {
            using var a = new gp_Vec(3, 4, 0); using var b = new gp_Vec(1, 0, 0);
            Equal(5, a.Magnitude()); Equal(3, a.Dot(b)); a.Normalize(); Equal(1, a.Magnitude());
        });
        Check("vector-from-points", () => {
            using var a = new gp_Pnt(1, 2, 3); using var b = new gp_Pnt(4, 6, 3);
            using var v = new gp_Vec(a, b); Equal(3, v.X()); Equal(4, v.Y()); Equal(0, v.Z());
        });
        Check("translation-copy-ownership", () => {
            var p = new gp_Pnt(1, 2, 3); var v = new gp_Vec(10, 20, 30);
            using var q = p.Translated(v); Equal(1, p.X());
            p.Translate(v); Equal(11, p.X()); p.Dispose(); v.Dispose();
            Equal(11, q.X()); Equal(22, q.Y()); Equal(33, q.Z());
        });
        Check("dispose-idempotent", () => { var p = new gp_Pnt(); p.Dispose(); p.Dispose(); var v = new gp_Vec(); v.Dispose(); v.Dispose(); });
        Check("disposed-point-receiver", () => { var p = new gp_Pnt(); p.Dispose(); Throws<ObjectDisposedException>(() => p.X()); });
        Check("disposed-vector-receiver", () => { var v = new gp_Vec(); v.Dispose(); Throws<ObjectDisposedException>(() => v.Magnitude()); });
        Check("disposed-point-argument", () => { using var p = new gp_Pnt(); var q = new gp_Pnt(); q.Dispose(); Throws<ObjectDisposedException>(() => p.Distance(q)); });
        Check("disposed-vector-argument", () => { using var p = new gp_Pnt(); var v = new gp_Vec(); v.Dispose(); Throws<ObjectDisposedException>(() => p.Translate(v)); });
        Check("disposed-constructor-argument", () => { using var p = new gp_Pnt(); var q = new gp_Pnt(); q.Dispose(); Throws<ObjectDisposedException>(() => { using var v = new gp_Vec(p, q); }); });
        Check("null-argument", () => { using var p = new gp_Pnt(); Throws<ArgumentNullException>(() => p.Distance(null!)); });
        Check("occt-range-exception-recovery", () => {
            using var p = new gp_Pnt(1, 2, 3);
            Throws<ArgumentOutOfRangeException>(() => p.Coord(0));
            Throws<ArgumentOutOfRangeException>(() => p.SetCoord(4, 9)); Equal(3, p.Z());
        });
        Check("occt-domain-exception-recovery", () => { using var v = new gp_Vec(); Throws<ArgumentException>(() => v.Normalize()); Equal(0, v.Magnitude()); });
        for (int kind = 0; kind < 3; kind++)
        {
            int captured = kind;
            Check($"native-exception-{kind}-recovery", () => {
                if (captured == 0) Throws<InvalidOperationException>(() => OCCTFoundation.ThrowNativeFailure(captured));
                else Throws<ApplicationException>(() => OCCTFoundation.ThrowNativeFailure(captured));
                Equal(0x080001, OCCTFoundation.OcctVersionHex());
            });
        }
        Check("cross-assembly-identity", () => {
            if (typeof(gp_Pnt).Assembly == typeof(InteropProbe).Assembly) throw new Exception("Probe did not cross assemblies.");
            if (typeof(InteropProbe).Assembly.GetType("OCCT.gp_Pnt") is not null) throw new Exception("Duplicate point type.");
            if (typeof(gp_Pnt).GetConstructors().Any(c => c.GetParameters().Any(p => p.ParameterType == typeof(IntPtr)))) throw new Exception("Public pointer constructor.");
        });
        Check("cross-assembly-values-and-lifetime", () => {
            var p = new gp_Pnt(1, 2, 3); var v = new gp_Vec(10, 20, 30);
            using var q = InteropProbe.ProbeTranslated(p, v); Equal(Math.Sqrt(1400), InteropProbe.ProbeDistance(p, q));
            p.Dispose(); v.Dispose(); Equal(11, q.X()); Equal(22, q.Y()); Equal(33, q.Z());
        });
        Check("cross-assembly-disposed-argument", () => {
            var p = new gp_Pnt(); p.Dispose(); using var v = new gp_Vec();
            Throws<ObjectDisposedException>(() => InteropProbe.ProbeTranslated(p, v));
        });
        Check("thread-local-native-errors", () => Parallel.For(0, 64, i => {
            string expected = i % 2 == 0 ? "OCCT diagnostic failure" : "C++ diagnostic failure";
            try { OCCTFoundation.ThrowNativeFailure(i % 2); throw new Exception("Exception not thrown."); }
            catch (Exception ex) when (ex is InvalidOperationException or ApplicationException) { if (ex.Message != expected) throw; }
            Equal(0x080001, OCCTFoundation.OcctVersionHex());
        }));
        long before = Process.GetCurrentProcess().PrivateMemorySize64;
        Check("10000-create-dispose", () => {
            for (int i = 0; i < 10_000; i++) {
                using var p = new gp_Pnt(i, 2, 3); using var v = new gp_Vec(1, 0, 0);
                using var q = p.Translated(v); Equal(i + 1, q.X());
            }
            GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        });
        Check("finalizer-path", () => {
            WeakReference reference = CreateOrphan();
            GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
            if (reference.IsAlive) throw new Exception("Orphan proxy remained reachable.");
        });
        var modules = Process.GetCurrentProcess().Modules.Cast<ProcessModule>()
            .Where(m => m.ModuleName.StartsWith("TK") || (m.ModuleName.StartsWith("OCCT.Wrapper.") && m.ModuleName.EndsWith(".Native.dll")))
            .Select(m => new { m.ModuleName, m.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(m.FileName))) }).ToArray();
        var report = new {
            passed = failures == 0, checks = Results.Count, failures,
            runtime = RuntimeInformation.FrameworkDescription, architecture = RuntimeInformation.ProcessArchitecture.ToString(),
            current_directory = Environment.CurrentDirectory, application_directory = AppContext.BaseDirectory,
            private_bytes_before = before, private_bytes_after = Process.GetCurrentProcess().PrivateMemorySize64,
            limitations = new[] { "Memory values are observations, not proof of no native leaks.", "gp subset only; Handle and Shape are P2." },
            modules, results = Results
        };
        string json = JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true });
        if (resultPath is not null) File.WriteAllText(resultPath, json);
        Console.WriteLine(json);
        return failures == 0 ? 0 : 1;
    }

    private static int failures;
    private static void Check(string name, Action action) {
        try { action(); Results.Add(new { name, passed = true }); }
        catch (Exception ex) { failures++; Results.Add(new { name, passed = false, error = ex.ToString() }); }
    }
    private static void Equal(double expected, double actual) {
        if (double.IsNaN(actual) || Math.Abs(expected - actual) > 1e-10) throw new Exception($"Expected {expected}; got {actual}.");
    }
    private static void Throws<T>(Action action) where T : Exception {
        try { action(); } catch (T) { return; }
        throw new Exception($"Expected {typeof(T).Name}.");
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference CreateOrphan() => new(new gp_Pnt(1, 2, 3));
}
