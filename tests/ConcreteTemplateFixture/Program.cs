using System.Diagnostics;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;
using Vi = OCCT.NCollection_Vec2_int_;
using Vd = OCCT.NCollection_Vec2_double_;
using Vp = OCCT.NCollection_Vec2_float_;
using Vf = OCCT.NCollection_Vec3_float_;
using C = OCCT.ConcreteTemplateFixture;

if (args.Length != 3 || File.Exists(args[0]) || File.Exists(args[1])) return 2;
if (OCCTFoundation.OcctWrapperAbiFingerprint() != args[2] || OCCTGeometry.OcctWrapperAbiFingerprint() != args[2]) return 3;
// Check real allocation failures before the long normal loop; every normal
// iteration and original assertion still executes in this same process.
var faults = new List<object>();
var modes = new List<string> { "default", "arguments", "copy", "unary", "mutable-return", "adl-return", "cross-module-return", "dump",
                              "read-view", "mutable-view", "reference-view", "conversion-view", "share-view", "int-view", "float-view", "converted-value",
                              "vec4-value", "vec4-copy", "vec4-view", "vec4-reference", "vec4-conversion", "vec4-cross-module",
                              "short-value", "short-copy", "short-view", "short-reference", "short-conversion", "short-cross-module" };
#if UINT_PAIR_EVIDENCE
modes.AddRange(["uint-value", "uint-copy", "uint-view", "uint-reference", "uint-from-double", "uint-to-int", "uint-abs", "uint-cross-module"]);
#endif
#if ADDITIONAL_SCALAR_EVIDENCE
faults.AddRange(ScalarCases.Faults());
#endif
foreach (string mode in modes)
{
    int points = Check.Fault(mode, int.MaxValue); Check.Zero();
    for (int point = 1; point <= points; point++) for (int repeat = 0; repeat < 10; repeat++)
    { _ = Check.Fault(mode, point); Check.Zero(); }
    _ = Check.Fault(mode, int.MaxValue); Check.Zero();
    faults.Add(new { mode, points, failures = points * 10, status = "passed" });
    Console.WriteLine($"allocation-mode={mode}, points={points}, failures={points * 10}");
}
OCCTFoundation.OcctWrapperBeginMemberTrace();
if (Vi.Length() != 2 || Vd.Length() != 2 || Vp.Length() != 2 || Vf.Length() != 3) throw new InvalidOperationException("Native dimension changed.");
Check.Returned(() => Vi.DX(), [1, 0]); Check.Returned(() => Vi.DY(), [0, 1]);
Check.Returned(() => Vd.DX(), [1, 0]); Check.Returned(() => Vd.DY(), [0, 1]);
Check.Returned(() => Vp.DX(), [1, 0]); Check.Returned(() => Vp.DY(), [0, 1]);
Check.Returned(() => Vf.DX(), [1, 0, 0]); Check.Returned(() => Vf.DY(), [0, 1, 0]); Check.Returned(() => Vf.DZ(), [0, 0, 1]);
for (int iteration = 0; iteration < 10000; iteration++)
{
    using var i0 = new Vi(); using var d0 = new Vd(); using var p0 = new Vp(); using var f0 = new Vf();
    using var i1 = new Vi(2); using var d1 = new Vd(2); using var p1 = new Vp(2); using var f1 = new Vf(2);
    Check.Vector(i0, [0, 0]); Check.Vector(d0, [0, 0]); Check.Vector(p0, [0, 0]); Check.Vector(f0, [0, 0, 0]);
    Check.Vector(i1, [2, 2]); Check.Vector(d1, [2, 2]); Check.Vector(p1, [2, 2]); Check.Vector(f1, [2, 2, 2]);
    using var ia = new Vi(6, 8); using var ib = new Vi(2, 4); using var ic = new Vi(ia);
    using var da = new Vd(6, 8); using var db = new Vd(2, 4); using var dc = new Vd(da);
    using var pa = new Vp(6, 8); using var pb = new Vp(2, 4); using var pc = new Vp(pa);
    using var fa = new Vf(2, 3, 6); using var fb = new Vf(1, 1, 2); using var fc = new Vf(fa);
    using var crossInt = C.CopyInt(ia); using var crossDouble = C.CopyDouble(da); using var crossFloat = C.CopyFloat(fa);
    using var crossPair = C.CopyFloatPair(pa);
    Check.Conversions();
    ExpandedCases.Run();
    ShortCases.Run();
#if UINT_PAIR_EVIDENCE
    UIntCases.Run();
#endif
#if ADDITIONAL_SCALAR_EVIDENCE
    ScalarCases.Run();
#endif
    Check.Common(ia, ib, ic, [6, 8], [2, 4], true);
    Check.Common(da, db, dc, [6, 8], [2, 4], false);
    Check.Common(pa, pb, pc, [6, 8], [2, 4], false);
    Check.FloatExtras(fa, fb);
    Check.Common(fa, fb, fc, [2, 3, 6], [1, 1, 2], false);
    Check.Vector(crossInt, [6, 8]); Check.Vector(crossDouble, [6, 8]); Check.Vector(crossFloat, [2, 3, 6]);
    Check.Vector(crossPair, [6, 8]); Check.Vector(ic, [6, 8]); Check.Vector(dc, [6, 8]); Check.Vector(pc, [6, 8]); Check.Vector(fc, [2, 3, 6]);
    Check.Disposed(() => { using var rejected = C.CopyInt(ia); });
    Check.Disposed(() => { using var rejected = C.CopyDouble(da); });
    Check.Disposed(() => { using var rejected = C.CopyFloat(fa); });
    Check.Disposed(() => { using var rejected = C.CopyFloatPair(pa); });
    if ((iteration + 1) % 1000 == 0) Console.WriteLine($"normal-iterations={iteration + 1}");
}
using (var integerRoot = new Vi(1, 1))
    if (integerRoot.Modulus() != 1) throw new InvalidOperationException("Original integer sqrt truncation changed.");
