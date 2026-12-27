using OCCT;

// Ninth batch: solutions of the approximation code, made and improved piece by piece as OCCT's own callers do it.
internal static partial class SweepCases
{
    // One patch of a surface over [0, 1] x [0, 1] with its four corners and four border curves (AdvApp2Var_ApproxAFunc2Var::InitGrid).
    private sealed class PatchScene
    {
        public readonly AdvApp2Var_Context Conditions;
        public readonly AdvApp2Var_Framework Borders;
        public readonly Handle_AdvApp2Var_Patch Patch;
        public readonly AdvApp2VarEvaluator Function;
        public readonly AdvApp2Var_Network Net;

        public PatchScene(List<IDisposable> made, bool constrained)
        {
            var frontier = Keep(Handle_NCollection_HArray2_double.Create(1, 1, 1, 4), made);
            for (int side = 1; side <= 4; side++) frontier.SetValue(1, side, 1e-4);
            Conditions = Keep(new AdvApp2Var_Context(1, 0, 0, 9, 9, 0, 0, 0, 1, HeldReals(made, 0), HeldReals(made, 0), HeldReals(made, 1e-3), frontier, frontier, frontier), made);
            Function = WaveEvaluator(made);
            var corners = Keep(new NCollection_Sequence_opencascade__handle_AdvApp2Var_Node(), made);
            foreach ((double u, double v) in new[] { (0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0) })
                corners.Append(Keep(Handle_AdvApp2Var_Node.Create(Keep(new gp_XY(u, v), made), 0, 0), made));
            Handle_AdvApp2Var_Iso Border(GeomAbs_IsoType type, double at, int position) => Keep(Handle_AdvApp2Var_Iso.Create(type, at, 0, 1, 0, 1, position, 0, 0), made);
            NCollection_Sequence_NCollection_Sequence_opencascade__handle_AdvApp2Var_Iso Strip(GeomAbs_IsoType type, int first)
            {
                var pair = Keep(new NCollection_Sequence_opencascade__handle_AdvApp2Var_Iso(), made);
                pair.Append(Border(type, 0, first));
                pair.Append(Border(type, 1, first + 1));
                var strips = Keep(new NCollection_Sequence_NCollection_Sequence_opencascade__handle_AdvApp2Var_Iso(), made);
                strips.Append(pair);
                return strips;
            }
            Borders = Keep(new AdvApp2Var_Framework(corners, Strip(GeomAbs_IsoType.GeomAbs_IsoV, 1), Strip(GeomAbs_IsoType.GeomAbs_IsoU, 3)), made);
            Patch = Keep(Handle_AdvApp2Var_Patch.Create(0, 1, 0, 1, 0, 0), made);
            var net = Keep(new NCollection_Sequence_opencascade__handle_AdvApp2Var_Patch(), made);
            net.Append(Patch);
            var limits = Keep(new NCollection_Sequence_double(), made);
            limits.Append(0);
            limits.Append(1);
            Net = Keep(new AdvApp2Var_Network(net, limits, limits), made);
            if (!constrained) return;
            int index = 0, strip = 0;
            while (Keep(Borders.FirstNotApprox(ref index, ref strip), made) is { } border && !border.IsNull())
            {
                bool alongU = border.Type() == GeomAbs_IsoType.GeomAbs_IsoV;
                Handle_AdvApp2Var_Node from = Keep(Borders.Node(border.U0(), border.V0()), made), to = Keep(Borders.Node(border.U1(), border.V1()), made);
                border.MakeApprox(Conditions, 0, 1, 0, 1, Function, from, to);
                if (!border.IsApproximated()) border.OverwriteApprox();
                Borders.ChangeIso(index, strip, border);
            }
        }
    }

    private static partial class Direct
    {
        public static void PatchOfASurface(List<IDisposable> made)
        {
            var scene = new PatchScene(made, true);
            scene.Patch.Discretise(scene.Conditions, scene.Borders, scene.Function);
            Require.True(scene.Patch.IsDiscretised(), "The patch was sampled.");
            scene.Patch.MakeApprox(scene.Conditions, scene.Borders, 0);
            if (!scene.Patch.IsApproximated()) scene.Patch.OverwriteApprox();
            scene.Patch.AddErrors(scene.Borders);
            Keep(scene.Patch.Coefficients(1, scene.Conditions), made);
        }

        public static void ConstraintsOfAPatch(List<IDisposable> made)
        {
            var scene = new PatchScene(made, true);
            scene.Patch.Discretise(scene.Conditions, scene.Borders, scene.Function);
            scene.Patch.MakeApprox(scene.Conditions, scene.Borders, 0);
            scene.Patch.AddConstraints(scene.Conditions, scene.Borders);
        }

        public static void BorderOfAPatch(List<IDisposable> made) => new PatchScene(made, true).Borders.Dispose();

