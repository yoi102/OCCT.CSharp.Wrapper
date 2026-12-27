using System.Reflection;
using System.Text;
using OCCT;

// Step 13, seventh batch: numerical algorithms and plain geometry whose members need numbers that fit together: arrays of matching sizes,
// distinct bounds, points near the surface that is fitted, a function that has a root.
internal static partial class SweepCases
{
    private static readonly HashSet<string> NumericTypes = new(StringComparer.Ordinal)
    {
        "AdvApp2Var_ApproxAFunc2Var", "AdvApprox_ApproxAFunction", "AdvApprox_PrefAndRec", "AppDef_BSpGradient_BFGSOfMyBSplGradientOfBSplineCompute",
        "AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute", "AppDef_Compute", "AppDef_Gradient_BFGSOfMyGradientOfCompute",
        "AppDef_Gradient_BFGSOfMyGradientbisOfBSplineCompute", "AppDef_Gradient_BFGSOfTheGradient", "AppDef_MultiPointConstraint", "AppDef_MyBSplGradientOfBSplineCompute",
        "AppDef_ParLeastSquareOfMyGradientOfCompute", "AppDef_ParLeastSquareOfMyGradientbisOfBSplineCompute", "AppDef_ParLeastSquareOfTheGradient", "AppDef_TheLeastSquares",
        "Approx_MCurvesToBSpCurve", "BSplSLib", "Bisector_FunctionInter", "Bisector_Inter", "Bnd_Tools", "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt2d_gp_Vec2d_",
        "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt_gp_Vec_", "Convert_CompPolynomialToPoles", "Convert_GridPolynomialToPoles", "Expr_RUIterator", "Expr_UnknownIterator",
        "FEmTool_Assembly", "GC_MakeArcOfHyperbola", "GProp_CelGProps", "GProp_PEquation", "GProp_SelGProps", "GProp_VelGProps", "GccAna_Circ2dBisec", "GccAna_Lin2dTanPer",
        "Geom2dAPI_InterCurveCurve", "Geom2dAPI_PointsToBSpline", "Geom2dConvert", "Geom2dGcc_FunctionTanCuCuOnCu", "GeomAPI_IntCS", "GeomConvert",
        "GeomConvert_BSplineSurfaceToBezierSurface", "GeomConvert_FuncConeLSDist", "GeomConvert_FuncCylinderLSDist", "GeomConvert_FuncSphereLSDist", "GeomLib_IsPlanarSurface",
        "GeomPlate_BuildAveragePlane", "GeomPlate_MakeApprox", "Handle_Adaptor3d_CurveOnSurface", "Handle_Adaptor3d_HVertex", "Handle_Approx_CurvlinFunc", "Handle_BSplCLib_Cache",
        "Handle_Bisector_BisecCC", "Handle_Bisector_BisecPC", "Handle_Bisector_Curve", "Handle_ExprIntrp_GenRel", "Handle_Expr_GeneralRelation", "Handle_Expr_NamedExpression",
        "Handle_Expr_NamedUnknown", "Handle_Expr_SystemRelation", "Handle_FEmTool_Curve", "Handle_FEmTool_ElementaryCriterion", "Handle_FEmTool_LinearFlexion", "Handle_FEmTool_LinearJerk",
        "Handle_FEmTool_LinearTension", "Handle_FEmTool_ProfileMatrix", "Handle_FEmTool_SparseMatrix", "Handle_FSD_BinaryFile", "Handle_Geom2d_BSplineCurve",
        "Handle_Geom2d_BezierCurve", "Handle_Geom2d_OffsetCurve", "Handle_GeomAdaptor_SurfaceOfLinearExtrusion", "Handle_GeomAdaptor_SurfaceOfRevolution", "Handle_Geom_BSplineCurve",
        "Handle_Geom_BSplineSurface", "Handle_Geom_BezierCurve", "Handle_Geom_BezierSurface", "Handle_Geom_OffsetCurve", "Handle_Geom_OffsetSurface",
        "Handle_Geom_RectangularTrimmedSurface", "Handle_Geom_SurfaceOfLinearExtrusion", "Handle_Geom_SurfaceOfRevolution", "Handle_Geom_ToroidalSurface", "Handle_MAT2d_Circuit",
        "Handle_MAT_Arc", "Handle_MAT_Bisector", "Handle_MAT_Node", "Handle_MAT_Zone", "Handle_Storage_TypeData", "Handle_TCollection_HAsciiString", "Handle_Units_UnitsSystem",
        "Intf_Interference", "Law", "MAT2d_CutCurve", "MAT2d_Tool2d", "Message_ProgressSentry", "OSD_Disk", "OSD_File", "Plate_Plate", "Quantity_Date", "Standard", "Standard_Dump",
        "Standard_GUID", "TCollection_AsciiString", "math_FunctionAllRoots", "math_FunctionRoots", "math_NewtonFunctionRoot", "math_Powell", "math_TrigonometricFunctionRoots",
        "BRepMAT2d_LinkTopoBilo",
    };

    private static Handle_NCollection_HArray1_double HeldReals(List<IDisposable> made, params double[] values) =>
        Keep(Handle_NCollection_HArray1_double.Create(Reals(made, values)), made);

    private static Handle_NCollection_HArray2_double HeldGrid(int rows, int columns, double value, List<IDisposable> made)
    {
        var grid = Keep(Handle_NCollection_HArray2_double.Create(1, rows, 1, columns), made);
        for (int i = 1; i <= rows; i++)
            for (int j = 1; j <= columns; j++) grid.SetValue(i, j, value);
        return grid;
    }

    private static NCollection_Array2_int Counts(int columns, int value, List<IDisposable> made) // One row.
    {
        var counts = Keep(new NCollection_Array2_int(1, 1, 1, columns), made);
        for (int j = 1; j <= columns; j++) counts.SetValue(1, j, value);
        return counts;
    }

    private static TCollection_AsciiString Ascii(string text, List<IDisposable> made) => Keep(new TCollection_AsciiString(text), made);

    // Six points around (0, 0, z), at distance 5 from the z axis and from the origin when the sphere is fitted.
    private static Handle_NCollection_HArray1_gp_XYZ RoundPoints(bool sphere, List<IDisposable> made)
    {
        var points = Keep(Handle_NCollection_HArray1_gp_XYZ.Create(1, 6), made);
        for (int i = 1; i <= 6; i++)
        {
            double angle = i, z = i - 3, radius = sphere ? Math.Sqrt(25 - z * z) : 5;
            points.SetValue(i, Keep(new gp_XYZ(radius * Math.Cos(angle), radius * Math.Sin(angle), z), made));
        }
        return points;
    }

