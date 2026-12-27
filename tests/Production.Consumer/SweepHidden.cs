// Seventh batch of step 13: hidden-line removal of two boxes of which one covers the other, and the curves and surfaces of a projection.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly string[] HiddenTypes =
    [
        "HLRAlgo_EdgeIterator", "HLRAlgo_Projector", "HLRBRep_CInter", "HLRBRep_Curve", "HLRBRep_CurveTool", "HLRBRep_EdgeBuilder", "HLRBRep_EdgeFaceTool", "HLRBRep_EdgeInterferenceTool",
        "HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter", "HLRBRep_FaceData", "HLRBRep_Hider", "HLRBRep_IntConicCurveOfCInter", "HLRBRep_InterCSurf", "HLRBRep_Intersector",
        "HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter", "HLRBRep_SLPropsATool", "HLRBRep_Surface", "HLRBRep_TheCSFunctionOfInterCSurf", "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter",
        "HLRBRep_TheExactInterCSurf", "HLRBRep_TheIntConicCurveOfCInter", "HLRBRep_TheIntPCurvePCurveOfCInter", "HLRBRep_TheInterferenceOfInterCSurf", "HLRBRep_TheIntersectorOfTheIntConicCurveOfCInter",
        "HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter", "HLRBRep_TheProjPCurOfCInter", "HLRBRep_TheQuadCurvExactInterCSurf", "HLRBRep_VertexList", "HLRTopoBRep_Data",
        "Handle_HLRAlgo_PolyAlgo", "Handle_HLRAlgo_PolyData", "Handle_HLRAlgo_PolyInternalData", "Handle_HLRAlgo_PolyShellData", "Handle_HLRBRep_Data", "Handle_HLRBRep_InternalAlgo", "Handle_HLRBRep_PolyAlgo",
        "Extrema_GCurveLocator_void__HLRBRep_CurveTool_Extrema_POnCurv2d_gp_Pnt2d_", "Extrema_GFuncExtPC_void__HLRBRep_CurveTool_Extrema_POnCurv2d_gp_Pnt2d_gp_Vec2d_NCol_e3d474ec258b01bb",
        "Extrema_GenLocateExtPC_void__HLRBRep_CurveTool_Extrema_POnCurv2d_gp_Pnt2d_Extrema_G_c1a5e03f9ab14d06", "GeomLProp_CLPropsBase_gp_Pnt2d_gp_Vec2d_gp_Dir2d_constHLRBRep_Curve__LProp_CurveUti_5dfeaeb1ac4029f7",
        "GeomLProp_SLPropsBase_void__LProp_SurfaceUtils_ToolAccess_HLRBRep_SLPropsATool__",
    ];

    private static HLRAlgo_Projector View(bool tilted, List<IDisposable> made) => Shared("view " + tilted, () =>
        new HLRAlgo_Projector(Keep(new gp_Ax2(P(0, 0, 0, made), Keep(tilted ? new gp_Dir(1, 1, 1) : new gp_Dir(0, 0, 1), made)), made)), made);

    // Extents as HLRAlgo keeps them: 16 numbers. The memory is never freed, as the child ends after this target.
    private static nint Extents(double start)
    {
        nint extents = System.Runtime.InteropServices.Marshal.AllocHGlobal(16 * sizeof(double));
        System.Runtime.InteropServices.Marshal.Copy(Enumerable.Repeat(start, 16).ToArray(), 0, extents, 16);
        return extents;
    }

    // An edge seen from above (for an ellipse: a circle seen from a corner), ready to evaluate.
    private static HLRBRep_Curve SeenCurve(string kind, bool second, List<IDisposable> made) => Shared("seen " + kind + second, () =>
    {
        TopoDS_Edge edge = kind switch
        {
            "circle" or "ellipse" => Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(Keep(new gp_Ax2(P(5, 0, 0, made), Up(made)), made), 3), made)), made).Edge(), made),
            "spline" => Keep(Keep(new BRepBuilderAPI_MakeEdge(KindCurve("bspline", made)), made).Edge(), made),
            _ => second ? StraightEdge(P(5, -5, 2, made), P(5, 5, 2, made), made) : StraightEdge(P(0, 0, 0, made), P(10, 0, 0, made), made),
        };
        var curve = new HLRBRep_Curve();
        curve.Projector(View(kind == "ellipse", made));
        curve.Curve(edge);
        curve.Update(Extents(1e100), Extents(-1e100));
        return curve;
    }, made);

    private static HLRBRep_Surface SeenSurface(string kind, List<IDisposable> made) => Shared("seen face " + kind, () =>
    {
        var surface = new HLRBRep_Surface();
        surface.Projector(View(false, made));
        surface.Surface(kind switch
        {
            "revolved" => Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(Keep(Handle_Geom_SurfaceOfRevolution.Create(KindCurve("line", made), FormAxis(made)), made).AsGeom_Surface(), made), 1e-6), made).Face(), made),
            "curved" => Keep(Keep(new BRepPrimAPI_MakeSphere(P(5, 10, 0, made), 4), made).Face(), made),
            _ => TopoDSFunctions.Face(Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 5, made)),
        });
        return surface;
    }, made);

    private static gp_Lin2d SeenLine(List<IDisposable> made) => Keep(new gp_Lin2d(Keep(new gp_Pnt2d(4, 0), made), Keep(new gp_Dir2d(0, 1), made)), made); // Crosses the first line, the circle and the curve.

    private static IntRes2d_Domain Range(HLRBRep_Curve curve, List<IDisposable> made)
    {
        double from = curve.FirstParameter(), to = curve.LastParameter();
        return Keep(new IntRes2d_Domain(Keep(curve.Value(from), made), from, 1e-6, Keep(curve.Value(to), made), to, 1e-6), made);
    }

    private static IntRes2d_Domain Range(IntCurve_IConicTool conic, double from, double to, bool closed, List<IDisposable> made)
    {
        var range = Keep(new IntRes2d_Domain(Keep(conic.Value(from), made), from, 1e-6, Keep(conic.Value(to), made), to, 1e-6), made);
        if (closed) range.SetEquivalentParameters(from, to);
        return range;
    }

    private static Handle_HLRBRep_Algo Covering(List<IDisposable> made) => Shared("covering", () =>
    {
        var algorithm = Handle_HLRBRep_Algo.Create();
        algorithm.Add(Keep(Keep(new BRepPrimAPI_MakeBox(10, 10, 10), made).Shape(), made));
        algorithm.Add(Keep(Keep(new BRepPrimAPI_MakeBox(P(-8, -8, -8, made), 10, 10, 6), made).Shape(), made));
        algorithm.Projector(View(true, made));
        algorithm.Update();
        algorithm.Select();
        return algorithm;
    }, made);

    private static NCollection_DataMap_TopoDS_Shape_BRepTopAdaptor_Tool_TopTools_ShapeMapHasher Classifiers(List<IDisposable> made) =>
        Shared("classifiers", () => new NCollection_DataMap_TopoDS_Shape_BRepTopAdaptor_Tool_TopTools_ShapeMapHasher(), made);

    // The data as HLRBRep_Hider leaves it at the first edge that a face's edge crosses.
    private static Handle_HLRBRep_Data Crossed(List<IDisposable> made) => Shared("crossed", () =>
    {
        Handle_HLRBRep_Data data = Covering(made).DataStructure();
        data.InitBoundSort(Keep(Keep(Covering(made).ShapeBounds(2), made).MinMax(), made), 1, data.NbEdges());
        for (int face = 1; face <= data.NbFaces(); face++)
            for (data.InitEdge(face, Classifiers(made)); data.MoreEdge(); data.NextEdge())
                for (data.InitInterference(); data.MoreInterference(); data.NextInterference())
                    if (!data.RejectedInterference()) return data;
        throw new InvalidOperationException("No edge of the two boxes crosses a face.");
    }, made);

    private static HLRBRep_EdgeData CrossedEdge(List<IDisposable> made) => Shared("crossed edge", () => Keep(Crossed(made).EDataArray(), made).Value(Crossed(made).Edge()), made);

    private static NCollection_List_HLRAlgo_Interference Crossings(List<IDisposable> made) => Shared("crossings", () =>
    {
        var list = new NCollection_List_HLRAlgo_Interference();
        list.Append(Crossed(made).Interference());
        return list;
    }, made);

    private static HLRBRep_EdgeInterferenceTool EdgeTool(List<IDisposable> made) => Shared("edge tool", () =>
    {
        var tool = new HLRBRep_EdgeInterferenceTool(Crossed(made));
        tool.LoadEdge();
        return tool;
    }, made);

    private static HLRBRep_VertexList Vertices(bool interference, List<IDisposable> made) => Shared("vertices " + interference, () =>
    {
        EdgeTool(made).InitVertices();
        var list = new HLRBRep_VertexList(EdgeTool(made), Keep(NCollection_TListIterator_HLRAlgo_Interference_.Create(Crossings(made)), made));
        while (interference && list.More() && !list.IsInterference()) list.Next();
        return list;
    }, made);

    private static Handle_HLRBRep_PolyAlgo Faceted(List<IDisposable> made) => Shared("faceted", () =>
    {
        var algorithm = Handle_HLRBRep_PolyAlgo.Create();
        foreach (var shape in new[] { Keep(Keep(new BRepPrimAPI_MakeBox(10, 10, 10), made).Shape(), made), Keep(Keep(new BRepPrimAPI_MakeBox(P(-8, -8, -8, made), 10, 10, 6), made).Shape(), made) })
        {
            Keep(Handle_BRepMesh_IncrementalMesh.Create(shape, 1), made);
            algorithm.Load(shape);
        }
        algorithm.Projector(View(true, made));
        algorithm.Update();
        return algorithm;
    }, made);

    private static Handle_HLRAlgo_PolyShellData FacetedShell(List<IDisposable> made) => Shared("faceted shell", () => Keep(Keep(Faceted(made).Algo(), made).PolyShell(), made).Value(1), made);

    private static HLRAlgo_EdgeStatus HalfHidden(List<IDisposable> made) => Shared("half hidden", () =>
    {
        var status = new HLRAlgo_EdgeStatus(0, 0, 1, 0);
        status.Hide(0.25, 0, 0.5, 0, false, false);
        return status;
    }, made);

    private static string SeenKind(string call) => call switch
    {
        "Circle" => "circle", "Ellipse" => "ellipse", "Degree" or "NbPoles" or "NbKnots" or "Poles" or "PolesAndWeights" or "Knots" or "Multiplicities" or "BSpline" => "spline",
        "Curvature" or "CentreOfCurvature" or "Normal" or "Period" => "circle", _ => "line",
    };

    private static IDisposable? HiddenReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "HLRAlgo_EdgeIterator":
                var iterator = Keep(new HLRAlgo_EdgeIterator(), made);
                iterator.InitHidden(HalfHidden(made));
                iterator.InitVisible(HalfHidden(made));
                return iterator;
            case "HLRAlgo_Projector": return new HLRAlgo_Projector(Keep(new gp_Ax2(P(0, 0, 0, made), Up(made)), made), 100);
            case "HLRBRep_CInter": return new HLRBRep_CInter();
            case "HLRBRep_Curve": return SeenCurve(SeenKind(call), false, made);
            case "HLRBRep_EdgeBuilder":
                var builder = Keep(new HLRBRep_EdgeBuilder(Vertices(false, made)), made);
                builder.Builds(TopAbs_State.TopAbs_IN);
                if (!builder.MoreEdges()) builder.Builds(TopAbs_State.TopAbs_OUT);
                return builder;
            case "HLRBRep_EdgeInterferenceTool": return EdgeTool(made);
            case "HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter":
                var exact = Keep(HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter.Create(SeenCurve("line", false, made), SeenCurve("line", true, made), 1e-7), made);
                exact.Perform(4.9, 4.9, 0, 0, 10, 10);
                return exact;
            case "HLRBRep_FaceData":
                var face = Keep(new HLRBRep_FaceData(), made);
                face.Set(TopoDSFunctions.Face(Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made)), TopAbs_Orientation.TopAbs_FORWARD, true, 1);
                if (call != "SetWire") face.SetWire(1, 1);
                return face;
            case "HLRBRep_Hider":
                Crossed(made);
                return new HLRBRep_Hider(Crossed(made));
            case "HLRBRep_IntConicCurveOfCInter": return new HLRBRep_IntConicCurveOfCInter();
            case "HLRBRep_InterCSurf": return new HLRBRep_InterCSurf();
            case "HLRBRep_Intersector":
                var intersector = Keep(new HLRBRep_Intersector(), made);
                intersector.Load(SeenSurface("plane", made));
                if (call == "Segment") intersector.SimulateOnePoint(CrossedEdge(made), 0, CrossedEdge(made), 0);
                if (call is "CSPoint" or "CSSegment") intersector.Perform(Keep(new gp_Lin(P(5, 10, 100, made), Keep(new gp_Dir(0, 0, -1), made)), made), 200);
                return intersector;
            case "HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter":
                return HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter.Create(Keep(new IntCurve_IConicTool(SeenLine(made)), made), SeenCurve("circle", false, made));
            case "HLRBRep_Surface": return SeenSurface(call == "Axis" ? "revolved" : "plane", made);
            case "HLRBRep_TheCSFunctionOfInterCSurf": return HLRBRep_TheCSFunctionOfInterCSurf.Create(SeenSurface("curved", made), ThroughBox(made));
            case "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter":
                return HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter.Create(SeenCurve("line", false, made), SeenCurve("line", true, made));
            case "HLRBRep_TheExactInterCSurf": return new HLRBRep_TheExactInterCSurf(0, 1.5, 9, SurfaceAlongLine(made), 1e-6);
            case "HLRBRep_TheIntConicCurveOfCInter": return new HLRBRep_TheIntConicCurveOfCInter();
            case "HLRBRep_TheIntPCurvePCurveOfCInter": return new HLRBRep_TheIntPCurvePCurveOfCInter();
            case "HLRBRep_TheInterferenceOfInterCSurf": return new HLRBRep_TheInterferenceOfInterCSurf();
            case "HLRBRep_TheIntersectorOfTheIntConicCurveOfCInter": return new HLRBRep_TheIntersectorOfTheIntConicCurveOfCInter();
            case "HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter": return SeenPolygon(false, made);
            case "HLRBRep_TheQuadCurvExactInterCSurf": return new HLRBRep_TheQuadCurvExactInterCSurf(SeenSurface("curved", made), ThroughBox(made));
            case "HLRBRep_VertexList": return Vertices(call is "Transition" or "BoundaryTransition", made);
            case "HLRTopoBRep_Data":
                var lines = Keep(new HLRTopoBRep_Data(), made);
                var parts = Keep(new NCollection_List_TopoDS_Shape(), made);
                parts.Append(S<TopoDS_Edge>("TopoDS_Edge", made));
                lines.SetAddOutL(S<TopoDS_Face>("TopoDS_Face", made), parts);
                lines.SetAddIntL(S<TopoDS_Face>("TopoDS_Face", made), parts);
                lines.SetAddIsoL(S<TopoDS_Face>("TopoDS_Face", made), parts);
                lines.SetAddSplE(S<TopoDS_Edge>("TopoDS_Edge", made), parts);
                lines.InitVertex(S<TopoDS_Edge>("TopoDS_Edge", made));
                lines.Append(S<TopoDS_Vertex>("TopoDS_Vertex", made), 0.5);
                lines.InitVertex(S<TopoDS_Edge>("TopoDS_Edge", made));
                lines.InitEdge();
                return lines;
            case "Handle_HLRAlgo_PolyAlgo":
                var facets = Keep(Faceted(made).Algo(), made);
                if (call == "Show") facets.InitShow(); else facets.InitHide();
                return facets;
            case "Handle_HLRAlgo_PolyData": return Keep(FacetedShell(made).PolyData(), made).Value(1);
            case "Handle_HLRAlgo_PolyShellData": return FacetedShell(made);
            case "Handle_HLRAlgo_PolyInternalData": return Handle_HLRAlgo_PolyInternalData.Create(4, 2);
            case "Handle_HLRBRep_Data":
                if (call != "Write") return Crossed(made);
                return Handle_HLRBRep_Data.Create(Crossed(made).NbVertices(), Crossed(made).NbEdges(), Crossed(made).NbFaces());
            case "Handle_HLRBRep_InternalAlgo": return Covering(made).AsHLRBRep_InternalAlgo();
            case "Handle_HLRBRep_PolyAlgo":
                if (call == "Show") Faceted(made).InitShow(); else Faceted(made).InitHide();
                return Faceted(made);
        }
        if (name.StartsWith("Extrema_GFuncExtPC_", StringComparison.Ordinal))
        {
            var distance = Keep(Extrema_GFuncExtPC_void__HLRBRep_CurveTool_Extrema_POnCurv2d_gp_Pnt2d_gp_Vec2d_NCol_e3d474ec258b01bb.Create(Keep(new gp_Pnt2d(4, 3), made), SeenCurve("line", false, made)), made);
            distance.SubIntervalInitialize(0, 10);
            if (call is "Point" or "IsMin" or "SquareDistance" or "GetStateNumber")
            {
                double value = 0, slope = 0;
                distance.Values(4, ref value, ref slope);
                distance.GetStateNumber();
            }
            return distance;
        }
        if (name.StartsWith("Extrema_GenLocateExtPC_", StringComparison.Ordinal))
            return Extrema_GenLocateExtPC_void__HLRBRep_CurveTool_Extrema_POnCurv2d_gp_Pnt2d_Extrema_G_c1a5e03f9ab14d06.Create(Keep(new gp_Pnt2d(4, 3), made), SeenCurve("line", false, made), 3.9, 0, 10, 1e-6);
        if (name.StartsWith("GeomLProp_CLPropsBase_", StringComparison.Ordinal))
            return GeomLProp_CLPropsBase_gp_Pnt2d_gp_Vec2d_gp_Dir2d_constHLRBRep_Curve__LProp_CurveUti_5dfeaeb1ac4029f7.Create(SeenCurve(SeenKind(call), false, made), 1, 2, 1e-7);
        if (name.StartsWith("GeomLProp_SLPropsBase_", StringComparison.Ordinal))
            return GeomLProp_SLPropsBase_void__LProp_SurfaceUtils_ToolAccess_HLRBRep_SLPropsATool__.Create(SeenSurface("curved", made), 1, 0.5, 2, 1e-7);
        return null;
    }

    private static HLRBRep_TheCSFunctionOfInterCSurf SurfaceAlongLine(List<IDisposable> made) => Shared("surface along line", () => HLRBRep_TheCSFunctionOfInterCSurf.Create(SeenSurface("curved", made), ThroughBox(made)), made);

    private static HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter SeenPolygon(bool second, List<IDisposable> made) => Shared("seen polygon " + second, () =>
    {
        HLRBRep_Curve curve = SeenCurve("line", second, made);
        return HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter.Create(curve, 10, Range(curve, made), 1e-3);
    }, made);

    private static object? HiddenArgument(string owner, MethodBase member, ParameterInfo parameter, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        ParameterInfo[] all = member.GetParameters();
        bool hasConic = all.Any(p => p.ParameterType.Name is "gp_Lin2d" or "gp_Circ2d" or "gp_Elips2d" or "gp_Parab2d" or "gp_Hypr2d" or "IntCurve_IConicTool");
        bool second = all.Take(parameter.Position).Any(p => p.ParameterType == t);
        string kind = owner is "HLRBRep_CurveTool" ? SeenKind(call) : "line";
        switch (t.Name)
        {
            case "HLRBRep_Curve": return SeenCurve(kind, second, made);
            case "HLRBRep_Surface": return SeenSurface(owner.StartsWith("GeomLProp_", StringComparison.Ordinal) || owner is "HLRBRep_SLPropsATool" or "HLRBRep_TheQuadCurvExactInterCSurf" ? "curved" : "plane", made);
            case "IntRes2d_Domain":
                if (!hasConic || second) return Range(SeenCurve(kind, second && !hasConic, made), made);
                Type conic = all.First(p => p.ParameterType.Name.StartsWith("gp_", StringComparison.Ordinal) || p.ParameterType.Name == "IntCurve_IConicTool").ParameterType;
                bool closed = conic.Name is "gp_Circ2d" or "gp_Elips2d";
                IntCurve_IConicTool tool = conic.Name == "IntCurve_IConicTool" ? Keep(new IntCurve_IConicTool(SeenLine(made)), made)
                    : Keep((IntCurve_IConicTool)Activator.CreateInstance(typeof(IntCurve_IConicTool), SeenConic(conic, made))!, made);
                return Range(tool, closed ? 0 : -5, closed ? 2 * Math.PI : 5, closed, made);
            case "gp_Lin2d" or "gp_Circ2d" or "gp_Elips2d" or "gp_Parab2d" or "gp_Hypr2d": return SeenConic(t, made);
            case "IntCurve_IConicTool": return new IntCurve_IConicTool(SeenLine(made));
            case "gp_Lin": return ThroughBox(made);
            case "gp_Pnt2d": return new gp_Pnt2d(4, 0);
            case "gp_Dir": return new gp_Dir(1, 0, 0);
            case "HLRAlgo_EdgeStatus": return HalfHidden(made);
            case "HLRBRep_EdgeData": return CrossedEdge(made);
            case "Handle_HLRBRep_Data": return Crossed(made);
            case "HLRAlgo_Interference": return Crossed(made).Interference();
            case "NCollection_List_HLRAlgo_Interference": return Crossings(made);
            case "NCollection_DataMap_TopoDS_Shape_BRepTopAdaptor_Tool_TopTools_ShapeMapHasher": return Classifiers(made);
            case "HLRBRep_VertexList": return Vertices(false, made);
            case "HLRBRep_EdgeInterferenceTool": return EdgeTool(made);
            case "NCollection_TListIterator_HLRAlgo_Interference_": return NCollection_TListIterator_HLRAlgo_Interference_.Create(Crossings(made));
            case "HLRBRep_TheCSFunctionOfInterCSurf": return SurfaceAlongLine(made);
            case "HLRBRep_ThePolygonOfInterCSurf": return new HLRBRep_ThePolygonOfInterCSurf(ThroughBox(made), 0, 40, 10);
            case "HLRBRep_ThePolyhedronOfInterCSurf": return HiddenPolyhedron(made);
            case "HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter": return SeenPolygon(second, made);
            case "Bnd_BoundSortBox":
                var boxes = Keep(new Bnd_BoundSortBox(), made);
                boxes.Initialize(Keep(HiddenPolyhedron(made).Bounding(), made), Keep(HiddenPolyhedron(made).ComponentsBounding(), made));
                return boxes;
            case "NCollection_Array1_gp_Lin":
                var rays = Keep(new NCollection_Array1_gp_Lin(1, 1), made);
                rays.SetValue(1, ThroughBox(made));
                return rays;
            case "math_FunctionSetRoot": return new math_FunctionSetRoot(SurfaceAlongLine(made));
            case "math_VectorBase_double_":
                bool flat = owner.Contains("DistBetween", StringComparison.Ordinal);
                var vector = Keep(new math_VectorBase_double_(1, flat ? 2 : 3), made);
                vector.Init(1);
                return vector;
            case "math_Matrix":
                int size = owner.Contains("DistBetween", StringComparison.Ordinal) ? 2 : 3;
                return new math_Matrix(1, size, 1, size, 0.0);
            case "NCollection_Array1_gp_Pnt2d": return new NCollection_Array1_gp_Pnt2d(1, SeenCurve("spline", false, made).NbPoles());
            case "NCollection_Array1_double":
                if (call is "PolesAndWeights") return new NCollection_Array1_double(1, SeenCurve("spline", false, made).NbPoles());
                if (call is "Intervals") return new NCollection_Array1_double(1, 2);
                break;
            case "TopoDS_Edge": return S<TopoDS_Edge>("TopoDS_Edge", made);
            case "TopoDS_Face": return S<TopoDS_Face>("TopoDS_Face", made);
            case "TopoDS_Vertex": return S<TopoDS_Vertex>("TopoDS_Vertex", made);
            case "HLRAlgo_BiPoint_PointsT": return Keep(new HLRAlgo_BiPoint(0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, false, false, false, false), made).Points();
            case "HLRAlgo_BiPoint_IndicesT": return Keep(new HLRAlgo_BiPoint(0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, false, false, false, false), made).Indices();
        }
        if (t == typeof(nint) && owner == "HLRBRep_Curve") return Extents(name.EndsWith("Min", StringComparison.Ordinal) ? 1e100 : -1e100);
        if (t == typeof(double))
            return name switch
            {
                "theP" when owner == "HLRBRep_Intersector" => 200.0, "theDa1" or "theDb1" or "theDa2" or "theDb2" => 0.0, "theU0" => 3.9, "theUmin" or "LowParameter" or "U1" => 0.0, "theUsup" or "HighParameter" or "U2" => 10.0,
                "TolConf" or "Tol" or "theTolU" or "TolTangency" or "Resolution" or "Tolerance" => 1e-6, "V0" => 0.0, "V1" => 10.0, "p1" => 0.0, "p2" => 1.0,
                "Uo" or "Vo" => 4.9, "UInf" or "VInf" => 0.0, "USup" or "VSup" => 10.0, "U" when owner == "HLRBRep_TheExactInterCSurf" => 0.0, "V" when owner == "HLRBRep_TheExactInterCSurf" => 1.5,
                "W" => 9.0, "u0" => -3.0, "u1" => 3.0, "v0" => -1.5, "v1" => 1.5, "w0" => 0.0, "w1" => 40.0, _ => 0.5,
            };
        if (t == typeof(int))
            return name switch
            {
                "E" => Crossed(made).Edge(), "dv" or "de" or "df" => 0, "Nbp" => 3, "N" => 2, "theNbU" or "NbPnt" => 10, "FI" => 1, "theNA" => 1, "theNB" => 2, "NW" or "WI" or "NE" or "EWI" or "EI" => 1, _ => null,
            };
        return null;
    }

    private static IDisposable SeenConic(Type type, List<IDisposable> made)
    {
        var frame = Keep(new gp_Ax22d(Keep(new gp_Pnt2d(4, 0), made), Keep(new gp_Dir2d(0, 1), made), true), made);
        return Keep<IDisposable>(type.Name switch
        {
            "gp_Circ2d" => new gp_Circ2d(frame, 2),
            "gp_Elips2d" => new gp_Elips2d(frame, 3, 2),
            "gp_Parab2d" => new gp_Parab2d(frame, 1),
            "gp_Hypr2d" => new gp_Hypr2d(frame, 2, 1),
            _ => SeenLine(made),
        }, made);
    }
}
