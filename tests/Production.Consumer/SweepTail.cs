using OCCT;

// Step 13, eighth batch: types whose objects only one other class hands out, and members that need a state the earlier batches left out.
internal static partial class SweepCases
{
    private static readonly HashSet<string> TailTypes = new(StringComparer.Ordinal)
    {
        "BRepGraph_LayerLock_ScopedOwnerEdit", "BRepGraph_SupplementIterator", "NCollection_ForwardRangeIterator_BRepGraph_SupplementIterator_",
        "Handle_BRepGraph_LayerDeferred", "Handle_BRepGraph_LayerHistory", "Handle_BRepGraph_LayerLock",
        "Handle_Media_PlayerContext", "Handle_Graphic3d_ShaderVariable", "Handle_XBRepMesh_Factory",
        "IGESSolid_TopoBuilder", "MeshTest_CheckTopology", "TopOpeBRep_WPointInter", "Handle_DDataStd_DrawPresentation", "Handle_Transfer_ActorDispatch",
        "TopOpeBRepBuild_EdgeBuilder", "TopOpeBRepBuild_AreaBuilder", "TopOpeBRepBuild_Area1dBuilder", "TopOpeBRepBuild_Area2dBuilder", "TopOpeBRepBuild_Area3dBuilder",
        "TopOpeBRepBuild_FaceAreaBuilder", "TopOpeBRepBuild_SolidAreaBuilder", "IntPolyh_Triangle",
    };

    // ---- The graph's layers

    private static T GraphPart<T>(List<IDisposable> made) where T : class => (T)GraphValue(typeof(T), made)!;

    private static Standard_GUID LockOwner(List<IDisposable> made) => Shared("lock owner", () => new Standard_GUID("2a96b611-ec8b-11d0-bee7-080009dc3333"), made);

    private static BRepGraph_ItemId LockedFace(List<IDisposable> made) => Shared("locked face", () =>
    {
        var item = new BRepGraph_ItemId(GraphPart<BRepGraph_NodeId>(made));
        GraphPart<Handle_BRepGraph_LayerLock>(made).SetOwner(item, LockOwner(made));
        return item;
    }, made);

    private static BRepGraph_LayerLock_ScopedOwnerEdit OwnerEdit(List<IDisposable> made)
    {
        BRepGraph_ItemId face = LockedFace(made);
        return Keep(BRepGraph_LayerLock_ScopedOwnerEdit.Create(GraphPart<Handle_BRepGraph_LayerLock>(made), face, LockOwner(made)), made);
    }

    private static BRepGraph_SupplementIterator Supplements(List<IDisposable> made)
    {
        BRepGraph_NodeId face = GraphPart<BRepGraph_NodeId>(made);
        Shared("supplement", () =>
        {
            var vertex = Keep(Keep(new BRepBuilderAPI_MakeVertex(P(1, 2, 3, made)), made).Vertex(), made);
            Handle_BRepGraph_LayerTopoSupplement layer = GraphPart<Handle_BRepGraph_LayerTopoSupplement>(made); // The graph has none of its own.
            Keep(Graph(made).LayerRegistryMutable(), made).RegisterLayer(Keep(layer.AsBRepGraph_Layer(), made));
            layer.AddAttachment(face, BRepGraph_LayerTopoSupplement_AttachmentKind.FaceDirectVertex, vertex);
            return vertex;
        }, made);
        return Keep(BRepGraph_SupplementIterator.Create(Graph(made), face), made);
    }

    // ---- IGES: a face with one loop of one edge that has a curve in the parameters of the surface

    private static IGESSolid_TopoBuilder WholeFace(string call, List<IDisposable> made)
    {
        var builder = Keep(new IGESSolid_TopoBuilder(), made);
        builder.AddVertex(Keep(new gp_XYZ(0, 0, 0), made));
        builder.AddVertex(Keep(new gp_XYZ(1, 0, 0), made));
        builder.AddEdge(IgesLine(made), 1, 2);
        builder.MakeShell();
        builder.MakeFace(IgesLine(made));
        builder.MakeLoop();
        builder.MakeEdge(0, 1, 1);
        builder.AddCurveUV(IgesLine(made), 1);
        builder.EndEdge();
        if (call is "SetOuter" or "AddInner") return builder;
        builder.SetOuter();
        if (call == "EndFace") return builder;
        builder.EndFace(1);
        if (call != "EndSolid") return builder;
        builder.SetMainShell(1);
        return builder;
    }

