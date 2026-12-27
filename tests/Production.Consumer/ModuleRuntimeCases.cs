using System.Reflection;
using OCCT;

// FULL-04: modules that had no runtime evidence. Formats are written and read back through the
// packages' own readers; the other modules run real native objects.
internal static class ModuleRuntimeCases
{
    internal static IEnumerable<(string, Action)> All(string work)
    {
        string directory = Path.Combine(work, "module-runtime");
        yield return ("full04-stl-write-read-triangulation", () => Stl(directory));
        yield return ("full04-iges-writer-and-provider-read", () => Iges(directory));
        yield return ("full04-obj-provider-round-trip", () => MeshFormat(directory, "box.obj", Handle_DEOBJ_Provider.Create(Handle_DEOBJ_ConfigurationNode.Create().AsDE_ConfigurationNode()).AsDE_Provider(), unitless: true));
        yield return ("full04-gltf-provider-round-trip", () => MeshFormat(directory, "box.glb", Handle_DEGLTF_Provider.Create(Handle_DEGLTF_ConfigurationNode.Create().AsDE_ConfigurationNode()).AsDE_Provider()));
        yield return ("full04-ply-provider-write", () => Ply(directory));
        yield return ("full04-cascade-brep-provider-round-trip", () => Brep(directory));
        yield return ("full04-tobj-attributes-on-labels", TObj);
        yield return ("full04-meshvs-mesh-and-drawer", MeshVS);
        yield return ("full04-expression-parse-evaluate", Expression);
        yield return ("full04-draw-number-and-drawable-shape", DrawObjects);
        yield return ("full04-draw-tcl-interpreter-is-never-destroyed", DrawInterpreter);
#if OCCT_WINDOWS
        yield return ("full04-d3dhost-driver-factory-when-packaged", D3DHost);
#endif
    }

