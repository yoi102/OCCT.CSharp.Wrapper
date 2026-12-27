using OCCT;
using OcctSamples;

// FULL-04 step 3: real workflows of a module beyond a single call.
internal static class WorkflowCases
{
    internal static IEnumerable<(string, Action)> All(string work)
    {
        string directory = Path.Combine(work, "workflows");
        yield return ("full04-workflow-draw-modeling-commands", DrawCommands);
        yield return ("full04-workflow-draw-step-session", () => DrawStepSession(directory));
        yield return ("full04-workflow-vrml-write-read", () => Vrml(directory));
        yield return ("full04-workflow-boolean-cut-volume", BooleanCut);
        yield return ("full04-workflow-ocaf-xml-save-reopen", () => OcafXml(directory));
        yield return ("full04-workflow-expression-derivative", ExpressionDerivative);
    }

    private static string Fresh(string directory, string name)
    {
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, name);
        if (File.Exists(path)) throw new IOException("Use a fresh work directory: " + path);
        return path;
    }

    private static void DrawCommands()
    {
        // As DRAWEXE does: the global interpreter (whose Tcl variables hold the named shapes) is initialized
        // and the modeling test toolkits register their commands. Its proxy never destroys it (preview.12).
        Draw_Interpretor interpreter = Draw.GetInterpretor();
        interpreter.Init();
        DBRep.BasicCommands(interpreter);
        BRepTest.PrimitiveCommands(interpreter);
        Require.True(interpreter.Eval("box b 10 20 30") == 0, "Draw box failed: " + interpreter.Result());
        using var name = new TCollection_AsciiString("b");
        using TopoDS_Shape box = DBRep.Get(name);
        int faces = 0;
        using (var explorer = new TopExp_Explorer(box, TopAbs_ShapeEnum.TopAbs_FACE))
            for (; explorer.More(); explorer.Next()) faces++;
        Require.True(!box.IsNull() && faces == 6, "The Draw box differs.");
        using var builder = new BRepPrimAPI_MakeCylinder(2, 5);
        using TopoDS_Shape cylinder = builder.Shape();
        DBRep.Set("c", cylinder);
        Require.True(interpreter.Eval("nbshapes c") == 0 && (interpreter.Result() ?? "").Contains("FACE", StringComparison.Ordinal),
                     "Draw nbshapes differs: " + interpreter.Result());
        Require.True(interpreter.Eval("box") != 0, "A Draw command without arguments did not fail.");
    }

    private static void DrawStepSession(string directory)
    {
        // XSDRAW's functions read a session that only exists after LoadSession; before it they end the process.
        string path = Fresh(directory, "session.step");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using (var writer = new STEPControl_Writer())
        {
            Require.True(writer.Transfer(box, STEPControl_StepModelType.STEPControl_AsIs) == IFSelect_ReturnStatus.IFSelect_RetDone, "STEP transfer failed.");
            Require.True(writer.Write(path) == IFSelect_ReturnStatus.IFSelect_RetDone, "STEP write failed.");
        }
        Draw_Interpretor interpreter = Draw.GetInterpretor();
        interpreter.Init();
        DBRep.BasicCommands(interpreter);
        Require.True(XSDRAW.LoadSession(), "The XSDRAW session was already loaded.");
        Require.True(!XSDRAW.LoadSession(), "The XSDRAW session was loaded twice.");
        XSDRAWSTEP.Factory(interpreter);
        Require.True(interpreter.Eval("stepread {" + path + "} s *") == 0, "Draw stepread failed: " + interpreter.Result());
        using var name = new TCollection_AsciiString("s_1");
        using TopoDS_Shape read = DBRep.Get(name);
        using var volume = new GProp_GProps();
        Require.True(!read.IsNull(), "stepread stored no shape: " + interpreter.Result());
        BRepGProp.VolumeProperties(read, volume);
        Require.True(Math.Abs(volume.Mass() - 6000) < 1e-6, "The shape read by Draw differs: " + volume.Mass());
        using Handle_Interface_InterfaceModel model = XSDRAW.Model();
        using Handle_Standard_Transient first = XSDRAW.Entity(1);
        Require.True(model.NbEntities() > 100 && XSDRAW.Number(first) == 1, "The session model differs.");
        using Handle_XSControl_TransferReader reader = XSDRAW.TransferReader();
        using Handle_Transfer_TransientProcess process = XSDRAW.TransientProcess();
        Require.True(!reader.IsNull() && process.NbMapped() > 0, "The session did not keep the transfer.");
    }

    private static void Vrml(string directory)
    {
        string path = Fresh(directory, "box.wrl");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using (Handle_BRepMesh_IncrementalMesh mesher = Handle_BRepMesh_IncrementalMesh.Create(box, 0.5))
            Require.True(mesher.IsDone(), "The box was not meshed.");
        using var writer = new VrmlAPI_Writer();
        Require.True(writer.Write(box, path, 2), "VRML write failed.");
        Require.True(File.ReadLines(path).First().StartsWith("#VRML V2.0", StringComparison.Ordinal), "The VRML header differs.");
        using Handle_DEVRML_ConfigurationNode node = Handle_DEVRML_ConfigurationNode.Create();
        using Handle_DEVRML_Provider provider = Handle_DEVRML_Provider.Create(node.AsDE_ConfigurationNode());
        using var name = new TCollection_AsciiString(path);
        using var read = new TopoDS_Shape();
        Require.True(provider.Read(name, read) && !read.IsNull(), "VRML read failed.");
        using var bounds = new Bnd_Box();
        BRepBndLib.Add(read, bounds, true);
        double x0 = 0, y0 = 0, z0 = 0, x1 = 0, y1 = 0, z1 = 0;
        bounds.Get(ref x0, ref y0, ref z0, ref x1, ref y1, ref z1);
        // VRML is in metres and the provider converts to the document's millimetres; only the proportions are fixed.
        double scale = (x1 - x0) / 10;
        Require.True(scale > 0 && Math.Abs((y1 - y0) / scale - 20) < 0.5 && Math.Abs((z1 - z0) / scale - 30) < 0.5, "The VRML box proportions differ.");
    }

    private static void BooleanCut()
    {
        using var boxBuilder = new BRepPrimAPI_MakeBox(10, 10, 10);
        using TopoDS_Shape box = boxBuilder.Shape();
        using var cylinderBuilder = new BRepPrimAPI_MakeCylinder(2, 10);
        using TopoDS_Shape cylinder = cylinderBuilder.Shape();
        using var cut = new BRepAlgoAPI_Cut(box, cylinder);
        Require.True(cut.IsDone() && !cut.HasErrors(), "The boolean cut failed.");
        using TopoDS_Shape result = cut.Shape();
        using var properties = new GProp_GProps();
        BRepGProp.VolumeProperties(result, properties);
        // The cylinder stands on the box corner: a quarter of it is inside the box.
        double expected = 1000 - Math.PI * 4 * 10 / 4;
        Require.Near(expected, properties.Mass(), 1e-6);
    }

    private static void OcafXml(string directory)
    {
        string path = Fresh(directory, "文档 xml.xml");
        using var application = Handle_TDocStd_Application.Create();
        XmlDrivers.DefineFormat(application);
        using (var document = OcafDocuments.New(application, "XmlOcaf"))
        {
            try
            {
                using var main = document.Main();
                using var child = main.FindChild(5);
                OcafDocuments.SetName(child, "XML 名称");
                using var real = Handle_TDataStd_Real.Set(child, 2.5);
                using var fileName = TCollection_ExtendedString.FromUtf8(path);
                Require.True(application.SaveAs(document, fileName) == PCDM_StoreStatus.PCDM_SS_OK, "XML SaveAs failed.");
            }
            finally { application.Close(document); }
        }
        Require.True(File.ReadAllText(path).TrimStart().StartsWith("<?xml", StringComparison.Ordinal), "The file is not XML.");
        using var reopened = new Handle_TDocStd_Document();
        using var nativePath = TCollection_ExtendedString.FromUtf8(path);
        Require.True(application.Open(nativePath, reopened) == PCDM_ReaderStatus.PCDM_RS_OK && !reopened.IsNull(), "XML Open failed.");
        try
        {
            using var main = reopened.Main();
            using var child = main.FindChild(5, false);
            Require.True(!child.IsNull() && OcafDocuments.Name(child) == "XML 名称", "The XML name differs.");
            using var id = Handle_TDataStd_Real.GetID();
            using var found = new Handle_TDF_Attribute();
            Require.True(child.FindAttribute(id, found), "The XML real is absent.");
            using var real = Handle_TDataStd_Real.DownCast(found);
            Require.True(real.Get() == 2.5, "The XML real differs.");
        }
        finally { application.Close(reopened); }
    }

    private static void ExpressionDerivative()
    {
        using var name = new TCollection_AsciiString("x");
        using Handle_Expr_NamedUnknown x = Handle_Expr_NamedUnknown.Create(name);
        using Handle_ExprIntrp_GenExp parser = Handle_ExprIntrp_GenExp.Create();
        using (Handle_Expr_NamedExpression named = x.AsExpr_NamedExpression())
            parser.Use(named);
        using (var text = new TCollection_AsciiString("x^3+2*x"))
            parser.Process(text);
        Require.True(parser.IsDone(), "The expression was not parsed.");
        using Handle_Expr_GeneralExpression expression = parser.Expression();
        using Handle_Expr_GeneralExpression derivative = expression.Derivative(x);
        using var variables = new NCollection_Array1_opencascade__handle_Expr_NamedUnknown(1, 1);
        variables.SetValue(1, x);
        using var values = new NCollection_Array1_double(1, 1);
        values.SetValue(1, 2);
        Require.Near(12, expression.Evaluate(variables, values));
        Require.Near(14, derivative.Evaluate(variables, values)); // 3x^2 + 2 at x = 2
    }
}