    // ---- A meshed box whose first face got a mesh with every fault that the check looks for

    private static TopoDS_Shape FaultyMesh(List<IDisposable> made) => Shared("faulty mesh", () =>
    {
        var box = Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Shape();
        Keep(Handle_BRepMesh_IncrementalMesh.Create(box, 1), made);
        var face = (TopoDS_Face)Part(box, TopAbs_ShapeEnum.TopAbs_FACE, 0, made);
        var place = Keep(new TopLoc_Location(), made);
        Handle_Poly_Triangulation mesh = Keep(BRep_Tool.Triangulation(face, place), made);
        int nodes = mesh.NbNodes(), triangles = mesh.NbTriangles();
        gp_Pnt first = Keep(mesh.Node(1), made);
        mesh.SetNode(1, Keep(new gp_Pnt(first.X() + 1, first.Y() + 1, first.Z() + 1), made)); // Away from the node of the next face.
        mesh.ResizeNodes(nodes + 3, true);
        for (int i = 1; i <= 2; i++) mesh.SetNode(nodes + i, Keep(new gp_Pnt(first.X(), first.Y() + i, first.Z() + i * i), made));
        mesh.SetNode(nodes + 3, first); // A node that no triangle uses.
        mesh.ResizeTriangles(triangles + 2, true);
        mesh.SetTriangle(triangles + 1, Keep(new Poly_Triangle(2, nodes + 1, nodes + 2), made)); // Its links touch no other triangle and no edge.
        mesh.SetTriangle(triangles + 2, Keep(new Poly_Triangle(2, 2, 3), made)); // No area.
        var edge = EdgeOf(face, made, 2); // With three nodes here and two in the next face.
        var polygon = Keep(Handle_Poly_PolygonOnTriangulation.Create(3, false), made);
        for (int i = 1; i <= 3; i++) polygon.SetNode(i, i);
        Keep(new BRep_Builder(), made).UpdateEdge(edge, polygon, mesh, place);
        return box;
    }, made);

    private static Draw_Interpretor Interpreter(List<IDisposable> made) => Shared("interpreter", () =>
    {
        Draw_Interpretor interpreter = Draw.GetInterpretor();
        interpreter.Init();
        return interpreter;
    }, made);

    // ---- The edge of a box with its two vertices as paves

