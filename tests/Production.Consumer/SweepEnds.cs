using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

// Step 13, eighth batch, second part: members whose call needs one particular input (arrays from 0, a line on the surface, a forgotten attribute, a meshed solid).
internal static partial class SweepCases
{
    private const string HostedViewType = "Handle_D3DHost_View", HostedBufferType = "Handle_D3DHost_FrameBuffer"; // Only the desktop package has them.

    private static readonly HashSet<string> EndTypes = new(StringComparer.Ordinal)
    {
        "BRepExtrema_ShapeProximity",
        "GProp_CelGProps", "GProp_SelGProps", "GProp_VelGProps", "BRepGProp_TFunction", "BRepGProp_UFunction", "Handle_TDataXtd_Triangulation", "GeomConvert", "Geom2dConvert",
        "StepToGeom", "TopoDSToStep_MakeFacetedBrep", "BRepFill_TrimEdgeTool", "TPrsStd_ConstraintTools", "OpenGl_LayerList", "BiTgte_Blend", "Poly_MakeLoops_HeapOfInteger",
        "Handle_Geom2dEval_AHTBezierCurve", "Handle_GeomEval_AHTBezierCurve", "Handle_GeomEval_AHTBezierSurface", "ProjLib", "Handle_BRepAlgo_AsDes", "TDF_Label", "Handle_TDF_DeltaOnForget",
        "Standard_GUID", "AppParCurves_MultiPoint", "ShapeConstruct", "Handle_ShapeAlgo_AlgoContainer", "Handle_GeomFill_SectionLaw", "STEPConstruct_Styles",
        "TNaming_NewShapeIterator", "TNaming_OldShapeIterator", "Handle_OpenGl_FrameBuffer", "Handle_OpenGl_View", "Handle_Transfer_TransientProcess", "Handle_OpenGl_Context", "Handle_TopOpeBRepDS_Marker", "Handle_MeshVS_CommonSensitiveEntity",
        "Handle_IGESDimen_GeneralModule", "Handle_IGESControl_ActorWrite", "Handle_STEPCAFControl_ActorWrite", "IGESDraw_ToolDrawingWithRotation",
        "Handle_StepShape_ShapeDimensionRepresentation", "BRepToIGES_BREntity", "Geom2dToIGES_Geom2dCurve", "ExprIntrp_Analysis", "ExtremaPC_Curve", "VrmlConverter_ShadedShape",
        "TopOpeBRepDS_Dumper", "StepToTopoDS_TranslateCompositeCurve", "Handle_DDataStd_DrawDriver",
        HostedViewType, HostedBufferType,
    };

    private static bool IsEndMemory(ParameterInfo parameter) => parameter.Member.DeclaringType!.Name switch // Memory of the caller that some batch gives.
    {
        "BRepGProp_TFunction" or "BRepGProp_UFunction" or "Standard_GUID" or "HLRBRep_Curve" or "Handle_OpenGl_Context" or "Handle_TopOpeBRepDS_Marker" or HostedBufferType => parameter.ParameterType == typeof(nint),
        "Standard" => parameter.ParameterType == typeof(byte[]),
        "Handle_VrmlData_IndexedFaceSet" or "Handle_VrmlData_IndexedLineSet" => parameter.ParameterType == typeof(nint).MakeByRefType(),
        _ => false,
    };

    private static gp_Ax3 Upright(List<IDisposable> made) => Keep(new gp_Ax3(P(0, 0, 0, made), Keep(new gp_Dir(0, 0, 1), made)), made);

    // A face of the box with one of its edges as the limit of the integration.
    private static BRepGProp_Face LimitedFace(List<IDisposable> made)
    {
        TopoDS_Face face = BoxFace(0, made);
        var limited = Keep(new BRepGProp_Face(face), made);
        limited.Load(EdgeOf(face, made));
        return limited;
    }

    private static Handle_Poly_Triangulation TwoTriangles(List<IDisposable> made)
    {
        var mesh = Keep(Handle_Poly_Triangulation.Create(4, 2, true), made);
        for (int i = 1; i <= 4; i++) mesh.SetNode(i, P(i % 2, i / 2, 0, made));
        mesh.SetTriangle(1, Keep(new Poly_Triangle(1, 2, 3), made));
        mesh.SetTriangle(2, Keep(new Poly_Triangle(2, 3, 4), made));
        return mesh;
    }

    // Two curves that meet, numbered from 0, as the Concat functions read them.
    private static NCollection_Array1_opencascade__handle_Geom_BSplineCurve MeetingCurves(List<IDisposable> made)
    {
        var curves = Keep(new NCollection_Array1_opencascade__handle_Geom_BSplineCurve(0, 1), made);
        for (int part = 0; part < 2; part++)
        {
            var points = Keep(new NCollection_Array1_gp_Pnt(1, 4), made);
            for (int i = 0; i < 4; i++) points.SetValue(i + 1, P(3 * part + i, Math.Sin(3 * part + i), 0, made));
            curves.SetValue(part, Keep(Keep(new GeomAPI_PointsToBSpline(points), made).Curve(), made));
        }
        return curves;
    }

