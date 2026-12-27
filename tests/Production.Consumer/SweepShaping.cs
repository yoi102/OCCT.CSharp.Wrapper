using System.Reflection;
using OCCT;

// Step 13, seventh batch: modelling algorithms that have done their work on shapes of known size, and arguments that are parts of exactly
// those shapes: a hole filler's common blocks, a filleted box whose fillet is removed, features on the top face of a box, pipes along a
// quarter circle, offsets, projections, the bisecting locus of a face, and the checks and copies that look a sub-shape up.
internal static partial class SweepCases
{
    private static readonly HashSet<string> ShapingTypes = new(StringComparer.Ordinal)
    {
        "BOPAlgo_RemoveFeatures", "BRepAlgoAPI_Defeaturing", "BOPAlgo_Tools", "BOPAlgo_WireSplitter", "BOPDS_Curve", "BOPDS_DS", "BOPDS_Iterator", "BOPDS_SubIterator", "BOPTools_AlgoTools",
        "BOPTools_AlgoTools2D", "BOPTools_BoxSelector_2_", "BOPTools_BoxSelector_3_", "BOPTools_PairSelector_3_", "BVH_Traverse_double_2_BVH_BoxSet_double_2__bool_",
        "BVH_Traverse_double_3_BVH_BoxSet_double_3__bool_", "BVH_PairTraverse_double_3_BVH_BoxSet_double_3__", "BRepAlgoAPI_BooleanOperation", "BRepAlgo_FaceRestrictor", "BRepAlgo_Image", "BRepAlgo_Loop",
        "BRepAlgo_NormalProjection", "BRepOffsetAPI_NormalProjection", "BRepBuilderAPI_GTransform", "BRepBuilderAPI_ModifyShape", "BRepBuilderAPI_NurbsConvert", "BRepBuilderAPI_MakeEdge2d",
        "BRepLib_MakeEdge2d", "BRepLib_MakeEdge", "BRepBuilderAPI_VertexInspector", "BRepExtrema_VertexInspector", "BRepCheck_Analyzer", "BRepExtrema_DistShapeShape", "BRepExtrema_ProximityDistTool",
        "BVH_Traverse_double_3_BRepExtrema_TriangleSet_", "BRepExtrema_SelfIntersection", "BRepFeat_Builder", "BRepFeat_Gluer", "BRepFeat_MakeDPrism", "BRepFeat_MakePrism", "BRepFeat_MakeRevol", "BRepFeat_MakePipe",
        "BRepFeat_MakeLinearForm", "BRepFeat_MakeRevolutionForm", "BRepFill", "BRepFill_AdvancedEvolved", "BRepFill_Draft", "BRepOffsetAPI_MakeDraft", "BRepFill_Filling", "BRepOffsetAPI_MakeFilling",
        "BRepFill_OffsetAncestors", "BRepFill_Pipe", "BRepOffsetAPI_MakePipeShell", "Handle_BRepFill_PipeShell", "Handle_BRepFill_SectionLaw", "Handle_BRepFill_ShapeLaw", "BRepFill_Sweep",
        "BRepFill_TrimSurfaceTool", "BRepFilletAPI_LocalOperation", "BRepFilletAPI_MakeFillet2d", "ChFi2d_Builder", "ChFi3d", "BRepGProp_Gauss", "BRepGProp_Sinert", "BRepLib_ToolTriangulatedShape",
        "BRepMAT2d_LinkTopoBilo", "BRepOffsetAPI_MiddlePath", "BRepOffset_MakeSimpleOffset", "BRepPrimAPI_MakeRevol", "BRepSweep_Revol", "BRepSweep_Translation", "BRepTools", "BRepTools_Modifier",
        "BRepTools_Quilt", "BRepTools_Substitution", "BRepTools_ShapeSet", "BRepTopAdaptor_Tool", "LocOpe_SplitShape",
    };

    // ---- Shapes

    private static TopoDS_Shape FilletedBox(List<IDisposable> made) => Shared("filleted box", () => BoxFillet(made).Shape(), made); // One edge rounded with radius 2.

    private static BRepFilletAPI_MakeFillet BoxFillet(List<IDisposable> made) => Shared("box fillet", () =>
    {
        var fillet = new BRepFilletAPI_MakeFillet(FormShape(false, made));
        fillet.Add(2, EdgeOf(FormShape(false, made), made));
        fillet.Build();
        return fillet;
    }, made);

    private static NCollection_List_TopoDS_Shape RoundedFaces(List<IDisposable> made) => Shared("rounded faces", () => BoxFillet(made).Generated(EdgeOf(FormShape(false, made), made)), made);

    private static TopoDS_Shape RoundedFace(List<IDisposable> made) => Shared("rounded face", () => { FilletedBox(made); return RoundedFaces(made).First(); }, made);

    private static TopoDS_Face SketchFace(List<IDisposable> made) => Shared("sketch face", () => Keep(new BRepBuilderAPI_MakeFace(SplitWire(true, made)), made).Face(), made); // 4 x 4 in the box's top face.

