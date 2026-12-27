using System.Reflection;
using OCCT;

// Step 13, seventh batch: surfaces filled between curves, swept along a straight path with a guide beside it, and the blend of two
// planes walked from one end of its guide to the other.
internal static partial class SweepCases
{
    private static readonly HashSet<string> FillingTypes = new(StringComparer.Ordinal)
    {
        "BRepBlend_AppSurf", "BRepBlend_RstRstLineBuilder", "BRepBlend_SurfRstLineBuilder", "BRepBlend_Walking", "GeomFill", "GeomFill_AppSurf", "GeomFill_AppSweep", "GeomFill_Filling",
        "GeomFill_FunctionGuide", "GeomFill_Generator", "GeomFill_Gordon", "GeomFill_LocFunction", "GeomFill_NetworkSurface", "GeomFill_Pipe", "GeomFill_PolynomialConvertor",
        "GeomFill_QuasiAngularConvertor", "GeomFill_Sweep", "GeomFill_SweepSectionGenerator", "Handle_BRepBlend_AppFuncRst", "Handle_BRepBlend_AppFuncRstRst", "Handle_GeomFill_CircularBlendFunc",
        "Handle_GeomFill_ConstantBiNormal", "Handle_GeomFill_CorrectedFrenet", "Handle_GeomFill_CurveAndTrihedron", "Handle_GeomFill_DraftTrihedron", "Handle_GeomFill_LocationDraft",
        "Handle_GeomFill_TrihedronLaw", "Handle_GeomFill_GuideTrihedronAC", "Handle_GeomFill_GuideTrihedronPlan", "Handle_GeomFill_LocationGuide", "Handle_GeomFill_NSections", "Handle_GeomFill_TgtField",
        "Handle_GeomFill_TgtOnCoons", "Handle_GeomFill_TrihedronWithGuide",
    };

    private static Handle_Geom_Curve CircleAt(double z, double radius, List<IDisposable> made) =>
        Keep(Keep(Handle_Geom_Circle.Create(Keep(new gp_Ax2(P(0, 0, z, made), Up(made)), made), radius), made).AsGeom_Curve(), made);

    private static Handle_Geom_Curve StraightCurve(double x, List<IDisposable> made) => Segment(P(x, 0, 0, made), P(x, 0, 50, made), made);

    private static Handle_Adaptor3d_Curve Adapted(Handle_Geom_Curve curve, List<IDisposable> made)
    {
        var adaptor = Keep(Handle_GeomAdaptor_Curve.Create(curve), made);
        return Keep(SceneUpcast(adaptor, adaptor.AsAdaptor3d_Curve()), made);
    }

    private static Handle_Geom_Curve Splined(Handle_Geom_Curve curve, List<IDisposable> made) => Keep(Keep(GeomConvert.CurveToBSplineCurve(curve), made).AsGeom_Curve(), made);

    private static Handle_GeomFill_GuideTrihedronPlan GuidedPlan(List<IDisposable> made)
    {
        var law = Handle_GeomFill_GuideTrihedronPlan.Create(Adapted(StraightCurve(5, made), made));
        law.SetCurve(Adapted(StraightCurve(0, made), made));
        law.SetInterval(0, 1);
        return law;
    }

    private static Handle_GeomFill_SectionLaw UniformSection(Handle_Geom_Curve curve, List<IDisposable> made) =>
        Keep(Keep(Handle_GeomFill_UniformSection.Create(curve), made).AsGeomFill_SectionLaw(), made);