    private static NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve MeetingCurves2d(List<IDisposable> made)
    {
        var curves = Keep(new NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve(0, 1), made);
        for (int part = 0; part < 2; part++)
        {
            var points = Keep(new NCollection_Array1_gp_Pnt2d(1, 4), made);
            for (int i = 0; i < 4; i++) points.SetValue(i + 1, Keep(new gp_Pnt2d(3 * part + i, Math.Sin(3 * part + i)), made));
            curves.SetValue(part, Keep(Keep(new Geom2dAPI_PointsToBSpline(points), made).Curve(), made));
        }
        return curves;
    }

    // ---- STEP

    private static Handle_StepGeom_CartesianPoint StepOrigin(List<IDisposable> made)
    {
        var origin = Keep(Handle_StepGeom_CartesianPoint.Create(), made);
        origin.Init2D(Word("origin", made), 1, 2);
        return origin;
    }

    private static Handle_StepGeom_TrimmedCurve TrimmedLine(List<IDisposable> made)
    {
        Handle_NCollection_HArray1_StepGeom_TrimmingSelect At(double parameter)
        {
            var select = Keep(new StepGeom_TrimmingSelect(), made);
            select.SetParameterValue(parameter);
            var one = Keep(Handle_NCollection_HArray1_StepGeom_TrimmingSelect.Create(1, 1), made);
            one.SetValue(1, select);
            return one;
        }
        var direction = Keep(Handle_StepGeom_Direction.Create(), made);
        direction.Init2D(Word("x", made), 1, 0);
        var along = Keep(Handle_StepGeom_Vector.Create(), made);
        along.Init(Word("along", made), direction, 1);
        var line = Keep(Handle_StepGeom_Line.Create(), made);
        line.Init(Word("line", made), StepOrigin(made), along);
        var trimmed = Keep(Handle_StepGeom_TrimmedCurve.Create(), made);
        trimmed.Init(Word("trimmed", made), Keep(line.AsStepGeom_Curve(), made), At(0), At(5), true, StepGeom_TrimmingPreference.StepGeom_tpParameter);
        return trimmed;
    }

    private static TopoDS_Solid MeshedSolid(List<IDisposable> made) => Shared("meshed solid", () =>
    {
        TopoDS_Solid solid = Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Solid();
        Keep(Handle_BRepMesh_IncrementalMesh.Create(solid, 1), made);
        return solid;
    }, made);

    // The form for a solid writes the triangles of the shell; without them OCCT 8.0.1 uses a null Handle (its test of the result is inverted).
    private static Handle_Transfer_FinderProcess FacetedProcess(List<IDisposable> made) => Shared("faceted process", () =>
    {
        Handle_STEPControl_Controller.Init();
        var model = Keep(Handle_StepData_StepModel.Create(), made);
        var parameters = Keep(model.GetField_InternalParameters(), made);
        parameters.SetField_WriteTessellated((DESTEP_Parameters_RWMode_Tessellated)1);
        model.SetField_InternalParameters(parameters);
        var process = Handle_Transfer_FinderProcess.Create(1000);
        process.SetModel(Keep(model.AsInterface_InterfaceModel(), made));
        return process;
    }, made);

    // A ball that rolls outside of the box over all of its edges.
    private static BiTgte_Blend RolledBall(List<IDisposable> made) => Shared("rolled ball", () =>
    {
        TopoDS_Shape box = Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Shape();
        var blend = new BiTgte_Blend(box, -1, 1e-4, false);
        for (int i = 0; i < 24; i++) blend.SetEdge((TopoDS_Edge)Part(box, TopAbs_ShapeEnum.TopAbs_EDGE, i, made));
        blend.Perform(true);
        blend.NbBranches(); // Counts them, which IndicesOfBranche relies on.
        return blend;
    }, made);

    // ---- OCAF

    private static Handle_TDataXtd_Constraint TwoPartConstraint(string call, List<IDisposable> made)
    {
        var constraint = Keep(Handle_TDataXtd_Constraint.Set(NewLabel(made)), made);
        string kind = call == "ComputeConcentric" ? "Edge" : "Face";
        constraint.Set(call == "ComputeConcentric" ? TDataXtd_ConstraintEnum.TDataXtd_CONCENTRIC : TDataXtd_ConstraintEnum.TDataXtd_OFFSET, Named(kind, made), Named(kind, made));
        constraint.SetPlane(Named("Face", made));
        constraint.SetValue(Keep(Handle_TDataStd_Real.Set(NewLabel(made), 5), made));
        return constraint;
    }

