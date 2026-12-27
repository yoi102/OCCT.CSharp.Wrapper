// D186: native objects that keep the address of an argument, of their source or of their receiver.
// The evaluator of cp99-01 itself is in EvaluatorCases (evaluator-errors-and-lifetime).
using System.Runtime.CompilerServices;
using OCCT;

internal static class KeptReferenceCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("kept-copy-depends-on-its-source", Copy);
        yield return ("kept-progress-parent-ends-its-children", ProgressOrder);
        yield return ("kept-progress-chains-survive-collection", ProgressCollection);
        yield return ("kept-output-stream-receives-direct-writing", DirectWriting);
        yield return ("kept-connected-triangles-end-together", Triangles);
        yield return ("kept-batten-behind-a-void-pointer", Battens);
        yield return ("kept-mesh-parts-in-the-memory-of-their-model", MeshParts);
#if OCCT_WINDOWS
        yield return ("kept-group-element-belongs-to-the-group", GroupElement);
#endif
    }

    // The implicit native copy takes the evaluator's address over, so it ends with its source.
    private static void Copy()
    {
        var basis = new PLib_JacobiPolynomial(8, GeomAbs_Shape.GeomAbs_C1);
        var function = new AdvApproxEvaluator((_, _, _, result) => { result.Clear(); return 0; });
        var source = AdvApprox_SimpleApprox.Create(3, 1, GeomAbs_Shape.GeomAbs_C1, 8, 15, basis, function);
        var copy = AdvApprox_SimpleApprox.Create(source);
        Require.True(!copy.IsDone(), "A new approximation is already done.");
        source.Dispose();
        Require.Throws<ObjectDisposedException>(() => copy.IsDone());
        function.Dispose();
        basis.Dispose();
    }

    private static T WithIndicator<T>(Func<Handle_Message_ProgressIndicator, T> body)
    {
        bool tcl = Handle_Draw_ProgressIndicator.DefaultTclMode(), graph = Handle_Draw_ProgressIndicator.DefaultGraphMode();
        Handle_Draw_ProgressIndicator.SetDefaultTclMode(false);
        Handle_Draw_ProgressIndicator.SetDefaultGraphMode(false);
        try
        {
            using Draw_Interpretor interpreter = Draw.GetInterpretor();
            using Handle_Draw_ProgressIndicator indicator = Handle_Draw_ProgressIndicator.Create(interpreter);
            using Handle_Message_ProgressIndicator progress = indicator.AsMessage_ProgressIndicator();
            return body(progress);
        }
        finally
        {
            Handle_Draw_ProgressIndicator.SetDefaultTclMode(tcl);
            Handle_Draw_ProgressIndicator.SetDefaultGraphMode(graph);
        }
    }

    // ~Message_ProgressScope and ~Message_ProgressRange write to the parent scope: children must end first.
    private static void ProgressOrder() => WithIndicator(progress =>
    {
        using var name = new TCollection_AsciiString("step");
        using (Message_ProgressRange root = progress.Start())
        using (Message_ProgressScope scope = Message_ProgressScope.Create(root, name, 4))
        {
            using (Message_ProgressRange first = scope.Next())
            using (Message_ProgressScope inner = Message_ProgressScope.Create(first, name, 2))
            {
                inner.Next().Dispose();
                inner.Next().Dispose();
            }
            Require.Near(0.25, progress.GetPosition(), 1e-9);
            Message_ProgressRange second = scope.Next(2);
            Message_ProgressScope open = Message_ProgressScope.Create(second, name, 2);
            Message_ProgressRange last = open.Next();
            scope.Dispose();
            Require.Throws<ObjectDisposedException>(() => second.More());
            Require.Throws<ObjectDisposedException>(() => open.More());
            Require.Throws<ObjectDisposedException>(() => last.More());
        }
        Require.Near(1, progress.GetPosition(), 1e-9);
        return true;
    });

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Abandon(Handle_Message_ProgressIndicator progress, TCollection_AsciiString name)
    {
        Message_ProgressScope outer = Message_ProgressScope.Create(progress.Start(), name, 2);
        Message_ProgressScope inner = Message_ProgressScope.Create(outer.Next(), name, 2);
        Message_ProgressRange range = inner.Next();
        Require.True(range.More(), "The progress was interrupted.");
    }

    // Finalizers run in any order; the proxies still release every child before its parent.
    private static void ProgressCollection() => WithIndicator(progress =>
    {
        using var name = new TCollection_AsciiString("chain");
        for (int i = 0; i < 3000; i++)
        {
            Abandon(progress, name);
            if (i % 250 == 0) { GC.Collect(); GC.WaitForPendingFinalizers(); }
        }
        GC.Collect(); GC.WaitForPendingFinalizers();
        GC.Collect(); GC.WaitForPendingFinalizers();
        Require.True(progress.GetPosition() is >= 0 and <= 1, "The position left its range.");
        return true;
    });

    private static BinObjMgt_Persistent Writer(Action<NativeMemoryStream> keep)
    {
        var stream = new NativeMemoryStream();
        var persistent = new BinObjMgt_Persistent();
        persistent.SetTypeId(7);
        persistent.SetOStream(stream);  // Until preview.19 this was a temporary stream, which the native object kept.
        keep(stream);
        return persistent;
    }

    private static void DirectWriting()
    {
        WeakReference? alive = null;
        using BinObjMgt_Persistent persistent = Writer(stream => alive = new WeakReference(stream));
        for (int i = 0; i < 20; i++) { using var noise = new NativeMemoryStream(); noise.Write(new byte[64]); }
        GC.Collect(); GC.WaitForPendingFinalizers();
        persistent.PutInteger(42);
        Require.True(persistent.GetOStream() != 0 && persistent.IsDirect(), "Direct writing was not enabled.");

        using var kept = new NativeMemoryStream();
        using var other = new BinObjMgt_Persistent();
        other.SetTypeId(7);
        other.SetOStream(kept);
        other.PutInteger(42);
        Require.True(other.GetOStream() != 0, "The stream is lost.");
        Require.True(kept.Length() >= 12, $"The stored data did not reach the stream: {kept.Length()} bytes.");
        GC.KeepAlive(alive);
    }

    // Each triangle keeps the other's address and ~Poly_CoherentTriangle clears it there.
    private static void Triangles()
    {
        var first = new Poly_CoherentTriangle(0, 1, 2);
        var second = new Poly_CoherentTriangle(1, 0, 3);
        Require.True(first.SetConnection(second) && first.NConnections() == 1 && second.NConnections() == 1, "The triangles are not connected.");
        first.Dispose();
        Require.Throws<ObjectDisposedException>(() => second.NConnections());
        second.Dispose();
        for (int i = 0; i < 2000; i++)
        {
            var a = new Poly_CoherentTriangle(0, 1, 2);
            var b = new Poly_CoherentTriangle(1, 0, 3);
            Require.True(b.SetConnection(a), "The triangles are not connected.");
        }
        GC.Collect(); GC.WaitForPendingFinalizers();
    }

    // D187: DrawFairCurve_Batten keeps its FairCurve_Batten as void * and casts it back on every call;
    // the typed constructor makes the drawable depend on the batten's proxy.
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static Handle_DrawFairCurve_Batten Drawable(out WeakReference batten)
    {
        using gp_Pnt2d start = new(0, 0), end = new(10, 0);
        var curve = new FairCurve_Batten(start, end, 1);
        batten = new WeakReference(curve);
        return Handle_DrawFairCurve_Batten.Create(curve);
    }

    private static void Battens()
    {
        using Handle_DrawFairCurve_Batten drawable = Drawable(out WeakReference batten);
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        Require.True(batten.IsAlive, "The drawable did not keep its batten.");
        drawable.SetSliding(12);
        Require.True(drawable.GetSliding() == 12 && ((FairCurve_Batten)batten.Target!).GetSlidingFactor() == 12, "The drawable does not use its batten.");
        using (Handle_Geom2d_Curve curve = drawable.GetCurve())
            Require.True(!curve.IsNull(), "The batten has no curve.");

        using gp_Pnt2d start = new(0, 0), end = new(10, 0);
        var variation = new FairCurve_MinimalVariation(start, end, 1);
        using Handle_DrawFairCurve_MinimalVariation minimal = Handle_DrawFairCurve_MinimalVariation.Create(variation);
        minimal.SetCurvature(1, 0.05);
        Require.True(minimal.GetCurvature(1) == 0.05 && variation.GetCurvature1() == 0.05, "The drawable does not use its minimal variation.");
        variation.Dispose();
        Require.Throws<ObjectDisposedException>(() => minimal.GetCurvature(1));
    }

    // D191: a mesh model builds its faces and edges, and they their wires and curves, in its own allocator. Their destructors
    // still read that memory, so every proxy of such a part keeps the model, also behind another type.
    private static void MeshParts()
    {
        using var maker = new BRepPrimAPI_MakeCylinder(5, 10);
        using TopoDS_Shape cylinder = maker.Shape();
        using var parameters = new IMeshTools_Parameters();
        parameters.SetField_Deflection(0.1);
        parameters.SetField_Angle(0.5);
        using var builder = Handle_BRepMesh_ModelBuilder.Create();
        for (int order = 0; order < 2; order++)
        {
            Handle_IMeshData_Model model = builder.Perform(cylinder, parameters);
            int faces = model.FacesNb(), edges = model.EdgesNb();
            Require.True(faces == 3 && edges == 3, $"The cylinder has {faces} faces and {edges} edges.");
            Handle_IMeshData_Face face = model.GetFace(0);
            Handle_IMeshData_Edge edge = model.GetEdge(0);
            Handle_IMeshData_Wire wire = face.GetWire(0);
            Handle_IMeshData_Curve curve = edge.GetCurve();
            Handle_IMeshData_PCurve projected = edge.GetPCurve(0);
            Handle_IMeshData_Face shared = face.Share();
            Handle_IMeshData_Shape shape = edge.AsIMeshData_Shape();
            Handle_BRepMeshData_Edge same = Handle_BRepMeshData_Edge.DownCast(shape);
            model.Dispose();
            Require.True(face.WiresNb() == shared.WiresNb() && edge.PCurvesNb() > 0, "The parts did not outlive the proxy of their model.");
            foreach (IDisposable part in order == 0 ? new IDisposable[] { face, edge, shape } : [same, projected, curve, wire]) part.Dispose();
            Require.True(order == 1 ? face.WiresNb() > 0 && edge.PCurvesNb() > 0 : wire.EdgesNb() > 0 && same.PCurvesNb() > 0 && shared.WiresNb() > 0,
                "A part ended with another one.");
            foreach (IDisposable part in order == 0 ? new IDisposable[] { wire, curve, projected, shared, same } : [shared, shape, edge, face]) part.Dispose();
        }
        for (int i = 0; i < 20; i++) AbandonMeshParts(builder, cylinder, parameters);
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void AbandonMeshParts(Handle_BRepMesh_ModelBuilder builder, TopoDS_Shape shape, IMeshTools_Parameters parameters)
    {
        Handle_IMeshData_Model model = builder.Perform(shape, parameters);
        Handle_IMeshData_Face face = model.GetFace(1);
        Require.True(face.GetWire(0).EdgesNb() > 0 && model.GetEdge(1).AsIMeshData_Shape().IsKind("IMeshData_Edge"), "The mesh model is not complete.");
    }

#if OCCT_WINDOWS
    // OpenGl_Group::AddElement takes the element over and deletes it with the group.
    private static void GroupElement()
    {
        using var display = Handle_Aspect_DisplayConnection.Create();
        using var driver = Handle_OpenGl_GraphicDriver.Create(display, true);
        using var graphic = driver.AsGraphic3d_GraphicDriver();
        using var viewer = Handle_V3d_Viewer.Create(graphic);
        using var manager = viewer.StructureManager();
        using var structure = Handle_Graphic3d_Structure.Create(manager);
        using var origin = new gp_Pnt(0, 0, 0);
        using var direction = new gp_Dir(0, 0, 1);
        using var system = new gp_Ax2(origin, direction);
        using (var group = Handle_OpenGl_Group.Create(structure))
        {
            var element = new OpenGl_Flipper(system);
            group.AddElement(element);
            Require.Throws<InvalidOperationException>(() => group.AddElement(element));
            element.Dispose();
        }
        GC.Collect(); GC.WaitForPendingFinalizers();
        structure.Clear();
    }
#endif
}
