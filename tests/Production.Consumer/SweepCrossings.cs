// Seventh batch of step 13: results of intersections, classifiers on a face, curve and surface properties of curved shapes.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly string[] CrossingTypes =
    [
        "BRepClass3d_SolidExplorer", "BRepClass_FClass2dOfFClassifier", "BRepClass_FaceExplorer", "BRepClass_FacePassiveClassifier", "BRepClass_Intersector", "Extrema_ExtElC2d", "Extrema_ExtElSS", "GeomInt_IntSS",
        "GeomInt_BSpGradient_BFGSOfMyBSplGradientOfTheComputeLineOfWLApprox", "GeomInt_Gradient_BFGSOfMyGradientOfTheComputeLineBezierOfWLApprox", "GeomInt_Gradient_BFGSOfMyGradientbisOfTheComputeLineOfWLApprox",
        "BRepApprox_BSpGradient_BFGSOfMyBSplGradientOfTheComputeLineOfApprox", "BRepApprox_Gradient_BFGSOfMyGradientOfTheComputeLineBezierOfApprox", "BRepApprox_Gradient_BFGSOfMyGradientbisOfTheComputeLineOfApprox",
        "GeomLProp_CLPropsBase_gp_Pnt2d_gp_Vec2d_gp_Dir2d_opencascade_handle_Geom2d_Curve__", "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_BRepAdaptor_Curve_",
        "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Adaptor3d_Curve__", "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Geom_Curve__", "GeomLProp_SLPropsBase_BRepAdaptor_Surface_",
        "Handle_IntTools_Context", "Handle_IntTools_TopolTool", "IntAna2d_AnaIntersection", "IntAna_Int3Pln", "IntAna_IntQuadQuad", "IntCurveSurface_Intersection", "IntCurveSurface_TheExactHInter",
        "IntCurveSurface_TheQuadCurvExactHInter", "IntCurve_IntImpConicParConic", "IntPatch_CurvIntSurf", "IntPolyh_MaillageAffinage", "IntPolyh_SectionLine", "IntPolyh_Triangle", "IntRes2d_Intersection", "IntTools_EdgeFace",
        "IntTools_ShrunkRange", "IntTools_Tools", "Intf_Interference", "Intf_InterferencePolygon2d", "Intf_Polygon2d", "Intf_SectionLine", "Intf_TangentZone", "Intf_Tool", "LProp_CurAndInf",
        "GeomInt_TheZerImpFuncOfTheImpPrmSvSurfacesOfWLApprox", "BRepApprox_TheZerImpFuncOfTheImpPrmSvSurfacesOfApprox",
    ];

    private static gp_Circ Circle(List<IDisposable> made) => Keep(new gp_Circ(Keep(new gp_Ax2(P(5, 0, 0, made), Up(made)), made), 3), made);

    private static TopoDS_Edge CircleEdge(List<IDisposable> made) => Shared("circle edge", () => Keep(new BRepBuilderAPI_MakeEdge(Circle(made)), made).Edge(), made);

    private static TopoDS_Face BoxFace(int number, List<IDisposable> made) => Keep(TopoDSFunctions.Face(Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, number, made)), made);

    private static BRepClass_Edge ClassifiedEdge(List<IDisposable> made) => Shared("classified edge", () => new BRepClass_Edge(EdgeOf(BoxFace(0, made), made), BoxFace(0, made)), made);

    private static gp_Lin2d FaceLine(List<IDisposable> made) => Keep(new gp_Lin2d(Keep(new gp_Pnt2d(1, -1), made), Keep(new gp_Dir2d(1, 2), made)), made);

    private static TopoDS_Shape TwoShells(List<IDisposable> made) => Hollow(made);

    // Two lines of 10 that cross in their middle, as polygons of 10 points.
    private static Intf_InterferencePolygon2d PolygonCrossing(List<IDisposable> made) => Shared("polygon crossing", () => new Intf_InterferencePolygon2d(SeenPolygon(false, made), SeenPolygon(true, made)), made);

    private static Intf_SectionPoint SectionPoint(double at, List<IDisposable> made) =>
        Keep(new Intf_SectionPoint(Keep(new gp_Pnt2d(at, 0), made), Intf_PIType.Intf_EDGE, 1, at, Intf_PIType.Intf_EDGE, 1, at, 1), made);

    private static IntTools_Curve LineCurve(List<IDisposable> made) => Shared("line curve", () =>
        new IntTools_Curve(Keep(Keep(Handle_Geom_Line.Create(P(0, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made).AsGeom_Curve(), made), Keep(new Handle_Geom2d_Curve(), made), Keep(new Handle_Geom2d_Curve(), made)), made);

    // A circle where a plane (z = 0) meets a cylinder, as the points of an intersection line.
    private static Handle_IntSurf_LineOn2S MeetingLine(List<IDisposable> made) => Shared("meeting line", () =>
    {
        Handle_IntSurf_LineOn2S line = Handle_IntSurf_LineOn2S.Create();
        for (int i = 0; i < 30; i++)
        {
            double angle = 0.1 + i * 0.1, x = 3 * Math.Cos(angle), y = 3 * Math.Sin(angle);
            var point = Keep(new IntSurf_PntOn2S(), made);
            point.SetValue(P(x, y, 0, made), x, y, angle, 0);
            line.Add(point);
        }
        return line;
    }, made);

    private static (Handle_Geom_Surface Flat, Handle_Geom_Surface Round) MeetingSurfaces(List<IDisposable> made) =>
        (Shared("meeting plane", () => Keep(Handle_Geom_Plane.Create(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made), Keep(new gp_Dir(1, 0, 0), made)), made)), made).AsGeom_Surface(), made),
         Shared("meeting cylinder", () => Keep(Handle_Geom_CylindricalSurface.Create(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made), Keep(new gp_Dir(1, 0, 0), made)), made), 3), made).AsGeom_Surface(), made));

    private static Handle_BRepAdaptor_Surface MeetingFace(bool round, List<IDisposable> made)
    {
        (Handle_Geom_Surface flat, Handle_Geom_Surface cylinder) = MeetingSurfaces(made);
        var face = round ? Keep(new BRepBuilderAPI_MakeFace(cylinder, 0, 6, -5, 5, 1e-6), made) : Keep(new BRepBuilderAPI_MakeFace(flat, -5, 5, -5, 5, 1e-6), made);
        return Keep(Handle_BRepAdaptor_Surface.Create(Keep(face.Face(), made)), made);
    }

    private static T Evaluated<T>(T function, List<IDisposable> made) where T : math_FunctionSetWithDerivatives // On the sphere and on the plane.
    {
        Keep(function, made);
        var at = Keep(new math_VectorBase_double_(1, 2), made);
        at.SetValueMutable(1, 3);
        at.SetValueMutable(2, 0);
        function.Values(at, Keep(new math_VectorBase_double_(1, 1), made), Keep(new math_Matrix(1, 1, 1, 2), made));
        return function;
    }

    private static IDisposable? CrossingReceiver(Type type, string call, List<IDisposable> made)
    {
        if (type.Name.Contains("Gradient_BFGSOf", StringComparison.Ordinal)) // Made with the function that it asks again.
        {
            ConstructorInfo form = type.GetConstructors().Where(c => c.GetParameters().Length > 2).OrderBy(c => c.GetParameters().Length).First();
            return (IDisposable)form.Invoke(form.GetParameters().Select(p => CrossingArgument(type, form, p, made)).ToArray());
        }
        switch (type.Name)
        {
            case "BRepClass3d_SolidExplorer":
                var explorer = Keep(new BRepClass3d_SolidExplorer(TwoShells(made)), made);
                explorer.InitShell();
                explorer.InitFace();
                return explorer;
            case "BRepClass_FClass2dOfFClassifier":
                var classifier = Keep(new BRepClass_FClass2dOfFClassifier(), made);
                classifier.Reset(FaceLine(made), 5, 1e-6);
                return classifier;
            case "BRepClass_FacePassiveClassifier":
                var passive = Keep(new BRepClass_FacePassiveClassifier(), made);
                passive.Reset(FaceLine(made), 5, 1e-6);
                return passive;
            case "BRepClass_FaceExplorer":
                var faces = Keep(new BRepClass_FaceExplorer(BoxFace(0, made)), made);
                faces.InitWires();
                faces.InitEdges();
                return faces;
            case "BRepClass_Intersector": return new BRepClass_Intersector();
            case "Extrema_ExtElSS": return new Extrema_ExtElSS(); // OCCT implements its other forms for planes only.
            case "Extrema_ExtElSS of spheres":
                var planes = Keep(new Extrema_ExtElSS(Keep(new gp_Sphere(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 1), made), Keep(new gp_Sphere(Keep(new gp_Ax3(P(5, 0, 0, made), Up(made)), made), 1), made)), made);
                return planes;
            case "Handle_IntTools_Context": return Handle_IntTools_Context.Create();
            case "Handle_IntTools_TopolTool":
                bool poles = call is "BSplSamplePnts" or "UParameters" or "VParameters";
                var samples = Keep(Handle_IntTools_TopolTool.Create(Keep(Keep(Handle_GeomAdaptor_Surface.Create(KindSurface(poles ? "bspline" : "plane", made)), made).AsAdaptor3d_Surface(), made)), made);
                samples.Init();
                if (poles) samples.SamplePnts(0.1, 5, 5);
                Try(() => Keep(samples.AsAdaptor3d_TopolTool(), made).Initialize(Keep(samples.Value(), made))); // The ends of the first boundary are its vertices.
                samples.InitVertexIterator();
                return samples;
            case "IntAna2d_AnaIntersection": return new IntAna2d_AnaIntersection(SeenLine(made), Keep(new gp_Lin2d(Keep(new gp_Pnt2d(0, 1), made), Keep(new gp_Dir2d(1, 0), made)), made));
            case "IntAna_Int3Pln":
                gp_Pln Plane(double x, double y, double z) => Keep(new gp_Pln(P(0, 0, 0, made), Keep(new gp_Dir(x, y, z), made)), made);
                return new IntAna_Int3Pln(Plane(1, 0, 0), Plane(0, 1, 0), Plane(0, 0, 1));
            case "IntAna_IntQuadQuad":
                if (call is "NextCurve" or "PreviousCurve") // Equal radii, crossing axes: the curves share their ends.
                    return new IntAna_IntQuadQuad(Keep(new gp_Cylinder(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 3), made),
                        Keep(new IntAna_Quadric(Keep(new gp_Cylinder(Keep(new gp_Ax3(P(0, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made), 3), made)), made), 1e-6);
                if (call == "Point") // They touch at one point.
                    return new IntAna_IntQuadQuad(Keep(new gp_Cylinder(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 3), made),
                        Keep(new IntAna_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(P(5, 0, 0, made), Up(made)), made), 2), made)), made), 1e-6);
                return new IntAna_IntQuadQuad(Keep(new gp_Cylinder(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 3), made), Keep(new IntAna_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(P(2, 0, 0, made), Up(made)), made), 3), made)), made), 1e-6);
            case "IntCurveSurface_Intersection" or "IntCurveSurface_TheExactHInter" or "IntCurveSurface_TheQuadCurvExactHInter":
                var line = Keep(Keep(Handle_GeomAdaptor_Curve.Create(Keep(Keep(Handle_Geom_Line.Create(ThroughBox(made)), made).AsGeom_Curve(), made), 0, 40), made).AsAdaptor3d_Curve(), made);
                var ball = Keep(Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_SphericalSurface.Create(Keep(new gp_Ax3(P(5, 10, 10, made), Up(made)), made), 4), made).AsGeom_Surface(), made)), made).AsAdaptor3d_Surface(), made);
                if (type.Name == "IntCurveSurface_TheQuadCurvExactHInter") return new IntCurveSurface_TheQuadCurvExactHInter(ball, line);
                if (type.Name == "IntCurveSurface_TheExactHInter")
                    return new IntCurveSurface_TheExactHInter(Keep(new IntCurveSurface_TheCSFunctionOfHInter(ball, line), made), 1e-6);
                var pierced = Keep(new IntCurveSurface_HInter(), made);
                pierced.Perform(line, ball);
                return pierced;
            case "IntPolyh_MaillageAffinage":
                Handle_Adaptor3d_Surface one = PatchSurface("plane", made), two = PatchSurface("sphere", made);
                var mesh = Keep(new IntPolyh_MaillageAffinage(one, 6, 6, two, 6, 6, 0), made);
                for (int surface = 1; surface <= 2; surface++) mesh.FillArrayOfPnt(surface);
                if (call == "CommonBox") return mesh;
                for (int surface = 1; surface <= 2; surface++)
                {
                    mesh.FillArrayOfTriangles(surface);
                    if (call != "FillArrayOfEdges") mesh.FillArrayOfEdges(surface);
                }
                return mesh;
            case "IntPolyh_SectionLine":
                var section = Keep(new IntPolyh_SectionLine(5), made);
                for (int i = 0; i < 3; i++) section.IncrementNbStartPoints();
                return section;
            case "IntRes2d_Intersection":
                var crossing = Keep(new IntAna2dCrossing(made).Result, made);
                return crossing;
            case "IntTools_EdgeFace":
                var meeting = Keep(new IntTools_EdgeFace(), made);
                meeting.SetEdge(PiercingEdge(made));
                meeting.SetFace(BoxFace(4, made));
                meeting.SetRange(0, 10);
                return meeting;
            case "IntTools_ShrunkRange":
                var range = Keep(new IntTools_ShrunkRange(), made);
                TopoDS_Edge edge = PiercingEdge(made);
                range.SetData(edge, 0, 10, (TopoDS_Vertex)Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), (TopoDS_Vertex)Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, 1, made));
                return range;
            case "Intf_Interference" or "Intf_InterferencePolygon2d": return PolygonCrossing(made);
            case "Intf_Polygon2d": return SeenPolygon(false, made);
            case "Intf_SectionLine":
                var sectionLine = Keep(new Intf_SectionLine(), made);
                for (int i = 0; i < 3; i++) sectionLine.Append(SectionPoint(i, made));
                return sectionLine;
            case "Intf_TangentZone":
                var zone = Keep(new Intf_TangentZone(), made);
                for (int i = 0; i < 3; i++) zone.Append(SectionPoint(i, made));
                return zone;
            case "Intf_Tool":
                var clipped = Keep(new Intf_Tool(), made);
                var bounds = Keep(new Bnd_Box(), made);
                bounds.Update(0, 0, 0, 10, 20, 30);
                clipped.LinBox(ThroughBox(made), bounds, Keep(new Bnd_Box(), made));
                return clipped;
            case "LProp_CurAndInf":
                var extremes = Keep(new LProp_CurAndInf(), made);
                extremes.AddInflection(0.5);
                extremes.AddExtCur(0.7, true);
                return extremes;
            case "GeomLProp_CLPropsBase_gp_Pnt2d_gp_Vec2d_gp_Dir2d_opencascade_handle_Geom2d_Curve__":
                return new GeomLProp_CLPropsBase_gp_Pnt2d_gp_Vec2d_gp_Dir2d_opencascade_handle_Geom2d_Curve__(KindCurve2d("circle", made), 1, 2, 1e-7);
            case "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_BRepAdaptor_Curve_":
                return new GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_BRepAdaptor_Curve_(Keep(Handle_BRepAdaptor_Curve.Create(CircleEdge(made)), made), 1, 2, 1e-7);
            case "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Adaptor3d_Curve__":
                return new GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Adaptor3d_Curve__(Keep(Keep(Handle_BRepAdaptor_Curve.Create(CircleEdge(made)), made).AsAdaptor3d_Curve(), made), 1, 2, 1e-7);
            case "GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Geom_Curve__":
                return new GeomLProp_CLPropsBase_gp_Pnt_gp_Vec_gp_Dir_opencascade_handle_Geom_Curve__(Keep(Keep(Handle_Geom_Circle.Create(Circle(made)), made).AsGeom_Curve(), made), 1, 2, 1e-7);
            case "GeomLProp_SLPropsBase_BRepAdaptor_Surface_":
                return new GeomLProp_SLPropsBase_BRepAdaptor_Surface_(Keep(Handle_BRepAdaptor_Surface.Create(Keep(Keep(new BRepPrimAPI_MakeSphere(4), made).Face(), made)), made), 1, 0.5, 2, 1e-7);
            case "GeomInt_TheZerImpFuncOfTheImpPrmSvSurfacesOfWLApprox" or "BRepApprox_TheZerImpFuncOfTheImpPrmSvSurfacesOfApprox":
                var quadric = Keep(new IntSurf_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 3), made)), made);
                if (type.Name.StartsWith("BRepApprox", StringComparison.Ordinal))
                {
                    var faceFunction = Evaluated(BRepApprox_TheZerImpFuncOfTheImpPrmSvSurfacesOfApprox.Create(MeetingFace(false, made), quadric), made);
                    faceFunction.IsTangent();
                    return faceFunction;
                }
                var surfaceFunction = Evaluated(GeomInt_TheZerImpFuncOfTheImpPrmSvSurfacesOfWLApprox.Create(Keep(Keep(Handle_GeomAdaptor_Surface.Create(MeetingSurfaces(made).Flat), made).AsAdaptor3d_Surface(), made), quadric), made);
                surfaceFunction.IsTangent();
                return surfaceFunction;
        }
        return null;
    }

    // A line and a circle of the plane, as IntRes2d_Intersection keeps their crossings.
    private sealed class IntAna2dCrossing(List<IDisposable> made)
    {
        internal IDisposable Result { get; } = Make(made);

        private static IDisposable Make(List<IDisposable> made)
        {
            var crossing = new Geom2dAPI_InterCurveCurve(KindCurve2d("line", made), KindCurve2d("circle", made), 1e-6);
            Keep(crossing, made);
            return crossing.Intersector();
        }
    }

    private static object? CrossingArgument(Type type, MethodBase member, ParameterInfo parameter, List<IDisposable> made)
    {
        string owner = type.Name, call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (owner.Contains("Gradient_BFGSOf", StringComparison.Ordinal))
        {
            if (t.Name == "math_MultipleVarFunctionWithGradient") // The function that the solver casts its argument to.
            {
                string function = owner.Replace("Gradient_BFGSOf", "ParFunctionOf", StringComparison.Ordinal);
                return Synthesize(type.Assembly.GetType("OCCT." + function, true)!, made);
            }
            return t.Name == "math_VectorBase_double_" ? ApproxParameters(made) : t == typeof(double) ? 1e-6 : t == typeof(int) ? 5 : null;
        }
        switch (t.Name)
        {
            case "Handle_IntPatch_WLine": return Handle_IntPatch_WLine.Create(MeetingLine(made), false);
            case "Handle_BRepApprox_ApproxLine": return Handle_BRepApprox_ApproxLine.Create(MeetingLine(made));
            case "Handle_Adaptor3d_Surface" when owner == "GeomInt_WLApprox":
                return Keep(Handle_GeomAdaptor_Surface.Create(name == "Surf1" ? MeetingSurfaces(made).Flat : MeetingSurfaces(made).Round), made).AsAdaptor3d_Surface();
            case "Handle_BRepAdaptor_Surface" when owner == "BRepApprox_Approx": return MeetingFace(name == "Surf2", made);
            case "BRepClass_Edge": return ClassifiedEdge(made);
            case "TopoDS_Face" when owner == "BRepClass3d_SolidExplorer": return Part(TwoShells(made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made);
            case "TopoDS_Face": return BoxFace(4, made);
            case "TopoDS_Edge": return PiercingEdge(made);
            case "TopoDS_Vertex": return S<TopoDS_Vertex>("TopoDS_Vertex", made);
            case "gp_Lin2d": return FaceLine(made);
            case "IntTools_Curve": return LineCurve(made);
            case "Intf_Polygon2d": return SeenPolygon(name == "Obje2", made);
            case "Intf_SectionPoint": return SectionPoint(1, made);
            case "math_FunctionSetRoot":
                var line = Keep(Keep(Handle_GeomAdaptor_Curve.Create(Keep(Keep(Handle_Geom_Line.Create(ThroughBox(made)), made).AsGeom_Curve(), made), 0, 40), made).AsAdaptor3d_Curve(), made);
                return new math_FunctionSetRoot(Keep(new IntCurveSurface_TheCSFunctionOfHInter(PatchSurface("sphere", made), line), made));
            case "IntTools_CommonPrt":
                var common = Keep(new IntTools_CommonPrt(), made);
                common.SetEdge1(PiercingEdge(made));
                common.SetEdge2(PiercingEdge(made));
                common.SetRange1(1, 2);
                common.AppendRange2(1, 2);
                return common;
            case "IntCurve_IConicTool": return new IntCurve_IConicTool(SeenLine(made));
            case "IntCurve_PConic": return new IntCurve_PConic((gp_Circ2d)SeenConic(typeof(gp_Circ2d), made));
            case "IntRes2d_Domain":
                if (member.GetParameters().Take(parameter.Position).Any(p => p.ParameterType == t) || call == "FindV")
                    return Range(Keep(new IntCurve_IConicTool((gp_Circ2d)SeenConic(typeof(gp_Circ2d), made)), made), 0, 2 * Math.PI, true, made);
                return Range(Keep(new IntCurve_IConicTool(SeenLine(made)), made), -5, 5, false, made);
            case "gp_Pnt2d" when owner == "IntCurve_IntImpConicParConic": return new gp_Pnt2d(4, 2);
            case "Bnd_Box2d" when owner == "GeomInt_IntSS": return UnitBox(made);
            case "NCollection_Array1_double" when owner == "Handle_IntTools_TopolTool": return new NCollection_Array1_double(1, 5);
            case "gp_Circ2d" when owner == "Extrema_ExtElC2d": return new gp_Circ2d(Keep(new gp_Ax2d(Keep(new gp_Pnt2d(name == "C2" ? 8 : 1, 2), made), Keep(new gp_Dir2d(1, 0), made)), made), 2);
        }
        if (t == typeof(double))
            return owner switch
            {
                "IntTools_ShrunkRange" => name == "aT1" ? 1.0 : 2.0,
                "Handle_IntTools_Context" => name switch { "aT1" => 1.0, "aT2" => 2.0, _ => 1e-3 },
                "Handle_IntTools_TopolTool" => 0.1,
                "IntCurve_IntImpConicParConic" => name switch { "V0" => 0.0, "V1" => 2 * Math.PI, "parameter" => 1.0, _ => 1e-6 },
                "IntCurveSurface_TheExactHInter" or "IntPatch_CurvIntSurf" => name switch { "U" => 0.1, "V" => 1.5, "W" => 19.0, "u0" => -3.0, "v0" => -1.5, "w0" => 0.0, "u1" => 3.0, "v1" => 1.57, "w1" => 40.0, _ => 1e-6 },
                "BRepClass_Intersector" => name == "Tol" ? 1e-6 : 1.0,
                _ => null,
            };
        if (t == typeof(int))
            return owner switch
            {
                "GeomInt_WLApprox" or "BRepApprox_Approx" => name switch { "indicemin" => 1, "indicemax" => 30, _ => null },
                "Handle_IntTools_TopolTool" => 5, "IntPolyh_SectionLine" or "IntPolyh_MaillageAffinage" when name is "T1" or "T2" or "nn" => 0, "IntPolyh_MaillageAffinage" => 1, _ => 1,
            };
        return null;
    }
}