        public static void CutPatches(List<IDisposable> made)
        {
            var scene = new PatchScene(made, false);
            scene.Borders.UpdateInU(0.5);
            scene.Borders.UpdateInV(0.5);
            scene.Net.UpdateInU(0.5);
            scene.Net.UpdateInV(0.5);
            Require.True(scene.Net.NbPatch() == 4, "Two cuts make four patches.");
        }

        public static void CriterionOfAPatch(List<IDisposable> made)
        {
            var scene = new PatchScene(made, true);
            scene.Patch.Discretise(scene.Conditions, scene.Borders, scene.Function);
            scene.Patch.MakeApprox(scene.Conditions, scene.Borders, 0);
            if (!scene.Patch.IsApproximated()) scene.Patch.OverwriteApprox();
            var parameters = Keep(new NCollection_Sequence_gp_XY(), made);
            parameters.Append(Keep(new gp_XY(0.5, 0.5), made));
            var values = Keep(new NCollection_Sequence_gp_XYZ(), made);
            values.Append(Keep(new gp_XYZ(0.5, 0.5, 0), made));
            values.Append(Keep(new gp_XYZ(0, 0, 1), made));
            GeomPlate_PlateG0Criterion place = Keep(new GeomPlate_PlateG0Criterion(parameters, values, 1), made);
            place.Value(scene.Patch, scene.Conditions);
            ((AdvApp2Var_Criterion)place).Value(scene.Patch, scene.Conditions);
            GeomPlate_PlateG1Criterion slope = Keep(new GeomPlate_PlateG1Criterion(parameters, values, 1), made);
            slope.Value(scene.Patch, scene.Conditions);
        }

        // ---- Least squares over the points of an intersection line

        private static math_VectorBase_double_ Gradient(List<IDisposable> made) => Keep(new math_VectorBase_double_(1, 10, 0.0), made);

        private static BRepApprox_TheMultiLineOfApprox ShapeLine(List<IDisposable> made) => S<BRepApprox_TheMultiLineOfApprox>("BRepApprox_TheMultiLineOfApprox", made);

        private static GeomInt_TheMultiLineOfWLApprox SurfaceLine(List<IDisposable> made) => S<GeomInt_TheMultiLineOfWLApprox>("GeomInt_TheMultiLineOfWLApprox", made);

        private const AppParCurves_Constraint Free = AppParCurves_Constraint.AppParCurves_NoConstraint;

