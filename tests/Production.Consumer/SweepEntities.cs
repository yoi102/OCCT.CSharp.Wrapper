// Seventh batch of step 13: STEP and IGES entities with content, the tools that translate them, assembly documents and mesh iterators.
using OCCT;

internal static partial class SweepCases
{
    private static readonly string[] EntityTypes7 =
    [
        // IGES
        "Handle_IGESBasic_Group", "Handle_IGESBasic_GroupWithoutBackP", "Handle_IGESBasic_OrderedGroup", "Handle_IGESBasic_OrderedGroupWithoutBackP", "Handle_IGESData_FreeFormatEntity", "Handle_IGESData_IGESEntity",
        "Handle_IGESData_LevelListEntity", "Handle_IGESData_SingleParentEntity", "Handle_IGESDimen_Section", "Handle_IGESGeom_BSplineCurve", "Handle_IGESGeom_BSplineSurface", "Handle_IGESGraph_LineFontDefPattern",
        "IGESConvGeom_GeomBuilder", "IGESData_ParamCursor", "IGESToBRep_Reader", "IGESCAFControl_Reader",
        // STEP
        "Handle_StepData_Described", "Handle_StepData_Simple", "Handle_StepData_Plex", "Handle_StepData_ESDescr", "Handle_StepData_ECDescr", "Handle_StepData_FileProtocol", "Handle_StepData_StepReaderData",
        "Handle_StepData_UndefinedEntity", "Handle_StepGeom_BezierCurveAndRationalBSplineCurve", "Handle_StepGeom_BezierSurfaceAndRationalBSplineSurface", "Handle_StepGeom_QuasiUniformCurveAndRationalBSplineCurve",
        "Handle_StepGeom_QuasiUniformSurfaceAndRationalBSplineSurface", "Handle_StepGeom_UniformCurveAndRationalBSplineCurve", "Handle_StepGeom_UniformSurfaceAndRationalBSplineSurface",
        "Handle_StepShape_FacetedBrepAndBrepWithVoids", "Handle_StepShape_LoopAndPath", "Handle_StepShape_OrientedClosedShell", "Handle_StepShape_OrientedOpenShell", "Handle_StepShape_OrientedFace", "Handle_StepShape_OrientedPath",
        "Handle_StepShape_ShapeDimensionRepresentation", "Handle_StepDimTol_CommonDatum", "STEPConstruct_AP203Context", "STEPConstruct_Assembly", "STEPConstruct_ExternRefs", "STEPConstruct_Styles", "STEPConstruct_Tool",
        "STEPConstruct_ValidationProps", "StepToTopoDS_Builder", "StepToTopoDS_MakeTransformed", "StepToTopoDS_NMTool", "StepToTopoDS_Tool", "StepToTopoDS_TranslateVertex", "StepToTopoDS_TranslateVertexLoop",
        "TopoDSToStep_Builder", "TopoDSToStep_MakeBrepWithVoids", "TopoDSToStep_MakeFacetedBrep", "TopoDSToStep_MakeFacetedBrepAndBrepWithVoids", "TopoDSToStep_MakeGeometricCurveSet", "TopoDSToStep_MakeManifoldSolidBrep",
        "TopoDSToStep_MakeShellBasedSurfaceModel", "TopoDSToStep_MakeTessellatedItem", "TopoDSToStep_Tool",
        // Meshes, materials, VRML, configurations
        "Handle_RWMesh_MaterialMap", "Handle_RWObj_ObjMaterialMap", "RWMesh_EdgeIterator", "RWMesh_ShapeIterator", "Handle_VrmlData_IndexedFaceSet", "Handle_VrmlData_IndexedLineSet", "DE_ValidationUtils",
        // Assembly documents
        "Handle_XCAFDoc_AssemblyGraph", "Handle_XCAFDoc_AssemblyItemRef", "Handle_XCAFDoc_ShapeTool", "Handle_XCAFDoc_View", "Handle_XCAFDoc_VisMaterialTool", "Handle_XCAFPrs_AISObject", "XCAFDoc_AssemblyIterator", "XCAFDoc_AssemblyItemId",
        "XCAFDoc_Editor", "XCAFPrs_DocumentExplorer",
    ];