    // x + y = 1, and the system of that and x * y = 2.
    private static Handle_Expr_GeneralRelation SumRelation(List<IDisposable> made)
    {
        Handle_Expr_NamedUnknown x = Keep(Handle_Expr_NamedUnknown.Create(Ascii("x", made)), made), y = Keep(Handle_Expr_NamedUnknown.Create(Ascii("y", made)), made);
        var sum = Keep(Handle_Expr_Sum.Create(Keep(x.AsExpr_GeneralExpression(), made), Keep(y.AsExpr_GeneralExpression(), made)), made);
        return Keep(Keep(Handle_Expr_Equal.Create(Keep(sum.AsExpr_GeneralExpression(), made), ExprNumber(1, made)), made).AsExpr_GeneralRelation(), made);
    }

    private static Handle_Expr_SystemRelation RelationSystem(List<IDisposable> made) => Shared("relation system", () =>
    {
        Handle_Expr_GeneralRelation first = SumRelation(made);
        var system = Handle_Expr_SystemRelation.Create(first);
        system.Add(SumRelation(made));
        return system;
    }, made);

    // The square's bisectors: an arc of the graph that has a node at both ends.
    private static Handle_MAT_Graph SquareGraph(List<IDisposable> made) => Shared("square graph", () => FaceLocus(made).Graph(), made);

    private static Handle_MAT_Arc SquareArc(List<IDisposable> made) => Shared("square arc", () => SquareGraph(made).Arc(1), made);