    // An attribute taken off its label outside of a transaction, the only way that leaves it both free and forgotten; with that label and the change.
    private static Handle_TDF_DeltaOnForget Forgotten(List<IDisposable> made) => Shared("forgetting", () =>
    {
        var data = Keep(Handle_TDF_Data.Create(), made);
        TDF_Label label = Shared("forgetting label", () => Keep(data.Root(), made).FindChild(1, true), made);
        Handle_TDF_Attribute attribute = Shared("forgotten attribute", () => Keep(Handle_TDataStd_Integer.Set(label, 5), made).AsTDF_Attribute(), made);
        var delta = Handle_TDF_DeltaOnForget.Create(attribute);
        label.ForgetAttribute(attribute);
        return delta;
    }, made);

    private static T OfForgotten<T>(string part, List<IDisposable> made) where T : IDisposable
    {
        Forgotten(made);
        return (T)scene![part];
    }

    // A label where the box's first face became its second one.
    private static TDF_Label Evolution(List<IDisposable> made) => Shared("evolution", () =>
    {
        TDF_Label label = NewLabel(made);
        Keep(TNaming_Builder.Create(label), made).Modify(BoxFace(0, made), BoxFace(1, made));
        return label;
    }, made);

    // ---- The view that renders into a Direct3D surface, by name: the GLES and Linux packages lack its module.

    private static Type Hosted(string name) => Type.GetType($"OCCT.{name}, OCCT.Wrapper.D3DHost", true)!;

    private static IDisposable HostedView(List<IDisposable> made) => Shared("hosted view", () =>
    {
        var driver = Keep((IDisposable)Hosted("Handle_D3DHost_GraphicDriver").GetMethod("Create", Type.EmptyTypes)!.Invoke(null, null)!, made);
        var graphic = Keep((Handle_Graphic3d_GraphicDriver)driver.GetType().GetMethod("AsGraphic3d_GraphicDriver")!.Invoke(driver, null)!, made);
        Handle_V3d_Viewer viewer = Shared("hosted viewer", () => Handle_V3d_Viewer.Create(graphic), made);
        Handle_V3d_View view = Shared("hosted scene view", viewer.CreateView, made);
        sceneCleanup!.Add(view.Remove); // Else the viewer keeps it.
        view.SetWindow(S<Handle_Aspect_Window>("Handle_Aspect_Window", made));
        view.Redraw();
        Handle_Graphic3d_CView hosted = Keep(view.View(), made);
        Type type = Hosted(HostedViewType);
        return (IDisposable)type.GetMethod("DownCast", [typeof(Handle_Graphic3d_CView)])!.Invoke(null, [hosted])!;
    }, made);

    private static Handle_OpenGl_Context HostedContext(List<IDisposable> made) => Shared("hosted context", () =>
    {
        IDisposable view = HostedView(made);
        var window = Keep((Handle_OpenGl_Window)view.GetType().GetMethod("GlWindow", Type.EmptyTypes)!.Invoke(view, null)!, made);
        Handle_OpenGl_Context context = window.GetGlContext();
        context.MakeCurrent();
        return context;
    }, made);

    private static IDisposable HostedBuffer(string call, List<IDisposable> made)
    {
        IDisposable view = HostedView(made);
        Handle_OpenGl_Context context = HostedContext(made);
        var buffer = Keep((IDisposable)view.GetType().GetMethod("D3dWglBuffer")!.Invoke(view, null)!, made);
        if (call == "BindBuffer") buffer.GetType().GetMethod("LockSurface")!.Invoke(buffer, [context]); // Direct3D must give the surface away first.
        return buffer;
    }

    private delegate int GetDeviceOfSurface(nint surface, out nint device); // IDirect3DResource9::GetDevice, the fourth function of the surface.

    private static nint HostedDevice(List<IDisposable> made)
    {
        IDisposable view = HostedView(made);
        var surface = (nint)view.GetType().GetMethod("D3dColorSurface")!.Invoke(view, null)!;
        nint function = Marshal.ReadIntPtr(Marshal.ReadIntPtr(surface), 3 * IntPtr.Size);
        Marshal.ThrowExceptionForHR(Marshal.GetDelegateForFunctionPointer<GetDeviceOfSurface>(function)(surface, out nint device));
        return device;
    }

