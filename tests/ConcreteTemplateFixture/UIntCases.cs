#if UINT_PAIR_EVIDENCE
using System.Runtime.CompilerServices;
using OCCT;
using Vu = OCCT.NCollection_Vec2_unsignedint_;
using Vi = OCCT.NCollection_Vec2_int_;
using Vs = OCCT.NCollection_Vec2_short_;
using Vf = OCCT.NCollection_Vec2_float_;
using Vd = OCCT.NCollection_Vec2_double_;

static class UIntCases
{
    static void Vector(Vu value, uint x, uint y)
    { if (value.x() != x || value.y() != y) throw new InvalidOperationException("Wrong native uint components."); }
    static void Result(Vu value, uint x, uint y) { using (value) Vector(value, x, y); }
    public static void Run()
    {
        if (Vu.Length() != 2) throw new InvalidOperationException("Native uint dimension changed.");
        using var zero = new Vu(); using var uniform = new Vu(2); Vector(zero, 0, 0); Vector(uniform, 2, 2);
        Result(Vu.DX(), 1, 0); Result(Vu.DY(), 0, 1);
        using var a = new Vu(6, 8); using var b = new Vu(2, 4); using var copy = new Vu(a);
        using var across = ConcreteTemplateFixture.CopyUIntPair(a); using var absolute = a.cwiseAbs();
        if (!a.IsEqual(copy) || !a.OperatorEqual(copy) || !a.OperatorNotEqual(b)) throw new InvalidOperationException("Uint equality changed.");
        Result(a.xy(), 6, 8); Result(a.yx(), 8, 6);
        using var read = a.GetData(); using var write = a.ChangeData();
        using var cr = a.AsReadOnlyBuffer(); using var cw = a.AsMutableBuffer();
        if (read.Length() != 2 || !read.IsReadOnly() || write.IsReadOnly() || !cr.IsReadOnly() || cw.IsReadOnly())
            throw new InvalidOperationException("Uint retained view contract changed.");
        write.SetValue(0, uint.MaxValue); cw.SetValue(1, 0x80000007U);
        if (read.Value(0) != uint.MaxValue || cr.Value(1) != 0x80000007U) throw new InvalidOperationException("Uint view lost high bits.");
        Expect<ArgumentException>(() => read.SetValue(0, 0)); Expect<ArgumentOutOfRangeException>(() => write.Value(ulong.MaxValue));
        using var shared = write.Share(); write.Dispose();
        if (shared.Value(0) != uint.MaxValue) throw new InvalidOperationException("Uint Share depends on disposed view proxy.");
        using var xr = a.xReference(); using var yr = a.yReference();
        if (xr.Length() != 1 || yr.Length() != 1 || xr.IsReadOnly() || yr.IsReadOnly()) throw new InvalidOperationException("Uint reference extent changed.");
        xr.SetValue(0, 9); yr.SetValue(0, 10); Vector(a, 9, 10); a.SetValues(6, 8); Vector(absolute, 6, 8);
        void Mutation(Vu result, uint x, uint y) { using (result) { Vector(a, x, y); a.SetValues(6, 8); Vector(result, x, y); } }
        Mutation(a.OperatorAddAssign(b), 8, 12); Mutation(a.OperatorSubtractAssign(b), 4, 4);
        Mutation(a.OperatorMultiplyAssign(b), 12, 32); Mutation(a.OperatorMultiplyAssign(2), 12, 16);
        Mutation(a.OperatorDivideAssign(b), 3, 2); Mutation(a.OperatorDivideAssign(2), 3, 4);
        a.Multiply(2); Vector(a, 12, 16); a.SetValues(6, 8);
        Result(a.Multiplied(2), 12, 16); Result(a.OperatorMultiply(2), 12, 16); Result(a.OperatorDivide(2), 3, 4);
        Result(a.OperatorSubtract(), unchecked(0U - 6U), unchecked(0U - 8U));
        Result(a.cwiseMin(b), 2, 4); Result(a.cwiseMax(b), 6, 8);
        if (a.maxComp() != 8 || a.minComp() != 6 || a.Dot(b) != 44 || a.SquareModulus() != 100 || a.Modulus() != 10)
            throw new InvalidOperationException("Original uint measures changed.");
        Result(OCCTFoundationFunctions.OperatorAdd(a, b), 8, 12); Result(OCCTFoundationFunctions.OperatorSubtract(a, b), 4, 4);
        Result(OCCTFoundationFunctions.OperatorMultiply(a, b), 12, 32); Result(OCCTFoundationFunctions.OperatorDivide(a, b), 3, 2);
        if (string.IsNullOrWhiteSpace(a.DumpJson()) || string.IsNullOrWhiteSpace(a.DumpJson(0))) throw new InvalidOperationException("Uint stream/default form was lost.");
        a.Dispose(); a.Dispose(); Expect<ObjectDisposedException>(() => a.x()); Expect<ObjectDisposedException>(() => a.cwiseAbs());
        Expect<ObjectDisposedException>(() => ConcreteTemplateFixture.CopyUIntPair(a));
        Expect<ObjectDisposedException>(() => OCCTFoundationFunctions.OperatorAdd(a, b));
        Expect<InvalidOperationException>(() => read.Value(0)); Expect<InvalidOperationException>(() => shared.Value(0));
        Expect<InvalidOperationException>(() => xr.Value(0)); Vector(copy, 6, 8); Vector(across, 6, 8); Vector(absolute, 6, 8);
        Conversions();
    }