    private static Handle_TCollection_HAsciiString Word(string text, List<IDisposable> made) => Keep(Handle_TCollection_HAsciiString.Create(text), made);

    // A new STEP entity of the type, with what its Init with the most arrays takes: entities of the read model, arrays of two.
    private static IDisposable StepEntity(Type type, List<IDisposable> made)
    {
        IDisposable entity = Keep(EmptyEntity(type), made);
        var init = type.GetMethods().Where(m => m.Name == "Init" && m.DeclaringType == type).OrderByDescending(m => m.GetParameters().Count(p => p.ParameterType.Name.Contains("HArray", StringComparison.Ordinal))).ThenByDescending(m => m.GetParameters().Length).First();
        init.Invoke(entity, [.. init.GetParameters().Select(p => EntityContent(p.ParameterType, type.Name, 0, made))]);
        return entity;
    }

    private static T Read<T>(List<IDisposable> made) where T : IDisposable => Shared("read " + typeof(T).Name, () => (T)Entity(typeof(T), made), made);

    private static Handle_StepData_ESDescr PointDescription(List<IDisposable> made) => Shared("point description", () =>
    {
        var number = Keep(Handle_StepData_PDescr.Create(), made);
        number.SetReal();
        var description = Handle_StepData_ESDescr.Create("POINT");
        description.SetNbFields(1);
        description.SetField(1, "x", number);
        return description;
    }, made);

    private static Handle_StepData_ECDescr ComplexDescription(List<IDisposable> made) => Shared("complex description", () =>
    {
        var description = Handle_StepData_ECDescr.Create();
        description.Add(PointDescription(made));
        return description;
    }, made);

    private static Handle_XSControl_WorkSession GraphSession(List<IDisposable> made)
    {
        ReadSession(made).ComputeGraph(true);
        return ReadSession(made);
    }

    private static Handle_StepShape_ShapeDefinitionRepresentation Product(List<IDisposable> made) => Read<Handle_StepShape_ShapeDefinitionRepresentation>(made);

    private static STEPConstruct_Part ProductPart(List<IDisposable> made) => Shared("product part", () =>
    {
        var part = new STEPConstruct_Part();
        part.ReadSDR(Product(made));
        return part;
    }, made);

    private static Handle_StepBasic_ProductDefinition Definition(List<IDisposable> made) => Read<Handle_StepBasic_ProductDefinition>(made);

    private static Handle_StepShape_VertexPoint ReadVertex(List<IDisposable> made) => Read<Handle_StepShape_VertexPoint>(made);

    private static Handle_StepShape_VertexLoop PointLoop(List<IDisposable> made) => Shared("point loop", () =>
    {
        var loop = Handle_StepShape_VertexLoop.Create();
        loop.Init(Word("", made), Keep(ReadVertex(made).AsStepShape_Vertex(), made));
        return loop;
    }, made);

    private static StepToTopoDS_PointPair PointPair(List<IDisposable> made) => Shared("point pair", () =>
        new StepToTopoDS_PointPair(Read<Handle_StepGeom_CartesianPoint>(made), Read<Handle_StepGeom_CartesianPoint>(made)), made);

    // The boundaries of a box with a smaller box inside.
    private static TopoDS_Solid Hollow(List<IDisposable> made) => Shared("hollow", () =>
    {
        var cut = Keep(new BRepAlgoAPI_Cut(Keep(Keep(new BRepPrimAPI_MakeBox(10, 10, 10), made).Shape(), made),
                                           Keep(Keep(new BRepPrimAPI_MakeBox(P(3, 3, 3, made), 2, 2, 2), made).Shape(), made)), made);
        return TopoDSFunctions.Solid(Part(Keep(cut.Shape(), made), TopAbs_ShapeEnum.TopAbs_SOLID, 0, made));
    }, made);

    private static TopoDS_Shape MeshedBox(List<IDisposable> made) => Shared("meshed box", () =>
    {
        var box = Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Shape();
        Keep(Handle_BRepMesh_IncrementalMesh.Create(box, 1), made);
        return box;
    }, made);

