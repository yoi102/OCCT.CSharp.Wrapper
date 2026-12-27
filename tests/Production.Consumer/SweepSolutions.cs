// Step 13 of the sweep, fourth part of the fifth batch: classes whose members need a finished computation, a file that was read or a
// chosen kind of geometry. SweepStates.cs asks here first.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly HashSet<string> SolutionTypes = new(StringComparer.Ordinal)
    {
        // Intersections that walk along two surfaces, and their approximation
        "IntWalk_TheInt2S", "BRepApprox_TheInt2SOfThePrmPrmSvSurfacesOfApprox", "GeomInt_TheInt2SOfThePrmPrmSvSurfacesOfWLApprox", "IntWalk_TheFunctionOfTheInt2S",
        "BRepApprox_TheFunctionOfTheInt2SOfThePrmPrmSvSurfacesOfApprox", "GeomInt_TheFunctionOfTheInt2SOfThePrmPrmSvSurfacesOfWLApprox", "IntWalk_PWalking", "BRepApprox_Approx", "GeomInt_WLApprox",
        "BRepFill_MultiLine", "BRepFill_ComputeCLine", "Approx_FitAndDivide", "Approx_FitAndDivide2d", "AppDef_TheResol", "AppDef_ResConstraintOfTheGradient",
        "AppDef_ResConstraintOfMyGradientOfCompute", "AppDef_ResConstraintOfMyGradientbisOfBSplineCompute", "AppParCurves_MultiBSpCurve", "AdvApprox_SimpleApprox",
        "AppDef_Variational", "Handle_AppDef_LinearCriteria", "Handle_AppDef_SmoothCriterion", "BRepFill_ApproxSeewing",
        // Reading and writing
        "Handle_StepData_StepReaderData", "Handle_FSD_BinaryFile", "StepToTopoDS_TranslateFace", "StepToTopoDS_TranslateEdge", "StepToTopoDS_TranslateEdgeLoop", "StepToTopoDS_TranslatePolyLoop",
        "Handle_STEPControl_ActorRead", "Handle_CDM_Reference", "Handle_IFSelect_Act", "Handle_ShapeProcess_Operator", "Handle_ShapeProcess_UOperator",
        "StepData_StepWriter", "StepData_SelectType", "TopoDSToStep_MakeStepVertex", "TopoDSToStep_MakeStepEdge", "TopoDSToStep_MakeStepWire", "TopoDSToStep_MakeStepFace", "IFGraph_SubPartsIterator", "IGESSolid_TopoBuilder", "Handle_DEXCAF_Provider",
        // Meshes and presentations
        "Handle_IMeshTools_CurveTessellator", "Handle_BRepMesh_CurveTessellator", "Handle_BRepMesh_EdgeTessellationExtractor", "Handle_BRepMesh_EdgeDiscret", "Handle_MeshVS_MeshEntityOwner",
        "HLRBRep_ThePolyhedronOfInterCSurf", "HLRBRep_ThePolyhedronToolOfInterCSurf",
        // Solvers
        "math_GlobOptMin", "math_PSO", "math_GaussMultipleIntegration", "FEmTool_ElementsOfRefMatrix", "CSLib_NormalPolyDef", "CSLib", "BSplSLib",
        // Shapes
        "BRepOffsetAPI_MakeEvolved", "BRepOffsetAPI_DraftAngle", "Handle_Draft_Modification", "BRepOffsetAPI_FindContigousEdges", "Handle_BRepBuilderAPI_Sewing", "BRepPrim_GWedge", "BRepBuilderAPI_MakeEdge",
        "BRep_Builder", "BRep_Tool", "BRepGProp_Vinert", "BRepProj_Projection", "ChFi2d_FilletAlgo", "Draft_VertexInfo", "Handle_BRepTopAdaptor_TopolTool", "Handle_Adaptor3d_TopolTool", "BiTgte_Blend",
        "Handle_BRepFill_NSections", "BRepFill_SectionPlacement",
        // Geometry of a chosen kind
        "GeomAPI_ExtremaCurveSurface", "GeomAPI_IntCS", "GeomAPI_IntSS", "BRepExtrema_ExtCF", "BRepExtrema_ExtCC", "IntAna_QuadQuadGeo", "Handle_GeomPlate_Surface", "Handle_ProjLib_ProjectOnPlane",
        "ProjLib_Projector", "ProjLib_Plane", "Handle_BRepAdaptor_Curve2d", "IntCurveSurface_TheHCurveTool", "Geom2dGcc_Circ2d2TanOnIter", "Geom2dGcc_Circ2d2TanOnGeo", "Geom2dGcc_Circ2dTanOnRad",
        "Geom2dGcc_Lin2d2TanIter", "GccAna_Circ2d2TanOn", "Geom2dHatch_Hatching", "Geom2dHatch_Elements",
        // Others
        "OSD_Path", "WNT_HIDSpaceMouse", "IntPatch_PrmPrmIntersection_T3Bits", "Handle_TDataXtd_Constraint", "OCCTOCAFFunctions",
    };

    private static IDisposable? SolutionReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        if (name.Contains("TheInt2S", StringComparison.Ordinal) && !name.Contains("TheFunctionOf", StringComparison.Ordinal))
            return (IDisposable)(call == "Perform" ? Invoke(type, null, "Create", CrossedPlane(type, false, made), CrossedPlane(type, true, made), 1e-7)
                                                   : Invoke(type, null, "Create", StartOnPlanes(made), CrossedPlane(type, false, made), CrossedPlane(type, true, made), 1e-7))!;
        if (name.Contains("TheFunctionOfTheInt2S", StringComparison.Ordinal)) return CrossingFunction(type, call, made);
        if (Named(type, "TopoDSToStep_")) return (IDisposable)(call == "Value" ? Activator.CreateInstance(type, StepShape(name, made), WritingTool(made), WriteProcess(made)) : Activator.CreateInstance(type))!;
        if (Named(type, "BRepOffsetAPI_") || Named(type, "BRep") || Named(type, "Handle_BRepFill_") || Named(type, "Handle_Draft_") || Named(type, "Draft_") || Named(type, "Handle_BRepBuilderAPI_") || Named(type, "ChFi2d_")
            || Named(type, "Handle_BRepTopAdaptor_") || Named(type, "Handle_Adaptor3d_") || Named(type, "BiTgte_") || Named(type, "Handle_BRepMesh_") || Named(type, "Handle_IMeshTools_")) return SolidReceiver(name, call, made);
        if (Named(type, "Step") || Named(type, "Handle_STEP") || Named(type, "Handle_Step")) return StepReceiver(name, call, made);
        switch (name)
        {
            case "IntWalk_PWalking":
                var walking = IntWalk_PWalking.Create(BlendPlane(false, made), CrossedSurface(made), 1e-7, 1e-7, 0.1, 1);
                if (call is not ("Perform" or "PerformFirstPoint")) walking.Perform(StartOnPlanes(made));
                return walking;
            case "GeomInt_WLApprox": return new GeomInt_WLApprox();
            case "AppParCurves_MultiBSpCurve": return MitredSpline(made);
            case "AppDef_TheResol" or "AppDef_ResConstraintOfTheGradient" or "AppDef_ResConstraintOfMyGradientOfCompute" or "AppDef_ResConstraintOfMyGradientbisOfBSplineCompute":
                ConstructorInfo form = type.GetConstructors().First(c => c.GetParameters().Length == 7);
                return (IDisposable)form.Invoke([.. form.GetParameters().Select(p => ResolutionArgument(p.Name ?? "", p.ParameterType, made)!)]);
            case "Approx_FitAndDivide":
                var fitted = new Approx_FitAndDivide();
                if (call != "Perform") fitted.Perform(Mitre(made));
                return fitted;
            case "Approx_FitAndDivide2d":
                var flat = new Approx_FitAndDivide2d();
                if (call != "Perform") flat.Perform(Mitre(made));
                return flat;
            case "AdvApprox_SimpleApprox": // x^2 on [0, 1].
                var simple = AdvApprox_SimpleApprox.Create(1, 1, GeomAbs_Shape.GeomAbs_C1, 10, 15, Keep(new PLib_JacobiPolynomial(10, GeomAbs_Shape.GeomAbs_C1), made), Squares(made));
                if (call != "Perform") simple.Perform(Integers(made, 1), Reals(made, 1e-3), 0, 1, 10);
                return simple;
            case "Handle_CDM_Reference":
                Handle_CDM_Document from = SavedDocument(made), to = Keep(Application("Handle_CDM_Document", made), made) as Handle_CDM_Document ?? throw new InvalidOperationException("No second document.");
                return from.Reference(from.CreateReference(to));
            case "Handle_IFSelect_Act": return Handle_IFSelect_Act.Create("workflowact", "help", 0); // No function: only Do needs it.
            case "Handle_ShapeProcess_Operator" or "Handle_ShapeProcess_UOperator":
                ShapeProcess_OperLibrary.Init();
                var operation = Keep(Keep(Handle_ShapeProcess_UOperator.Create(0), made).AsShapeProcess_Operator(), made);
                if (!ShapeProcess.FindOperator("DirectFaces", operation)) throw new InvalidOperationException("The library has no DirectFaces.");
                return name == "Handle_ShapeProcess_Operator" ? operation : Handle_ShapeProcess_UOperator.DownCast(operation);
            case "IFGraph_SubPartsIterator":
                var parts = PartsOfModel(made);
                if (call is not ("Start" or "Evaluate" or "GetParts")) parts.Start();
                return parts;
            case "IGESSolid_TopoBuilder": return SolidBuilder(call, made);
            case "Handle_DEXCAF_Provider": return Handle_DEXCAF_Provider.Create(Keep(Keep(Handle_DEXCAF_ConfigurationNode.Create(), made).AsDE_ConfigurationNode(), made));
            case "Handle_MeshVS_MeshEntityOwner":
                return Handle_MeshVS_MeshEntityOwner.Create(Keep(S<Handle_AIS_Shape>("Handle_AIS_Shape", made).AsSelectMgr_SelectableObject(), made), 1, 0, MeshVS_EntityType.MeshVS_ET_Face, 5);
            case "HLRBRep_ThePolyhedronOfInterCSurf": return HiddenPolyhedron(made);
            case "math_GlobOptMin":
                var global = math_GlobOptMin.Create(Bowl(made), Vector(made, -4, -4), Vector(made, 6, 6));
                if (call is not ("Perform" or "SetGlobalParams" or "SetLocalParams")) global.Perform(false);
                return global;
            case "math_PSO": return math_PSO.Create(Bowl(made), Vector(made, -4, -4), Vector(made, 6, 6), Vector(made, 0.1, 0.1));
            case "math_GaussMultipleIntegration": return new math_GaussMultipleIntegration(Bowl(made), Vector(made, 0, 0), Vector(made, 1, 1), Keep(new math_VectorBase_int_(1, 2, 4), made));
            case "FEmTool_ElementsOfRefMatrix": return new FEmTool_ElementsOfRefMatrix(Keep(new PLib_HermitJacobi(7, GeomAbs_Shape.GeomAbs_C1), made), 1);
            case "CSLib_NormalPolyDef": return new CSLib_NormalPolyDef(2, NormalTerms(made));
            case "GeomAPI_ExtremaCurveSurface": return new GeomAPI_ExtremaCurveSurface(LineAt(20, 0, made), KindSurface("sphere", made));
            case "GeomAPI_IntCS": return call == "Segment" ? new GeomAPI_IntCS(LineAt(5, 1, made), KindSurface("cylinder", made)) : new GeomAPI_IntCS(LineAt(1, 0, made), KindSurface("sphere", made));
            case "GeomAPI_IntSS": return new GeomAPI_IntSS(KindSurface("plane", made), CrossedGeometry(made), 1e-7);
            case "IntAna_QuadQuadGeo": return Quadrics(call, made);
            case "Handle_GeomPlate_Surface": return Keep((GeomPlate_BuildPlateSurface)PreparedOther("GeomPlate_BuildPlateSurface", "Surface", made)!, made).Surface();
            case "Handle_ProjLib_ProjectOnPlane":
                var onPlane = Handle_ProjLib_ProjectOnPlane.Create(Keep(new gp_Ax3(), made));
                onPlane.Load((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", CurveKind(call), made), 1e-4);
                return onPlane;
            case "ProjLib_Projector" or "ProjLib_Plane":
                var projector = new ProjLib_Plane(Keep(new gp_Pln(), made));
                switch (CurveKind(call))
                {
                    case "circle": projector.Project(Keep(new gp_Circ(Keep(new gp_Ax2(), made), 5), made)); break;
                    case "ellipse": projector.Project(Keep(new gp_Elips(Keep(new gp_Ax2(), made), 6, 3), made)); break;
                    case "hyperbola": projector.Project(Keep(new gp_Hypr(Keep(new gp_Ax2(), made), 2, 1), made)); break;
                    case "parabola": projector.Project(Keep(new gp_Parab(Keep(new gp_Ax2(), made), 1), made)); break;
                    default: projector.Project(Keep(new gp_Lin(P(0, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made)); break;
                }
                return projector;
            case "Handle_BRepAdaptor_Curve2d":
                Handle_Geom_Surface support = KindSurface("plane", made);
                return Handle_BRepAdaptor_Curve2d.Create(Keep(Keep(new BRepBuilderAPI_MakeEdge(KindCurve2d(CurveKind(call), made), support, 0, 1), made).Edge(), made),
                                                         Keep(Keep(new BRepBuilderAPI_MakeFace(support, -10, 10, -10, 10, 1e-7), made).Face(), made));
            case "Geom2dGcc_Circ2d2TanOnIter":
                return new Geom2dGcc_Circ2d2TanOnIter(Keep(new GccEnt_QualifiedCirc(FlatCircle(false, made), GccEnt_Position.GccEnt_unqualified), made), QualifiedCircle(true, made), FlatLine(5, made), 0, Math.PI, 0, 1e-6);
            case "Geom2dGcc_Circ2d2TanOnGeo":
                return new Geom2dGcc_Circ2d2TanOnGeo(Keep(new GccEnt_QualifiedCirc(FlatCircle(false, made), GccEnt_Position.GccEnt_unqualified), made),
                                                     Keep(new GccEnt_QualifiedCirc(FlatCircle(true, made), GccEnt_Position.GccEnt_unqualified), made), AxisCurve(made), 1e-6);
            case "Geom2dGcc_Circ2dTanOnRad":
                return new Geom2dGcc_Circ2dTanOnRad(Keep(new Geom2dGcc_QualifiedCurve(CircleCurve(false, made), GccEnt_Position.GccEnt_unqualified), made), AxisCurve(made), 3, 1e-6);
            case "Geom2dGcc_Lin2d2TanIter": return new Geom2dGcc_Lin2d2TanIter(QualifiedCircle(false, made), QualifiedCircle(true, made), Math.PI / 2, Math.PI / 2, 1e-6);
            case "Geom2dHatch_Hatching":
                var hatching = new Geom2dHatch_Hatching(AxisCurve(made));
                hatching.AddPoint(HatchPoint(made), 1e-7);
                hatching.AddDomain(Keep(new HatchGen_Domain(), made));
                return hatching;
            case "Geom2dHatch_Elements":
                var elements = new Geom2dHatch_Elements();
                if (call != "Bind") elements.Bind(1, Keep(new Geom2dHatch_Element(AxisCurve(made), TopAbs_Orientation.TopAbs_FORWARD), made));
                elements.InitWires();
                elements.InitEdges();
                return elements;
            case "OSD_Path":
                return new OSD_Path(Text("", made), Text("", made), Text("", made), Text("", made), Text("|one|two|three|", made), Text("name", made), Text(".txt", made));
            case "WNT_HIDSpaceMouse": // A translation report of the device; the class exists in Windows packages only.
                nint report = System.Runtime.InteropServices.Marshal.AllocHGlobal(16); // Never freed, as in Synthesize.
                for (int i = 0; i < 16; i++) System.Runtime.InteropServices.Marshal.WriteByte(report, i, (byte)(i == 0 ? call.Contains("Key", StringComparison.Ordinal) ? 3 : call.Contains("Rotation", StringComparison.Ordinal) ? 2 : 1 : i == 1 ? 1 : 0));
                return (IDisposable)Activator.CreateInstance(type, 0xc62eUL, report, 7UL)!;
            case "IntPatch_PrmPrmIntersection_T3Bits": return Bits(made);
            case "Handle_TDataXtd_Constraint": return Handle_TDataXtd_Constraint.Set(NewLabel(made));
            case "Handle_AppDef_LinearCriteria": return Criteria(call, made);
            case "Handle_AppDef_SmoothCriterion": return SceneUpcast(Criteria(call, made), Criteria(call, made).AsAppDef_SmoothCriterion());
            case "AppDef_Variational":
                var variational = new AppDef_Variational(Keep(new AppDef_MultiLine(Points(10, made)), made), 1, 10, ApproxConstraints(made));
                variational.Approximate();
                return variational;
        }
        return null;
    }

    private static object? SolutionArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        Type t = parameter.ParameterType;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (t.IsByRef) return null;
        if (Named(type, "Step") || Named(type, "Handle_STEP") || Named(type, "Handle_Step")) return StepArgument(owner, call, name, t, made);
        if (owner.Contains("TheInt2S", StringComparison.Ordinal) || owner == "IntWalk_PWalking")
            return t.Name switch
            {
                "NCollection_Array1_double" => StartOnPlanes(made),
                "Handle_Adaptor3d_Surface" or "Handle_BRepAdaptor_Surface" => CrossedPlane(type, name.EndsWith('2'), made),
                "math_FunctionSetRoot" => new math_FunctionSetRoot((math_FunctionSetWithDerivatives)Invoke(receiver!.GetType(), receiver, "Function")!),
                "math_VectorBase_double_" => name switch { "UVap" or "X" => Vector(made, 0, 1, 0), "BornInf" => Vector(made, -50, -50, -50), "BornSup" => Vector(made, 50, 50, 50), _ => Vector(made, 1e-7, 1e-7, 1e-7) },
                "math_Matrix" => Matrix(3, made),
                "Double" => name switch { "TolTangency" or "Epsilon" => 1e-7, "Deflection" => 0.1, "Increment" => 1.0, _ => name.Contains("max", StringComparison.Ordinal) ? 50.0 : name.Contains("min", StringComparison.Ordinal) ? -50.0 : null },
                _ => null,
            };
        if (Named(type, "AppDef_") || Named(type, "Handle_AppDef_")) return CriteriaArgument(owner, name, t, receiver, made) ?? ResolutionArgument(name, t, made);
        if (Named(type, "TopoDSToStep_"))
            return t.Name switch
            {
                "TopoDSToStep_Tool" => WritingTool(made), "Handle_Transfer_FinderProcess" => WriteProcess(made), "StepData_Factors" => new StepData_Factors(), _ => Named(t, "TopoDS_") ? StepShape(owner, made) : null,
            };
        if (Named(type, "Geom2dGcc_") || Named(type, "GccAna_")) return TangencyArgument(owner, name, t, made);
        if (Named(type, "BRepOffsetAPI_") || Named(type, "BRep") && owner is not ("BRepApprox_Approx" or "BRepFill_MultiLine" or "BRepFill_ComputeCLine" or "BRepFill_ApproxSeewing") || Named(type, "Handle_BRepFill_") || Named(type, "Handle_Draft_") || Named(type, "Draft_")
            || Named(type, "Handle_BRepBuilderAPI_") || Named(type, "ChFi2d_") || Named(type, "Handle_BRepTopAdaptor_") || Named(type, "Handle_Adaptor3d_") || Named(type, "BiTgte_") || Named(type, "Handle_BRepMesh_")
            || Named(type, "Handle_IMeshTools_")) return SolidArgument(owner, member, name, t, receiver, made);
        switch (owner)
        {
            case "GeomInt_WLApprox" or "BRepApprox_Approx":
                return t.Name switch
                {
                    "Int32" => name switch { "indicemin" => 1, "indicemax" => 40, _ => null },
                    "Handle_IntPatch_WLine" => Handle_IntPatch_WLine.Create(CapLine(made), false), "Handle_BRepApprox_ApproxLine" => Handle_BRepApprox_ApproxLine.Create(CapLine(made)),
                    "Handle_Adaptor3d_Surface" or "Handle_BRepAdaptor_Surface" => CapSurface(t, name.EndsWith('2'), made), _ => null,
                };
            case "BRepFill_MultiLine" or "BRepFill_ComputeCLine" or "BRepFill_ApproxSeewing" or "Approx_FitAndDivide" or "Approx_FitAndDivide2d":
                return t.Name switch
                {
                    "BRepFill_MultiLine" or "AppCont_Function" => Mitre(made), "TopoDS_Face" => MitredFace(name.EndsWith('2'), made), "TopoDS_Edge" => MitredEdge(name.EndsWith('2'), made), "Handle_Geom2d_Curve" => Bisector(made),
                    "Boolean" when name.StartsWith("Inv", StringComparison.Ordinal) => false, "Int32" => name switch { "degreemin" => 3, "degreemax" => 8, "Index" => 1, _ => null },
                    "Double" => name.StartsWith("Tol", StringComparison.Ordinal) ? 1e-3 : name == "U" ? 2.0 : null, "AppParCurves_Constraint" => AppParCurves_Constraint.AppParCurves_PassPoint, _ => null,
                };
            case "AppParCurves_MultiBSpCurve":
                return name == "CuIndex" ? member.GetParameters().Any(p => p.ParameterType.Name == "gp_Pnt2d") ? 2 : 1 : name == "U" ? 0.5 : null;
            case "AdvApprox_SimpleApprox":
                return t.Name switch { "NCollection_Array1_int" => Integers(made, 1), "NCollection_Array1_double" => Reals(made, 1e-3), "Double" => name == "Last" ? 1.0 : 0.0, "Int32" => name switch { "MaxDegree" or "WorkDegree" => 10, "NbGaussPoints" => 15, _ => 1 }, _ => null };
            case "Handle_FSD_BinaryFile": return t.Name == "NativeMemoryStream" ? Stream(new byte[65536], made) : null;
            case "Handle_IFSelect_Act": return t == typeof(string) ? "workflowact" : null;
            case "IFGraph_SubPartsIterator": return t.Name == "IFGraph_SubPartsIterator" ? PartsOfModel(made) : t == typeof(int) ? 1 : t.Name == "Handle_Standard_Transient" ? ReadRoot(made) : null;
            case "IGESSolid_TopoBuilder": return t.Name == "Handle_IGESData_IGESEntity" ? IgesLine(made) : t == typeof(int) ? name == "vend" ? 2 : 1 : null;
            case "Handle_DEXCAF_Provider":
                return t.Name switch { "TCollection_AsciiString" => Text($"workflow-{Guid.NewGuid():N}.xbf", made), "Handle_TDocStd_Document" => Application("Handle_TDocStd_Document", made), _ => null };
            case "HLRBRep_ThePolyhedronOfInterCSurf" or "HLRBRep_ThePolyhedronToolOfInterCSurf": return t.Name == owner || t.Name == "HLRBRep_ThePolyhedronOfInterCSurf" ? HiddenPolyhedron(made) : t == typeof(int) ? name == "Index2" ? 2 : 1 : null;
            case "math_GlobOptMin" or "math_PSO" or "math_GaussMultipleIntegration":
                return t.Name switch
                {
                    "math_MultipleVarFunction" => Bowl(made), "math_PSOParticlesPool" => new math_PSOParticlesPool(32, 2), "math_VectorBase_int_" => Keep(new math_VectorBase_int_(1, 2, 4), made),
                    "math_VectorBase_double_" => name.Contains("Low", StringComparison.Ordinal) || name.EndsWith('A') ? Vector(made, -4, -4) : name.Contains("Step", StringComparison.Ordinal) ? Vector(made, 0.1, 0.1) : Vector(made, 6, 6),
                    "Double" => name switch { "theC" => 9.0, "theDiscretizationTol" => 1e-2, "theSameTol" => 1e-7, _ => null }, "Int32" => name is "theNbParticles" ? 32 : name == "theNbIter" ? 100 : name == "theIndex" ? 1 : null, _ => null,
                };
            case "FEmTool_ElementsOfRefMatrix": return t.Name == "math_VectorBase_double_" ? name == "X" ? Vector(made, 0.5) : Vector(made, new double[((FEmTool_ElementsOfRefMatrix)receiver!).NbEquations()]) : null;
            case "CSLib_NormalPolyDef": return t.Name == "NCollection_Array1_double" ? NormalTerms(made) : t == typeof(int) ? 2 : t == typeof(double) ? 0.5 : null;
            case "CSLib" or "BSplSLib": return SurfaceLibraryArgument(member, name, t, made);
            case "ProjLib_Projector" or "ProjLib_Plane":
                return t.Name switch
                {
                    "gp_Pln" => new gp_Pln(), "gp_Lin" => new gp_Lin(P(0, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), "gp_Hypr" => new gp_Hypr(Keep(new gp_Ax2(), made), 2, 1), _ => null,
                };
            case "IntCurveSurface_TheHCurveTool": return t.Name == "Handle_Adaptor3d_Curve" ? CurveAdaptor(t.Name, CurveKind(call), made) : null;
            case "GeomAPI_ExtremaCurveSurface" or "GeomAPI_IntCS" or "GeomAPI_IntSS": return t == typeof(int) ? 1 : null;
            case "Geom2dHatch_Hatching" or "Geom2dHatch_Elements":
                return t.Name switch { "Int32" => 1, "HatchGen_PointOnHatching" => HatchPoint(made), "Geom2dHatch_Element" => new Geom2dHatch_Element(AxisCurve(made), TopAbs_Orientation.TopAbs_FORWARD), "Handle_Geom2dAdaptor_Curve" => AxisCurve(made), _ => null };
            case "OSD_Path":
                return t == typeof(int) ? 2 : t.Name == "TCollection_AsciiString" ? Text(call switch { "RelativePath" => name.StartsWith("Dir", StringComparison.Ordinal) ? "/one/two" : "/one/two/three.txt", _ => "two" }, made) : null;
            case "WNT_HIDSpaceMouse": return null;
            case "IntPatch_PrmPrmIntersection_T3Bits": return t == type ? Bits(made) : t == typeof(int) ? name == "size" ? 64 : 1 : null;
            case "Handle_TDataXtd_Constraint":
                return t.Name switch { "Handle_TNaming_NamedShape" => AttributeObject(t, made), "Int32" => 1, "TDataXtd_ConstraintEnum" => TDataXtd_ConstraintEnum.TDataXtd_DISTANCE, _ => null };
            case "OCCTOCAFFunctions": return t.Name == "StdObjMgt_ReadData" ? Zeros(made, true) : null;
        }
        return null;
    }

    private static TCollection_AsciiString Text(string value, List<IDisposable> made) => Keep(new TCollection_AsciiString(value), made);

    // ---- The planes z = 0 and y = 0 on [-50, 50] x [-50, 50]: the x axis is (x, 0) on both

    private static Handle_Geom_Surface CrossedGeometry(List<IDisposable> made) =>
        Keep(Keep(Handle_Geom_Plane.Create(CrossedFrame(made)), made).AsGeom_Surface(), made);

    private static gp_Ax3 CrossedFrame(List<IDisposable> made) => Keep(new gp_Ax3(P(0, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made), Keep(new gp_Dir(1, 0, 0), made)), made);

    private static Handle_Adaptor3d_Surface CrossedSurface(List<IDisposable> made)
    {
        var plane = Keep(Handle_GeomAdaptor_Surface.Create(CrossedGeometry(made), -50, 50, -50, 50), made);
        return Keep(SceneUpcast(plane, plane.AsAdaptor3d_Surface()), made);
    }

    private static object CrossedPlane(Type owner, bool second, List<IDisposable> made)
    {
        if (!Named(owner, "BRepApprox_")) return second ? CrossedSurface(made) : BlendPlane(false, made);
        gp_Pln plane = second ? Keep(new gp_Pln(CrossedFrame(made)), made) : Keep(new gp_Pln(), made);
        return Keep(Handle_BRepAdaptor_Surface.Create(Keep(Keep(new BRepBuilderAPI_MakeFace(plane, -50, 50, -50, 50), made).Face(), made)), made);
    }

    private static NCollection_Array1_double StartOnPlanes(List<IDisposable> made) => Reals(made, 1, 0, 1, 0);

    // The plane z = 3 and the sphere of radius 5 around the origin: their circle has radius 4.
    private static IDisposable CapSurface(Type form, bool second, List<IDisposable> made)
    {
        var builder = second ? new BRepBuilderAPI_MakeFace(Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made)) : new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 3, made), Up(made)), made), -10, 10, -10, 10);
        var surface = Keep(Handle_BRepAdaptor_Surface.Create(Keep(Keep(builder, made).Face(), made)), made);
        return form.Name == "Handle_BRepAdaptor_Surface" ? surface : Keep(SceneUpcast(surface, surface.AsAdaptor3d_Surface()), made);
    }

    private static Handle_IntSurf_LineOn2S CapLine(List<IDisposable> made) // Forty points on it.
    {
        var line = Keep(Handle_IntSurf_LineOn2S.Create(), made);
        for (int i = 0; i < 40; i++)
        {
            double angle = 0.05 * i, x = 4 * Math.Cos(angle), y = 4 * Math.Sin(angle);
            var point = Keep(new IntSurf_PntOn2S(), made);
            point.SetValue(P(x, y, 3, made), x, y, angle, Math.Asin(0.6));
            line.Add(point);
        }
        return line;
    }

    private static IDisposable CrossingFunction(Type type, string call, List<IDisposable> made)
    {
        var function = Keep((IDisposable)Invoke(type, null, "Create", CrossedPlane(type, false, made), CrossedPlane(type, true, made))!, made);
        if (call == "ComputeParameters") return function;
        math_VectorBase_double_ near = Vector(made, 0, 0, 0);
        Invoke(type, function, "ComputeParameters", IntImp_ConstIsoparametric.IntImp_UIsoparametricOnCaro1, StartOnPlanes(made), near, Vector(made, 0, 0, 0), Vector(made, 0, 0, 0), Vector(made, 0, 0, 0));
        Invoke(type, function, "Value", near, Vector(made, 0, 0, 0));
        Invoke(type, function, "Derivatives", near, Matrix(3, made));
        if (call != "IsTangent") type.GetMethod("IsTangent")!.Invoke(function, [near, StartOnPlanes(made), IntImp_ConstIsoparametric.IntImp_UIsoparametricOnCaro1]);
        return function;
    }

    // ---- Two strips of the plane z = 0 along the x and the y axis, mitred on their bisector

    private static TopoDS_Face MitredFace(bool second, List<IDisposable> made) => Shared(second ? "mitred face 2" : "mitred face 1", () =>
    {
        gp_Pln plane = second ? Keep(new gp_Pln(Keep(new gp_Ax3(P(0, 0, 0, made), Keep(new gp_Dir(0, 0, -1), made), Keep(new gp_Dir(0, 1, 0), made)), made)), made) : Keep(new gp_Pln(), made);
        return Keep(new BRepBuilderAPI_MakeFace(plane, 0, 20, 0, 10), made).Face();
    }, made);

    private static TopoDS_Edge MitredEdge(bool second, List<IDisposable> made) => EdgeOf(MitredFace(second, made), made);

    private static Handle_Geom2d_Curve Bisector(List<IDisposable> made)
    {
        Handle_Geom2d_Curve line = Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 1), made)), made).AsGeom2d_Curve(), made);
        return Keep(Keep(Handle_Geom2d_TrimmedCurve.Create(line, 1, 10), made).AsGeom2d_Curve(), made);
    }

    private static BRepFill_MultiLine Mitre(List<IDisposable> made) =>
        Shared("mitre", () => new BRepFill_MultiLine(MitredFace(false, made), MitredFace(true, made), MitredEdge(false, made), MitredEdge(true, made), false, false, Bisector(made)), made);

    // ---- Approximation of ten points of a parabola by one cubic

    private static NCollection_Array1_AppParCurves_MultiPoint MitredPoints(bool flat, List<IDisposable> made)
    {
        var points = Keep(new NCollection_Array1_AppParCurves_MultiPoint(1, 4), made);
        for (int i = 1; i <= 4; i++)
        {
            var space = Keep(new NCollection_Array1_gp_Pnt(1, 1), made);
            space.SetValue(1, P(i, i * i, 0, made));
            var plane = Keep(new NCollection_Array1_gp_Pnt2d(1, 1), made);
            plane.SetValue(1, Keep(new gp_Pnt2d(i, i * i), made));
            points.SetValue(i, Keep(flat ? new AppParCurves_MultiPoint(space, plane) : new AppParCurves_MultiPoint(space), made));
        }
        return points;
    }

    private static AppParCurves_MultiBSpCurve MitredSpline(List<IDisposable> made) => new(MitredPoints(true, made), ApproxKnots(made), ApproxMults(made)); // Curve 1 in space, curve 2 in the plane.

    private static object? ResolutionArgument(string name, Type t, List<IDisposable> made)
    {
        switch (t.Name)
        {
            case "AppDef_MultiLine": return new AppDef_MultiLine(Points(10, made));
            case "AppParCurves_MultiCurve": return new AppParCurves_MultiCurve(MitredPoints(false, made));
            case "Int32": return name switch { "FirstPoint" => 1, "LastPoint" => 10, _ => null };
            case "Handle_NCollection_HArray1_AppParCurves_ConstraintCouple":
                var ends = Keep(Handle_NCollection_HArray1_AppParCurves_ConstraintCouple.Create(1, 2), made);
                ends.SetValue(1, Keep(new AppParCurves_ConstraintCouple(1, AppParCurves_Constraint.AppParCurves_PassPoint), made));
                ends.SetValue(2, Keep(new AppParCurves_ConstraintCouple(10, AppParCurves_Constraint.AppParCurves_PassPoint), made));
                return ends;
            case "math_Matrix": // The cubic Bernstein polynomials (or 0) at the ten parameters.
                var bernstein = Keep(new math_Matrix(1, 10, 1, 4, 0.0), made);
                for (int i = 1; i <= 10 && name == "Bern"; i++)
                {
                    double u = (i - 1) / 9.0, v = 1 - u;
                    double[] row = [v * v * v, 3 * u * v * v, 3 * u * u * v, u * u * u];
                    for (int j = 1; j <= 4; j++) bernstein.SetValueMutable(i, j, row[j - 1]);
                }
                return bernstein;
            case "Double": return name == "Tolerance" ? 1e-10 : null;
            default: return null;
        }
    }

    // ---- The smoothing criteria of ten points on one element of degree 7

    private static Handle_AppDef_LinearCriteria Criteria(string call, List<IDisposable> made) => Shared("criteria", () =>
    {
        var criteria = Handle_AppDef_LinearCriteria.Create(Keep(new AppDef_MultiLine(Points(10, made)), made), 1, 10);
        if (call != "SetCurve") criteria.SetCurve(CriteriaCurve(made));
        criteria.SetParameters(Keep(Handle_NCollection_HArray1_double.Create(Reals(made, [.. Enumerable.Range(0, 10).Select(i => i / 9.0)])), made));
        criteria.SetEstimation(1, 1, 1);
        criteria.SetWeight(1, 1, 0.4, 0.2, 0.4);
        return criteria;
    }, made);

    private static Handle_FEmTool_Curve CriteriaCurve(List<IDisposable> made) => Shared("criteria curve", () =>
    {
        var curve = Handle_FEmTool_Curve.Create(3, 1, Keep(new PLib_HermitJacobi(7, GeomAbs_Shape.GeomAbs_C1), made), 1e-7);
        NCollection_Array1_double knots = Keep(curve.ViewKnots(), made);
        knots.SetValue(1, 0);
        knots.SetValue(2, 1);
        return curve;
    }, made);

    private static object? CriteriaArgument(string owner, string name, Type t, object? receiver, List<IDisposable> made)
    {
        if (owner == "AppDef_Variational")
            return t.Name switch
            {
                "Int32" => name switch { "MaxDegree" => 14, "MaxSegment" => 100, "NbIterations" => 2, _ => null }, "GeomAbs_Shape" => GeomAbs_Shape.GeomAbs_C2, "Boolean" => name == "WithCutting", "Double" => name == "Tolerance" ? 1.0 : null,
                "math_Matrix" => new math_Matrix(1, 1, 1, 10, 0.0), "Handle_NCollection_HArray1_AppParCurves_ConstraintCouple" => ApproxConstraints(made), _ => null,
            };
        if (!owner.StartsWith("Handle_AppDef_", StringComparison.Ordinal)) return null;
        return t.Name switch
        {
            "Handle_FEmTool_Curve" => CriteriaCurve(made), "Int32" => 1, "math_Matrix" => new math_Matrix(1, 8, 1, 8, 0.0), "math_VectorBase_double_" => Vector(made, new double[name == "X" ? 24 : 8]),
            "Handle_NCollection_HArray2_opencascade__handle_NCollection_HArray1_int" => Criteria("", made).AssemblyTable(), _ => null,
        };
    }

    private static AdvApprox_EvaluatorFunction Squares(List<IDisposable> made) => Keep(new AdvApproxEvaluator((range, t, derivative, result) =>
    {
        result[0] = derivative == 0 ? t * t : derivative == 1 ? 2 * t : 2;
        return 0;
    }), made);

    // ---- Circles of radius 2 around (0, 0) and (10, 0), the lines x = 2, 5 and 8, and the x axis

    private static gp_Circ2d FlatCircle(bool second, List<IDisposable> made) =>
        Keep(new gp_Circ2d(Keep(new gp_Ax2d(Keep(new gp_Pnt2d(second ? 10 : 0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made), 2), made);

    private static gp_Lin2d FlatLine(double x, List<IDisposable> made) => Keep(new gp_Lin2d(Keep(new gp_Pnt2d(x, 0), made), Keep(new gp_Dir2d(0, 1), made)), made);

    private static Handle_Geom2dAdaptor_Curve CircleCurve(bool second, List<IDisposable> made) =>
        Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(Keep(Handle_Geom2d_Circle.Create(FlatCircle(second, made)), made).AsGeom2d_Curve(), made)), made);

    private static Handle_Geom2dAdaptor_Curve AxisCurve(List<IDisposable> made) => Keep(Handle_Geom2dAdaptor_Curve.Create(KindCurve2d("line", made), -50, 50), made);

    private static Geom2dGcc_QCurve QualifiedCircle(bool second, List<IDisposable> made) => Keep(new Geom2dGcc_QCurve(CircleCurve(second, made), GccEnt_Position.GccEnt_unqualified), made);

    private static object? TangencyArgument(string owner, string name, Type t, List<IDisposable> made)
    {
        bool second = name.EndsWith('2'), iterated = owner == "Geom2dGcc_Circ2d2TanOnIter", tangent = owner == "Geom2dGcc_Lin2d2TanIter";
        const GccEnt_Position any = GccEnt_Position.GccEnt_unqualified;
        switch (t.Name)
        {
            case "Int32": return 1;
            case "GccEnt_QualifiedCirc": return new GccEnt_QualifiedCirc(FlatCircle(second, made), any);
            case "GccEnt_QualifiedLin": return new GccEnt_QualifiedLin(FlatLine(second ? 8 : 2, made), any);
            case "Geom2dGcc_QCurve": return QualifiedCircle(second, made);
            case "Geom2dGcc_QualifiedCurve": return new Geom2dGcc_QualifiedCurve(CircleCurve(second, made), any);
            case "gp_Pnt2d": return new gp_Pnt2d(second || tangent ? 8 : 2, 0);
            case "gp_Circ2d": return new gp_Circ2d(Keep(new gp_Ax2d(Keep(new gp_Pnt2d(5, 5), made), Keep(new gp_Dir2d(1, 0), made)), made), 5); // Through (5, 0).
            case "gp_Lin2d": return iterated ? FlatLine(5, made) : new gp_Lin2d(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made));
            case "Handle_Geom2dAdaptor_Curve":
                return iterated ? Handle_Geom2dAdaptor_Curve.Create(Keep(Keep(Handle_Geom2d_Line.Create(FlatLine(5, made)), made).AsGeom2d_Curve(), made), -50, 50) : AxisCurve(made);
            case "Double": return name switch { "Param1" => tangent ? Math.PI / 2 : 0.0, "Param2" => tangent ? Math.PI / 2 : Math.PI, "Param3" or "ParamOn" => 0.0, "Tolerance" or "Tolang" => 1e-6, "Radius" => 3.0, _ => null };
            default: return null;
        }
    }

    private static HatchGen_PointOnHatching HatchPoint(List<IDisposable> made)
    {
        var point = Keep(new HatchGen_PointOnHatching(), made);
        point.SetParameter(1);
        return point;
    }

    private static Handle_Geom_Curve LineAt(double x, double z, List<IDisposable> made) => // Along y, or with z along z.
        Keep(Keep(Handle_Geom_Line.Create(P(x, 0, 0, made), Keep(new gp_Dir(0, 1 - z, z), made)), made).AsGeom_Curve(), made);

    private static IntAna_QuadQuadGeo Quadrics(string call, List<IDisposable> made)
    {
        gp_Pln Plane(double at, double x, double z) => Keep(new gp_Pln(P(at, 0, 0, made), Keep(new gp_Dir(x, 0, z), made)), made);
        gp_Ax3 axis = Keep(new gp_Ax3(), made);
        return CurveKind(call) switch
        {
            "ellipse" => new IntAna_QuadQuadGeo(Plane(0, 1, 1), Keep(new gp_Cylinder(axis, 5), made), 1e-7, 1e-7),
            "hyperbola" => new IntAna_QuadQuadGeo(Plane(1, 1, 0), Keep(new gp_Cone(axis, Math.PI / 4, 5), made), 1e-7, 1e-7),
            "parabola" => new IntAna_QuadQuadGeo(Plane(1, 1, 1), Keep(new gp_Cone(axis, Math.PI / 4, 5), made), 1e-7, 1e-7),
            _ => new IntAna_QuadQuadGeo(Plane(0, 0, 1), Plane(0, 1, 0), 1e-7, 1e-7),
        };
    }

    // ---- Libraries on arrays

    private static NCollection_Array1_double NormalTerms(List<IDisposable> made)
    {
        var terms = Keep(new NCollection_Array1_double(0, 2), made);
        for (int i = 0; i <= 2; i++) terms.SetValue(i, i + 1);
        return terms;
    }

    private static object? SurfaceLibraryArgument(MethodBase member, string name, Type t, List<IDisposable> made)
    {
        string call = member.Name;
        bool rational = member.GetParameters().Any(p => p.Name == "Weights");
        switch (t.Name)
        {
            case "NCollection_Array2_gp_Vec": // Derivatives 0 to 3 of x = u, y = v, z = u v.
                var derivatives = Keep(new NCollection_Array2_gp_Vec(0, 3, 0, 3), made);
                for (int i = 0; i <= 3; i++)
                    for (int j = 0; j <= 3; j++) derivatives.SetValue(i, j, Keep(new gp_Vec(i == 1 && j == 0 ? 1 : 0, j == 1 && i == 0 ? 1 : 0, i <= 1 && j <= 1 ? 1 : 0), made));
                return derivatives;
            case "Int32": return name switch { "theNu" or "theNv" or "theMaxOrder" or "UDegree" or "VDegree" => 1, "theIduref" or "theIdvref" => 0, _ => null };
            case "Double": return name switch { "theMagTol" => 1e-9, "theU" or "theV" => 0.5, "theUmin" or "theVmin" => 0.0, "theUmax" or "theVmax" => 1.0, _ => null };
            case "NCollection_Array2_gp_Pnt": return call == "Interpolate" ? Grid(2, 2, made) : call is "GetPoles" or "SetPoles" ? Grid(3, 3, made) : null;
            case "NCollection_Array2_double": return call == "Interpolate" ? GridWeights(2, 2, made) : call is "GetPoles" or "SetPoles" ? GridWeights(3, 3, made) : null;
            case "NCollection_Array1_double":
                if (call is "GetPoles" or "SetPoles") return Reals(made, [.. Enumerable.Repeat(1.0, rational ? 36 : 27)]);
                return call == "Interpolate" ? name.Contains("Flat", StringComparison.Ordinal) ? Reals(made, 0, 0, 1, 1) : Reals(made, 0, 1) : null;
            default: return null;
        }
    }

    private static IntPatch_PrmPrmIntersection_T3Bits Bits(List<IDisposable> made)
    {
        var bits = Keep(new IntPatch_PrmPrmIntersection_T3Bits(64), made);
        bits.Add(1);
        return bits;
    }

    private static HLRBRep_ThePolyhedronOfInterCSurf HiddenPolyhedron(List<IDisposable> made)
    {
        var surface = Keep(new HLRBRep_Surface(), made);
        surface.Surface(KindFace("sphere", made));
        return Shared("hidden polyhedron", () => HLRBRep_ThePolyhedronOfInterCSurf.Create(surface, 5, 5, 0, 0, 1, 1), made);
    }

    // ---- Solids and their parts

    private static TopoDS_Face SideFace(List<IDisposable> made) => Shared("side face", () => (TopoDS_Face)Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made), made); // x = 0

    private static TopoDS_Face Square(double x, double angle, List<IDisposable> made) // 10 x 10, with one side on the y axis (shifted by x).
    {
        var axes = Keep(new gp_Ax3(P(x, 0, 0, made), Keep(new gp_Dir(-Math.Sin(angle), 0, Math.Cos(angle)), made), Keep(new gp_Dir(Math.Cos(angle), 0, Math.Sin(angle)), made)), made);
        return Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(axes), made), 0, 10, 0, 10), made).Face(), made);
    }

    private static TopoDS_Edge RightAngle(bool second, List<IDisposable> made) =>
        Shared(second ? "right angle 2" : "right angle 1", () => second ? StraightEdge(P(0, 0, 0, made), P(0, 10, 0, made), made) : StraightEdge(P(10, 0, 0, made), P(0, 0, 0, made), made), made);

    private static TopoDS_Face RoundFace(List<IDisposable> made) => Shared("round face", () => Keep(new BRepPrimAPI_MakeCylinder(5, 10), made).Face(), made); // Its edges have curves on it.

    private static TopoDS_Edge RoundEdge(List<IDisposable> made) => Shared("round edge", () => EdgeOf(RoundFace(made), made), made);

    private static TopoDS_Vertex RoundVertex(List<IDisposable> made) => Shared("round vertex", () => (TopoDS_Vertex)Part(RoundEdge(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), made);

    private static Handle_BRepTopAdaptor_TopolTool FaceDomain(bool spline, List<IDisposable> made)
    {
        TopoDS_Face face = spline ? KindFace("bspline", made) : RoundFace(made);
        var surface = Keep(Handle_BRepAdaptor_Surface.Create(face), made);
        return Shared(spline ? "spline domain" : "round domain", () => Handle_BRepTopAdaptor_TopolTool.Create(Keep(SceneUpcast(surface, surface.AsAdaptor3d_Surface()), made)), made);
    }

    private static Handle_Adaptor2d_Curve2d DomainArc(List<IDisposable> made) => Shared("domain arc", () =>
    {
        Handle_BRepTopAdaptor_TopolTool domain = FaceDomain(false, made);
        domain.Init();
        return domain.Value();
    }, made);

    private static Handle_Adaptor3d_HVertex DomainVertex(List<IDisposable> made) => Shared("domain vertex", () =>
    {
        Handle_BRepTopAdaptor_TopolTool domain = FaceDomain(false, made);
        domain.Initialize(DomainArc(made));
        domain.InitVertexIterator();
        return domain.Vertex();
    }, made);

    private static (Handle_IMeshData_Model Model, Handle_IMeshData_Edge Edge, Handle_IMeshData_Face Face) MeshModel(bool meshed, List<IDisposable> made)
    {
        var model = Shared("mesh model", () =>
        {
            TopoDS_Shape cylinder = Keep(Keep(new BRepPrimAPI_MakeCylinder(5, 10), made).Shape(), made);
            if (meshed) Keep(Handle_BRepMesh_IncrementalMesh.Create(cylinder, 0.5), made);
            return Keep(Handle_BRepMesh_ModelBuilder.Create(), made).Perform(cylinder, MeshParameters(made));
        }, made);
        return (model, Shared("mesh edge", () => model.GetEdge(0), made), Shared("mesh face", () => model.GetFace(0), made));
    }

    private static IMeshTools_Parameters MeshParameters(List<IDisposable> made)
    {
        var parameters = Keep(new IMeshTools_Parameters(), made);
        parameters.SetField_Deflection(0.1);
        parameters.SetField_Angle(0.5);
        parameters.SetField_DeflectionInterior(0.1);
        parameters.SetField_AngleInterior(0.5);
        parameters.SetField_MinSize(1e-3);
        return parameters;
    }

    private static IDisposable? SolidReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "BRepOffsetAPI_DraftAngle":
                var draft = new BRepOffsetAPI_DraftAngle(FormShape(false, made));
                if (call is "Add" or "Init") return draft;
                draft.Add(SideFace(made), Up(made), 0.1, Keep(new gp_Pln(), made));
                if (call is not ("Build" or "Remove")) draft.Build();
                return draft;
            case "Handle_Draft_Modification":
                var modification = Handle_Draft_Modification.Create(FormShape(false, made));
                if (call is "Add" or "Init") return modification;
                modification.Add(SideFace(made), Up(made), 0.1, Keep(new gp_Pln(), made));
                if (call is not ("Perform" or "Remove")) modification.Perform();
                return modification;
            case "BRepOffsetAPI_FindContigousEdges":
                var contiguous = new BRepOffsetAPI_FindContigousEdges(1e-3);
                contiguous.Add(Square(0, 0, made));
                contiguous.Add(Square(0, Math.PI / 2, made));
                contiguous.Perform();
                return contiguous;
            case "Handle_BRepBuilderAPI_Sewing":
                var sewing = Handle_BRepBuilderAPI_Sewing.Create(1e-3, call is not ("ContigousEdge" or "ContigousEdgeCouple" or "SectionToBoundary"));
                sewing.Add(Square(0, 0, made));
                sewing.Add(Square(0, Math.PI / 2, made));
                if (call.StartsWith("Multiple", StringComparison.Ordinal)) // Three faces at one edge.
                {
                    sewing.SetNonManifoldMode(true);
                    sewing.Add(Square(0, Math.PI, made));
                }
                sewing.Perform();
                return sewing;
            case "BRepPrim_GWedge": return new BRepPrim_GWedge(Keep(new BRepPrim_Builder(Keep(new BRep_Builder(), made)), made), Keep(new gp_Ax2(), made), 10, 20, 30);
            case "BRep_Builder": return new BRep_Builder();
            case "BRepGProp_Vinert": return new BRepGProp_Vinert();
            case "BRepProj_Projection": return new BRepProj_Projection(SplitWire(true, made), FormShape(false, made), Keep(new gp_Dir(0, 0, -1), made));
            case "BRepExtrema_ExtCF": return new BRepExtrema_ExtCF(StandingCircle(made), FormBase(made));
            case "BRepExtrema_ExtCC": return new BRepExtrema_ExtCC(StraightEdge(P(-5, 0, 0, made), P(5, 0, 0, made), made), StraightEdge(P(0, -5, 5, made), P(0, 5, 5, made), made));
            case "BRepApprox_Approx": return new BRepApprox_Approx();
            case "BRepFill_MultiLine": return Mitre(made);
            case "BRepFill_ComputeCLine":
                var chain = new BRepFill_ComputeCLine();
                if (call != "Perform") chain.Perform(Mitre(made));
                return chain;
            case "ChFi2d_FilletAlgo": return new ChFi2d_FilletAlgo(RightAngle(false, made), RightAngle(true, made), Keep(new gp_Pln(), made));
            case "Draft_VertexInfo":
                var info = new Draft_VertexInfo();
                info.Add(RoundEdge(made));
                info.InitEdgeIterator();
                return info;
            case "Handle_BRepTopAdaptor_TopolTool" or "Handle_Adaptor3d_TopolTool":
                Handle_BRepTopAdaptor_TopolTool domain = FaceDomain(call is "BSplSamplePnts" or "UParameters" or "VParameters", made);
                if (call is "UParameters" or "VParameters") domain.BSplSamplePnts(0.1, 3, 3);
                if (call.Contains("Vertex", StringComparison.Ordinal))
                {
                    domain.Initialize(DomainArc(made));
                    if (call != "InitVertexIterator") domain.InitVertexIterator();
                }
                return name == "Handle_Adaptor3d_TopolTool" ? SceneUpcast(domain, domain.AsAdaptor3d_TopolTool()) : domain;
            case "BiTgte_Blend":
                var blend = new BiTgte_Blend(FormShape(false, made), 1, 1e-4, false);
                for (int i = 0; i < 24; i += 2) blend.SetEdge((TopoDS_Edge)Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_EDGE, i, made));
                if (call is not ("Perform" or "SetFaces" or "SetEdge" or "SetStoppingFace")) blend.Perform();
                return blend;
            case "BRepFill_ApproxSeewing":
                var sewn = new BRepFill_ApproxSeewing();
                if (call != "Perform") sewn.Perform(Mitre(made));
                return sewn;
            case "Handle_BRepFill_NSections": return Handle_BRepFill_NSections.Create(Rings(made), true);
            case "BRepFill_SectionPlacement": return new BRepFill_SectionPlacement(PathLaw(made), Ring(0, made));
            case "Handle_BRepMesh_EdgeDiscret": return Handle_BRepMesh_EdgeDiscret.Create();
            case "Handle_BRepMesh_CurveTessellator": return Handle_BRepMesh_CurveTessellator.Create(MeshModel(false, made).Edge, MeshParameters(made));
            case "Handle_IMeshTools_CurveTessellator": return Handle_BRepMesh_EdgeDiscret.CreateEdgeTessellator(MeshModel(false, made).Edge, MeshParameters(made));
            case "Handle_BRepMesh_EdgeTessellationExtractor":
                (_, Handle_IMeshData_Edge edge, Handle_IMeshData_Face face) = MeshModel(true, made);
                return Handle_BRepMesh_EdgeTessellationExtractor.Create(edge, face);
        }
        return null;
    }

    private static TopoDS_Wire Ring(double z, List<IDisposable> made) => Shared("ring " + z, () =>
        Keep(new BRepBuilderAPI_MakeWire(Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(Keep(new gp_Ax2(P(0, 0, z, made), Up(made)), made), 3), made)), made).Edge(), made)), made).Wire(), made);

    private static TopoDS_Wire StraightPath(List<IDisposable> made) =>
        Shared("straight path", () => Keep(new BRepBuilderAPI_MakeWire(StraightEdge(P(0, 0, 0, made), P(0, 0, 50, made), made)), made).Wire(), made);

    private static Handle_BRepFill_LocationLaw PathLaw(List<IDisposable> made) => Shared("path law", () =>
    {
        var trihedron = Keep(Keep(Handle_GeomFill_CorrectedFrenet.Create(), made).AsGeomFill_TrihedronLaw(), made);
        var along = Keep(Keep(Handle_GeomFill_CurveAndTrihedron.Create(trihedron), made).AsGeomFill_LocationLaw(), made);
        return Keep(Handle_BRepFill_Edge3DLaw.Create(StraightPath(made), along), made).AsBRepFill_LocationLaw();
    }, made);

    private static NCollection_Sequence_TopoDS_Shape Rings(List<IDisposable> made)
    {
        var rings = Keep(new NCollection_Sequence_TopoDS_Shape(), made);
        rings.Append(Ring(0, made));
        rings.Append(Ring(10, made));
        return rings;
    }

    private static TopoDS_Edge StandingCircle(List<IDisposable> made) => // Radius 3 around (0, 0, 10) in y = 0.
        Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(Keep(new gp_Ax2(P(0, 0, 10, made), Keep(new gp_Dir(0, 1, 0), made)), made), 3), made)), made).Edge(), made);

    private static object? SolidArgument(string owner, MethodBase member, string name, Type t, object? receiver, List<IDisposable> made)
    {
        string call = member.Name;
        switch (owner)
        {
            case "BRepOffsetAPI_MakeEvolved": // A square spine in z = 0 and a profile that rises from it.
                return t.Name switch
                {
                    "TopoDS_Shape" => FormBase(made), "TopoDS_Wire" => Keep(new BRepBuilderAPI_MakePolygon(P(0, 0, 0, made), P(0, 2, 0, made), P(0, 2, 2, made)), made).Wire(),
                    "GeomAbs_JoinType" => GeomAbs_JoinType.GeomAbs_Arc, "Double" => 1e-6, "Boolean" => name is "theIsAxeProf" or "theIsSolid", _ => null,
                };
            case "BRepOffsetAPI_DraftAngle" or "Handle_Draft_Modification":
                return t.Name switch { "TopoDS_Face" or "TopoDS_Shape" => call is "Init" ? FormShape(false, made) : SideFace(made), "gp_Dir" => Up(made), "Double" => 0.1, "gp_Pln" => new gp_Pln(), "Boolean" => true, _ => null };
            case "BRepOffsetAPI_FindContigousEdges": return t == typeof(int) ? 1 : t.Name == "TopoDS_Edge" ? ((BRepOffsetAPI_FindContigousEdges)receiver!).ContigousEdge(1) : null;
            case "Handle_BRepBuilderAPI_Sewing":
                return t == typeof(int) ? 1 : t.Name != "TopoDS_Edge" ? null
                    : Part(Keep(((Handle_BRepBuilderAPI_Sewing)receiver!).ContigousEdgeCouple(1), made).First(), TopAbs_ShapeEnum.TopAbs_EDGE, 0, made);
            case "BRepPrim_GWedge":
                return t.Name == "BRepPrim_Direction" ? name switch { "d1" => BRepPrim_Direction.BRepPrim_XMin, "d2" => BRepPrim_Direction.BRepPrim_YMin, _ => BRepPrim_Direction.BRepPrim_ZMin } : null;
            case "BRepBuilderAPI_MakeEdge": // The branch x = 2 cosh u, y = sinh u on [0, 1].
                (double x, double y) end = (2 * Math.Cosh(1), Math.Sinh(1));
                return t.Name switch
                {
                    "gp_Hypr" => new gp_Hypr(Keep(new gp_Ax2(), made), 2, 1), "Double" => name.EndsWith('2') ? 1.0 : 0.0, "gp_Pnt" => name.EndsWith('2') ? P(end.x, end.y, 0, made) : P(2, 0, 0, made),
                    "TopoDS_Vertex" => Keep(new BRepBuilderAPI_MakeVertex(name.EndsWith('2') ? P(end.x, end.y, 0, made) : P(2, 0, 0, made)), made).Vertex(), _ => null,
                };
            case "BRep_Builder" or "BRep_Tool":
                return t.Name switch
                {
                    "TopoDS_Edge" => name == "Eout" ? StraightEdge(P(0, 0, 0, made), P(1, 0, 0, made), made) : RoundEdge(made), "TopoDS_Face" => RoundFace(made),
                    "TopoDS_Vertex" => name == "Vout" ? Keep(new BRepBuilderAPI_MakeVertex(P(0, 0, 0, made)), made).Vertex() : RoundVertex(made), "TopLoc_Location" => new TopLoc_Location(),
                    "Handle_Geom_Surface" => BRep_Tool.Surface(RoundFace(made)), "Double" => name switch { "First" or "P" => 0.0, "Last" => 6.0, "Tol" => 1e-7, _ => null }, _ => null,
                };
            case "BRepGProp_Vinert": return t.Name switch { "BRepGProp_Face" => new BRepGProp_Face(FormBase(made)), "gp_Pnt" => P(1, 1, 1, made), "gp_Pln" => new gp_Pln(P(0, 0, 5, made), Up(made)), _ => null };
            case "BRepProj_Projection":
                return t.Name switch { "TopoDS_Shape" => name == "Wire" ? SplitWire(true, made) : FormShape(false, made), "gp_Dir" => new gp_Dir(0, 0, -1), "gp_Pnt" => P(5, 5, 60, made), _ => null };
            case "BRepExtrema_ExtCF" or "BRepExtrema_ExtCC": return t == typeof(int) ? 1 : t.Name switch { "TopoDS_Edge" => StandingCircle(made), "TopoDS_Face" => FormBase(made), _ => null };
            case "ChFi2d_FilletAlgo":
                return t.Name switch
                {
                    "TopoDS_Edge" => RightAngle(name.EndsWith('2'), made), "gp_Pln" => new gp_Pln(), "Double" => 2.0,
                    "TopoDS_Wire" => Keep(new BRepBuilderAPI_MakeWire(RightAngle(false, made), RightAngle(true, made)), made).Wire(), _ => null,
                };
            case "Draft_VertexInfo": return t.Name == "TopoDS_Edge" ? RoundEdge(made) : null;
            case "Handle_BRepFill_NSections":
                return t.Name switch
                {
                    "NCollection_Sequence_TopoDS_Shape" => Rings(made), "TopoDS_Shape" => call == "IndexOfEdge" ? Part(Ring(0, made), TopAbs_ShapeEnum.TopAbs_EDGE, 0, made) : new TopoDS_Shape(), "Int32" => 1, "Double" => 0.0, _ => null,
                };
            case "BRepFill_SectionPlacement": // A ring around the start of a straight path.
                return t.Name switch
                {
                    "Handle_BRepFill_LocationLaw" => PathLaw(made), "TopoDS_Shape" => name == "Vertex" ? Part(StraightPath(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made) : Ring(0, made), "Boolean" => false, _ => null,
                };
            case "Handle_BRepTopAdaptor_TopolTool" or "Handle_Adaptor3d_TopolTool":
                switch (t.Name)
                {
                    case "Handle_Adaptor3d_HVertex": return DomainVertex(made);
                    case "Handle_Adaptor2d_Curve2d": return DomainArc(made);
                    case "Handle_Adaptor3d_Surface":
                        var surface = Keep(Handle_BRepAdaptor_Surface.Create(RoundFace(made)), made);
                        return SceneUpcast(surface, surface.AsAdaptor3d_Surface());
                    case "Int32": return name == "Index" ? 1 : 3;
                    case "Double": return name == "theDefl" ? 0.1 : null;
                    case "NCollection_Array1_double": return new NCollection_Array1_double(1, (int)Invoke(receiver!.GetType(), receiver, call == "UParameters" ? "NbSamplesU" : "NbSamplesV")!);
                    default: return null;
                }
            case "BiTgte_Blend": return t.Name switch { "Int32" => 1, "TopoDS_Edge" => EdgeOf(FormShape(false, made), made), "TopoDS_Shape" => name == "S" ? FormShape(false, made) : EdgeOf(FormShape(false, made), made), "TopoDS_Face" => SideFace(made), _ => null };
            case "Handle_BRepMesh_EdgeDiscret" or "Handle_BRepMesh_CurveTessellator" or "Handle_IMeshTools_CurveTessellator" or "Handle_BRepMesh_EdgeTessellationExtractor":
                bool meshed = call.Contains("Extractor", StringComparison.Ordinal) || owner.EndsWith("Extractor", StringComparison.Ordinal);
                return t.Name switch
                {
                    "Handle_IMeshData_Edge" => MeshModel(meshed, made).Edge, "Handle_IMeshData_Face" => MeshModel(meshed, made).Face, "Handle_IMeshData_Model" => MeshModel(meshed, made).Model,
                    "IMeshTools_Parameters" => MeshParameters(made), "TopAbs_Orientation" => TopAbs_Orientation.TopAbs_FORWARD, "Int32" => name == "theIndex" ? 1 : 2,
                    "Handle_IMeshTools_CurveTessellator" => Handle_BRepMesh_EdgeDiscret.CreateEdgeTessellator(MeshModel(meshed, made).Edge, MeshParameters(made)), _ => null,
                };
        }
        return null;
    }

    // ---- STEP written: one part of the box

    private static TopoDS_Shape StepShape(string owner, List<IDisposable> made) => Part(FormShape(false, made), owner["TopoDSToStep_MakeStep".Length..] switch
    {
        "Vertex" => TopAbs_ShapeEnum.TopAbs_VERTEX, "Edge" => TopAbs_ShapeEnum.TopAbs_EDGE, "Wire" => TopAbs_ShapeEnum.TopAbs_WIRE, _ => TopAbs_ShapeEnum.TopAbs_FACE,
    }, 0, made);

    private static TopoDSToStep_Tool WritingTool(List<IDisposable> made) => Shared("writing tool", () =>
    {
        var tool = new TopoDSToStep_Tool(StepModel(made));
        tool.SetCurrentFace((TopoDS_Face)Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made)); // An edge is written on a face.
        return tool;
    }, made);

    private static Handle_Transfer_FinderProcess WriteProcess(List<IDisposable> made) => Shared("write process", () =>
    {
        var process = Handle_Transfer_FinderProcess.Create();
        process.SetModel(ReadModel(made));
        return process;
    }, made);

    // ---- STEP: the box's model read back, and a small file of records

    private static Handle_StepData_StepReaderData Records(List<IDisposable> made)
    {
        var records = Keep(Handle_StepData_StepReaderData.Create(1, 4, 12), made);
        void Record(int number, string identifier, string type, params (string Text, Interface_ParamType Kind)[] parameters)
        {
            records.SetRecord(number, identifier, type, parameters.Length);
            foreach ((string value, Interface_ParamType kind) in parameters) records.AddStepParam(number, Utf8Symbol.Intern(value), kind);
            records.InitParams(number);
        }
        Record(1, "#0", "FILE_NAME", ("'name'", Interface_ParamType.Interface_ParamText));
        Record(2, "$1", "", ("3", Interface_ParamType.Interface_ParamInteger), ("4", Interface_ParamType.Interface_ParamInteger));
        Record(3, "#1", "POINT", ("5", Interface_ParamType.Interface_ParamInteger), ("1.5", Interface_ParamType.Interface_ParamReal), ("'text'", Interface_ParamType.Interface_ParamText),
               ("#2", Interface_ParamType.Interface_ParamIdent), ("$1", Interface_ParamType.Interface_ParamSub));
        Record(4, "#2", "DIRECTION", ("7", Interface_ParamType.Interface_ParamInteger));
        records.SetEntityNumbers();
        records.BindEntity(4, ReadRoot(made));
        return records;
    }

    private static Handle_StepData_StepModel StepModel(List<IDisposable> made) => Keep(Handle_StepData_StepModel.DownCast(ReadModel(made)), made);

    private static Handle_Transfer_TransientProcess ReadProcess(List<IDisposable> made) => Shared("read process", () =>
    {
        var process = Handle_Transfer_TransientProcess.Create();
        process.SetModel(ReadModel(made));
        process.SetGraph(Keep(Handle_Interface_HGraph.Create(ReadModel(made), Keep(ReadSession(made).Protocol(), made)), made));
        process.SetActor(Keep(ReadActor(made).AsTransfer_ActorOfProcessForTransient(), made));
        return process;
    }, made);

    private static StepToTopoDS_Tool TranslationTool(List<IDisposable> made) => Shared("translation tool", () =>
        new StepToTopoDS_Tool(Keep(new NCollection_DataMap_opencascade__handle_StepShape_TopologicalRepresentationItem_TopoDS_Shape(), made), ReadProcess(made)), made);

    private static Handle_StepShape_FaceSurface ReadFace(List<IDisposable> made) => Shared("read face", () => (Handle_StepShape_FaceSurface)Entity(typeof(Handle_StepShape_FaceSurface), made), made);

    private static StepData_StepWriter StepWriter(string call, List<IDisposable> made)
    {
        var writer = Keep(new StepData_StepWriter(StepModel(made)), made);
        switch (call)
        {
            case "SendComment": writer.Comment(true); break;
            case "EndEntity" or "SendEnum": writer.SendData(); writer.StartEntity(Text("POINT", made)); break;
            case "SendEntity": writer.SendData(); break;
            case "Line": writer.SendHeader(); writer.EndSec(); writer.SendData(); writer.EndSec(); writer.EndFile(); break;
        }
        return writer;
    }

    private static IDisposable? StepReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "Handle_StepData_StepReaderData": return Records(made);
            case "Handle_STEPControl_ActorRead": return Handle_STEPControl_ActorRead.Create(ReadModel(made));
            case "StepToTopoDS_TranslateFace":
                return call == "Init" ? new StepToTopoDS_TranslateFace() : new StepToTopoDS_TranslateFace(ReadFace(made), TranslationTool(made), Keep(new StepToTopoDS_NMTool(), made));
            case "StepToTopoDS_TranslateEdge": return call == "Value" ? new StepToTopoDS_TranslateEdge(ReadEdge(made), TranslationTool(made), Keep(new StepToTopoDS_NMTool(), made)) : new StepToTopoDS_TranslateEdge();
            case "StepToTopoDS_TranslateEdgeLoop":
                return call == "Init" ? new StepToTopoDS_TranslateEdgeLoop()
                    : new StepToTopoDS_TranslateEdgeLoop(Keep(ReadFace(made).BoundsValue(1), made), LoopFace(made), LoopSurface(made), Keep(ReadFace(made).FaceGeometry(), made), true, TranslationTool(made),
                                                         Keep(new StepToTopoDS_NMTool(), made));
            case "StepToTopoDS_TranslatePolyLoop":
                return call == "Init" ? new StepToTopoDS_TranslatePolyLoop() : new StepToTopoDS_TranslatePolyLoop(PolygonLoop(made), TranslationTool(made), KindSurface("plane", made), FormBase(made));
            case "StepData_StepWriter": return StepWriter(call, made);
            case "StepData_SelectType":
                var size = new StepBasic_SizeSelect();
                size.SetRealValue(1); // SetInt and the others change a member that is there.
                return size;
        }
        return null;
    }

    private static Handle_StepShape_Edge ReadEdge(List<IDisposable> made) =>
        Keep(((Handle_StepShape_EdgeCurve)Entity(typeof(Handle_StepShape_EdgeCurve), made)).AsStepShape_Edge(), made);

    private static Handle_Geom_Surface LoopSurface(List<IDisposable> made) =>
        Shared("loop surface", () => StepToGeom.MakeSurface(Keep(ReadFace(made).FaceGeometry(), made)), made);

    private static TopoDS_Face LoopFace(List<IDisposable> made) => Shared("loop face", () =>
    {
        var face = new TopoDS_Face();
        Keep(new BRep_Builder(), made).MakeFace(face, LoopSurface(made), 1e-7);
        return face;
    }, made);

    private static Handle_StepShape_PolyLoop PolygonLoop(List<IDisposable> made)
    {
        var corners = Keep(Handle_NCollection_HArray1_opencascade__handle_StepGeom_CartesianPoint.Create(1, 4), made);
        for (int i = 0; i < 4; i++)
        {
            var corner = Keep(Handle_StepGeom_CartesianPoint.Create(), made);
            corner.Init3D(Keep(Handle_TCollection_HAsciiString.Create(""), made), i is 1 or 2 ? 5 : 0, i >= 2 ? 5 : 0, 0);
            corners.SetValue(i + 1, corner);
        }
        var loop = Keep(Handle_StepShape_PolyLoop.Create(), made);
        loop.Init(Keep(Handle_TCollection_HAsciiString.Create(""), made), corners);
        return loop;
    }

    private static object? StepArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        switch (owner)
        {
            case "Handle_StepData_StepReaderData":
                return t.Name switch
                {
                    "Int32" => name switch { "num" or "num0" => 3, "nump" => call switch { "ReadSubList" => 5, "ParamEntity" => 4, _ => 1 }, "numsub" => 2, _ => null },
                    "String" => name is "name" or "theName" or "theShortName" ? "POINT" : null, "Interface_FileParameter" => new Interface_FileParameter(), _ => null,
                };
            case "StepData_StepWriter":
                return t.Name switch
                {
                    "Int32" => name switch { "numin" => 2, "num" or "nument" or "numscope" => 1, _ => null }, "TCollection_AsciiString" => Text(".T.", made), "String" => "text",
                    "StepData_WriterLib" => new StepData_WriterLib(Keep(Handle_StepData_Protocol.DownCast(Keep(ReadSession(made).Protocol(), made)), made)), "Handle_TCollection_HAsciiString" => Handle_TCollection_HAsciiString.Create("text"), _ => null,
                };
            case "StepData_SelectType":
                if (t.Name != "Handle_Standard_Transient") return t == typeof(string) ? "POSITIVE_LENGTH_MEASURE" : null;
                var measure = Keep(Handle_StepBasic_SizeMember.Create(), made);
                return measure.AsStandard_Transient();
        }
        switch (t.Name)
        {
            case "StepToTopoDS_Tool": return TranslationTool(made);
            case "StepToTopoDS_NMTool": return new StepToTopoDS_NMTool();
            case "StepData_Factors": return new StepData_Factors();
            case "Handle_StepShape_FaceSurface": return ReadFace(made);
            case "Handle_StepShape_Edge": return ReadEdge(made);
            case "Handle_StepShape_FaceBound": return ReadFace(made).BoundsValue(1);
            case "Handle_StepGeom_Surface": return ReadFace(made).FaceGeometry();
            case "Handle_StepShape_PolyLoop": return PolygonLoop(made);
            case "Handle_Geom_Surface": return owner == "StepToTopoDS_TranslatePolyLoop" ? KindSurface("plane", made) : LoopSurface(made);
            case "TopoDS_Face": return owner == "StepToTopoDS_TranslatePolyLoop" ? FormBase(made) : LoopFace(made);
            case "Handle_Transfer_TransientProcess": return ReadProcess(made);
            case "Handle_Transfer_ProcessForTransient": return ReadProcess(made).AsTransfer_ProcessForTransient();
            case "Handle_Standard_Transient": return ReadRoot(made);
            case "Handle_Interface_InterfaceModel": return ReadModel(made);
            default: return null;
        }
    }

    private static IFGraph_SubPartsIterator PartsOfModel(List<IDisposable> made)
    {
        var graph = Shared("read graph", () => Keep(Handle_Interface_HGraph.Create(ReadModel(made), Keep(ReadSession(made).Protocol(), made)), made).Graph(), made);
        var parts = Keep(new IFGraph_SubPartsIterator(graph, false), made);
        parts.AddPart();
        parts.GetFromEntity(ReadRoot(made), false);
        return parts;
    }

    // ---- IGES: two vertices and an edge, then a loop, a face and a shell of them

    private static Handle_IGESData_IGESEntity IgesLine(List<IDisposable> made)
    {
        var line = Keep(Handle_IGESGeom_Line.Create(), made);
        line.Init(Keep(new gp_XYZ(0, 0, 0), made), Keep(new gp_XYZ(1, 0, 0), made));
        return Keep(line.AsIGESData_IGESEntity(), made);
    }

    private static IGESSolid_TopoBuilder SolidBuilder(string call, List<IDisposable> made)
    {
        var builder = Keep(new IGESSolid_TopoBuilder(), made);
        builder.AddVertex(Keep(new gp_XYZ(0, 0, 0), made));
        builder.AddVertex(Keep(new gp_XYZ(1, 0, 0), made));
        if (call == "AddEdge") return builder;
        builder.AddEdge(IgesLine(made), 1, 2);
        if (call is "Vertex" or "Edge") return builder;
        builder.MakeShell();
        builder.MakeFace(IgesLine(made));
        builder.MakeLoop();
        if (call == "MakeEdge") return builder;
        builder.MakeEdge(0, 1, 1);
        if (call is "AddCurveUV" or "EndEdge" or "SetOuter" or "AddInner") return builder;
        builder.MakeLoop(); // An empty loop: EndLoop reads the UV curves of one with edges from the wrong list.
        builder.SetOuter();
        if (call == "EndFace") return builder;
        builder.EndFace(1);
        return builder;
    }
}
