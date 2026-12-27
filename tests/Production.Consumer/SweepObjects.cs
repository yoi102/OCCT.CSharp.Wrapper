// Fifth batch of step 13 of the construct-dispose sweep (since schema 19): the families and classes that the fourth batch left with
// the most members. A family takes only the members named here, since its other members need nothing more than the earlier steps gave:
//   OCAF attributes: with content and on a label of a data framework of their own; the other attribute of Restore, Paste and
//     DeltaOnModification is one of the same class on another label (OCCT casts it down and follows the result);
//   attribute drivers (BinM..., XmlM...): the attribute is of the driver's class, with content; what a driver reads is what the same
//     driver wrote into a binary record or an XML element just before, and the relocation table has header data;
//   document storage drivers and CDF_Store: a document that an application opened and saved;
//   persistent classes of the old storage format: read from an object of zeros (zero is the null reference, the empty array's bounds
//     and every number), and written after that;
//   presentable objects: with a shading aspect of their own for Material and PolygonOffsets;
//   BVH sets: the triangles of the meshed box, three boxes, the triangles of a square mesh; shape checks: in the context of the shape
//     that contains theirs; IGES general modules: an entity of the module's package, with its case number.
// The classes of ObjectReceiver each get the state that their documentation or OCCT's own callers give them first: a shape loaded and
// cut by a line, a fillet built, a boundary filled, a solver run, and so on.
// As in the rest of step 13, nothing of this counts as valid arguments: a fault is an OCCT precondition.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly HashSet<string> ObjectTypes = new(StringComparer.Ordinal)
    {
        "BRepFeat_MakeCylindricalHole", "BRepIntCurveSurface_Inter", "IntCurvesFace_ShapeIntersector", "BRepFilletAPI_MakeFillet", "BRepFilletAPI_MakeChamfer",
        "Handle_GeomFill_Frenet", "Handle_GeomFill_DiscreteTrihedron", "Handle_GeomFill_Darboux", "Handle_GeomFill_EvolvedSection", "Handle_GeomFill_SweepFunction",
        "Handle_Approx_SweepFunction", "GeomFill_ConstrainedFilling", "GeomFill_Profiler", "GeomFill_SectionGenerator",
        "RWObj_ObjWriterContext", "IGESData_ParamReader", "IGESData_ParamCursor", "Handle_Interface_FileReaderData", "Handle_IGESData_IGESReaderData",
        "Handle_Interface_UndefinedContent", "Handle_Interface_ParamList", "Interface_EntityList", "IGESData_IGESWriter", "BRepToIGES_BRWire", "BRepToIGES_BRShell", "BRepToIGES_BRSolid",
        "BRepToIGESBRep_Entity", "IGESToBRep_BRepEntity", "IGESToBRep_CurveAndSurface", "IGESToBRep_TopoCurve", "IGESToBRep_TopoSurface", "IGESToBRep_BasicCurve",
        "IGESToBRep_BasicSurface", "Handle_Transfer_ResultFromModel",
        "TNaming_Iterator", "TNaming_OldShapeIterator", "TNaming_NewShapeIterator", "TFunction_IFunction", "CDF_Store",
        "HLRBRep_FaceIterator", "Handle_Font_FTFont", "GeomPlate_MakeApprox", "Handle_GeomPlate_CurveConstraint",
        "BRepMAT2d_BisectingLocus", "MAT2d_Tool2d", "MAT2d_Mat2d", "Handle_MAT2d_Circuit",
        "BRepOffsetAPI_MakeFilling", "BRepFill_Filling", "Poly_Connect", "Handle_Poly_Triangulation", "Handle_Poly_CoherentTriangulation", "Handle_Poly_MergeNodesTool",
        "RWMesh_FaceIterator", "OSD_FileNode", "Handle_Resource_Manager", "BRepOffset_Analyse", "Handle_Law_Composite",
        "Geom2dAPI_ExtremaCurveCurve", "GeomAPI_ExtremaCurveCurve", "BRepExtrema_ExtFF", "BRepExtrema_DistShapeShape",
        "Handle_BRepMeshData_PCurve", "Handle_IMeshData_PCurve", "Handle_BRepMeshData_Curve", "Handle_IMeshData_Curve",
        "BRepSweep_Translation", "BRepSweep_Rotation", "BRepSweep_Trsf", "BRepSweep_NumLinearRegularSweep", "Handle_TransferBRep_ShapeListBinder", "TopoDSFunctions",
        "TopOpeBRepDS_BuildTool", "BRepPrim_Builder", "BRepSweep_Builder",
        "math_NewtonMinimum", "math_FRPR", "math_BFGS", "math_FunctionSetRoot", "math_NewtonFunctionSetRoot",
    };

    private static bool IsAttribute(Type type) => type.Name == "Handle_TDF_Attribute" || type.GetMethod("AsTDF_Attribute", Type.EmptyTypes) != null;

    private static bool IsAttributeDriver(Type type) =>
        (Named(type, "Handle_BinM") || Named(type, "Handle_XmlM")) && type.GetMethod("SourceType", Type.EmptyTypes) != null && type.GetMethod("NewEmpty", Type.EmptyTypes) != null;

    private static bool IsDocumentDriver(Type type) => Named(type, "Handle_") && type.Name.EndsWith("Drivers_DocumentStorageDriver", StringComparison.Ordinal);

    private static bool IsPersistentObject(Type type) => type.Name == "Handle_StdObjMgt_Persistent" || type.GetMethod("AsStdObjMgt_Persistent", Type.EmptyTypes) != null;

    private static bool IsPresentable(Type type) => type.Name == "Handle_PrsMgr_PresentableObject" || type.GetMethod("AsPrsMgr_PresentableObject", Type.EmptyTypes) != null;

    private static bool IsIndexedSet(Type type) =>
        type.Name is "Handle_BRepExtrema_TriangleSet" or "Handle_BVH_Triangulation_float_3_" || Named(type, "Handle_BOPTools_BoxSet_") || Named(type, "Handle_BVH_BoxSet_");

    private static bool IsGeneralModule(Type type) => Named(type, "Handle_IGES") && type.Name.EndsWith("_GeneralModule", StringComparison.Ordinal) && type.Name != "Handle_IGESData_GeneralModule";

    private static bool IsShapeCheck(Type type) => Named(type, "Handle_BRepCheck_");

    private static bool IsObjectType(Type type) =>
        type.Namespace == "OCCT" && (ObjectTypes.Contains(type.Name) || IsStateType(type) || IsAttribute(type) || IsAttributeDriver(type) || IsDocumentDriver(type) || IsPersistentObject(type)
                                     || IsPresentable(type) || IsIndexedSet(type) || IsGeneralModule(type) || IsShapeCheck(type));

    // Whether step 13 takes a member of a class of this batch (false for a family's other members).
    private static bool IsObjectMember(Type type, MethodBase member)
    {
        if (ObjectTypes.Contains(type.Name) || IsStateType(type)) return true;
        if (member.IsStatic || member is ConstructorInfo) return false;
        string call = member.Name;
        if (IsAttribute(type)) return call is "Restore" or "Paste" or "DeltaOnModification" || Named(type, "Handle_TDataStd_") || type.Name == "Handle_XCAFDoc_GraphNode";
        if (IsAttributeDriver(type)) return call == "Paste";
        if (IsDocumentDriver(type)) return call is "Write" or "WriteBounded";
        if (IsPersistentObject(type)) return call is "Read" or "Write";
        if (IsPresentable(type)) return call is "Material" or "PolygonOffsets";
        return true;
    }

    // ---- OCAF

    private static TDF_Label NewLabel(List<IDisposable> made)
    {
        if (!scene!.TryGetValue("label root", out object? root))
        {
            var data = Keep(Handle_TDF_Data.Create(), made);
            scene["label root"] = root = Keep(data.Root(), made);
        }
        return Keep(((TDF_Label)root).NewChild(), made);
    }

    // An attribute of the class with content, on a new label; null if the class has no form without arguments.
    private static IDisposable? AttributeObject(Type type, List<IDisposable> made, bool content = true)
    {
        TDF_Label label = NewLabel(made);
        if (type.Name == "Handle_TNaming_NamedShape" && content)
        {
            var builder = Keep(TNaming_Builder.Create(label), made);
            builder.Generated(S<TopoDS_Shape>("TopoDS_Shape", made));
            return Keep(builder.NamedShape(), made);
        }
        if (type.Name == "Handle_TDF_Attribute") return Keep(((Handle_TDataStd_Integer)AttributeObject(typeof(Handle_TDataStd_Integer), made)!).AsTDF_Attribute(), made);
        switch (type.Name) // Abstract ones: one of their subclasses.
        {
            case "Handle_TDataStd_GenericExtString": return Keep(((Handle_TDataStd_Name)AttributeObject(typeof(Handle_TDataStd_Name), made, content)!).AsTDataStd_GenericExtString(), made);
            case "Handle_TDataXtd_Pattern": return Keep(((Handle_TDataXtd_PatternStd)AttributeObject(typeof(Handle_TDataXtd_PatternStd), made, content)!).AsTDataXtd_Pattern(), made);
            case "Handle_XCAFDoc_Note": return Keep(((Handle_XCAFDoc_NoteComment)AttributeObject(typeof(Handle_XCAFDoc_NoteComment), made, content)!).AsXCAFDoc_Note(), made);
        }
        if (type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is not { } create) return null;
        var attribute = Keep((IDisposable)create.Invoke(null, null)!, made);
        label.AddAttribute(Keep(BaseAttribute(attribute), made));
        if (content) FillAttribute(attribute, made);
        return attribute;
    }

    private static Handle_TDF_Attribute BaseAttribute(IDisposable attribute) =>
        attribute as Handle_TDF_Attribute ?? (Handle_TDF_Attribute)attribute.GetType().GetMethod("AsTDF_Attribute", Type.EmptyTypes)!.Invoke(attribute, null)!;

    private static void FillAttribute(IDisposable attribute, List<IDisposable> made)
    {
        Type type = attribute.GetType();
        TCollection_ExtendedString Text(string text) => Keep(TCollection_ExtendedString.FromUtf8(text), made);
        switch (attribute)
        {
            case Handle_TDataStd_NamedData named:
                named.SetInteger(Text("occt"), 1);
                named.SetReal(Text("occt"), 1);
                named.SetString(Text("occt"), Text("occt"));
                named.SetByte(Text("occt"), 1);
                named.SetArrayOfIntegers(Text("occt"), Keep(Handle_NCollection_HArray1_int.Create(Integers(made, 1, 2)), made));
                named.SetArrayOfReals(Text("occt"), Keep(Handle_NCollection_HArray1_double.Create(Reals(made, 1, 2)), made));
                return;
            case Handle_TDataStd_Variable variable:
                variable.Set(1.0);
                variable.Name(Text("occt"));
                if (scene!["member"] is "Expression" or "Desassign" or "IsCaptured") Keep(variable.Assign(), made);
                return;
            case Handle_TDF_Reference reference:
                reference.Set(NewLabel(made));
                return;
            case Handle_TDataStd_AsciiString text:
                text.Set(Keep(new TCollection_AsciiString("occt"), made));
                return;
        }
        MethodInfo[] members = type.GetMethods(BindingFlags.Public | BindingFlags.Instance);
        if (type.GetMethod("Init", [typeof(int), typeof(int)]) is { } init) // The arrays: three elements.
        {
            init.Invoke(attribute, [1, 3]);
            if (members.FirstOrDefault(m => m.Name == "SetValue" && m.GetParameters() is [{ } index, { } value] && index.ParameterType == typeof(int) && value.ParameterType.Name is "TDF_Label" or "TCollection_ExtendedString") is { } set)
                for (int i = 1; i <= 3; i++)
                    Try(() => set.Invoke(attribute, [i, set.GetParameters()[1].ParameterType.Name == "TDF_Label" ? NewLabel(made) : Text("occt")]));
        }
        else if (members.FirstOrDefault(m => m.Name == "Append" && m.GetParameters().Length == 1 && type.Name.EndsWith("List", StringComparison.Ordinal)) is { } append)
        {
            Type element = append.GetParameters()[0].ParameterType;
            for (int i = 0; i < 3; i++) append.Invoke(attribute, [element.Name == "TDF_Label" ? NewLabel(made) : Synthesize(element, made)]);
        }
    }

    private static object? AttributeArgument(MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.ParameterType.Name;
        if (receiver == null) return null;
        switch (name)
        {
            case "Handle_TDF_Attribute": // Paste writes into an empty one.
                return AttributeObject(receiver.GetType(), made, call != "Paste") is { } other ? Keep(BaseAttribute(other), made) : null;
            case "Handle_TDF_RelocationTable": return Handle_TDF_RelocationTable.Create(true);
            case "Handle_TDF_DeltaOnModification":
                return AttributeObject(receiver.GetType(), made) is { } old ? BaseAttribute((IDisposable)receiver).DeltaOnModification(Keep(BaseAttribute(old), made)) : null;
            case "TCollection_ExtendedString" when receiver is Handle_TDataStd_NamedData: return TCollection_ExtendedString.FromUtf8("occt");
            case "Int32" when receiver is Handle_XCAFDoc_GraphNode: return 1;
            case "Handle_XCAFDoc_GraphNode": return scene!.TryGetValue("related node", out object? related) ? related : null;
        }
        return null;
    }

    private static object? DriverArgument(MethodBase member, ParameterInfo parameter, object receiver, List<IDisposable> made)
    {
        Type driver = receiver.GetType();
        bool binary = Named(driver, "Handle_BinM"), reads = member.GetParameters()[0].ParameterType.Name != "Handle_TDF_Attribute";
        Handle_Storage_HeaderData Header()
        {
            var header = Keep(Handle_Storage_HeaderData.Create(), made);
            header.SetStorageVersion(12);
            return header;
        }
        Handle_TDF_Attribute Content(bool content)
        {
            var empty = Keep((Handle_TDF_Attribute)driver.GetMethod("NewEmpty", Type.EmptyTypes)!.Invoke(receiver, null)!, made);
            string kind = "Handle_" + Keep(empty.DynamicType(), made).Name();
            if (TypesByName().TryGetValue(kind, out Type? type) && AttributeObject(type, made, content) is { } attribute) return Keep(BaseAttribute(attribute), made);
            NewLabel(made).AddAttribute(empty);
            return empty;
        }
        object Record()
        {
            if (binary) return Keep(new BinObjMgt_Persistent(), made);
            var document = Keep(LDOM_Document.createDocument(Keep(new LDOMString("occt"), made)), made);
            var element = Keep(new XmlObjMgt_Persistent(), made);
            element.CreateElement(Keep(document.getDocumentElement(), made), Keep(new LDOMString("occt"), made), 1);
            return element;
        }
        switch (parameter.ParameterType.Name)
        {
            case "Handle_TDF_Attribute": return Content(!reads);
            case "BinObjMgt_Persistent" or "XmlObjMgt_Persistent":
                object record = Record();
                if (!reads) return record;
                MethodInfo write = driver.GetMethods().First(m => m.Name == "Paste" && m.GetParameters()[0].ParameterType == typeof(Handle_TDF_Attribute));
                object table = binary ? Keep(new NCollection_IndexedMap_opencascade__handle_Standard_Transient(), made) : Keep(new XmlObjMgt_SRelocationTable(), made);
                Try(() => write.Invoke(receiver, [Content(true), record, table]));
                if (record is BinObjMgt_Persistent written) written.SetPosition(12); // After the record's head.
                return record;
            case "BinObjMgt_RRelocationTable":
                var from = new BinObjMgt_RRelocationTable();
                from.SetHeaderData(Header());
                return from;
            case "XmlObjMgt_RRelocationTable":
                var fromElements = new XmlObjMgt_RRelocationTable();
                fromElements.SetHeaderData(Header());
                return fromElements;
        }
        return null;
    }

    private static Handle_CDM_Document SavedDocument(List<IDisposable> made)
    {
        if (!scene!.TryGetValue("saved document", out object? document)) scene["saved document"] = document = Keep(Application("Handle_CDM_Document", made), made);
        return (Handle_CDM_Document)document;
    }

    private static TDF_Label NamedLabel(List<IDisposable> made) // The box modified into the second one.
    {
        if (scene!.TryGetValue("named label", out object? known)) return (TDF_Label)known;
        TDF_Label label = NewLabel(made);
        Keep(TNaming_Builder.Create(label), made).Modify(S<TopoDS_Shape>("TopoDS_Shape", made), S<TopoDS_Shape>("box2", made));
        scene["named label"] = label;
        return label;
    }

    private static TDF_Label FunctionLabel(List<IDisposable> made)
    {
        if (scene!.TryGetValue("function label", out object? known)) return (TDF_Label)known;
        TDF_Label label = NewLabel(made);
        TFunction_IFunction.NewFunction(label, Keep(new Standard_GUID("6b2d8a30-7f2e-4f6d-9d1c-0f3a5a9c0001"), made));
        scene["function label"] = label;
        return label;
    }

    // ---- The old storage format

    private static int sceneZeros; // See WriteSections: how many zeros the stored object holds.
    private static bool sceneFalling; // Falling positive reals in their place, for the values of gp.

    private static StdObjMgt_ReadData Zeros(List<IDisposable> made, bool falling = false)
    {
        sceneFalling = falling;
        (bool reading, string? section, bool values) = (sceneReading, sceneSection, sceneValues);
        (sceneReading, sceneSection, sceneValues, sceneZeros) = (true, "object", false, 512);
        try
        {
            var driver = Keep(Driver(Handle_FSD_BinaryFile.Create, d => d.AsStorage_BaseDriver(), "workflow-zeros.fsd", made), made);
            return Keep(new StdObjMgt_ReadData(Keep(driver.AsStorage_BaseDriver(), made), 1), made);
        }
        finally { (sceneReading, sceneSection, sceneValues, sceneZeros, sceneFalling) = (reading, section, values, 0, false); }
    }

    // ---- Geometry and topology

    private static gp_Pnt P(double x, double y, double z, List<IDisposable> made) => Keep(new gp_Pnt(x, y, z), made);

    private static gp_Dir Up(List<IDisposable> made) => Keep(new gp_Dir(0, 0, 1), made);

    private static gp_Lin ThroughBox(List<IDisposable> made) => Keep(new gp_Lin(P(5, 10, -5, made), Up(made)), made);

    private static Handle_Geom_Curve Segment(gp_Pnt from, gp_Pnt to, List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt(1, 2), made);
        poles.SetValue(1, from);
        poles.SetValue(2, to);
        return Keep(Keep(Handle_Geom_BezierCurve.Create(poles), made).AsGeom_Curve(), made);
    }

    private static Handle_GeomFill_Boundary FilledSide(int side, int sides, List<IDisposable> made) // Of a square or a triangle in z = 0.
    {
        (double, double)[] corners = sides == 4 ? [(0, 0), (10, 0), (10, 10), (0, 10)] : [(0, 0), (10, 0), (0, 10)];
        ((double x1, double y1), (double x2, double y2)) = (corners[side - 1], corners[side % sides]);
        var curve = Keep(Handle_GeomAdaptor_Curve.Create(Segment(P(x1, y1, 0, made), P(x2, y2, 0, made), made)), made);
        return Keep(Keep(Handle_GeomFill_SimpleBound.Create(Keep(curve.AsAdaptor3d_Curve(), made), 1e-4, 1e-2), made).AsGeomFill_Boundary(), made);
    }

    private static Handle_Poly_Triangulation SquareMesh(List<IDisposable> made) // Four nodes, two triangles, texture coordinates and normals.
    {
        if (scene!.TryGetValue("square mesh", out object? known)) return (Handle_Poly_Triangulation)known;
        var mesh = Keep(Handle_Poly_Triangulation.Create(4, 2, true, true), made);
        for (int i = 1; i <= 4; i++)
        {
            (double x, double y) = (i is 2 or 3 ? 10 : 0, i >= 3 ? 10 : 0);
            mesh.SetNode(i, P(x, y, 0, made));
            mesh.SetUVNode(i, Keep(new gp_Pnt2d(x, y), made));
            mesh.SetNormal(i, Up(made));
        }
        mesh.SetTriangle(1, Keep(new Poly_Triangle(1, 2, 3), made));
        mesh.SetTriangle(2, Keep(new Poly_Triangle(1, 3, 4), made));
        scene["square mesh"] = mesh;
        return mesh;
    }

    private static TopoDS_Face SphereFace(List<IDisposable> made) =>
        Keep(TopoDSFunctions.Face(Keep(Keep(new TopExp_Explorer(Keep(Keep(new BRepPrimAPI_MakeSphere(P(0, 0, 20, made), 5), made).Shape(), made), TopAbs_ShapeEnum.TopAbs_FACE), made).Current(), made)), made);

    private static TopoDS_Face PlaneFace(List<IDisposable> made) =>
        Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Up(made)), made), -10, 10, -10, 10), made).Face(), made);

    private static TopoDS_Edge StraightEdge(gp_Pnt from, gp_Pnt to, List<IDisposable> made) => Keep(Keep(new BRepBuilderAPI_MakeEdge(from, to), made).Edge(), made);

    // A shape of the kind with no content, which a builder may fill; a compound and a compsolid may stay so.
    private static TopoDS_Shape Fresh(string kind, List<IDisposable> made)
    {
        var builder = Keep(new BRep_Builder(), made);
        switch (kind)
        {
            case "Edge": var edge = Keep(new TopoDS_Edge(), made); builder.MakeEdge(edge); return edge;
            case "Face": var face = Keep(new TopoDS_Face(), made); builder.MakeFace(face); return face;
            case "Wire": var wire = Keep(new TopoDS_Wire(), made); builder.MakeWire(wire); return wire;
            case "Shell": var shell = Keep(new TopoDS_Shell(), made); builder.MakeShell(shell); return shell;
            case "Solid": var solid = Keep(new TopoDS_Solid(), made); builder.MakeSolid(solid); return solid;
            case "CompSolid": var solids = Keep(new TopoDS_CompSolid(), made); builder.MakeCompSolid(solids); return solids;
            default: var compound = Keep(new TopoDS_Compound(), made); builder.MakeCompound(compound); return compound;
        }
    }

    private static TopoDS_Shape OfKind(string kind, List<IDisposable> made) =>
        kind is "Compound" or "CompSolid" ? Fresh(kind, made) : (TopoDS_Shape)Scene("TopoDS_" + kind, made);

    private static TopoDS_Shape Context(string kind, List<IDisposable> made) => // The shape of the box that contains the first one of the kind.
        kind switch { "Vertex" => OfKind("Edge", made), "Edge" => OfKind("Face", made), "Wire" => OfKind("Face", made), "Face" => OfKind("Shell", made), _ => OfKind("Solid", made) };

    private static NCollection_Sequence_NCollection_Sequence_opencascade__handle_Geom2d_Geometry SquareFigure(List<IDisposable> made)
    {
        var contour = Keep(new NCollection_Sequence_opencascade__handle_Geom2d_Geometry(), made);
        (double X, double Y)[] corners = [(0, 0), (10, 0), (10, 10), (0, 10)];
        for (int i = 0; i < 4; i++)
        {
            (double x1, double y1) = corners[i];
            (double x2, double y2) = corners[(i + 1) % 4];
            var line = Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(x1, y1), made), Keep(new gp_Dir2d(x2 - x1, y2 - y1), made)), made);
            var side = Keep(Handle_Geom2d_TrimmedCurve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
            contour.Append(Keep(side.AsGeom2d_Geometry(), made));
        }
        var figure = Keep(new NCollection_Sequence_NCollection_Sequence_opencascade__handle_Geom2d_Geometry(), made);
        figure.Append(contour);
        return figure;
    }

    // The bisectors of a square, step by step as BRepMAT2d_BisectingLocus::Compute makes them.
    private static Handle_MAT2d_Circuit Circuit(bool performed, List<IDisposable> made)
    {
        if (performed && scene!.TryGetValue("circuit", out object? known)) return (Handle_MAT2d_Circuit)known;
        var circuit = Keep(Handle_MAT2d_Circuit.Create(GeomAbs_JoinType.GeomAbs_Arc, false), made);
        if (!performed) return circuit;
        var closed = Keep(new NCollection_Sequence_bool(), made);
        closed.Append(true);
        circuit.Perform(SquareFigure(made), closed, 1, true);
        scene!["circuit"] = circuit;
        return circuit;
    }

    private static MAT2d_Tool2d BisectorTool(List<IDisposable> made)
    {
        if (scene!.TryGetValue("bisector tool", out object? known)) return (MAT2d_Tool2d)known;
        var tool = Keep(new MAT2d_Tool2d(), made);
        tool.Sense(MAT_Side.MAT_Left);
        tool.InitItems(Circuit(true, made));
        scene["bisector tool"] = tool;
        return tool;
    }

    private static MAT2d_Mat2d Bisectors(List<IDisposable> made)
    {
        if (scene!.TryGetValue("bisectors", out object? known)) return (MAT2d_Mat2d)known;
        var bisectors = Keep(new MAT2d_Mat2d(), made);
        bisectors.CreateMat(BisectorTool(made));
        bisectors.Init();
        scene["bisectors"] = bisectors;
        return bisectors;
    }

    private static T ParameterMesh<T>(T curve, Action<T, int> add)
    {
        for (int i = 0; i < 3; i++) add(curve, i);
        return curve;
    }

    private static Handle_Interface_ParamList ParameterList(List<IDisposable> made)
    {
        var parameters = Keep(Handle_Interface_ParamSet.Create(8), made);
        Utf8Symbol one = Keep(Utf8Symbol.Intern("1"), made);
        for (int i = 0; i < 8; i++) parameters.Append(one, 1, Interface_ParamType.Interface_ParamInteger, 1);
        return Keep(parameters.Params(0, 0), made);
    }

    // ---- Receivers

    private static IDisposable? ObjectReceiver(Type type, MethodBase member, List<IDisposable> made)
    {
        string name = type.Name, call = member.Name;
        TopoDS_Shape Box() => S<TopoDS_Shape>("TopoDS_Shape", made);
        if (IsStateType(type) && StateReceiver(type, member, made) is { } state) return state;
        if (IsAttribute(type))
        {
            IDisposable? attribute = AttributeObject(type, made);
            if (attribute is Handle_XCAFDoc_GraphNode node)
            {
                var other = (Handle_XCAFDoc_GraphNode)AttributeObject(type, made)!;
                if (call.EndsWith("Father", StringComparison.Ordinal)) node.SetFather(other);
                else node.SetChild(other);
                scene!["related node"] = other;
            }
            return attribute;
        }
        if (IsPersistentObject(type) && call == "Write" && type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is { } persistent)
        {
            var stored = Keep((IDisposable)persistent.Invoke(null, null)!, made);
            type.GetMethod("Read", [typeof(StdObjMgt_ReadData)])!.Invoke(stored, [Zeros(made)]);
            return stored;
        }
        if (IsPresentable(type))
        {
            IDisposable shown = IsWorkflowType(type) ? (IDisposable)Scene(name, made) : (IDisposable)Synthesize(type, made)!;
            Handle_PrsMgr_PresentableObject presentable = shown as Handle_PrsMgr_PresentableObject
                ?? Keep((Handle_PrsMgr_PresentableObject)type.GetMethod("AsPrsMgr_PresentableObject", Type.EmptyTypes)!.Invoke(shown, null)!, made);
            Keep(presentable.Attributes(), made).SetupOwnShadingAspect();
            return shown;
        }
        if (Named(type, "Handle_BOPTools_BoxSet_") || Named(type, "Handle_BVH_BoxSet_"))
        {
            MethodInfo? add = type.GetMethods().FirstOrDefault(m => m.Name == "Add" && m.GetParameters().Length == 2);
            if (add == null || type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is not { } create) return null;
            var boxes = Keep((IDisposable)create.Invoke(null, null)!, made);
            for (int i = 0; i < 3; i++) add.Invoke(boxes, [.. add.GetParameters().Select(p => Synthesize(p.ParameterType, made))]);
            return boxes;
        }
        if (IsShapeCheck(type))
        {
            string kind = name["Handle_BRepCheck_".Length..];
            if (kind == "Result")
            {
                var vertex = Keep(Handle_BRepCheck_Vertex.Create(S<TopoDS_Vertex>("TopoDS_Vertex", made)), made);
                vertex.InContext(Context("Vertex", made));
                vertex.InitContextIterator();
                return Keep(vertex.AsBRepCheck_Result(), made);
            }
            var check = Keep((IDisposable)type.GetMethods(BindingFlags.Public | BindingFlags.Static).First(m => m.Name == "Create" && m.GetParameters().Length == 1).Invoke(null, [OfKind(kind, made)])!, made);
            Try(() => type.GetMethod("InContext", [typeof(TopoDS_Shape)])!.Invoke(check, [Context(kind, made)]));
            type.GetMethod("InitContextIterator", Type.EmptyTypes)!.Invoke(check, null);
            return check;
        }
        switch (name)
        {
            case "Handle_BRepExtrema_TriangleSet":
                var faces = Keep(new NCollection_DynamicArray_TopoDS_Shape_(), made);
                using (var explorer = new TopExp_Explorer(Meshed(made), TopAbs_ShapeEnum.TopAbs_FACE))
                    for (; explorer.More(); explorer.Next()) Keeping(faces.Append(Keep(explorer.Current(), made)), made);
                return Handle_BRepExtrema_TriangleSet.Create(faces);
            case "Handle_BVH_Triangulation_float_3_":
                var triangles = Keep(Handle_BVH_Triangulation_float_3_.Create(), made);
                var corners = Keep(new NCollection_LinearVector_NCollection_Vec3_float__(), made);
                for (int i = 0; i < 4; i++) Keeping(corners.Append(Keep(new NCollection_Vec3_float_(i % 2, i / 2, 0), made)), made);
                var elements = Keep(new NCollection_LinearVector_NCollection_Vec4_int__(), made);
                for (int i = 0; i < 2; i++) Keeping(elements.Append(Keep(new NCollection_Vec4_int_(i, i + 1, i + 2, 0), made)), made);
                triangles.SetField_Vertices(corners);
                triangles.SetField_Elements(elements);
                return triangles;
            case "BRepFeat_MakeCylindricalHole":
                var hole = new BRepFeat_MakeCylindricalHole();
                hole.Init(Box(), Keep(new gp_Ax1(P(5, 10, -5, made), Up(made)), made));
                return hole;
            case "BRepIntCurveSurface_Inter":
                var pierced = new BRepIntCurveSurface_Inter();
                pierced.Init(Box(), ThroughBox(made), 1e-6);
                return pierced;
            case "IntCurvesFace_ShapeIntersector":
                var sorted = new IntCurvesFace_ShapeIntersector();
                sorted.Load(Box(), 1e-6);
                if (call is not ("Load" or "Perform" or "PerformNearest")) sorted.Perform(ThroughBox(made), -100, 100);
                return sorted;
            case "BRepFilletAPI_MakeFillet":
                var fillet = new BRepFilletAPI_MakeFillet(Box());
                fillet.Add(1, S<TopoDS_Edge>("TopoDS_Edge", made));
                if (call is "NbSurfaces" or "NewFaces" or "ComputedSurface" or "StripeStatus" or "NbComputedSurfaces") fillet.Build();
                return fillet;
            case "BRepFilletAPI_MakeChamfer":
                var chamfer = new BRepFilletAPI_MakeChamfer(Box());
                if (call is "GetDistAngle" or "IsDistanceAngle") chamfer.AddDA(1, 0.5, S<TopoDS_Edge>("TopoDS_Edge", made), S<TopoDS_Face>("TopoDS_Face", made));
                else if (call is "Dists" or "IsTwoDistances") chamfer.Add(1, 2, S<TopoDS_Edge>("TopoDS_Edge", made), S<TopoDS_Face>("TopoDS_Face", made));
                else chamfer.Add(1, S<TopoDS_Edge>("TopoDS_Edge", made));
                return chamfer;
            case "Handle_GeomFill_Frenet":
                var frenet = Handle_GeomFill_Frenet.Create();
                frenet.SetCurve((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", "circle", made));
                frenet.SetInterval(0, 1);
                return frenet;
            case "Handle_GeomFill_DiscreteTrihedron":
                var discrete = Handle_GeomFill_DiscreteTrihedron.Create();
                discrete.SetCurve((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", "circle", made));
                discrete.SetInterval(0, 1);
                return discrete;
            case "Handle_GeomFill_Darboux":
                var darboux = Handle_GeomFill_Darboux.Create(); // It reads the surface of a curve on one.
                var onSurface = (Handle_Adaptor3d_CurveOnSurface)CurveAdaptor("Handle_Adaptor3d_CurveOnSurface", "circle", made);
                darboux.SetCurve(Keep(SceneUpcast(onSurface, onSurface.AsAdaptor3d_Curve()), made));
                darboux.SetInterval(0, 1);
                return darboux;
            case "Handle_GeomFill_EvolvedSection":
                return EvolvedSection(made);
            case "Handle_GeomFill_SweepFunction" or "Handle_Approx_SweepFunction":
                var swept = Keep(Handle_GeomFill_SweepFunction.Create(Keep(EvolvedSection(made).AsGeomFill_SectionLaw(), made), S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made), 0, 0, 1), made);
                swept.SetInterval(0, 1);
                return name == "Handle_GeomFill_SweepFunction" ? swept : SceneUpcast(swept, swept.AsApprox_SweepFunction());
            case "GeomFill_ConstrainedFilling":
                var constrained = new GeomFill_ConstrainedFilling(8, 10);
                if (call != "Init") constrained.Init(FilledSide(1, 4, made), FilledSide(2, 4, made), FilledSide(3, 4, made), FilledSide(4, 4, made));
                return constrained;
            case "GeomFill_Profiler":
                var profiler = new GeomFill_Profiler();
                profiler.AddCurve(Segment(P(0, 0, 0, made), P(10, 0, 0, made), made));
                profiler.AddCurve(Segment(P(0, 0, 5, made), P(10, 5, 5, made), made));
                if (call != "Perform") profiler.Perform(1e-4);
                return profiler;
            case "GeomFill_SectionGenerator":
                var sections = new GeomFill_SectionGenerator();
                sections.AddCurve(Segment(P(0, 0, 0, made), P(10, 0, 0, made), made));
                sections.AddCurve(Segment(P(0, 0, 5, made), P(10, 5, 5, made), made));
                sections.Perform(1e-4);
                sections.SetParam(Keep(Handle_NCollection_HArray1_double.Create(Reals(made, 0, 1)), made));
                return sections;
            case "RWObj_ObjWriterContext":
                var obj = new RWObj_ObjWriterContext(Keep(new TCollection_AsciiString("workflow.obj"), made));
                if (call != "WriteHeader") obj.WriteHeader(4, 2, Keep(new TCollection_AsciiString(), made), Keep(new NCollection_IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString(), made));
                return obj;
            case "IGESData_ParamReader":
                return new IGESData_ParamReader(ParameterList(made), ReadingCheck(made), 0, 8, 1);
            case "IGESData_ParamCursor":
                return new IGESData_ParamCursor(1, 2, 3);
            case "Handle_Interface_ParamList":
                return ParameterList(made);
            case "Handle_Interface_FileReaderData" or "Handle_IGESData_IGESReaderData":
                var records = Keep(Handle_IGESData_IGESReaderData.Create(2, 10), made);
                Utf8Symbol one = Keep(Utf8Symbol.Intern("1"), made);
                for (int i = 1; i <= 2; i++)
                {
                    for (int j = 0; j < 3; j++) records.AddParam(i, one, Interface_ParamType.Interface_ParamInteger, 1);
                    records.InitParams(i);
                }
                var bound = Keep(Handle_IGESGeom_Point.Create(), made);
                records.BindEntity(1, Keep(bound.AsStandard_Transient(), made));
                return name == "Handle_IGESData_IGESReaderData" ? records : SceneUpcast(records, records.AsInterface_FileReaderData());
            case "Handle_Interface_UndefinedContent": // A literal, then an entity.
                var content = Handle_Interface_UndefinedContent.Create();
                content.Reservate(4, 4);
                content.AddLiteral(Interface_ParamType.Interface_ParamInteger, Keep(Handle_TCollection_HAsciiString.Create("1"), made));
                content.AddEntity(Interface_ParamType.Interface_ParamIdent, Keep(Keep(Handle_IGESGeom_Point.Create(), made).AsStandard_Transient(), made));
                return content;
            case "Interface_EntityList":
                var list = new Interface_EntityList();
                list.Append(Keep(Keep(Handle_IGESGeom_Point.Create(), made).AsStandard_Transient(), made));
                return list;
            case "IGESData_IGESWriter":
                return Writer(call, made);
            case "BRepToIGES_BRWire": return new BRepToIGES_BRWire(ToIges(new BRepToIGES_BREntity(), made));
            case "BRepToIGES_BRShell": return new BRepToIGES_BRShell(ToIges(new BRepToIGES_BREntity(), made));
            case "BRepToIGES_BRSolid": return new BRepToIGES_BRSolid(ToIges(new BRepToIGES_BREntity(), made));
            case "BRepToIGESBRep_Entity": return ToIges(new BRepToIGESBRep_Entity(), made);
            case "IGESToBRep_CurveAndSurface": return FromIges(made);
            case "IGESToBRep_BRepEntity" or "IGESToBRep_TopoCurve" or "IGESToBRep_TopoSurface" or "IGESToBRep_BasicCurve" or "IGESToBRep_BasicSurface":
                return (IDisposable)type.GetConstructor([typeof(IGESToBRep_CurveAndSurface)])!.Invoke([FromIges(made)]);
            case "Handle_Transfer_ResultFromModel":
                Handle_Transfer_TransientProcess process = S<Handle_Transfer_TransientProcess>("Handle_Transfer_TransientProcess", made);
                var result = Handle_Transfer_ResultFromModel.Create();
                result.Fill(process, Keep(process.Root(1), made));
                return result;
            case "TNaming_Iterator": return TNaming_Iterator.Create(NamedLabel(made));
            case "TNaming_OldShapeIterator": return TNaming_OldShapeIterator.Create(S<TopoDS_Shape>("box2", made), NamedLabel(made));
            case "TNaming_NewShapeIterator": return TNaming_NewShapeIterator.Create(Box(), NamedLabel(made));
            case "TFunction_IFunction": // Any driver will do for the function's identifier.
                Keep(Handle_TFunction_DriverTable.Get(), made).AddDriver(Keep(new Standard_GUID("6b2d8a30-7f2e-4f6d-9d1c-0f3a5a9c0001"), made), Keep(Keep(Handle_DNaming_BoxDriver.Create(), made).AsTFunction_Driver(), made));
                return TFunction_IFunction.Create(FunctionLabel(made));
            case "CDF_Store": return new CDF_Store(SavedDocument(made));
            case "HLRBRep_FaceIterator":
                var hidden = new HLRBRep_FaceIterator();
                if (call != "InitEdge") hidden.InitEdge(HiddenFace(made));
                return hidden;
            case "Handle_Font_FTFont":
                var font = Handle_Font_FTFont.Create();
                font.FindAndInit(Keep(new TCollection_AsciiString("Arial"), made), Font_FontAspect.Font_FontAspect_Regular, Keep(new Font_FTFontParams(16, 72), made), Font_StrictLevel.Font_StrictLevel_Any); // Without that font, the one within OCCT.
                return font;
            case "Handle_GeomPlate_CurveConstraint":
                var bounding = (Handle_Adaptor3d_CurveOnSurface)CurveAdaptor("Handle_Adaptor3d_CurveOnSurface", "circle", made);
                return Handle_GeomPlate_CurveConstraint.Create(Keep(SceneUpcast(bounding, bounding.AsAdaptor3d_Curve()), made), 1);
            case "BRepMAT2d_BisectingLocus":
                var locus = new BRepMAT2d_BisectingLocus();
                if (call != "Compute") locus.Compute(Keep(new BRepMAT2d_Explorer(S<TopoDS_Face>("TopoDS_Face", made)), made));
                return locus;
            case "MAT2d_Tool2d":
                if (call is not ("CreateBisector" or "TrimBisector" or "IntersectBisector" or "Distance" or "GeomBis" or "ChangeGeomBis" or "BisecFusion" or "Dump")) return BisectorTool(made);
                Bisectors(made);
                return BisectorTool(made);
            case "MAT2d_Mat2d":
                return call is "CreateMat" or "CreateMatOpen" ? new MAT2d_Mat2d(call == "CreateMatOpen") : Bisectors(made);
            case "Handle_MAT2d_Circuit": return Circuit(call != "Perform", made);
            case "BRepOffsetAPI_MakeFilling" or "BRepFill_Filling":
                return Filled(name, call, made);
            case "Poly_Connect":
                var connect = new Poly_Connect(SquareMesh(made));
                if (call == "Next") connect.Initialize(1);
                return connect;
            case "Handle_Poly_Triangulation": return SquareMesh(made);
            case "Handle_Poly_CoherentTriangulation": return Handle_Poly_CoherentTriangulation.Create(SquareMesh(made));
            case "Handle_Poly_MergeNodesTool":
                var merging = Handle_Poly_MergeNodesTool.Create(0, 0, 4);
                if (call is "Result" or "ChangeOutput" or "ElementNodeIndex") merging.AddTriangulation(SquareMesh(made));
                return merging;
            case "RWMesh_FaceIterator": return new RWMesh_FaceIterator(Meshed(made));
            case "OSD_FileNode":
                File.WriteAllText("workflow-node.txt", "occt");
                return new OSD_File(Keep(new OSD_Path(Keep(new TCollection_AsciiString("workflow-node.txt"), made)), made));
            case "Handle_Resource_Manager":
                var resources = Handle_Resource_Manager.Create("occt");
                resources.SetResource("occt", "1");
                return resources;
            case "BRepOffset_Analyse":
                var analysed = new BRepOffset_Analyse();
                analysed.Perform(Box(), 0.1);
                return analysed;
            case "Handle_Law_Composite":
                var laws = Handle_Law_Composite.Create(0, 10, 1e-6);
                var parts = Keep(laws.ChangeLaws(), made);
                for (int i = 0; i < 2; i++)
                {
                    var linear = Keep(Handle_Law_Linear.Create(), made);
                    linear.Set(5 * i, i + 1, 5 * i + 5, i + 2);
                    Keeping(parts.Append(Keep(linear.AsLaw_Function(), made)), made);
                }
                laws.SetChangeLaws(parts); // ChangeLaws returned a copy.
                return laws;
            case "Geom2dAPI_ExtremaCurveCurve":
                return new Geom2dAPI_ExtremaCurveCurve(KindCurve2d("circle", made), Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 20), made), Keep(new gp_Dir2d(1, 0), made)), made).AsGeom2d_Curve(), made), 0, 6, -10, 10);
            case "GeomAPI_ExtremaCurveCurve": // Two lines that pass each other.
                Handle_Geom_Curve Line(gp_Pnt at, double x, double y) => Keep(Keep(Handle_Geom_Line.Create(at, Keep(new gp_Dir(x, y, 0), made)), made).AsGeom_Curve(), made);
                return new GeomAPI_ExtremaCurveCurve(Line(P(0, 0, 0, made), 1, 0), Line(P(0, 0, 5, made), 0, 1));
            case "BRepExtrema_ExtFF":
                return new BRepExtrema_ExtFF(PlaneFace(made), SphereFace(made));
            case "BRepExtrema_DistShapeShape":
                return call.StartsWith("ParOnEdge", StringComparison.Ordinal)
                    ? new BRepExtrema_DistShapeShape(StraightEdge(P(-5, 0, 0, made), P(5, 0, 0, made), made), StraightEdge(P(0, -5, 5, made), P(0, 5, 5, made), made))
                    : new BRepExtrema_DistShapeShape(PlaneFace(made), SphereFace(made));
            case "Handle_BRepMeshData_PCurve" or "Handle_IMeshData_PCurve":
                var onFace = ParameterMesh((Handle_BRepMeshData_PCurve)Synthesize(typeof(Handle_BRepMeshData_PCurve), made)!, (c, i) => c.AddPoint(Keep(new gp_Pnt2d(i, 0), made), i));
                return name == "Handle_BRepMeshData_PCurve" ? onFace : SceneUpcast(onFace, onFace.AsIMeshData_PCurve());
            case "Handle_BRepMeshData_Curve" or "Handle_IMeshData_Curve":
                var inSpace = ParameterMesh(Keep(Handle_BRepMeshData_Curve.Create(Keep(Handle_NCollection_IncAllocator.Create(), made)), made), (c, i) => c.AddPoint(P(i, 0, 0, made), i));
                return name == "Handle_BRepMeshData_Curve" ? inSpace : SceneUpcast(inSpace, inSpace.AsIMeshData_Curve());
            case "BRepSweep_Rotation":
                return new BRepSweep_Rotation(S<TopoDS_Face>("TopoDS_Face", made), Keep(new Sweep_NumShape(2, TopAbs_ShapeEnum.TopAbs_EDGE), made), Keep(new TopLoc_Location(), made),
                                              Keep(new gp_Ax1(P(-20, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made), 1, true);
            case "BRepSweep_Translation" or "BRepSweep_Trsf" or "BRepSweep_NumLinearRegularSweep":
                return new BRepSweep_Translation(S<TopoDS_Face>("TopoDS_Face", made), Keep(new Sweep_NumShape(2, TopAbs_ShapeEnum.TopAbs_EDGE), made), Keep(new TopLoc_Location(), made),
                                                 Keep(new gp_Vec(-5, 0, 0), made), true);
            case "Handle_TransferBRep_ShapeListBinder":
                var binder = Handle_TransferBRep_ShapeListBinder.Create();
                binder.AddResult(call is "CompSolid" or "Compound" or "Edge" or "Face" or "Shell" or "Solid" or "Vertex" or "Wire" ? OfKind(call, made) : Box());
                return binder;
            case "BRepPrim_Builder": return new BRepPrim_Builder(Keep(new BRep_Builder(), made));
            case "math_NewtonMinimum" or "math_FRPR" or "math_BFGS" or "math_FunctionSetRoot" or "math_NewtonFunctionSetRoot":
                return Solver(name, call, made);
        }
        return null;
    }

    private static Handle_GeomFill_EvolvedSection EvolvedSection(List<IDisposable> made) // A segment that grows from 1 to 2 on [0, 1].
    {
        var law = Keep(Handle_Law_Linear.Create(), made);
        law.Set(0, 1, 1, 2);
        var section = Keep(Handle_GeomFill_EvolvedSection.Create(Segment(P(0, 0, 0, made), P(2, 0, 0, made), made), Keep(law.AsLaw_Function(), made)), made);
        section.SetInterval(0, 1);
        return section;
    }

    private static HLRBRep_FaceData HiddenFace(List<IDisposable> made) => Keep(Keep(S<Handle_HLRBRep_Data>("Handle_HLRBRep_Data", made).FDataArray(), made).Value(1), made);

    private static T ToIges<T>(T entity, List<IDisposable> made) where T : BRepToIGES_BREntity
    {
        Keep(entity, made);
        IGESSolid.Init();
        ShapeAlgo.Init();
        entity.SetModel(Keep(Handle_IGESData_IGESModel.Create(), made));
        entity.SetTransferProcess(Keep(Handle_Transfer_FinderProcess.Create(), made));
        return entity;
    }

    private static IGESToBRep_CurveAndSurface FromIges(List<IDisposable> made)
    {
        if (scene!.TryGetValue("from iges", out object? known)) return (IGESToBRep_CurveAndSurface)known;
        Handle_IGESData_IGESModel model = S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made);
        var process = Keep(Handle_Transfer_TransientProcess.Create(), made);
        process.SetModel(Keep(model.AsInterface_InterfaceModel(), made));
        var reader = Keep(new IGESToBRep_CurveAndSurface(1e-3, 1e-3, 1e-6, true, false, false), made);
        reader.SetModel(model);
        reader.SetTransferProcess(process);
        scene["from iges"] = reader;
        return reader;
    }

    // A writer that has written what precedes the member's part of the file.
    private static IGESData_IGESWriter Writer(string call, List<IDisposable> made)
    {
        Handle_IGESData_IGESModel model = S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made);
        var protocol = Keep(Handle_IGESData_Protocol.DownCast(IgesProtocol(false, made)), made);
        var writer = Keep(new IGESData_IGESWriter(model), made);
        if (call == "SendModel") return writer;
        if (call == "Print")
        {
            writer.SendModel(protocol);
            return writer;
        }
        if (call == "SectionS") return writer;
        writer.SectionS();
        if (call == "SectionG") return writer;
        writer.SectionG(Keep(model.GlobalSection(), made));
        if (call == "SectionsDP") return writer;
        writer.SectionsDP();
        for (int i = 1; i <= (call == "SectionT" ? model.NbEntities() : 1); i++)
        {
            var entity = Keep(model.Entity(i), made);
            if (call == "DirPart") return writer;
            writer.DirPart(entity);
            if (call == "OwnParams") return writer;
            writer.OwnParams(entity);
            if (call == "Associativities") return writer;
            writer.Associativities(entity);
            if (call == "Properties") return writer;
            writer.Properties(entity);
            if (call == "EndEntity") return writer;
            writer.EndEntity();
        }
        return writer;
    }

    private static IDisposable Filled(string name, string call, List<IDisposable> made) // The edges of a square face.
    {
        var wire = Keep(new TopExp_Explorer(PlaneFace(made), TopAbs_ShapeEnum.TopAbs_EDGE), made);
        var edges = new List<TopoDS_Edge>();
        for (; wire.More(); wire.Next()) edges.Add(Keep(TopoDSFunctions.Edge(Keep(wire.Current(), made)), made));
        bool build = call is "G0Error" or "G1Error" or "G2Error" or "Face" or "Generated" or "Shape" or "IsDone";
        if (name == "BRepFill_Filling")
        {
            var surface = Keep(new BRepFill_Filling(), made);
            foreach (TopoDS_Edge edge in edges) surface.Add(edge, GeomAbs_Shape.GeomAbs_C0);
            if (build) surface.Build();
            return surface;
        }
        var filling = Keep(new BRepOffsetAPI_MakeFilling(), made);
        foreach (TopoDS_Edge edge in edges) filling.Add(edge, GeomAbs_Shape.GeomAbs_C0);
        if (build) filling.Build();
        return filling;
    }

    // ---- Solvers, on (x - 1)^2 + (y - 2)^2 and on x + y = 3, x - y = -1

    private static math_MultipleVarFunctionWithHessian Bowl(List<IDisposable> made) =>
        Keep(new MathMultipleVarFunctionWithHessianEvaluator(2, (ReadOnlySpan<double> x, out double value, Span<double> gradient, Span<double> hessian) =>
        {
            value = (x[0] - 1) * (x[0] - 1) + (x[1] - 2) * (x[1] - 2);
            if (gradient.Length == 2) (gradient[0], gradient[1]) = (2 * (x[0] - 1), 2 * (x[1] - 2));
            if (hessian.Length == 4) (hessian[0], hessian[1], hessian[2], hessian[3]) = (2, 0, 0, 2);
            return true;
        }), made);

    private static math_MultipleVarFunctionWithGradient Slope(List<IDisposable> made) =>
        Keep(new MathMultipleVarFunctionWithGradientEvaluator(2, (ReadOnlySpan<double> x, out double value, Span<double> gradient) =>
        {
            value = (x[0] - 1) * (x[0] - 1) + (x[1] - 2) * (x[1] - 2);
            if (gradient.Length == 2) (gradient[0], gradient[1]) = (2 * (x[0] - 1), 2 * (x[1] - 2));
            return true;
        }), made);

    private static math_FunctionSetWithDerivatives Equations(List<IDisposable> made) =>
        Keep(new MathFunctionSetWithDerivativesEvaluator(2, 2, (ReadOnlySpan<double> x, Span<double> values, Span<double> derivatives) =>
        {
            if (values.Length == 2) (values[0], values[1]) = (x[0] + x[1] - 3, x[0] - x[1] + 1);
            if (derivatives.Length == 4) (derivatives[0], derivatives[1], derivatives[2], derivatives[3]) = (1, 1, 1, -1);
            return true;
        }), made);

    private static IDisposable Solver(string name, string call, List<IDisposable> made)
    {
        bool run = call is not ("Perform" or "SetBoundary" or "SetTolerance");
        switch (name)
        {
            case "math_NewtonMinimum":
                math_MultipleVarFunctionWithHessian bowl = Bowl(made);
                var newton = Keep(new math_NewtonMinimum(bowl), made);
                if (run) newton.Perform(bowl, Vector(made, 0, 0));
                return newton;
            case "math_FRPR":
                math_MultipleVarFunctionWithGradient slope = Slope(made);
                var conjugate = Keep(new math_FRPR(slope, 1e-9), made);
                if (run) conjugate.Perform(slope, Vector(made, 0, 0));
                return conjugate;
            case "math_BFGS":
                var quasi = Keep(new math_BFGS(2), made);
                if (run) quasi.Perform(Slope(made), Vector(made, 0, 0));
                return quasi;
            case "math_FunctionSetRoot":
                math_FunctionSetWithDerivatives equations = Equations(made);
                var root = Keep(new math_FunctionSetRoot(equations, Vector(made, 1e-9, 1e-9)), made);
                if (run) root.Perform(equations, Vector(made, 0, 0));
                return root;
            default:
                math_FunctionSetWithDerivatives system = Equations(made);
                var solver = Keep(new math_NewtonFunctionSetRoot(system, Vector(made, 1e-9, 1e-9), 1e-9), made);
                if (run) solver.Perform(system, Vector(made, 0, 0));
                return solver;
        }
    }

    // ---- Arguments

    private static object? ObjectArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        Type t = parameter.ParameterType;
        if (IsStateType(type) && StateArgument(type, member, parameter, receiver, made) is { } chosen) return chosen;
        if (t.IsByRef) return null;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (IsAttribute(type)) return AttributeArgument(member, parameter, receiver, made);
        if (IsAttributeDriver(type)) return receiver == null ? null : DriverArgument(member, parameter, receiver, made);
        if (IsDocumentDriver(type) || owner == "CDF_Store")
            return t.Name switch
            {
                "Handle_CDM_Document" => SavedDocument(made),
                "TCollection_ExtendedString" => TCollection_ExtendedString.FromUtf8(name is "aFolder" ? Environment.CurrentDirectory : Path.Combine(name is "aName" ? "" : Environment.CurrentDirectory, "workflow-again.cbf")),
                "String" => name is "aFolder" ? Environment.CurrentDirectory : name is "aPreviousVersion" ? Path.Combine(Environment.CurrentDirectory, DocumentFile) : name is "aName" ? "workflow-again.cbf" : null,
                _ => null,
            };
        if (IsPersistentObject(type)) return t.Name == "StdObjMgt_ReadData" ? Zeros(made) : null;
        if (IsGeneralModule(type)) return ModuleArgument(type, name, t, made);
        if (IsShapeCheck(type))
        {
            string kind = owner["Handle_BRepCheck_".Length..];
            return t.Name == "TopoDS_Shape" ? Context(kind == "Result" ? "Vertex" : kind, made) : null;
        }
        if (owner == "Handle_BVH_Triangulation_float_3_" || Named(type, "Handle_BVH_BoxSet_") || Named(type, "Handle_BOPTools_BoxSet_") || owner == "Handle_BRepExtrema_TriangleSet")
            return t == typeof(int) ? name == "theIndex2" ? 1 : 0 : t.Name == "NCollection_Array1_int" ? Integers(made, 0, 0, 0) : null;
        if (!ObjectTypes.Contains(owner)) return null;
        if (owner is "math_NewtonMinimum" or "math_FRPR" or "math_BFGS" or "math_FunctionSetRoot" or "math_NewtonFunctionSetRoot")
            return t.Name switch
            {
                "math_MultipleVarFunctionWithHessian" => Bowl(made), "math_MultipleVarFunctionWithGradient" => Slope(made), "math_FunctionSetWithDerivatives" => Equations(made),
                "math_VectorBase_double_" => name.Contains("Inf", StringComparison.Ordinal) || name.Contains("Left", StringComparison.Ordinal) ? Vector(made, -10, -10)
                    : name.Contains("Sup", StringComparison.Ordinal) || name.Contains("Right", StringComparison.Ordinal) ? Vector(made, 10, 10)
                    : name.Contains("Tol", StringComparison.Ordinal) ? Vector(made, 1e-9, 1e-9) : Vector(made, 0, 0),
                "math_Matrix" => Keep(new math_Matrix(1, 2, 1, 2, 0.0), made),
                "Int32" => name.StartsWith("NbVar", StringComparison.Ordinal) ? 2 : 50,
                "Double" => 1e-9,
                _ => null,
            };
        if (Named(type, "Handle_GeomFill_") || owner is "Handle_Approx_SweepFunction" or "GeomFill_Profiler" or "GeomFill_SectionGenerator" or "GeomFill_ConstrainedFilling")
            return FillingArgument(member, name, t, receiver, made);
        if (owner.StartsWith("BRepSweep_", StringComparison.Ordinal) && owner != "BRepSweep_Builder")
            return t.Name switch
            {
                "TopoDS_Shape" when member is not ConstructorInfo => name[^1] switch
                {
                    'F' => OfKind("Face", made), 'E' => OfKind("Edge", made), 'V' => OfKind("Vertex", made), 'S' => OfKind("Face", made),
                    _ => name.EndsWith("Face", StringComparison.Ordinal) ? OfKind("Face", made) : name.EndsWith("Edge", StringComparison.Ordinal) ? OfKind("Edge", made)
                        : name.EndsWith("Vertex", StringComparison.Ordinal) ? OfKind("Vertex", made) : null,
                },
                "TopoDS_Shape" => S<TopoDS_Face>("TopoDS_Face", made),
                "Sweep_NumShape" => name is "aDirV" ? new Sweep_NumShape(1, TopAbs_ShapeEnum.TopAbs_VERTEX) : new Sweep_NumShape(2, TopAbs_ShapeEnum.TopAbs_EDGE),
                _ => null,
            };
        switch (owner)
        {
            case "TopOpeBRepDS_BuildTool" or "BRepPrim_Builder" or "BRepSweep_Builder":
                return BuilderArgument(member, parameter, made);
            case "TopoDSFunctions":
                return t.Name == "TopoDS_Shape" && call.Replace("Mutable", "", StringComparison.Ordinal) is "Compound" or "CompSolid" or "Shell" ? OfKind(call.Replace("Mutable", "", StringComparison.Ordinal), made) : null;
            case "BRepFeat_MakeCylindricalHole":
                return name switch { "Radius" => 2.0, "PFrom" => 0.0, "PTo" => 50.0, "Length" => 10.0, _ => null };
            case "IntCurvesFace_ShapeIntersector" or "BRepIntCurveSurface_Inter":
                return t.Name == "gp_Lin" ? ThroughBox(made) : name switch { "PInf" => -100.0, "PSup" => 100.0, "I" => 1, "Tol" or "theTol" => 1e-6, _ => null };
            case "RWObj_ObjWriterContext":
                return name switch { "theNbNodes" => 4, "theNbElems" => 2, _ => null };
            case "IGESData_ParamCursor": return t == typeof(int) ? call == "SetTerm" ? 0 : 1 : null; // The first term starts after the whole item (IGESData_ParamCursor.cxx).
            case "Handle_Interface_UndefinedContent":
                return t == typeof(int) ? call is "ParamEntity" or "SetEntity" ? 2 : 1 : t.Name == "Handle_TCollection_HAsciiString" ? Handle_TCollection_HAsciiString.Create("1") : null;
            case "BRepOffset_Analyse":
                return t.Name == "TopoDS_Shape" && call != "Perform" && member is not ConstructorInfo ? S<TopoDS_Edge>("TopoDS_Edge", made) : t.Name == "ChFiDS_TypeOfConcavity" ? ChFiDS_TypeOfConcavity.ChFiDS_Convex : null;
            case "GeomPlate_MakeApprox":
                return t.Name == "Handle_GeomPlate_Surface" ? Keep((GeomPlate_BuildPlateSurface)PreparedOther("GeomPlate_BuildPlateSurface", "Surface", made)!, made).Surface()
                    : name switch { "Tol3d" => 1e-2, "dmax" => 0.1, "Nbmax" => 4, "dgmax" => 8, "CritOrder" => 0, "EnlargeCoeff" => 1.1, "Continuity" => GeomAbs_Shape.GeomAbs_C1, _ => null };
            case "Geom2dAPI_ExtremaCurveCurve" or "GeomAPI_ExtremaCurveCurve" or "BRepExtrema_ExtFF" or "BRepExtrema_DistShapeShape" or "BRepFilletAPI_MakeFillet" or "BRepFilletAPI_MakeChamfer"
                or "BRepOffsetAPI_MakeFilling" or "BRepFill_Filling" or "Handle_TransferBRep_ShapeListBinder" or "Handle_Transfer_ResultFromModel" or "BRepMAT2d_BisectingLocus" or "MAT2d_Tool2d"
                or "Handle_MAT2d_Circuit" or "Poly_Connect" or "RWMesh_FaceIterator" or "Handle_Interface_FileReaderData" or "Handle_IGESData_IGESReaderData" or "IGESData_ParamReader"
                or "Handle_BRepMeshData_PCurve" or "Handle_IMeshData_PCurve" or "Handle_BRepMeshData_Curve" or "Handle_IMeshData_Curve" or "Handle_Interface_ParamList" or "Interface_EntityList"
                or "Handle_Poly_Triangulation":
                return IndexedArgument(owner, call, name, t, made);
            case "Handle_Poly_CoherentTriangulation":
                return t == typeof(int) ? name is "iNode1" ? 1 : name is "iNode2" ? 3 : 0
                    : t.Name == "Poly_CoherentTriangle" && receiver is Handle_Poly_CoherentTriangulation coherent ? Keep(coherent.Triangle(0), made) : null;
            case "Handle_Poly_MergeNodesTool":
                return t.Name == "Handle_Poly_Triangulation" ? SquareMesh(made) : name == "theNbFacets" ? 4 : null;
            case "Handle_Law_Composite": return t == typeof(double) && name is "X" or "W" ? 2.5 : t.Name == "NCollection_Array1_double" ? Keep(new NCollection_Array1_double(1, 8), made) : null;
            case "OSD_FileNode": return t.Name == "OSD_Path" ? new OSD_Path(Keep(new TCollection_AsciiString(call is "Copy" or "Move" ? "workflow-node-2.txt" : "workflow-node.txt"), made)) : null;
            case "TNaming_OldShapeIterator" or "TNaming_NewShapeIterator" or "TNaming_Iterator":
                return t.Name switch
                {
                    "TDF_Label" => NamedLabel(made), "TopoDS_Shape" => S<TopoDS_Shape>(owner == "TNaming_OldShapeIterator" ? "box2" : "TopoDS_Shape", made),
                    "TNaming_Iterator" => TNaming_Iterator.Create(NamedLabel(made)), _ => null,
                };
            case "TFunction_IFunction": return t == typeof(int) ? 0 : t.Name == "TDF_Label" ? call == "NewFunction" ? NewLabel(made) : FunctionLabel(made) : null;
            case "HLRBRep_FaceIterator": return t.Name == "HLRBRep_FaceData" ? HiddenFace(made) : null;
            case "Handle_GeomPlate_CurveConstraint": return name == "U" ? 0.5 : null;
            case "MAT2d_Mat2d": return t.Name == "MAT2d_Tool2d" ? BisectorTool(made) : null;
            case "IGESData_IGESWriter": return t.Name == "Handle_IGESData_IGESEntity" && call is not "Send" ? S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made).Entity(1) : null;
        }
        if (owner.StartsWith("BRepToIGES", StringComparison.Ordinal) && t.Name == "TopoDS_Shape" && call.StartsWith("Transfer", StringComparison.Ordinal))
            return call["Transfer".Length..] is "Edge" or "Face" or "Shell" or "Solid" or "Vertex" or "Wire" ? OfKind(call["Transfer".Length..], made) : null;
        return null;
    }

    private static object? IndexedArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        if (t == typeof(int)) return name == "thePosition" ? 1 : 1;
        switch (t.Name)
        {
            case "TopoDS_Face" when owner == "BRepExtrema_ExtFF": return name == "F1" ? PlaneFace(made) : SphereFace(made);
            case "Handle_Poly_Triangulation": return SquareMesh(made);
            case "Handle_MAT2d_Circuit": return Circuit(true, made);
            case "Handle_MAT_Bisector":
                MAT2d_Mat2d bisectors = Bisectors(made);
                if (name == "bisectortwo" && bisectors.More()) bisectors.Next();
                return bisectors.Bisector();
            case "NCollection_Sequence_NCollection_Sequence_opencascade__handle_Geom2d_Geometry": return SquareFigure(made);
            case "NCollection_Sequence_bool":
                var closed = Keep(new NCollection_Sequence_bool(), made);
                closed.Append(true);
                return closed;
            case "BRepMAT2d_Explorer": return new BRepMAT2d_Explorer(S<TopoDS_Face>("TopoDS_Face", made));
            case "Handle_MAT_Arc" or "Handle_MAT_Node" or "Handle_MAT_BasicElt": // Of another locus of the same face.
                var locus = Keep(new BRepMAT2d_BisectingLocus(), made);
                locus.Compute(Keep(new BRepMAT2d_Explorer(S<TopoDS_Face>("TopoDS_Face", made)), made));
                Handle_MAT_Graph graph = Keep(locus.Graph(), made);
                return t.Name switch { "Handle_MAT_Arc" => graph.Arc(1), "Handle_MAT_Node" => graph.Node(1), _ => graph.BasicElt(1) };
        }
        return null;
    }

    private static object? FillingArgument(MethodBase member, string name, Type t, object? receiver, List<IDisposable> made)
    {
        (int poles, int knots, int planar) = (2, 2, 1);
        if (receiver != null && receiver.GetType().GetMethods().FirstOrDefault(m => m.Name is "SectionShape" or "GetShape" && m.GetParameters().All(p => p.ParameterType.IsByRef)) is { } shape)
        {
            object?[] sizes = [.. shape.GetParameters().Select(_ => (object)0)];
            Try(() =>
            {
                shape.Invoke(receiver, sizes);
                (poles, knots) = (Math.Max(1, (int)sizes[0]!), Math.Max(1, (int)sizes[1]!));
                if (sizes.Length == 4) planar = Math.Max(1, (int)sizes[3]!);
            });
        }
        else if (receiver is GeomFill_Profiler profiler) Try(() => (poles, knots) = (profiler.NbPoles(), profiler.NbKnots()));
        switch (t.Name)
        {
            case "Double":
                return name switch { "PTol" => 1e-4, "First" => 0.0, "Last" => 1.0, "Param" or "Radius" => 0.5, _ => null };
            case "Int32":
                return name is "I" or "P" or "Index" ? 1 : null;
            case "NCollection_Array1_gp_Pnt": return Keep(new NCollection_Array1_gp_Pnt(1, poles), made);
            case "NCollection_Array1_gp_Vec": return Keep(new NCollection_Array1_gp_Vec(1, poles), made);
            case "NCollection_Array1_gp_Pnt2d": return Keep(new NCollection_Array1_gp_Pnt2d(1, planar), made);
            case "NCollection_Array1_gp_Vec2d": return Keep(new NCollection_Array1_gp_Vec2d(1, planar), made);
            case "NCollection_Array1_int": return Keep(new NCollection_Array1_int(1, knots), made);
            case "NCollection_Array1_double":
                int intervals = 1;
                if (member.Name == "Intervals" && receiver != null) Try(() => intervals = (int)receiver.GetType().GetMethod("NbIntervals", [typeof(GeomAbs_Shape)])!.Invoke(receiver, [GeomAbs_Shape.GeomAbs_C0])!);
                return Keep(new NCollection_Array1_double(1, member.Name == "Intervals" ? intervals + 1 : name.Contains("Knots", StringComparison.Ordinal) ? knots : poles), made);
            case "GeomAbs_Shape": return GeomAbs_Shape.GeomAbs_C0;
            case "Handle_GeomFill_Boundary":
                return FilledSide(name[^1] - '0', member.GetParameters().Count(p => p.ParameterType == t), made);
            case "Handle_GeomFill_SectionLaw": return EvolvedSection(made).AsGeomFill_SectionLaw();
            case "Handle_Geom_Curve": return Segment(P(0, 0, 0, made), P(2, 0, 0, made), made);
            case "Handle_Law_Function":
                var law = Keep(Handle_Law_Linear.Create(), made);
                law.Set(0, 1, 1, 2);
                return law.AsLaw_Function();
        }
        return null;
    }

    // Builders: what is added to (the first shape) is new and empty, what is added is the box's; a shape to make is a null one.
    private static object? BuilderArgument(MethodBase member, ParameterInfo parameter, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (!Named(t, "TopoDS_")) return null;
        if (call.StartsWith("Make", StringComparison.Ordinal)) return parameter.Position == 0 ? Activator.CreateInstance(t) : null;
        string kind = t.Name != "TopoDS_Shape" ? t.Name["TopoDS_".Length..] : name switch
        {
            "E" or "Ein" or "Eou" or "oldE" => "Edge", "V" => "Vertex", "F" or "oldF" or "newF" or "Fin" or "Fou" => "Face", "W" => "Wire", "Sh" => "Shell", "S" => "Solid",
            "aShape1" => "Shell", "aShape2" => "Face", _ => "",
        };
        if (kind == "") return null;
        return call.StartsWith("Add", StringComparison.Ordinal) && parameter.Position == 0 ? Fresh(kind, made) : OfKind(kind, made);
    }

    private static object? ModuleArgument(Type type, string name, Type t, List<IDisposable> made)
    {
        string package = type.Name["Handle_".Length..^"_GeneralModule".Length];
        if (!scene!.TryGetValue("module entity", out object? known))
        {
            Type kind = TypesByName().Values.Where(x => Named(x, "Handle_" + package + "_") && IsModelEntity(x) && x.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) != null)
                .OrderBy(x => x.Name, StringComparer.Ordinal).First();
            TypesByName()[package].GetMethod("Init", Type.EmptyTypes)!.Invoke(null, null);
            scene["module entity"] = known = EntityOf(kind, made) ?? throw new InvalidOperationException($"No {kind.Name}.");
        }
        var entity = (IDisposable)known;
        object Upcast(IDisposable value) => Keep((IDisposable)value.GetType().GetMethod(t.Name == "Handle_Standard_Transient" ? "AsStandard_Transient" : "AsIGESData_IGESEntity", Type.EmptyTypes)!.Invoke(value, null)!, made);
        switch (t.Name)
        {
            case "Handle_Standard_Transient" or "Handle_IGESData_IGESEntity":
                return Upcast(name is "entto" ? Keep(EmptyEntity(entity.GetType()), made) : entity);
            case "Int32":
                object protocol = Keep((IDisposable)TypesByName()[package].GetMethod("Protocol", Type.EmptyTypes)!.Invoke(null, null)!, made);
                using (var value = (Handle_Standard_Transient)entity.GetType().GetMethod("AsStandard_Transient", Type.EmptyTypes)!.Invoke(entity, null)!)
                    return protocol.GetType().GetMethod("CaseNumber", [typeof(Handle_Standard_Transient)])!.Invoke(protocol, [value]);
            case "Interface_CopyTool" or "Interface_ShareTool" or "Handle_Interface_Check":
                return IgesArgument(entity.GetType(), "", name, t, made);
        }
        return null;
    }
}
