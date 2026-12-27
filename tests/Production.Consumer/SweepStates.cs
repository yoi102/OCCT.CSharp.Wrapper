// Step 13 of the sweep, second part of the fifth batch (the third is SweepForms.cs): classes whose members need a certain state of the object (an intersection that ran,
// a line with its vertices, a stream that stands at the table to read) or an argument of a certain kind (the conic the member returns).
// As in the rest of step 13, nothing of this counts as valid arguments: a fault is an OCCT precondition.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly HashSet<string> StateTypes = new(StringComparer.Ordinal)
    {
        // Intersections of surfaces and contours
        "IntPatch_Point", "Handle_IntPatch_ALine", "Handle_IntPatch_PointLine", "Handle_IntPatch_RLine", "Handle_IntPatch_WLine", "Handle_IntPatch_GLine", "Handle_IntPatch_Line",
        "IntPatch_TheSOnBounds", "Handle_IntPatch_TheIWLineOfTheIWalking", "IntPatch_HInterTool", "IntPatch_ArcFunction", "IntPatch_Polygo", "IntPatch_PolyLine", "IntPatch_PolyArc",
        "IntPatch_TheSearchInside", "IntPatch_HCurve2dTool", "IntPatch_TheIWalking", "IntPatch_TheSurfFunction", "IntPatch_ImpImpIntersection", "IntPatch_PrmPrmIntersection",
        "IntPatch_Intersection", "IntPatch_TheSegmentOfTheSOnBounds", "IntPatch_ALineToWLine", "IntPatch_LineConstructor",
        "Handle_Contap_TheIWLineOfTheIWalking", "Contap_TheSearch", "Contap_Point", "Contap_HContTool", "Contap_Line", "Contap_ArcFunction", "Contap_HCurve2dTool", "Contap_TheIWalking",
        "Contap_TheSegmentOfTheSearch", "Contap_ContAna", "IntSurf_PathPointTool", "IntSurf_PathPoint", "IntSurf_InteriorPointTool", "GeomInt_WLApprox", "GeomInt_LineTool",
        // Curve tools, blend lines, intersections of 2D curves
        "BRepBlend_HCurveTool", "BRepBlend_HCurve2dTool", "Handle_BRepBlend_Line", "BRepBlend_Extremity", "BRepBlend_BlendTool", "Handle_BRepBlend_AppFunc", "Handle_BRepBlend_AppFuncRoot",
        "Extrema_Curve2dTool", "Geom2dInt_Geom2dCurveTool", "Geom2dInt_TheIntConicCurveOfGInter", "Geom2dInt_IntConicCurveOfGInter", "Geom2dInt_GInter",
        "Geom2dInt_TheIntersectorOfTheIntConicCurveOfGInter", "Geom2dInt_TheIntPCurvePCurveOfGInter", "Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter",
        "Geom2dInt_ExactIntersectionPointOfTheIntPCurvePCurveOfGInter",
        // Units, binary streams
        "Units", "UnitsAPI", "Units_Explorer", "Units_Measurement", "Units_Sentence", "Handle_Units_UnitsSystem", "Handle_Units_UnitsLexicon",
        "BinTools", "BinTools_IStream", "BinTools_ShapeSet", "BinTools_Curve2dSet", "BinTools_CurveSet", "BinTools_SurfaceSet", "BinTools_LocationSet", "BinTools_ShapeReader",
        // Extrema
        "Extrema_ExtElSS", "Extrema_ExtElCS", "Extrema_ExtCC2d", "Extrema_ExtSS", "Extrema_ExtPS", "Extrema_ExtCS", "Extrema_FuncExtSS", "Extrema_FuncExtCS", "Extrema_FuncPSNorm",
        // Forms, fillet data, naming, transfer
        "LocOpe_Prism", "LocOpe_Revol", "LocOpe_LinearForm", "LocOpe_RevolutionForm", "LocOpe_CSIntersector", "LocOpe_FindEdges", "LocOpe_Pipe", "Handle_LocOpe_GluedShape",
        "Handle_LocOpe_GeneratedShape", "Handle_LocOpe_WiresOnShape", "LocOpe_SplitShape", "LocOpe_SplitDrafts", "LocOpe_Gluer", "LocOpe_Generator",
        "ChFiDS_StripeMap", "ChFiDS_CommonPoint", "ChFiDS_Map", "Handle_ChFiDS_SurfData", "Handle_ChFiDS_FilSpine", "Handle_ChFiDS_ChamfSpine", "Handle_ChFiDS_Spine", "Handle_ChFiDS_Stripe",
        "Handle_TNaming_TranslateTool", "TNaming_Tool", "TNaming_SameShapeIterator", "TNaming_RefShape", "TNaming_NamingTool", "TNaming", "TNaming_IteratorOnShapesSet", "TNaming_Localizer", "TNaming_Identifier",
        "TransferBRep_Reader", "Handle_Transfer_ProcessForTransient", "Handle_Transfer_TransientProcess", "Handle_Transfer_ProcessForFinder", "Handle_Transfer_FinderProcess",
        "Handle_TransferBRep_ShapeBinder", "Transfer_TransferOutput", "Transfer_IteratorOfProcessForTransient", "Transfer_IteratorOfProcessForFinder", "Handle_Transfer_MultipleBinder",
        // Boolean operations of TopOpeBRep
        "TopOpeBRepBuild_ShapeSet", "TopOpeBRepBuild_WireEdgeSet", "TopOpeBRepBuild_ShellFaceSet", "TopOpeBRepBuild_PaveSet", "TopOpeBRepBuild_LoopSet", "TopOpeBRepBuild_VertexInfo",
        "Handle_TopOpeBRepBuild_Loop", "Handle_TopOpeBRepBuild_Pave", "TopOpeBRepBuild_BlockBuilder", "TopOpeBRepBuild_FaceBuilder", "TopOpeBRepBuild_SolidBuilder",
        "TopOpeBRepTool_C2DF", "TopOpeBRepTool_ShapeClassifier", "TopOpeBRepTool_BoxSort", "Handle_TopOpeBRepTool_HBoxTool", "TopOpeBRepTool_CLASSI", "TopOpeBRepTool_REGUW", "TopOpeBRepTool_REGUS",
        "TopOpeBRepDS_CurveIterator", "TopOpeBRepDS_PointIterator", "TopOpeBRepDS_SurfaceIterator", "Handle_TopOpeBRepDS_GapTool",
        "TopOpeBRep_EdgesIntersector", "TopOpeBRep_FaceEdgeIntersector", "TopOpeBRep_ShapeIntersector", "TopOpeBRep_ShapeScanner", "TopOpeBRep_Point2d",
        "TopOpeBRep_WPointInterIterator", "TopOpeBRep_VPointInterIterator", "TopOpeBRep_FacesFiller",
        "TopOpeBRepBuild_Builder", "TopOpeBRepBuild_Builder1", "TopOpeBRepBuild_BuilderON", "TopOpeBRepBuild_Tools", "TopOpeBRepBuild_EdgeBuilder", "TopOpeBRepBuild_LoopClassifier",
        "TopOpeBRepBuild_CompositeClassifier", "TopOpeBRepBuild_ShellFaceClassifier", "TopOpeBRepBuild_WireEdgeClassifier", "TopOpeBRepTool_TOOL", "TopOpeBRepTool_CurveTool", "TopOpeBRepTool_ShapeTool",
        "TopOpeBRepDS_BuildTool", "TopOpeBRepDS_EdgeInterferenceTool", "TopOpeBRepDS_Edge3dInterferenceTool", "TopOpeBRepDS_InterferenceTool", "Handle_TopOpeBRepDS_HDataStructure",
        // Meshing
        "Handle_BRepMesh_SelectorOfDataStructureOfDelaun", "Handle_BRepMesh_MeshTool", "Handle_BRepMesh_VertexTool", "Handle_BRepMesh_ModelBuilder", "IntTools_SurfaceRangeLocalizeData",
    };

    private static bool IsStateType(Type type) => StateTypes.Contains(type.Name) || SolutionTypes.Contains(type.Name) || IsExtremaState(type) || IsBaseType(type);

    private static bool IsCurveTool(string name) =>
        name is "IntPatch_HCurve2dTool" or "Contap_HCurve2dTool" or "BRepBlend_HCurve2dTool" or "BRepBlend_HCurveTool" or "Geom2dInt_Geom2dCurveTool" or "Extrema_Curve2dTool";

    // The method or static Create of that name whose parameters have the arguments' types.
    private static object? Invoke(Type type, object? target, string name, params object[] arguments) =>
        (type.GetMethod(name, BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static, [.. arguments.Select(a => a.GetType())])
         ?? throw new InvalidOperationException($"{type.Name} has no {name}({string.Join(", ", arguments.Select(a => a.GetType().Name))}).")).Invoke(target, arguments);

    private static IDisposable? StateReceiver(Type type, MethodBase member, List<IDisposable> made)
    {
        string name = type.Name, call = member.Name;
        if (IsBaseType(type)) return BaseReceiver(type, call, made); // SweepBases.cs
        if (SolutionTypes.Contains(name)) return SolutionReceiver(type, call, made); // SweepSolutions.cs
        if (Named(type, "IntPatch_") || Named(type, "Handle_IntPatch_") || Named(type, "Contap_") || Named(type, "Handle_Contap_") || Named(type, "IntSurf_")) return PatchReceiver(type, call, made);
        if (Named(type, "LocOpe_") || Named(type, "Handle_LocOpe_")) return FormReceiver(name, call, made);
        if (Named(type, "ChFiDS_") || Named(type, "Handle_ChFiDS_")) return FilletDataReceiver(name, call, made);
        if (Named(type, "TNaming") || Named(type, "Handle_TNaming_")) return NamingReceiver(name, call, made);
        if (name.Contains("Transfer", StringComparison.Ordinal)) return TransferReceiver(name, call, made);
        if (Named(type, "TopOpeBRep") || Named(type, "Handle_TopOpeBRep")) return OperationReceiver(name, call, made);
        if (Named(type, "Extrema_")) return ExtremaReceiver(type, call, made);
        if (Named(type, "BinTools")) return BinaryReceiver(name, member, made);
        switch (name)
        {
            case "Handle_BRepBlend_Line":
                Handle_BRepBlend_Line blend = BlendLine(made);
                if (call == "TransitionOnS") blend.Set(IntSurf_TypeTrans.IntSurf_In);
                else blend.Set(IntSurf_TypeTrans.IntSurf_In, IntSurf_TypeTrans.IntSurf_Out);
                return blend;
            case "BRepBlend_Extremity":
                var extremity = new BRepBlend_Extremity(P(1, 0, 0, made), 1, 0, 1, 1e-3);
                extremity.SetTangent(Keep(new gp_Vec(0, 1, 0), made));
                extremity.AddArc(PlaneArc(made), 0.5, Crossing(made), Crossing(made));
                return extremity;
            case "Handle_BRepBlend_AppFunc" or "Handle_BRepBlend_AppFuncRoot":
                var function = Keep(Handle_BRepBlend_AppFunc.Create(BlendLine(made), (BlendFunc_ConstRad)Blend("BlendFunc_ConstRad", made), 1e-3, 1e-5), made);
                return name == "Handle_BRepBlend_AppFunc" ? function : SceneUpcast(function, function.AsBRepBlend_AppFuncRoot());
            case "Geom2dInt_ExactIntersectionPointOfTheIntPCurvePCurveOfGInter":
                return Geom2dInt_ExactIntersectionPointOfTheIntPCurvePCurveOfGInter.Create(PlaneCurve(true, made), PlaneCurve(false, made), 1e-7);
            case "Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter":
                return new Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter(PlaneCurve(true, made), 10, PlaneDomain(true, made), 1e-7);
            case "Units_Explorer":
                return new Units_Explorer(Keep(Units.DictionaryOfUnits(false), made), "LENGTH");
            case "Units_Measurement":
                return new Units_Measurement(2, "mm");
            case "Handle_Units_UnitsSystem":
                var system = Handle_Units_UnitsSystem.Create();
                system.Specify("LENGTH", "mm");
                if (call is not ("Activate" or "Specify" or "Remove")) system.Activate("LENGTH", "mm");
                return system;
            case "Handle_Units_UnitsLexicon":
                var lexicon = Handle_Units_UnitsLexicon.Create();
                if (call != "Creates") lexicon.Creates(false); // Read again, the dictionary of units never finishes.
                return lexicon;
            case "Handle_BRepMesh_SelectorOfDataStructureOfDelaun":
                return Handle_BRepMesh_SelectorOfDataStructureOfDelaun.Create(Triangles(made));
            case "Handle_BRepMesh_MeshTool":
                return Handle_BRepMesh_MeshTool.Create(Triangles(made));
            case "Handle_BRepMesh_VertexTool":
                var vertices = Handle_BRepMesh_VertexTool.Create(Keep(Handle_NCollection_IncAllocator.Create(), made));
                vertices.SetCellSize(1);
                vertices.SetTolerance(1e-6);
                for (int i = 0; i < 4; i++) vertices.Add(MeshVertex(i % 2 * 10, i / 2 * 10, i + 1, made), false);
                return vertices;
            case "IntTools_SurfaceRangeLocalizeData":
                var ranges = new IntTools_SurfaceRangeLocalizeData(10, 10, 1e-3, 1e-3);
                ranges.SetRangeUGrid(3);
                ranges.SetRangeVGrid(3);
                for (int i = 1; i <= 3; i++)
                {
                    ranges.SetUParam(i, i);
                    ranges.SetVParam(i, i);
                    for (int j = 1; j <= 3; j++) ranges.SetGridPoint(i, j, P(i, j, 0, made));
                }
                ranges.SetFrame(1, 3, 1, 3);
                return ranges;
        }
        return null;
    }

    private static object? StateArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        Type t = parameter.ParameterType;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (IsBaseType(type)) return BaseArgument(type, member, parameter, made);
        if (SolutionTypes.Contains(owner)) return SolutionArgument(type, member, parameter, receiver, made);
        if (t.IsByRef) return owner == "Geom2dInt_ExactIntersectionPointOfTheIntPCurvePCurveOfGInter" ? t == typeof(int).MakeByRefType() ? (object)5 : 0.5 : null;
        if (IsCurveTool(owner) && t.Name is "Handle_Adaptor2d_Curve2d" or "Handle_Adaptor3d_Curve") return CurveAdaptor(t.Name, CurveKind(call), made);
        if (Named(type, "IntPatch_") || Named(type, "Handle_IntPatch_") || Named(type, "Contap_") || Named(type, "Handle_Contap_") || Named(type, "IntSurf_") || Named(type, "GeomInt_"))
            return PatchArgument(type, call, name, t, receiver, made);
        if (Named(type, "Geom2dInt_")) return PlaneArgument(member, parameter, made);
        if (Named(type, "LocOpe_") || Named(type, "Handle_LocOpe_")) return FormArgument(owner, call, name, t, made);
        if (Named(type, "ChFiDS_") || Named(type, "Handle_ChFiDS_")) return FilletDataArgument(owner, call, name, t, made);
        if (Named(type, "TNaming") || Named(type, "Handle_TNaming_")) return NamingArgument(owner, call, name, t, made);
        if (owner.Contains("Transfer", StringComparison.Ordinal)) return TransferArgument(owner, name, t, made);
        if (Named(type, "TopOpeBRep") || Named(type, "Handle_TopOpeBRep")) return OperationArgument(owner, call, name, t, receiver, made);
        if (Named(type, "Extrema_")) return ExtremaArgument(type, name, t, made);
        if (Named(type, "BinTools")) return BinaryArgument(owner, call, name, t, made);
        switch (owner)
        {
            case "BRepBlend_BlendTool": return t.Name == "Handle_Adaptor2d_Curve2d" ? PlaneArc(made) : null;
            case "Handle_BRepBlend_Line": return t == typeof(int) ? name == "ToIndex" ? 2 : 1 : null;
            case "BRepBlend_Extremity": return t == typeof(int) ? 1 : null;
            case "Handle_BRepBlend_AppFunc" or "Handle_BRepBlend_AppFuncRoot":
                int poles = receiver == null ? 1 : Sizes(receiver, "SectionShape", 3)[0], planar = receiver == null ? 1 : (int)receiver.GetType().GetMethod("Nb2dCurves", Type.EmptyTypes)!.Invoke(receiver, null)!;
                return t.Name switch
                {
                    "Blend_AppFunction" => Blend("BlendFunc_ConstRad", made), "math_VectorBase_double_" => BlendSolution(1, made), "Blend_Point" => BlendPoint(1, made),
                    "Double" => name switch { "First" => 0.0, "Last" => 10.0, "Param" => 1.0, _ => null },
                    "NCollection_Array1_gp_Pnt" => Keep(new NCollection_Array1_gp_Pnt(1, poles), made), "NCollection_Array1_gp_Vec" => Keep(new NCollection_Array1_gp_Vec(1, poles), made),
                    "NCollection_Array1_gp_Pnt2d" => Keep(new NCollection_Array1_gp_Pnt2d(1, planar), made), "NCollection_Array1_gp_Vec2d" => Keep(new NCollection_Array1_gp_Vec2d(1, planar), made),
                    "NCollection_Array1_double" => Keep(new NCollection_Array1_double(1, poles), made), _ => null,
                };
            case "Units" or "UnitsAPI" or "Units_Explorer" or "Units_Measurement" or "Units_Sentence" or "Handle_Units_UnitsSystem" or "Handle_Units_UnitsLexicon":
                if (call == "CurrentUnit") UnitsAPI.SetCurrentUnit("LENGTH", "mm");
                if (name == "amode") return false; // Read again, the dictionary of units never finishes (Units_UnitsDictionary::Creates loops until every unit is computed).
                return t.Name switch
                {
                    "String" => name is "aquantity" or "aQuantity" or "aType" ? "LENGTH" : name is "aUnit" or "aunit" or "astring" ? "mm" : null,
                    "Handle_Units_UnitsDictionary" => Units.DictionaryOfUnits(false), "Handle_Units_Lexicon" => Units.LexiconUnits(false), "Units_Measurement" => new Units_Measurement(3, "mm"), _ => null,
                };
            case "Handle_BRepMesh_SelectorOfDataStructureOfDelaun" or "Handle_BRepMesh_MeshTool" or "Handle_BRepMesh_VertexTool" or "Handle_BRepMesh_ModelBuilder" or "IntTools_SurfaceRangeLocalizeData":
                return MeshArgument(name, t, made);
        }
        return null;
    }

    // ---- Intersections of surfaces and contours

    private static Handle_Adaptor3d_Surface Adapt(Handle_Geom_Surface surface, double u, double v, List<IDisposable> made) // On [0, u] x [-v, v].
    {
        var adaptor = Keep(Handle_GeomAdaptor_Surface.Create(surface, 0, u, -v, v), made);
        return Keep(SceneUpcast(adaptor, adaptor.AsAdaptor3d_Surface()), made);
    }

    private static Handle_Adaptor3d_Surface PatchSurface(string kind, List<IDisposable> made)
    {
        gp_Ax3 Frame(double z, double x) => Keep(new gp_Ax3(P(0, 0, z, made), Keep(new gp_Dir(x, 0, 1 - x), made)), made);
        switch (kind)
        {
            case "plane": return BlendPlane(false, made); // z = 0 on [-50, 50] x [-50, 50].
            case "tangent plane":
                var plane = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(Frame(5, 0)), made).AsGeom_Surface(), made), -50, 50, -50, 50), made);
                return Keep(SceneUpcast(plane, plane.AsAdaptor3d_Surface()), made);
            case "sphere": return Adapt(KindSurface("sphere", made), 2 * Math.PI, Math.PI / 2, made);
            case "upper sphere": // The equator is one side of it.
                var upper = Keep(Handle_GeomAdaptor_Surface.Create(KindSurface("sphere", made), 0, 1, 0, 1), made);
                return Keep(SceneUpcast(upper, upper.AsAdaptor3d_Surface()), made);
            case "thin cylinder": // Radius 1 around z: it cuts the sphere of radius 5 in two circles; the crossed one cuts the cylinder of radius 5 in two loops.
                return Adapt(Keep(Keep(Handle_Geom_CylindricalSurface.Create(Frame(0, 0), 1), made).AsGeom_Surface(), made), 2 * Math.PI, 10, made);
            case "crossed cylinder":
                return Adapt(Keep(Keep(Handle_Geom_CylindricalSurface.Create(Frame(0, 1), 3), made).AsGeom_Surface(), made), 2 * Math.PI, 10, made);
            default: return Adapt(KindSurface("cylinder", made), 2 * Math.PI, 10, made);
        }
    }

    private static Handle_Adaptor3d_TopolTool Domain(Handle_Adaptor3d_Surface surface, List<IDisposable> made) => Keep(Handle_Adaptor3d_TopolTool.Create(surface), made);

    private static Handle_Adaptor2d_Curve2d PlaneArc(List<IDisposable> made) => Keep((Handle_Adaptor2d_Curve2d)CurveAdaptor("Handle_Adaptor2d_Curve2d", "line", made), made);

    private static IntSurf_Transition Crossing(List<IDisposable> made) => Keep(new IntSurf_Transition(false, IntSurf_TypeTrans.IntSurf_In), made);

    private static Handle_Adaptor3d_HVertex ArcEnd(List<IDisposable> made) =>
        Keep(Handle_Adaptor3d_HVertex.Create(Keep(new gp_Pnt2d(0, 0), made), TopAbs_Orientation.TopAbs_FORWARD, 1e-5), made);

    // A vertex of the walking line of the scene, (x, 0, x * x / 10), on an arc and at a vertex of both surfaces.
    private static IntPatch_Point PatchPoint(double x, List<IDisposable> made)
    {
        var point = Keep(new IntPatch_Point(), made);
        point.SetValue(P(x, 0, x * x / 10, made), 1e-3, false);
        point.SetParameters(x, x * x / 10, x, 0);
        point.SetParameter(x);
        foreach (bool first in (bool[])[true, false])
        {
            point.SetVertex(first, ArcEnd(made));
            point.SetArc(first, PlaneArc(made), 0, Crossing(made), Crossing(made));
        }
        return point;
    }

    private static Handle_IntPatch_WLine WalkingLine(bool touching, List<IDisposable> made)
    {
        Handle_IntSurf_LineOn2S points = S<Handle_IntSurf_LineOn2S>("Handle_IntSurf_LineOn2S", made);
        var line = Keep(touching ? Handle_IntPatch_WLine.Create(points, true, IntSurf_Situation.IntSurf_Inside, IntSurf_Situation.IntSurf_Outside)
                                 : Handle_IntPatch_WLine.Create(points, false, IntSurf_TypeTrans.IntSurf_In, IntSurf_TypeTrans.IntSurf_Out), made);
        line.AddVertex(PatchPoint(1, made));
        line.AddVertex(PatchPoint(10, made));
        line.SetFirstPoint(1);
        line.SetLastPoint(2);
        return line;
    }

    private static Handle_IntPatch_RLine RestrictionLine(List<IDisposable> made)
    {
        var line = Keep(Handle_IntPatch_RLine.Create(false, IntSurf_TypeTrans.IntSurf_In, IntSurf_TypeTrans.IntSurf_Out), made);
        line.Add(S<Handle_IntSurf_LineOn2S>("Handle_IntSurf_LineOn2S", made));
        line.AddVertex(PatchPoint(1, made));
        line.AddVertex(PatchPoint(10, made));
        line.SetFirstPoint(1);
        line.SetLastPoint(2);
        return line;
    }

    // The upper curve of the cylinder of radius 1 on the sphere of radius 2: z * z = 3.
    private static Handle_IntPatch_ALine AnalyticLine(List<IDisposable> made)
    {
        var curve = Keep(new IntAna_Curve(), made);
        curve.SetCylinderQuadValues(Keep(new gp_Cylinder(Keep(new gp_Ax3(), made), 1), made), 1, 1, 1, 0, 0, 0, 0, 0, 0, -4, 1e-7, 0, 2 * Math.PI, false, true);
        var line = Keep(Handle_IntPatch_ALine.Create(curve, false, IntSurf_TypeTrans.IntSurf_In, IntSurf_TypeTrans.IntSurf_Out), made);
        foreach (double angle in (double[])[0, 2 * Math.PI])
        {
            var point = Keep(new IntPatch_Point(), made);
            point.SetValue(P(1, 0, Math.Sqrt(3), made), 1e-3, false);
            point.SetParameters(angle, Math.Sqrt(3), angle, Math.PI / 3);
            point.SetParameter(angle);
            line.AddVertex(point);
        }
        line.SetFirstPoint(1);
        line.SetLastPoint(2);
        return line;
    }

    private static Handle_IntPatch_GLine ConicLine(string call, List<IDisposable> made)
    {
        gp_Ax2 axes = Keep(new gp_Ax2(), made);
        const IntSurf_TypeTrans enters = IntSurf_TypeTrans.IntSurf_In, leaves = IntSurf_TypeTrans.IntSurf_Out;
        var line = Keep(call switch
        {
            "Parabola" => Handle_IntPatch_GLine.Create(Keep(new gp_Parab(axes, 1), made), false, enters, leaves),
            "Hyperbola" => Handle_IntPatch_GLine.Create(Keep(new gp_Hypr(axes, 2, 1), made), false, enters, leaves),
            "Ellipse" => Handle_IntPatch_GLine.Create(Keep(new gp_Elips(axes, 6, 3), made), false, enters, leaves),
            "Circle" => Handle_IntPatch_GLine.Create(Keep(new gp_Circ(axes, 5), made), false, enters, leaves),
            _ => Handle_IntPatch_GLine.Create(Keep(new gp_Lin(), made), false, enters, leaves),
        }, made);
        line.AddVertex(PatchPoint(1, made));
        line.AddVertex(PatchPoint(10, made));
        line.SetFirstPoint(1);
        line.SetLastPoint(2);
        return line;
    }

    private static IntSurf_PathPoint PathPoint(double x, List<IDisposable> made)
    {
        var point = Keep(new IntSurf_PathPoint(P(x, 0, 0, made), x, 0), made);
        point.AddUV(x, 1);
        point.SetDirections(Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Dir2d(0, 1), made));
        point.SetTangency(false);
        return point;
    }

    private static IntSurf_InteriorPoint InsidePoint(List<IDisposable> made) // On the circle of radius 5 in z = 0.
        => Keep(new IntSurf_InteriorPoint(P(5, 0, 0, made), 5, 0, Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec2d(0, 1), made)), made);

    // The plane z = 0 (or the side of the sphere) as the function of a quadric or of a direction.
    private static IDisposable SurfaceFunction(bool contour, List<IDisposable> made)
    {
        if (contour)
        {
            var outline = Keep(new Contap_SurfFunction(), made);
            outline.Set(PatchSurface("sphere", made));
            outline.Set(Keep(new gp_Dir(0, 0, 1), made));
            outline.Set(1e-7);
            return outline;
        }
        var function = Keep(IntPatch_TheSurfFunction.Create(PatchSurface("plane", made), Keep(new IntSurf_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made)), made)), made);
        function.Set(1e-7);
        return function;
    }

    private static IDisposable BoundaryFunction(bool contour, List<IDisposable> made)
    {
        if (contour)
        {
            var outline = Keep(new Contap_ArcFunction(), made);
            outline.Set(PatchSurface("upper sphere", made));
            outline.Set(Keep(new gp_Dir(0, 0, 1), made));
            outline.Set(PlaneArc(made));
            return outline;
        }
        var function = Keep(new IntPatch_ArcFunction(), made);
        function.Set(PatchSurface("plane", made));
        function.SetQuadric(Keep(new IntSurf_Quadric(Keep(new gp_Pln(P(50, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made)), made)); // One side of the plane's domain lies in it.
        function.Set(PlaneArc(made));
        return function;
    }

    private static IDisposable? PatchReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        bool contour = name.Contains("Contap_", StringComparison.Ordinal), situation = call.StartsWith("Situation", StringComparison.Ordinal);
        switch (name)
        {
            case "IntPatch_Point": return PatchPoint(1, made);
            case "Handle_IntPatch_WLine": return WalkingLine(situation, made);
            case "Handle_IntPatch_RLine": return RestrictionLine(made);
            case "Handle_IntPatch_ALine": return AnalyticLine(made);
            case "Handle_IntPatch_GLine": return ConicLine(call, made);
            case "Handle_IntPatch_PointLine": Handle_IntPatch_WLine points = WalkingLine(situation, made); return SceneUpcast(points, points.AsIntPatch_PointLine());
            case "Handle_IntPatch_Line": Handle_IntPatch_WLine line = WalkingLine(situation, made); return SceneUpcast(line, line.AsIntPatch_Line());
            case "IntSurf_PathPoint": return PathPoint(5, made);
            case "Contap_Point":
                var point = new Contap_Point(P(5, 0, 0, made), 0, 0);
                point.SetVertex(ArcEnd(made));
                point.SetArc(PlaneArc(made), 0, Crossing(made), Crossing(made));
                return point;
            case "Contap_Line":
                var outline = new Contap_Line();
                if (call == "Arc") outline.SetValue(PlaneArc(made));
                else outline.SetLineOn2S(S<Handle_IntSurf_LineOn2S>("Handle_IntSurf_LineOn2S", made));
                outline.Add(Keep(new Contap_Point(P(5, 0, 0, made), 0, 0), made));
                return outline;
            case "Contap_ContAna":
                var analytic = new Contap_ContAna();
                analytic.Perform(Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made), Keep(new gp_Dir(0, 0, 1), made));
                return analytic;
            case "Handle_IntPatch_TheIWLineOfTheIWalking" or "Handle_Contap_TheIWLineOfTheIWalking":
                var walked = (IDisposable)type.GetMethod("Create", Type.EmptyTypes)!.Invoke(null, null)!;
                for (int i = 1; i <= 3; i++)
                {
                    var on = Keep(new IntSurf_PntOn2S(), made);
                    on.SetValue(P(i, 0, 0, made), i, 0, i, 0);
                    Invoke(type, walked, "AddPoint", on);
                }
                Invoke(type, walked, "AddStatusFirst", false, true, 1, PathPoint(1, made));
                Invoke(type, walked, "AddStatusLast", true, 2, PathPoint(3, made));
                Invoke(type, walked, "AddIndexPassing", 1);
                return walked;
            case "IntPatch_ArcFunction" or "Contap_ArcFunction":
                IDisposable boundary = BoundaryFunction(contour, made);
                if (call == "Valpoint")
                {
                    object?[] value = [0.5, 0.0];
                    type.GetMethod("Value", [typeof(double), typeof(double).MakeByRefType()])!.Invoke(boundary, value);
                    Invoke(type, boundary, "GetStateNumber");
                }
                return boundary;
            case "IntPatch_TheSurfFunction":
                var surface = (IntPatch_TheSurfFunction)SurfaceFunction(false, made);
                surface.Values(Vector(made, 5, 0), Vector(made, 0), Keep(new math_Matrix(1, 1, 1, 2, 0.0), made));
                surface.IsTangent();
                return surface;
            case "IntPatch_Polygo" or "IntPatch_PolyLine":
                var polygon = new IntPatch_PolyLine(0.01);
                if (call != "SetRLine") polygon.SetWLine(true, WalkingLine(false, made));
                return polygon;
            case "IntPatch_PolyArc": return new IntPatch_PolyArc(PlaneArc(made), 5, 0, 1, UnitBox(made));
            case "IntPatch_TheSearchInside":
                var inside = new IntPatch_TheSearchInside();
                if (call != "Perform") inside.Perform((IntPatch_TheSurfFunction)SurfaceFunction(false, made), PatchSurface("plane", made), Domain(PatchSurface("plane", made), made), 1e-6);
                return inside;
            case "IntPatch_TheSOnBounds":
                var bounds = new IntPatch_TheSOnBounds();
                if (call != "Perform") bounds.Perform((IntPatch_ArcFunction)BoundaryFunction(false, made), Domain(PatchSurface("plane", made), made), 1e-6, 1e-6);
                return bounds;
            case "Contap_TheSearch":
                var search = new Contap_TheSearch();
                if (call != "Perform") search.Perform((Contap_ArcFunction)BoundaryFunction(true, made), Domain(PatchSurface("upper sphere", made), made), 1e-6, 1e-6);
                return search;
            case "IntPatch_TheIWalking":
                var walking = new IntPatch_TheIWalking(1e-6, 0.1, 0.01);
                // Without inner points, OCCT does not put the unused first elements of its arrays, then writes behind their ends; the other form puts them.
                if (call == "Perform") walking.Perform(Keep(new NCollection_Sequence_IntSurf_PathPoint(), made), Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made), (IntPatch_TheSurfFunction)SurfaceFunction(false, made), PatchSurface("plane", made));
                else walking.Perform(Keep(new NCollection_Sequence_IntSurf_PathPoint(), made), InsidePoints(made), (IntPatch_TheSurfFunction)SurfaceFunction(false, made), PatchSurface("plane", made));
                return walking;
            case "Contap_TheIWalking":
                var along = new Contap_TheIWalking(1e-6, 0.1, 0.01);
                along.Perform(Keep(new NCollection_Sequence_IntSurf_PathPoint(), made), Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made), (Contap_SurfFunction)SurfaceFunction(true, made), PatchSurface("sphere", made)); // As above.
                if (call != "Perform") along.Perform(OutlineStarts(made), (Contap_SurfFunction)SurfaceFunction(true, made), PatchSurface("sphere", made));
                return along;
            case "IntPatch_TheSegmentOfTheSOnBounds":
                var segment = new IntPatch_TheSegmentOfTheSOnBounds();
                segment.SetValue(PlaneArc(made));
                foreach (bool first in (bool[])[true, false]) segment.SetLimitPoint(Keep(new IntPatch_ThePathPointOfTheSOnBounds(P(first ? 0 : 1, 0, 0, made), 1e-5, PlaneArc(made), first ? 0 : 1), made), first);
                return segment;
            case "Contap_TheSegmentOfTheSearch":
                var side = new Contap_TheSegmentOfTheSearch();
                side.SetValue(PlaneArc(made));
                foreach (bool first in (bool[])[true, false]) side.SetLimitPoint(Keep(new Contap_ThePathPointOfTheSearch(P(first ? 0 : 1, 0, 0, made), 1e-5, PlaneArc(made), first ? 0 : 1), made), first);
                return side;
            case "IntPatch_ImpImpIntersection" or "IntPatch_Intersection":
                Handle_Adaptor3d_Surface one = PatchSurface(call == "Point" ? "tangent plane" : "plane", made), two = PatchSurface("sphere", made);
                if (name == "IntPatch_Intersection") return new IntPatch_Intersection(one, Domain(one, made), two, Domain(two, made), 1e-5, 1e-5);
                return new IntPatch_ImpImpIntersection(one, Domain(one, made), two, Domain(two, made), 1e-5, 1e-5);
            case "IntPatch_PrmPrmIntersection":
                var general = new IntPatch_PrmPrmIntersection();
                Handle_Adaptor3d_Surface thick = PatchSurface("cylinder", made), crossed = PatchSurface("crossed cylinder", made);
                if (call != "Perform") general.Perform(thick, Domain(thick, made), crossed, Domain(crossed, made), 1e-5, 1e-5, 0.1, 0.1);
                return general;
            case "IntPatch_ALineToWLine":
                return new IntPatch_ALineToWLine(PatchSurface("thin cylinder", made), PatchSurface("sphere", made), 20);
            case "IntPatch_LineConstructor":
                var parts = new IntPatch_LineConstructor(2);
                Handle_Adaptor3d_Surface flat = PatchSurface("plane", made), round = PatchSurface("sphere", made);
                var analysis = Keep(new IntPatch_ImpImpIntersection(flat, Domain(flat, made), round, Domain(round, made), 1e-5, 1e-5), made);
                Handle_IntPatch_Line found = Keep(analysis.Line(1), made);
                var lines = Keep(new NCollection_Sequence_opencascade__handle_IntPatch_Line(), made);
                lines.Append(found);
                parts.Perform(lines, found, flat, Domain(flat, made), round, Domain(round, made), 1e-5);
                return parts;
        }
        return null;
    }

    private static Bnd_Box2d UnitBox(List<IDisposable> made)
    {
        var box = Keep(new Bnd_Box2d(), made);
        box.Update(-1, -1, 2, 2);
        return box;
    }

    private static NCollection_Sequence_IntSurf_InteriorPoint InsidePoints(List<IDisposable> made)
    {
        var points = Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made);
        points.Append(InsidePoint(made));
        return points;
    }

    private static NCollection_Sequence_IntSurf_PathPoint OutlineStarts(List<IDisposable> made) // The equator of the sphere from u = 0.
    {
        var start = Keep(new IntSurf_PathPoint(P(5, 0, 0, made), 0, 0), made);
        start.SetDirections(Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Dir2d(1, 0), made));
        start.SetPassing(false);
        var starts = Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
        starts.Append(start);
        return starts;
    }

    private static object? PatchArgument(Type type, string call, string name, Type t, object? receiver, List<IDisposable> made)
    {
        string owner = type.Name;
        bool contour = owner.Contains("Contap_", StringComparison.Ordinal);
        switch (t.Name)
        {
            case "Handle_Adaptor2d_Curve2d": return PlaneArc(made);
            case "Handle_Adaptor3d_HVertex": return ArcEnd(made);
            case "IntPatch_Point": return PatchPoint(1, made);
            case "IntSurf_PathPoint": return PathPoint(5, made);
            case "IntSurf_InteriorPoint": return InsidePoint(made);
            case "IntSurf_Transition": return Crossing(made);
            case "Handle_IntPatch_WLine": return WalkingLine(false, made);
            case "Handle_IntPatch_RLine": return RestrictionLine(made);
            case "Handle_IntPatch_ALine": return AnalyticLine(made);
            case "Handle_IntPatch_Line": Handle_IntPatch_WLine line = WalkingLine(false, made); return Keep(SceneUpcast(line, line.AsIntPatch_Line()), made);
            case "IntPatch_ArcFunction" or "Contap_ArcFunction": return BoundaryFunction(contour, made);
            case "IntPatch_TheSurfFunction" or "Contap_SurfFunction": return SurfaceFunction(contour, made);
            case "NCollection_Sequence_IntSurf_InteriorPoint": return contour ? Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made) : InsidePoints(made);
            case "NCollection_Sequence_IntSurf_PathPoint": return contour ? OutlineStarts(made) : Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
            case "Bnd_Box2d":
                return UnitBox(made);
            case "Handle_Adaptor3d_Surface":
                if (owner is "IntPatch_TheSearchInside" or "IntPatch_TheIWalking") return PatchSurface("plane", made);
                if (owner == "Contap_TheIWalking") return PatchSurface("sphere", made);
                return owner == "IntPatch_PrmPrmIntersection" ? PatchSurface(name.EndsWith('2') ? "crossed cylinder" : "cylinder", made) : null;
            case "Handle_Adaptor3d_TopolTool":
                if (owner is "IntPatch_TheSearchInside" or "IntPatch_TheSOnBounds") return Domain(PatchSurface("plane", made), made);
                return owner == "Contap_TheSearch" ? Domain(PatchSurface("upper sphere", made), made) : null;
            case "Double":
                return name switch { "UStart" => 5.0, "VStart" => 0.0, "Pfirst" => 0.0, "Plast" => 1.0, "Epsilon" or "TolBoundary" or "TolTangency" => 1e-6, "X" or "U" => 0.5, _ => null };
            case "Int32":
                return name switch { "NbSample" => 5, "HighPoint" => 10, "NbPoints" => 5, "Index" or "theIndex" or "IndexLine" or "LowPoint" or "index" or "I" => call == "Cut" ? 2 : 1, _ => null };
        }
        return null;
    }

    // ---- Intersections of 2D curves: the segment x = 1 from y = -10 to 10, the upper half of the circle of radius 5, or a conic (Conic, ConicDomain)

    private static Handle_Adaptor2d_Curve2d PlaneCurve(bool arc, List<IDisposable> made)
    {
        Handle_Geom2d_Curve line = Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(1, -10), made), Keep(new gp_Dir2d(0, 1), made)), made).AsGeom2d_Curve(), made);
        var curve = Keep(Handle_Geom2dAdaptor_Curve.Create(arc ? KindCurve2d("circle", made) : line, 0, arc ? Math.PI : 20), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor2d_Curve2d()), made);
    }

    private static IntRes2d_Domain PlaneDomain(bool arc, List<IDisposable> made) =>
        Keep(arc ? new IntRes2d_Domain(Keep(new gp_Pnt2d(5, 0), made), 0, 1e-7, Keep(new gp_Pnt2d(-5, 0), made), Math.PI, 1e-7)
                 : new IntRes2d_Domain(Keep(new gp_Pnt2d(1, -10), made), 0, 1e-7, Keep(new gp_Pnt2d(1, 10), made), 20, 1e-7), made);

    private static object? PlaneArgument(MethodBase member, ParameterInfo parameter, List<IDisposable> made)
    {
        string name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        ParameterInfo first = member.GetParameters()[0];
        bool conic = first.ParameterType.Name is "gp_Lin2d" or "gp_Circ2d" or "gp_Elips2d" or "gp_Hypr2d" or "gp_Parab2d", second = name.EndsWith('2') || name == "PCurve";
        switch (t.Name)
        {
            case "gp_Lin2d" or "gp_Circ2d" or "gp_Elips2d" or "gp_Hypr2d" or "gp_Parab2d": return Conic(parameter, made);
            case "IntCurve_IConicTool": return new IntCurve_IConicTool(Keep(new gp_Lin2d(Keep(new gp_Ax2d(), made)), made));
            case "IntRes2d_Domain":
                if (!second && conic) return ConicDomain((IDisposable)Conic(first, made), made);
                if (!second && first.ParameterType.Name == "IntCurve_IConicTool") return ConicDomain(Keep(new gp_Lin2d(Keep(new gp_Ax2d(), made)), made), made);
                return PlaneDomain(!second, made);
            case "Handle_Adaptor2d_Curve2d": return PlaneCurve(!second, made);
            case "Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter": return new Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter(PlaneCurve(!second, made), 10, PlaneDomain(!second, made), 1e-7);
            case "Double": return name is "TolConf" or "Tol" ? 1e-7 : null;
            case "Int32": return name == "NbPnt" ? 10 : null;
        }
        return null;
    }

    // ---- Binary streams

    private static NativeMemoryStream Stream(byte[] bytes, List<IDisposable> made)
    {
        var stream = Keep(new NativeMemoryStream(), made);
        stream.Write(bytes);
        stream.SeekRead(0, SeekOrigin.Begin);
        return stream;
    }

    // The box as BinTools writes it to a file, from the table of that name on ("": from the start).
    private static NativeMemoryStream ShapeTables(string table, List<IDisposable> made)
    {
        string file = Path.Combine(Environment.CurrentDirectory, "workflow-shape.bin");
        BinTools.Write(S<TopoDS_Shape>("TopoDS_Shape", made), file);
        byte[] bytes = File.ReadAllBytes(file), name = System.Text.Encoding.ASCII.GetBytes(table);
        int start = table.Length == 0 ? 0 : table == "Triangulations" ? bytes.AsSpan().LastIndexOf(name) : bytes.AsSpan().IndexOf(name);
        return start < 0 ? throw new InvalidOperationException($"The file has no {table}.") : Stream(bytes[start..], made);
    }

    private static NativeMemoryStream Written(Action<BinTools_OStream> write, List<IDisposable> made)
    {
        var stream = Keep(new NativeMemoryStream(), made);
        write(Keep(BinTools_OStream.Create(stream), made));
        stream.SeekRead(0, SeekOrigin.Begin);
        return stream;
    }

    private static TopLoc_Location Moved(List<IDisposable> made)
    {
        var shift = Keep(new gp_Trsf(), made);
        shift.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
        return Keep(new TopLoc_Location(shift), made);
    }

    private static IDisposable? BinaryReceiver(string name, MethodBase member, List<IDisposable> made)
    {
        string call = member.Name;
        switch (name)
        {
            case "BinTools_IStream":
                string kind = call == "OperatorShiftRight" ? member.GetParameters()[0].ParameterType.Name.TrimEnd('&') : call;
                ulong at = 0;
                var input = BinTools_IStream.Create(Written(output =>
                {
                    if (kind is "gp_Pnt" or "ReadPnt") Keep(output.OperatorShiftLeft(P(1, 2, 3, made)), made);
                    else if (kind == "gp_Trsf") Keep(output.OperatorShiftLeft(Keep(new gp_Trsf(), made)), made);
                    else if (kind is "Double" or "ReadReal") Keep(output.OperatorShiftLeft(1.5), made);
                    else Keep(output.OperatorShiftLeft(7), made);
                    at = output.Position();
                    if (kind == "ReadReference") output.WriteReference(0);
                }, made));
                if (kind == "ReadReference")
                {
                    input.GoTo(at);
                    input.ReadType();
                }
                return input;
            case "BinTools_ShapeSet":
                var shapes = new BinTools_ShapeSet();
                if (!call.StartsWith("Read", StringComparison.Ordinal)) shapes.Add(S<TopoDS_Shape>("TopoDS_Shape", made));
                return shapes;
            case "BinTools_Curve2dSet":
                var curves2d = new BinTools_Curve2dSet();
                if (call != "Read") curves2d.Add(KindCurve2d("circle", made));
                return curves2d;
            case "BinTools_CurveSet":
                var curves = new BinTools_CurveSet();
                if (call != "Read") curves.Add(KindCurve("circle", made));
                return curves;
            case "BinTools_SurfaceSet":
                var surfaces = new BinTools_SurfaceSet();
                if (call != "Read") surfaces.Add(KindSurface("sphere", made));
                return surfaces;
            case "BinTools_LocationSet":
                var locations = new BinTools_LocationSet();
                if (call != "Read") locations.Add(Moved(made));
                return locations;
        }
        return null;
    }

    private static object? BinaryArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        if (t == typeof(int)) return name == "I" ? 1 : name == "NbShapes" ? 1 : null;
        if (t.Name == "TopAbs_ShapeEnum") return TopAbs_ShapeEnum.TopAbs_COMPOUND;
        if (t.Name == "TopoDS_Shape")
            return call == "AddShapes" ? name == "S1" ? Fresh("Compound", made) : S<TopoDS_Shape>("TopoDS_Shape", made)
                : call == "ReadFlagsAndSubs" ? Fresh("Compound", made) : call.StartsWith("Read", StringComparison.Ordinal) ? Keep(new TopoDS_Shape(), made) : null;
        if (t.Name != "NativeMemoryStream") return null;
        switch (owner)
        {
            case "BinTools": return call == "Read" ? ShapeTables("", made) : Stream(new byte[16], made);
            case "BinTools_ShapeReader": // The writer returns text in preview.21 and bytes since D189.
                object written = Keep(new BinTools_ShapeWriter(), made).Write(S<TopoDS_Shape>("TopoDS_Shape", made));
                return Stream(written as byte[] ?? System.Text.Encoding.Latin1.GetBytes((string)written), made);
            case "BinTools_LocationSet": return ShapeTables("Locations", made);
            case "BinTools_Curve2dSet": return call == "Read" ? ShapeTables("Curve2ds", made) : Written(output => BinTools_Curve2dSet.WriteCurve2d(KindCurve2d("circle", made), output), made);
            case "BinTools_CurveSet": return call == "Read" ? ShapeTables("Curves", made) : Written(output => BinTools_CurveSet.WriteCurve(KindCurve("circle", made), output), made);
            case "BinTools_SurfaceSet": return call == "Read" ? ShapeTables("Surfaces", made) : Written(output => BinTools_SurfaceSet.WriteSurface(KindSurface("sphere", made), output), made);
        }
        return call switch // BinTools_ShapeSet
        {
            "ReadGeometry" => ShapeTables("Curve2ds", made), "ReadPolygon3D" => ShapeTables("Polygon3D", made), "ReadPolygonOnTriangulation" => ShapeTables("PolygonOnTriangulations", made),
            "ReadTriangulation" => ShapeTables("Triangulations", made), "ReadFlagsAndSubs" => Stream([1, 0, 0, 1, 0, 0, 0, (byte)'*'], made), "ReadSubs" => Stream("*"u8.ToArray(), made),
            "Read" => ShapeTables("", made), _ => null,
        };
    }
}