    // Polygons as VRML keeps them: an array of pointers to a count and the indices. The memory is never freed, as the child ends after this target.
    private static nint Polygons(params int[] indices)
    {
        nint polygon = System.Runtime.InteropServices.Marshal.AllocHGlobal(sizeof(int) * (indices.Length + 1)), table = System.Runtime.InteropServices.Marshal.AllocHGlobal(IntPtr.Size);
        System.Runtime.InteropServices.Marshal.WriteInt32(polygon, indices.Length);
        System.Runtime.InteropServices.Marshal.Copy(indices, 0, polygon + sizeof(int), indices.Length);
        System.Runtime.InteropServices.Marshal.WriteIntPtr(table, polygon);
        return table;
    }

    private static Handle_XCAFDoc_VisMaterial Plastic(List<IDisposable> made) => Shared("plastic", () =>
    {
        var common = Keep(new XCAFDoc_VisMaterialCommon(), made);
        var material = Handle_XCAFDoc_VisMaterial.Create();
        common.SetField_IsDefined(true);
        material.SetCommonMaterial(common);
        return material;
    }, made);

    private static XCAFPrs_Style RedStyle(List<IDisposable> made)
    {
        var style = Keep(new XCAFPrs_Style(), made);
        style.SetColorSurf(Keep(new Quantity_Color(1, 0, 0, Quantity_TypeOfColor.Quantity_TOC_RGB), made));
        return style;
    }

    // A document with an assembly of two placed assemblies of two placed boxes.
    private static Handle_TDocStd_Document AssemblyDocument(List<IDisposable> made) => Shared("assembly document", () =>
    {
        var document = Handle_TDocStd_Document.Create(Keep(new TCollection_ExtendedString("BinXCAF"), made));
        Keep(Handle_XCAFApp_Application.GetApplication(), made).InitDocument(Keep(document.AsCDM_Document(), made));
        var builder = Keep(new BRep_Builder(), made);
        TopoDS_Shape part = Keep(Keep(new BRepPrimAPI_MakeBox(1, 2, 3), made).Shape(), made);
        for (int level = 0; level < 2; level++)
        {
            var compound = Keep(new TopoDS_Compound(), made);
            builder.MakeCompound(compound);
            for (int i = 0; i < 2; i++)
            {
                var shift = Keep(new gp_Trsf(), made);
                shift.SetTranslation(Keep(new gp_Vec(level == 0 ? 5 * i : 0, level == 0 ? 0 : 5 * i, 0), made));
                builder.Add(compound, Keep(part.Located(Keep(new TopLoc_Location(shift), made)), made));
            }
            part = compound;
        }
        Keep(Handle_XCAFDoc_DocumentTool.ShapeTool(Keep(document.Main(), made)), made).AddShape(part, true);
        return document;
    }, made);

    private static Handle_XCAFDoc_ShapeTool AssemblyShapes(List<IDisposable> made) => Shared("assembly shapes", () => Handle_XCAFDoc_DocumentTool.ShapeTool(Keep(AssemblyDocument(made).Main(), made)), made);

    private static TDF_Label AssemblyLabel(List<IDisposable> made) => Shared("assembly label", () =>
    {
        var labels = Keep(new NCollection_Sequence_TDF_Label(), made);
        AssemblyShapes(made).GetFreeShapes(labels);
        return labels.Value(1);
    }, made);

    private static XCAFDoc_AssemblyItemId AssemblyItem(List<IDisposable> made) => Shared("assembly item", () =>
    {
        var entry = Keep(new TCollection_AsciiString(), made);
        TDF_Tool.Entry(AssemblyLabel(made), entry);
        return new XCAFDoc_AssemblyItemId(entry);
    }, made);

    private static Handle_XCAFDoc_GraphNode Occurrence(List<IDisposable> made) => Shared("occurrence", () => // The first box of the first placed assembly.
    {
        var path = Keep(new NCollection_Sequence_TDF_Label(), made);
        TDF_Label at = AssemblyLabel(made);
        for (int level = 0; level < 2; level++)
        {
            var parts = Keep(new NCollection_Sequence_TDF_Label(), made);
            Handle_XCAFDoc_ShapeTool.GetComponents(at, parts);
            TDF_Label component = Keep(parts.Value(1), made), referred = Keep(new TDF_Label(), made);
            path.Append(component);
            Handle_XCAFDoc_ShapeTool.GetReferredShape(component, referred);
            at = referred;
        }
        var node = new Handle_XCAFDoc_GraphNode();
        AssemblyShapes(made).SetSHUO(path, node);
        return node;
    }, made);

