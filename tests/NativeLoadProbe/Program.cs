using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;

if (Probe.Version() != 0x080001 || Math.Abs(Probe.Distance() - 5) > 1e-12)
    throw new InvalidOperationException("OCCT native load probe returned an unexpected value.");
var modules = Process.GetCurrentProcess().Modules.Cast<ProcessModule>()
    .Where(m => m.ModuleName.StartsWith("TK") || m.ModuleName.StartsWith("OCCT."))
    .Select(m => new { m.ModuleName, m.FileName });
Console.WriteLine(JsonSerializer.Serialize(new { passed = true, version = Probe.Version(), distance = Probe.Distance(), modules }));

internal static class Probe
{
    [DllImport("OCCT.NativeLoadProbe", EntryPoint = "OcctProbeDistance", CallingConvention = CallingConvention.Cdecl)]
    internal static extern double Distance();
    [DllImport("OCCT.NativeLoadProbe", EntryPoint = "OcctProbeVersion", CallingConvention = CallingConvention.Cdecl)]
    internal static extern int Version();
}