    private static IDisposable? EndReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "BRepGProp_TFunction":
                var outer = Keep(new BRepGProp_TFunction(LimitedFace(made), P(1, 1, 1, made), true, 0, 0, 1e-3), made);
                outer.SetValueType(GProp_ValueType.GProp_Mass);
                outer.SetNbKronrodPoints(5);
                outer.Init();
                return outer;
            case "BRepGProp_UFunction":
                var inner = Keep(new BRepGProp_UFunction(LimitedFace(made), P(1, 1, 1, made), true, 0), made);
                inner.SetValueType(GProp_ValueType.GProp_Mass);
                inner.SetVParam(0.5);
                return inner;
            case "BRepExtrema_ShapeProximity": return Keep(new BRepExtrema_ShapeProximity(S<TopoDS_Shape>("TopoDS_Shape", made), S<TopoDS_Shape>("box2", made), 0.1), made);
            case "Handle_TDataXtd_Triangulation": return Keep(Handle_TDataXtd_Triangulation.Set(NewLabel(made), TwoTriangles(made)), made);
            case "TopoDSToStep_MakeFacetedBrep": return Keep(new TopoDSToStep_MakeFacetedBrep(MeshedSolid(made), FacetedProcess(made)), made);
            case "BRepFill_TrimEdgeTool": return Keep(new BRepFill_TrimEdgeTool(CornerBisector(false, made), CornerSide(true, made), CornerSide(false, made), 2), made);
            case "OpenGl_LayerList":
                Gl(made); // For the driver of the structure.
                var layers = Keep(new OpenGl_LayerList(), made);
                layers.InsertLayerBefore(0, Keep(new Graphic3d_ZLayerSettings(), made), -1); // The default layer, which every other call falls back to.
                layers.InsertLayerAfter(1, Keep(new Graphic3d_ZLayerSettings(), made), 0);
                if (call is "ChangeLayer" or "ChangePriority" or "RemoveStructure") layers.AddStructure(Rendered(made), 0, Graphic3d_DisplayPriority.Graphic3d_DisplayPriority_Normal);
                return layers;
            case "BiTgte_Blend" when call is not ("Perform" or "SetFaces" or "SetEdge" or "SetStoppingFace"): // The ball rolls outside of the box.
                return RolledBall(made);
            case "Poly_MakeLoops_HeapOfInteger":
                var heap = Keep(new Poly_MakeLoops_HeapOfInteger(10), made);
                heap.Add(3);
                return heap;
            case "Handle_BRepAlgo_AsDes" when call == "Remove":
                var graph = Keep(Handle_BRepAlgo_AsDes.Create(), made);
                graph.Add(BoxFace(0, made), EdgeOf(BoxFace(0, made), made));
                return graph;
            case "TDF_Label" when call == "ResumeAttribute": return OfForgotten<TDF_Label>("forgetting label", made);
            case "Handle_TDF_DeltaOnForget" when call == "Apply": return Forgotten(made);
            case "AppParCurves_MultiPoint":
                var point = Keep(new AppParCurves_MultiPoint(1, 1), made);
                point.SetPoint(1, P(1, 2, 3, made));
                point.SetPoint2d(2, Keep(new gp_Pnt2d(4, 5), made));
                return point;
            case "Handle_ShapeAlgo_AlgoContainer": return Keep(Handle_ShapeAlgo_AlgoContainer.Create(), made);
            case "Handle_GeomFill_SectionLaw" when call == "CirclSection": return Keep(((Handle_GeomFill_NSections)Keep(FillingReceiver("Handle_GeomFill_NSections", call, made)!, made)).AsGeomFill_SectionLaw(), made);
            case "STEPConstruct_Styles" when call == "Style":
                var styles = Keep(new STEPConstruct_Styles(GraphSession(made)), made);
                var styled = Keep(Handle_StepVisual_StyledItem.Create(), made);
                styles.AddStyle(styled);
                return styles;
            case "TNaming_NewShapeIterator": return Keep(TNaming_NewShapeIterator.Create(BoxFace(0, made), Evolution(made)), made);
            case "TNaming_OldShapeIterator": return Keep(TNaming_OldShapeIterator.Create(BoxFace(1, made), Evolution(made)), made);
            case "Handle_OpenGl_FrameBuffer" when call == "ColorTexture":
                var buffer = Keep(Handle_OpenGl_FrameBuffer.Create(), made);
                buffer.Init(Gl(made), 16, 16, 0x8058, 0x88F0); // GL_RGBA8, GL_DEPTH24_STENCIL8
                return buffer;
            case "Handle_Transfer_TransientProcess" when call == "Graph": return ReadProcess(made);
            case "Handle_OpenGl_Context" when call == "ResizeViewport": return Gl(made);
            case "Handle_TopOpeBRepDS_Marker" when call == "Set": var marker = Keep(Handle_TopOpeBRepDS_Marker.Create(), made);
                marker.Allocate(4);
                return marker;
            case "Handle_MeshVS_CommonSensitiveEntity" when call is "Box" or "Center" or "Swap":
                return Keep(Handle_MeshVS_CommonSensitiveEntity.Create(Owner(made), FlatMesh(made), MeshVS_MeshSelectionMethod.MeshVS_MSM_NODES), made);
            case "Handle_StepShape_ShapeDimensionRepresentation" when call == "ItemsValue":
                var represented = Keep(Handle_StepShape_ShapeDimensionRepresentation.Create(), made);
                var items = Keep(Handle_NCollection_HArray1_opencascade__handle_StepRepr_RepresentationItem.Create(1, 1), made);
                items.SetValue(1, Keep(Handle_StepRepr_RepresentationItem.Create(), made));
                represented.Init(Word("size", made), items, Keep(Handle_StepRepr_RepresentationContext.Create(), made));
                return represented;
            case "BRepToIGES_BREntity" when call == "TransferShape":
                Handle_IGESControl_Controller.Init(); // Defines the parameters of the writer.
                var writer = Keep(new BRepToIGES_BREntity(), made);
                writer.SetModel(Keep(Handle_IGESData_IGESModel.Create(), made));
                writer.SetTransferProcess(Keep(Handle_Transfer_FinderProcess.Create(1000), made));
                return writer;
            case "Geom2dToIGES_Geom2dCurve" when call == "Transfer2dCurve":
                var curves = Keep(new Geom2dToIGES_Geom2dCurve(), made);
                curves.SetModel(Keep(Handle_IGESData_IGESModel.Create(), made));
                return curves;
            case "ExprIntrp_Analysis" when call == "Use":
                var analysis = Keep(new ExprIntrp_Analysis(), made);
                analysis.SetMaster(Keep(Keep(Handle_ExprIntrp_GenExp.Create(), made).AsExprIntrp_Generator(), made));
                return analysis;
            case "TopOpeBRepDS_Dumper": return Keep(new TopOpeBRepDS_Dumper(OperationData(made)), made);
            case HostedViewType: return HostedView(made);
            case HostedBufferType: return call.StartsWith("Init", StringComparison.Ordinal) ? Keep((IDisposable)Hosted(name).GetMethod("Create", Type.EmptyTypes)!.Invoke(null, null)!, made) : HostedBuffer(call, made);
        }
        return null;
    }

    private static Handle_Geom2d_Geometry CornerSide(bool upright, List<IDisposable> made)
    {
        var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, upright ? 10 : 0), made), Keep(upright ? new gp_Dir2d(0, -1) : new gp_Dir2d(1, 0), made)), made);
        var side = Keep(Handle_Geom2d_TrimmedCurve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
        return Keep(side.AsGeom2d_Geometry(), made);
    }

    private static object? EndArgument(string owner, MethodBase member, string name, Type t, List<IDisposable> made)
    {
        string call = member.Name;
        switch (owner)
        {
            case "BRepExtrema_ShapeProximity" when t == typeof(int): return 0;
            case "GProp_CelGProps" or "GProp_SelGProps" or "GProp_VelGProps":
                return t == typeof(gp_Circ) ? Keep(new gp_Circ(Keep(new gp_Ax2(), made), 2), made) : t == typeof(gp_Cylinder) ? Keep(new gp_Cylinder(Upright(made), 2), made)
                    : t == typeof(gp_Cone) ? Keep(new gp_Cone(Upright(made), 0.5, 2), made) : t == typeof(gp_Torus) ? Keep(new gp_Torus(Upright(made), 5, 2), made)
                    : t == typeof(gp_Sphere) ? Keep(new gp_Sphere(Upright(made), 2), made) : null;
            case "BRepGProp_TFunction" or "BRepGProp_UFunction":
                return t == typeof(BRepGProp_Face) ? LimitedFace(made) : t == typeof(nint) ? (nint)0 : t == typeof(bool) ? true : t == typeof(int) ? 5 : t == typeof(GProp_ValueType) ? GProp_ValueType.GProp_Mass
                    : t == typeof(gp_Pnt) ? P(1, 1, 1, made) : t == typeof(double) ? name == "theTolerance" || name == "aTol" ? 1e-3 : name == "theUMin" ? 0.0 : 0.5 : null;
            case "Handle_TDataXtd_Triangulation":
                return t == typeof(int) ? 1 : t == typeof(Poly_Triangle) ? Keep(new Poly_Triangle(1, 2, 4), made) : t == typeof(Handle_Poly_Triangulation) ? TwoTriangles(made) : t == typeof(TDF_Label) ? NewLabel(made) : null;
            case "GeomConvert" or "Geom2dConvert" when call.StartsWith("Concat", StringComparison.Ordinal):
                if (t == typeof(NCollection_Array1_opencascade__handle_Geom_BSplineCurve)) return MeetingCurves(made);
                if (t == typeof(NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve)) return MeetingCurves2d(made);
                return t == typeof(NCollection_Array1_double) ? ZeroBased(made, 1e-4) : t == typeof(double) ? 1e-4 : null;
            case "StepToGeom" when call is "MakeTransformation2d" or "MakeTrimmedCurve2d":
                if (t == typeof(Handle_StepGeom_TrimmedCurve)) return TrimmedLine(made);
                if (t != typeof(Handle_StepGeom_CartesianTransformationOperator2d)) return null;
                var place = Keep(Handle_StepGeom_CartesianTransformationOperator2d.Create(), made);
                place.SetLocalOrigin(StepOrigin(made));
                return place;
            case "TopoDSToStep_MakeFacetedBrep":
                return t == typeof(TopoDS_Solid) ? MeshedSolid(made) : t == typeof(TopoDS_Shell) ? (TopoDS_Shell)Part(MeshedSolid(made), TopAbs_ShapeEnum.TopAbs_SHELL, 0, made)
                    : t == typeof(Handle_Transfer_FinderProcess) ? FacetedProcess(made) : null;
            case "BRepFill_TrimEdgeTool":
                if (t == typeof(Bisector_Bisec)) return CornerBisector(false, made);
                if (t == typeof(Handle_Geom2d_Geometry)) return CornerSide(name == "S1", made);
                if (t == typeof(gp_Pnt2d)) return Keep(new gp_Pnt2d(1, 1), made);
                if (t == typeof(bool)) return false;
                if (t == typeof(double)) return 2.0;
                return t == typeof(TopoDS_Edge) || t == typeof(TopoDS_Shape) ? InnerEdge(name.EndsWith('1'), made) : t == typeof(TopoDS_Vertex) ? Part(InnerEdge(name.EndsWith('1'), made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made) : null;
            case "TPrsStd_ConstraintTools": return t == typeof(Handle_TDataXtd_Constraint) ? TwoPartConstraint(call, made) : t == typeof(bool) ? false : null;
            case "OpenGl_LayerList": return t == typeof(Handle_OpenGl_Structure) ? Rendered(made) : t == typeof(int) ? name == "theNewLayerId" ? 1 : 0 : null;
            case "BiTgte_Blend": return t == typeof(int) ? 1 : null;
            case "Handle_Geom2dEval_AHTBezierCurve" or "Handle_GeomEval_AHTBezierCurve" or "Handle_GeomEval_AHTBezierSurface": // Four terms: three degrees, no angle.
                return t == typeof(int) ? 3 : t == typeof(double) ? 0.0 : t == typeof(NCollection_Array1_gp_Pnt) ? Points(4, made) : t == typeof(NCollection_Array1_gp_Pnt2d) ? Points2d(4, made)
                    : t == typeof(NCollection_Array1_double) ? Weights(4, made) : t == typeof(NCollection_Array2_gp_Pnt) ? Grid(4, 4, made) : t == typeof(NCollection_Array2_double) ? GridWeights(4, 4, made) : null;
            case "ProjLib" when call == "Project":
                if (t == typeof(gp_Pln)) return Keep(new gp_Pln(Upright(made)), made);
                if (t == typeof(gp_Cone)) return Keep(new gp_Cone(Upright(made), 0.5, 2), made);
                if (t == typeof(gp_Hypr)) return Keep(new gp_Hypr(Keep(new gp_Ax2(), made), 3, 2), made);
                return t != typeof(gp_Lin) ? null : member.GetParameters()[0].ParameterType == typeof(gp_Cone) // A line of the cone through (2, 0, 0), or one in the plane.
                    ? Keep(new gp_Lin(P(2, 0, 0, made), Keep(new gp_Dir(Math.Sin(0.5), 0, Math.Cos(0.5)), made)), made) : Keep(new gp_Lin(P(1, 2, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made);
            case "Handle_BRepAlgo_AsDes" when call == "Remove": return t == typeof(TopoDS_Shape) ? EdgeOf(BoxFace(0, made), made) : null;
            case "TDF_Label" when call == "ResumeAttribute": return t == typeof(Handle_TDF_Attribute) ? OfForgotten<Handle_TDF_Attribute>("forgotten attribute", made) : null;
            case "Standard_GUID" when t == typeof(nint): return HeldText("2a96b611-ec8b-11d0-bee7-080009dc3333");
            case "AppParCurves_MultiPoint": return t == typeof(int) ? 2 : null;
            case "ShapeConstruct" or "Handle_ShapeAlgo_AlgoContainer" when call == "ConvertSurfaceToBSpline":
                return t == typeof(double) ? name is "UL" or "VL" ? 1.0 : name.StartsWith("Tol", StringComparison.Ordinal) ? 1e-3 : 0.0 : t == typeof(GeomAbs_Shape) ? GeomAbs_Shape.GeomAbs_C1
                    : t == typeof(int) ? name == "MaxDegree" ? 8 : 10 : t == typeof(Handle_Geom_Surface) ? KindSurface("cylinder", made) : null;
            case "Handle_GeomFill_SectionLaw" when call == "CirclSection": return t == typeof(double) ? 0.5 : null;
            case "STEPConstruct_Styles" when call == "Style": return t == typeof(int) ? 1 : null;
            case "TNaming_NewShapeIterator" or "TNaming_OldShapeIterator":
                if (t == typeof(TNaming_NewShapeIterator) || t == typeof(TNaming_OldShapeIterator)) return EndReceiver(owner, call, made);
                return t == typeof(TopoDS_Shape) ? BoxFace(owner == "TNaming_NewShapeIterator" ? 0 : 1, made) : t == typeof(TDF_Label) ? Evolution(made) : null;
            case "Handle_OpenGl_FrameBuffer" when call == "ColorTexture": return t == typeof(int) ? 0 : null;
            case "Handle_OpenGl_View" when call == "SetZLayerSettings": return t == typeof(int) ? 0 : null;
            case "Handle_OpenGl_Context" when call == "ResizeViewport": return t == typeof(nint) ? Viewport(0, 0, 64, 64) : null;
            case "Handle_TopOpeBRepDS_Marker": return t == typeof(nint) ? (nint)0 : t == typeof(int) ? 0 : null; // No arguments: all marks.
            case "Handle_MeshVS_CommonSensitiveEntity": return t == typeof(int) ? name == "theIdx2" ? 1 : 0 : null;
            case "Handle_IGESDimen_GeneralModule": // The second case of its protocol: a basic dimension.
                return t == typeof(int) ? 2 : t == typeof(Handle_IGESData_IGESEntity) ? Keep(Dimension(made).AsIGESData_IGESEntity(), made) : t == typeof(Handle_Standard_Transient) ? Keep(Dimension(made).AsStandard_Transient(), made) : null;
            case "Handle_IGESControl_ActorWrite" or "Handle_STEPCAFControl_ActorWrite":
                if (t == typeof(Handle_Transfer_ProcessForFinder)) return Keep(FacetedProcess(made).AsTransfer_ProcessForFinder(), made);
                if (t == typeof(Handle_Transfer_FinderProcess)) return FacetedProcess(made);
                return t == typeof(Handle_Transfer_Finder) ? Keep(Keep(Handle_TransferBRep_ShapeMapper.Create(call == "TransferCompound" ? Fresh("Compound", made) : MeshedSolid(made)), made).AsTransfer_Finder(), made) : null;
            case "IGESDraw_ToolDrawingWithRotation": return t == typeof(Handle_IGESDraw_DrawingWithRotation) && call == "OwnCorrect" ? EmptyPlace(made) : null;
            case "BRepToIGES_BREntity" when call == "TransferShape": return t == typeof(TopoDS_Shape) ? BoxFace(0, made) : null;
            case "Geom2dToIGES_Geom2dCurve" when call == "Transfer2dCurve":
                return t == typeof(double) ? name == "Udeb" ? 0.0 : 1.0 : t == typeof(Handle_Geom2d_Curve) ? Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made).AsGeom2d_Curve(), made) : null;
            case "ExtremaPC_Curve" when t == typeof(Handle_GeomAdaptor_TransformedCurve):
                var moved = Keep(new gp_Trsf(), made);
                moved.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
                return Keep(Handle_GeomAdaptor_TransformedCurve.Create(CircleAt(0, 5, made), moved), made);
            case "ExtremaPC_Curve": return t == typeof(double) ? name == "theUMin" ? 0.0 : 1.0 : null;
            case "VrmlConverter_ShadedShape" when call == "ComputeNormal":
                return t == typeof(TopoDS_Face) ? BoxFace(0, made) : t == typeof(Poly_Connect) ? Keep(new Poly_Connect(TwoTriangles(made)), made) : Keep(new NCollection_Array1_gp_Dir(1, 4), made);
            case "TopOpeBRepDS_Dumper": return t == typeof(TopoDS_Shape) ? Keep(OperationData(made).Shape(1), made) : null;
            case "Handle_DDataStd_DrawDriver" when call == "DrawableConstraint": return TwoPartConstraint(call, made);
            case "StepToTopoDS_TranslateCompositeCurve" when t == typeof(Handle_Transfer_TransientProcess): return ReadProcess(made);
            case "StepToTopoDS_TranslateCompositeCurve" when t == typeof(Handle_StepGeom_CompositeCurve):
                var segment = Keep(Handle_StepGeom_CompositeCurveSegment.Create(), made);
                segment.Init(StepGeom_TransitionCode.StepGeom_tcDiscontinuous, true, Keep(TrimmedLine(made).AsStepGeom_Curve(), made));
                var segments = Keep(Handle_NCollection_HArray1_opencascade__handle_StepGeom_CompositeCurveSegment.Create(1, 1), made);
                segments.SetValue(1, segment);
                var composite = Keep(Handle_StepGeom_CompositeCurve.Create(), made);
                composite.Init(Word("composite", made), segments, StepData_Logical.StepData_LFalse);
                return composite;
            case HostedViewType:
                return t == typeof(int) ? 0 : t == typeof(Handle_Graphic3d_Structure) ? Keep(Handle_Graphic3d_Structure.Create(Keep(HostedViewer(made).StructureManager(), made)), made) : null;
            case HostedBufferType:
                return t == typeof(Handle_OpenGl_Context) ? HostedContext(made) : t == typeof(nint) ? HostedDevice(made) : t == typeof(bool) ? false : t == typeof(int) ? name == "theDepthFormat" ? 0x88F0 : call == "ColorTexture" ? 0 : 64 : null;
        }
        return null;
    }

    private static Handle_V3d_Viewer HostedViewer(List<IDisposable> made)
    {
        HostedView(made);
        return (Handle_V3d_Viewer)scene!["hosted viewer"];
    }

    // The sides of the corner of CornerBisector, moved inside by the offset of the tool.
    private static TopoDS_Edge InnerEdge(bool upright, List<IDisposable> made) => Shared(upright ? "inner upright edge" : "inner edge", () =>
    {
        var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(upright ? 2 : 0, upright ? 10 : 2), made), Keep(upright ? new gp_Dir2d(0, -1) : new gp_Dir2d(1, 0), made)), made);
        return Keep(new BRepBuilderAPI_MakeEdge(Keep(line.AsGeom2d_Curve(), made), KindSurface("plane", made), 0, 10), made).Edge(); // With its curve in the plane.
    }, made);

    private static Handle_TopOpeBRepDS_HDataStructure OperationData(List<IDisposable> made)
    {
        S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made); // It fills the structure.
        return S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made);
    }

    private static Handle_IGESDimen_BasicDimension Dimension(List<IDisposable> made)
    {
        gp_XY At(double x, double y) => Keep(new gp_XY(x, y), made);
        var dimension = Keep(Handle_IGESDimen_BasicDimension.Create(), made);
        dimension.Init(8, At(0, 0), At(2, 0), At(2, 1), At(0, 1));
        return dimension;
    }

    private static Handle_IGESDraw_DrawingWithRotation EmptyPlace(List<IDisposable> made) // A drawing of two views, one of which is missing.
    {
        var views = Keep(Handle_NCollection_HArray1_opencascade__handle_IGESData_ViewKindEntity.Create(1, 2), made);
        var view = Keep(Handle_IGESDraw_View.Create(), made);
        var none = Keep(new Handle_IGESGeom_Plane(), made);
        view.Init(1, 1, none, none, none, none, none, none);
        views.SetValue(1, Keep(view.AsIGESData_ViewKindEntity(), made));
        var places = Keep(Handle_NCollection_HArray1_gp_XY.Create(1, 2), made);
        var notes = Keep(Handle_NCollection_HArray1_opencascade__handle_IGESData_IGESEntity.Create(1, 1), made);
        notes.SetValue(1, Keep(Dimension(made).AsIGESData_IGESEntity(), made));
        var drawing = Keep(Handle_IGESDraw_DrawingWithRotation.Create(), made);
        drawing.Init(views, places, HeldReals(made, 0, 0), notes);
        return drawing;
    }

    private static nint Viewport(params int[] box)
    {
        nint address = Marshal.AllocHGlobal(box.Length * sizeof(int));
        Marshal.Copy(box, 0, address, box.Length);
        return address;
    }

    private static Handle_MeshVS_Mesh FlatMesh(List<IDisposable> made) // Four nodes and two triangles, all of which can be selected.
    {
        var source = Keep(Handle_XSDRAWSTL_DataSource.Create(TwoTriangles(made)), made);
        var mesh = Keep(Handle_MeshVS_Mesh.Create(), made);
        mesh.SetDataSource(Keep(source.AsMeshVS_DataSource(), made));
        mesh.SetHiddenNodes(Keep(Handle_TColStd_HPackedMapOfInteger.Create(), made)); // None: without a map every node is hidden.
        return mesh;
    }

    private static readonly Dictionary<string, nint> heldTexts = [];

    private static nint HeldText(string text) // UTF-16 text that stays until the child ends.
    {
        if (!heldTexts.TryGetValue(text, out nint address)) heldTexts[text] = address = Marshal.StringToHGlobalUni(text);
        return address;
    }
}