    private static IDisposable? EntityReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        switch (name)
        {
            case "Handle_IGESData_FreeFormatEntity":
                var free = Keep(Handle_IGESData_FreeFormatEntity.Create(), made);
                free.AddEntity(Interface_ParamType.Interface_ParamIdent, IgesLine(made));
                free.AddLiteral(Interface_ParamType.Interface_ParamText, "text");
                return free;
            case "Handle_IGESData_IGESEntity":
                var line = IgesLine(made);
                var parent = Keep((Handle_IGESBasic_SingleParent)EntityOf(typeof(Handle_IGESBasic_SingleParent), made)!, made);
                Keep(parent.AsIGESData_IGESEntity(), made).Associate(line);
                if (call == "UniqueParent") line.AddProperty(Keep(parent.AsIGESData_IGESEntity(), made));
                line.AddProperty(Keep(LevelNumbers(made).AsIGESData_IGESEntity(), made));
                return line;
            case "Handle_IGESData_LevelListEntity": return LevelNumbers(made).AsIGESData_LevelListEntity();
            case "Handle_IGESData_SingleParentEntity":
                var children = Keep(Handle_NCollection_HArray1_opencascade__handle_IGESData_IGESEntity.Create(1, 1), made);
                children.SetValue(1, IgesLine(made));
                var single = Keep(Handle_IGESBasic_SingleParent.Create(), made);
                single.Init(1, IgesLine(made), children);
                return single.AsIGESData_SingleParentEntity();
            case "Handle_IGESDimen_Section" or "Handle_IGESGeom_BSplineCurve" or "Handle_IGESGeom_BSplineSurface": return EmptyEntity(type);
            case "Handle_IGESGraph_LineFontDefPattern":
                var lengths = Keep(Handle_NCollection_HArray1_double.Create(1, 2), made);
                lengths.SetValue(1, 1);
                lengths.SetValue(2, 2);
                var pattern = Keep(Handle_IGESGraph_LineFontDefPattern.Create(), made);
                pattern.Init(lengths, Word("3", made));
                return pattern;
            case "IGESConvGeom_GeomBuilder":
                var points = Keep(new IGESConvGeom_GeomBuilder(), made);
                for (int i = 0; i < 3; i++) points.AddXYZ(Keep(new gp_XYZ(i, i * i, 0), made));
                return points;
            case "IGESData_ParamCursor": return new IGESData_ParamCursor(1, 1, 3);
            case "IGESToBRep_Reader":
                var reader = Keep(new IGESToBRep_Reader(), made);
                reader.SetModel(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
                return reader;
            case "IGESCAFControl_Reader": return new IGESCAFControl_Reader(IgesSession(made), false);
            case "Handle_StepData_Simple": return Handle_StepData_Simple.Create(PointDescription(made));
            case "Handle_StepData_Described": return Keep(Handle_StepData_Simple.Create(PointDescription(made)), made).AsStepData_Described();
            case "Handle_StepData_Plex":
                var plex = Keep(Handle_StepData_Plex.Create(ComplexDescription(made)), made);
                plex.Add(Keep(Handle_StepData_Simple.Create(PointDescription(made)), made));
                return plex;
            case "Handle_StepData_ESDescr": return PointDescription(made);
            case "Handle_StepData_ECDescr": return ComplexDescription(made);
            case "Handle_StepData_FileProtocol":
                var protocols = Keep(Handle_StepData_FileProtocol.Create(), made);
                protocols.Add(Keep(Handle_StepData_Protocol.DownCast(TheProtocol(false, made)), made));
                return protocols;
            case "Handle_StepData_StepReaderData": return Records(made);
            case "Handle_StepData_UndefinedEntity": return Handle_StepData_UndefinedEntity.Create();
            case "Handle_StepShape_OrientedClosedShell":
                var closed = Keep(Handle_StepShape_OrientedClosedShell.Create(), made);
                closed.Init(Word("", made), Read<Handle_StepShape_ClosedShell>(made), true);
                return closed;
            case "Handle_StepShape_OrientedOpenShell":
                var faces = Keep(Handle_NCollection_HArray1_opencascade__handle_StepShape_Face.Create(1, 1), made);
                faces.SetValue(1, Keep(ReadFace(made).AsStepShape_Face(), made));
                var open = Keep(Handle_StepShape_OpenShell.Create(), made);
                open.Init(Word("", made), faces);
                var oriented = Keep(Handle_StepShape_OrientedOpenShell.Create(), made);
                oriented.Init(Word("", made), open, true);
                return oriented;
            case "Handle_StepShape_OrientedFace":
                var face = Keep(Handle_StepShape_OrientedFace.Create(), made);
                face.Init(Word("", made), Keep(ReadFace(made).AsStepShape_Face(), made), true);
                return face;
            case "Handle_StepShape_OrientedPath":
                var path = Keep(Handle_StepShape_OrientedPath.Create(), made);
                path.Init(Word("", made), Read<Handle_StepShape_EdgeLoop>(made), true);
                return path;
            case "STEPConstruct_AP203Context": return new STEPConstruct_AP203Context();
            case "STEPConstruct_Assembly":
                var assembly = Keep(new STEPConstruct_Assembly(), made);
                assembly.Init(Product(made), Product(made), Read<Handle_StepGeom_Axis2Placement3d>(made), Read<Handle_StepGeom_Axis2Placement3d>(made));
                return assembly;
            case "STEPConstruct_ExternRefs":
                var references = Keep(new STEPConstruct_ExternRefs(GraphSession(made)), made);
                if (call is "LoadExternRefs" or "AddExternRef") return references;
                references.AddExternRef("workflow-part.stp", Definition(made), "AP214");
                if (call is "ProdDef") return references;
                references.WriteExternRefs(1);
                var loaded = Keep(new STEPConstruct_ExternRefs(GraphSession(made)), made);
                loaded.LoadExternRefs();
                return loaded;
            case "STEPConstruct_Styles": return new STEPConstruct_Styles(GraphSession(made));
            case "STEPConstruct_Tool": return new STEPConstruct_Tool(GraphSession(made));
            case "STEPConstruct_ValidationProps": return new STEPConstruct_ValidationProps(GraphSession(made));
            case "StepToTopoDS_Builder": return new StepToTopoDS_Builder();
            case "StepToTopoDS_MakeTransformed": return new StepToTopoDS_MakeTransformed();
            case "StepToTopoDS_NMTool":
                var tool = Keep(new StepToTopoDS_NMTool(Keep(new NCollection_DataMap_opencascade__handle_StepRepr_RepresentationItem_TopoDS_Shape(), made),
                                                        Keep(new NCollection_DataMap_TCollection_AsciiString_TopoDS_Shape(), made)), made);
                tool.Bind(Keep(ReadFace(made).AsStepRepr_RepresentationItem(), made), S<TopoDS_Face>("TopoDS_Face", made));
                return tool;
            case "StepToTopoDS_Tool":
                TranslationTool(made).Bind(Keep(ReadFace(made).AsStepShape_TopologicalRepresentationItem(), made), S<TopoDS_Face>("TopoDS_Face", made));
                TranslationTool(made).BindVertex(Read<Handle_StepGeom_CartesianPoint>(made), S<TopoDS_Vertex>("TopoDS_Vertex", made));
                TranslationTool(made).BindEdge(PointPair(made), S<TopoDS_Edge>("TopoDS_Edge", made));
                return TranslationTool(made);
            case "StepToTopoDS_TranslateVertex":
                return call == "Value" ? new StepToTopoDS_TranslateVertex(Keep(ReadVertex(made).AsStepShape_Vertex(), made), TranslationTool(made), Keep(new StepToTopoDS_NMTool(), made)) : new StepToTopoDS_TranslateVertex();
            case "StepToTopoDS_TranslateVertexLoop":
                return call == "Value" ? new StepToTopoDS_TranslateVertexLoop(PointLoop(made), TranslationTool(made), Keep(new StepToTopoDS_NMTool(), made)) : new StepToTopoDS_TranslateVertexLoop();
            case "TopoDSToStep_Builder": return new TopoDSToStep_Builder(S<TopoDS_Shell>("TopoDS_Shell", made), WritingTool(made), WriteProcess(made), 1);
            case "TopoDSToStep_MakeBrepWithVoids": return new TopoDSToStep_MakeBrepWithVoids(Hollow(made), WriteProcess(made));
            case "TopoDSToStep_MakeFacetedBrep": return new TopoDSToStep_MakeFacetedBrep(S<TopoDS_Solid>("TopoDS_Solid", made), WriteProcess(made));
            case "TopoDSToStep_MakeFacetedBrepAndBrepWithVoids": return new TopoDSToStep_MakeFacetedBrepAndBrepWithVoids(Hollow(made), WriteProcess(made));
            case "TopoDSToStep_MakeGeometricCurveSet": return new TopoDSToStep_MakeGeometricCurveSet(S<TopoDS_Shape>("TopoDS_Shape", made), WriteProcess(made));
            case "TopoDSToStep_MakeManifoldSolidBrep": return new TopoDSToStep_MakeManifoldSolidBrep(S<TopoDS_Solid>("TopoDS_Solid", made), WriteProcess(made));
            case "TopoDSToStep_MakeShellBasedSurfaceModel": return new TopoDSToStep_MakeShellBasedSurfaceModel(S<TopoDS_Shell>("TopoDS_Shell", made), WriteProcess(made));
            case "TopoDSToStep_MakeTessellatedItem":
                return new TopoDSToStep_MakeTessellatedItem((TopoDS_Face)Part(MeshedBox(made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made), WritingTool(made), WriteProcess(made), false, Keep(new StepData_Factors(), made));
            case "TopoDSToStep_Tool":
                WritingTool(made).Bind(S<TopoDS_Face>("TopoDS_Face", made), Keep(ReadFace(made).AsStepShape_TopologicalRepresentationItem(), made));
                return WritingTool(made);
            case "Handle_RWObj_ObjMaterialMap" or "Handle_RWMesh_MaterialMap":
                var materials = Keep(Handle_RWObj_ObjMaterialMap.Create(Text("workflow.mtl", made)), made);
                if (call == "DefineMaterial") materials.AddMaterial(RedStyle(made));
                return name == "Handle_RWObj_ObjMaterialMap" ? materials : materials.AsRWMesh_MaterialMap();
            case "RWMesh_EdgeIterator":
                var corners = Keep(new NCollection_Array1_gp_Pnt(1, 2), made);
                corners.SetValue(1, P(0, 0, 0, made));
                corners.SetValue(2, P(1, 0, 0, made));
                var drawn = Keep(new TopoDS_Edge(), made);
                Keep(new BRep_Builder(), made).MakeEdge(drawn, Keep(Handle_Poly_Polygon3D.Create(corners), made));
                return new RWMesh_EdgeIterator(drawn);
            case "RWMesh_ShapeIterator": return new RWMesh_FaceIterator(MeshedBox(made));
            case "Handle_VrmlData_IndexedFaceSet":
                var sheets = Keep(Handle_VrmlData_IndexedFaceSet.Create(), made);
                sheets.SetPolygons(1, Polygons(0, 1, 2));
                sheets.SetNormalInd(1, Polygons(0, 1, 2));
                return sheets;
            case "Handle_VrmlData_IndexedLineSet":
                var lines = Keep(Handle_VrmlData_IndexedLineSet.Create(), made);
                lines.SetPolygons(1, Polygons(0, 1));
                return lines;
            case "Handle_XCAFDoc_AssemblyGraph": return Handle_XCAFDoc_AssemblyGraph.Create(AssemblyDocument(made));
            case "Handle_XCAFDoc_AssemblyItemRef": return Handle_XCAFDoc_AssemblyItemRef.Set(Keep(Keep(AssemblyDocument(made).Main(), made).FindChild(100, true), made), AssemblyItem(made));
            case "Handle_XCAFDoc_ShapeTool":
                Occurrence(made);
                return AssemblyShapes(made);
            case "Handle_XCAFDoc_View": return Handle_XCAFDoc_View.Set(Keep(Keep(AssemblyDocument(made).Main(), made).FindChild(101, true), made));
            case "Handle_XCAFDoc_VisMaterialTool": return Handle_XCAFDoc_DocumentTool.VisMaterialTool(Keep(AssemblyDocument(made).Main(), made));
            case "Handle_XCAFPrs_AISObject":
                var presented = Keep(Handle_XCAFPrs_AISObject.Create(AssemblyLabel(made)), made);
                S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made).Display(Keep(presented.AsAIS_InteractiveObject(), made), false);
                return presented;
            case "XCAFDoc_AssemblyIterator": return new XCAFDoc_AssemblyIterator(AssemblyDocument(made), 3);
            case "XCAFDoc_AssemblyItemId": return AssemblyItem(made);
            case "XCAFPrs_DocumentExplorer": return new XCAFPrs_DocumentExplorer(AssemblyDocument(made), 0);
        }
        if (Named(type, "Handle_IGESBasic_")) return EmptyEntity(type);
        if (Named(type, "Handle_Step")) return call == "Init" ? EmptyEntity(type) : StepEntity(type, made);
        return null;
    }

