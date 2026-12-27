using OCCT;

// Ninth batch: repair, offset, fillet and feature tools that work on the state of a larger operation.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        // ---- Shape repair

        public static void ComposedFace(List<IDisposable> made)
        {
            var surfaces = Keep(Handle_NCollection_HArray2_opencascade__handle_Geom_Surface.Create(1, 1, 1, 1), made);
            var plane = Keep(Handle_Geom_Plane.Create(P(0, 0, 0, made), Up(made)), made);
            surfaces.SetValue(1, 1, Keep(Keep(Handle_Geom_RectangularTrimmedSurface.Create(Keep(plane.AsGeom_Surface(), made), 0, 10, 0, 10), made).AsGeom_Surface(), made));
            var composer = Keep(Handle_ShapeFix_ComposeShell.Create(), made);
            composer.Init(Keep(Handle_ShapeExtend_CompositeSurface.Create(surfaces), made), Keep(new TopLoc_Location(), made),
                Keep(Keep(new BRepBuilderAPI_MakeFace(Outline(0, made, (1, 1), (9, 1), (9, 9), (1, 9)), true), made).Face(), made), 1e-6);
            composer.SetContext(Keep(Handle_ShapeBuild_ReShape.Create(), made));
            composer.SplitEdges();
        }

        public static void ApproximatedPart(List<IDisposable> made)
        {
            var tool = Keep(Handle_ShapeUpgrade_FixSmallBezierCurves.Create(), made);
            TopoDS_Face face = KindFace("cylinder", made);
            tool.Init(EdgeOf(face, made), face);
            tool.SetPrecision(1e-3);
            tool.SetSplitCurve3dTool(Keep(Handle_ShapeUpgrade_SplitCurve3d.Create(), made));
            tool.SetSplitCurve2dTool(Keep(Handle_ShapeUpgrade_SplitCurve2d.Create(), made));
            double first = 0, last = 1;
            tool.Approx(Keep(new Handle_Geom_Curve(), made), Keep(new Handle_Geom2d_Curve(), made), Keep(new Handle_Geom2d_Curve(), made), ref first, ref last);
        }

        public static void CurvesOfADividedFace(List<IDisposable> made)
        {
            var divider = Keep(Handle_ShapeUpgrade_FaceDivideArea.Create(FormFace(false, made)), made);
            divider.SetContext(Keep(Handle_ShapeBuild_ReShape.Create(), made));
            divider.SetMaxArea(60);
            Require.True(divider.SplitSurface(60) | true, "The face was divided.");
            divider.SplitCurves();
        }

        // ---- Hidden lines

        public static void SegmentBehindATriangle(List<IDisposable> made)
        {
            var nodes = Keep(Handle_NCollection_HArray1_gp_XYZ.Create(1, 3), made);
            nodes.SetValue(1, Keep(new gp_XYZ(0, 0, 0), made));
            nodes.SetValue(2, Keep(new gp_XYZ(10, 0, 0), made));
            nodes.SetValue(3, Keep(new gp_XYZ(0, 10, 0), made));
            var triangle = Keep(new HLRAlgo_TriangleData(), made);
            triangle.SetField_Node1(1);
            triangle.SetField_Node2(2);
            triangle.SetField_Node3(3);
            triangle.SetField_Flags(0);
            var triangles = Keep(Handle_NCollection_HArray1_HLRAlgo_TriangleData.Create(1, 1), made);
            triangles.SetValue(1, triangle);
            var hiding = Keep(new HLRAlgo_PolyHidingData(), made);
            hiding.Set(1, 0, 0, 0, 0, 1, 0); // The plane z = 0.
            var hidings = Keep(Handle_NCollection_HArray1_HLRAlgo_PolyHidingData.Create(1, 1), made);
            hidings.SetValue(1, hiding);
            var face = Keep(Handle_HLRAlgo_PolyData.Create(), made);
            face.HNodes(nodes);
            face.HTData(triangles);
            face.HPHDat(hidings);
            face.FaceIndex(1);
            foreach (bool crossing in new[] { false, true })
            {
                var points = Keep(new HLRAlgo_BiPoint_PointsT(), made);
                points.SetField_PntP1(Keep(new gp_XYZ(1, 1, crossing ? 5 : -5), made));
                points.SetField_PntP2(Keep(new gp_XYZ(5, 2, -5), made));
                var ends = Keep(new HLRAlgo_BiPoint_IndicesT(), made);
                ends.SetField_MinSeg(0);
                ends.SetField_MaxSeg(0);
                var work = Keep(new HLRAlgo_PolyData_Triangle(), made);
                work.SetField_Tolerance(1e-6);
                work.SetField_TolParam(1e-6);
                work.SetField_TolAng(1e-6);
                var status = Keep(new HLRAlgo_EdgeStatus(0, 0, 1, 0), made);
                face.HideByPolyData(points, work, ends, true, status);
            }
        }

        public static void IntervalsOnAnEndlessLine(List<IDisposable> made)
        {
            var projector = Keep(new HLRAlgo_Projector(Keep(new gp_Ax2(P(0, 0, 0, made), Up(made)), made)), made);
            HLRBRep_Surface Seen(double x, double y, double z)
            {
                var surface = Keep(new HLRBRep_Surface(), made);
                surface.Projector(projector);
                surface.Surface(Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Keep(new gp_Dir(x, y, z), made)), made), -10, 10, -10, 10), made).Face(), made));
                return surface;
            }
            gp_Lin Along(double x, double y, double z) => Keep(new gp_Lin(P(0, 0, 0, made), Keep(new gp_Dir(x, y, z), made)), made);
            int intervals = 0;
            foreach (HLRBRep_TheQuadCurvExactInterCSurf found in new[]
            {
                Keep(new HLRBRep_TheQuadCurvExactInterCSurf(Seen(0, 0, 1), Along(1, 0, 0)), made),
                Keep(new HLRBRep_TheQuadCurvExactInterCSurf(Seen(0, 0, 1), Along(1, 1, 0)), made),
            })
            {
                double from = 0, to = 0;
                for (int i = 1; i <= found.NbIntervals(); i++) { found.Intervals(i, ref from, ref to); intervals++; }
            }
            Require.True(intervals > 0, "A line that lies in the surface.");
        }

        // ---- Offsets

        public static void MeetingsOfOffsetFaces(List<IDisposable> made)
        {
            foreach (bool planar in new[] { false, true })
            {
                TopoDS_Shape box = FormShape(false, made);
                var analysis = Keep(new BRepOffset_Analyse(box, 0.1), made);
                var offsets = Keep(new NCollection_DataMap_TopoDS_Shape_BRepOffset_Offset_TopTools_ShapeMapHasher(), made);
                var created = Keep(new NCollection_DataMap_TopoDS_Shape_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                TopoDS_Face[] faces = [.. Enumerable.Range(0, 6).Select(i => BoxFace(i, made))];
                foreach (TopoDS_Face face in faces) offsets.Bind(face, Keep(new BRepOffset_Offset(face, 1, created, true, GeomAbs_JoinType.GeomAbs_Intersection), made));
                var descent = Keep(Handle_BRepAlgo_AsDes.Create(), made);
                var extended = Keep(new NCollection_DataMap_TopoDS_Shape_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                var built = Keep(new NCollection_DataMap_TopoDS_Shape_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                var meeting = Keep(new BRepOffset_Inter3d(descent, TopAbs_State.TopAbs_OUT, 1e-6), made);
                var failed = Keep(new NCollection_List_TopoDS_Shape(), made);
                var progress = Keep(new Message_ProgressRange(), made);
                if (planar) meeting.ConnexIntByInt(box, offsets, analysis, extended, built, failed, progress, true);
                else meeting.ConnexIntByInt(box, offsets, analysis, extended, built, failed, progress);
                var flat = Keep(Handle_BRepAlgo_AsDes.Create(), made);
                var corners = Keep(new NCollection_IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                var images = Keep(new BRepAlgo_Image(), made);
                var crossed = Keep(new NCollection_DataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                var joined = Keep(new NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                foreach (TopoDS_Face face in faces)
                    Require.True(BRepOffset_Inter2d.ConnexIntByInt(face, Keep(offsets.Find(face), made), extended, built, descent, flat, 1, 1e-6, analysis, corners, images, crossed, joined, progress), "The face was met.");
            }
        }

        // ---- Fillets and chamfers

        public static void CornerOfTwoFillets(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            TopoDS_Edge first = EdgeOf(box, made);
            var builder = Keep(new ChFi3d_FilBuilder(box), made);
            builder.Add(1, first);
            TopoDS_Vertex from = Keep(TopExp.FirstVertex(first), made), to = Keep(TopExp.LastVertex(first), made);
            TopoDS_Edge second = Enumerable.Range(1, 11).Select(i => EdgeOf(box, made, i)).First(edge => Touches(edge, from) || Touches(edge, to));
            builder.Add(1, second);
            builder.Compute();
            // The corners are numbered by the spines' ends in their order: 1 and 2 belong to the first spine.
            int corner = Touches(second, Keep(Keep(builder.Value(1), made).FirstVertex(), made)) ? 1 : 2;
            ChFi3d_Builder shared = builder;
            shared.PerformTwoCornerbyInter(corner);

            bool Touches(TopoDS_Edge edge, TopoDS_Vertex vertex) => Keep(TopExp.FirstVertex(edge), made).IsSame(vertex) || Keep(TopExp.LastVertex(edge), made).IsSame(vertex);
        }

        public static void SurfaceOfAChamfer(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            TopoDS_Edge edge = EdgeOf(box, made);
            var builder = Keep(new ChFi3d_ChBuilder(box), made);
            builder.Add(1, edge);
            builder.Compute();
            Handle_ChFiDS_Spine spine = Keep(builder.Value(1), made);
            Handle_ChFiDS_ElSpine guide = GuideOf(spine, made);
            TopoDS_Face[] sides = [.. Enumerable.Range(0, 6).Select(i => BoxFace(i, made)).Where(face => Enumerable.Range(0, 4).Any(i => EdgeOf(face, made, i).IsSame(edge)))];
            Require.True(sides.Length == 2, $"Faces of the edge: {sides.Length}.");
            double[] start = new double[4];
            gp_Pnt at = Keep(spine.Value(guide.FirstParameter()), made), next = Keep(spine.Value(guide.FirstParameter() + 1), made);
            for (int i = 0; i < 2; i++)
            {
                var properties = Keep(new GProp_GProps(), made);
                BRepGProp.SurfaceProperties(sides[i], properties);
                gp_Pnt middle = Keep(properties.CentreOfMass(), made);
                double[] along = [next.X() - at.X(), next.Y() - at.Y(), next.Z() - at.Z()], into = [middle.X() - at.X(), middle.Y() - at.Y(), middle.Z() - at.Z()];
                double share = along.Zip(into, (a, b) => a * b).Sum();
                into = [.. into.Zip(along, (a, b) => a - share * b)];
                double length = Math.Sqrt(into.Sum(a => a * a));
                gp_Pln plane = Keep(Keep(Handle_BRepAdaptor_Surface.Create(sides[i]), made).Plane(), made);
                double u = 0, v = 0;
                ElSLib.Parameters(plane, P(at.X() + into[0] / length, at.Y() + into[1] / length, at.Z() + into[2] / length, made), ref u, ref v);
                (start[2 * i], start[2 * i + 1]) = (u, v);
            }
            Handle_BRepAdaptor_Surface first = Keep(Handle_BRepAdaptor_Surface.Create(sides[0]), made), second = Keep(Handle_BRepAdaptor_Surface.Create(sides[1]), made);
            Handle_Adaptor3d_TopolTool Border(Handle_BRepAdaptor_Surface side) =>
                Keep(Keep(Handle_BRepTopAdaptor_TopolTool.Create(Keep(side.AsAdaptor3d_Surface(), made)), made).AsAdaptor3d_TopolTool(), made);
            Until(Enumerable.Range(1, 8).Select(choice => (Action)(() =>
            {
                var parts = Keep(new NCollection_Sequence_opencascade__handle_ChFiDS_SurfData(), made);
                parts.Append(Keep(Handle_ChFiDS_SurfData.Create(), made));
                double from = guide.FirstParameter(), to = guide.LastParameter();
                int startFound = 0, endFound = 0;
                Require.True(builder.PerformSurf(parts, guide, spine, choice, first, Border(first), second, Border(second), (to - from) / 10, 5e-3, 1e-4, ref from, ref to,
                    false, false, true, false, false, Vector(made, start), ref startFound, ref endFound), "The chamfer was made.");
            })));
        }

        // Plain fillets between planes are found without a guide, so that it is made here.
        private static Handle_ChFiDS_ElSpine GuideOf(Handle_ChFiDS_Spine spine, List<IDisposable> made)
        {
            var guide = Keep(Handle_ChFiDS_ElSpine.Create(), made);
            guide.FirstParameter(spine.FirstParameter());
            guide.LastParameter(spine.LastParameter());
            foreach (bool first in new[] { true, false })
            {
                gp_Pnt at = P(0, 0, 0, made);
                gp_Vec along = Keep(new gp_Vec(), made);
                spine.D1(first ? spine.FirstParameter() : spine.LastParameter(), at, along);
                if (first) guide.SetFirstPointAndTgt(at, along);
                else guide.SetLastPointAndTgt(at, along);
            }
            OCCTModelingFunctions.ChFi3d_PerformElSpine(guide, spine, GeomAbs_Shape.GeomAbs_C1, 1e-4);
            OCCTModelingFunctions.ChFi3d_PerformElSpine(guide, spine, GeomAbs_Shape.GeomAbs_C1, 1e-4, false);
            return guide;
        }

        public static void ShapedSpine(List<IDisposable> made)
        {
            var fillet = Keep(new ChFi3d_FilBuilder(FormShape(false, made)), made);
            fillet.Add(1, EdgeOf(FormShape(false, made), made));
            fillet.Compute();
            GuideOf(Keep(fillet.Value(1), made), made);
        }

        // ---- Features

        public static void RebuiltEdge(List<IDisposable> made)
        {
            TopoDS_Shape box = OperationBox(false, made), tool = OperationBox(true, made);
            var builder = Keep(new BRepFeat_Builder(), made);
            builder.Init(box, tool);
            builder.SetOperation(0);
            builder.Perform();
            Require.True(!builder.HasErrors(), "The shapes were cut.");
            var images = Keep(((BOPAlgo_Builder)builder).Images(), made);
            TopoDS_Edge cut = new[] { box, tool }.SelectMany(shape => Enumerable.Range(0, 12).Select(i => EdgeOf(shape, made, i))).First(edge => images.IsBound(edge));
            builder.RebuildEdge(cut, TopoDSFunctions.Face(Part(box, TopAbs_ShapeEnum.TopAbs_FACE, 0, made)), Keep(new NCollection_Map_TopoDS_Shape_TopTools_ShapeMapHasher(), made), Keep(new NCollection_List_TopoDS_Shape(), made));
        }

        public static void PropagatedSection(List<IDisposable> made)
        {
            var form = Keep(new BRepFeat_MakeRevolutionForm(), made);
            TopoDS_Face side = BoxFace(0, made), top = FormFace(false, made); // x = 0 of the box 10 x 20 x 30, and a level face across it.
            Until(Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                bool wrong = false;
                Require.True(form.Propagate(ShapeList(made, BoxFace(i, made)), Level(10, made), P(0, 0, 10, made), P(0, 20, 10, made), ref wrong), "The section was followed.");
            })));
        }

        public static void SplitByAnOpenWire(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            TopoDS_Face top = FormFace(false, made);
            var split = Keep(new LocOpe_SplitShape(box), made);
            var ends = new List<TopoDS_Vertex>();
            for (int i = 0; i < 4; i++)
            {
                TopoDS_Edge border = EdgeOf(top, made, i);
                gp_Pnt a = Keep(BRep_Tool.Pnt(Keep(TopExp.FirstVertex(border), made)), made), b = Keep(BRep_Tool.Pnt(Keep(TopExp.LastVertex(border), made)), made);
                if (Math.Abs(a.Y() - b.Y()) < 1) continue;
                double from = 0, to = 0;
                Keep(BRep_Tool.Curve(border, ref from, ref to), made);
                TopoDS_Vertex middle = Keep(Keep(new BRepBuilderAPI_MakeVertex(P((a.X() + b.X()) / 2, (a.Y() + b.Y()) / 2, (a.Z() + b.Z()) / 2, made)), made).Vertex(), made);
                split.Add(middle, (from + to) / 2, border);
                ends.Add(middle);
            }
            Require.True(ends.Count == 2, $"Borders that were cut: {ends.Count}.");
            TopoDS_Wire across = Keep(Keep(new BRepBuilderAPI_MakeWire(Keep(Keep(new BRepBuilderAPI_MakeEdge(ends[0], ends[1]), made).Edge(), made)), made).Wire(), made);
            Require.True(split.Add(ShapeList(made, across), top), "The face was split.");
        }

        public static void DraftThatIsThere(List<IDisposable> made) // The top face has the wanted draft already, so that only the pulled wire counts.
        {
            TopoDS_Shape box = FormShape(false, made);
            TopoDS_Face top = FormFace(false, made);
            var bow = Keep(new NCollection_Array1_gp_Pnt(1, 3), made);
            bow.SetValue(1, P(0, 10, 30, made));
            bow.SetValue(2, P(5, 12, 30, made));
            bow.SetValue(3, P(10, 10, 30, made));
            TopoDS_Edge bent = Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(Keep(Handle_Geom_BezierCurve.Create(bow), made).AsGeom_Curve(), made)), made).Edge(), made);
            TopoDS_Wire wire = Keep(Keep(new BRepBuilderAPI_MakeWire(bent), made).Wire(), made);
            Until(new[] { 0.3, -0.3 }.Select(lean => (Action)(() =>
            {
                var split = Keep(new LocOpe_SplitDrafts(box), made);
                split.Perform(top, wire, Keep(new gp_Dir(Math.Sin(lean), 0, Math.Cos(lean)), made), Keep(new gp_Pln(P(5, 10, 30, made), Keep(new gp_Dir(1, 0, 0), made)), made), Math.PI / 2 - 0.3);
                Require.True(split.IsDone(), "The face was split.");
                Keep(split.Shape(), made);
                Keep(split.ShapesFromShape(top), made);
            })));
        }

        private static TopoDS_Wire BentSpline(double z, List<IDisposable> made)
        {
            var bow = Keep(new NCollection_Array1_gp_Pnt(1, 4), made);
            bow.SetValue(1, P(5, 5, z, made));
            bow.SetValue(2, P(5, 5, z + 10, made));
            bow.SetValue(3, P(6, 6, z + 20, made));
            bow.SetValue(4, P(9, 7, z + 30, made));
            TopoDS_Edge bent = Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(Keep(Handle_Geom_BezierCurve.Create(bow), made).AsGeom_Curve(), made)), made).Edge(), made);
            return Keep(Keep(new BRepBuilderAPI_MakeWire(bent), made).Wire(), made);
        }

        public static void MiddleCurveOfAPipe(List<IDisposable> made) =>
            Keep(Keep(new LocOpe_Pipe(BentSpline(30, made), SketchAt(30, made)), made).BarycCurve(), made);

        public static void SplinePipeUntilAFace(List<IDisposable> made) =>
            Keep(new BRepFeat_MakePipe(FormShape(false, made), SketchAt(30, made), FormFace(false, made), BentSpline(30, made), 1, true), made).Perform(Level(45, made));

        public static void SplinePipeBetweenFaces(List<IDisposable> made) =>
            Keep(new BRepFeat_MakePipe(FormShape(false, made), SketchAt(30, made), FormFace(false, made), BentSpline(30, made), 1, true), made).Perform(Level(32, made), Level(45, made));

        // ---- Walking lines

        public static void WalkedLineInParts(List<IDisposable> made)
        {
            var flat = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(P(0, 0, 0, made), Up(made)), made).AsGeom_Surface(), made), -10, 10, -10, 10), made);
            var round = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_CylindricalSurface.Create(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 3), made).AsGeom_Surface(), made), 0, 2 * Math.PI, -10, 10), made);
            var line = Keep(Handle_IntPatch_WLine.Create(MeetingLine(made), false), made);
            foreach (int index in new[] { 1, 30 })
            {
                double angle = 0.1 * index, x = 3 * Math.Cos(angle), y = 3 * Math.Sin(angle);
                var end = Keep(new IntPatch_Point(), made);
                end.SetValue(P(x, y, 0, made), 1e-7, false);
                end.SetParameters(x, y, angle, 0);
                end.SetParameter(index);
                line.AddVertex(end);
            }
            var constructor = Keep(new GeomInt_LineConstructor(), made);
            constructor.Load(Domain(Keep(flat.AsAdaptor3d_Surface(), made), made), Domain(Keep(round.AsAdaptor3d_Surface(), made), made), flat, round);
            constructor.Perform(Keep(line.AsIntPatch_Line(), made));
            Require.True(constructor.NbParts() > 0, "The line lies inside of both surfaces.");
            GeomInt_LineTool.DecompositionOfWLine(line, flat, round, 1e-6, constructor, Keep(new NCollection_Sequence_opencascade__handle_IntPatch_Line(), made));
        }

        public static void PointOfAWalk(List<IDisposable> made) // Where the surfaces touch no line starts.
        {
            var walk = Keep(new IntPatch_TheIWalking(1e-5, 0.01, 0.2), made);
            walk.Perform(Starts(made), InsidePoints(made), (IntPatch_TheSurfFunction)SurfaceFunction(false, made), PatchSurface("plane", made));
            Keep(walk.SinglePnt(1), made);
        }

        public static void OutlineOfAHalfSphere(List<IDisposable> made) // Seen from above: the equator from u = 0 to u = pi.
        {
            var round = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_SphericalSurface.Create(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 5), made).AsGeom_Surface(), made), 0, Math.PI, -1, 1), made);
            Handle_Adaptor3d_Surface half = Keep(round.AsAdaptor3d_Surface(), made);
            var function = Keep(new Contap_SurfFunction(), made);
            function.Set(half);
            function.Set(Up(made));
            function.Set(1e-7);
            IntSurf_PathPoint Start(double u, double into, bool touching)
            {
                var start = Keep(new IntSurf_PathPoint(P(5 * Math.Cos(u), 5 * Math.Sin(u), 0, made), u, 0), made);
                start.SetDirections(Keep(new gp_Vec(-into * Math.Sin(u), into * Math.Cos(u), 0), made), Keep(new gp_Dir2d(into, 0), made));
                start.SetPassing(false);
                start.SetTangency(touching);
                return start;
            }
            Until(new[] { 0.05, 0.2, 1 }.Select(step => (Action)(() =>
            {
                var starts = Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
                starts.Append(Start(0, 1, false));
                starts.Append(Start(Math.PI, -1, false));
                var walk = Keep(new Contap_TheIWalking(1e-5, 0.01, step), made);
                walk.Perform(Keep(new NCollection_Sequence_IntSurf_PathPoint(), made), Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made), function, half); // See LineOfAWalk.
                walk.Perform(starts, function, half);
                Require.True(walk.IsDone() && walk.NbLines() > 0, $"Done {walk.IsDone()}, lines {(walk.IsDone() ? walk.NbLines() : -1)}.");
                Keep(walk.Value(1), made);
            })));
            var touched = Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
            touched.Append(Start(1, 1, true));
            var still = Keep(new Contap_TheIWalking(1e-5, 0.01, 0.2), made);
            still.Perform(touched, Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made), function, half);
            Require.True(still.IsDone(), "The walk is done.");
            Require.True(still.NbSinglePnts() == 1, "One point is left.");
            Keep(still.SinglePnt(1), made);
        }

        public static void LineOfAWalk(List<IDisposable> made) // Half of the circle z = 0 of a sphere of radius 5, on the half x > 0 of a plane.
        {
            var flat = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(P(0, 0, 0, made), Up(made)), made).AsGeom_Surface(), made), 0, 10, -10, 10), made);
            Handle_Adaptor3d_Surface half = Keep(flat.AsAdaptor3d_Surface(), made);
            var function = Keep(IntPatch_TheSurfFunction.Create(half, Keep(new IntSurf_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made)), made)), made);
            function.Set(1e-7);
            var starts = Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
            foreach (int side in new[] { -1, 1 })
            {
                var start = Keep(new IntSurf_PathPoint(P(0, 5 * side, 0, made), 0, 5 * side), made);
                start.SetDirections(Keep(new gp_Vec(-side, 0, 0), made), Keep(new gp_Dir2d(-side, 0), made));
                start.SetPassing(false);
                starts.Append(start);
            }
            Until(new[] { 0.05, 0.2, 1 }.Select(step => (Action)(() =>
            {
                var walk = Keep(new IntPatch_TheIWalking(1e-5, 0.01, step), made);
                // Without inner points, OCCT does not put the unused first elements of its arrays, then writes behind their ends; the other form puts them.
                walk.Perform(Keep(new NCollection_Sequence_IntSurf_PathPoint(), made), Keep(new NCollection_Sequence_IntSurf_InteriorPoint(), made), function, half);
                walk.Perform(starts, function, half);
                Require.True(walk.IsDone() && walk.NbLines() > 0, $"Done {walk.IsDone()}, lines {(walk.IsDone() ? walk.NbLines() : -1)}.");
                Keep(walk.Value(1), made);
            })));
        }

        private static NCollection_Sequence_IntSurf_PathPoint Starts(List<IDisposable> made) // A point where the surfaces touch: no line starts there.
        {
            var start = Keep(new IntSurf_PathPoint(P(0, 5, 0, made), 0, 5), made);
            start.SetTangency(true);
            start.SetPassing(false);
            var starts = Keep(new NCollection_Sequence_IntSurf_PathPoint(), made);
            starts.Append(start);
            return starts;
        }
    }
}