    private static Handle_GeomFill_CoonsAlgPatch TangentCoons(List<IDisposable> made)
    {
        Handle_GeomFill_Boundary Side(int side) // Of a square in z = 0, as a curve on that plane, so that its normals are known.
        {
            (double, double)[] corners = [(0, 0), (10, 0), (10, 10), (0, 10)];
            ((double x1, double y1), (double x2, double y2)) = side is 3 or 4 ? (corners[side % 4], corners[side - 1]) : (corners[side - 1], corners[side]);
            var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(x1, y1), made), Keep(new gp_Dir2d(x2 - x1, y2 - y1), made)), made);
            var flat = Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
            var curve = Keep(Handle_Adaptor3d_CurveOnSurface.Create(Keep(SceneUpcast(flat, flat.AsAdaptor2d_Curve2d()), made), BlendPlane(false, made)), made);
            return Keep(Keep(Handle_GeomFill_BoundWithSurf.Create(curve, 1e-4, 1e-2), made).AsGeomFill_Boundary(), made);
        }
        return Keep(Handle_GeomFill_CoonsAlgPatch.Create(Side(1), Side(2), Side(3), Side(4)), made);
    }

    // Points of the blend, at y = 1, 3, 5, 7 and 9, between two surfaces (4 unknowns), a surface and a curve (3), or two curves (2).
    private static Handle_BRepBlend_Line BlendedLine(int unknowns, List<IDisposable> made)
    {
        var line = Keep(Handle_BRepBlend_Line.Create(), made);
        gp_Vec along = Keep(new gp_Vec(0, 1, 0), made);
        gp_Vec2d up = Keep(new gp_Vec2d(0, 1), made), right = Keep(new gp_Vec2d(1, 0), made);
        for (int w = 1; w <= 9; w += 2)
        {
            gp_Pnt first = P(5, w, 0, made), other = P(0, w, 5, made);
            line.Append(Keep(unknowns switch
            {
                4 => BlendPoint(w, made),
                3 => new Blend_Point(first, other, w, 5, w, w, along, along, up),
                _ => new Blend_Point(first, other, w, 5, w, w, 5, w, w, along, along, up, right),
            }, made));
        }
        return line;
    }

    private static Handle_Adaptor3d_TopolTool BlendDomain(bool second, List<IDisposable> made) => Keep(Handle_Adaptor3d_TopolTool.Create(BlendPlane(second, made)), made);

    private static NCollection_Sequence_double Numbers(List<IDisposable> made, params double[] values)
    {
        var sequence = Keep(new NCollection_Sequence_double(), made);
        foreach (double value in values) sequence.Append(value);
        return sequence;
    }

    private static IDisposable? FillingReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "BRepBlend_Walking":
                var spine = Keep(Handle_ChFiDS_ElSpine.Create(), made);
                spine.SetCurve(Keep(Keep(Handle_Geom_Line.Create(P(0, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made).AsGeom_Curve(), made));
                spine.FirstParameter(0);
                spine.LastParameter(10);
                var walking = new BRepBlend_Walking(BlendPlane(false, made), BlendPlane(true, made), BlendDomain(false, made), BlendDomain(true, made), spine);
                if (call is "Complete" or "Continu" or "Line")
                    walking.Perform((Blend_Function)BlendFamily("Blend_Function", made), (Blend_FuncInv)BlendFamily("Blend_FuncInv", made), 4, 6, 1, 1e-3, 1e-5, BlendSolution(4, made), 0.1);
                return walking;
            case "BRepBlend_SurfRstLineBuilder":
                var half = new BRepBlend_SurfRstLineBuilder(BlendPlane(false, made), BlendDomain(false, made), BlendPlane(true, made), Restriction(true, made), BlendDomain(true, made));
                if (call is "Complete" or "Line" or "ArcToRecadre")
                    half.Perform((Blend_SurfRstFunction)BlendFamily("Blend_SurfRstFunction", made), (Blend_FuncInv)BlendFamily("Blend_FuncInv", made),
                                 (Blend_SurfPointFuncInv)BlendFamily("Blend_SurfPointFuncInv", made), (Blend_SurfCurvFuncInv)BlendFamily("Blend_SurfCurvFuncInv", made), 4, 6, 1, 1e-3, 1e-5, 1e-5,
                                 Vector(made, 5, 4, 4), 0.1);
                return half;
            case "BRepBlend_RstRstLineBuilder":
                var edges = new BRepBlend_RstRstLineBuilder(BlendPlane(false, made), Restriction(false, made), BlendDomain(false, made), BlendPlane(true, made), Restriction(true, made), BlendDomain(true, made));
                if (call is "Complete" or "Line")
                    edges.Perform((Blend_RstRstFunction)BlendFamily("Blend_RstRstFunction", made), (Blend_SurfCurvFuncInv)BlendFamily("Blend_SurfCurvFuncInv", made),
                                  (Blend_CurvPointFuncInv)BlendFamily("Blend_CurvPointFuncInv", made), (Blend_SurfCurvFuncInv)BlendFamily("Blend_SurfCurvFuncInv", made),
                                  (Blend_CurvPointFuncInv)BlendFamily("Blend_CurvPointFuncInv", made), 4, 6, 1, 1e-3, 1e-5, Vector(made, 4, 4), 0.1);
                return edges;
            case "Handle_BRepBlend_AppFuncRst":
                return Handle_BRepBlend_AppFuncRst.Create(BlendedLine(3, made), (Blend_SurfRstFunction)BlendFamily("Blend_SurfRstFunction", made), 1e-3, 1e-5);
            case "Handle_BRepBlend_AppFuncRstRst":
                return Handle_BRepBlend_AppFuncRstRst.Create(BlendedLine(2, made), (Blend_RstRstFunction)BlendFamily("Blend_RstRstFunction", made), 1e-3, 1e-5);
            case "GeomFill_Filling":
                NCollection_Array1_gp_Pnt Side(double x1, double y1, double x2, double y2)
                {
                    var poles = Keep(new NCollection_Array1_gp_Pnt(1, 2), made);
                    poles.SetValue(1, P(x1, y1, 0, made));
                    poles.SetValue(2, P(x2, y2, 0, made));
                    return poles;
                }
                return new GeomFill_Stretch(Side(0, 0, 10, 0), Side(10, 0, 10, 10), Side(0, 10, 10, 10), Side(0, 0, 0, 10), Reals(made, 1, 1), Reals(made, 1, 1), Reals(made, 1, 1), Reals(made, 1, 1));
            case "GeomFill_FunctionGuide":
                var function = new GeomFill_FunctionGuide(UniformSection(Segment(P(0, 0, 0, made), P(10, 0, 0, made), made), made), Adapted(StraightCurve(5, made), made), 0);
                function.SetParam(0, P(0, 0, 0, made), Keep(new gp_XYZ(0, 0, 1), made), Keep(new gp_XYZ(1, 0, 0), made));
                return function;
            case "GeomFill_Generator":
                var generator = new GeomFill_Generator();
                generator.AddCurve(CircleAt(0, 5, made));
                generator.AddCurve(CircleAt(10, 3, made));
                if (call != "Perform") generator.Perform(1e-4);
                return generator;
            case "GeomFill_Gordon":
                var profiles = Keep(new NCollection_Array1_opencascade__handle_Geom_Curve(1, 2), made);
                var guides = Keep(new NCollection_Array1_opencascade__handle_Geom_Curve(1, 2), made);
                for (int i = 1; i <= 2; i++)
                {
                    profiles.SetValue(i, Segment(P(0, 10 * i, 0, made), P(10, 10 * i, 0, made), made));
                    guides.SetValue(i, Segment(P(10 * i - 10, 10, 0, made), P(10 * i - 10, 20, 0, made), made));
                }
                var gordon = new GeomFill_Gordon();
                gordon.Init(profiles, guides, 1e-3);
                if (call != "Perform") gordon.Perform();
                return gordon;
            case "GeomFill_NetworkSurface":
                var rows = Keep(new NCollection_Array1_opencascade__handle_Geom_BSplineCurve(1, 2), made);
                var columns = Keep(new NCollection_Array1_opencascade__handle_Geom_BSplineCurve(1, 2), made);
                var contacts = Keep(new NCollection_Array2_gp_Pnt(1, 2, 1, 2), made);
                var weights = Keep(new NCollection_Array2_double(1, 2, 1, 2), made);
                for (int i = 1; i <= 2; i++)
                {
                    rows.SetValue(i, Keep(GeomConvert.CurveToBSplineCurve(Segment(P(0, 10 * i, 0, made), P(10, 10 * i, 0, made), made)), made));
                    columns.SetValue(i, Keep(GeomConvert.CurveToBSplineCurve(Segment(P(10 * i - 10, 10, 0, made), P(10 * i - 10, 20, 0, made), made)), made));
                    for (int j = 1; j <= 2; j++)
                    {
                        contacts.SetValue(i, j, P(10 * i - 10, 10 * j, 0, made));
                        weights.SetValue(i, j, 1);
                    }
                }
                var network = new GeomFill_NetworkSurface();
                network.Init(rows, columns, Reals(made, 0, 1), Reals(made, 0, 1), contacts, weights, 1e-3, false, false);
                if (call != "Perform") network.Perform();
                return network;
            case "GeomFill_LocFunction": return new GeomFill_LocFunction(S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made));
            case "GeomFill_Sweep":
                var sweep = new GeomFill_Sweep(S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made), false);
                if (call is "Trace" or "ErrorOnTrace") // The path meets a plane at z = 40: the sides of the swept surface end there.
                {
                    var draft = Keep(Handle_GeomFill_LocationDraft.Create(Up(made), 0.1), made);
                    draft.SetCurve(Adapted(CircleAt(0, 5, made), made));
                    var stop = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(Keep(new gp_Pln(P(0, 0, 40, made), Up(made)), made)), made).AsGeom_Surface(), made)), made);
                    draft.SetStopSurf(Keep(SceneUpcast(stop, stop.AsAdaptor3d_Surface()), made));
                    sweep = new GeomFill_Sweep(Keep(draft.AsGeomFill_LocationLaw(), made), false);
                }
                else if (call is not ("Restriction" or "ErrorOnRestriction")) return null;
                sweep.SetTolerance(1e-3, 1e-3, 1e-5, 1e-2);
                sweep.Build(UniformSection(Segment(P(0, 0, 0, made), P(2, 0, 0, made), made), made));
                return sweep;
            case "GeomFill_SweepSectionGenerator":
                var sections = new GeomFill_SweepSectionGenerator(StraightCurve(0, made), Segment(P(0, 0, 0, made), P(2, 0, 0, made), made));
                sections.Perform(true);
                return sections;
            case "Handle_GeomFill_ConstantBiNormal" or "Handle_GeomFill_CorrectedFrenet" or "Handle_GeomFill_DraftTrihedron" or "Handle_GeomFill_TrihedronLaw":
                if (call is not ("NbIntervals" or "Intervals")) return null;
                Handle_Adaptor3d_Curve turn = Adapted(CircleAt(0, 5, made), made);
                if (name == "Handle_GeomFill_ConstantBiNormal")
                {
                    var fixedNormal = Handle_GeomFill_ConstantBiNormal.Create(Up(made));
                    fixedNormal.SetCurve(turn);
                    return fixedNormal;
                }
                if (name == "Handle_GeomFill_DraftTrihedron")
                {
                    var leaning = Handle_GeomFill_DraftTrihedron.Create(Keep(new gp_Vec(0, 0, 1), made), 0.1);
                    leaning.SetCurve(turn);
                    return leaning;
                }
                var frenet = Handle_GeomFill_CorrectedFrenet.Create();
                frenet.SetCurve(turn);
                return name == "Handle_GeomFill_CorrectedFrenet" ? frenet : SceneUpcast(Keep(frenet, made), frenet.AsGeomFill_TrihedronLaw());
            case "Handle_GeomFill_CurveAndTrihedron" when call is "NbIntervals" or "Intervals":
                var turning = Handle_GeomFill_CurveAndTrihedron.Create(Keep(Keep(Handle_GeomFill_CorrectedFrenet.Create(), made).AsGeomFill_TrihedronLaw(), made));
                turning.SetCurve(Adapted(CircleAt(0, 5, made), made));
                return turning;
            case "Handle_GeomFill_LocationDraft" when call is "NbIntervals" or "Intervals":
                var drafting = Handle_GeomFill_LocationDraft.Create(Up(made), 0.1);
                drafting.SetCurve(Adapted(CircleAt(0, 5, made), made));
                return drafting;
            case "Handle_GeomFill_GuideTrihedronAC":
                var corrected = Handle_GeomFill_GuideTrihedronAC.Create(Adapted(StraightCurve(5, made), made));
                corrected.SetCurve(Adapted(StraightCurve(0, made), made));
                corrected.SetInterval(0, 1);
                return corrected;
            case "Handle_GeomFill_GuideTrihedronPlan": return GuidedPlan(made);
            case "Handle_GeomFill_TrihedronWithGuide":
                Handle_GeomFill_GuideTrihedronPlan plan = Keep(GuidedPlan(made), made);
                return SceneUpcast(plan, plan.AsGeomFill_TrihedronWithGuide());
            case "Handle_GeomFill_LocationGuide":
                var guided = Handle_GeomFill_LocationGuide.Create(Keep(Keep(GuidedPlan(made), made).AsGeomFill_TrihedronWithGuide(), made));
                guided.SetCurve(Adapted(StraightCurve(0, made), made));
                double last = 0;
                if (call is "Section" or "Rotation") guided.Set(UniformSection(CircleAt(0, 5, made), made), call == "Rotation", 0, 1, 0, ref last);
                return guided;
            case "Handle_GeomFill_NSections":
                if (call != "CirclSection") return null;
                var circles = Keep(new NCollection_Sequence_opencascade__handle_Geom_Curve(), made);
                circles.Append(CircleAt(0, 5, made));
                circles.Append(CircleAt(10, 3, made));
                return Handle_GeomFill_NSections.Create(circles, Numbers(made, 0, 1));
            case "Handle_GeomFill_TgtOnCoons": return Handle_GeomFill_TgtOnCoons.Create(TangentCoons(made), 0);
            case "Handle_GeomFill_TgtField":
                var tangents = Keep(Handle_GeomFill_TgtOnCoons.Create(TangentCoons(made), 0), made);
                return SceneUpcast(tangents, tangents.AsGeomFill_TgtField());
        }
        return null;
    }

    private static object? FillingArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (t.IsByRef) t = t.GetElementType()!;
        if (t.Name == "GeomAbs_Shape" && call is "NbIntervals" or "Intervals") return GeomAbs_Shape.GeomAbs_C0;
        if (call == "Intervals" && t.Name == "NCollection_Array1_double")
            return new NCollection_Array1_double(1, 1 + (int)receiver!.GetType().GetMethod("NbIntervals", [typeof(GeomAbs_Shape)])!.Invoke(receiver, [GeomAbs_Shape.GeomAbs_C0])!);
        switch (owner)
        {
            case "BRepBlend_Walking" or "BRepBlend_SurfRstLineBuilder" or "BRepBlend_RstRstLineBuilder":
                if (BlendBases.ContainsKey(t.Name)) return BlendFamily(t.Name, made);
                return (t.Name, name) switch
                {
                    ("Double", "Pdep") => 1.0, ("Double", "Pmax" or "P") => 9.0, ("Double", "Pmin") => 1.0, ("Double", "MaxStep") => 1.0, ("Double", "Fleche") => 0.1, ("Double", "Tol3d") => 1e-3,
                    ("Double", "TolGuide" or "Tol2d") => 1e-5, ("Int32", "PrevIndex") => 1, ("gp_Pnt2d", _) => new gp_Pnt2d(5, 1),
                    ("math_VectorBase_double_", _) => owner switch { "BRepBlend_Walking" => Vector(made, 5, 1, 1, 5), "BRepBlend_SurfRstLineBuilder" => Vector(made, 5, 1, 1), _ => Vector(made, 1, 1) }, _ => null,
                };
            case "Handle_BRepBlend_AppFuncRst" or "Handle_BRepBlend_AppFuncRstRst":
                bool two = owner.EndsWith("RstRst", StringComparison.Ordinal);
                return (t.Name, name) switch
                {
                    ("math_VectorBase_double_", _) => two ? Vector(made, 3, 3) : Vector(made, 5, 3, 3), ("Double", "Param") => 4.0, ("Double", "First") => 1.0, ("Double", "Last") => 9.0,
                    ("Blend_Point", _) => Keep(BlendedLine(two ? 2 : 3, made), made).Point(2),
                    ("NCollection_Array1_gp_Pnt", _) => new NCollection_Array1_gp_Pnt(1, Sizes(receiver!, "SectionShape", 3)[0]),
                    ("NCollection_Array1_gp_Vec", _) => new NCollection_Array1_gp_Vec(1, Sizes(receiver!, "SectionShape", 3)[0]),
                    ("NCollection_Array1_double", _) when call.StartsWith('D') => new NCollection_Array1_double(1, Sizes(receiver!, "SectionShape", 3)[0]),
                    ("NCollection_Array1_gp_Pnt2d", _) => new NCollection_Array1_gp_Pnt2d(1, 2), ("NCollection_Array1_gp_Vec2d", _) => new NCollection_Array1_gp_Vec2d(1, 2), _ => null,
                };
            case "BRepBlend_AppSurf": return call == "PerformSmoothing" && t.Name == "Handle_BRepBlend_Line" ? BlendedLine(4, made) : null;
            case "GeomFill_AppSurf" when call == "PerformSmoothing":
                if (t.Name == "Handle_GeomFill_Line") return Handle_GeomFill_Line.Create(6);
                var sections = new GeomFill_SectionGenerator();
                for (int i = 0; i < 6; i++) sections.AddCurve(Segment(P(0, 0, 2 * i, made), P(10, 0, 2 * i, made), made));
                sections.Perform(1e-7);
                sections.SetParam(Keep(Handle_NCollection_HArray1_double.Create(Reals(made, 0, 0.2, 0.4, 0.6, 0.8, 1)), made));
                return sections;
            case "GeomFill_AppSweep" when call == "PerformSmoothing":
                var swept = Keep(new GeomFill_SweepSectionGenerator(StraightCurve(0, made), 1), made);
                swept.Perform(true);
                return t.Name == "Handle_GeomFill_Line" ? Handle_GeomFill_Line.Create(swept.NbSections()) : swept;
            case "GeomFill": return t.Name == "Handle_Geom_Curve" && call == "Surface" ? CircleAt(name.EndsWith('2') ? 10 : 0, 5, made) : null;
            case "GeomFill_Filling": return t.Name switch { "NCollection_Array2_gp_Pnt" => new NCollection_Array2_gp_Pnt(1, 2, 1, 2), "NCollection_Array2_double" => new NCollection_Array2_double(1, 2, 1, 2), _ => null };
            case "GeomFill_FunctionGuide":
                return (t.Name, name) switch { ("math_VectorBase_double_", "X") => Vector(made, 0.2, 0, 0.5), ("math_VectorBase_double_", _) => Vector(made, 0, 0, 0), ("math_Matrix", _) => new math_Matrix(1, 3, 1, 3, 0.0), _ => null };
            case "GeomFill_LocFunction": return t == typeof(double) ? name switch { "Param" => 0.5, "Last" => 1.0, _ => 0.0 } : t == typeof(int) ? 1 : null;
            case "GeomFill_Pipe":
                switch (t.Name, name)
                {
                    case ("Handle_Geom_Curve", "Path"): return StraightCurve(0, made);
                    case ("Handle_Geom_Curve", "FirstSect"): return CircleAt(0, 5, made);
                    case ("Handle_Geom_Curve", "LastSect"): return CircleAt(50, 3, made);
                    case ("Handle_Adaptor3d_Curve", "Guide"): return Adapted(StraightCurve(5, made), made);
                    case ("NCollection_Sequence_opencascade__handle_Geom_Curve", _):
                        var circles = new NCollection_Sequence_opencascade__handle_Geom_Curve();
                        circles.Append(CircleAt(0, 5, made));
                        circles.Append(CircleAt(50, 3, made));
                        return circles;
                }
                return null;
            case "GeomFill_PolynomialConvertor" or "GeomFill_QuasiAngularConvertor":
                int poles = owner == "GeomFill_PolynomialConvertor" ? 8 : 7;
                return (t.Name, name) switch
                {
                    ("gp_Pnt", "FirstPnt") => new gp_Pnt(1, 0, 0), ("gp_Pnt", _) => new gp_Pnt(0, 0, 0), ("gp_Vec", "Dir") => new gp_Vec(0, 0, 1), ("gp_Vec", _) => new gp_Vec(0, 0, 0),
                    ("Double", _) => 1.0, ("NCollection_Array1_gp_Pnt", _) => new NCollection_Array1_gp_Pnt(1, poles), ("NCollection_Array1_gp_Vec", _) => new NCollection_Array1_gp_Vec(1, poles),
                    ("NCollection_Array1_double", _) => new NCollection_Array1_double(1, poles), _ => null,
                };
            case "GeomFill_Sweep": return t == typeof(int) ? 1 : null;
            case "GeomFill_SweepSectionGenerator":
                return (t.Name, name) switch
                {
                    ("Handle_Geom_Curve", "Path") => StraightCurve(0, made), ("Handle_Geom_Curve", "FirstSect") => Splined(Segment(P(0, 0, 0, made), P(2, 0, 0, made), made), made),
                    ("Handle_Geom_Curve", "LastSect") => Splined(Segment(P(0, 0, 50, made), P(4, 0, 50, made), made), made), ("Int32", _) when call == "Transformation" => 1, _ => null,
                };
            case "Handle_GeomFill_CircularBlendFunc":
                return (t.Name, name) switch
                {
                    ("Handle_Adaptor3d_Curve", "Path") => Adapted(StraightCurve(0, made), made), ("Handle_Adaptor3d_Curve", "Curve1") => Adapted(StraightCurve(5, made), made),
                    ("Handle_Adaptor3d_Curve", _) => Adapted(Segment(P(0, 5, 0, made), P(0, 5, 50, made), made), made), ("Double", "Radius") => 5.0, _ => null,
                };
            case "Handle_GeomFill_GuideTrihedronAC" or "Handle_GeomFill_GuideTrihedronPlan" or "Handle_GeomFill_TrihedronWithGuide" or "Handle_GeomFill_LocationGuide":
                return t == typeof(double) ? name is "Last" or "SLast" ? 1.0 : name is "Param" or "Param1" ? 0.5 : name == "Param2" ? 0.75 : null : t.Name == "NCollection_Array1_gp_Pnt2d" ? new NCollection_Array1_gp_Pnt2d(1, 2) : null;
            case "Handle_GeomFill_NSections" or "Handle_GeomFill_TgtField" or "Handle_GeomFill_TgtOnCoons": return t == typeof(double) ? 0.5 : null;
        }
        return null;
    }
}
