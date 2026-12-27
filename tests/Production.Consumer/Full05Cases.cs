// D193 (FULL-05): runtime checks for mutable Handle reference writeback, non-owning mutable
// value/container views, explicit BVH_Transform instances, reviewed member template instantiation,
// OpenGl_GlFunctions::load lifetime coupling, typed VRML list iterators, and object-array NativeAddress.
using System.Reflection;
using OCCT;

internal static class Full05Cases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("full05-mutable-handle-reference-setters", MutableHandleReferenceSetters);
        yield return ("full05-mutable-value-and-container-views", MutableValueAndContainerViews);
        yield return ("full05-bvh-transform-explicit-instances", BvhTransformExplicitInstances);
        yield return ("full05-reviewed-member-template-create-persistent-object", ReviewedMemberTemplateCreatePersistentObject);
        yield return ("full05-object-array-pointers-use-native-address", ObjectArrayPointersUseNativeAddress);
        yield return ("full05-vrml-typed-list-iterators", VrmlTypedListIterators);
        if (OperatingSystem.IsWindows() || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DISPLAY")))
            yield return ("full05-opengl-glfunctions-load-lifetime", OpenGlGlFunctionsLoadLifetime);
    }

    private static void MutableHandleReferenceSetters()
    {
        var stripe = Handle_ChFiDS_Stripe.Create();
        using var filSpine = Handle_ChFiDS_FilSpine.Create();
        using var spine = filSpine.AsChFiDS_Spine();
        using var surfData = Handle_NCollection_HSequence_opencascade__handle_ChFiDS_SurfData.Create();

        stripe.SetChangeSpine(spine);
        stripe.SetChangeSetOfSurfData(surfData);

        using (var readSpine = stripe.Spine())
            Require.True(!readSpine.IsNull() && readSpine.IsSameHandle(spine), "SetChangeSpine did not write back to ChFiDS_Stripe.");
        using (var readSurf = stripe.SetOfSurfData())
            Require.True(!readSurf.IsNull() && readSurf.IsSameHandle(surfData), "SetChangeSetOfSurfData did not write back to ChFiDS_Stripe.");

        using (var emptySpine = new Handle_ChFiDS_Spine())
            stripe.SetChangeSpine(emptySpine);
        using (var cleared = stripe.Spine())
            Require.True(cleared.IsNull(), "Clearing ChangeSpine to a null Handle failed.");

        stripe.Dispose();
        Require.Throws<ObjectDisposedException>(() => stripe.SetChangeSpine(spine));
    }

    private static void MutableValueAndContainerViews()
    {
        // Container view: FEmTool_Curve::ViewKnots mutates internal NCollection_Array1<double> in place.
        using (var basis = new PLib_HermitJacobi(7, GeomAbs_Shape.GeomAbs_C1))
        {
            var curve = Handle_FEmTool_Curve.Create(3, 1, basis, 1e-7);
            NCollection_Array1_double knotsView = curve.ViewKnots();
            knotsView.SetValue(1, 0.25);
            knotsView.SetValue(2, 0.75);
            using (NCollection_Array1_double copy = curve.Knots())
            {
                Require.Near(0.25, copy.Value(1), 1e-12);
                Require.Near(0.75, copy.Value(2), 1e-12);
            }
            knotsView.Dispose(); // Non-owning view: disposing it must leave curve alive.
            NCollection_Array1_double secondView = curve.ViewKnots();
            Require.Near(0.25, secondView.Value(1), 1e-12);
            curve.Dispose();
            Require.Throws<ObjectDisposedException>(() => secondView.Value(1));
        }

        // Value view: BRepMesh_Context::ViewChangeParameters mutates internal IMeshTools_Parameters in place.
        {
            var context = Handle_BRepMesh_Context.Create();
            IMeshTools_Parameters parametersView = context.ViewChangeParameters();
            parametersView.SetField_Deflection(0.42);
            using (IMeshTools_Parameters copy = context.GetParameters())
                Require.Near(0.42, copy.GetField_Deflection(), 1e-12);
            context.Dispose();
            Require.Throws<ObjectDisposedException>(() => parametersView.GetField_Deflection());
        }

        // Concrete-template view: BVH_ObjectSet<float, 3>::ViewObjectsMutable populates set in place.
        {
            var set = new BVH_ObjectSet_float_3_();
            var objectsView = set.ViewObjectsMutable();
            using var tri1 = Handle_BVH_Triangulation_float_3_.Create();
            using var tri2 = Handle_BVH_Triangulation_float_3_.Create();
            using var obj1 = tri1.AsBVH_Object_float_3_();
            using var obj2 = tri2.AsBVH_Object_float_3_();
            using (objectsView.Append(obj1)) { }
            using (objectsView.Append(obj2)) { }
            Require.True(set.Size() == 2, $"BVH_ObjectSet size is {set.Size()}, expected 2.");
            set.Swap(0, 1);
            _ = set.Center(0, 0);
            set.Dispose();
            Require.Throws<ObjectDisposedException>(() => objectsView.Length());
        }
    }

    private static void BvhTransformExplicitInstances()
    {
        using var matF = new NCollection_Mat4_float_();
        matF.InitIdentity();
        using var tf = Handle_BVH_Transform_float_4_.Create(matF);
        tf.SetTransform(matF);
        using (var t = tf.Transform()) Require.True(t is not null, "Float Transform() returned null.");
        using (var inv = tf.Inversed()) Require.True(inv is not null, "Float Inversed() returned null.");
        using (var box = new BVH_Box_float_4_())
        using (var applied = tf.Apply(box))
            Require.True(applied is not null, "Float Apply() returned null.");
        using var propsF = tf.AsBVH_Properties();

        using var matD = new NCollection_Mat4_double_();
        matD.InitIdentity();
        using var td = Handle_BVH_Transform_double_4_.Create(matD);
        td.SetTransform(matD);
        using (var t = td.Transform()) Require.True(t is not null, "Double Transform() returned null.");
        using (var inv = td.Inversed()) Require.True(inv is not null, "Double Inversed() returned null.");
        using (var box = new BVH_Box_double_4_())
        using (var applied = td.Apply(box))
            Require.True(applied is not null, "Double Apply() returned null.");
        using var propsD = td.AsBVH_Properties();

        using var tri = Handle_BVH_Triangulation_float_3_.Create();
        tri.SetProperties(propsF);
        using (var got = tri.Properties())
            Require.True(!got.IsNull() && got.IsSameHandle(propsF), "BVH_Triangulation SetProperties roundtrip failed.");

        using var triSet = Handle_BRepExtrema_TriangleSet.Create();
        triSet.SetProperties(propsD);
        using (var got = triSet.Properties())
            Require.True(!got.IsNull() && got.IsSameHandle(propsD), "BRepExtrema_TriangleSet SetProperties roundtrip failed.");
    }

    private static void ReviewedMemberTemplateCreatePersistentObject()
    {
        using var fsd = Handle_FSD_File.Create();
        using var driver = fsd.AsStorage_BaseDriver();
        using var readData = new StdObjMgt_ReadData(driver, 2);
        using var text = Handle_StdLPersistent_HString_Ascii.Create();
        using var persistent = text.AsStdObjMgt_Persistent();

        readData.CreatePersistentObject(1, persistent);
        using var stored = readData.PersistentObject(1);
        Require.True(!stored.IsNull() && stored.IsSameHandle(persistent), "CreatePersistentObject did not populate slot 1.");
        Require.Throws<ArgumentOutOfRangeException>(() => readData.CreatePersistentObject(99, persistent));
    }

    private static void ObjectArrayPointersUseNativeAddress()
    {
        foreach (string methodName in new[] { "RegisterDeferredRepresentations", "RegisterDeferredRepresentationsDirect" })
        {
            MethodInfo? method = typeof(Handle_BRepGraph_LayerDeferred).GetMethod(methodName);
            Require.True(method is not null, $"{methodName} not found.");
            ParameterInfo? param = method!.GetParameters().FirstOrDefault(p => p.Name == "theRepresentations");
            Require.True(param is not null && param.ParameterType == typeof(nint),
                $"{methodName}.theRepresentations must be nint (object array address), got {param?.ParameterType}.");
        }
        if (!OperatingSystem.IsWindows())
        {
            MethodInfo? edgeState = typeof(OCCTModelingFunctions).GetMethod("ChFi3d_EdgeState");
            Require.True(edgeState is not null, "ChFi3d_EdgeState not found on Linux.");
            ParameterInfo? edgeParam = edgeState!.GetParameters().FirstOrDefault(p => p.Name == "E");
            Require.True(edgeParam is not null && edgeParam.ParameterType == typeof(nint),
                $"ChFi3d_EdgeState.E must be nint (object array address), got {edgeParam?.ParameterType}.");
        }
    }

    private static void VrmlTypedListIterators()
    {
        using var scene = new VrmlData_Scene();
        var info = Handle_VrmlData_WorldInfo.Create(scene, "info", "title");
        info.AddInfo("alpha");
        info.AddInfo("beta");
        using (NCollection_TListIterator_constchar__ iter = info.InfoIterator())
        {
            int count = 0;
            for (; iter.More(); iter.Next())
            {
                Require.True(iter.Value() != 0, "InfoIterator returned null C string address.");
                count++;
            }
            Require.True(count == 2, $"Expected 2 WorldInfo entries, got {count}.");
        }
        NCollection_TListIterator_constchar__ danglingInfoIter = info.InfoIterator();
        info.Dispose();
        Require.Throws<ObjectDisposedException>(() => danglingInfoIter.More());

        var group = Handle_VrmlData_Group.Create(scene, "grp");
        using var child = Handle_VrmlData_WorldInfo.Create(scene, "child", "sub");
        using var childNode = child.AsVrmlData_Node();
        using (group.AddNode(childNode)) { }
        using (NCollection_TListIterator_opencascade_handle_VrmlData_Node__ nodeIter = group.NodeIterator())
        {
            int count = 0;
            for (; nodeIter.More(); nodeIter.Next())
                count++;
            Require.True(count == 1, $"Expected 1 Group node, got {count}.");
        }
        NCollection_TListIterator_opencascade_handle_VrmlData_Node__ danglingNodeIter = group.NodeIterator();
        group.Dispose();
        Require.Throws<ObjectDisposedException>(() => danglingNodeIter.More());
    }

    private static void OpenGlGlFunctionsLoadLifetime()
    {
        using var display = Handle_Aspect_DisplayConnection.Create();
#if OCCT_WINDOWS
        nint native = ReviewedInputCases.HiddenWindow(64, 64);
        try
        {
            using var window = Handle_WNT_Window.Create(native);
            window.SetVirtual(true);
            using var aspect = window.AsAspect_Window();
            VerifyGlFunctionsLifetime(display, aspect);
        }
        finally { ReviewedInputCases.DestroyWindow(native); }
#else
        using var window = Handle_Xw_Window.Create(display, "OCCT full05", 0, 0, 64, 64);
        window.SetVirtual(true);
        using var aspect = window.AsAspect_Window();
        VerifyGlFunctionsLifetime(display, aspect);
#endif
    }

    private static void VerifyGlFunctionsLifetime(Handle_Aspect_DisplayConnection display, Handle_Aspect_Window window)
    {
        using var driver = Handle_OpenGl_GraphicDriver.Create(display, true);
        using var graphic = driver.AsGraphic3d_GraphicDriver();
        using var viewer = Handle_V3d_Viewer.Create(graphic);
        using var view = viewer.CreateView();
        try
        {
            view.SetWindow(window);
            var functions = new OpenGl_GlFunctions();
            var context = Handle_OpenGl_Context.Create();
            Require.True(context.Init(), "OpenGl_Context.Init failed.");
            functions.load(context, false);
            Require.True(context.GetField_core11fwd() != 0, "OpenGl_GlFunctions.load did not populate core11fwd.");
            // Disposing OpenGl_GlFunctions must invalidate dependent OpenGl_Context first (D193).
            functions.Dispose();
            Require.Throws<ObjectDisposedException>(() => context.GetField_core11fwd());
        }
        finally
        {
            view.Remove();
        }
    }
}