ExpandedCases.Edges();
ShortCases.Edges();
#if UINT_PAIR_EVIDENCE
UIntCases.Edges();
#endif
#if ADDITIONAL_SCALAR_EVIDENCE
ScalarCases.Edges();
#endif
using (var limits = new Vi(int.MinValue, int.MaxValue))
using (var read = limits.GetData())
    if (read.Value(0) != int.MinValue || read.Value(1) != int.MaxValue) throw new InvalidOperationException("Int32 view narrowed signed coordinates.");
using (var special = new Vf(float.NaN, float.PositiveInfinity, float.NegativeInfinity))
using (var view = special.ChangeData())
{
    if (!float.IsNaN(view.Value(0)) || !float.IsPositiveInfinity(view.Value(1)) || !float.IsNegativeInfinity(view.Value(2))) throw new InvalidOperationException("Float32 view changed IEEE values.");
    view.SetValue(1, float.Epsilon); view.SetValue(2, BitConverter.Int32BitsToSingle(int.MinValue));
    if (BitConverter.SingleToInt32Bits(special.y()) != 1 || BitConverter.SingleToInt32Bits(special.z()) != int.MinValue) throw new InvalidOperationException("Float32 view changed subnormal or signed zero bits.");
}
C.ArmAllocation(0); _ = C.AllocationCalls(); _ = C.OutstandingAllocations(); C.Throw(0);
_ = C.ViewOwners(); _ = C.ViewAliases(); _ = C.ViewStates();
var ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
if (ids.Length == 0) throw new InvalidOperationException("Missing member trace.");
Check.Zero();
var retained = Check.RetainedOwner();
for (int attempt = 0; attempt < 2; attempt++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if (!retained.Owner.IsAlive || retained.View.Value(0) != 2) throw new InvalidOperationException("Shared view did not retain its root CLR owner.");
retained.View.Dispose();
for (int attempt = 0; attempt < 8 && retained.Owner.IsAlive; attempt++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if (retained.Owner.IsAlive) throw new InvalidOperationException("Disposed view retained the CLR owner.");
Check.Zero();
for (int kind = 1; kind <= 3; kind++)
{
    bool translated = false;
    try { C.Throw(kind); }
    catch (OutOfMemoryException) when (kind == 1) { translated = true; }
    catch (Exception error) when (kind > 1 && error.Message.Contains(kind == 2 ? "diagnostic failure" : "OCCT failure", StringComparison.Ordinal)) { translated = true; }
    if (!translated) throw new InvalidOperationException("Native diagnostic exception was not translated.");
    using var recovered = new Vd(6, 8); Check.Vector(recovered, [6, 8]);
}
Check.Zero();
var abandoned = Check.Abandon();
for (int attempt = 0; attempt < 8 && abandoned.Any(reference => reference.IsAlive); attempt++)
{ GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if (abandoned.Any(reference => reference.IsAlive)) throw new InvalidOperationException("Concrete proxy finalizers did not run.");
Check.Zero();
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll")
    .ToDictionary(path => Path.GetFileName(path)!, path => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (!name.StartsWith("TK", StringComparison.Ordinal) && !name.EndsWith(".Native.dll", StringComparison.Ordinal)) continue;
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
var options = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, options));
File.WriteAllText(args[0], JsonSerializer.Serialize(new { status = "passed", iterations = 10000, abi = args[2], binding_artifacts = artifacts,
    allocator_faults = faults, finalizers = abandoned.Length, outstanding_allocations = 0,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    results = new[] { new { name = "concrete-templates-and-cross-assembly-values", status = "passed", binding_ids = ids } } }, options));
Console.WriteLine("PASS actual Vec2/Vec3/Vec4<int/float/double>, retained views, conversion constructors, hidden friends/default forms, cross-assembly copies, disposal/finalizers and measured wrapper allocation faults; iterations=10000");
return 0;

static class Check
{
    public static void Conversions()
    {
        using var integers = new Vi(2, -3);
        using var doubles = new Vd(2.75, -3.75);
        using var singles = new Vp(2.25f, -3.5f);
        using var intDouble = new Vi(doubles); using var intSingle = new Vi(singles);
        using var doubleInt = new Vd(integers); using var doubleSingle = new Vd(singles);
        using var singleInt = new Vp(integers); using var singleDouble = new Vp(doubles);
        integers.Dispose(); doubles.Dispose(); singles.Dispose();
        Vector(intDouble, [2, -3]); Vector(intSingle, [2, -3]);
        Vector(doubleInt, [2, -3]); Vector(doubleSingle, [2.25, -3.5]);
        Vector(singleInt, [2, -3]); Vector(singleDouble, [2.75, -3.75]);
        Disposed(() => { using var rejected = new Vi(doubles); });
        Disposed(() => { using var rejected = new Vd(singles); });
        Disposed(() => { using var rejected = new Vp(integers); });
        using var boundary = new Vd(-2147483648.75, 2147483647.75);
        using var truncated = new Vi(boundary); Vector(truncated, [int.MinValue, int.MaxValue]);
        using var roundedSource = new Vi(16777217, -16777217);
        using var rounded = new Vp(roundedSource); Vector(rounded, [16777216, -16777216]);
        foreach (double invalid in new[] { double.NaN, double.PositiveInfinity, double.NegativeInfinity, 2147483648d, -2147483649d })
        {
            using var source = new Vd(0, invalid); bool rejected = false;
            try { using var bad = new Vi(source); } catch (ArgumentException) { rejected = true; }
            if (!rejected) throw new InvalidOperationException("Undefined floating-to-int conversion was accepted.");
            source.SetValues(3, -4); using var recovered = new Vi(source); Vector(recovered, [3, -4]);
        }
        using var overflow = new Vd(double.MaxValue, 0); bool overflowRejected = false;
        try { using var bad = new Vp(overflow); } catch (ArgumentException) { overflowRejected = true; }
        if (!overflowRejected) throw new InvalidOperationException("Undefined finite floating narrowing was accepted.");
        using var special = new Vd(double.NaN, double.PositiveInfinity);
        using var converted = new Vp(special);
        if (!float.IsNaN(converted.x()) || !float.IsPositiveInfinity(converted.y())) throw new InvalidOperationException("Floating conversion changed IEEE specials.");
        using var negativeZero = new Vd(BitConverter.Int64BitsToDouble(long.MinValue), -double.Epsilon);
        using var zero = new Vp(negativeZero);
        if (BitConverter.SingleToInt32Bits(zero.x()) != int.MinValue || BitConverter.SingleToInt32Bits(zero.y()) != int.MinValue)
            throw new InvalidOperationException("Floating narrowing changed signed zero.");
    }
    public static void Vector(object value, double[] expected)
    {
        dynamic v = value;
        double[] actual = expected.Length switch {
            2 => [Convert.ToDouble(v.x()), Convert.ToDouble(v.y())],
            3 => [Convert.ToDouble(v.x()), Convert.ToDouble(v.y()), Convert.ToDouble(v.z())],
            4 => [Convert.ToDouble(v.x()), Convert.ToDouble(v.y()), Convert.ToDouble(v.z()), Convert.ToDouble(v.w())],
            _ => throw new InvalidOperationException("Unexpected vector dimension.") };
        if (actual.Zip(expected).Any(pair => Math.Abs(pair.First - pair.Second) > 1e-5))
            throw new InvalidOperationException($"Wrong vector: [{string.Join(',', actual)}], expected [{string.Join(',', expected)}]");
    }
    public static void Returned(Func<dynamic> action, double[] expected)
    { using dynamic value = action(); Vector((object)value, expected); }
    public static void Disposed(Action action)
    { bool rejected = false; try { action(); } catch (ObjectDisposedException) { rejected = true; } if (!rejected) throw new InvalidOperationException("Disposed native object was accepted."); }
    public static void Invalidated(Action action)
    { bool rejected = false; try { action(); } catch (InvalidOperationException) { rejected = true; } if (!rejected) throw new InvalidOperationException("Invalidated view was accepted."); }
    public static void Common(dynamic a, dynamic b, dynamic clone, double[] ax, double[] bx, bool integer)
    {
        Action reset = ax.Length switch { 2 => () => a.SetValues(6, 8), 3 => () => a.SetValues(2, 3, 6),
                                        4 => () => a.SetValues(1, 2, 2, 4), _ => throw new InvalidOperationException("Unexpected vector dimension.") };
        reset(); Vector((object)a, ax); Vector((object)clone, ax);
        Views((object)a, ax, reset);
        if (!(bool)a.IsEqual(clone) || !(bool)a.OperatorEqual(clone) || !(bool)a.OperatorNotEqual(b)) throw new InvalidOperationException("Native equality changed.");
        if (ax.Length == 2) { Returned(() => a.xy(), ax); Returned(() => a.yx(), ax.Reverse().ToArray()); }
        void Mutation(Func<dynamic> call, double[] expected)
        { using dynamic result = call(); Vector((object)a, expected); reset(); Vector((object)result, expected); }
        Mutation(() => a.OperatorAddAssign(b), ax.Zip(bx, (x, y) => x + y).ToArray());
        Mutation(() => a.OperatorSubtractAssign(b), ax.Zip(bx, (x, y) => x - y).ToArray());
        Mutation(() => a.OperatorMultiplyAssign(b), ax.Zip(bx, (x, y) => x * y).ToArray());
        Mutation(() => a.OperatorMultiplyAssign(2), ax.Select(x => x * 2).ToArray());
        Mutation(() => a.OperatorDivideAssign(2), ax.Select(x => integer ? Math.Truncate(x / 2) : x / 2).ToArray());
        Mutation(() => a.OperatorDivideAssign(b), ax.Zip(bx, (x, y) => integer ? Math.Truncate(x / y) : x / y).ToArray());
        a.Multiply(2); Vector((object)a, ax.Select(x => x * 2).ToArray()); reset();
        Returned(() => a.Multiplied(2), ax.Select(x => x * 2).ToArray());
        Returned(() => a.OperatorMultiply(2), ax.Select(x => x * 2).ToArray());
        Returned(() => a.OperatorDivide(2), ax.Select(x => integer ? Math.Truncate(x / 2) : x / 2).ToArray());
        Returned(() => a.OperatorSubtract(), ax.Select(x => -x).ToArray());
        Returned(() => a.cwiseMin(b), ax.Zip(bx, Math.Min).ToArray()); Returned(() => a.cwiseMax(b), ax.Zip(bx, Math.Max).ToArray());
        using (dynamic negative = a.OperatorSubtract()) Returned(() => negative.cwiseAbs(), ax);
        if (Convert.ToDouble(a.maxComp()) != ax.Max() || Convert.ToDouble(a.minComp()) != ax.Min() ||
            Convert.ToDouble(a.Dot(b)) != ax.Zip(bx, (x, y) => x * y).Sum())
            throw new InvalidOperationException("Native vector measures changed.");
        if (ax.Length < 4 && (Math.Abs(Convert.ToDouble(a.Modulus()) - Math.Sqrt(ax.Sum(x => x * x))) > 1e-5 ||
                             Convert.ToDouble(a.SquareModulus()) != ax.Sum(x => x * x)))
            throw new InvalidOperationException("Native vector modulus changed.");
        if (string.IsNullOrWhiteSpace((string)a.DumpJson()) || string.IsNullOrWhiteSpace((string)a.DumpJson(0))) throw new InvalidOperationException("Native dump/default form was empty.");
        Returned(() => OCCTFoundationFunctions.OperatorAdd(a, b), ax.Zip(bx, (x, y) => x + y).ToArray());
        Returned(() => OCCTFoundationFunctions.OperatorSubtract(a, b), ax.Zip(bx, (x, y) => x - y).ToArray());
        Returned(() => OCCTFoundationFunctions.OperatorMultiply(a, b), ax.Zip(bx, (x, y) => x * y).ToArray());
        Returned(() => OCCTFoundationFunctions.OperatorDivide(a, b), ax.Zip(bx, (x, y) => integer ? Math.Truncate(x / y) : x / y).ToArray());
        using dynamic dyingRead = a.GetData(); using dynamic dyingReference = a.xReference();
        a.Dispose(); a.Dispose(); Disposed(() => { _ = a.x(); });
        Invalidated(() => { _ = dyingRead.Value(0UL); }); Invalidated(() => { _ = dyingReference.Length(); });
        Disposed(() => { using dynamic rejected = OCCTFoundationFunctions.OperatorAdd(a, b); });
    }
    public static void FloatExtras(Vf a, Vf b)
    {
        using var xy = new Vp(2, 3); using var fromPair = new Vf(xy, 6); using var fromPairDefault = new Vf(xy);
        Vector(fromPairDefault, [2, 3, 0]);
        Vector(fromPair, [2, 3, 6]); a.SetValues(xy, 6);
        Returned(() => a.xy(), [2, 3]); Returned(() => a.yx(), [3, 2]); Returned(() => a.xz(), [2, 6]);
        Returned(() => a.zx(), [6, 2]); Returned(() => a.yz(), [3, 6]); Returned(() => a.zy(), [6, 3]);
        if (a.r() != 2 || a.g() != 3 || a.b() != 6) throw new InvalidOperationException("Color coordinate aliases changed.");
        Returned(() => a.xyz(), [2, 3, 6]); Returned(() => a.xzy(), [2, 6, 3]); Returned(() => a.yxz(), [3, 2, 6]);
        Returned(() => a.yzx(), [3, 6, 2]); Returned(() => a.zyx(), [6, 3, 2]); Returned(() => a.zxy(), [6, 2, 3]);
        Returned(() => Vf.Cross(a, b), [0, 2, -1]); Returned(() => Vf.GetLERP(a, b, 0.25f), [1.75, 2.5, 5]);
        Returned(() => a.Normalized(), [2.0 / 7, 3.0 / 7, 6.0 / 7]); a.Normalize(); Vector(a, [2.0 / 7, 3.0 / 7, 6.0 / 7]); a.SetValues(2, 3, 6);
    }
    public static void Zero()
    { C.ArmAllocation(0); if (C.OutstandingAllocations() != 0 || C.ViewOwners() != 0 || C.ViewAliases() != 0 || C.ViewStates() != 0) throw new InvalidOperationException("Wrapper allocation or view state leaked."); }
    public static void Views(object owner, double[] expected, Action reset)
    {
        dynamic a = owner;
        Type element = owner.GetType().GetMethod("x", Type.EmptyTypes)!.ReturnType;
        dynamic NativeScalar(int value) => Convert.ChangeType(value, element, System.Globalization.CultureInfo.InvariantCulture);
        using dynamic read = a.GetData(); using dynamic mutable = a.ChangeData();
        using dynamic conversionRead = a.AsReadOnlyBuffer(); using dynamic conversionWrite = a.AsMutableBuffer();
        if (Convert.ToUInt64(read.Length()) != (ulong)expected.Length || !(bool)read.IsReadOnly() || (bool)mutable.IsReadOnly() || !(bool)conversionRead.IsReadOnly() || (bool)conversionWrite.IsReadOnly())
            throw new InvalidOperationException("Original vector view shape changed.");
        for (int axis = 0; axis < expected.Length; axis++)
        {
            if (Convert.ToDouble(read.Value((ulong)axis)) != expected[axis]) throw new InvalidOperationException("Pointer view narrowed data.");
            mutable.SetValue((ulong)axis, NativeScalar(11 + axis));
            if (Convert.ToDouble(conversionRead.Value((ulong)axis)) != 11 + axis) throw new InvalidOperationException("Const view did not observe original storage.");
            conversionWrite.SetValue((ulong)axis, NativeScalar(21 + axis));
        }
        Vector(owner, Enumerable.Range(0, expected.Length).Select(axis => (double)(21 + axis)).ToArray());
        using dynamic shared = mutable.Share(); mutable.Dispose();
        if (Convert.ToDouble(shared.Value(0UL)) != 21) throw new InvalidOperationException("View sharing depended on disposed wrapper.");
        bool readOnly = false, bounds = false;
        try { read.SetValue(0UL, 0); } catch (ArgumentException) { readOnly = true; }
        try { shared.Value(ulong.MaxValue); } catch (ArgumentOutOfRangeException) { bounds = true; }
        if (!readOnly || !bounds) throw new InvalidOperationException("View access policy failed.");
        reset();
        void Scalar(Func<dynamic> accessor, int axis)
        {
            using dynamic reference = accessor();
            if (Convert.ToUInt64(reference.Length()) != 1 || (bool)reference.IsReadOnly() || Convert.ToDouble(reference.Value(0UL)) != expected[axis])
                throw new InvalidOperationException("Mutable reference did not read the original element.");
            reference.SetValue(0UL, NativeScalar(31 + axis));
            double[] modified = (double[])expected.Clone(); modified[axis] = 31 + axis; Vector(owner, modified);
            reset();
        }
        Scalar(() => a.xReference(), 0); Scalar(() => a.yReference(), 1);
        if (expected.Length >= 3) { Scalar(() => a.zReference(), 2); Scalar(() => a.rReference(), 0); Scalar(() => a.gReference(), 1); Scalar(() => a.bReference(), 2); }
        if (expected.Length == 4) { Scalar(() => a.wReference(), 3); Scalar(() => a.aReference(), 3); }
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    public static (Float32BufferView View, WeakReference Owner) RetainedOwner()
    {
        var owner = new Vf(2, 3, 6); using var first = owner.ChangeData();
        return (first.Share(), new WeakReference(owner));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    public static WeakReference[] Abandon() => Enumerable.Range(0, 64).Select(_ => new WeakReference(new Vf(2, 3, 6))).ToArray();
    public static int Fault(string mode, int point)
    {
        using var a = new Vd(6, 8); using var b = new Vd(2, 4);
        using var integers = new Vi(int.MinValue, int.MaxValue); using var floats = new Vf(2, 3, 6);
        using var four = new NCollection_Vec4_double_(1, 2, 2, 4);
        using var shorts = new NCollection_Vec2_short_(6, 8);
#if UINT_PAIR_EVIDENCE
        using var uints = new NCollection_Vec2_unsignedint_(6, 8);
#endif
        IDisposable? result = null; bool failed = false; C.ArmAllocation(point);
        try
        {
            switch (mode)
            {
                case "default": result = new Vd(); break;
                case "arguments": result = new Vd(6, 8); break;
                case "copy": result = new Vd(a); break;
                case "unary": result = a.OperatorSubtract(); break;
                case "mutable-return": result = a.OperatorAddAssign(b); break;
                case "adl-return": result = OCCTFoundationFunctions.OperatorAdd(a, b); break;
                case "cross-module-return": result = C.CopyDouble(a); break;
                case "dump": _ = a.DumpJson(); break;
                case "read-view": result = a.GetData(); break;
                case "mutable-view": result = a.ChangeData(); break;
                case "reference-view": result = a.xReference(); break;
                case "conversion-view": result = a.AsMutableBuffer(); break;
                case "share-view": using (var first = a.ChangeData()) result = first.Share(); break;
                case "int-view": result = integers.ChangeData(); break;
                case "float-view": result = floats.zReference(); break;
                case "converted-value": result = new Vi(a); break;
                case "vec4-value": result = new NCollection_Vec4_float_(1, 2, 2, 4); break;
                case "vec4-copy": result = new NCollection_Vec4_double_(four); break;
                case "vec4-view": result = four.ChangeData(); break;
                case "vec4-reference": result = four.aReference(); break;
                case "vec4-conversion": result = new NCollection_Vec4_int_(four); break;
                case "vec4-cross-module": result = C.CopyDouble4(four); break;
                case "short-value": result = new NCollection_Vec2_short_(6, 8); break;
                case "short-copy": result = new NCollection_Vec2_short_(shorts); break;
                case "short-view": result = shorts.ChangeData(); break;
                case "short-reference": result = shorts.xReference(); break;
                case "short-conversion": result = new NCollection_Vec2_short_(a); break;
                case "short-cross-module": result = C.CopyShortPair(shorts); break;
#if UINT_PAIR_EVIDENCE
                case "uint-value": result = new NCollection_Vec2_unsignedint_(6, 8); break;
                case "uint-copy": result = new NCollection_Vec2_unsignedint_(uints); break;
                case "uint-view": result = uints.ChangeData(); break;
                case "uint-reference": result = uints.xReference(); break;
                case "uint-from-double": result = new NCollection_Vec2_unsignedint_(a); break;
                case "uint-to-int": result = new Vi(uints); break;
                case "uint-abs": result = uints.cwiseAbs(); break;
                case "uint-cross-module": result = C.CopyUIntPair(uints); break;
#endif
                default: throw new InvalidOperationException("Unknown fault mode.");
            }
        }
        catch (OutOfMemoryException) { failed = true; }
        int observed = C.AllocationCalls(); C.ArmAllocation(0); result?.Dispose();
        if (point == int.MaxValue ? failed || observed == 0 : !failed || observed != point)
            throw new InvalidOperationException($"Allocation point was not translated: {mode}/{point}/{observed}/{failed}");
        a.SetValues(6, 8); Vector(a, [6, 8]); Vector(b, [2, 4]);
        return observed;
    }
}