    static void Conversions()
    {
        using var u = new Vu(6, 8); using var i = new Vi(-2, 3); using var s = new Vs(-2, 3);
        using var f = new Vf(2.75f, 3.75f); using var d = new Vd(2.75, 3.75);
        using var toInt = new Vi(u); using var toShort = new Vs(u); using var toFloat = new Vf(u); using var toDouble = new Vd(u);
        using var fromInt = new Vu(i); using var fromShort = new Vu(s); using var fromFloat = new Vu(f); using var fromDouble = new Vu(d);
        u.Dispose(); i.Dispose(); s.Dispose(); f.Dispose(); d.Dispose();
        Check.Vector(toInt, [6, 8]); Check.Vector(toShort, [6, 8]); Check.Vector(toFloat, [6, 8]); Check.Vector(toDouble, [6, 8]);
        Vector(fromInt, unchecked((uint)-2), 3); Vector(fromShort, unchecked((uint)-2), 3); Vector(fromFloat, 2, 3); Vector(fromDouble, 2, 3);
        Expect<ObjectDisposedException>(() => new Vi(u)); Expect<ObjectDisposedException>(() => new Vs(u));
        Expect<ObjectDisposedException>(() => new Vf(u)); Expect<ObjectDisposedException>(() => new Vd(u));
        Expect<ObjectDisposedException>(() => new Vu(i)); Expect<ObjectDisposedException>(() => new Vu(s));
        Expect<ObjectDisposedException>(() => new Vu(f)); Expect<ObjectDisposedException>(() => new Vu(d));
    }

    public static void Edges()
    {
        using var high = new Vu(uint.MaxValue, 0x80000000U); using var abs = high.cwiseAbs();
        using var signed = new Vi(high); using var shorts = new Vs(high); using var floating = new Vf(high); using var doubles = new Vd(high);
        high.Dispose(); Vector(abs, uint.MaxValue, 0x80000000U);
        // Preserve the actual MSVC win-x64 signed narrowing behavior, separately
        // from the standard-defined unsigned/floating conversions.
        Check.Vector(signed, [-1, int.MinValue]); Check.Vector(shorts, [-1, 0]);
        Check.Vector(floating, [(double)(float)uint.MaxValue, 2147483648d]); Check.Vector(doubles, [uint.MaxValue, 2147483648d]);
        using var roundedSource = new Vu(16777217, 16777219); using var rounded = new Vf(roundedSource);
        Check.Vector(rounded, [16777216, 16777220]);
        using var doubleBoundary = new Vd(-0.999, double.BitDecrement(4294967296d)); using var truncated = new Vu(doubleBoundary);
        Vector(truncated, 0, uint.MaxValue);
        using var floatBoundary = new Vf(-0.999f, float.BitDecrement(4294967296f)); using var floatTruncated = new Vu(floatBoundary);
        Vector(floatTruncated, 0, 4294967040U);
        foreach (double invalid in new[] { double.NaN, double.PositiveInfinity, double.NegativeInfinity, -1d, 4294967296d })
        {
            using var source = new Vd(1, invalid); Expect<ArgumentException>(() => new Vu(source));
            source.SetValues(-0.5, 3.9); using var recovered = new Vu(source); Vector(recovered, 0, 3);
        }
        foreach (float invalid in new[] { float.NaN, float.PositiveInfinity, float.NegativeInfinity, -1f, 4294967296f })
        {
            using var source = new Vf(1, invalid); Expect<ArgumentException>(() => new Vu(source));
            source.SetValues(-0.5f, 3.9f); using var recovered = new Vu(source); Vector(recovered, 0, 3);
        }
        using (var value = new Vu(0, 0x80000000U)) Result(value.OperatorSubtract(), 0, 0x80000000U);
        using (var value = new Vu(1, 1)) if (value.Modulus() != 1) throw new InvalidOperationException("Uint sqrt truncation changed.");
        var retained = Retained();
        for (int n = 0; n < 2; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); }
        if (!retained.Owner.IsAlive || retained.View.Value(0) != uint.MaxValue) throw new InvalidOperationException("Uint Share lost its CLR root.");
        retained.View.Dispose();
        for (int n = 0; n < 8 && retained.Owner.IsAlive; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
        if (retained.Owner.IsAlive) throw new InvalidOperationException("Disposed uint Share retained its CLR root.");
        foreach (var reference in Abandon())
        {
            for (int n = 0; n < 8 && reference.IsAlive; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
            if (reference.IsAlive) throw new InvalidOperationException("Uint proxy finalizer did not run.");
        }
    }
    static void Expect<T>(Action action) where T : Exception
    { try { action(); } catch (T) { return; } throw new InvalidOperationException("Expected "+typeof(T).Name); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (UInt32BufferView View, WeakReference Owner) Retained()
    { var owner = new Vu(uint.MaxValue, 0x80000000U); using var first = owner.ChangeData(); return (first.Share(), new WeakReference(owner)); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static WeakReference[] Abandon() => Enumerable.Range(0, 16).Select(_ => new WeakReference(new Vu(6, 8))).ToArray();
}
#endif
