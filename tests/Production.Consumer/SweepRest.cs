using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

// Step 13, seventh batch: single members of many types that needed one argument or one state of their own.
internal static partial class SweepCases
{
    private static readonly HashSet<string> RestTypes = new(StringComparer.Ordinal)
    {
        "BOPDS_CommonBlock", "ChFi3d_ChBuilder", "DNaming", "ExtremaPC_Result", "Geom2dHatch_Hatcher", "Handle_BOPDS_CommonBlock", "Handle_BRepOffset_SimpleOffset", "Handle_BRep_CurveRepresentation", "Handle_GccInt_Bisec", "StepData_FieldList",
        "Handle_BRepTools_CopyModification", "Handle_BRepTools_GTrsfModification", "Handle_BRepTools_NurbsConvertModification", "Handle_BRepTools_TrsfModification", "Handle_BRepTopAdaptor_HVertex",
        "Handle_D3DHost_GraphicDriver", "Handle_Geom2d_BSplineCurve", "Handle_Geom2d_BezierCurve", "Handle_Geom2d_BoundedCurve", "Handle_Geom2d_OffsetCurve",
        "Handle_GeomAdaptor_SurfaceOfRevolution", "Handle_Geom_BSplineCurve", "Handle_Geom_BSplineSurface", "Handle_Geom_BezierCurve", "Handle_Geom_BezierSurface", "Handle_Geom_BoundedSurface",
        "Handle_Geom_ElementarySurface", "Handle_Geom_OffsetCurve", "Handle_Geom_OffsetSurface", "Handle_Geom_RectangularTrimmedSurface", "Handle_Geom_Surface", "Handle_Geom_SurfaceOfLinearExtrusion",
        "Handle_Geom_SurfaceOfRevolution", "Handle_HelixGeom_HelixCurve", "Handle_IntTools_Context", "Handle_MeshVS_DeformedDataSource", "Handle_OpenGl_GraphicDriver", "Handle_OpenGl_TextureSet",
        "Handle_ShapeAnalysis_FreeBoundData", "Handle_ShapeCustom_TrsfModification", "Handle_ShapeExtend_WireData", "Handle_ShapeUpgrade_ConvertSurfaceToBezierBasis",
        "Handle_StepAP214_ExternallyDefinedClass", "Handle_StepAP214_ExternallyDefinedGeneralProperty", "Handle_StepAP214_RepItemGroup", "Handle_StepDimTol_CommonDatum", "Handle_Storage_Schema", "Handle_TDataXtd_Triangulation",
        "Handle_VrmlData_IndexedFaceSet", "Handle_VrmlData_IndexedLineSet", "Handle_Vrml_Material", "Handle_Vrml_SFImage", "Handle_WNT_Window", "Handle_XSDRAWSTL_DataSource3D",
        "HatchGen_PointOnHatching", "HelixBRep_BuilderHelix", "HelixGeom_Tools", "IntAna_IntQuadQuad", "IntPatch_PrmPrmIntersection", "IntPatch_PrmPrmIntersection_T3Bits", "LDOM_Node", "MathRoot_MultipleResult", "Message_ProgressSentry", "OCCTModelingFunctions",
        "OSD_DirectoryIterator", "OSD_File", "OSD_FileIterator", "Poly", "Poly_CoherentNode", "QADNaming", "STEPSelections_AssemblyExplorer", "ShapeAnalysis_FreeBoundsProperties", "ShapeAnalysis_Geom",
        "ShapeAnalysis_Shell", "ShapeAnalysis_WireOrder", "ShapeFix_WireVertex", "Standard", "Standard_GUID", "TDataStd_ChildNodeIterator", "TFunction_Iterator", "TopLoc_SListOfItemLocation", "TopTools_ShapeSet",
        "UTL", "XmlMDF", "XmlObjMgt", "gp_Torus", "gp_Trsf", "math_FunctionAllRoots", "math_FunctionRoots", "math_FunctionSet", "math_FunctionSetWithDerivatives", "math_MultipleVarFunctionWithGradient",
        "math_Powell",
    };

    private static readonly HashSet<string> RestMemory = ["OSD_File", "Standard", "Handle_VrmlData_IndexedFaceSet", "Handle_VrmlData_IndexedLineSet", "Handle_WNT_Window"];