        public static void SquaresWithKnotsShapes(List<IDisposable> made)
        {
            Keep(new BRepApprox_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfApprox(ShapeLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made);
            Keep(new BRepApprox_ParLeastSquareOfMyGradientbisOfTheComputeLineOfApprox(ShapeLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made);
        }

        public static void SquaresWithKnotsSurfaces(List<IDisposable> made)
        {
            Keep(new GeomInt_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfWLApprox(SurfaceLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made);
            Keep(new GeomInt_ParLeastSquareOfMyGradientbisOfTheComputeLineOfWLApprox(SurfaceLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made);
        }

        public static void GradientOfSquaresShapes(List<IDisposable> made)
        {
            double error = 0, space = 0, plane = 0;
            Keep(new BRepApprox_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfApprox(ShapeLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
            Keep(new BRepApprox_ParLeastSquareOfMyGradientbisOfTheComputeLineOfApprox(ShapeLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
        }

        public static void GradientOfSquaresSurfaces(List<IDisposable> made)
        {
            double error = 0, space = 0, plane = 0;
            Keep(new GeomInt_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfWLApprox(SurfaceLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
            Keep(new GeomInt_ParLeastSquareOfMyGradientbisOfTheComputeLineOfWLApprox(SurfaceLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
        }

        public static void GradientOfSplineSquaresShapes(List<IDisposable> made)
        {
            double error = 0, space = 0, plane = 0;
            Keep(new BRepApprox_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfApprox(ShapeLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
        }

        public static void GradientOfSplineSquaresSurfaces(List<IDisposable> made)
        {
            double error = 0, space = 0, plane = 0;
            Keep(new GeomInt_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfWLApprox(SurfaceLine(made), ApproxKnots(made), ApproxMults(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).ErrorGradient(Gradient(made), ref error, ref space, ref plane);
        }

        public static void ImprovedSplineShapes(List<IDisposable> made)
        {
            Keep(new BRepApprox_MyBSplGradientOfTheComputeLineOfApprox(ShapeLine(made), 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6, 5), made);
            Keep(new BRepApprox_MyBSplGradientOfTheComputeLineOfApprox(ShapeLine(made), 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6, 5, 1, 1), made);
        }

        public static void ImprovedSplineSurfaces(List<IDisposable> made)
        {
            Keep(new GeomInt_MyBSplGradientOfTheComputeLineOfWLApprox(SurfaceLine(made), 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6, 5), made);
            Keep(new GeomInt_MyBSplGradientOfTheComputeLineOfWLApprox(SurfaceLine(made), 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6, 5, 1, 1), made);
        }

        public static void BezierCurvesOfSplineSquares(List<IDisposable> made) // Without knots the spline is a Bezier curve.
        {
            Keep(Keep(new BRepApprox_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfApprox(ShapeLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).BezierValue(), made);
            Keep(Keep(new GeomInt_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfWLApprox(SurfaceLine(made), 1, 10, Free, Free, ApproxParameters(made), 4), made).BezierValue(), made);
        }

        // Smoothing needs sections without derivatives: the constant weights of the others have the derivative zero, and OCCT divides by it.
        public static void SmoothedSweep(List<IDisposable> made) // Only sections between two guides have no derivatives of constant weights, which the smoothing cannot use.
        {
            Handle_Adaptor3d_Curve Upright(double x, double y) => Adapted(Segment(P(x, y, 0, made), P(x, y, 50, made), made), made);
            var sections = Keep(new GeomFill_SweepSectionGenerator(Upright(0, 0), Upright(2, 0), Upright(0, 2), 2), made);
            sections.Perform(false);
            var sweep = Keep(new GeomFill_AppSweep(4, 8, 1e-3, 1e-3, 4), made);
            sweep.PerformSmoothing(Keep(Handle_GeomFill_Line.Create(sections.NbSections()), made), sections);
            Require.True(sweep.IsDone(), "The surface is made.");
        }

        public static void SmoothedBlend(List<IDisposable> made)
        {
            var line = Keep(Handle_BRepBlend_Line.Create(), made);
            for (int w = 0; w <= 10; w += 2) line.Append(Keep(new Blend_Point(P(5, w, 0, made), P(0, w, 5, made), w, 5, w, w, 5), made));
            var blend = Keep(new BRepBlend_AppSurf(3, 8, 1e-3, 1e-5, 4), made);
            blend.PerformSmoothing(line, (BlendFunc_Ruled)Blend("BlendFunc_Ruled", made));
        }

        public static void KnotsOfPoints(List<IDisposable> made)
        {
            var points = Keep(new NCollection_Array1_gp_Pnt(1, 60), made);
            var flat = Keep(new NCollection_Array1_gp_Pnt2d(1, 60), made);
            var parameters = Keep(new math_VectorBase_double_(1, 60), made);
            for (int i = 1; i <= 60; i++)
            {
                double t = (i - 1) / 59.0;
                points.SetValue(i, P(Math.Cos(6 * t), Math.Sin(6 * t), t, made));
                flat.SetValue(i, Q(t, t * t, made));
                parameters.SetValueMutable(i, t);
            }
            var knots = Keep(new NCollection_DynamicArray_int_(), made);
            ApproxInt_KnotTools.BuildKnots(points, flat, flat, parameters, true, true, true, 5, knots);
            Require.True(knots.Length() >= 2, "The knots hold the first and the last point.");
        }

        // ---- Bisectors

        private static Handle_Bisector_Curve CornerCurve(bool second, List<IDisposable> made)
        {
            // The corner's bisector is a trimmed curve over the analytic one.
            Handle_Geom2d_TrimmedCurve trimmed = Keep(CornerBisector(second, made), made).Value();
            Keep(trimmed, made);
            Handle_Geom2d_Curve basis = Keep(trimmed.BasisCurve(), made);
            Handle_Bisector_Curve curve = Keep(Handle_Bisector_Curve.DownCast(basis), made);
            Require.True(!curve.IsNull(), "The bisector of a corner is a Bisector_Curve.");
            return curve;
        }

        public static void DistanceOfTwoBisectors(List<IDisposable> made)
        {
            var function = Keep(new Bisector_FunctionInter(), made);
            function.Perform(FlatSegment(0, 0, made), CornerCurve(false, made), CornerCurve(true, made));
            double value = 0, slope = 0;
            function.Value(1, ref value);
            function.Derivative(1, ref slope);
            function.Values(1, ref value, ref slope);
        }

        public static void MeetingOfTwoBisectors(List<IDisposable> made)
        {
            Bisector_Bisec first = Keep(CornerBisector(false, made), made), second = Keep(CornerBisector(true, made), made);
            IntRes2d_Domain Domain(Bisector_Bisec bisector)
            {
                Handle_Geom2d_TrimmedCurve curve = Keep(bisector.Value(), made);
                double from = curve.FirstParameter(), to = Math.Min(curve.LastParameter(), 100);
                return Keep(new IntRes2d_Domain(Keep(curve.Value(from), made), from, 1e-6, Keep(curve.Value(to), made), to, 1e-6), made);
            }
            var meeting = Keep(new Bisector_Inter(), made);
            meeting.Perform(first, Domain(first), second, Domain(second), 1e-6, 1e-6, true);
            Keep(new Bisector_Inter(first, Domain(first), second, Domain(second), 1e-6, 1e-6, true), made);
        }

        public static void ReversedCornerBisector(List<IDisposable> made)
        {
            Handle_Bisector_Curve curve = CornerCurve(false, made);
            Keep(curve.Reversed(), made);
            curve.Reverse();
        }
    }
}
