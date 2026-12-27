using System.Runtime.CompilerServices;
using OCCT;
using Vs = OCCT.NCollection_Vec2_short_;
using Vi = OCCT.NCollection_Vec2_int_;
using Vf = OCCT.NCollection_Vec2_float_;
using Vd = OCCT.NCollection_Vec2_double_;

static class ShortCases
{
    public static void Run()
    {
        if (Vs.Length() != 2) throw new InvalidOperationException("Short vector dimension changed.");
        using var zero = new Vs(); using var uniform = new Vs(2);
        Check.Vector(zero, [0, 0]); Check.Vector(uniform, [2, 2]);
        Check.Returned(() => Vs.DX(), [1, 0]); Check.Returned(() => Vs.DY(), [0, 1]);
        using var a = new Vs(6, 8); using var b = new Vs(2, 4); using var copy = new Vs(a);
        using var across = ConcreteTemplateFixture.CopyShortPair(a);
        Check.Common(a, b, copy, [6, 8], [2, 4], true);
        Check.Vector(copy, [6, 8]); Check.Vector(across, [6, 8]);
        Check.Disposed(() => { using var rejected = ConcreteTemplateFixture.CopyShortPair(a); });
        using var source = new Vs(-2, 3);
        using var integers = new Vi(source); using var singles = new Vf(source); using var doubles = new Vd(source);
        source.Dispose(); Check.Vector(integers, [-2, 3]); Check.Vector(singles, [-2, 3]); Check.Vector(doubles, [-2, 3]);
        using var fromInt = new Vs(integers); using var fromFloat = new Vs(singles); using var fromDouble = new Vs(doubles);
        integers.Dispose(); singles.Dispose(); doubles.Dispose();
        Check.Vector(fromInt, [-2, 3]); Check.Vector(fromFloat, [-2, 3]); Check.Vector(fromDouble, [-2, 3]);
        Check.Disposed(() => { using var rejected = new Vs(integers); });
        Check.Disposed(() => { using var rejected = new Vs(singles); });
        Check.Disposed(() => { using var rejected = new Vs(doubles); });
        Check.Disposed(() => { using var rejected = new Vi(source); });
        Check.Disposed(() => { using var rejected = new Vf(source); });
        Check.Disposed(() => { using var rejected = new Vd(source); });
    }

    public static void Edges()
    {
        using var extremes = new Vs(short.MinValue, short.MaxValue); using var read = extremes.GetData();
        if (read.Value(0) != short.MinValue || read.Value(1) != short.MaxValue)
            throw new InvalidOperationException("Short pointer view narrowed signed extremes.");
        using var absolute = extremes.cwiseAbs();
        Check.Vector(absolute, [short.MinValue, short.MaxValue]);
        using var boundary = new Vd(-32768.999, 32767.999); using var truncated = new Vs(boundary);
        Check.Vector(truncated, [short.MinValue, short.MaxValue]);
        using var fraction = new Vf(-7.75f, 9.75f); using var fractionCopy = new Vs(fraction);
        Check.Vector(fractionCopy, [-7, 9]);
        foreach (double value in new[] { double.NaN, double.PositiveInfinity, double.NegativeInfinity, 32768d, -32769d })
        {
            using var source = new Vd(1, value); bool rejected = false;
            try { using var invalid = new Vs(source); } catch (ArgumentException) { rejected = true; }
            if (!rejected) throw new InvalidOperationException("Undefined final short component conversion was accepted.");
            source.SetValues(-3.9, 4.9); using var recovered = new Vs(source); Check.Vector(recovered, [-3, 4]);
        }
        // These calls retain the original MSVC/LLP64 signed narrowing semantics;
        // they do not promise the same implementation-defined result on other RIDs.
        using var wide = new Vi(65535, 32768); using var narrowed = new Vs(wide);
        Check.Vector(narrowed, [unchecked((short)65535), unchecked((short)32768)]);
        using var promoted = new Vs(300, 1);
        if (promoted.Dot(promoted) != unchecked((short)90001) || promoted.SquareModulus() != unchecked((short)90001))
            throw new InvalidOperationException("Original promoted-arithmetic short return conversion changed.");
        using var root = new Vs(1, 1);
        if (root.Modulus() != 1) throw new InvalidOperationException("Short sqrt truncation changed.");
        var retained = Retained();
        for (int n = 0; n < 2; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); }
        if (!retained.Owner.IsAlive || retained.View.Value(1) != short.MaxValue)
            throw new InvalidOperationException("Short Share lost its CLR root owner.");
        retained.View.Dispose();
        for (int n = 0; n < 8 && retained.Owner.IsAlive; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
        if (retained.Owner.IsAlive) throw new InvalidOperationException("Disposed short Share retained its owner.");
        foreach (var reference in Abandon())
        {
            for (int n = 0; n < 8 && reference.IsAlive; n++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
            if (reference.IsAlive) throw new InvalidOperationException("Short proxy finalizer did not run.");
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static (Int16BufferView View, WeakReference Owner) Retained()
    {
        var owner = new Vs(short.MinValue, short.MaxValue); using var view = owner.ChangeData();
        return (view.Share(), new WeakReference(owner));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static WeakReference[] Abandon() => Enumerable.Range(0, 16).Select(_ => new WeakReference(new Vs(6, 8))).ToArray();
}
