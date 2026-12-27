// Step 13 of the sweep, seventh batch: the rest of the display (viewer, view, context, interactive objects, structures, selection) and of the
// mesh data. A receiver is in the state that the member expects: an iteration has started, an object is shown, something has been picked.
using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

internal static partial class SweepCases
{
    private static readonly string[] SceneTypes7 =
    {
        "Handle_V3d_Viewer", "Handle_V3d_View", "Handle_AIS_InteractiveContext", "Handle_AIS_Shape", "Handle_AIS_ColoredShape", "Handle_AIS_TexturedShape", "Handle_AIS_Manipulator",
        "Handle_AIS_Plane", "Handle_AIS_RubberBand", "Handle_AIS_Selection", "Handle_AIS_Trihedron", "Handle_AIS_ViewCube", "Handle_AIS_ViewCubeOwner", "AIS_ViewController",
        "Handle_AIS_Animation", "Handle_AIS_AnimationAxisRotation", "Handle_AIS_AnimationCamera", "Handle_AIS_AnimationObject", "Handle_AIS_BaseAnimationObject",
        "Handle_Graphic3d_CLight", "Handle_Graphic3d_CStructure", "Handle_Graphic3d_CView", "Handle_Graphic3d_Structure", "Handle_Prs3d_PresentationShadow", "Handle_PrsMgr_Presentation",
        "Handle_Graphic3d_GraphicDriver", "Handle_Graphic3d_ClipPlane", "Handle_Graphic3d_CubeMapSeparate", "Handle_Graphic3d_HatchStyle", "Handle_Graphic3d_MarkerImage",
        "Handle_Graphic3d_LightSet", "Graphic3d_LightSet_Iterator", "Graphic3d_PBRMaterial", "Handle_Graphic3d_SequenceOfHClipPlane", "Handle_Graphic3d_TextureSet",
        "Handle_Graphic3d_TransformPers", "Handle_PrsMgr_PresentationManager", "Handle_PrsDim_AngleDimension", "Handle_PrsDim_RadiusDimension", "Handle_PrsDim_EqualDistanceRelation",
        "Handle_Image_PixMapData", "Handle_Font_TextFormatter", "Handle_Font_SystemFont", "StdPrs_HLRToolShape", "StdPrs_ToolRFace", "StdPrs_ShapeTool", "StdPrs_ShadedShape",
        "SelectMgr_SelectableObjectSet", "SelectMgr_SelectableObjectSet_Iterator", "SelectMgr_BVHThreadPool_Sentry", "Handle_SelectMgr_AxisIntersector", "Handle_SelectMgr_BaseFrustum",
        "Handle_SelectMgr_BaseIntersector", "Handle_SelectMgr_Frustum_4_", "Handle_SelectMgr_RectangularFrustum", "Handle_SelectMgr_TriangularFrustumSet", "Handle_Poly_CoherentTriangulation",
        "Handle_Poly_MergeNodesTool", "Poly_ArrayOfNodes", "Poly_ArrayOfUVNodes", "Handle_MeshVS_SensitiveQuad", "Handle_MeshVS_VectorPrsBuilder", "Prs3d_BndBox", "Prs3d_ToolQuadric",
    };

    private static readonly string[] MeshTypes7 =
    {
        "BRepMesh_CircleInspector", "BRepMesh_VertexInspector", "BRepMesh_CircleTool", "Handle_BRepMesh_VertexTool", "BRepMesh_Delaun", "Handle_BRepMesh_DataStructureOfDelaun",
        "Handle_BRepMesh_MeshTool", "BRepMesh_MeshTool_NodeClassifier", "Handle_BRepMesh_SelectorOfDataStructureOfDelaun", "Handle_BRepMesh_ShapeVisitor", "Handle_IMeshTools_ShapeVisitor",
        "Handle_BRepMeshData_Edge", "Handle_BRepMeshData_Face", "Handle_BRepMeshData_Model", "Handle_BRepMeshData_Wire", "Handle_IMeshData_Edge", "Handle_IMeshData_Face",
        "Handle_IMeshData_Wire", "Handle_IMeshData_ParametersList", "BRepMesh_DefaultRangeSplitter", "BRepMesh_UVParamRangeSplitter", "BRepMesh_SphereRangeSplitter",
        "BRepMesh_TorusRangeSplitter", "BRepMesh_ConeRangeSplitter", "BRepMesh_CylinderRangeSplitter", "BRepMesh_NURBSRangeSplitter",
    };

