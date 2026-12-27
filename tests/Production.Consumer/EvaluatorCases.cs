// D184: C# delegates as OCCT's abstract evaluator classes.
using OCCT;

internal static class EvaluatorCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("spline-times-managed-function", Splines);
        yield return ("managed-curve-approximation", Curve);
        yield return ("managed-surface-approximation", Surface);
        yield return ("evaluator-errors-and-lifetime", Errors);
        yield return ("managed-math-one-variable", MathOneVariable);
        yield return ("managed-math-several-variables", MathSeveralVariables);
        yield return ("managed-math-equation-systems", MathEquationSystems);
        yield return ("managed-math-errors", MathErrors);
        yield return ("managed-fitted-function", Fitting);
        yield return ("managed-loop-helpers", Loops);
        yield return ("managed-build-tool", BuildTool);
        yield return ("received-obj-shapes", ReceivedShapes);
    }

    private static NCollection_Array1_double Array(params double[] values)
    {
        var array = new NCollection_Array1_double(1, values.Length);
        for (int i = 0; i < values.Length; i++) array.SetValue(i + 1, values[i]);
        return array;
    }

    private static Handle_NCollection_HArray1_double Tolerances(double value)
    {
        Handle_NCollection_HArray1_double array = Handle_NCollection_HArray1_double.Create(1, 1);
        array.SetValue(1, value);
        return array;
    }

    private static Handle_NCollection_HArray2_double Frontiers(double value)
    {
        Handle_NCollection_HArray2_double array = Handle_NCollection_HArray2_double.Create(1, 1, 1, 4);
        for (int side = 1; side <= 4; side++) array.SetValue(1, side, value);
        return array;
    }

    private static double Middle(NCollection_Array1_double cubic) =>
        (cubic.Value(1) + 3 * cubic.Value(2) + 3 * cubic.Value(3) + cubic.Value(4)) / 8;

    private static void Splines()
    {
        // The line x(t) = t on [0, 1] times t * t, and the line at t * t, as cubic splines.
        int calls = 0;
        using var square = new BSplCurveEvaluator((int derivative, ReadOnlySpan<double> range, double t, out double result) =>
        {
            calls++;
            result = derivative switch { 0 => t * t, 1 => 2 * t, 2 => 2, _ => 0 };
            return range.Length == 2 && range[0] == 0 && range[1] == 1 ? 0 : 1;
        });
        using NCollection_Array1_double knots = Array(0, 0, 1, 1), poles = Array(0, 1), newKnots = Array(0, 0, 0, 0, 1, 1, 1, 1), product = Array(0, 0, 0, 0);
        int status = -1;
        BSplCLib.FunctionMultiply(square, 1, knots, poles, newKnots, 3, product, ref status);
        Require.True(status == 0 && calls > 0 && Math.Abs(Middle(product) - 0.125) < 1e-12, $"The product is wrong: {Middle(product)}, status {status}.");
        BSplCLib.FunctionReparameterise(square, 1, knots, poles, newKnots, 3, product, ref status);
        Require.True(status == 0 && Math.Abs(Middle(product) - 0.25) < 1e-12, $"The reparameterised line is wrong: {Middle(product)}, status {status}.");
    }

    private static int Helix(ReadOnlySpan<double> range, double t, int derivative, Span<double> result)
    {
        if (result.Length != 3 || range.Length != 2) return 1;
        double angle = t + derivative * Math.PI / 2;
        (result[0], result[1], result[2]) = (Math.Cos(angle), Math.Sin(angle), derivative switch { 0 => t, 1 => 1, _ => 0 });
        return 0;
    }

    private static void Curve()
    {
        using var helix = new AdvApproxEvaluator(Helix);
        using var none = new Handle_NCollection_HArray1_double();
        using Handle_NCollection_HArray1_double tolerance = Tolerances(1e-6);
        using var approximation = new AdvApprox_ApproxAFunction(0, 0, 1, none, none, tolerance, 0, 1, GeomAbs_Shape.GeomAbs_C1, 8, 16, helix);
        Require.True(approximation.IsDone() && approximation.HasResult() && approximation.MaxError(3, 1) < 1e-6, $"The approximation failed: {approximation.MaxError(3, 1)}.");
        using var maker = new GeomLib_MakeCurvefromApprox(approximation);
        Require.True(maker.IsDone() && maker.Nb3DSpaces() == 1, "The curve was not made.");
        using Handle_Geom_BSplineCurve curve = maker.Curve(1);
        using gp_Pnt point = curve.Value(0.4), expected = new(Math.Cos(0.4), Math.Sin(0.4), 0.4);
        Require.True(point.Distance(expected) < 1e-6, $"The curve misses the helix by {point.Distance(expected)}.");
    }

    private static void Surface()
    {
        int longest = 0;
        using var wave = new AdvApp2VarEvaluator((uRange, vRange, favorIso, constant, parameters, du, dv, result) =>
        {
            if (uRange.Length != 2 || vRange.Length != 2 || result.Length != 3 * parameters.Length) return 1;
            longest = Math.Max(longest, parameters.Length);
            for (int i = 0; i < parameters.Length; i++)
            {
                (double u, double v) = favorIso == 1 ? (constant, parameters[i]) : (parameters[i], constant);
                result[3 * i] = (du, dv) switch { (0, 0) => u, (1, 0) => 1, _ => 0 };
                result[3 * i + 1] = (du, dv) switch { (0, 0) => v, (0, 1) => 1, _ => 0 };
                result[3 * i + 2] = Math.Sin(u + du * Math.PI / 2) * Math.Cos(v + dv * Math.PI / 2);
            }
            return 0;
        });
        using Handle_NCollection_HArray1_double none = Tolerances(0), tolerance = Tolerances(1e-4);
        using Handle_NCollection_HArray2_double noFrontier = Frontiers(0), frontier = Frontiers(1e-5);
        using AdvApprox_DichoCutting cutU = new(), cutV = new();
        using var approximation = new AdvApp2Var_ApproxAFunc2Var(0, 0, 1, none, none, tolerance, noFrontier, noFrontier, frontier, 0, 1, 0, 1,
            GeomAbs_IsoType.GeomAbs_IsoU, GeomAbs_Shape.GeomAbs_C1, GeomAbs_Shape.GeomAbs_C1, 0, 8, 8, 16, wave, cutU, cutV);
        Require.True(approximation.IsDone() && approximation.HasResult() && longest > 1, "The surface approximation failed.");
        using Handle_Geom_BSplineSurface surface = approximation.Surface(1);
        using gp_Pnt point = surface.Value(0.3, 0.6), expected = new(0.3, 0.6, Math.Sin(0.3) * Math.Cos(0.6));
        Require.True(point.Distance(expected) < 1e-4, $"The surface misses the wave by {point.Distance(expected)}.");
    }

    private static AdvApprox_SimpleApprox Retaining(PLib_JacobiPolynomial basis, Func<int> calls)
    {
        // The native algorithm keeps the evaluator's address: the proxies keep the evaluator alive.
        var function = new AdvApproxEvaluator((range, t, derivative, result) => { calls(); return Helix(range, t, derivative, result); });
        return AdvApprox_SimpleApprox.Create(3, 1, GeomAbs_Shape.GeomAbs_C1, 8, 15, basis, function);
    }

    private static void Errors()
    {
        using var none = new Handle_NCollection_HArray1_double();
        using Handle_NCollection_HArray1_double tolerance = Tolerances(1e-6);
        AdvApprox_ApproxAFunction Approximate(AdvApproxEvaluator function) =>
            new(0, 0, 1, none, none, tolerance, 0, 1, GeomAbs_Shape.GeomAbs_C1, 8, 16, function);

        using (var throwing = new AdvApproxEvaluator((_, _, _, _) => throw new InvalidOperationException("测试 text")))
        {
            Exception? error = null;
            try { Approximate(throwing).Dispose(); } catch (Exception failure) { error = failure; }
            Require.True(error != null && error.Message.Contains("System.InvalidOperationException: 测试 text", StringComparison.Ordinal), $"The managed exception was lost: {error}.");
        }
        using (var failing = new AdvApproxEvaluator((_, _, _, _) => 5))
        {
            bool done = false;
            try { using AdvApprox_ApproxAFunction result = Approximate(failing); done = result.IsDone(); } catch (Exception) { }
            Require.True(!done, "An error code did not end the approximation.");
        }
        Require.Throws<ArgumentNullException>(() => new AdvApproxEvaluator(null!).Dispose());
        var disposed = new AdvApproxEvaluator(Helix);
        disposed.Dispose();
        disposed.Dispose();
        Require.Throws<ObjectDisposedException>(() => Approximate(disposed).Dispose());

        int count = 0;
        using var basis = new PLib_JacobiPolynomial(8, GeomAbs_Shape.GeomAbs_C1);
        using AdvApprox_SimpleApprox simple = Retaining(basis, () => ++count);
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        using var dimensions = new NCollection_Array1_int(1, 1);
        dimensions.SetValue(1, 3);
        using NCollection_Array1_double tolerances = Array(1e-6);
        simple.Perform(dimensions, tolerances, 0, 1, 8);
        Require.True(simple.IsDone() && count > 0 && simple.MaxError(1) < 1e-6, $"The retained evaluator was not used: {count} calls.");
    }

    // D187: C# delegates as OCCT's abstract math function classes.
    private static math_VectorBase_double_ Vector(int lower, params double[] values)
    {
        var vector = new math_VectorBase_double_(lower, lower + values.Length - 1);
        for (int i = 0; i < values.Length; i++) vector.SetValueMutable(lower + i, values[i]);
        return vector;
    }

    private static bool Near(math_VectorBase_double_ vector, double x, double y, double tolerance) =>
        vector.Length() == 2 && Math.Abs(vector.Value(vector.Lower()) - x) < tolerance && Math.Abs(vector.Value(vector.Lower() + 1) - y) < tolerance;

    private static void MathOneVariable()
    {
        int calls = 0;
        using var parabola = new MathFunctionEvaluator((double x, out double value) => { calls++; value = (x - 2) * (x - 2) + 1; return true; });
        double direct = 0;
        Require.True(parabola.Value(3, ref direct) && direct == 2, $"The direct call returned {direct}.");
        using var brent = new math_BrentMinimum(1e-10);
        brent.Perform(parabola, 0, 1, 5);
        Require.True(brent.IsDone() && Math.Abs(brent.Location() - 2) < 1e-4 && Math.Abs(brent.Minimum() - 1) < 1e-8 && calls > 2,
            $"Brent's minimum is wrong: {brent.Location()}, {brent.Minimum()}, {calls} calls.");

        using var root = new MathFunctionWithDerivativeEvaluator((double x, out double value, out double derivative) =>
        {
            value = x * x - 2;
            derivative = 2 * x;
            return true;
        });
        double f = 0, d = 0;
        Require.True(root.Values(3, ref f, ref d) && f == 7 && d == 6 && root.Derivative(1, ref d) && d == 2, $"The derivative call returned {f}, {d}.");
        using var newton = new math_NewtonFunctionRoot(0, 3, 1e-12, 1e-12);
        newton.Perform(root, 1);
        Require.True(newton.IsDone() && Math.Abs(newton.Root() - Math.Sqrt(2)) < 1e-9, $"Newton's root is wrong: {newton.Root()}.");
        using var bracketed = new math_FunctionRoot(root, 1, 1e-12, 0, 3);
        Require.True(bracketed.IsDone() && Math.Abs(bracketed.Root() - Math.Sqrt(2)) < 1e-9, $"The bracketed root is wrong: {bracketed.Root()}.");
    }

    // (x - 1)^2 + 2 (y + 0.5)^2 + 3, smallest at (1, -0.5).
    private static double Bowl(ReadOnlySpan<double> x) => (x[0] - 1) * (x[0] - 1) + 2 * (x[1] + 0.5) * (x[1] + 0.5) + 3;

    private static void BowlGradient(ReadOnlySpan<double> x, Span<double> gradient)
    {
        gradient[0] = 2 * (x[0] - 1);
        gradient[1] = 4 * (x[1] + 0.5);
    }

    private static void MathSeveralVariables()
    {
        using var bowl = new MathMultipleVarFunctionEvaluator(2, (ReadOnlySpan<double> x, out double value) => { value = Bowl(x); return x.Length == 2; });
        using math_VectorBase_double_ start = Vector(1, 0, 0), zeroBased = Vector(0, 1, -0.5);
        double measured = 0;
        Require.True(bowl.NbVariables() == 2 && bowl.Value(zeroBased, ref measured) && measured == 3, $"A vector with lower bound 0 was read wrong: {measured}.");
        using var directions = new math_Matrix(1, 2, 1, 2, 0.0);
        directions.SetDiag(1);
        using var powell = new math_Powell(bowl, 1e-10, 200);
        powell.Perform(bowl, start, directions);
        using (math_VectorBase_double_ location = powell.Location())
            Require.True(powell.IsDone() && Near(location, 1, -0.5, 1e-4) && Math.Abs(powell.Minimum() - 3) < 1e-8, $"Powell's minimum is wrong: {powell.Minimum()}.");

        int gradients = 0;
        using var withGradient = new MathMultipleVarFunctionWithGradientEvaluator(2, (ReadOnlySpan<double> x, out double value, Span<double> gradient) =>
        {
            value = Bowl(x);
            if (!gradient.IsEmpty) { gradients++; BowlGradient(x, gradient); }
            return true;
        });
        using var bfgs = new math_BFGS(2, 1e-12, 200);
        bfgs.Perform(withGradient, start);
        using (math_VectorBase_double_ location = bfgs.Location())
            Require.True(bfgs.IsDone() && Near(location, 1, -0.5, 1e-5) && gradients > 0, $"BFGS's minimum is wrong after {gradients} gradients.");

        // The Hessian by rows; a deliberately unsymmetric one shows the layout in a direct call.
        double skew = 0;
        using var withHessian = new MathMultipleVarFunctionWithHessianEvaluator(2, (ReadOnlySpan<double> x, out double value, Span<double> gradient, Span<double> hessian) =>
        {
            value = Bowl(x);
            if (!gradient.IsEmpty) BowlGradient(x, gradient);
            if (!hessian.IsEmpty) (hessian[0], hessian[1], hessian[2], hessian[3]) = (2, skew, -skew, 4);
            return gradient.Length is 0 or 2 && hessian.Length is 0 or 4;
        });
        using var newton = new math_NewtonMinimum(withHessian, 1e-12, 100);
        newton.Perform(withHessian, start);
        using (math_VectorBase_double_ location = newton.Location())
            Require.True(newton.IsDone() && Near(location, 1, -0.5, 1e-8), $"Newton's minimum is wrong: {newton.Minimum()}.");
        skew = 7;
        using math_VectorBase_double_ g = Vector(1, 0, 0);
        using var h = new math_Matrix(1, 2, 1, 2, 0.0);
        Require.True(withHessian.Values(start, ref measured, g, h) && measured == 4.5 && g.Value(1) == -2 && g.Value(2) == 2
            && h.Value(1, 2) == 7 && h.Value(2, 1) == -7 && h.Value(2, 2) == 4, "The Hessian was not written by rows.");
    }

    private static void MathEquationSystems()
    {
        // x^2 + y^2 = 4 and x = y; the Jacobian by rows.
        int derivatives = 0;
        using var circle = new MathFunctionSetWithDerivativesEvaluator(2, 2, (ReadOnlySpan<double> x, Span<double> values, Span<double> jacobian) =>
        {
            if (!values.IsEmpty) (values[0], values[1]) = (x[0] * x[0] + x[1] * x[1] - 4, x[0] - x[1]);
            if (!jacobian.IsEmpty) { derivatives++; (jacobian[0], jacobian[1], jacobian[2], jacobian[3]) = (2 * x[0], 2 * x[1], 1, -1); }
            return values.Length is 0 or 2 && jacobian.Length is 0 or 4;
        });
        Require.True(circle.NbVariables() == 2 && circle.NbEquations() == 2, "The sizes of the system are wrong.");
        using math_VectorBase_double_ tolerance = Vector(1, 1e-12, 1e-12), start = Vector(1, 1, 0.5);
        using var solver = new math_FunctionSetRoot(circle, tolerance, 100);
        solver.Perform(circle, start);
        using (math_VectorBase_double_ solution = solver.Root())
            Require.True(solver.IsDone() && Near(solution, Math.Sqrt(2), Math.Sqrt(2), 1e-9) && derivatives > 0, $"The system was not solved after {derivatives} derivatives.");
        using math_VectorBase_double_ probe = Vector(1, 1, 3), residuals = Vector(1, 0, 0);
        using var matrix = new math_Matrix(1, 2, 1, 2, 0.0);
        Require.True(circle.Values(probe, residuals, matrix) && residuals.Value(1) == 6 && residuals.Value(2) == -2
            && matrix.Value(1, 2) == 6 && matrix.Value(2, 1) == 1, "The Jacobian was not written by rows.");
        matrix.Init(0);
        Require.True(circle.Derivatives(probe, matrix) && matrix.Value(1, 1) == 2 && matrix.Value(2, 2) == -1, "The derivatives alone are wrong.");

        // [x, x^2] integrated on [0, 1].
        using var powers = new MathFunctionSetEvaluator(1, 2, (ReadOnlySpan<double> x, Span<double> values) =>
        {
            (values[0], values[1]) = (x[0], x[0] * x[0]);
            return true;
        });
        using math_VectorBase_double_ lower = Vector(1, 0), upper = Vector(1, 1);
        using var order = new math_VectorBase_int_(1, 1);
        order.SetValueMutable(1, 4);
        using var integral = new math_GaussSetIntegration(powers, lower, upper, order);
        using (math_VectorBase_double_ result = integral.Value())
            Require.True(integral.IsDone() && Near(result, 0.5, 1.0 / 3, 1e-12), "The integral of the managed system is wrong.");
    }

    private static void MathErrors()
    {
        Require.Throws<ArgumentNullException>(() => new MathFunctionEvaluator(null!).Dispose());
        Require.Throws<ArgumentException>(() => new MathMultipleVarFunctionEvaluator(0, (ReadOnlySpan<double> _, out double value) => { value = 0; return true; }).Dispose());
        Require.Throws<ArgumentException>(() => new MathFunctionSetEvaluator(1, 0, (_, _) => true).Dispose());
        using (var refusing = new MathFunctionEvaluator((double x, out double value) => { value = x; return false; }))
        {
            double returned = 0;
            Require.True(!refusing.Value(4, ref returned) && returned == 4, "A false return did not reach OCCT.");
        }
        using (var throwing = new MathFunctionWithDerivativeEvaluator((double x, out double value, out double derivative) => throw new InvalidOperationException("测试 math")))
        {
            Exception? error = null;
            try { using var newton = new math_NewtonFunctionRoot(0, 3, 1e-12, 1e-12); newton.Perform(throwing, 1); } catch (Exception failure) { error = failure; }
            Require.True(error != null && error.Message.Contains("System.InvalidOperationException: 测试 math", StringComparison.Ordinal), $"The managed exception was lost: {error}.");
        }
        using (var bowl = new MathMultipleVarFunctionEvaluator(2, (ReadOnlySpan<double> x, out double value) => { value = Bowl(x); return true; }))
        using (math_VectorBase_double_ wrong = Vector(1, 1, 2, 3))
            Require.Throws<ArgumentException>(() => { double returned = 0; bowl.Value(wrong, ref returned); });
        var disposed = new MathFunctionEvaluator((double x, out double value) => { value = x; return true; });
        disposed.Dispose();
        disposed.Dispose();
        using var brent = new math_BrentMinimum(1e-8);
        Require.Throws<ObjectDisposedException>(() => brent.Perform(disposed, 0, 1, 5));
    }

    private static void Fitting()
    {
        // A helix in space and a parabola in the plane, fitted together.
        int values = 0, slopes = 0;
        using var function = new AppContEvaluator(1, 1, 0, 1.5, (double t, int derivative, Span<double> space, Span<double> plane) =>
        {
            if (derivative == 0) { values++; (space[0], space[1], space[2]) = (Math.Cos(t), Math.Sin(t), t); (plane[0], plane[1]) = (t, t * t); }
            else { slopes++; (space[0], space[1], space[2]) = (-Math.Sin(t), Math.Cos(t), 1); (plane[0], plane[1]) = (1, 2 * t); }
            return space.Length == 3 && plane.Length == 2;
        });
        Require.True(function.FirstParameter() == 0 && function.LastParameter() == 1.5 && function.GetNbOf3dPoints() == 1 && function.GetNbOf2dPoints() == 1,
            "The fitted function does not describe itself.");
        using (var fitted = new Approx_FitAndDivide(function, 4, 8, 1e-5, 1e-5, true))
        {
            Require.True(fitted.IsAllApproximated() && fitted.NbMultiCurves() >= 1, "The managed function was not fitted.");
            double first = 0, last = 0;
            fitted.Parameters(1, ref first, ref last);
            using AppParCurves_MultiCurve piece = fitted.Value(1);
            using var space = new gp_Pnt();
            using var plane = new gp_Pnt2d();
            piece.Value(1, 0.5, space);
            piece.Value(2, 0.5, plane);
            double middle = (first + last) / 2;
            Require.True(Math.Abs(space.X() - Math.Cos(space.Z())) < 1e-4 && Math.Abs(space.Y() - Math.Sin(space.Z())) < 1e-4 && Math.Abs(plane.Y() - plane.X() * plane.X()) < 1e-4
                && Math.Abs(space.Z() - middle) < 0.2, $"The fitted curves pass ({space.X()}, {space.Y()}, {space.Z()}) and ({plane.X()}, {plane.Y()}).");
        }
        using (var least = new AppCont_LeastSquare(function, 0, 1.5, AppParCurves_Constraint.AppParCurves_TangencyPoint, AppParCurves_Constraint.AppParCurves_TangencyPoint, 6, 20))
        {
            double sum = 0, space = 1, plane = 1;
            least.Error(ref sum, ref space, ref plane);
            Require.True(least.IsDone() && space < 1e-4 && plane < 1e-4, $"The least squares are off by {space} and {plane}.");
        }
        Require.True(values > 20 && slopes > 0, $"OCCT asked for {values} points and {slopes} derivatives.");
        Require.Throws<ArgumentException>(() => new AppContEvaluator(0, 0, 0, 1, (_, _, _, _) => true).Dispose());
        Require.Throws<ArgumentException>(() => new AppContEvaluator(1, 0, 1, 1, (_, _, _, _) => true).Dispose());
        Require.Throws<ArgumentNullException>(() => new AppContEvaluator(1, 0, 0, 1, null!).Dispose());
        using var wrong = new NCollection_Array1_gp_Pnt2d(1, 3);
        using var points = new NCollection_Array1_gp_Pnt(1, 1);
        Require.Throws<ArgumentException>(() => function.Value(0, wrong, points));
    }

    // A unit square 1-2-3-4 with the diagonal 1-3, which both triangles use.
    private static void Loops()
    {
        double[,] at = { { 0, 0 }, { 0, 0 }, { 1, 0 }, { 1, 1 }, { 0, 1 } };
        int asked = 0;
        bool Straight(int from, int to, bool atEnd, out double x, out double y)
        {
            asked++;
            (x, y) = (at[to, 0] - at[from, 0], at[to, 1] - at[from, 1]);
            return true;
        }
        using Handle_NCollection_IncAllocator memory = Handle_NCollection_IncAllocator.Create();
        using Handle_NCollection_BaseAllocator allocator = memory.AsNCollection_BaseAllocator();
        var flat = new PolyLoops2DHelper(Straight);
        using (var loops = Poly_MakeLoops2D.Create(true, flat, allocator)) Split(loops, flat.AddLink);
        Require.True(asked > 0, "OCCT did not ask for a tangent.");
        using (NCollection_List_Poly_MakeLoops__Link links = flat.GetAdjacentLinks(1)) Require.True(links.Size() == 3, $"Node 1 has {links.Size()} links.");
        flat.ClearLinks();
        using (NCollection_List_Poly_MakeLoops__Link links = flat.GetAdjacentLinks(1)) Require.True(links.IsEmpty(), "The links are still there.");
        int normals = 0;
        using (var solid = new PolyLoops3DHelper(
            (int from, int to, bool atEnd, out double x, out double y, out double z) => { z = 0; return Straight(from, to, atEnd, out x, out y); },
            (int node, out double x, out double y, out double z) => { normals++; (x, y, z) = (0, 0, 1); return true; }))
        using (var loops = Poly_MakeLoops3D.Create(solid, allocator)) Split(loops, solid.AddLink);
        Require.True(normals > 0, "OCCT did not ask for a normal.");
        var kept = Poly_MakeLoops2D.Create(true, flat, allocator);
        flat.Dispose();
        Require.Throws<ObjectDisposedException>(() => kept.Perform()); // It keeps the helper's address.
        Require.Throws<ArgumentNullException>(() => new PolyLoops2DHelper(null!).Dispose());
    }

    private static void Split(Poly_MakeLoops loops, Action<int, int> describe)
    {
        foreach ((int from, int to) in new[] { (1, 2), (2, 3), (3, 4), (4, 1), (1, 3) })
        {
            describe(from, to);
            using var link = new Poly_MakeLoops_Link(from, to);
            if (from + to == 4 && to == 3) link.SetField_flags((int)Poly_MakeLoops_LinkFlag.LF_Both);
            loops.AddLink(link);
        }
        int result = loops.Perform();
        Require.True(result == (int)Poly_MakeLoops_ResultCode.RC_LoopsDone && loops.GetNbLoops() == 2 && loops.GetNbHanging() == 0,
            $"The square gave {loops.GetNbLoops()} loops (result {result}).");
        for (int i = 1; i <= 2; i++)
        {
            using NCollection_List_Poly_MakeLoops__Link loop = loops.GetLoop(i);
            Require.True(loop.Size() == 3, $"Loop {i} has {loop.Size()} links.");
        }
    }
    // Nodes 1 to 7 of a binary tree, queued by the managed work on OCCT's thread; node 5 fails there.
    private static void BuildTool()
    {
        using var queue = new BVH_BuildQueue();
        int sum = 0, home = Environment.CurrentManagedThreadId, elsewhere = 0;
        using var tool = new BVHBuildTool(node =>
        {
            Interlocked.Add(ref sum, node);
            if (Environment.CurrentManagedThreadId != home) Interlocked.Increment(ref elsewhere);
            if (node < 4) { queue.Enqueue(2 * node); queue.Enqueue(2 * node + 1); }
            if (node == 5) throw new InvalidOperationException("测试 node");
        });
        queue.Enqueue(1);
        using (Handle_BVH_BuildThread thread = Handle_BVH_BuildThread.Create(tool, queue))
        {
            thread.Run();
            thread.Wait();
        }
        Require.True(sum == 28 && elsewhere == 7 && queue.Size() == 0, $"The queue gave the sum {sum}; {elsewhere} nodes ran on OCCT's thread.");
        Require.True(tool.FirstFailure().Contains("System.InvalidOperationException: 测试 node", StringComparison.Ordinal), $"The failure reads '{tool.FirstFailure()}'.");
        using var quiet = new BVHBuildTool(_ => { });
        quiet.Perform(1);
        Require.True(quiet.FirstFailure().Length == 0, "A tool that did not fail reports a failure.");
        Require.Throws<ArgumentNullException>(() => new BVHBuildTool(null!).Dispose());
    }

    // Two objects of an OBJ file, the first of them with two groups.
    private static void ReceivedShapes()
    {
        using var receiver = new RWObjShapeReceiver();
        using Handle_RWObj_TriangulationReader reader = Handle_RWObj_TriangulationReader.Create();
        reader.SetCreateShapes(true);
        reader.SetShapeReceiver(receiver);
        using var text = new NativeMemoryStream();
        text.Write("o first\nv 0 0 0\nv 1 0 0\nv 0 1 0\nv 1 1 0\ng a\nf 1 2 3\ng b\nf 2 4 3\no second\ng c\nf 1 2 4\n"u8.ToArray());
        using var name = new TCollection_AsciiString("received.obj");
        using var progress = new Message_ProgressRange();
        Require.True(reader.Read(text, name, progress), "The OBJ text was not read.");
        var names = new List<string>();
        for (int i = 1; i <= receiver.Size(); i++)
        {
            using TopoDS_Shape shape = receiver.Shape(i);
            using TCollection_AsciiString called = receiver.Name(i);
            using RWObj_Material material = receiver.Material(i);
            Require.True(!shape.IsNull() && !receiver.HasMaterial(i), $"Shape {i} is empty or has a material.");
            if (receiver.IsRootShape(i)) names.Add(called.ToCString() ?? "");
        }
        Require.True(names.SequenceEqual(["first", "second"]), $"The objects are {string.Join(", ", names)}.");
        Require.Throws<ArgumentOutOfRangeException>(() => receiver.Shape(0).Dispose());
        Require.Throws<ArgumentOutOfRangeException>(() => receiver.Name(receiver.Size() + 1).Dispose());
        receiver.Clear();
        Require.True(receiver.Size() == 0, "The received shapes are still there.");
    }
}