    private static TopOpeBRepBuild_PaveSet Paves(List<IDisposable> made)
    {
        TopoDS_Edge edge = EdgeOf(S<TopoDS_Shape>("TopoDS_Shape", made), made);
        var paves = Keep(new TopOpeBRepBuild_PaveSet(edge), made);
        for (int i = 0; i < 2; i++)
        {
            var vertex = (TopoDS_Vertex)Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, i, made);
            paves.Append(Keep(Handle_TopOpeBRepBuild_Pave.Create(vertex, BRep_Tool.Parameter(vertex, edge), false), made)); // Not bound: each starts a part of the edge.
        }
        return paves;
    }

    private static TopOpeBRepBuild_PaveClassifier PaveOrder(List<IDisposable> made) =>
        Keep(new TopOpeBRepBuild_PaveClassifier(EdgeOf(S<TopoDS_Shape>("TopoDS_Shape", made), made)), made);

    private static IntPolyh_MaillageAffinage PairOfMeshes(List<IDisposable> made) => Shared("pair of meshes", () =>
    {
        var mesh = new IntPolyh_MaillageAffinage(PatchSurface("plane", made), 6, 6, PatchSurface("sphere", made), 6, 6, 0);
        for (int surface = 1; surface <= 2; surface++)
        {
            mesh.FillArrayOfPnt(surface);
            mesh.FillArrayOfTriangles(surface);
            mesh.FillArrayOfEdges(surface);
        }
        return mesh;
    }, made);

    private static Handle_DDataStd_DrawPresentation DrawnLabel(List<IDisposable> made) => Shared("drawn label", () =>
    {
        var drawn = Handle_DDataStd_DrawPresentation.Create();
        NewLabel(made).AddAttribute(Keep(drawn.AsTDF_Attribute(), made));
        return drawn;
    }, made);

    private static IDisposable? TailReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "BRepGraph_LayerLock_ScopedOwnerEdit": return OwnerEdit(made);
            case "BRepGraph_SupplementIterator": return Supplements(made);
            case "NCollection_ForwardRangeIterator_BRepGraph_SupplementIterator_": return Supplements(made).begin();
            case "Handle_BRepGraph_LayerDeferred" when call == "EndBulkRegistration":
                var deferred = Keep(Handle_BRepGraph_LayerDeferred.Create(), made);
                deferred.BeginBulkRegistration();
                return deferred;
            case "Handle_BRepGraph_LayerHistory" when call == "Record":
                var history = Keep(Handle_BRepGraph_LayerHistory.Create(), made);
                var replacements = Keep(new NCollection_Array1_BRepGraph_NodeId(1, 1), made);
                replacements.SetValue(1, GraphPart<BRepGraph_NodeId>(made));
                history.Record(Ascii("sweep", made), GraphPart<BRepGraph_NodeId>(made), replacements);
                return history;
            case "Handle_Media_PlayerContext":
                var media = Keep(Handle_Graphic3d_MediaTextureSet.Create(), made);
                media.OpenInput(Ascii("no-such-film.mp4", made), false);
                return Keep(media.PlayerContext(), made);
            case "Handle_Graphic3d_ShaderVariable":
                var program = Keep(Handle_Graphic3d_ShaderProgram.Create(), made);
                program.PushVariableFloat(Ascii("sweep", made), 1);
                return Keep(Keep(program.Variables(), made).Value(1), made);
            case "Handle_XBRepMesh_Factory": // Its toolkit registers the only one when it is loaded, which the first call of a member does.
                Handle_XBRepMesh_Factory.get_type_name();
                return Handle_XBRepMesh_Factory.DownCast(Keep(Handle_BRepMesh_DiscretAlgoFactory.FindFactory(Ascii("XBRepMesh", made)), made));
            case "IGESSolid_TopoBuilder" when call is "SetOuter" or "AddInner" or "EndFace" or "EndSimpleShell" or "SetMainShell" or "AddVoidShell" or "EndSolid": return WholeFace(call, made);
            case "MeshTest_CheckTopology":
                var check = Keep(new MeshTest_CheckTopology(FaultyMesh(made)), made);
                check.Perform(Interpreter(made));
                return check;
            case "TopOpeBRep_WPointInter":
                var point = Keep(new IntSurf_PntOn2S(), made);
                point.SetValue(P(1, 2, 3, made), 0.1, 0.2, 0.3, 0.4);
                var walked = Keep(new TopOpeBRep_WPointInter(), made);
                walked.Set(point);
                return walked;
            case "Handle_DDataStd_DrawPresentation" when call is "AfterUndo" or "BeforeUndo": return DrawnLabel(made);
            case "Handle_Transfer_ActorDispatch":
                return Keep(Handle_Transfer_ActorDispatch.Create(TheModel(false, made), TheProtocol(false, made)), made);
            case "TopOpeBRepBuild_EdgeBuilder":
                var edges = Keep(new TopOpeBRepBuild_EdgeBuilder(Paves(made), PaveOrder(made)), made);
                edges.InitEdge();
                if (edges.MoreEdge()) edges.InitVertex();
                return edges;
            case "TopOpeBRepBuild_AreaBuilder" when call is "Loop" or "NextLoop" or "NextArea":
                var areas = Keep(new TopOpeBRepBuild_Area1dBuilder(Paves(made), PaveOrder(made)), made);
                areas.InitArea();
                areas.InitLoop();
                return areas;
            case "IntPolyh_Triangle":
                return Keep(new IntPolyh_Triangle(0, 1, 7), made);
        }
        return null;
    }

    private static object? TailArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        switch (owner)
        {
            case "BRepGraph_LayerLock_ScopedOwnerEdit":
                if (t == typeof(BRepGraph_LayerLock_ScopedOwnerEdit)) return OwnerEdit(made);
                if (t == typeof(BRepGraph_ItemId)) return LockedFace(made);
                return t == typeof(Standard_GUID) ? LockOwner(made) : t == typeof(Handle_BRepGraph_LayerLock) ? GraphPart<Handle_BRepGraph_LayerLock>(made) : null;
            case "BRepGraph_SupplementIterator":
                if (t == typeof(BRepGraph_SupplementIterator)) return Supplements(made);
                return t == typeof(BRepGraph) ? Graph(made) : t == typeof(BRepGraph_NodeId) ? GraphPart<BRepGraph_NodeId>(made) : null;
            case "NCollection_ForwardRangeIterator_BRepGraph_SupplementIterator_":
                return t == typeof(BRepGraph_SupplementIterator) ? Supplements(made) : t == typeof(int) ? 0 : Keep(Supplements(made).begin(), made);
            case "Handle_BRepGraph_LayerHistory" when call == "Record" && t == typeof(ulong): return 0ul;
            case "Handle_BRepGraph_LayerLock" when call == "SetOwner":
                return t == typeof(Standard_GUID) ? LockOwner(made) : t == typeof(BRepGraph_RefId) ? Keep(BRepGraph_RefId_Typed_BRepGraph_RefId_Kind_Face_.Start(), made).OperatorConvertTo_BRepGraph_RefId() : null;
            case "Handle_Media_PlayerContext": return t == typeof(TCollection_AsciiString) ? Ascii("no-such-film.mp4", made) : t == typeof(bool) ? false : t == typeof(double) ? 0.0 : null;
            case "Handle_XBRepMesh_Factory": return t == typeof(double) ? 0.5 : t == typeof(TopoDS_Shape) ? S<TopoDS_Shape>("TopoDS_Shape", made) : null;
            case "IGESSolid_TopoBuilder": return t == typeof(int) ? 1 : null;
            case "MeshTest_CheckTopology": return t == typeof(int) ? 1 : t == typeof(TopoDS_Shape) ? FaultyMesh(made) : t == typeof(Draw_Interpretor) ? Interpreter(made) : null;
            case "Handle_DDataStd_DrawPresentation" when t == typeof(Handle_TDF_AttributeDelta):
                return Keep(Keep(Handle_TDF_DeltaOnAddition.Create(Keep(DrawnLabel(made).AsTDF_Attribute(), made)), made).AsTDF_AttributeDelta(), made);
            case "Handle_Transfer_ActorDispatch":
                return t == typeof(Handle_Interface_InterfaceModel) ? TheModel(false, made) : t == typeof(Handle_Interface_Protocol) ? TheProtocol(false, made)
                    : t == typeof(Handle_Standard_Transient) ? Keep(TheModel(false, made).Value(1), made) : null;
            case "TopOpeBRepBuild_EdgeBuilder" or "TopOpeBRepBuild_AreaBuilder" or "TopOpeBRepBuild_Area1dBuilder" or "TopOpeBRepBuild_Area2dBuilder" or "TopOpeBRepBuild_Area3dBuilder"
                or "TopOpeBRepBuild_FaceAreaBuilder" or "TopOpeBRepBuild_SolidAreaBuilder":
                return t == typeof(TopOpeBRepBuild_PaveSet) || t == typeof(TopOpeBRepBuild_LoopSet) ? Paves(made)
                    : t == typeof(TopOpeBRepBuild_PaveClassifier) || t == typeof(TopOpeBRepBuild_LoopClassifier) ? PaveOrder(made) : t == typeof(bool) ? false : null;
            case "IntPolyh_Triangle":
                if (t == typeof(IntPolyh_Array_IntPolyh_Point_)) return Keep(PairOfMeshes(made).GetArrayOfPoints(1), made);
                if (t == typeof(IntPolyh_Array_IntPolyh_Edge_)) return Keep(PairOfMeshes(made).GetArrayOfEdges(1), made);
                if (t == typeof(IntPolyh_Array_IntPolyh_Triangle_)) return Keep(PairOfMeshes(made).GetArrayOfTriangles(1), made);
                return t == typeof(Handle_Adaptor3d_Surface) ? PatchSurface("plane", made) : t == typeof(Bnd_Box) ? Keep(PairOfMeshes(made).GetBox(1), made)
                    : t == typeof(double) ? 0.1 : t == typeof(int) ? 0 : null;
        }
        return null;
    }
}
