using System.Globalization;
using System.Reflection;
using System.Runtime.ExceptionServices;
using OCCT;

static class ExpandedCases
{
    static readonly Type[] Three = [typeof(NCollection_Vec3_int_), typeof(NCollection_Vec3_float_), typeof(NCollection_Vec3_double_)];
    static readonly Type[] Four = [typeof(NCollection_Vec4_int_), typeof(NCollection_Vec4_float_), typeof(NCollection_Vec4_double_)];
    static readonly Type[] NewTypes = [Three[0], Three[2], Four[0], Four[1], Four[2]];

    static object Invoke(MethodBase? method, object? receiver, params object[] arguments)
    {
        if (method is null) throw new InvalidOperationException("A required native vector declaration was not generated.");
        try { return method is ConstructorInfo constructor ? constructor.Invoke(arguments) : ((MethodInfo)method).Invoke(receiver, arguments)!; }
        catch (TargetInvocationException error) when (error.InnerException is not null)
        { ExceptionDispatchInfo.Capture(error.InnerException).Throw(); throw; }
    }
    static Type Element(Type type) => type.GetMethod("x", Type.EmptyTypes)!.ReturnType;
    static object Scalar(Type type, double value) => Convert.ChangeType(value, Element(type), CultureInfo.InvariantCulture);
    static int Dimension(Type type) => Convert.ToInt32(Invoke(type.GetMethod("Length", Type.EmptyTypes), null), CultureInfo.InvariantCulture);
    static Type Pair(Type type) => Element(type) == typeof(int) ? typeof(NCollection_Vec2_int_) :
                                  Element(type) == typeof(float) ? typeof(NCollection_Vec2_float_) : typeof(NCollection_Vec2_double_);
    static Type Triple(Type type) => Three.Single(candidate => Element(candidate) == Element(type));
    static IDisposable Coordinates(Type type, double[] values) => (IDisposable)Invoke(
        type.GetConstructor(Enumerable.Repeat(Element(type), values.Length).ToArray()), null,
        values.Select(value => Scalar(type, value)).ToArray());
    static IDisposable Construct(Type type, params object[] arguments) => (IDisposable)Invoke(
        type.GetConstructor(arguments.Select(value => value.GetType()).ToArray()), null, arguments);
    static IDisposable CopyAcross(Type type, object source)
    {
        string element = Element(type) == typeof(int) ? "Int" : Element(type) == typeof(float) ? "Float" : "Double";
        return (IDisposable)Invoke(typeof(ConcreteTemplateFixture).GetMethod("Copy" + element + Dimension(type), [type]), null, source);
    }

    public static void Run()
    {
        foreach (Type type in NewTypes)
        {
            int dimension = Dimension(type);
            double[] initial = dimension == 3 ? [2, 3, 6] : [1, 2, 2, 4];
            double[] other = dimension == 3 ? [1, 1, 2] : [1, 1, 1, 2];
            using var empty = Construct(type); Check.Vector(empty, new double[dimension]);
            using var uniform = Construct(type, Scalar(type, 2)); Check.Vector(uniform, Enumerable.Repeat(2d, dimension).ToArray());
            using var a = Coordinates(type, initial); using var b = Coordinates(type, other);
            using var clone = Construct(type, a); using var cross = CopyAcross(type, a);
            ConstructorsAndExtras(type, a, b);
            Swizzles(type, a, initial);
            Check.Common(a, b, clone, initial, other, Element(type) == typeof(int));
            Check.Vector(cross, initial); Check.Vector(clone, initial);
            Check.Disposed(() => { using var rejected = CopyAcross(type, a); });
        }
        Conversions(Three); Conversions(Four);
    }

    static void ConstructorsAndExtras(Type type, object source, object second)
    {
        dynamic a = source;
        int dimension = Dimension(type);
        using var pair = Coordinates(Pair(type), [2, 3]);
        if (dimension == 3)
        {
            using var fromPair = Construct(type, pair, Scalar(type, 6)); Check.Vector(fromPair, [2, 3, 6]);
            using var defaultZ = Construct(type, pair); Check.Vector(defaultZ, [2, 3, 0]);
            a.SetValues((dynamic)pair, 6);
            foreach ((string name, double[] expected) in new[] { ("DX", new double[] { 1, 0, 0 }),
                      ("DY", new double[] { 0, 1, 0 }), ("DZ", new double[] { 0, 0, 1 }) })
            { using var unit = (IDisposable)Invoke(type.GetMethod(name, Type.EmptyTypes), null); Check.Vector(unit, expected); }
            using var crossed = (IDisposable)Invoke(type.GetMethod("Cross", [type, type]), null, source, second);
            Check.Vector(crossed, [0, 2, -1]);
            double fraction = Element(type) == typeof(int) ? 0 : 0.25;
            using var lerp = (IDisposable)Invoke(type.GetMethod("GetLERP", [type, type, Element(type)]), null, source, second, Scalar(type, fraction));
            Check.Vector(lerp, Element(type) == typeof(int) ? [2, 3, 6] : [1.75, 2.5, 5]);
            using (dynamic normalized = a.Normalized()) Check.Vector((object)normalized,
                Element(type) == typeof(int) ? [0, 0, 0] : [2d / 7, 3d / 7, 6d / 7]);
            a.Normalize(); Check.Vector(source, Element(type) == typeof(int) ? [0, 0, 0] : [2d / 7, 3d / 7, 6d / 7]);
            a.SetValues(2, 3, 6);
        }
        else
        {
            using var fromPair = Construct(type, pair); Check.Vector(fromPair, [2, 3, 0, 0]);
            using var triple = Coordinates(Triple(type), [1, 2, 2]);
            using var defaultW = Construct(type, triple); Check.Vector(defaultW, [1, 2, 2, 0]);
            using var explicitW = Construct(type, triple, Scalar(type, 4)); Check.Vector(explicitW, [1, 2, 2, 4]);
            a.SetValues((dynamic)triple, 4);
            if (Convert.ToDouble(a.w()) != 4 || Convert.ToDouble(a.a()) != 4)
                throw new InvalidOperationException("Vec4 W/alpha aliases changed.");
        }
        if (Convert.ToDouble(a.r()) != (dimension == 3 ? 2 : 1) || Convert.ToDouble(a.g()) != (dimension == 3 ? 3 : 2)
            || Convert.ToDouble(a.b()) != (dimension == 3 ? 6 : 2))
            throw new InvalidOperationException("RGB aliases changed.");
    }

