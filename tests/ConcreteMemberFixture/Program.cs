using System.Diagnostics;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;
using V = OCCT.NCollection_Vec2_unsignedint_;
using C = OCCT.ConcreteTemplateFixture;

if (args.Length != 3 || File.Exists(args[0]) || File.Exists(args[1])) return 2;
if (OCCTFoundation.OcctWrapperAbiFingerprint() != args[2] || OCCTGeometry.OcctWrapperAbiFingerprint() != args[2]) return 3;
#if !UNSIGNED_ABS_EVIDENCE
if (typeof(V).GetMethod("cwiseAbs") != null) throw new InvalidOperationException("Original ill-formed uint abs must remain an explicit pending declaration.");
#endif
var faults = new List<object>();
var modes = new List<string> { "default", "arguments", "copy", "unary", "mutable", "adl", "cross", "dump", "read", "write", "reference", "conversion", "share" };
#if UNSIGNED_ABS_EVIDENCE
modes.Add("unsigned-abs");
#endif
foreach (string mode in modes)
{
    int points = U.Fault(mode, int.MaxValue); U.Zero();
    for (int point = 1; point <= points; point++) for (int repeat = 0; repeat < 10; repeat++)
    { U.Fault(mode, point); U.Zero(); }
    U.Fault(mode, int.MaxValue); U.Zero();
    faults.Add(new { mode, points, failures = points * 10, status = "passed" });
    Console.WriteLine($"allocation-mode={mode}, points={points}, failures={points * 10}");
}
OCCTFoundation.OcctWrapperBeginMemberTrace();
if (V.Length() != 2) throw new InvalidOperationException("Original uint dimension changed.");
U.Result(V.DX(), 1, 0); U.Result(V.DY(), 0, 1);
for (int iteration = 0; iteration < 10000; iteration++)
{
    using var zero = new V(); using var uniform = new V(2); U.Vector(zero, 0, 0); U.Vector(uniform, 2, 2);
    using var a = new V(6, 8); using var b = new V(2, 4); using var copy = new V(a); using var cross = C.CopyUIntPair(a);
#if UNSIGNED_ABS_EVIDENCE
    using var absolute = a.cwiseAbs(); a.SetValues(9, 10); U.Vector(absolute, 6, 8); a.SetValues(6, 8);
#endif
    U.Vector(copy, 6, 8); U.Vector(cross, 6, 8);
    if (!a.IsEqual(copy) || !a.OperatorEqual(copy) || !a.OperatorNotEqual(b)) throw new InvalidOperationException("Original uint equality changed.");
    U.Result(a.xy(), 6, 8); U.Result(a.yx(), 8, 6);
    using var read = a.GetData(); using var write = a.ChangeData(); using var cr = a.AsReadOnlyBuffer(); using var cw = a.AsMutableBuffer();
    if (read.Length() != 2 || !read.IsReadOnly() || write.IsReadOnly() || !cr.IsReadOnly() || cw.IsReadOnly()) throw new InvalidOperationException("Uint native view contract changed.");
    write.SetValue(0, uint.MaxValue); cw.SetValue(1, 0x80000007U);
    if (cr.Value(0) != uint.MaxValue || read.Value(1) != 0x80000007U) throw new InvalidOperationException("Uint view lost its high bit.");
    U.Expect<ArgumentException>(() => read.SetValue(0, 0)); U.Expect<ArgumentOutOfRangeException>(() => write.Value(ulong.MaxValue));
    using var shared = write.Share(); write.Dispose();
    if (shared.Value(0) != uint.MaxValue) throw new InvalidOperationException("Uint Share lost original storage.");
    using var xr = a.xReference(); using var yr = a.yReference();
    if (xr.Length() != 1 || yr.Length() != 1 || xr.IsReadOnly() || yr.IsReadOnly()) throw new InvalidOperationException("Uint scalar reference shape changed.");
    xr.SetValue(0, 9); yr.SetValue(0, 10); U.Vector(a, 9, 10); a.SetValues(6, 8);
    void Mutation(V result, uint x, uint y) { using (result) { U.Vector(a, x, y); a.SetValues(6, 8); U.Vector(result, x, y); } }
    Mutation(a.OperatorAddAssign(b), 8, 12); Mutation(a.OperatorSubtractAssign(b), 4, 4);
    Mutation(a.OperatorMultiplyAssign(b), 12, 32); Mutation(a.OperatorMultiplyAssign(2), 12, 16);
    Mutation(a.OperatorDivideAssign(b), 3, 2); Mutation(a.OperatorDivideAssign(2), 3, 4);
    a.Multiply(2); U.Vector(a, 12, 16); a.SetValues(6, 8);
    U.Result(a.Multiplied(2), 12, 16); U.Result(a.OperatorMultiply(2), 12, 16); U.Result(a.OperatorDivide(2), 3, 4);
    U.Result(a.OperatorSubtract(), unchecked(0U - 6U), unchecked(0U - 8U));
    U.Result(a.cwiseMin(b), 2, 4); U.Result(a.cwiseMax(b), 6, 8);
    if (a.maxComp() != 8 || a.minComp() != 6 || a.Dot(b) != 44 || a.Modulus() != 10 || a.SquareModulus() != 100) throw new InvalidOperationException("Uint native measures changed.");
    U.Result(OCCTFoundationFunctions.OperatorAdd(a, b), 8, 12); U.Result(OCCTFoundationFunctions.OperatorSubtract(a, b), 4, 4);
    U.Result(OCCTFoundationFunctions.OperatorMultiply(a, b), 12, 32); U.Result(OCCTFoundationFunctions.OperatorDivide(a, b), 3, 2);
    if (string.IsNullOrWhiteSpace(a.DumpJson()) || string.IsNullOrWhiteSpace(a.DumpJson(0))) throw new InvalidOperationException("Uint original stream/default form was lost.");
    a.Dispose(); a.Dispose(); U.Expect<ObjectDisposedException>(() => a.x()); U.Expect<ObjectDisposedException>(() => C.CopyUIntPair(a));
    U.Expect<ObjectDisposedException>(() => OCCTFoundationFunctions.OperatorAdd(a, b));
    U.Expect<InvalidOperationException>(() => read.Value(0)); U.Expect<InvalidOperationException>(() => shared.Value(0));
    U.Expect<InvalidOperationException>(() => xr.Value(0)); U.Vector(copy, 6, 8); U.Vector(cross, 6, 8);
#if UNSIGNED_ABS_EVIDENCE
    U.Vector(absolute, 6, 8); U.Expect<ObjectDisposedException>(() => a.cwiseAbs());
#endif
    if ((iteration + 1) % 1000 == 0) Console.WriteLine($"normal-iterations={iteration + 1}");
}
using (var high = new V(0, 0x80000000U)) U.Result(high.OperatorSubtract(), 0, 0x80000000U);
using (var root = new V(1, 1)) if (root.Modulus() != 1) throw new InvalidOperationException("Original uint sqrt truncation changed.");
#if UNSIGNED_ABS_EVIDENCE
using (var high = new V(uint.MaxValue, 0x80000000U)) { using var absolute = high.cwiseAbs(); high.Dispose(); U.Vector(absolute, uint.MaxValue, 0x80000000U); }
using (var zero = new V()) U.Result(zero.cwiseAbs(), 0, 0);
#endif
C.ArmAllocation(0); _ = C.AllocationCalls(); _ = C.OutstandingAllocations(); _ = C.ViewOwners(); _ = C.ViewAliases(); _ = C.ViewStates(); C.Throw(0);
var ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries); U.Zero();
for (int kind = 1; kind <= 3; kind++)
{
    bool translated = false;
    try { C.Throw(kind); }
    catch (OutOfMemoryException) when (kind == 1) { translated = true; }
    catch (Exception error) when (kind > 1 && error.Message.Contains(kind == 2 ? "diagnostic failure" : "OCCT failure", StringComparison.Ordinal)) { translated = true; }
    if (!translated) throw new InvalidOperationException("Uint diagnostic native exception was not translated.");
    using var recovered = new V(6, 8); U.Vector(recovered, 6, 8);
}
var retained = U.Retained();
for (int n = 0; n < 2; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); }
if (!retained.Owner.IsAlive || retained.View.Value(0) != uint.MaxValue) throw new InvalidOperationException("Uint Share lost its CLR root.");
retained.View.Dispose();
for (int n = 0; n < 8 && retained.Owner.IsAlive; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if (retained.Owner.IsAlive) throw new InvalidOperationException("Disposed uint view retained its CLR root.");
var abandoned = U.Abandon();
for (int n = 0; n < 8 && abandoned.Any(r => r.IsAlive); n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if (abandoned.Any(r => r.IsAlive)) throw new InvalidOperationException("Uint finalizers did not release proxies."); U.Zero();
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll").ToDictionary(p => Path.GetFileName(p)!, p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (name.StartsWith("TK", StringComparison.Ordinal) || name.EndsWith(".Native.dll", StringComparison.Ordinal))
        modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
var options = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, options));
File.WriteAllText(args[0], JsonSerializer.Serialize(new { status = "passed", iterations = 10000, abi = args[2], binding_artifacts = artifacts,
    allocator_faults = faults, finalizers = abandoned.Length, outstanding_allocations = 0, native_owners = 0, registered_aliases = 0, live_states = 0,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios", results = new[] { new { name = "original-uint-member-body-subset", status = "passed", binding_ids = ids } } }, options));
#if UNSIGNED_ABS_EVIDENCE
Console.WriteLine("PASS uint member subset and equivalent unsigned abs, ownership/views/faults/10000 loops; original abs body invalid and generic constructors open");
#else
Console.WriteLine("PASS original uint member subset, cross-assembly ownership, retained views, faults and 10000 loops; cwiseAbs/generic constructors remain open");
#endif
return 0;

static class U
{
    public static void Vector(V value, uint x, uint y) { if (value.x() != x || value.y() != y) throw new InvalidOperationException("Wrong original uint components."); }
    public static void Result(V value, uint x, uint y) { using (value) Vector(value, x, y); }
    public static void Expect<T>(Action action) where T : Exception { try { action(); } catch (T) { return; } throw new InvalidOperationException("Expected "+typeof(T).Name); }
    public static void Zero() { C.ArmAllocation(0); if (C.OutstandingAllocations() != 0 || C.ViewOwners() != 0 || C.ViewAliases() != 0 || C.ViewStates() != 0) throw new InvalidOperationException("Uint owner/view registry or tracked allocation leaked."); }
    [MethodImpl(MethodImplOptions.NoInlining)] public static (UInt32BufferView View, WeakReference Owner) Retained() { var owner = new V(uint.MaxValue, 0x80000007U); using var view = owner.ChangeData(); return (view.Share(), new WeakReference(owner)); }
    [MethodImpl(MethodImplOptions.NoInlining)] public static WeakReference[] Abandon() => Enumerable.Range(0, 64).Select(_ => new WeakReference(new V(6, 8))).ToArray();
    public static int Fault(string mode, int point)
    {
        using var a = new V(6, 8); using var b = new V(2, 4); using var existing = a.GetData();
        IDisposable? result = null; bool failed = false; C.ArmAllocation(point);
        try
        {
            switch (mode)
            {
                case "default": result = new V(); break;
                case "arguments": result = new V(6, 8); break;
                case "copy": result = new V(a); break;
                case "unary": result = a.OperatorSubtract(); break;
                case "mutable": result = a.OperatorAddAssign(b); break;
                case "adl": result = OCCTFoundationFunctions.OperatorAdd(a, b); break;
                case "cross": result = C.CopyUIntPair(a); break;
                case "dump": _ = a.DumpJson(); break;
                case "read": result = a.GetData(); break;
                case "write": result = a.ChangeData(); break;
                case "reference": result = a.xReference(); break;
                case "conversion": result = a.AsMutableBuffer(); break;
                case "share": result = existing.Share(); break;
#if UNSIGNED_ABS_EVIDENCE
                case "unsigned-abs": result = a.cwiseAbs(); break;
#endif
                default: throw new InvalidOperationException("Unknown uint fault mode.");
            }
        }
        catch (OutOfMemoryException) { failed = true; }
        int observed = C.AllocationCalls(); C.ArmAllocation(0); result?.Dispose();
        if (point == int.MaxValue ? failed || observed == 0 : !failed || observed != point) throw new InvalidOperationException($"Wrong uint fault point {mode}/{point}/{observed}/{failed}");
        a.SetValues(6, 8); Vector(a, 6, 8); if (existing.Value(0) != 6) throw new InvalidOperationException("Failure invalidated an unrelated uint view.");
        return observed;
    }
}