    private static readonly HashSet<string> RestFirst = // Their index starts from 1.
    [
        "Handle_ShapeAnalysis_FreeBoundData.Notch", "Handle_ShapeAnalysis_FreeBoundData.NotchWidth", "Handle_ShapeExtend_WireData.NonmanifoldEdge", "HatchGen_PointOnHatching.Point", "HatchGen_PointOnHatching.RemPoint",
        "IntAna_IntQuadQuad.Point", "StepData_FieldList.CField", "StepData_FieldList.Field", "ShapeAnalysis_FreeBoundsProperties.ClosedFreeBound", "ShapeAnalysis_Shell.Loaded", "ShapeAnalysis_WireOrder.XY", "ShapeAnalysis_WireOrder.XYZ", "TopTools_ShapeSet.Shape",
    ];

#if OCCT_WINDOWS
    private static int restNames;
#endif

    private static TopoDS_Edge FaceEdge(List<IDisposable> made) => Shared("face edge", () => EdgeOf(BoxFace(0, made), made), made);

    private static Handle_Geom_BSplineSurface SplinePatch(List<IDisposable> made) => Shared("spline patch", () => GeomConvert.SurfaceToBSplineSurface(
        Keep(Keep(Handle_Geom_RectangularTrimmedSurface.Create(Keep(Keep(Handle_Geom_Plane.Create(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made)), made).AsGeom_Surface(), made), 0, 10, 0, 10), made).AsGeom_Surface(), made)), made);

    private static TopoDS_Vertex FaceVertex(List<IDisposable> made) => Shared("face vertex", () => (TopoDS_Vertex)Part(FaceEdge(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), made);

    private static Handle_BRepAdaptor_Curve2d FaceCurve(List<IDisposable> made) => Shared("face curve", () => Handle_BRepAdaptor_Curve2d.Create(FaceEdge(made), BoxFace(0, made)), made);

    // A base class's member that throws unless a derived class has its own: the object is one of that class.
    private static IDisposable? Represented(string call, List<IDisposable> made)
    {
        var nowhere = Keep(new TopLoc_Location(), made);
        Handle_Geom_Surface plane = KindSurface("plane", made);
        Handle_Geom2d_Curve line = Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made).AsGeom2d_Curve(), made);
        return call switch
        {
            "PCurve" or "PCurve2" => Keep(Handle_BRep_CurveOnClosedSurface.Create(line, line, plane, nowhere, GeomAbs_Shape.GeomAbs_C0), made).AsBRep_CurveRepresentation(),
            "Polygon" or "Polygon2" => Keep(Handle_BRep_PolygonOnClosedSurface.Create(Keep(Handle_Poly_Polygon2D.Create(2), made), Keep(Handle_Poly_Polygon2D.Create(2), made), plane, nowhere), made).AsBRep_CurveRepresentation(),
            "Polygon3D" => Keep(Handle_BRep_Polygon3D.Create(Keep(Handle_Poly_Polygon3D.Create(2, false), made), nowhere), made).AsBRep_CurveRepresentation(),
            "PolygonOnTriangulation" or "PolygonOnTriangulation2" or "Triangulation" => Keep(Handle_BRep_PolygonOnClosedTriangulation.Create(
                Keep(Handle_Poly_PolygonOnTriangulation.Create(2, false), made), Keep(Handle_Poly_PolygonOnTriangulation.Create(2, false), made), SquareMesh(made), nowhere), made).AsBRep_CurveRepresentation(),
            _ => null,
        };
    }

    private static TopoDS_Face SplineFace(List<IDisposable> made) => Shared("spline face", () => TopoDSFunctions.Face(Part(Keep(Keep(new BRepBuilderAPI_NurbsConvert(FormShape(false, made)), made).Shape(), made),
        TopAbs_ShapeEnum.TopAbs_FACE, 0, made)), made);

    private static object? Evaluated(Type t, List<IDisposable> made) // What evaluates instead of the curve or surface: another one.
    {
        if (t == typeof(Handle_GeomEval_RepCurveDesc_Base))
        {
            var curve = Keep(Handle_GeomEval_RepCurveDesc_Full.Create(), made);
            curve.SetField_Representation(Keep(Keep(Handle_Geom_Line.Create(P(0, 0, 0, made), Up(made)), made).AsGeom_Curve(), made));
            return curve.AsGeomEval_RepCurveDesc_Base();
        }
        if (t == typeof(Handle_GeomEval_RepSurfaceDesc_Base))
        {
            var surface = Keep(Handle_GeomEval_RepSurfaceDesc_Full.Create(), made);
            surface.SetField_Representation(KindSurface("plane", made));
            return surface.AsGeomEval_RepSurfaceDesc_Base();
        }
        if (t != typeof(Handle_Geom2dEval_RepCurveDesc_Base)) return null;
        var flat = Keep(Handle_Geom2dEval_RepCurveDesc_Full.Create(), made);
        flat.SetField_Representation(Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made).AsGeom2d_Curve(), made));
        return flat.AsGeom2dEval_RepCurveDesc_Base();
    }

    private static nint IndexRow(List<IDisposable> made) // One polygon: the count, then the indices.
    {
        nint row = Keep(new CallerMemory(0, 0, 0), made).Address, rows = Keep(new CallerMemory(0), made).Address;
        Marshal.Copy(new[] { 3, 0, 1, 2 }, 0, row, 4);
        Marshal.WriteIntPtr(rows, row);
        return rows;
    }

    private static string EntryOf(TDF_Label label, List<IDisposable> made)
    {
        TCollection_AsciiString entry = Ascii("", made);
        TDF_Tool.Entry(label, entry);
        return entry.ToCString()!;
    }

    private static string RestFile(List<IDisposable> made) // A directory of this child, with one file and one directory.
    {
        string directory = Path.Combine(Path.GetTempPath(), $"sweep-rest-{Environment.ProcessId}"), file = Path.Combine(directory, "data.txt");
        Directory.CreateDirectory(Path.Combine(directory, "inner"));
        if (!File.Exists(file)) File.WriteAllText(file, "sixteen letters.");
        return file;
    }

    private static OSD_Path RestPath(string path, List<IDisposable> made) => Keep(new OSD_Path(Ascii(path.Replace('\\', '/'), made)), made);

    private static IDisposable? RestReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name, call)
        {
            case ("ChFi3d_ChBuilder", "Dists" or "GetDistAngle"):
                var chamfer = new ChFi3d_ChBuilder(FormShape(false, made));
                TopoDS_Edge side = Shared("chamfer edge", () => EdgeOf(FormShape(false, made), made), made);
                var around = (TopoDS_Face)Part(FormShape(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made);
                if (call == "Dists") chamfer.Add(1, 2, side, around); else chamfer.AddDA(1, 0.5, side, around);
                return chamfer;
            case ("Handle_TDataXtd_Triangulation", not "Create"): return Handle_TDataXtd_Triangulation.Set(NewLabel(made), SquareMesh(made));
            case ("IntPatch_PrmPrmIntersection_T3Bits", "And"): return new IntPatch_PrmPrmIntersection_T3Bits(1 << 10);
            case ("ExtremaPC_Result", "OperatorIndex"): return Keep(new ExtremaPC_Curve(Keep(Keep(Handle_Geom_Line.Create(P(0, 0, 0, made), Up(made)), made).AsGeom_Curve(), made)), made).Perform(P(1, 2, 3, made), 1e-6);
            case ("Geom2dHatch_Hatcher", "ElementCurve" or "HatchingCurve"):
                var hatcher = new Geom2dHatch_Hatcher(Keep(new Geom2dHatch_Intersector(1e-6, 1e-6), made), 1e-6, 1e-6);
                var line = Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made).AsGeom2d_Curve(), made)), made);
                hatcher.AddElement(line, TopAbs_Orientation.TopAbs_FORWARD);
                hatcher.AddHatching(line);
                return hatcher;
            case ("Handle_BOPDS_CommonBlock", "Edge" or "PaveBlock1"):
                var block = Handle_BOPDS_CommonBlock.Create();
                block.AddPaveBlock(Keep(Handle_BOPDS_PaveBlock.Create(), made));
                return block;
            case ("Handle_BRepTopAdaptor_HVertex", "IsSame" or "Parameter" or "Resolution"): return Handle_BRepTopAdaptor_HVertex.Create(FaceVertex(made), FaceCurve(made));
            case ("Handle_Geom_Surface", "VPeriod"): return Keep(KindSurface("torus", made), made).Share();
            case ("Handle_Geom_ElementarySurface", "VPeriod"): return Keep(Handle_Geom_ToroidalSurface.Create(Keep(new gp_Ax3(), made), 5, 1), made).AsGeom_ElementarySurface();
            case ("Handle_Geom_OffsetSurface", "VPeriod"): return Handle_Geom_OffsetSurface.Create(KindSurface("torus", made), 0.1);
            case ("Handle_Geom_RectangularTrimmedSurface", "VPeriod"): return Handle_Geom_RectangularTrimmedSurface.Create(KindSurface("torus", made), 0, 1, true);
            case ("Handle_Geom_BoundedSurface", "VPeriod"): return Keep(Handle_Geom_RectangularTrimmedSurface.Create(KindSurface("torus", made), 0, 1, true), made).AsGeom_BoundedSurface();
            case ("Handle_Geom2d_BoundedCurve", "Period"):
                var ring = Keep(Keep(Handle_Geom2d_Circle.Create(Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 2), made)), made).AsGeom2d_Curve(), made);
                return Keep(Geom2dConvert.CurveToBSplineCurve(ring, Convert_ParameterisationType.Convert_QuasiAngular), made).AsGeom2d_BoundedCurve();
            case ("Handle_BRep_CurveRepresentation", _): return Represented(call, made);
            case ("Handle_GccInt_Bisec", "Circle"): return Keep(Handle_GccInt_BCirc.Create(Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 2), made)), made).AsGccInt_Bisec();
            case ("Handle_GccInt_Bisec", "Ellipse"): return Keep(Handle_GccInt_BElips.Create(Keep(new gp_Elips2d(Keep(new gp_Ax2d(), made), 2, 1), made)), made).AsGccInt_Bisec();
            case ("Handle_GccInt_Bisec", "Hyperbola"): return Keep(Handle_GccInt_BHyper.Create(Keep(new gp_Hypr2d(Keep(new gp_Ax2d(), made), 2, 1), made)), made).AsGccInt_Bisec();
            case ("StepData_FieldList", "Field" or "CField"): return new StepData_FieldListN(2);
            case ("Handle_OpenGl_GraphicDriver" or "Handle_D3DHost_GraphicDriver", "RemoveZLayer" or "SetZLayerSettings"):
                IDisposable driver = name == "Handle_D3DHost_GraphicDriver" // Only the desktop package has it.
                    ? (IDisposable)Type.GetType("OCCT.Handle_D3DHost_GraphicDriver, OCCT.Wrapper.D3DHost")!.GetMethod("Create", Type.EmptyTypes)!.Invoke(null, null)! : S<IDisposable>(name, made);
                Shared("layer of " + name, () =>
                {
                    var settings = new Graphic3d_ZLayerSettings();
                    driver.GetType().GetMethod("InsertLayerBefore")!.Invoke(driver, [1, settings, 0]);
                    return settings;
                }, made);
                return driver;
            case ("Handle_OpenGl_TextureSet", "Value" or "ChangeValue"): return Handle_OpenGl_TextureSet.Create(Textured(true, made));
            case ("Handle_ShapeAnalysis_FreeBoundData", "Notch" or "NotchWidth"):
                var bound = Handle_ShapeAnalysis_FreeBoundData.Create(Ring(0, made));
                bound.AddNotch(Ring(1, made), 0.5);
                return bound;
            case ("Handle_ShapeExtend_WireData", "NonmanifoldEdge"):
                var wire = Handle_ShapeExtend_WireData.Create();
                wire.Add(TopoDSFunctions.Edge(Keep(FaceEdge(made).Oriented(TopAbs_Orientation.TopAbs_INTERNAL), made)));
                return wire;
            case ("Handle_ShapeUpgrade_ConvertSurfaceToBezierBasis", "Perform" or "SetUSplitValues" or "SetVSplitValues"):
                var bezier = Handle_ShapeUpgrade_ConvertSurfaceToBezierBasis.Create();
                bezier.Init(Keep(SplinePatch(made).AsGeom_Surface(), made));
                return bezier;
            case ("Handle_StepAP214_ExternallyDefinedClass", "Init"): // Init fills in the second part, which the constructor leaves null.
                var outside = Handle_StepAP214_ExternallyDefinedClass.Create();
                outside.SetExternallyDefinedItem(Keep(Handle_StepBasic_ExternallyDefinedItem.Create(), made));
                return outside;
            case ("Handle_StepAP214_ExternallyDefinedGeneralProperty", "Init"):
                var property = Handle_StepAP214_ExternallyDefinedGeneralProperty.Create();
                property.SetExternallyDefinedItem(Keep(Handle_StepBasic_ExternallyDefinedItem.Create(), made));
                return property;
            case ("Handle_StepAP214_RepItemGroup", "Init"):
                var group = Handle_StepAP214_RepItemGroup.Create();
                group.SetRepresentationItem(Keep(Handle_StepRepr_RepresentationItem.Create(), made));
                return group;
            case ("Handle_StepDimTol_CommonDatum", "Init"):
                var common = Handle_StepDimTol_CommonDatum.Create();
                common.SetDatum(Keep(Handle_StepDimTol_Datum.Create(), made));
                return common;
            case ("Handle_VrmlData_IndexedFaceSet", "Polygon" or "IndiceNormals"):
                var faces = Handle_VrmlData_IndexedFaceSet.Create();
                faces.SetPolygons(1, IndexRow(made));
                faces.SetNormalInd(1, IndexRow(made));
                return faces;
            case ("Handle_VrmlData_IndexedLineSet", "Polygon"):
                var lines = Handle_VrmlData_IndexedLineSet.Create();
                lines.SetPolygons(1, IndexRow(made));
                return lines;
            case ("Handle_Vrml_SFImage", "SetArray"): return Handle_Vrml_SFImage.Create(2, 2, Vrml_SFImageNumber.Vrml_ONE, Keep(Handle_NCollection_HArray1_int.Create(Integers(made, 1, 2, 3, 4)), made));
            case ("HatchGen_PointOnHatching", "Point" or "RemPoint"):
                var hatched = new HatchGen_PointOnHatching();
                hatched.AddPoint(Keep(new HatchGen_PointOnElement(), made), 1e-6);
                return hatched;
            case ("IntAna_IntQuadQuad", "Point"): // The cylinder and the sphere touch in one point.
                gp_Ax3 frame = Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), beside = Keep(new gp_Ax3(P(3, 0, 0, made), Up(made)), made);
                return new IntAna_IntQuadQuad(Keep(new gp_Cylinder(frame, 1), made), Keep(new IntAna_Quadric(Keep(new gp_Sphere(beside, 2), made)), made), 1e-6);
            case ("LDOM_Node", "getNextSibling"): return new LDOM_Node(XmlElement(made));
            case ("MathRoot_MultipleResult", "OperatorIndex"):
                var roots = new MathRoot_MultipleResult();
                var values = Keep(new NCollection_DynamicArray_double_(), made);
                values.Append(2);
                roots.SetField_Roots(values);
                return roots;
            case ("OSD_DirectoryIterator", "Values" or "Next"):
                var directories = OSD_DirectoryIterator.Create(RestPath(Path.GetDirectoryName(RestFile(made))! + "/", made), Ascii("*", made));
                return directories.More() ? directories : throw new InvalidOperationException("No directory was found.");
            case ("OSD_FileIterator", "Values" or "Next"):
                var files = OSD_FileIterator.Create(RestPath(Path.GetDirectoryName(RestFile(made))! + "/", made), Ascii("*", made));
                return files.More() ? files : throw new InvalidOperationException("No file was found.");
            case ("OSD_File", "Read" or "Write"):
                var file = new OSD_File(RestPath(RestFile(made), made));
                file.Open(OSD_OpenMode.OSD_ReadWrite, Keep(new OSD_Protection(), made));
                return file;
            case ("Poly_CoherentNode", "RemoveTriangle"):
                var node = new Poly_CoherentNode(Keep(new gp_XYZ(0, 0, 0), made));
                node.AddTriangle(Shared("coherent triangle", () => new Poly_CoherentTriangle(0, 1, 2), made), Keep(Handle_NCollection_BaseAllocator.CommonBaseAllocator(), made));
                return node;
            case ("ShapeAnalysis_FreeBoundsProperties", "ClosedFreeBound"):
                var builder = Keep(new BRep_Builder(), made); // It looks at the parts of its shape.
                var open = Keep(new TopoDS_Compound(), made);
                builder.MakeCompound(open);
                builder.Add(open, BoxFace(0, made));
                var bounds = new ShapeAnalysis_FreeBoundsProperties(open, 1e-3);
                bounds.Perform();
                return bounds;
            case ("ShapeAnalysis_Shell", "Loaded"):
                var shell = new ShapeAnalysis_Shell();
                shell.LoadShells(FormShape(false, made));
                return shell;
            case ("ShapeAnalysis_WireOrder", "Gap" or "XY" or "XYZ"):
                var order = new ShapeAnalysis_WireOrder(true, 1e-3, true);
                order.Add(Keep(new gp_XYZ(0, 0, 0), made), Keep(new gp_XYZ(1, 0, 0), made), Keep(new gp_XY(0, 0), made), Keep(new gp_XY(1, 0), made));
                order.Add(Keep(new gp_XYZ(1, 0, 0), made), Keep(new gp_XYZ(1, 1, 0), made), Keep(new gp_XY(1, 0), made), Keep(new gp_XY(1, 1), made));
                order.Perform(false);
                return order;
            case ("ShapeFix_WireVertex", "Wire"):
                var vertices = new ShapeFix_WireVertex();
                vertices.Init(Ring(0, made), 1e-3);
                return vertices;
            case ("TDataStd_ChildNodeIterator", "Next" or "NextBrother"):
                var parent = Keep(Handle_TDataStd_TreeNode.Set(NewLabel(made)), made);
                for (int i = 0; i < 2; i++) parent.Append(Keep(Handle_TDataStd_TreeNode.Set(NewLabel(made)), made));
                return new TDataStd_ChildNodeIterator(parent);
            case ("TopLoc_SListOfItemLocation", "Value"):
                return new TopLoc_SListOfItemLocation(Keep(new TopLoc_ItemLocation(Keep(Handle_TopLoc_Datum3D.Create(Keep(new gp_Trsf(), made)), made), 1), made), Keep(new TopLoc_SListOfItemLocation(), made));
            case ("TopTools_ShapeSet", "Shape"):
                var shapes = new TopTools_ShapeSet();
                shapes.Add(FormShape(false, made));
                return shapes;
            case ("math_FunctionAllRoots", "GetPoint" or "GetPointState"): return new math_FunctionAllRoots(Parabola(made), Keep(new math_FunctionSample(0, 5, 20), made), 1e-6, 1e-6, 1e-6);
            case ("math_FunctionRoots", "StateNumber" or "Value"): return new math_FunctionRoots(Parabola(made), 0, 5, 10);
            case ("math_FunctionSet" or "math_FunctionSetWithDerivatives", "Value"): return Equations(made);
            case ("math_MultipleVarFunctionWithGradient", "Gradient" or "Value" or "Values"): return Slope(made);
            case ("math_Powell", "Location" or "NbIterations"):
                var powell = new math_Powell(Slope(made), 1e-6);
                var directions = Keep(new math_Matrix(1, 2, 1, 2, 0.0), made);
                for (int i = 1; i <= 2; i++) directions.SetValueMutable(i, i, 1);
                powell.Perform(Slope(made), Vector(made, 0, 0), directions);
                return powell;
        }
        return null;
    }

    private static object? RestArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        if (t == typeof(int) && RestFirst.Contains(owner + "." + call)) return 1;
        if (call == "SetEvalRepresentation") return Evaluated(t, made);
        switch (owner)
        {
            case "IntPatch_PrmPrmIntersection" when t == typeof(IntPatch_PrmPrmIntersection_T3Bits): return new IntPatch_PrmPrmIntersection_T3Bits(1 << 24);
            case "IntPatch_PrmPrmIntersection_T3Bits" when t == typeof(IntPatch_PrmPrmIntersection_T3Bits): return new IntPatch_PrmPrmIntersection_T3Bits(1 << 10);
            case "Handle_GeomAdaptor_SurfaceOfRevolution" when call == "UTrim": return name switch { "First" => 0.0, "Last" => 2 * Math.PI, _ => 1e-7 };
            case "Handle_Storage_Schema" when t == typeof(Handle_Standard_Persistent): return Keep(Handle_PCDM_Document.Create(), made).AsStandard_Persistent();
            case "math_Powell" when t == typeof(math_VectorBase_double_): return Vector(made, 0, 0);
            case "DNaming" or "QADNaming" when call is "CurrentShape" or "GetShape":
                return t == typeof(string) ? EntryOf(NamedLabel(made), made) : t == typeof(Handle_TDF_Data) ? NamedLabel(made).Data() : null;
            case "ExtremaPC_Result" or "MathRoot_MultipleResult" when call == "OperatorIndex": return 0;
            case "Handle_BRepOffset_SimpleOffset" or "Handle_BRepTools_CopyModification" or "Handle_BRepTools_GTrsfModification" or "Handle_BRepTools_NurbsConvertModification"
                or "Handle_BRepTools_TrsfModification" or "Handle_ShapeCustom_TrsfModification" when call == "NewParameter":
                return t == typeof(TopoDS_Edge) ? FaceEdge(made) : t == typeof(TopoDS_Vertex) ? FaceVertex(made) : null;
            case "Handle_BRepTools_GTrsfModification" when t == typeof(TopoDS_Face) && call == "NewSurface": return SplineFace(made);
            case "Handle_BRepTools_GTrsfModification" when t == typeof(TopoDS_Edge) && call == "NewCurve": return EdgeOf(SplineFace(made), made);
            case "Handle_BRepTopAdaptor_HVertex":
                return t == typeof(Handle_Adaptor2d_Curve2d) ? FaceCurve(made).AsAdaptor2d_Curve2d()
                    : t == typeof(Handle_Adaptor3d_HVertex) ? Keep(Handle_BRepTopAdaptor_HVertex.Create(FaceVertex(made), FaceCurve(made)), made).AsAdaptor3d_HVertex() : null;
            case "Handle_OpenGl_GraphicDriver" or "Handle_D3DHost_GraphicDriver" when t == typeof(int) && call.Contains("ZLayer", StringComparison.Ordinal): return call == "ZLayerSettings" ? 0 : 1;
            case "Handle_HelixGeom_HelixCurve" when call == "Load" || owner == "HelixGeom_Tools":
            case "HelixGeom_Tools" when call == "ApprHelix":
                return name switch { "aT1" => 0.0, "aT2" => 6.0, "aPitch" => 2.0, "aRStart" => 5.0, "aTaperAngle" => 0.0, "aTol" => 1e-3, _ => null };
            case "HelixBRep_BuilderHelix" when call == "SetParameters":
                if (t == typeof(NCollection_Array1_bool))
                {
                    var pitches = new NCollection_Array1_bool(1, 1);
                    pitches.SetValue(1, true);
                    return pitches;
                }
                return name switch
                {
                    "theDiams" => Reals(made, 10, 10), "theHeights" => Reals(made, 10), "thePitches" => Reals(made, 2), "theNbTurns" => Reals(made, 3),
                    "theDiam" or "theDiam1" or "theDiam2" => 10.0, _ => null,
                };
            case "Handle_IntTools_Context" when call == "SurfaceAdaptor": return t == typeof(TopoDS_Face) ? BoxFace(0, made) : null;
            case "Handle_MeshVS_DeformedDataSource" or "Handle_XSDRAWSTL_DataSource3D" when call is "GetNormal" or "GetNormalsByElement" or "GetNodesByElement":
                return t == typeof(int) ? name is "Max" or "MaxNodes" or "theMax" ? 4 : 1 : t == typeof(NCollection_Array1_int) ? new NCollection_Array1_int(1, 8)
                    : t == typeof(Handle_NCollection_HArray1_double) ? Handle_NCollection_HArray1_double.Create(1, 24) : null;
            case "Handle_OpenGl_TextureSet" when t == typeof(int) && call is "Value" or "ChangeValue": return 0;
            case "Handle_ShapeAnalysis_FreeBoundData" when call == "NotchWidth" && t == typeof(TopoDS_Wire): return Ring(1, made);
            case "Handle_VrmlData_IndexedFaceSet" or "Handle_VrmlData_IndexedLineSet" when call is "Polygon" or "IndiceNormals" && t == typeof(int): return 0;
            case "Handle_Vrml_Material" when t == typeof(Handle_NCollection_HArray1_double): return HeldReals(made, 0.5);
            case "Handle_Vrml_SFImage":
                return t == typeof(int) ? 2 : t == typeof(Handle_NCollection_HArray1_int) ? Handle_NCollection_HArray1_int.Create(Integers(made, 1, 2, 3, 4)) : null;
#if OCCT_WINDOWS
            case "Handle_WNT_Window" when call == "Create" && t != typeof(nint):
                return name switch { "theTitle" => "occt-sweep", "theClass" => Handle_WNT_WClass.Create(Ascii($"occt-sweep-{Environment.ProcessId}-{++restNames}", made),
                    NativeLibrary.GetExport(NativeLibrary.Load("user32.dll"), "DefWindowProcW"), 0u), "theStyle" => 0xCF0000ul, "thePxLeft" or "thePxTop" => 10, "thePxWidth" or "thePxHeight" => 200, _ => null };
            case "Handle_WNT_Window" when call == "Create" && t == typeof(nint): return name == "theHandle" ? S<Handle_WNT_Window>("Handle_WNT_Window", made).HWindow() : (nint)0;
#endif
            case "Message_ProgressSentry": return name switch { "theMin" or "theNewScopeSpan" => 0.0, "theMax" => 10.0, "theStep" => 1.0, _ => null };
            case "OCCTModelingFunctions":
                if (call == "FUN_tool_projPonC2D") return name switch { "BAC2D" => FaceCurve(made), "pmin" => 0.0, "pmax" => 5.0, "tole" => 1e-3, _ => null };
                if (call == "FUN_ds_Parameter") return name == "E" ? FaceEdge(made) : name == "V" ? FaceVertex(made) : null;
                if (call.StartsWith("FDSSDM_", StringComparison.Ordinal) && call != "FDSSDM_prepare" && name == "S")
                {
                    OCCTModelingFunctions.FDSSDM_prepare(Shared("empty structure", () => Handle_TopOpeBRepDS_HDataStructure.Create(), made));
                    return BoxFace(0, made);
                }
                if (call == "FBOX_Box" && t == typeof(TopoDS_Shape))
                {
                    OCCTModelingFunctions.FBOX_Prepare();
                    Keep(OCCTModelingFunctions.FBOX_GetHBoxTool(), made).AddBox(BoxFace(0, made));
                    return BoxFace(0, made);
                }
                if (call == "FUN_tool_getindex" && t.Name.StartsWith("Extrema_GGExtPC_", StringComparison.Ordinal))
                {
                    bool flat = t.Name.Contains("Adaptor2d", StringComparison.Ordinal);
                    object curve = flat ? Keep(FaceCurve(made).AsAdaptor2d_Curve2d(), made) : Keep(Keep(Handle_BRepAdaptor_Curve.Create(FaceEdge(made)), made).AsAdaptor3d_Curve(), made);
                    object point = flat ? Keep(new gp_Pnt2d(1, 1), made) : P(1, 1, 1, made);
                    object search = Activator.CreateInstance(t)!;
                    t.GetMethods().First(m => m.Name == "Initialize" && m.GetParameters().Length == 3).Invoke(search, [curve, 0.0, 10.0]);
                    t.GetMethod("Perform")!.Invoke(search, [point]);
                    return search;
                }
                return null;
            case "OSD_File" when call is "Read" or "Write": return t == typeof(nint) ? Keep(new CallerMemory(1, 2), made).Address : t == typeof(int) ? 8 : null;
            case "Poly" when call == "ComputeNormals": return t == typeof(Handle_Poly_Triangulation) ? SquareMesh(made) : null;
            case "Poly_CoherentNode" when call == "RemoveTriangle":
                return t == typeof(Poly_CoherentTriangle) ? Shared("coherent triangle", () => new Poly_CoherentTriangle(0, 1, 2), made)
                    : t == typeof(Handle_NCollection_BaseAllocator) ? Handle_NCollection_BaseAllocator.CommonBaseAllocator() : null;
            case "STEPSelections_AssemblyExplorer" when t == typeof(Handle_STEPSelections_AssemblyComponent): return Keep(new STEPSelections_AssemblyExplorer(TheGraph(false, made)), made).Root();
            case "ShapeAnalysis_Geom" when call == "PositionTrsf":
                if (t == typeof(double)) return name == "unit" ? 1.0 : 1e-3;
                if (t != typeof(Handle_NCollection_HArray2_double)) return null;
                Handle_NCollection_HArray2_double place = HeldGrid(3, 4, 0, made);
                for (int i = 1; i <= 3; i++) place.SetValue(i, i, 1);
                return place;
            case "Standard" when call == "StackTrace": return t == typeof(byte[]) ? new byte[8192] : t == typeof(nint) ? (nint)0 : t == typeof(int) ? name == "theBufferSize" ? 8192 : name == "theNbTraces" ? 12 : 0 : null;
            case "Standard" when call == "FreeAligned" && t == typeof(nint): return Standard.AllocateAligned(64, 16);
            case "Standard_GUID" when t == typeof(string): return "2a96b611-ec8b-11d0-bee7-080009dc3333";
            case "TFunction_Iterator" when call is "GetStatus" or "SetStatus" && t == typeof(TDF_Label):
                Keep(Handle_TFunction_GraphNode.Set(FunctionLabel(made)), made);
                return FunctionLabel(made);
            case "UTL":
                if (t == typeof(Handle_Resource_Manager))
                {
                    var resources = Handle_Resource_Manager.Create();
                    resources.SetResource("sweep", "value");
                    return resources;
                }
                return t != typeof(TCollection_ExtendedString) ? null : new TCollection_ExtendedString(call switch
                {
                    "Extension" => "C:/models/part.brep", "GUID" => "2a96b611-ec8b-11d0-bee7-080009dc3333", "IntegerValue" => "12", "IsReadOnly" => RestFile(made).Replace('\\', '/'), _ => "sweep",
                });
            case "XmlMDF" when t == typeof(Handle_TDF_Data): return Keep(AssemblyDocument(made).Main(), made).Data();
            case "XmlMDF" or "XmlObjMgt" when t == typeof(LDOM_Element): return XmlElement(made);
            case "gp_Torus" when call == "Coefficients": return new NCollection_Array1_double(1, 35);
            case "gp_Trsf" when call == "SetValues": return name[1] == name[2] ? 1.0 : 0.0;
            case "math_FunctionSet" or "math_FunctionSetWithDerivatives" or "math_MultipleVarFunctionWithGradient" when t == typeof(math_VectorBase_double_): return Vector(made, 1, 2);
        }
        return null;
    }
}