    // Parameters that are the address of memory of the caller: an array of coordinates, or none.
    private static bool IsCallerMemory(ParameterInfo p) =>
        p.ParameterType == typeof(nint) && (p.Name is "theInside" or "theBox" or "theAnchor" or "theElemNodes" || ApplicationTypes.Contains(p.Member.DeclaringType!.Name)
                                                 || p.Name == "theArgVec" && DrawingTypes.Contains(p.Member.DeclaringType!.Name)
                                                 || RestMemory.Contains(p.Member.DeclaringType!.Name));

    private sealed class CallerMemory : IDisposable
    {
        internal nint Address { get; private set; }

        internal CallerMemory(params double[] values)
        {
            Address = Marshal.AllocHGlobal(values.Length * sizeof(double));
            Marshal.Copy(values, 0, Address, values.Length);
        }

        public void Dispose()
        {
            Marshal.FreeHGlobal(Address);
            Address = 0;
        }
    }

    // ---- Display

    private static Handle_AIS_InteractiveContext Context(List<IDisposable> made) => S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made);

    private static Handle_AIS_InteractiveObject ShownShape(List<IDisposable> made)
    {
        Context(made); // It shows the shape.
        return Shared("shown shape", () => S<Handle_AIS_Shape>("Handle_AIS_Shape", made).AsAIS_InteractiveObject(), made);
    }

    private static T Show<T>(T item, Func<T, Handle_AIS_InteractiveObject> upcast, int mode, List<IDisposable> made) where T : IDisposable
    {
        Keep(item, made);
        Context(made).Display(Keep(upcast(item), made), mode, 0, false);
        return item;
    }

    private static Handle_AIS_ViewCube Cube(List<IDisposable> made) => Shared("view cube", () =>
    {
        S<Handle_V3d_View>("Handle_V3d_View", made);
        Handle_AIS_ViewCube cube = Handle_AIS_ViewCube.Create();
        Context(made).Display(Keep(cube.AsAIS_InteractiveObject(), made), 0, 0, false);
        Context(made).MoveTo(32, 24, S<Handle_V3d_View>("Handle_V3d_View", made), false); // The context keeps the view.
        return cube;
    }, made);

    private static Handle_Image_PixMap Picture(Image_Format format, ulong size, List<IDisposable> made)
    {
        Handle_Image_PixMap picture = Keep(Handle_Image_PixMap.Create(), made);
        picture.InitZero(format, size, size);
        return picture;
    }

    private static IDisposable? SceneReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "Handle_V3d_Viewer":
                Handle_V3d_Viewer viewer = S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made);
                if (call.Contains("View", StringComparison.Ordinal)) S<Handle_V3d_View>("Handle_V3d_View", made);
                viewer.InitActiveLights();
                viewer.InitDefinedLights();
                viewer.InitActiveViews();
                viewer.InitDefinedViews();
                return viewer;
            case "Handle_V3d_View" when call == "SetWindow": // Within the scene's view, which is its argument.
                Handle_V3d_View inner = Keep(S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made).CreateView(), made);
                sceneCleanup!.Add(inner.Remove);
                return inner;
            case "Handle_V3d_View":
                Handle_V3d_View view = S<Handle_V3d_View>("Handle_V3d_View", made);
                view.SetLightOn();
                view.InitActiveLights();
                return view;
            case "Handle_AIS_InteractiveContext":
                Handle_AIS_InteractiveContext picked = S<Handle_AIS_InteractiveContext>("picked", made);
                picked.InitSelected();
                return picked;
            case "Handle_AIS_Shape":
                ShownShape(made);
                return S<Handle_AIS_Shape>("Handle_AIS_Shape", made);
            case "Handle_AIS_ColoredShape": return Show(Handle_AIS_ColoredShape.Create(S<TopoDS_Shape>("box2", made)), s => s.AsAIS_InteractiveObject(), 1, made);
            case "Handle_AIS_TexturedShape":
                Handle_AIS_TexturedShape textured = Keep(Handle_AIS_TexturedShape.Create(S<TopoDS_Shape>("box2", made)), made);
                textured.SetTexturePixMap(Pixels(made));
                textured.SetDisplayMode(3); // Presentation() returns the one of this mode.
                return Show(textured, s => s.AsAIS_InteractiveObject(), 3, made);
            case "Handle_AIS_Manipulator":
                Handle_AIS_InteractiveObject held = ShownShape(made);
                S<Handle_V3d_View>("Handle_V3d_View", made);
                Handle_AIS_Manipulator manipulator = Keep(Handle_AIS_Manipulator.Create(), made);
                manipulator.Attach(held);
                return manipulator;
            case "Handle_AIS_Plane":
                return Show(Handle_AIS_Plane.Create(Keep(Handle_Geom_Plane.Create(Keep(new gp_Pln(0, 0, 1, 0), made)), made)), s => s.AsAIS_InteractiveObject(), 0, made);
            case "Handle_AIS_RubberBand":
                Handle_AIS_RubberBand band = Handle_AIS_RubberBand.Create();
                band.AddPoint(Keep(new NCollection_Vec2_int_(1, 1), made));
                band.AddPoint(Keep(new NCollection_Vec2_int_(9, 9), made));
                return band;
            case "Handle_AIS_Selection":
                Handle_AIS_Selection selection = S<Handle_AIS_Selection>("Handle_AIS_Selection", made);
                selection.Init();
                return selection;
            case "Handle_AIS_Trihedron":
                return Show(Handle_AIS_Trihedron.Create(Keep(Handle_Geom_Axis2Placement.Create(Keep(new gp_Ax2(P(0, 0, 0, made), Up(made)), made)), made)), s => s.AsAIS_InteractiveObject(), 0, made);
            case "Handle_AIS_ViewCube": return Cube(made);
            case "Handle_AIS_ViewCubeOwner": return Handle_AIS_ViewCubeOwner.Create(Cube(made), V3d_TypeOfOrientation.V3d_Xpos);
            case "Handle_AIS_Animation": return Timed(Handle_AIS_Animation.Create(Title(made)), a => a, made);
            case "Handle_AIS_AnimationCamera":
                return Timed(Handle_AIS_AnimationCamera.Create(Title(made), S<Handle_V3d_View>("Handle_V3d_View", made)), a => a.AsAIS_Animation(), made);
            case "Handle_AIS_AnimationObject" or "Handle_AIS_BaseAnimationObject":
                Handle_AIS_AnimationObject moved = Timed(Handle_AIS_AnimationObject.Create(Title(made), Context(made), ShownShape(made), Keep(new gp_Trsf(), made), Keep(new gp_Trsf(), made)), a => a.AsAIS_Animation(), made);
                return name == "Handle_AIS_AnimationObject" ? moved : SceneUpcast(moved, moved.AsAIS_BaseAnimationObject());
            case "Handle_AIS_AnimationAxisRotation":
                return Timed(Handle_AIS_AnimationAxisRotation.Create(Title(made), Context(made), ShownShape(made), Keep(new gp_Ax1(P(0, 0, 0, made), Up(made)), made), 0, 1), a => a.AsAIS_Animation(), made);
            case "Handle_Graphic3d_CLight": return Handle_Graphic3d_CLight.Create(Graphic3d_TypeOfLightSource.Graphic3d_TypeOfLightSource_Spot);
            case "Handle_Graphic3d_GraphicDriver" when call == "RemoveZLayer":
                Handle_Graphic3d_GraphicDriver driver = S<Handle_Graphic3d_GraphicDriver>("Handle_Graphic3d_GraphicDriver", made);
                driver.InsertLayerAfter(7, Keep(new Graphic3d_ZLayerSettings(), made), 0);
                return driver;
            case "Handle_Graphic3d_LightSet": return Lamps(made);
            case "Graphic3d_LightSet_Iterator": return Graphic3d_LightSet_Iterator.Create(Lamps(made));
            case "Handle_Graphic3d_SequenceOfHClipPlane": return Planes(made);
            case "Handle_Graphic3d_TextureSet": return Handle_Graphic3d_TextureSet.Create(2);
            case "Handle_Graphic3d_TransformPers": return Handle_Graphic3d_TransformPers.Create(Graphic3d_TransModeFlags.Graphic3d_TMF_ZoomPers, P(1, 2, 3, made));
            case "Handle_Image_PixMapData":
                Handle_Image_PixMapData data = Handle_Image_PixMapData.Create();
                data.SetAllocator(Keep(Handle_NCollection_BaseAllocator.CommonBaseAllocator(), made));
                return data;
            case "Handle_Font_TextFormatter":
                Handle_Font_FTFont font = Keep(Handle_Font_FTFont.Create(), made);
                font.FindAndInit(Keep(new TCollection_AsciiString("Arial"), made), Font_FontAspect.Font_FontAspect_Regular, Keep(new Font_FTFontParams(16, 72), made), Font_StrictLevel.Font_StrictLevel_Any); // Without that font, the one within OCCT.
                Handle_Font_TextFormatter formatter = Keep(Handle_Font_TextFormatter.Create(), made);
                formatter.Append(Keep(new NCollection_UtfString_char_("one\ntwo words"), made), font);
                formatter.Format();
                return formatter;
            case "StdPrs_HLRToolShape":
                var hidden = Keep(new StdPrs_HLRToolShape(S<TopoDS_Shape>("TopoDS_Shape", made), Keep(new HLRAlgo_Projector(Keep(new gp_Ax2(P(0, 0, 0, made), Keep(new gp_Dir(1, 1, 1), made)), made)), made)), made);
                bool covered = call.Contains("Hidden", StringComparison.Ordinal);
                for (int i = 1; i <= hidden.NbEdges(); i++)
                {
                    if (covered) hidden.InitHidden(i);
                    else hidden.InitVisible(i);
                    if (covered ? hidden.MoreHidden() : hidden.MoreVisible()) break;
                }
                return hidden;
            case "StdPrs_ToolRFace":
                var around = Keep(new StdPrs_ToolRFace(Keep(Handle_BRepAdaptor_Surface.Create(S<TopoDS_Face>("TopoDS_Face", made)), made)), made);
                around.Init();
                return around;
            case "StdPrs_ShapeTool":
                var pieces = Keep(new StdPrs_ShapeTool(S<TopoDS_Shape>("TopoDS_Shape", made), true), made);
                pieces.InitFace();
                pieces.InitCurve();
                pieces.InitVertex();
                return pieces;
            case "SelectMgr_SelectableObjectSet": return Selectables(made);
            case "SelectMgr_SelectableObjectSet_Iterator": return SelectMgr_SelectableObjectSet_Iterator.Create(Selectables(made));
            case "SelectMgr_BVHThreadPool_Sentry": // It locks when it is made.
                var sentry = Keep(new SelectMgr_BVHThreadPool_Sentry(Keep(Handle_SelectMgr_BVHThreadPool.Create(1), made)), made);
                if (call == "Lock") sentry.Unlock();
                return sentry;
            case "Handle_SelectMgr_AxisIntersector":
                Handle_SelectMgr_AxisIntersector axis = Handle_SelectMgr_AxisIntersector.Create();
                axis.Init(Keep(new gp_Ax1(P(1, 1, -50, made), Up(made)), made));
                axis.Build();
                return axis;
            case "Poly_ArrayOfNodes": return call == "SetDoublePrecision" ? new Poly_ArrayOfNodes() : new Poly_ArrayOfNodes(4);
            case "Poly_ArrayOfUVNodes": return call == "SetDoublePrecision" ? new Poly_ArrayOfUVNodes() : new Poly_ArrayOfUVNodes(4);
        }
        return null;
    }

    private static TCollection_AsciiString Title(List<IDisposable> made) => Keep(new TCollection_AsciiString("sweep"), made);

    private static T Timed<T>(T animation, Func<T, Handle_AIS_Animation> upcast, List<IDisposable> made) where T : class, IDisposable
    {
        Keep(animation, made);
        Handle_AIS_Animation timer = upcast(animation);
        if (!ReferenceEquals(timer, animation)) Keep(timer, made);
        timer.SetOwnDuration(1);
        timer.StartTimer(0, 1, true, false);
        return animation;
    }

    private static Handle_Graphic3d_LightSet Lamps(List<IDisposable> made) => Shared("lamps", () =>
    {
        Handle_Graphic3d_LightSet lamps = Handle_Graphic3d_LightSet.Create();
        lamps.Add(Keep(Handle_Graphic3d_CLight.Create(Graphic3d_TypeOfLightSource.Graphic3d_TypeOfLightSource_Directional), made));
        lamps.Add(Keep(Handle_Graphic3d_CLight.Create(Graphic3d_TypeOfLightSource.Graphic3d_TypeOfLightSource_Spot), made));
        return lamps;
    }, made);

    private static SelectMgr_SelectableObjectSet Selectables(List<IDisposable> made) => Shared("selectables", () =>
    {
        var objects = new SelectMgr_SelectableObjectSet();
        ShownShape(made);
        objects.Append(Keep(S<Handle_AIS_Shape>("Handle_AIS_Shape", made).AsSelectMgr_SelectableObject(), made));
        return objects;
    }, made);

    private static object? SceneArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (t == typeof(nint))
            return name switch
            {
                "theBox" => Keep(new CallerMemory(Enumerable.Range(0, 8).SelectMany(i => new double[] { i >> 2, i >> 1 & 1, i & 1 }).ToArray()), made).Address,
                "theElemNodes" => Keep(new CallerMemory(0, 0, 0, 1, 0, 0, 0, 1, 0), made).Address,
                _ => (nint)0,
            };
        if (t == typeof(Prs3d_DatumParts)) return Prs3d_DatumParts.Prs3d_DatumParts_XAxis;
        switch (t.Name)
        {
            case "Handle_Prs3d_Presentation" when receiver is Handle_AIS_TexturedShape painted: return painted.Presentation();
            case "Handle_AIS_InteractiveObject" or "Handle_PrsMgr_PresentableObject" or "Handle_SelectMgr_SelectableObject":
                Handle_AIS_InteractiveObject shown = ShownShape(made);
                Handle_AIS_Shape shape = S<Handle_AIS_Shape>("Handle_AIS_Shape", made);
                if (call.StartsWith("Unset", StringComparison.Ordinal))
                {
                    shape.SetColor(Keep(new Quantity_Color(0.5, 0.2, 0.1, Quantity_TypeOfColor.Quantity_TOC_RGB), made));
                    shape.SetWidth(3);
                }
                if (call == "PolygonOffsets") shape.SetPolygonOffsets(1, 1, 1);
                return t.Name switch { "Handle_AIS_InteractiveObject" => shown, "Handle_PrsMgr_PresentableObject" => shown.AsPrsMgr_PresentableObject(), _ => shape.AsSelectMgr_SelectableObject() };
            case "Handle_AIS_ViewCubeOwner": return Handle_AIS_ViewCubeOwner.Create(Cube(made), V3d_TypeOfOrientation.V3d_Xpos);
            case "Handle_AIS_ViewCube": return Cube(made);
            case "Handle_Graphic3d_Structure": return Handle_Graphic3d_Structure.Create(Structures(made));
            case "Handle_TopLoc_Datum3D":
                var shift = Keep(new gp_Trsf(), made);
                shift.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
                return Handle_TopLoc_Datum3D.Create(shift);
            case "NCollection_Vec4_double_" when owner == "Handle_Graphic3d_ClipPlane": return new NCollection_Vec4_double_(0, 0, 1, -5);
            case "NCollection_Array1_opencascade__handle_Image_PixMap":
                var sides = Keep(new NCollection_Array1_opencascade__handle_Image_PixMap(0, 5), made);
                for (int i = 0; i < 6; i++) sides.SetValue(i, Picture(Image_Format.Image_Format_RGB, 4, made));
                return sides;
            case "Handle_Image_PixMap":
                return owner switch
                {
                    "Handle_Graphic3d_HatchStyle" => Picture(Image_Format.Image_Format_Gray, 32, made),
                    "Graphic3d_PBRMaterial" => Picture(Image_Format.Image_Format_RGF, 4, made),
                    "Handle_Graphic3d_MarkerImage" => Picture(name == "theImageAlpha" ? Image_Format.Image_Format_Alpha : Image_Format.Image_Format_RGBA, 4, made),
                    _ => Pixels(made),
                };
            case "Handle_Graphic3d_TextureMap":
                Handle_Graphic3d_Texture2D texture = Keep(Handle_Graphic3d_Texture2D.Create(Pixels(made)), made);
                return texture.AsGraphic3d_TextureMap();
            case "Handle_Graphic3d_ArrayOfSegments": return Handle_Graphic3d_ArrayOfSegments.Create(8, 24);
            case "Handle_Graphic3d_ArrayOfTriangles" when owner == "Prs3d_ToolQuadric": return new Handle_Graphic3d_ArrayOfTriangles(); // Null: the tool makes it.
            case "TCollection_AsciiString" when owner == "Handle_Font_SystemFont": return new TCollection_AsciiString("Arial");
            case "TopoDS_Compound":
                var compound = Keep(new TopoDS_Compound(), made);
                Keep(new BRep_Builder(), made).MakeCompound(compound);
                return compound;
            case "TopoDS_Face" when owner == "Handle_PrsDim_AngleDimension" && member.GetParameters().Length == 1: return KindFace("cone", made);
            case "TopoDS_Vertex" when owner == "Handle_PrsDim_AngleDimension":
                return Corner(name.Contains("First", StringComparison.Ordinal) ? P(10, 0, 0, made) : name.Contains("Second", StringComparison.Ordinal) ? P(0, 0, 0, made) : P(0, 10, 0, made), made);
            case "TopoDS_Edge" when owner == "Handle_PrsDim_EqualDistanceRelation":
                double across = name == "FirstEdge" ? 0 : 10;
                return StraightEdge(P(0, across, 0, made), P(10, across, 0, made), made);
            case "TopoDS_Vertex" when owner == "Handle_PrsDim_EqualDistanceRelation": return Corner(name == "FirstVertex" ? P(0, 0, 0, made) : P(10, 5, 0, made), made);
            case "TopoDS_Shape" when owner == "Handle_PrsDim_EqualDistanceRelation": return name == "FirstShape" ? StraightEdge(P(0, 0, 0, made), P(10, 0, 0, made), made) : Corner(P(5, 10, 0, made), made);
            case "Handle_Geom_Plane": return Handle_Geom_Plane.Create(Keep(new gp_Pln(0, 0, 1, 0), made));
            case "gp_Circ": return Circle(made);
            case "SelectMgr_SelectableObjectSet": return Selectables(made);
            case "Poly_CoherentTriangle" when receiver is Handle_Poly_CoherentTriangulation coherent: return coherent.Triangle(0);
            case "Poly_ArrayOfNodes": return new Poly_ArrayOfNodes(4);
            case "Poly_ArrayOfUVNodes": return new Poly_ArrayOfUVNodes(4);
            case "NCollection_Array1_gp_Pnt":
                var corners = Keep(new NCollection_Array1_gp_Pnt(1, owner == "Handle_MeshVS_VectorPrsBuilder" ? 16 : 4), made);
                for (int i = 0; i < corners.Length(); i++) corners.SetValue(i + 1, P(i is 1 or 2 ? 10 : 0, i / 2 * 10, 0, made));
                return corners;
        }
        if (t == typeof(int))
            return name switch
            {
                "theLayerId" or "theLayerIndex" => call == "RemoveZLayer" ? 7 : 0,
                "theNbNodes" => 3,
                "iNode0" or "iNode1" or "iNode2" when receiver is Handle_Poly_CoherentTriangulation triangles => Keep(triangles.Triangle(0), made).Node(name[5] - '0'),
                "theIdx" or "theIdx1" or "theIdx2" or "theAxis" when owner == "Handle_Select3D_InteriorSensitivePointSet" => 1,
                _ => owner is "Handle_AIS_Manipulator" or "Handle_Graphic3d_LightSet" ? 1 : 0,
            };
        if (t == typeof(uint) && owner == "Graphic3d_PBRMaterial") return 4u;
        if (t == typeof(float) && owner == "Handle_Graphic3d_CLight") return 0.5f;
        return null;
    }

    private static TopoDS_Vertex Corner(gp_Pnt at, List<IDisposable> made) => Keep(Keep(new BRepBuilderAPI_MakeVertex(at), made).Vertex(), made);

    // ---- Mesh data

    private static Handle_NCollection_IncAllocator MeshMemory(List<IDisposable> made) => Shared("mesh memory", () => Handle_NCollection_IncAllocator.Create(), made);

    private static string SplitterKind(string owner) => owner switch
    {
        "BRepMesh_SphereRangeSplitter" => "sphere", "BRepMesh_TorusRangeSplitter" => "torus", "BRepMesh_ConeRangeSplitter" => "cone", "BRepMesh_CylinderRangeSplitter" => "cylinder",
        "BRepMesh_DefaultRangeSplitter" => "plane", _ => "bspline",
    };

    private static Handle_IMeshData_Face MeshFace(string kind, List<IDisposable> made) => Shared("mesh face " + kind, () =>
    {
        Handle_BRepMeshData_Face face = Keep(Handle_BRepMeshData_Face.Create(KindFace(kind, made), MeshMemory(made)), made);
        face.SetDeflection(0.1);
        return face.AsIMeshData_Face();
    }, made);

    private static Handle_BRepMeshData_Edge MeshEdge(List<IDisposable> made) => Shared("mesh data edge", () =>
    {
        Handle_BRepMeshData_Edge edge = Handle_BRepMeshData_Edge.Create(EdgeOf(KindFace("plane", made), made), MeshMemory(made));
        Keep(edge.AddPCurve(MeshFace("plane", made), TopAbs_Orientation.TopAbs_FORWARD), made);
        return edge;
    }, made);

    private static TopoDS_Face VisitedFace(List<IDisposable> made) => Shared("visited face", () => KindFace("plane", made), made); // The visitor finds the edges by address.

    private static TopoDS_Wire MeshedWire(List<IDisposable> made) => (TopoDS_Wire)Part(KindFace("plane", made), TopAbs_ShapeEnum.TopAbs_WIRE, 0, made);

    private static IDisposable? MeshReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "BRepMesh_CircleInspector":
                var circles = Keep(new BRepMesh_CircleInspector(1e-3, 4, MeshMemory(made)), made);
                circles.Bind(0, Keep(new BRepMesh_Circle(Keep(new gp_XY(0, 0), made), 2), made));
                circles.Bind(1, Keep(new BRepMesh_Circle(Keep(new gp_XY(1, 0), made), 2), made));
                circles.SetPoint(Keep(new gp_XY(0.5, 0), made));
                return circles;
            case "BRepMesh_VertexInspector":
                var corners = Keep(new BRepMesh_VertexInspector(MeshMemory(made)), made);
                corners.SetTolerance(0.1);
                for (int i = 1; i <= 3; i++) corners.Add(MeshVertex(i, 0, i, made));
                corners.SetPoint(Keep(new gp_XY(1, 0), made));
                return corners;
            case "BRepMesh_CircleTool":
                var around = Keep(new BRepMesh_CircleTool(MeshMemory(made)), made);
                around.Init(10);
                around.SetMinMaxSize(Keep(new gp_XY(0, 0), made), Keep(new gp_XY(10, 10), made));
                around.SetCellSize(5);
                around.Bind(1, Keep(new gp_XY(0, 0), made), Keep(new gp_XY(4, 0), made), Keep(new gp_XY(0, 4), made));
                return around;
            case "BRepMesh_Delaun": return new BRepMesh_Delaun(Triangles(made), 2, 2, true);
            case "Handle_BRepMesh_MeshTool": return Handle_BRepMesh_MeshTool.Create(Triangles(made));
            case "BRepMesh_MeshTool_NodeClassifier": return BRepMesh_MeshTool_NodeClassifier.Create(MeshLink(1, 2, made), Triangles(made));
            case "Handle_BRepMesh_ShapeVisitor" or "Handle_IMeshTools_ShapeVisitor":
                TopoDS_Face seen = VisitedFace(made);
                Handle_BRepMeshData_Model empty = Keep(Handle_BRepMeshData_Model.Create(seen), made);
                Handle_BRepMesh_ShapeVisitor visitor = Keep(Handle_BRepMesh_ShapeVisitor.Create(Keep(empty.AsIMeshData_Model(), made)), made);
                if (call == "Visit")
                    for (int i = 0; i < 4; i++) visitor.Visit(EdgeOf(seen, made, i));
                return name == "Handle_BRepMesh_ShapeVisitor" ? visitor : SceneUpcast(visitor, visitor.AsIMeshTools_ShapeVisitor());
            case "Handle_BRepMeshData_Edge": return MeshEdge(made);
            case "Handle_IMeshData_Edge": return SceneUpcast(MeshEdge(made), MeshEdge(made).AsIMeshData_Edge());
            case "Handle_BRepMeshData_Wire" or "Handle_IMeshData_Wire":
                Handle_BRepMeshData_Wire wire = Keep(Handle_BRepMeshData_Wire.Create(MeshedWire(made), 4, MeshMemory(made)), made);
                wire.AddEdge(Keep(MeshEdge(made).AsIMeshData_Edge(), made), TopAbs_Orientation.TopAbs_FORWARD);
                return name == "Handle_BRepMeshData_Wire" ? wire : SceneUpcast(wire, wire.AsIMeshData_Wire());
            case "Handle_BRepMeshData_Face" or "Handle_IMeshData_Face":
                Handle_BRepMeshData_Face face = Keep(Handle_BRepMeshData_Face.Create(KindFace("plane", made), MeshMemory(made)), made);
                Keep(face.AddWire(MeshedWire(made), 4), made);
                return name == "Handle_BRepMeshData_Face" ? face : SceneUpcast(face, face.AsIMeshData_Face());
            case "Handle_BRepMeshData_Model":
                Handle_BRepMeshData_Model model = Keep(Handle_BRepMeshData_Model.Create(KindFace("plane", made)), made);
                Keep(model.AddEdge(EdgeOf(KindFace("plane", made), made)), made);
                Keep(model.AddFace(KindFace("plane", made)), made);
                return model;
            case "Handle_IMeshData_ParametersList":
                Handle_BRepMeshData_Curve curve = Keep(Handle_BRepMeshData_Curve.Create(MeshMemory(made)), made);
                for (int i = 0; i < 3; i++) curve.AddPoint(P(i, 0, 0, made), i);
                return SceneUpcast(curve, curve.AsIMeshData_ParametersList());
            case "BRepMesh_DefaultRangeSplitter": return Split(new BRepMesh_DefaultRangeSplitter(), name, call, made);
            case "BRepMesh_UVParamRangeSplitter": return Split(new BRepMesh_UVParamRangeSplitter(), name, call, made);
            case "BRepMesh_SphereRangeSplitter": return Split(new BRepMesh_SphereRangeSplitter(), name, call, made);
            case "BRepMesh_TorusRangeSplitter": return Split(new BRepMesh_TorusRangeSplitter(), name, call, made);
            case "BRepMesh_ConeRangeSplitter": return Split(new BRepMesh_ConeRangeSplitter(), name, call, made);
            case "BRepMesh_CylinderRangeSplitter": return Split(new BRepMesh_CylinderRangeSplitter(), name, call, made);
            case "BRepMesh_NURBSRangeSplitter": return Split(new BRepMesh_NURBSRangeSplitter(), name, call, made);
        }
        return null;
    }

    private static T Split<T>(T splitter, string name, string call, List<IDisposable> made) where T : BRepMesh_DefaultRangeSplitter
    {
        Keep(splitter, made);
        splitter.Reset(MeshFace(SplitterKind(name), made), MeshParameters(made));
        foreach ((double u, double v) in new[] { (0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9) }) splitter.AddPoint(Keep(new gp_Pnt2d(u, v), made));
        if (call != "AdjustRange") splitter.AdjustRange();
        return splitter;
    }

    private static object? MeshArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        switch (t.Name)
        {
            case "Handle_IMeshData_Face": return MeshFace(owner.EndsWith("Splitter", StringComparison.Ordinal) ? SplitterKind(owner) : "plane", made);
            case "IMeshTools_Parameters": return MeshParameters(made);
            case "TopoDS_Face": return owner.EndsWith("ShapeVisitor", StringComparison.Ordinal) ? VisitedFace(made) : KindFace("plane", made);
            case "TopoDS_Edge": return EdgeOf(KindFace("plane", made), made);
            case "BRepMesh_Edge" when owner == "BRepMesh_MeshTool_NodeClassifier": return MeshLink(1, 2, made);
            case "TopoDS_Wire": return MeshedWire(made);
            case "Handle_BRepMesh_DataStructureOfDelaun": return Triangles(made);
            case "BRepMesh_Vertex" when receiver is BRepMesh_Delaun mesh: return call == "RemoveVertex" ? mesh.GetVertex(1) : MeshVertex(0.5, 0.2, 9, made);
            case "gp_Pnt2d": return new gp_Pnt2d(0.5, 0.5);
            case "gp_XY" when owner == "BRepMesh_CircleTool": return new gp_XY(1, 1);
        }
        if (t == typeof(int))
            return owner switch
            {
                "BRepMesh_CircleInspector" or "BRepMesh_VertexInspector" or "BRepMesh_CircleTool" or "Handle_BRepMesh_DataStructureOfDelaun" or "Handle_BRepMesh_VertexTool"
                    or "Handle_BRepMesh_SelectorOfDataStructureOfDelaun" => 1,
                "Handle_BRepMesh_MeshTool" => name switch { "thePoint1" => 2, "thePoint2" => 4, "thePoint3" => 3, _ => 1 },
                "BRepMesh_MeshTool_NodeClassifier" => 3,
                "BRepMesh_Delaun" => name.Contains("Cells", StringComparison.Ordinal) ? 2 : 1,
                _ => 0,
            };
        if (t == typeof(double) && call == "Contains") return 1e-6;
        return null;
    }
}
