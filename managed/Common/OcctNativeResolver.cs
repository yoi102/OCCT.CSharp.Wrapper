#if !NETSTANDARD2_0
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace OCCT.Internal;

file static class OcctModuleNativeResolver
{
#pragma warning disable CA2255
    [ModuleInitializer]
#pragma warning restore CA2255
    internal static void Initialize()
    {
        NativeLibrary.SetDllImportResolver(typeof(OcctModuleNativeResolver).Assembly, global::OCCT.OcctRuntime.ResolveNativeLibrary);
    }
}
#endif