    static void Swizzles(Type type, object source, double[] coordinates)
    {
        string axes = coordinates.Length == 3 ? "xyz" : "xyzw";
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (char a in axes) foreach (char b in axes) if (a != b)
        {
            names.Add($"{a}{b}");
            foreach (char c in axes) if (c != a && c != b) names.Add($"{a}{b}{c}");
        }
        if (coordinates.Length == 4)
            foreach (char a in "rgb") foreach (char b in "rgb") foreach (char c in "rgb")
                if (a != b && a != c && b != c) names.Add($"{a}{b}{c}");
        foreach (string name in names)
        {
            using var result = (IDisposable)Invoke(type.GetMethod(name, Type.EmptyTypes), source);
            double[] expected = name.Select(axis => coordinates[axis switch { 'r' => 0, 'g' => 1, 'b' => 2, _ => axes.IndexOf(axis) }]).ToArray();
            Check.Vector(result, expected);
        }
        if (names.Count != (coordinates.Length == 3 ? 12 : 42)) throw new InvalidOperationException("Incomplete native swizzle requirements.");
    }

    static void Conversions(Type[] family)
    {
        int dimension = Dimension(family[0]);
        foreach (Type sourceType in family) foreach (Type target in family) if (sourceType != target)
        {
            double[] values = Element(sourceType) == typeof(int) ? [2, -3, 6, 4] :
                              Element(sourceType) == typeof(float) ? [2.25, -3.5, 6.25, 4.5] : [2.75, -3.75, 6.5, 4.25];
            using var source = Coordinates(sourceType, values[..dimension]);
            using var result = Construct(target, source);
            source.Dispose();
            Check.Vector(result, values[..dimension].Select(value => Element(target) == typeof(int) ? Math.Truncate(value) : value).ToArray());
            Check.Disposed(() => { using var bad = Construct(target, source); });
        }
    }

    public static void Edges()
    {
        using var integer = new NCollection_Vec3_int_(1, 1, 1);
        if (integer.Modulus() != 1) throw new InvalidOperationException("Vec3 integer sqrt truncation changed.");
        foreach (Type[] family in new[] { Three, Four })
        {
            int dimension = Dimension(family[0]);
            Type targetInt = family[0], sourceDouble = family[2], targetFloat = family[1];
            foreach (double invalid in new[] { double.NaN, double.PositiveInfinity, 2147483648d, -2147483649d })
            {
                double[] components = Enumerable.Repeat(1d, dimension).ToArray(); components[^1] = invalid;
                using var source = Coordinates(sourceDouble, components); bool rejected = false;
                try { using var bad = Construct(targetInt, source); } catch (ArgumentException) { rejected = true; }
                if (!rejected) throw new InvalidOperationException("Undefined final-component conversion was accepted.");
            }
            double[] huge = Enumerable.Repeat(1d, dimension).ToArray(); huge[^1] = double.MaxValue;
            using var overflow = Coordinates(sourceDouble, huge); bool overflowRejected = false;
            try { using var bad = Construct(targetFloat, overflow); } catch (ArgumentException) { overflowRejected = true; }
            if (!overflowRejected) throw new InvalidOperationException("Undefined final-component narrowing was accepted.");
        }
        var retained = Retained4();
        for (int attempt = 0; attempt < 2; ++attempt) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
        if (!retained.Owner.IsAlive || retained.View.Value(3) != 4) throw new InvalidOperationException("Vec4 Share lost its CLR root owner.");
        retained.View.Dispose();
        for (int attempt = 0; attempt < 8 && retained.Owner.IsAlive; ++attempt) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
        if (retained.Owner.IsAlive) throw new InvalidOperationException("Disposed Vec4 view retained its root owner.");
        // Exercise finalization for every new owning type. The shared
        // registry/allocator zero check in the caller verifies cleanup.
        foreach (WeakReference reference in Abandon())
        {
            for (int attempt = 0; attempt < 8 && reference.IsAlive; ++attempt)
            { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
            if (reference.IsAlive) throw new InvalidOperationException("Expanded vector finalizer did not run.");
        }
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static WeakReference[] Abandon() => NewTypes.Select(type => new WeakReference(Coordinates(type,
        Enumerable.Repeat(2d, Dimension(type)).ToArray()))).ToArray();

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static (DoubleBufferView View, WeakReference Owner) Retained4()
    {
        var owner = new NCollection_Vec4_double_(1,2,2,4);
        using var view = owner.ChangeData();
        return (view.Share(), new WeakReference(owner));
    }
}