    private static Handle_IGESGraph_DefinitionLevel LevelNumbers(List<IDisposable> made) => Shared("level", () =>
    {
        var numbers = Keep(Handle_NCollection_HArray1_int.Create(1, 2), made);
        numbers.SetValue(1, 3);
        numbers.SetValue(2, 4);
        var level = Handle_IGESGraph_DefinitionLevel.Create();
        level.Init(numbers);
        return level;
    }, made);

    private static object? EntityArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        switch (owner)
        {
            case "Handle_IGESGeom_BSplineCurve" or "Handle_IGESGeom_BSplineSurface": // Degree 1, two poles.
                switch (t.Name)
                {
                    case "Handle_NCollection_HArray1_double":
                        bool knots = name.Contains("Knots", StringComparison.Ordinal);
                        var values = Keep(Handle_NCollection_HArray1_double.Create(knots ? -1 : 0, knots ? 2 : 1), made);
                        for (int i = values.Lower(); i <= values.Upper(); i++) values.SetValue(i, knots && i <= 0 ? 0 : 1);
                        return values;
                    case "Handle_NCollection_HArray1_gp_XYZ":
                        var poles = Keep(Handle_NCollection_HArray1_gp_XYZ.Create(0, 1), made);
                        for (int i = 0; i < 2; i++) poles.SetValue(i, Keep(new gp_XYZ(i, 0, 0), made));
                        return poles;
                    case "Handle_NCollection_HArray2_double":
                        var weights = Keep(Handle_NCollection_HArray2_double.Create(0, 1, 0, 1), made);
                        for (int i = 0; i < 4; i++) weights.SetValue(i / 2, i % 2, 1);
                        return weights;
                    case "Handle_NCollection_HArray2_gp_XYZ":
                        var net = Keep(Handle_NCollection_HArray2_gp_XYZ.Create(0, 1, 0, 1), made);
                        for (int i = 0; i < 4; i++) net.SetValue(i / 2, i % 2, Keep(new gp_XYZ(i / 2, i % 2, 0), made));
                        return net;
                }
                return t == typeof(double) ? name.EndsWith("min", StringComparison.Ordinal) ? 0.0 : 1.0 : null;
            case "Handle_StepDimTol_CommonDatum": return EntityContent(t, owner, 0, made);
            case "Handle_StepData_StepReaderData" when call == "ReadAny":
                if (t.Name == "Handle_Standard_Transient") return new Handle_Standard_Transient();
                if (t.Name == "Handle_StepData_PDescr") return Handle_StepData_PDescr.Create();
                break;
            case "Handle_VrmlData_IndexedFaceSet" or "Handle_VrmlData_IndexedLineSet": return t == typeof(int) ? 0 : null;
            case "DE_ValidationUtils":
                if (t.Name == "TCollection_AsciiString") File.WriteAllText("workflow-content.txt", "content");
                return t.Name == "TCollection_AsciiString" ? Text("workflow-content.txt", made) : null;
        }
        switch (t.Name)
        {
            case "Handle_Standard_Type": return call == "TypedAssociativity" ? Handle_IGESData_SingleParentEntity.get_type_descriptor() : Handle_IGESGraph_DefinitionLevel.get_type_descriptor();
            case "Handle_StepData_StepReaderData": return Records(made);
            case "Handle_Interface_Check": return Handle_Interface_Check.Create();
            case "Handle_StepShape_ShapeDefinitionRepresentation": return Product(made);
            case "STEPConstruct_Part": return ProductPart(made);
            case "Handle_StepBasic_ProductDefinition": return Definition(made);
            case "Handle_Transfer_TransientProcess": return ReadProcess(made);
            case "Handle_Transfer_FinderProcess": return WriteProcess(made);
            case "StepToTopoDS_Tool": return TranslationTool(made);
            case "StepToTopoDS_NMTool": return new StepToTopoDS_NMTool();
            case "StepData_Factors": return new StepData_Factors();
            case "TopoDSToStep_Tool": return WritingTool(made);
            case "Handle_StepGeom_CartesianPoint": return Read<Handle_StepGeom_CartesianPoint>(made);
            case "StepToTopoDS_PointPair": return PointPair(made);
            case "Handle_StepShape_TopologicalRepresentationItem": return ReadFace(made).AsStepShape_TopologicalRepresentationItem();
            case "Handle_StepShape_Vertex": return ReadVertex(made).AsStepShape_Vertex();
            case "Handle_StepShape_VertexLoop": return PointLoop(made);
            case "Handle_StepRepr_RepresentationItem": return ReadFace(made).AsStepRepr_RepresentationItem();
            case "Handle_StepRepr_RepresentationContext": return Read<Handle_StepRepr_RepresentationContext>(made);
            case "StepRepr_CharacterizedDefinition":
                var target = Keep(new StepRepr_CharacterizedDefinition(), made);
                target.SetValue(Keep(Definition(made).AsStandard_Transient(), made));
                return target;
            case "Handle_StepShape_ShellBasedSurfaceModel":
                var shell = Keep(new StepShape_Shell(), made);
                shell.SetValue(Keep(Read<Handle_StepShape_ClosedShell>(made).AsStandard_Transient(), made));
                var shells = Keep(Handle_NCollection_HArray1_StepShape_Shell.Create(1, 1), made);
                shells.SetValue(1, shell);
                var model = Keep(Handle_StepShape_ShellBasedSurfaceModel.Create(), made);
                model.Init(Word("", made), shells);
                return model;
            case "Handle_StepRepr_MappedItem":
                var map = Keep(Handle_StepRepr_RepresentationMap.Create(), made);
                var origin = Keep(Read<Handle_StepGeom_Axis2Placement3d>(made).AsStepRepr_RepresentationItem(), made);
                map.Init(origin, Keep(Product(made).UsedRepresentation(), made));
                var mapped = Keep(Handle_StepRepr_MappedItem.Create(), made);
                mapped.Init(Word("", made), map, origin);
                return mapped;
            case "TopoDS_Solid": return owner.Contains("Voids", StringComparison.Ordinal) ? Hollow(made) : S<TopoDS_Solid>("TopoDS_Solid", made);
            case "TopoDS_Shape": return owner == "TopoDSToStep_Tool" ? S<TopoDS_Face>("TopoDS_Face", made) : null;
            case "XCAFPrs_Style": return RedStyle(made);
            case "Handle_XCAFDoc_VisMaterial": return Plastic(made);
            case "Handle_XCAFDoc_GraphNode": return Occurrence(made);
            case "Handle_XCAFView_Object":
                var view = Keep(Handle_XCAFView_Object.Create(), made);
                view.SetName(Word("view", made));
                view.SetViewDirection(Up(made));
                view.SetUpDirection(Keep(new gp_Dir(0, 1, 0), made));
                view.SetProjectionPoint(P(0, 0, 10, made));
                return view;
            case "Handle_TDocStd_Document": return AssemblyDocument(made);
            case "XCAFDoc_AssemblyItemId": return AssemblyItem(made);
            case "Handle_XCAFDoc_ShapeTool": return AssemblyShapes(made);
            case "TDF_Label": return name.Contains("Dst", StringComparison.Ordinal) ? NewLabel(made) : AssemblyLabel(made);
        }
        if (t == typeof(int))
            return name switch
            {
                "type" when call == "SetUser" => 5001, "form" when call == "SetFormNumber" => 31, "datatype" => 2, "num" when owner is "Handle_StepData_StepReaderData" or "Handle_StepData_UndefinedEntity" => 3,
                "num" when owner == "Handle_IGESData_FreeFormatEntity" && call == "ParamValue" => 2, "anum" => 0, "theDepth" => 0, "theLevel" => 2, _ => null,
            };
        if (t == typeof(string)) return owner.StartsWith("Handle_StepData_", StringComparison.Ordinal) ? "x" : null;
        return null;
    }
}