    private static NCollection_Array1_gp_Pnt2d SplinePoles2d(double x, List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt2d(1, 2), made);
        poles.SetValue(1, Keep(new gp_Pnt2d(x, 0), made));
        poles.SetValue(2, Keep(new gp_Pnt2d(x + 10, 0), made));
        return poles;
    }

    private static NCollection_Array1_gp_Pnt SplinePoles(double x, List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt(1, 2), made);
        poles.SetValue(1, P(x, 0, 0, made));
        poles.SetValue(2, P(x + 10, 0, 0, made));
        return poles;
    }

    private static AdvApp2VarEvaluator WaveEvaluator(List<IDisposable> made) => Keep(new AdvApp2VarEvaluator((u, v, favorIso, constant, parameters, du, dv, result) =>
    {
        for (int i = 0; i < parameters.Length; i++)
        {
            (double a, double b) = favorIso == 1 ? (constant, parameters[i]) : (parameters[i], constant);
            result[3 * i] = (du, dv) switch { (0, 0) => a, (1, 0) => 1, _ => 0 };
            result[3 * i + 1] = (du, dv) switch { (0, 0) => b, (0, 1) => 1, _ => 0 };
            result[3 * i + 2] = Math.Sin(a + du * Math.PI / 2) * Math.Cos(b + dv * Math.PI / 2);
        }
        return 0;
    }), made);

    private static FEmTool_Assembly Assembled(bool solved, List<IDisposable> made)
    {
        var dependence = Counts(1, 1, made);
        var table = Keep(Handle_NCollection_HArray2_opencascade__handle_NCollection_HArray1_int.Create(1, 1, 1, 1), made);
        var numbers = Keep(Handle_NCollection_HArray1_int.Create(Integers(made, 1, 2)), made);
        table.SetValue(1, 1, numbers);
        var assembly = new FEmTool_Assembly(dependence, table);
        var stiffness = Keep(new math_Matrix(1, 2, 1, 2, 0.0), made);
        stiffness.SetValueMutable(1, 1, 2);
        stiffness.SetValueMutable(2, 2, 4);
        assembly.AddMatrix(1, 1, 1, stiffness);
        assembly.AddVector(1, 1, Vector(made, 2, 8));
        if (solved) assembly.Solve();
        return assembly;
    }

    private static IDisposable? LinearCriterion(string name, string call, List<IDisposable> made)
    {
        const GeomAbs_Shape order = GeomAbs_Shape.GeomAbs_C1;
        Handle_FEmTool_ElementaryCriterion Based<T>(T criterion, Func<T, Handle_FEmTool_ElementaryCriterion> upcast) where T : IDisposable => SceneUpcast(Keep(criterion, made), upcast(criterion));
        IDisposable made1 = name switch
        {
            "Handle_FEmTool_LinearFlexion" => Handle_FEmTool_LinearFlexion.Create(5, order),
            "Handle_FEmTool_LinearJerk" => Handle_FEmTool_LinearJerk.Create(5, GeomAbs_Shape.GeomAbs_C2),
            _ => Handle_FEmTool_LinearTension.Create(5, order),
        };
        Handle_NCollection_HArray2_double coefficients = HeldGridFromZero(5, 3, made);
        switch (made1)
        {
            case Handle_FEmTool_LinearFlexion flexion: flexion.Set(coefficients); flexion.Set(0, 1); break;
            case Handle_FEmTool_LinearJerk jerk: jerk.Set(coefficients); jerk.Set(0, 1); break;
            case Handle_FEmTool_LinearTension tension:
                tension.Set(coefficients);
                tension.Set(0, 1);
                if (name == "Handle_FEmTool_ElementaryCriterion") return Based(tension, t => t.AsFEmTool_ElementaryCriterion());
                break;
        }
        return made1;
    }

    // Coefficients by degree (from 0) and dimension (from 1).
    private static Handle_NCollection_HArray2_double HeldGridFromZero(int degree, int dimension, List<IDisposable> made)
    {
        var grid = Keep(Handle_NCollection_HArray2_double.Create(0, degree, 1, dimension), made);
        for (int i = 0; i <= degree; i++)
            for (int j = 1; j <= dimension; j++) grid.SetValue(i, j, i + j);
        return grid;
    }

    private static IDisposable? NumericReceiver(Type type, string name, string call, List<IDisposable> made)
    {
        const AppParCurves_Constraint free = AppParCurves_Constraint.AppParCurves_NoConstraint;
        if (name.Contains("Gradient_BFGSOf", StringComparison.Ordinal)) // From the parameters of the ten points, on the function that the class is made for.
        {
            var function = (math_MultipleVarFunctionWithGradient)Scene(name.Replace("Gradient_BFGSOf", "ParFunctionOf", StringComparison.Ordinal), made);
            return (IDisposable)Activator.CreateInstance(type, function, ApproxParameters(made), 1e-3, 1e-6, 1e-6, 20)!;
        }
        switch (name)
        {
            case "AdvApp2Var_ApproxAFunc2Var":
                Handle_NCollection_HArray1_double none = HeldReals(made, 0), tolerance = HeldReals(made, 1e-4);
                Handle_NCollection_HArray2_double noFrontier = HeldGrid(1, 4, 0, made), frontier = HeldGrid(1, 4, 1e-5, made);
                return new AdvApp2Var_ApproxAFunc2Var(0, 0, 1, none, none, tolerance, noFrontier, noFrontier, frontier, 0, 1, 0, 1, GeomAbs_IsoType.GeomAbs_IsoU,
                    GeomAbs_Shape.GeomAbs_C1, GeomAbs_Shape.GeomAbs_C1, 0, 8, 8, 16, WaveEvaluator(made), Keep(new AdvApprox_DichoCutting(), made), Keep(new AdvApprox_DichoCutting(), made));
            case "AdvApprox_ApproxAFunction":
                var helix = Keep(new AdvApproxEvaluator((range, t, derivative, result) =>
                {
                    (result[0], result[1], result[2]) = (Math.Cos(t + derivative * Math.PI / 2), Math.Sin(t + derivative * Math.PI / 2), derivative switch { 0 => t, 1 => 1, _ => 0 });
                    return 0;
                }), made);
                var missing = Keep(new Handle_NCollection_HArray1_double(), made);
                return new AdvApprox_ApproxAFunction(0, 0, 1, missing, missing, HeldReals(made, 1e-6), 0, 1, GeomAbs_Shape.GeomAbs_C1, 8, 16, helix);
            case "AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute" when call == "BezierValue": // Without knots: the curve is one Bezier curve.
                return new AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute(S<AppDef_MultiLine>("AppDef_MultiLine", made), 1, 10, free, free, ApproxParameters(made), 4);
            case "AppDef_MultiPointConstraint":
                gp_Vec along = Keep(new gp_Vec(1, 0, 0), made);
                gp_Vec2d across = Keep(new gp_Vec2d(1, 0), made);
                NCollection_Array1_gp_Vec Vectors() { var vectors = Keep(new NCollection_Array1_gp_Vec(1, 2), made); vectors.SetValue(1, along); vectors.SetValue(2, along); return vectors; }
                NCollection_Array1_gp_Vec2d FlatVectors() { var vectors = Keep(new NCollection_Array1_gp_Vec2d(1, 2), made); vectors.SetValue(1, across); vectors.SetValue(2, across); return vectors; }
                return new AppDef_MultiPointConstraint(SplinePoles(0, made), SplinePoles2d(0, made), Vectors(), FlatVectors(), Vectors(), FlatVectors());
            case "Approx_MCurvesToBSpCurve":
                var joined = new Approx_MCurvesToBSpCurve();
                joined.Append(Keep(S<AppDef_TheLeastSquares>("AppDef_TheLeastSquares", made).BezierValue(), made));
                if (call is "Value" or "ChangeValue") joined.Perform();
                return joined;
            case "Bisector_FunctionInter": // Two bisectors of the same curve with two others, and that curve.
                Handle_Bisector_Curve Beside(double y)
                {
                    var bisector = Keep(Handle_Bisector_BisecCC.Create(), made);
                    bisector.Perform(FlatSegment(0, 0, made), FlatSegment(y, y, made), 1, 1, Keep(new gp_Pnt2d(0, y / 2), made), 500);
                    return Keep(SceneUpcast(bisector, bisector.AsBisector_Curve()), made);
                }
                return new Bisector_FunctionInter(FlatSegment(0, 0, made), Beside(4), Beside(-4));
            case "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt2d_gp_Vec2d_":
                var flatJoin = new Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt2d_gp_Vec2d_();
                flatJoin.AddCurve(SplinePoles2d(0, made));
                flatJoin.AddCurve(SplinePoles2d(10, made));
                flatJoin.Perform();
                return flatJoin;
            case "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt_gp_Vec_":
                var join = new Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt_gp_Vec_();
                join.AddCurve(SplinePoles(0, made));
                join.AddCurve(SplinePoles(10, made));
                join.Perform();
                return join;
            case "Expr_RUIterator": return new Expr_RUIterator(SumRelation(made));
            case "Expr_UnknownIterator": return new Expr_UnknownIterator(Keep(Keep(Handle_Expr_NamedUnknown.Create(Ascii("x", made)), made).AsExpr_GeneralExpression(), made));
            case "FEmTool_Assembly": return Assembled(call == "Solution", made);
            case "GC_MakeArcOfHyperbola": return new GC_MakeArcOfHyperbola(Keep(new gp_Hypr(Keep(new gp_Ax2(), made), 5, 3), made), 0.1, 1, true);
            case "GProp_PEquation":
                var points = Keep(new NCollection_Array1_gp_Pnt(1, 4), made);
                for (int i = 1; i <= 4; i++) points.SetValue(i, call == "Point" ? P(1, 1, 1, made) : P(i % 2 * 10, i / 2 * 5, i / 4 * 8, made));
                return new GProp_PEquation(points, 1e-3);
            case "GccAna_Circ2dBisec": return new GccAna_Circ2dBisec(Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 5), made), Keep(new gp_Circ2d(Keep(new gp_Ax2d(Keep(new gp_Pnt2d(20, 0), made), Keep(new gp_Dir2d(1, 0), made)), made), 3), made));
            case "Geom2dAPI_InterCurveCurve": return new Geom2dAPI_InterCurveCurve(FlatSegment(0, 0, made), FlatSegment(-5, 5, made), 1e-6);
            case "Geom2dAPI_PointsToBSpline": return new Geom2dAPI_PointsToBSpline();
            case "Geom2dGcc_FunctionTanCuCuOnCu":
                return new Geom2dGcc_FunctionTanCuCuOnCu(FlatAdaptor(10, 10, made), FlatAdaptor(-10, -10, made), FlatAdaptor(0, 0, made), 10);
            case "GeomAPI_IntCS": // A line that crosses the plane, or lies in it.
                using (var plane = Handle_Geom_Plane.Create(P(0, 0, 0, made), Up(made)))
                    return new GeomAPI_IntCS(call == "Segment" ? Segment(P(0, 0, 0, made), P(10, 0, 0, made), made) : Segment(P(0, 0, -5, made), P(0, 0, 5, made), made), Keep(plane.AsGeom_Surface(), made));
            case "GeomConvert_FuncConeLSDist": return new GeomConvert_FuncConeLSDist(RoundPoints(false, made), Up(made));
            case "GeomConvert_FuncCylinderLSDist": return new GeomConvert_FuncCylinderLSDist(RoundPoints(false, made), Up(made));
            case "GeomConvert_FuncSphereLSDist": return new GeomConvert_FuncSphereLSDist(RoundPoints(true, made));
            case "GeomLib_IsPlanarSurface":
                using (var plane = Handle_Geom_Plane.Create(P(0, 0, 0, made), Up(made))) return new GeomLib_IsPlanarSurface(Keep(plane.AsGeom_Surface(), made), 1e-6);
            case "GeomPlate_BuildAveragePlane": // Points on one line have no average plane.
                return new GeomPlate_BuildAveragePlane(LinePoints(made), 4, 1e-3, 1, 1);
            case "GeomPlate_MakeApprox":
                return new GeomPlate_MakeApprox((Handle_GeomPlate_Surface)Keep((IDisposable)SolvedPlate(made), made), 1e-2, 9, 8, 0.1, 0, GeomAbs_Shape.GeomAbs_C1, 1.1);
            case "Handle_Adaptor3d_CurveOnSurface":
                return Handle_Adaptor3d_CurveOnSurface.Create(FlatAdaptorBase(made), BlendPlane(false, made));
            case "Handle_Adaptor3d_HVertex": return Handle_Adaptor3d_HVertex.Create(Keep(new gp_Pnt2d(3, 0), made), TopAbs_Orientation.TopAbs_FORWARD, 1e-6);
            case "Handle_Approx_CurvlinFunc":
                Handle_Approx_CurvlinFunc law = call switch
                {
                    "EvalCase1" => Handle_Approx_CurvlinFunc.Create(Adapted(CircleAt(0, 5, made), made), 1e-5),
                    "EvalCase2" => Handle_Approx_CurvlinFunc.Create(FlatAdaptorBase(made), BlendPlane(false, made), 1e-5),
                    _ => Handle_Approx_CurvlinFunc.Create(FlatAdaptorBase(made), FlatAdaptorBase(made), BlendPlane(false, made), BlendPlane(false, made), 1e-5),
                };
                if (call != "Length") law.Length();
                return law;
            case "Handle_Bisector_BisecCC" or "Handle_Bisector_BisecPC" or "Handle_Bisector_Curve": return PlainBisector(name, made);
            case "Handle_ExprIntrp_GenRel":
                var parsed = Handle_ExprIntrp_GenRel.Create();
                parsed.Process(Ascii("x+1=2", made));
                return parsed;
            case "Handle_Expr_GeneralRelation": return RelationSystem(made).AsExpr_GeneralRelation();
            case "Handle_Expr_SystemRelation": return RelationSystem(made);
            case "Handle_Expr_NamedUnknown":
                var unknown = Handle_Expr_NamedUnknown.Create(Ascii("x", made));
                if (call != "Assign") unknown.Assign(ExprNumber(2, made));
                return unknown;
            case "Handle_Expr_NamedExpression":
                var named = Keep(Handle_Expr_NamedUnknown.Create(Ascii("x", made)), made);
                named.Assign(ExprNumber(2, made));
                return SceneUpcast(named, named.AsExpr_NamedExpression());
            case "Handle_FEmTool_ElementaryCriterion" or "Handle_FEmTool_LinearFlexion" or "Handle_FEmTool_LinearJerk" or "Handle_FEmTool_LinearTension": return LinearCriterion(name, call, made);
            case "Handle_FEmTool_ProfileMatrix" or "Handle_FEmTool_SparseMatrix":
                var matrix = Handle_FEmTool_ProfileMatrix.Create(Integers(made, 1, 1));
                matrix.Init(0);
                matrix.SetChangeValue(1, 1, 2);
                matrix.SetChangeValue(2, 2, 4);
                if (call is "Solve" or "DecompositionSolve") matrix.Decompose();
                return name == "Handle_FEmTool_ProfileMatrix" ? matrix : SceneUpcast(Keep(matrix, made), matrix.AsFEmTool_SparseMatrix());
            case "Handle_GeomAdaptor_SurfaceOfLinearExtrusion": // Of a circle, or of an offset or a spline curve when the member reads one.
                return Handle_GeomAdaptor_SurfaceOfLinearExtrusion.Create(Adapted(Splined(CircleAt(0, 5, made), made), made), Up(made));
            case "Handle_GeomAdaptor_SurfaceOfRevolution":
                return Handle_GeomAdaptor_SurfaceOfRevolution.Create(Adapted(Splined(Segment(P(5, 0, 0, made), P(5, 0, 10, made), made), made), made), Keep(new gp_Ax1(P(0, 0, 0, made), Up(made)), made));
            case "Handle_Geom_ToroidalSurface": return Handle_Geom_ToroidalSurface.Create(Keep(new gp_Ax3(), made), 10, 3);
            case "Handle_MAT2d_Circuit": return Circuit(true, made);
            case "Handle_MAT_Arc": return SquareArc(made);
            case "Handle_MAT_Node": return SquareArc(made).FirstNode();
            case "Handle_MAT_Zone":
                var zone = Handle_MAT_Zone.Create();
                for (int i = 1; i <= SquareGraph(made).NumberOfBasicElts() && zone.NumberOfArcs() == 0; i++) zone.Perform(Keep(SquareGraph(made).BasicElt(i), made));
                return zone;
            case "Handle_MAT_Bisector":
                var two = Handle_MAT_Bisector.Create();
                two.AddBisector(Keep(Handle_MAT_Bisector.Create(), made));
                two.AddBisector(Keep(Handle_MAT_Bisector.Create(), made));
                return two;
            case "Handle_Storage_TypeData":
                var types = Handle_Storage_TypeData.Create();
                types.AddType(Ascii("PGeom_Line", made), 1);
                return types;
            case "Handle_TCollection_HAsciiString": return Handle_TCollection_HAsciiString.Create("12");
            case "TCollection_AsciiString": return new TCollection_AsciiString("12");
            case "Handle_Units_UnitsSystem":
                var system = Handle_Units_UnitsSystem.Create();
                system.Specify("LENGTH", "mm");
                system.Specify("LENGTH", "cm");
                return system;
            case "Intf_Interference": return Crossed(call, made);
            case "MAT2d_CutCurve":
                var wavy = Keep(new NCollection_Array1_gp_Pnt2d(1, 4), made);
                for (int i = 1; i <= 4; i++) wavy.SetValue(i, Keep(new gp_Pnt2d(i * 10, i % 2 * 20), made));
                return new MAT2d_CutCurve(Keep(Keep(Handle_Geom2d_BezierCurve.Create(wavy), made).AsGeom2d_Curve(), made));
            case "MAT2d_Tool2d":
                Bisectors(made);
                return BisectorTool(made);
            case "OSD_File" when call is "Read" or "Write":
                string path = Path.Combine(Environment.CurrentDirectory, $"osd-{call}.bin");
                File.WriteAllBytes(path, new byte[64]);
                var file = new OSD_File(Keep(new OSD_Path(Ascii(path, made)), made));
                file.Open(OSD_OpenMode.OSD_ReadWrite, Keep(new OSD_Protection(), made));
                return file;
            case "Plate_Plate":
                var plate = new Plate_Plate();
                if (call == "UVBox")
                {
                    plate.Load(Keep(new Plate_PinpointConstraint(Keep(new gp_XY(0, 0), made), Keep(new gp_XYZ(0, 0, 1), made)), made));
                    plate.Load(Keep(new Plate_PinpointConstraint(Keep(new gp_XY(1, 1), made), Keep(new gp_XYZ(0, 0, 2), made)), made));
                }
                return plate;
            case "Quantity_Date": return new Quantity_Date();
            case "math_NewtonFunctionRoot":
                var newton = new math_NewtonFunctionRoot(0, 10, 1e-9, 1e-9, 50);
                if (call != "Perform") newton.Perform(Parabola(made), 5);
                return newton;
            case "math_TrigonometricFunctionRoots": return new math_TrigonometricFunctionRoots(0, 0, 0, 2, -1, 0, 2 * Math.PI);
            case "BRepMAT2d_LinkTopoBilo":
                var link = new BRepMAT2d_LinkTopoBilo(FaceExplorer(made), FaceLocus(made));
                link.Init(LoopEdgeOf(FaceExplorer(made), made));
                return link;
            case "Handle_FSD_BinaryFile":
                string data = Path.Combine(Environment.CurrentDirectory, "roots.bin");
                var driver = Handle_FSD_BinaryFile.Create();
                driver.Open(Ascii(data, made), Storage_OpenMode.Storage_VSWrite);
                driver.BeginWriteRootSection();
                driver.SetRootSectionSize(1);
                driver.WriteRoot(Ascii("root", made), 1, Ascii("PGeom_Line", made));
                driver.EndWriteRootSection();
                driver.Close();
                driver.Open(Ascii(data, made), Storage_OpenMode.Storage_VSRead);
                driver.BeginReadRootSection();
                driver.RootSectionSize();
                return driver;
        }
        return name switch // Geometry whose period or evaluation the member asks for.
        {
            "Handle_Geom2d_BSplineCurve" or "Handle_Geom2d_BezierCurve" or "Handle_Geom2d_OffsetCurve" or "Handle_Geom_BSplineCurve" or "Handle_Geom_BSplineSurface" or "Handle_Geom_BezierCurve"
                or "Handle_Geom_BezierSurface" or "Handle_Geom_OffsetCurve" or "Handle_Geom_OffsetSurface" or "Handle_Geom_SurfaceOfLinearExtrusion" or "Handle_Geom_SurfaceOfRevolution"
                => null,
            _ => null,
        };
    }

    private static TopoDS_Shape LoopEdgeOf(BRepMAT2d_Explorer explorer, List<IDisposable> made)
    {
        TopoDS_Shape face = Keep(explorer.Shape(), made);
        return Part(face, TopAbs_ShapeEnum.TopAbs_EDGE, 1, made);
    }

    private static MathFunctionWithDerivativeEvaluator Parabola(List<IDisposable> made) => // x * x - 4, with the root 2.
        Keep(new MathFunctionWithDerivativeEvaluator((double x, out double value, out double derivative) => { (value, derivative) = (x * x - 4, 2 * x); return true; }), made);

    private static Handle_Geom2d_Curve FlatSegment(double y1, double y2, List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt2d(1, 2), made);
        poles.SetValue(1, Keep(new gp_Pnt2d(-10, y1), made));
        poles.SetValue(2, Keep(new gp_Pnt2d(10, y2), made));
        var curve = Keep(Handle_Geom2d_BezierCurve.Create(poles), made);
        return Keep(SceneUpcast(curve, curve.AsGeom2d_Curve()), made);
    }

    private static Handle_Geom2dAdaptor_Curve FlatAdaptor(double y1, double y2, List<IDisposable> made) => Keep(Handle_Geom2dAdaptor_Curve.Create(FlatSegment(y1, y2, made)), made);

    private static Handle_Adaptor2d_Curve2d FlatAdaptorBase(List<IDisposable> made)
    {
        var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made);
        var adaptor = Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
        return Keep(SceneUpcast(adaptor, adaptor.AsAdaptor2d_Curve2d()), made);
    }

    private static Handle_NCollection_HArray1_gp_Pnt LinePoints(List<IDisposable> made)
    {
        var points = Keep(Handle_NCollection_HArray1_gp_Pnt.Create(1, 4), made);
        for (int i = 1; i <= 4; i++) points.SetValue(i, P(i, 2 * i, 3 * i, made));
        return points;
    }

    private static object SolvedPlate(List<IDisposable> made) => Keep((GeomPlate_BuildPlateSurface)PreparedOther("GeomPlate_BuildPlateSurface", "Surface", made)!, made).Surface();

    private static IDisposable PlainBisector(string name, List<IDisposable> made)
    {
        if (name == "Handle_Bisector_BisecPC")
        {
            var point = Handle_Bisector_BisecPC.Create();
            point.Perform(FlatSegment(0, 0, made), Keep(new gp_Pnt2d(0, 4), made), 1, 500);
            return point;
        }
        var bisector = Handle_Bisector_BisecCC.Create();
        bisector.Perform(FlatSegment(0, 0, made), FlatSegment(4, 4, made), 1, 1, Keep(new gp_Pnt2d(0, 2), made), 500);
        return name == "Handle_Bisector_BisecCC" ? bisector : SceneUpcast(Keep(bisector, made), bisector.AsBisector_Curve());
    }

    private static IDisposable? Crossed(string call, List<IDisposable> made) => null;

    private static object? NumericArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string name = parameter.Name ?? "", call = member.IsConstructor ? ".ctor" : member.Name;
        Type t = parameter.ParameterType;
        ParameterInfo[] all = member.GetParameters();
        if (owner.Contains("Gradient_BFGSOf", StringComparison.Ordinal))
            return name switch
            {
                "F" => Scene(owner.Replace("Gradient_BFGSOf", "ParFunctionOf", StringComparison.Ordinal), made), "StartingPoint" => ApproxParameters(made),
                "Tolerance3d" => 1e-3, "Tolerance2d" or "Eps" => 1e-6, "NbIterations" => 20, _ => null,
            };
        if (owner.StartsWith("AppDef_", StringComparison.Ordinal))
            return (t.Name, name) switch
            {
                ("NCollection_Array1_double", "Knots") => ApproxKnots(made), ("NCollection_Array1_int", "Mults") => ApproxMults(made), (_, "FirstPoint") => 1, (_, "LastPoint") => 10,
                ("AppParCurves_Constraint", _) => AppParCurves_Constraint.AppParCurves_NoConstraint, (_, "Parameters") => ApproxParameters(made), (_, "NbPol") => 4, (_, "Deg") => 3,
                (_, "Tol3d" or "Tolerance3d") => 1e-3, (_, "Tol2d" or "Tolerance2d") => 1e-6, (_, "NbIterations") => 20, (_, "lambda1" or "lambda2") => 1.0, (_, "degreemin") => 3,
                (_, "degreemax") => 8, (_, "Grad") => Vector(made, new double[10]), ("Handle_NCollection_HArray1_AppParCurves_ConstraintCouple", _) => ApproxConstraints(made),
                ("AppDef_MultiLine", _) => S<AppDef_MultiLine>("AppDef_MultiLine", made), ("Approx_ParametrizationType", _) => Approx_ParametrizationType.Approx_ChordLength,
                (_, "Index") => owner == "AppDef_MultiPointConstraint" ? 3 : null, _ => null,
            };
        if (owner.StartsWith("GProp_", StringComparison.Ordinal))
            return name switch { "U1" or "Alpha1" or "Teta1" or "Z1" => 0.2, "U2" or "Alpha2" or "Teta2" or "Z2" => 1.2, "theTol" => 1e-3, _ => null };
        switch (owner)
        {
            case "AdvApp2Var_ApproxAFunc2Var" when member.IsConstructor:
                return name switch
                {
                    "Num1DSS" or "Num2DSS" => 0, "Num3DSS" => 1, "OneDTol" or "TwoDTol" => HeldReals(made, 0), "ThreeDTol" => HeldReals(made, 1e-4), "OneDTolFr" or "TwoDTolFr" => HeldGrid(1, 4, 0, made),
                    "ThreeDTolFr" => HeldGrid(1, 4, 1e-5, made), "FirstInU" or "FirstInV" => 0.0, "LastInU" or "LastInV" => 1.0, "FavorIso" => GeomAbs_IsoType.GeomAbs_IsoU,
                    "ContInU" or "ContInV" => GeomAbs_Shape.GeomAbs_C1, "PrecisCode" => 0, "MaxDegInU" or "MaxDegInV" => 8, "MaxPatch" => 16, "Func" => WaveEvaluator(made),
                    "UChoice" or "VChoice" => Keep(new AdvApprox_DichoCutting(), made),
                    "Crit" => Keep(new GeomPlate_PlateG0Criterion(Keep(new NCollection_Sequence_gp_XY(), made), Keep(new NCollection_Sequence_gp_XYZ(), made), 1), made), _ => null,
                };
            case "AdvApp2Var_ApproxAFunc2Var": return t == typeof(int) ? name == "Dimension" ? 3 : 1 : null;
            case "AdvApprox_ApproxAFunction" when call == "Poles": return t == typeof(int) ? 1 : Keep(new NCollection_Array1_gp_Pnt(1, ((AdvApprox_ApproxAFunction)receiver!).NbPoles()), made);
            case "AdvApprox_PrefAndRec": return name == "Weight" ? 5.0 : t.Name == "NCollection_Array1_double" ? Reals(made, 0.25, 0.5, 0.75) : null;
            case "Approx_MCurvesToBSpCurve" when t.Name == "NCollection_Sequence_AppParCurves_MultiCurve":
                var curves = Keep(new NCollection_Sequence_AppParCurves_MultiCurve(), made);
                curves.Append(Keep(S<AppDef_TheLeastSquares>("AppDef_TheLeastSquares", made).BezierValue(), made));
                return curves;
            case "BSplSLib" when call == "Unperiodize": // The closed polygon of four poles in the first direction, degree 1.
                return name switch
                {
                    "UDirection" => true, "Degree" => 1, "Mults" => Integers(made, 1, 1, 1, 1, 1), "Knots" => Reals(made, 0, 1, 2, 3, 4), "Poles" => Grid(4, 2, made), "Weights" => GridWeights(4, 2, made),
                    "NewMults" => Integers(made, new int[5]), "NewKnots" => Reals(made, new double[5]), "NewPoles" => Grid(5, 2, made), "NewWeights" => GridWeights(5, 2, made), _ => null,
                };
            case "Bisector_Inter":
                return name switch
                {
                    "C1" or "C2" => CornerBisector(name == "C2", made), "D1" or "D2" => Keep(new IntRes2d_Domain(), made), "TolConf" or "Tol" => 1e-6, "ComunElement" => false, _ => null,
                };
            case "Bisector_FunctionInter": return t == typeof(double) ? 0.5 : null;
            case "Bnd_Tools" when t.Name == "Bnd_Box2d":
                var flat = Keep(new Bnd_Box2d(), made);
                flat.Update(0, 0, 10, 5);
                return flat;
            case "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt2d_gp_Vec2d_":
                var flatJoin = receiver as Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt2d_gp_Vec2d_;
                return (call, name) switch
                {
                    ("Poles", _) => Keep(new NCollection_Array1_gp_Pnt2d(1, flatJoin!.NbPoles()), made), (_, "theKnots") => Reals(made, new double[flatJoin!.NbKnots()]),
                    (_, "theMults") => Integers(made, new int[flatJoin!.NbKnots()]), _ => null,
                };
            case "Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt_gp_Vec_":
                var join = receiver as Convert_CompBezierCurvesToBSplineCurveBase_gp_Pnt_gp_Vec_;
                return (call, name) switch
                {
                    ("Poles", _) => Keep(new NCollection_Array1_gp_Pnt(1, join!.NbPoles()), made), (_, "theKnots") => Reals(made, new double[join!.NbKnots()]),
                    (_, "theMults") => Integers(made, new int[join!.NbKnots()]), _ => null,
                };
            case "Convert_CompPolynomialToPoles": // One cubic in space: x = t, y = t * t, z = t * t * t on [0, 1].
                double[] cubic = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1];
                return (name, t.Name) switch
                {
                    ("NumCurves", _) => 1, ("Dimension", _) => 3, ("MaxDegree" or "Degree", _) => 3, ("Continuity", "Int32") => 0, ("Continuity", _) => Integers(made, 0, 0),
                    ("NumCoeffPerCurve", "NCollection_Array1_int") => Integers(made, 4), ("NumCoeffPerCurve", _) => Keep(Handle_NCollection_HArray1_int.Create(Integers(made, 4)), made),
                    ("Coefficients", "NCollection_Array1_double") => Reals(made, cubic), ("Coefficients", _) => HeldReals(made, cubic),
                    ("PolynomialIntervals", "NCollection_Array1_double") or ("TrueIntervals", "NCollection_Array1_double") => Reals(made, 0, 1),
                    ("TrueIntervals", _) => HeldReals(made, 0, 1), ("PolynomialIntervals", "NCollection_Array2_double") => CubicInterval(made),
                    ("PolynomialIntervals", _) => HeldIntervals(made), _ => null,
                };
            case "Convert_GridPolynomialToPoles": // One bilinear patch: 3 * 2 * 2 coefficients.
                double[] patch = [0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 1];
                return (name, t.Name) switch
                {
                    ("theNbUSurfaces" or "theNbVSurfaces", _) => 1, ("theUContinuity" or "theVContinuity", _) => 0, ("theMaxUDegree" or "theMaxVDegree", _) => 1,
                    ("theNumCoeff", "NCollection_Array1_int") => Integers(made, 2, 2), ("theNumCoeff", _) => Keep(Handle_NCollection_HArray1_int.Create(Integers(made, 2, 2)), made),
                    ("theNumCoeffPerSurface", "NCollection_Array2_int") => Counts(2, 2, made),
                    ("theNumCoeffPerSurface", _) => Keep(Handle_NCollection_HArray2_int.Create(Counts(2, 2, made)), made),
                    ("theCoefficients", "NCollection_Array1_double") => Reals(made, patch), ("theCoefficients", _) => HeldReals(made, patch),
                    (_, "NCollection_Array1_double") => Reals(made, 0, 1), (_, "Handle_NCollection_HArray1_double") => HeldReals(made, 0, 1), _ => null,
                };
            case "FEmTool_Assembly" when name == "Solution": return Vector(made, 0, 0);
            case "GC_MakeArcOfHyperbola":
                return (name, t.Name) switch
                {
                    ("theHypr", _) => Keep(new gp_Hypr(Keep(new gp_Ax2(), made), 5, 3), made), ("theP" or "theP1", _) => P(5, 0, 0, made), ("theP2", _) => P(5 * Math.Cosh(1), 3 * Math.Sinh(1), 0, made),
                    ("theAlpha1", _) => 0.1, ("theAlpha2" or "theAlpha", _) => 1.0, _ => null,
                };
            case "GccAna_Circ2dBisec" when t == typeof(int): return 1;
            case "GccAna_Lin2dTanPer":
                return t.Name switch
                {
                    "gp_Circ2d" => Keep(new gp_Circ2d(Keep(new gp_Ax2d(Keep(new gp_Pnt2d(20, 5), made), Keep(new gp_Dir2d(1, 0), made)), made), 3), made),
                    "GccEnt_QualifiedCirc" => Keep(GccEnt.Unqualified(Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 5), made)), made), "gp_Pnt2d" => Keep(new gp_Pnt2d(1, 1), made), _ => null,
                };
            case "Geom2dAPI_PointsToBSpline":
                return (name, t.Name) switch
                {
                    ("YValues", _) => Reals(made, 0, 1, 4, 9, 16, 25), ("X0", _) => 0.0, ("DX", _) => 1.0, ("DegMin", _) => 3, ("DegMax", _) => 8, ("Continuity", _) => GeomAbs_Shape.GeomAbs_C2, ("Tol2D", _) => 1e-3, _ => null,
                };
            case "Geom2dConvert" or "GeomConvert" when call.StartsWith("Concat", StringComparison.Ordinal): // Arrays from 0, of curves that follow each other.
                return (name, t.Name) switch
                {
                    ("ArrayOfCurves", _) => FollowingCurves(t, made), ("ArrayOfToler", _) => ZeroBased(made, 1e-4), ("ClosedTolerance", _) => 1e-4, ("AngularTolerance", _) => 1e-4,
                    ("ClosedG1Flag" or "ClosedFlag", _) => false, _ => null,
                };
            case "Geom2dGcc_FunctionTanCuCuOnCu":
                return name switch { "X" => Vector(made, 0.5, 0.5, 0.5, 10), "Deriv" => Matrix(4, made), "Fval" or "F" => Vector(made, 0, 0, 0, 0), _ => null };
            case "GeomConvert_BSplineSurfaceToBezierSurface" when t == typeof(double): return name switch { "U1" or "V1" => 0.0, "U2" or "V2" => 1.0, _ => 1e-6 };
            case "GeomConvert_FuncConeLSDist": return name == "X" ? Vector(made, 0, 0, 0, 0.1, 5) : null;
            case "GeomConvert_FuncCylinderLSDist" or "GeomConvert_FuncSphereLSDist": // Of its four variables, the cylinder's Gradient writes G(6).
                return name switch { "X" => Vector(made, 0, 0, 0, 4), "G" => Vector(made, new double[6]), _ => null };
            case "GeomPlate_BuildAveragePlane":
                return name switch
                {
                    "Pts" => call == ".ctor" && all.Length == 5 ? FlatPoints(made) : null, "NbBoundPoints" => 4, "Tol" => 1e-3, "POption" or "NOption" => 1, "LinTol" or "AngTol" => 1e-4,
                    "NewNormals" => Normals(made), "Normals" => Keep(new NCollection_Sequence_gp_Vec(), made), "Bset" => Keep(new NCollection_Sequence_GeomPlate_Aij(), made), _ => null,
                };
            case "Handle_Adaptor3d_CurveOnSurface" when call == "Intervals": return t == typeof(GeomAbs_Shape) ? GeomAbs_Shape.GeomAbs_C1 : Reals(made, new double[((Handle_Adaptor3d_CurveOnSurface)receiver!).NbIntervals(GeomAbs_Shape.GeomAbs_C1) + 1]);
            case "Handle_Adaptor3d_HVertex" when t == typeof(Handle_Adaptor2d_Curve2d): return FlatAdaptorBase(made);
            case "Handle_Approx_CurvlinFunc" when call.StartsWith("EvalCase", StringComparison.Ordinal):
                return t == typeof(double) ? 0.5 : t == typeof(int) ? 0 : new NCollection_Array1_double(0, call switch { "EvalCase1" => 2, "EvalCase2" => 4, _ => 6 });
            case "Handle_BSplCLib_Cache" when call == "BuildCache": // The knots and poles of a cubic Bezier curve.
                return (name, t.Name) switch
                {
                    ("theParameter", _) => 0.5, ("theFlatKnots", _) => Reals(made, 0, 0, 0, 0, 1, 1, 1, 1), ("theWeights", _) => Reals(made, 1, 1, 1, 1), _ => null,
                };
            case "Handle_Expr_GeneralRelation" or "Handle_Expr_NamedExpression" or "Handle_Expr_NamedUnknown" when t == typeof(int): return 1;
            case "Handle_Expr_SystemRelation": return t == typeof(int) ? 1 : call == "Remove" ? Keep(RelationSystem(made).SubRelation(1), made) : null;
            case "Handle_FEmTool_Curve" when t == typeof(NCollection_Array2_double): return Keep(new NCollection_Array2_double(1, 11, 1, 1), made); // One dimension, degree 10.
            case "Handle_FEmTool_Curve" when call == "GetPolynom": return Reals(made, new double[22]); // One dimension, two elements of degree 10: it writes them all.
            case "Handle_FEmTool_ElementaryCriterion" or "Handle_FEmTool_LinearFlexion" or "Handle_FEmTool_LinearJerk" or "Handle_FEmTool_LinearTension":
                return name switch { "Dimension" or "Dimension1" or "Dimension2" => 1, "G" => FromZero(6, made), "H" => Keep(new math_Matrix(0, 5, 0, 5, 0.0), made), _ => null };
            case "Handle_FEmTool_ProfileMatrix" or "Handle_FEmTool_SparseMatrix" when t == typeof(math_VectorBase_double_): return Vector(made, 2, 8);
            case "Handle_Geom_RectangularTrimmedSurface" when t == typeof(double): return name switch { "U1" => 0.0, "U2" => 1.0, "V1" => -0.5, "V2" => 0.5, _ => null };
            case "Handle_Geom_ToroidalSurface" when call == "Coefficients": return Reals(made, new double[35]);
            case "Handle_MAT2d_Circuit" when call == "Connexion": return 2;
            case "Handle_MAT_Arc":
                return t.Name switch { "Handle_MAT_Node" => Keep(SquareArc(made).FirstNode(), made), "Handle_MAT_Arc" => SquareArc(made), "MAT_Side" => MAT_Side.MAT_Left, _ => null };
            case "Handle_Storage_TypeData": return t == typeof(int) ? 1 : t == typeof(TCollection_AsciiString) ? Ascii("PGeom_Line", made) : null;
            case "Handle_Units_UnitsSystem": return name switch { "aquantity" => "LENGTH", "aunit" => "mm", _ => null };
            case "Law" when t == typeof(Handle_Law_Linear):
                var linear = Keep(Handle_Law_Linear.Create(), made);
                linear.Set(0, 1, 1, 2);
                return linear;
            case "MAT2d_CutCurve" or "MAT2d_Tool2d" when t == typeof(int): return 1;
            case "Message_ProgressSentry": return name switch { "theMin" => 0.0, "theMax" => 10.0, "theStep" => 1.0, "theNewScopeSpan" => 1.0, "theIsInf" => false, _ => null };
            case "OSD_Disk": return t == typeof(string) ? "C:" : t == typeof(OSD_Path) ? Keep(new OSD_Path(Ascii("C:", made)), made) : null;
            case "OSD_File" when t == typeof(int): return 16;
            case "Plate_Plate":
                NCollection_Array1_Plate_PinpointConstraint Pins()
                {
                    var pins = Keep(new NCollection_Array1_Plate_PinpointConstraint(1, 1), made);
                    pins.SetValue(1, Keep(new Plate_PinpointConstraint(Keep(new gp_XY(0.5, 0.5), made), Keep(new gp_XYZ(0, 0, 1), made)), made));
                    return pins;
                }
                var weights = t.Name == "Plate_LinearScalarConstraint" ? Keep(new NCollection_Array1_gp_XYZ(1, 1), made) : null;
                weights?.SetValue(1, Keep(new gp_XYZ(0, 0, 1), made));
                return t.Name switch
                {
                    "Plate_LinearXYZConstraint" => Keep(new Plate_LinearXYZConstraint(Pins(), Reals(made, 1)), made), "Plate_LinearScalarConstraint" => Keep(new Plate_LinearScalarConstraint(Pins(), weights!), made), _ => null,
                };
            case "Quantity_Date": return name switch { "mm" or "month" => 6, "dd" or "day" => 15, "yyyy" or "year" or "yy" => 2020, _ => t == typeof(int) ? 1 : null };
            case "Standard" when call == "StackTrace": return t == typeof(byte[]) ? new byte[4096] : name switch { "theBufferSize" => 4096, "theNbTraces" => 4, "theNbTopSkip" => 0, _ => t == typeof(nint) ? (nint)0 : null };
            case "Standard" when call == "FreeAligned": return Standard.AllocateAligned(64, 16);
            case "Standard_Dump" when call == "InitValue": return t == typeof(TCollection_AsciiString) ? Ascii("12, 13", made) : null;
            case "Standard_GUID" when t == typeof(nint) || t == typeof(string): return null;
            case "math_FunctionAllRoots" or "math_FunctionRoots":
                return name switch
                {
                    "F" => Parabola(made), "S" => Keep(new math_FunctionSample(0.3, 9.1, 12), made), "A" => 0.3, "B" => 9.1, "NbSample" => 12, "EpsX" or "EpsF" => 1e-9, "EpsNul" or "EpsNull" => 1e-12, "K" => 0.0, _ => null,
                };
            case "math_NewtonFunctionRoot": return name switch { "F" => Parabola(made), "Guess" => 5.0, "A" => 0.0, "B" => 10.0, "EpsX" or "EpsF" => 1e-9, "NbIterations" => 50, _ => null };
            case "math_TrigonometricFunctionRoots" when t == typeof(int): return 1;
            case "BRepMAT2d_LinkTopoBilo":
                return t.Name switch
                {
                    "BRepMAT2d_Explorer" => FaceExplorer(made), "BRepMAT2d_BisectingLocus" => FaceLocus(made), "TopoDS_Shape" => LoopEdgeOf(FaceExplorer(made), made),
                    "Handle_MAT_BasicElt" => Keep(SquareGraph(made).BasicElt(1), made), _ => null,
                };
        }
        return null;
    }

    private static math_VectorBase_double_ FromZero(int size, List<IDisposable> made) => Keep(new math_VectorBase_double_(0, size - 1, 0.0), made);

    private static NCollection_Array2_double CubicInterval(List<IDisposable> made)
    {
        var intervals = Keep(new NCollection_Array2_double(1, 1, 1, 2), made);
        intervals.SetValue(1, 1, 0);
        intervals.SetValue(1, 2, 1);
        return intervals;
    }

    private static Handle_NCollection_HArray2_double HeldIntervals(List<IDisposable> made)
    {
        var intervals = Keep(Handle_NCollection_HArray2_double.Create(1, 1, 1, 2), made);
        intervals.SetValue(1, 1, 0);
        intervals.SetValue(1, 2, 1);
        return intervals;
    }

    private static NCollection_Array1_double ZeroBased(List<IDisposable> made, double value)
    {
        var values = Keep(new NCollection_Array1_double(0, 0), made);
        values.SetValue(0, value);
        return values;
    }

    private static IDisposable FollowingCurves(Type t, List<IDisposable> made)
    {
        if (t.Name.Contains("Geom2d", StringComparison.Ordinal))
        {
            var flat = Keep(new NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve(0, 1), made);
            for (int i = 0; i < 2; i++) flat.SetValue(i, Keep(Handle_Geom2d_BSplineCurve.Create(SplinePoles2d(10 * i, made), Reals(made, 0, 1), Integers(made, 2, 2), 1), made));
            return flat;
        }
        var curves = Keep(new NCollection_Array1_opencascade__handle_Geom_BSplineCurve(0, 1), made);
        for (int i = 0; i < 2; i++) curves.SetValue(i, Keep(Handle_Geom_BSplineCurve.Create(SplinePoles(10 * i, made), Reals(made, 0, 1), Integers(made, 2, 2), 1), made));
        return curves;
    }

    private static Handle_NCollection_HArray1_gp_Pnt FlatPoints(List<IDisposable> made)
    {
        var points = Keep(Handle_NCollection_HArray1_gp_Pnt.Create(1, 4), made);
        for (int i = 1; i <= 4; i++) points.SetValue(i, P(i is 2 or 3 ? 10 : 0, i is 3 or 4 ? 10 : 0, 0, made));
        return points;
    }

    private static NCollection_Sequence_gp_Vec Normals(List<IDisposable> made)
    {
        var normals = Keep(new NCollection_Sequence_gp_Vec(), made);
        normals.Append(Keep(new gp_Vec(0, 0, 1), made));
        normals.Append(Keep(new gp_Vec(0.1, 0, 1), made));
        normals.Append(Keep(new gp_Vec(0, 0.1, 1), made));
        return normals;
    }

    // The bisectors at two corners of a square of side 10.
    private static Bisector_Bisec CornerBisector(bool second, List<IDisposable> made)
    {
        Handle_Geom2d_Curve Side(double x1, double y1, double x2, double y2)
        {
            var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(x1, y1), made), Keep(new gp_Dir2d(x2 - x1, y2 - y1), made)), made);
            var side = Keep(Handle_Geom2d_TrimmedCurve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
            return Keep(SceneUpcast(side, side.AsGeom2d_Curve()), made);
        }
        var bisector = Keep(new Bisector_Bisec(), made);
        double x = second ? 10 : 0;
        Handle_Geom2d_Curve before = second ? Side(0, 0, 10, 0) : Side(0, 10, 0, 0), after = second ? Side(10, 0, 10, 10) : Side(0, 0, 10, 0);
        gp_Vec2d along = Keep(second ? new gp_Vec2d(1, 0) : new gp_Vec2d(0, -1), made), away = Keep(second ? new gp_Vec2d(0, 1) : new gp_Vec2d(1, 0), made);
        bisector.Perform(before, after, Keep(new gp_Pnt2d(x, 0), made), along, away, 1, GeomAbs_JoinType.GeomAbs_Arc, 1e-6, true);
        return bisector;
    }
}