    private static TopoDS_Wire SlotWire(List<IDisposable> made) => Shared("slot wire", () => // In the plane y = 10, across the box's top.
        Keep(new BRepBuilderAPI_MakePolygon(P(2, 10, 30, made), P(5, 10, 33, made), P(8, 10, 30, made)), made).Wire(), made);

    private static TopoDS_Shape StopBox(List<IDisposable> made) => Shared("stop box", () => Keep(new BRepPrimAPI_MakeBox(P(-50, -50, 20, made), 200, 200, 10), made).Solid(), made);

    private static BRepFill_Pipe RingPipe(List<IDisposable> made) => Shared("ring pipe", () => new BRepFill_Pipe(Shared("ring spine", () => BentSpine(made), made), Ring(0, made)), made);

    private static TopoDS_Wire RingSpine(List<IDisposable> made) { RingPipe(made); return Shared("ring spine", () => BentSpine(made), made); }

    private static TopoDS_Shape FlatRound(List<IDisposable> made) => Shared("flat round", () => FormBase(made), made);

    private static gp_Circ2d UnitRing(List<IDisposable> made) => Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 5), made);

    private static BRepMAT2d_Explorer FaceExplorer(List<IDisposable> made) => Shared("face explorer", () => new BRepMAT2d_Explorer(FormBase(made)), made);

    private static BRepMAT2d_BisectingLocus FaceLocus(List<IDisposable> made) => Shared("face locus", () =>
    {
        var locus = new BRepMAT2d_BisectingLocus();
        locus.Compute(FaceExplorer(made), 1, MAT_Side.MAT_Left);
        return locus;
    }, made);

    // Two boxes that share a part of an edge and of a face, and intersected.
    private static BOPAlgo_PaveFiller TouchingFiller(List<IDisposable> made) => Shared("touching filler", () =>
    {
        TopoDS_Shape small = Shared("touching box", () => Keep(new BRepPrimAPI_MakeBox(P(0, 0, 30, made), 5, 10, 5), made).Solid(), made);
        var filler = new BOPAlgo_PaveFiller();
        filler.SetArguments(ShapeList(made, FormShape(false, made), small));
        filler.Perform();
        return filler;
    }, made);

    private static BOPDS_DS TouchingData(List<IDisposable> made) => Shared("touching data", () => TouchingFiller(made).DS(), made);

    private static int DataShape(TopAbs_ShapeEnum kind, Func<int, bool> also, List<IDisposable> made)
    {
        BOPDS_DS data = TouchingData(made);
        for (int i = 0; i < data.NbSourceShapes(); i++)
            if (Keep(data.Shape(i), made).ShapeType() == kind && also(i)) return i;
        throw new InvalidOperationException("The boxes have no such shape.");
    }

    private static Handle_BOPDS_CommonBlock SharedBlock(List<IDisposable> made)
    {
        BOPDS_DS data = TouchingData(made);
        for (int i = 0; i < data.NbSourceShapes(); i++)
        {
            if (!data.HasPaveBlocks(i)) continue;
            NCollection_List_opencascade__handle_BOPDS_PaveBlock blocks = Keep(data.PaveBlocks(i), made);
            for (int j = 1; j <= blocks.Size(); j++)
            {
                Handle_BOPDS_PaveBlock block = Keep(blocks.Value(j), made);
                if (data.IsCommonBlock(block)) return data.CommonBlock(block);
            }
        }
        throw new InvalidOperationException("The boxes have no common block.");
    }

    private static NCollection_List_int DataFaces(List<IDisposable> made)
    {
        var faces = Keep(new NCollection_List_int(), made);
        BOPDS_DS data = TouchingData(made);
        for (int i = 0; i < data.NbSourceShapes(); i++)
            if (Keep(data.Shape(i), made).ShapeType() == TopAbs_ShapeEnum.TopAbs_FACE) faces.Append(i);
        return faces;
    }

    private static Handle_BVH_BoxSet_double_2_ FlatBoxes(List<IDisposable> made) => Shared("flat boxes", () =>
    {
        Handle_BVH_BoxSet_double_2_ boxes = Handle_BVH_BoxSet_double_2_.Create();
        for (int i = 0; i < 2; i++) boxes.Add(i, Keep(new BVH_Box_double_2_(Keep(new NCollection_Vec2_double_(i, i), made), Keep(new NCollection_Vec2_double_(i + 1, i + 1), made)), made));
        boxes.Build();
        return boxes;
    }, made);

    private static Handle_BVH_BoxSet_double_3_ SolidBoxes(List<IDisposable> made) => Shared("solid boxes", () =>
    {
        Handle_BVH_BoxSet_double_3_ boxes = Handle_BVH_BoxSet_double_3_.Create();
        for (int i = 0; i < 2; i++)
            boxes.Add(i, Keep(new BVH_Box_double_3_(Keep(new NCollection_Vec3_double_(i, i, i), made), Keep(new NCollection_Vec3_double_(i + 1, i + 1, i + 1), made)), made));
        Keep(boxes.BVH(), made);
        return boxes;
    }, made);

    private static Handle_BRepExtrema_TriangleSet TriangleFaces(List<IDisposable> made) => Shared("triangle faces", () =>
    {
        var faces = Keep(new NCollection_DynamicArray_TopoDS_Shape_(), made);
        for (int i = 0; i < 6; i++) faces.Append(Part(MeshedBox(made), TopAbs_ShapeEnum.TopAbs_FACE, i, made));
        return Handle_BRepExtrema_TriangleSet.Create(faces);
    }, made);

    private static IDisposable? ShapingReceiver(string name, string call, List<IDisposable> made)
    {
        TopoDS_Solid box = FormShape(false, made);
        switch (name)
        {
            case "BOPAlgo_RemoveFeatures":
                var removing = new BOPAlgo_RemoveFeatures();
                removing.SetShape(FilletedBox(made));
                removing.AddFaceToRemove(RoundedFace(made));
                return removing;
            case "BRepAlgoAPI_Defeaturing":
                var defeaturing = new BRepAlgoAPI_Defeaturing();
                defeaturing.SetShape(FilletedBox(made));
                defeaturing.AddFaceToRemove(RoundedFace(made));
                return defeaturing;
            case "BOPAlgo_WireSplitter":
                var edges = Keep(new BOPAlgo_WireEdgeSet(), made);
                edges.SetFace(FormBase(made));
                for (int i = 0; i < 4; i++) edges.AddStartElement(EdgeOf(FormBase(made), made, i));
                var splitter = new BOPAlgo_WireSplitter();
                splitter.SetWES(edges);
                return splitter;
            case "BOPDS_Curve":
                var curve = new BOPDS_Curve();
                curve.InitPaveBlock1();
                return curve;
            case "BOPDS_DS": return TouchingData(made);
            case "BOPDS_Iterator":
                var pairs = new BOPDS_Iterator();
                pairs.SetDS(TouchingData(made));
                pairs.Prepare();
                pairs.Initialize(TopAbs_ShapeEnum.TopAbs_FACE, TopAbs_ShapeEnum.TopAbs_FACE);
                return pairs;
            case "BOPDS_SubIterator":
                var parts = new BOPDS_SubIterator();
                parts.SetDS(TouchingData(made));
                parts.SetSubSet1(DataFaces(made));
                parts.SetSubSet2(DataFaces(made));
                parts.Prepare();
                parts.Initialize();
                return parts;
            case "BOPTools_BoxSelector_2_" or "BVH_Traverse_double_2_BVH_BoxSet_double_2__bool_":
                var flat = new BOPTools_BoxSelector_2_();
                flat.SetBox(Keep(new BVH_Box_double_2_(Keep(new NCollection_Vec2_double_(0, 0), made), Keep(new NCollection_Vec2_double_(1, 1), made)), made));
                flat.SetBVHSet(FlatBoxes(made));
                return flat;
            case "BOPTools_BoxSelector_3_" or "BVH_Traverse_double_3_BVH_BoxSet_double_3__bool_":
                var solid = new BOPTools_BoxSelector_3_();
                solid.SetBox(Keep(new BVH_Box_double_3_(Keep(new NCollection_Vec3_double_(0, 0, 0), made), Keep(new NCollection_Vec3_double_(1, 1, 1), made)), made));
                solid.SetBVHSet(SolidBoxes(made));
                return solid;
            case "BOPTools_PairSelector_3_" or "BVH_PairTraverse_double_3_BVH_BoxSet_double_3__":
                var both = new BOPTools_PairSelector_3_();
                both.SetBVHSets(SolidBoxes(made), SolidBoxes(made));
                return both;
            case "BRepAlgoAPI_BooleanOperation":
                var operation = new BRepAlgoAPI_BooleanOperation();
                operation.SetArguments(ShapeList(made, box));
                operation.SetTools(ShapeList(made, FormShape(true, made)));
                operation.SetOperation(BOPAlgo_Operation.BOPAlgo_FUSE);
                return operation;
            case "BRepAlgo_FaceRestrictor":
                var restrictor = new BRepAlgo_FaceRestrictor();
                restrictor.Init(FormBase(made), false, true);
                restrictor.Add((TopoDS_Wire)Part(FormBase(made), TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
                restrictor.Perform();
                return restrictor;
            case "BRepAlgo_Image":
                var image = new BRepAlgo_Image();
                image.SetRoot(BoxFace(0, made));
                image.Bind(BoxFace(0, made), BoxFace(1, made));
                return image;
            case "BRepAlgo_Loop":
                var loop = new BRepAlgo_Loop();
                TopoDS_Face whole = FormBase(made);
                loop.Init(whole);
                for (int i = 0; i < 4; i++) loop.AddConstEdge(EdgeOf(whole, made, i));
                TopoDS_Edge middle = MiddleEdge(made);
                loop.AddEdge(middle, ShapeList(made, Part(middle, TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), Part(middle, TopAbs_ShapeEnum.TopAbs_VERTEX, 1, made)));
                loop.Perform();
                return loop;
            case "BRepAlgo_NormalProjection":
                var projection = new BRepAlgo_NormalProjection(FormBase(made));
                projection.Add(AboveEdge(made));
                projection.Build();
                return projection;
            case "BRepOffsetAPI_NormalProjection":
                var offsetProjection = new BRepOffsetAPI_NormalProjection(FormBase(made));
                offsetProjection.Add(AboveEdge(made));
                offsetProjection.Build();
                return offsetProjection;
            case "BRepBuilderAPI_GTransform":
                var stretch = Keep(new gp_GTrsf(), made);
                stretch.SetValue(1, 1, 2);
                return new BRepBuilderAPI_GTransform(box, stretch);
            case "BRepBuilderAPI_NurbsConvert" or "BRepBuilderAPI_ModifyShape": return new BRepBuilderAPI_NurbsConvert(box);
            case "BRepBuilderAPI_VertexInspector":
                var near = new BRepBuilderAPI_VertexInspector(0.1);
                near.Add(Keep(new gp_XYZ(1, 0, 0), made));
                near.SetCurrent(Keep(new gp_XYZ(1, 0, 0.01), made));
                return near;
            case "BRepExtrema_VertexInspector":
                var close = new BRepExtrema_VertexInspector();
                close.SetTol(0.1);
                close.Add(Keep(new gp_XYZ(1, 0, 0), made));
                close.SetCurrent(Keep(new gp_XYZ(1, 0, 0.01), made));
                return close;
            case "BRepCheck_Analyzer": return new BRepCheck_Analyzer(box);
            case "BRepExtrema_DistShapeShape": return new BRepExtrema_DistShapeShape(Corner(P(5, 10, 40, made), made), box);
            case "BRepExtrema_ProximityDistTool" or "BVH_Traverse_double_3_BRepExtrema_TriangleSet_":
                var proximity = new BRepExtrema_ProximityDistTool();
                proximity.LoadTriangleSets(TriangleFaces(made), TriangleFaces(made));
                proximity.SetBVHSet(TriangleFaces(made));
                return proximity;
            case "BRepExtrema_SelfIntersection":
                var self = new BRepExtrema_SelfIntersection(MeshedBox(made));
                self.Perform();
                return self;
            case "BRepFeat_Builder":
                var builder = new BRepFeat_Builder();
                builder.Init(box, Shared("drill", () => Keep(new BRepPrimAPI_MakeBox(P(2, 2, 10, made), 4, 4, 30), made).Solid(), made));
                builder.SetOperation(0);
                builder.Perform();
                return builder;
            case "BRepFeat_Gluer":
                var gluer = new BRepFeat_Gluer(FormShape(true, made), box);
                if (call != "Bind") gluer.Bind(FormFace(true, made), FormFace(false, made));
                if (call == "IsDeleted") gluer.Build();
                return gluer;
            case "BRepFeat_MakeDPrism": return new BRepFeat_MakeDPrism(box, SketchFace(made), FormFace(false, made), 0.05, 1, true);
            case "BRepFeat_MakePrism": return new BRepFeat_MakePrism(box, SketchFace(made), FormFace(false, made), Up(made), 1, true);
            case "BRepFeat_MakeRevol":
                return new BRepFeat_MakeRevol(box, SketchFace(made), FormFace(false, made), Keep(new gp_Ax1(P(0, 0, 30, made), Keep(new gp_Dir(0, 1, 0), made)), made), 1, true);
            case "BRepFeat_MakePipe":
                TopoDS_Wire upwards = Shared("rising spine", () => Keep(new BRepBuilderAPI_MakeWire(StraightEdge(P(5, 5, 30, made), P(5, 5, 60, made), made)), made).Wire(), made);
                return new BRepFeat_MakePipe(box, SketchFace(made), FormFace(false, made), upwards, 1, true);
            case "BRepFeat_MakeLinearForm":
                return new BRepFeat_MakeLinearForm(box, SlotWire(made), SlotPlane(made), Keep(new gp_Vec(0, 2, 0), made), Keep(new gp_Vec(0, -2, 0), made), 1, true);
            case "BRepFill_OffsetAncestors": return new BRepFill_OffsetAncestors(WideOffset(made));
            case "BRepFill_Draft" or "BRepOffsetAPI_MakeDraft":
                TopoDS_Wire around = (TopoDS_Wire)Part(FormBase(made), TopAbs_ShapeEnum.TopAbs_WIRE, 0, made);
                if (name == "BRepFill_Draft")
                {
                    var draft = new BRepFill_Draft(around, Up(made), 0.1);
                    if (call == "Generated") draft.Perform(StopBox(made));
                    return draft;
                }
                var drafted = new BRepOffsetAPI_MakeDraft(around, Up(made), 0.1);
                if (call == "Generated") drafted.Perform(StopBox(made));
                return drafted;
            case "BRepFill_Pipe": return RingPipe(made);
            case "BRepOffsetAPI_MakePipeShell":
                var shell = new BRepOffsetAPI_MakePipeShell(StraightPath(made));
                shell.Add(Ring(0, made));
                if (call == "MakeSolid") shell.Build();
                return shell;
            case "Handle_BRepFill_PipeShell":
                Handle_BRepFill_PipeShell filled = Handle_BRepFill_PipeShell.Create(StraightPath(made));
                filled.Add(Ring(0, made));
                if (call == "MakeSolid") filled.Build();
                return filled;
            case "Handle_BRepFill_ShapeLaw": return Handle_BRepFill_ShapeLaw.Create(Ring(0, made));
            case "Handle_BRepFill_SectionLaw":
                Handle_BRepFill_ShapeLaw law = Keep(Handle_BRepFill_ShapeLaw.Create(Ring(0, made)), made);
                return SceneUpcast(law, law.AsBRepFill_SectionLaw());
            case "BRepFill_Sweep":
                Handle_BRepFill_ShapeLaw section = Keep(Handle_BRepFill_ShapeLaw.Create(Ring(0, made)), made);
                var sweep = new BRepFill_Sweep(Keep(section.AsBRepFill_SectionLaw(), made), PathLaw(made), true);
                sweep.SetBounds(Ring(0, made), Ring(50, made));
                sweep.SetTolerance(1e-4);
                if (call == "Tape")
                    sweep.Build(Keep(new NCollection_Map_TopoDS_Shape_TopTools_ShapeMapHasher(), made), Keep(new NCollection_DataMap_TopoDS_Shape_opencascade__handle_NCollection_HArray2_TopoDS_Sha_8b96bb26e963f5c6(), made),
                                Keep(new NCollection_DataMap_TopoDS_Shape_opencascade__handle_NCollection_HArray2_TopoDS_Sha_8b96bb26e963f5c6(), made));
                return sweep;
            case "BRepFill_TrimSurfaceTool":
                return new BRepFill_TrimSurfaceTool(Bisector(made), MitredFace(false, made), MitredFace(true, made), MitredEdge(false, made), MitredEdge(true, made), false, false);
            case "BRepFilletAPI_LocalOperation": return BoxFillet(made);
            case "BRepFilletAPI_MakeFillet2d":
                var rounding = new BRepFilletAPI_MakeFillet2d(FormBase(made));
                Keep(rounding.AddFillet((TopoDS_Vertex)Part(FormBase(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), 2), made);
                rounding.Build();
                return rounding;
            case "ChFi2d_Builder":
                var flatBuilder = new ChFi2d_Builder(FormBase(made));
                Keep(flatBuilder.AddFillet((TopoDS_Vertex)Part(FormBase(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), 2), made);
                return flatBuilder;
            case "BRepMAT2d_LinkTopoBilo":
                if (call == "Perform") return new BRepMAT2d_LinkTopoBilo();
                var link = new BRepMAT2d_LinkTopoBilo(FaceExplorer(made), FaceLocus(made));
                link.Init(EdgeOf(FormBase(made), made));
                return link;
            case "BRepOffsetAPI_MiddlePath": return new BRepOffsetAPI_MiddlePath(box, Keep(FormBox(false, made).BottomFace(), made), FormFace(false, made));
            case "BRepOffset_MakeSimpleOffset":
                var offset = new BRepOffset_MakeSimpleOffset(box, 1);
                offset.Perform();
                return offset;
            case "BRepPrimAPI_MakeRevol": return new BRepPrimAPI_MakeRevol(UprightEdge(made), Keep(new gp_Ax1(), made), 1);
            case "BRepSweep_Revol": return new BRepSweep_Revol(UprightEdge(made), Keep(new gp_Ax1(), made), 1);
            case "BRepSweep_Translation": return new BRepSweep_Translation(UprightEdge(made), Keep(new Sweep_NumShape(2, TopAbs_ShapeEnum.TopAbs_EDGE), made), Keep(new TopLoc_Location(), made), Keep(new gp_Vec(3, 0, 0), made), false);
            case "BRepTools_Modifier":
                var modifier = new BRepTools_Modifier(box);
                var shift = Keep(new gp_Trsf(), made);
                shift.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
                modifier.Perform(Keep(Keep(Handle_BRepTools_TrsfModification.Create(shift), made).AsBRepTools_Modification(), made));
                return modifier;
            case "BRepTools_Quilt":
                var quilt = new BRepTools_Quilt();
                if (call == "Copy") quilt.Bind(EdgeOf(BoxFace(1, made), made), EdgeOf(FormFace(true, made), made));
                quilt.Add(box);
                return quilt;
            case "BRepFill_Filling" or "BRepOffsetAPI_MakeFilling": // The second edge is short: OCCT has room for the points of an average one.
                if (!call.EndsWith("Error", StringComparison.Ordinal)) return null;
                var surface = Keep(new BRepFill_Filling(), made);
                var filling = Keep(new BRepOffsetAPI_MakeFilling(), made);
                for (int i = 0; i < 4; i++)
                {
                    TopoDS_Edge edge = EdgeOf(MitredFace(false, made), made, ShortFirst(i, made));
                    surface.Add(edge, GeomAbs_Shape.GeomAbs_C0);
                    filling.Add(edge, GeomAbs_Shape.GeomAbs_C0);
                }
                if (name == "BRepFill_Filling") surface.Build();
                else filling.Build();
                return name == "BRepFill_Filling" ? surface : filling;
            case "BRepTools_Substitution":
                var substitution = new BRepTools_Substitution();
                substitution.Substitute(BoxFace(0, made), ShapeList(made));
                substitution.Build(box);
                return substitution;
            case "LocOpe_SplitShape": return new LocOpe_SplitShape(box);
            case "BRepGProp_Gauss":
                return new BRepGProp_Gauss(call == "Compute" ? BRepGProp_Gauss_BRepGProp_GaussType.Vinert : BRepGProp_Gauss_BRepGProp_GaussType.Sinert);
        }
        return null;
    }

    private static int ShortFirst(int number, List<IDisposable> made) // The edges of the 20 x 10 face from a short one on.
    {
        double first = 0, last = 0;
        BRep_Tool.Range(EdgeOf(MitredFace(false, made), made), ref first, ref last);
        return last - first > 15 ? (number + 1) % 4 : number;
    }

    private static TopoDS_Edge MiddleEdge(List<IDisposable> made) => Shared("middle edge", () => StraightEdge(P(0, 10, 0, made), P(20, 10, 0, made), made), made); // Cuts the form's base face in two.

    private static TopoDS_Edge AboveEdge(List<IDisposable> made) => Shared("edge above", () => StraightEdge(P(5, 5, 10, made), P(15, 5, 10, made), made), made);

    private static TopoDS_Edge UprightEdge(List<IDisposable> made) => Shared("upright edge", () => StraightEdge(P(5, 0, 0, made), P(5, 0, 10, made), made), made);

    private static Handle_Geom_Plane SlotPlane(List<IDisposable> made) =>
        Shared("slot plane", () => Handle_Geom_Plane.Create(Keep(new gp_Pln(P(0, 10, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made)), made);

    private static BRepFill_OffsetWire WideOffset(List<IDisposable> made) => Shared("wide offset", () =>
    {
        var offset = new BRepFill_OffsetWire(FormBase(made), GeomAbs_JoinType.GeomAbs_Arc);
        offset.Perform(1);
        return offset;
    }, made);

    private static object? ShapingArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (t.IsByRef) t = t.GetElementType()!;
        TopoDS_Solid box = FormShape(false, made);
        switch (owner)
        {
            case "BOPAlgo_Tools":
                return t.Name switch
                {
                    "Handle_BOPDS_CommonBlock" => SharedBlock(made), "BOPDS_DS" => TouchingData(made), "Handle_IntTools_Context" => Handle_IntTools_Context.Create(),
                    "Bnd_Box" => name.EndsWith('1') ? new Bnd_Box(P(0, 0, 0, made), P(1, 1, 1, made)) : new Bnd_Box(P(100, 100, 100, made), P(101, 101, 101, made)), "Double" => 10.0, _ => null,
                };
            case "BOPDS_DS":
                if (t.Name == "Handle_BOPDS_CommonBlock") return SharedBlock(made);
                if (t != typeof(int)) return null;
                return call == "BuildBndBoxSolid" ? DataShape(TopAbs_ShapeEnum.TopAbs_SOLID, _ => true, made) : DataShape(TopAbs_ShapeEnum.TopAbs_EDGE, i => TouchingData(made).HasPaveBlocks(i), made);
            case "BOPTools_AlgoTools":
                return t.Name switch
                {
                    "IntTools_Curve" => new IntTools_Curve(Segment(P(0, 0, 0, made), P(10, 0, 0, made), made), Keep(new Handle_Geom2d_Curve(), made), Keep(new Handle_Geom2d_Curve(), made)),
                    "TopoDS_Vertex" => Shared("end " + name, () => Corner(name.EndsWith('2') ? P(10, 0, 0, made) : P(0, 0, 0, made), made), made),
                    "Double" => name.EndsWith('2') ? 1.0 : name.Contains("Tol", StringComparison.Ordinal) ? 1e-7 : 0.0, _ => null,
                };
            case "BOPTools_AlgoTools2D":
                return t.Name switch
                {
                    "TopoDS_Face" => FormBase(made), "Handle_Geom_Curve" => Keep(Handle_Geom_Line.Create(P(1, 1, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made).AsGeom_Curve(), "Handle_Geom2d_Curve" => new Handle_Geom2d_Curve(),
                    "Handle_IntTools_Context" => Handle_IntTools_Context.Create(), "Double" => name == "aT2" ? 5.0 : 0.0, _ => null,
                };
            case "BOPTools_BoxSelector_2_" or "BOPTools_BoxSelector_3_" or "BOPTools_PairSelector_3_" or "BVH_Traverse_double_2_BVH_BoxSet_double_2__bool_" or "BVH_Traverse_double_3_BVH_BoxSet_double_3__bool_"
                or "BVH_PairTraverse_double_3_BVH_BoxSet_double_3__":
                return t == typeof(int) ? name.EndsWith('2') ? 1 : 0 : null;
            case "BRepAlgo_Image":
                return t.Name switch { "TopoDS_Shape" => name == "OldS" ? BoxFace(0, made) : call == "Add" ? BoxFace(2, made) : BoxFace(1, made), _ => null };
            case "BRepAlgo_Loop": return t.Name == "TopoDS_Edge" ? MiddleEdge(made) : null;
            case "BRepAlgo_NormalProjection" or "BRepOffsetAPI_NormalProjection":
                if (call == "Generated") return AboveEdge(made);
                TopoDS_Shape projected = Keep(receiver is BRepAlgo_NormalProjection plain ? plain.Projection() : ((BRepOffsetAPI_NormalProjection)receiver!).Projection(), made);
                return t.Name == "TopoDS_Edge" ? EdgeOf(projected, made) : null;
            case "BRepBuilderAPI_GTransform" or "BRepBuilderAPI_NurbsConvert" or "BRepBuilderAPI_ModifyShape" or "BRepTools_Modifier" or "BRepCheck_Analyzer" or "BRepOffset_MakeSimpleOffset" or "BRepFeat_Gluer"
                when t.Name == "TopoDS_Shape": return BoxFace(0, made);
            case "BRepFeat_Gluer": return t.Name == "TopoDS_Face" ? FormFace(name == "Fnew", made) : null;
            case "BRepBuilderAPI_MakeEdge2d" or "BRepLib_MakeEdge2d":
                return t.Name switch
                {
                    "gp_Circ2d" => UnitRing(made), "Handle_Geom2d_Curve" => Keep(Handle_Geom2d_Circle.Create(UnitRing(made)), made).AsGeom2d_Curve(),
                    "TopoDS_Vertex" => Corner(name.EndsWith('2') ? P(0, 5, 0, made) : P(5, 0, 0, made), made), _ => null,
                };
            case "BRepLib_MakeEdge":
                return member.GetParameters()[0].ParameterType.Name == "gp_Hypr" ? SolidArgument("BRepBuilderAPI_MakeEdge", member, name, t, receiver, made) : null;
            case "BRepBuilderAPI_VertexInspector" or "BRepExtrema_VertexInspector" or "BRepExtrema_DistShapeShape" or "BRepFilletAPI_LocalOperation" or "BRepFill_Filling" or "BRepOffsetAPI_MakeFilling" or "BRepFill_Sweep"
                when t == typeof(int) && call != "Build": return 1;
            case "BRepExtrema_ProximityDistTool":
                return t == typeof(int) ? name switch { "theTrgIdx" or "theNodeIdx" or "theSecondEdgeNodeIdx" => 1, _ => 0 } : t.Name == "Handle_Poly_Triangulation" ? SquareMesh(made) : null;
            case "BRepFeat_Builder":
                return t.Name switch { "TopoDS_Shape" => EdgeOf(FormFace(false, made), made), "TopoDS_Face" => FormFace(false, made), _ => null };
            case "BRepFeat_MakeDPrism" or "BRepFeat_MakePrism" or "BRepFeat_MakeRevol" or "BRepFeat_MakePipe" or "BRepFeat_MakeLinearForm":
                return t.Name switch
                {
                    "TopoDS_Edge" => EdgeOf(owner == "BRepFeat_MakeLinearForm" ? SlotWire(made) : SketchFace(made), made), "TopoDS_Face" => BoxFace(0, made),
                    "TopoDS_Shape" when call == "Perform" => Shared(name == "From" ? "start face" : "until face", () =>
                        Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, name == "From" ? 32 : 45, made), Up(made)), made), -50, 50, -50, 50), made).Face(), made),
                    _ => null,
                };
            case "BRepFill":
                if (call != "ComputeACR") return null;
                return t.Name == "TopoDS_Wire" ? SplitWire(true, made) : new NCollection_Array1_double(0, 4);
            case "BRepFill_AdvancedEvolved":
                return t.Name switch
                {
                    "TopoDS_Wire" => name == "theSpine" ? Part(FormBase(made), TopAbs_ShapeEnum.TopAbs_WIRE, 0, made)
                        : Keep(new BRepBuilderAPI_MakePolygon(P(0, 0, 0, made), P(0, 2, 0, made), P(0, 2, 2, made)), made).Wire(),
                    "Double" => 1e-3, "Boolean" => false, _ => null,
                };
            case "BRepFill_Draft" or "BRepOffsetAPI_MakeDraft":
                return t.Name == "TopoDS_Shape" ? call == "Generated" ? EdgeOf(FormBase(made), made) : StopBox(made) : null;
            case "BRepFill_OffsetAncestors": return t.Name == "TopoDS_Edge" ? EdgeOf(Keep(WideOffset(made).Shape(), made), made) : null;
            case "BRepFill_Pipe":
                return (t.Name, name) switch
                {
                    ("TopoDS_Edge", "EProfile") => EdgeOf(Ring(0, made), made), ("TopoDS_Edge", _) => EdgeOf(RingSpine(made), made),
                    ("TopoDS_Vertex", "VSpine") => Part(RingSpine(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), ("TopoDS_Vertex", _) => Part(Ring(0, made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made), _ => null,
                };
            case "BRepOffsetAPI_MakePipeShell" or "Handle_BRepFill_PipeShell": return t == typeof(int) ? 3 : null;
            case "Handle_BRepFill_SectionLaw" or "Handle_BRepFill_ShapeLaw": return t.Name is "TopoDS_Edge" or "TopoDS_Shape" ? EdgeOf(Ring(0, made), made) : null;
            case "BRepFill_TrimSurfaceTool":
                return (t.Name, name) switch
                {
                    ("TopoDS_Edge", "EdgeOnF2") => EdgeOf(MitredFace(true, made), made, 1), ("TopoDS_Edge", _) => EdgeOf(MitredFace(false, made), made, 1), ("gp_Pnt2d", _) => new gp_Pnt2d(5, 5),
                    ("Double", "U1") => 1.0, ("Double", "U2") => 5.0, _ => null,
                };
            case "BRepFilletAPI_MakeFillet2d" or "ChFi2d_Builder": return t.Name is "TopoDS_Edge" or "TopoDS_Shape" ? RoundedSide(receiver!, made) : null;
            case "ChFi3d": return t.Name switch { "TopoDS_Edge" => EdgeOf(box, made), "TopoDS_Face" => EdgeFace(name == "F2", made), "Double" => 0.01, _ => null };
            case "BRepGProp_Gauss" or "BRepGProp_Sinert":
                return t.Name == "BRepGProp_Face" ? new BRepGProp_Face(FormFace(false, made)) : t == typeof(double[]) ? new double[] { 0, 0, 1 } : null;
            case "BRepLib_ToolTriangulatedShape":
                return t.Name switch { "TopoDS_Face" => FormBase(made), "Handle_Poly_Triangulation" => SquareMesh(made), "Poly_Connect" => new Poly_Connect(SquareMesh(made)), _ => null };
            case "BRepMAT2d_LinkTopoBilo":
                return t.Name switch { "BRepMAT2d_Explorer" => FaceExplorer(made), "BRepMAT2d_BisectingLocus" => FaceLocus(made), "Handle_MAT_BasicElt" => FaceLocus(made).BasicElt(1, 1), _ => null };
            case "BRepPrimAPI_MakeRevol" or "BRepSweep_Revol": return t.Name == "TopoDS_Shape" ? UprightEdge(made) : null;
            case "BRepSweep_Translation": return t.Name switch { "TopoDS_Shape" => UprightEdge(made), "Sweep_NumShape" => new Sweep_NumShape(2, TopAbs_ShapeEnum.TopAbs_EDGE), _ => null };
            case "BRepTools" when call == "OriEdgeInFace": return t.Name == "TopoDS_Edge" ? EdgeOf(FormBase(made), made) : FormBase(made);
            case "BRepTools_Quilt": return t.Name == "TopoDS_Shape" ? call == "Copy" ? EdgeOf(BoxFace(1, made), made) : BoxFace(1, made) : null;
            case "BRepTools_Substitution": return t.Name == "TopoDS_Shape" ? box : null;
            case "BRepTools_ShapeSet":
                if (t.Name == "TopAbs_ShapeEnum") return TopAbs_ShapeEnum.TopAbs_COMPOUND;
                if (t.Name != "TopoDS_Shape") return null;
                if (name == "S2") return BoxFace(0, made);
                var compound = Keep(new TopoDS_Compound(), made);
                Keep(new BRep_Builder(), made).MakeCompound(compound);
                return compound;
            case "BRepTopAdaptor_Tool":
                return t.Name switch { "Handle_Adaptor3d_Surface" => Keep(Handle_BRepAdaptor_Surface.Create(FormBase(made)), made).AsAdaptor3d_Surface(), "Double" => 1e-6, _ => null };
            case "LocOpe_SplitShape": return t.Name switch { "NCollection_List_TopoDS_Shape" => ShapeList(made, SplitWire(true, made)), "TopoDS_Face" => FormFace(false, made), _ => null };
        }
        return null;
    }

    private static TopoDS_Edge RoundedSide(object builder, List<IDisposable> made) // An edge of the face that the fillet shortened.
    {
        for (int i = 0; i < 4; i++)
        {
            TopoDS_Edge side = EdgeOf(FormBase(made), made, i);
            if (builder is ChFi2d_Builder flat ? flat.IsModified(side) : ((BRepFilletAPI_MakeFillet2d)builder).IsModified(side)) return side;
        }
        return EdgeOf(FormBase(made), made);
    }

    private static TopoDS_Face EdgeFace(bool second, List<IDisposable> made) // The two faces that meet in the box's first edge.
    {
        TopoDS_Edge edge = EdgeOf(FormShape(false, made), made);
        int found = 0;
        for (int i = 0; i < 6; i++)
        {
            TopoDS_Face face = BoxFace(i, made);
            for (int j = 0; j < 4; j++)
                if (EdgeOf(face, made, j).IsSame(edge) && found++ == (second ? 1 : 0)) return face;
        }
        throw new InvalidOperationException("The edge has no second face.");
    }
}