    private static string Fresh(string directory, string name)
    {
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, name);
        if (File.Exists(path)) throw new IOException("Use a fresh work directory: " + path);
        return path;
    }

    private static TopoDS_Shape MeshedBox()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        TopoDS_Shape shape = builder.Shape();
        using Handle_BRepMesh_IncrementalMesh mesher = Handle_BRepMesh_IncrementalMesh.Create(shape, 0.5);
        Require.True(mesher.IsDone(), "The box was not meshed.");
        return shape;
    }

    private static void RequireBoxExtent(TopoDS_Shape shape, bool triangulation, string format, bool unitless = false)
    {
        Require.True(!shape.IsNull(), format + " read gave a null shape.");
        using var bounds = new Bnd_Box();
        BRepBndLib.Add(shape, bounds, triangulation);
        double x0 = 0, y0 = 0, z0 = 0, x1 = 0, y1 = 0, z1 = 0;
        bounds.Get(ref x0, ref y0, ref z0, ref x1, ref y1, ref z1);
        // OBJ has no unit: the provider writes the document's millimetres and reads the file as metres (x1000).
        double scale = unitless && Math.Abs((x1 - x0) / 10 - 1000) < 1 ? 1000 : 1;
        Require.True(Math.Abs(x1 - x0 - 10 * scale) < 0.5 * scale && Math.Abs(y1 - y0 - 20 * scale) < 0.5 * scale && Math.Abs(z1 - z0 - 30 * scale) < 0.5 * scale,
                     $"{format} extent differs: {x1 - x0} x {y1 - y0} x {z1 - z0}.");
    }

    private static int Count(TopoDS_Shape shape, TopAbs_ShapeEnum kind)
    {
        int count = 0;
        using var explorer = new TopExp_Explorer(shape, kind);
        for (; explorer.More(); explorer.Next()) count++;
        return count;
    }

    private static void Stl(string directory)
    {
        string path = Fresh(directory, "box.stl");
        using TopoDS_Shape box = MeshedBox();
        using var writer = new StlAPI_Writer();
        writer.SetASCIIMode(false);
        Require.True(writer.Write(box, path), "STL write failed.");
        long length = new FileInfo(path).Length;
        Require.True(length >= 84 + 12 * 50 && (length - 84) % 50 == 0, "Binary STL size differs.");
        using var name = new TCollection_AsciiString(path);
        using var file = new OSD_Path(name);
        using Handle_Poly_Triangulation mesh = RWStl.ReadBinary(file);
        Require.True(!mesh.IsNull() && mesh.NbTriangles() == (length - 84) / 50 && mesh.NbNodes() >= 8, "STL triangulation differs.");
        using var read = new TopoDS_Shape();
        using var reader = new StlAPI_Reader();
        Require.True(reader.Read(read, path), "StlAPI_Reader failed.");
        RequireBoxExtent(read, true, "STL");
    }

    private static void Iges(string directory)
    {
        string path = Fresh(directory, "box.igs");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using var writer = new IGESControl_Writer();
        Require.True(writer.AddShape(box) && writer.Write(path), "IGES write failed.");
        Require.True(File.ReadLines(path).First().Length == 80, "An IGES record is 80 columns wide.");
        using Handle_DEIGES_ConfigurationNode node = Handle_DEIGES_ConfigurationNode.Create();
        using Handle_DEIGES_Provider provider = Handle_DEIGES_Provider.Create(node.AsDE_ConfigurationNode());
        using var name = new TCollection_AsciiString(path);
        using var read = new TopoDS_Shape();
        Require.True(provider.Read(name, read), "IGES provider read failed.");
        Require.True(Count(read, TopAbs_ShapeEnum.TopAbs_FACE) == 6, "IGES box face count differs.");
        RequireBoxExtent(read, false, "IGES");
    }

    private static void MeshFormat(string directory, string file, Handle_DE_Provider provider, bool unitless = false)
    {
        using (provider)
        {
            string path = Fresh(directory, file);
            using TopoDS_Shape box = MeshedBox();
            using var name = new TCollection_AsciiString(path);
            Require.True(provider.Write(name, box) && new FileInfo(path).Length > 0, file + " write failed.");
            using var read = new TopoDS_Shape();
            Require.True(provider.Read(name, read), file + " read failed.");
            Require.True(Count(read, TopAbs_ShapeEnum.TopAbs_FACE) >= 1, file + " has no faces.");
            RequireBoxExtent(read, true, file, unitless);
        }
    }

    private static void Ply(string directory)
    {
        string path = Fresh(directory, "box.ply");
        using TopoDS_Shape box = MeshedBox();
        using Handle_DEPLY_ConfigurationNode node = Handle_DEPLY_ConfigurationNode.Create();
        using Handle_DEPLY_Provider provider = Handle_DEPLY_Provider.Create(node.AsDE_ConfigurationNode());
        using var name = new TCollection_AsciiString(path);
        Require.True(provider.Write(name, box), "PLY write failed.");
        byte[] bytes = File.ReadAllBytes(path);
        string header = System.Text.Encoding.ASCII.GetString(bytes, 0, Math.Min(bytes.Length, 512));
        Require.True(header.StartsWith("ply", StringComparison.Ordinal) && header.Contains("element vertex ") && header.Contains("element face "),
                     "PLY header differs.");
    }

    private static void Brep(string directory)
    {
        string path = Fresh(directory, "box.brep");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using Handle_DEBREP_ConfigurationNode node = Handle_DEBREP_ConfigurationNode.Create();
        using Handle_DEBREP_Provider provider = Handle_DEBREP_Provider.Create(node.AsDE_ConfigurationNode());
        using var name = new TCollection_AsciiString(path);
        Require.True(provider.Write(name, box), "BRep write failed.");
        using var read = new TopoDS_Shape();
        Require.True(provider.Read(name, read), "BRep read failed.");
        Require.True(Count(read, TopAbs_ShapeEnum.TopAbs_FACE) == 6 && Count(read, TopAbs_ShapeEnum.TopAbs_EDGE) == 24, "BRep topology differs.");
        RequireBoxExtent(read, false, "BRep");
        Require.True(provider.GetFormat().ToCString() == "BREP", "BRep provider format differs.");
    }

    private static void TObj()
    {
        using Handle_TObj_Application application = Handle_TObj_Application.GetInstance();
        Require.True(!application.IsNull(), "No TObj application.");
        using Handle_TDF_Data data = Handle_TDF_Data.Create();
        using TDF_Label root = data.Root();
        using TDF_Label point = root.FindChild(1, true);
        using var value = new gp_XYZ(1.5, -2, 3.25);
        using Handle_TObj_TXYZ xyz = Handle_TObj_TXYZ.Set(point, value);
        using gp_XYZ stored = xyz.Get();
        Require.True(stored.X() == 1.5 && stored.Y() == -2 && stored.Z() == 3.25, "TObj XYZ differs.");
        using TDF_Label array = root.FindChild(2, true);
        using Handle_TObj_TIntSparseArray sparse = Handle_TObj_TIntSparseArray.Set(array);
        sparse.SetValue(5, 42);
        sparse.SetValue(9, 7);
        Require.True(sparse.HasValue(5) && sparse.Value(5) == 42 && sparse.Value(9) == 7 && sparse.Size() == 2, "TObj sparse array differs.");
        sparse.UnsetValue(5);
        Require.True(!sparse.HasValue(5) && sparse.Size() == 1, "TObj sparse array did not unset.");
    }

    private static void MeshVS()
    {
        using Handle_MeshVS_Mesh mesh = Handle_MeshVS_Mesh.Create(true);
        using Handle_MeshVS_Drawer drawer = Handle_MeshVS_Drawer.Create();
        drawer.SetInteger((int)MeshVS_DrawerAttribute.MeshVS_DA_MaxFaceNodes, 12);
        drawer.SetBoolean((int)MeshVS_DrawerAttribute.MeshVS_DA_ShowEdges, false);
        drawer.SetDouble((int)MeshVS_DrawerAttribute.MeshVS_DA_EdgeWidth, 2.5);
        mesh.SetDrawer(drawer);
        using Handle_MeshVS_Drawer current = mesh.GetDrawer();
        int nodes = 0;
        bool edges = true;
        double width = 0;
        Require.True(current.GetInteger((int)MeshVS_DrawerAttribute.MeshVS_DA_MaxFaceNodes, ref nodes) && nodes == 12, "MeshVS integer differs.");
        Require.True(current.GetBoolean((int)MeshVS_DrawerAttribute.MeshVS_DA_ShowEdges, ref edges) && !edges, "MeshVS boolean differs.");
        Require.True(current.GetDouble((int)MeshVS_DrawerAttribute.MeshVS_DA_EdgeWidth, ref width) && width == 2.5, "MeshVS double differs.");
        Require.True(mesh.GetBuildersCount() == 0, "A new MeshVS mesh has builders.");
    }

    private static void Expression()
    {
        using Handle_ExprIntrp_GenExp parser = Handle_ExprIntrp_GenExp.Create();
        using (var text = new TCollection_AsciiString("3*4+2^3"))
            parser.Process(text);
        Require.True(parser.IsDone(), "The expression was not parsed.");
        using Handle_Expr_GeneralExpression expression = parser.Expression();
        Require.True(expression.EvaluateNumeric() == 20, "The expression value differs.");
        using Handle_Expr_GeneralExpression simple = expression.Simplified();
        using TCollection_AsciiString printed = expression.String();
        Require.True(simple.EvaluateNumeric() == 20 && !string.IsNullOrEmpty(printed.ToCString()), "The simplified expression differs.");
        using (var bad = new TCollection_AsciiString("3*(4"))
        {
            try { parser.Process(bad); }
            catch (Exception) { return; } // ExprIntrp_SyntaxError
        }
        Require.True(!parser.IsDone(), "An unbalanced expression was accepted.");
    }

    private static void DrawObjects()
    {
        // ~Draw_Interpretor calls Tcl_Exit(0) and ends the process; 8.0.1-preview.11 proxies run it on
        // Dispose, so this case uses Draw's drawable objects only (see D179 batch 8).
        using Handle_Draw_Number number = Handle_Draw_Number.Create(2.5);
        Require.True(number.Value() == 2.5, "Draw number differs.");
        number.Value(-4.25);
        Require.True(number.Value() == -4.25, "Draw number was not set.");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using var free = new Draw_Color(Draw_ColorKind.Draw_rouge);
        using var connected = new Draw_Color(Draw_ColorKind.Draw_vert);
        using var edges = new Draw_Color(Draw_ColorKind.Draw_jaune);
        using var isos = new Draw_Color(Draw_ColorKind.Draw_blanc);
        using Handle_DBRep_DrawableShape drawable = Handle_DBRep_DrawableShape.Create(box, free, connected, edges, isos, 100, 2, 30);
        drawable.DisplayOrientation(true);
        using TopoDS_Shape shown = drawable.Shape();
        Require.True(shown.IsSame(box) && Count(shown, TopAbs_ShapeEnum.TopAbs_FACE) == 6, "Drawable shape differs.");
    }

    private static void DrawInterpreter()
    {
        // 8.0.1-preview.12: a Draw_Interpretor proxy never runs ~Draw_Interpretor (Tcl_Exit(0)); the
        // next case running at all shows that Dispose did not end the process.
        var interpreter = new Draw_Interpretor();
        interpreter.Init();
        Require.True(interpreter.Eval("expr {6*7}") == 0 && interpreter.Result() == "42", "Tcl expr differs.");
        Require.True(interpreter.Eval("set greeting \"OCCT 中文\"; string length $greeting") == 0 && interpreter.Result() == "7", "Tcl string differs.");
        Require.True(interpreter.Eval("error boom") != 0 && interpreter.Result() == "boom", "A Tcl error was not reported.");
        Require.True(Draw_Interpretor.Complete("set a 1") && !Draw_Interpretor.Complete("set a {1"), "Tcl completeness differs.");
        interpreter.Dispose();
        Require.Throws<ObjectDisposedException>(() => interpreter.Eval("expr 1"));
        using (Draw_Interpretor global = Draw.GetInterpretor())
            Require.True(global != null, "No global Draw interpreter proxy.");
    }

#if OCCT_WINDOWS
    private static void D3DHost()
    {
        // Only the desktop OpenGL build packages D3DHost; GLES and Linux packages must not ship it.
        Type? factory = Type.GetType("OCCT.Handle_D3DHost_GraphicDriverFactory, OCCT.Wrapper.D3DHost");
        bool packaged = File.Exists(Path.Combine(AppContext.BaseDirectory, "OCCT.Wrapper.D3DHost.dll"));
        Require.True((factory != null) == packaged, "D3DHost type and assembly presence differ.");
        if (factory == null) return;
        using var value = (IDisposable)factory.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes)!.Invoke(null, null)!;
        using var name = (IDisposable)factory.GetMethod("Name", Type.EmptyTypes)!.Invoke(value, null)!;
        string text = (string)name.GetType().GetMethod("ToCString", Type.EmptyTypes)!.Invoke(name, null)!;
        Require.True(text.Contains("D3D", StringComparison.OrdinalIgnoreCase), "D3DHost factory name differs: " + text);
    }
#endif
}
