using OCCT;

// Ninth batch: hidden lines, medial axes and intersection lines.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        // ---- Hidden lines

        public static void MeetingOfALineAndAFace(List<IDisposable> made)
        {
            var intersector = Keep(new HLRBRep_Intersector(), made);
            foreach (string kind in new[] { "curved", "plane", "revolved" })
            {
                intersector.Load(SeenSurface(kind, made));
                intersector.Perform(Keep(new gp_Lin(P(5, 10, 100, made), Keep(new gp_Dir(0.01, 0.02, -1), made)), made), 200);
                if (!intersector.IsDone() || intersector.NbPoints() == 0) continue;
                Keep(intersector.CSPoint(1), made);
                return;
            }
            throw new InvalidOperationException("The line meets no face.");
        }

        public static void LinksOfFacets(List<IDisposable> made) // Two triangles with one side in common.
        {
            var links = Keep(Handle_HLRAlgo_PolyInternalData.Create(4, 2), made);
            var triangles = Keep(new NCollection_Array1_HLRAlgo_TriangleData(1, 2), made);
            for (int i = 1; i <= 2; i++)
            {
                var triangle = Keep(new HLRAlgo_TriangleData(), made);
                triangle.SetField_Node1(1);
                triangle.SetField_Node2(i + 1);
                triangle.SetField_Node3(i + 2);
                triangles.SetValue(i, triangle);
            }
            var segments = Keep(new NCollection_Array1_HLRAlgo_PolyInternalSegment(1, 12), made);
            var nodes = Keep(new NCollection_Array1_opencascade__handle_HLRAlgo_PolyInternalNode(1, 8), made);
            for (int i = 1; i <= 8; i++) nodes.SetValue(i, Keep(Handle_HLRAlgo_PolyInternalNode.Create(), made));
            links.UpdateLinks(triangles, segments, nodes);
        }

        // ---- Medial axis of a square with a square hole

        private static NCollection_Sequence_NCollection_Sequence_opencascade__handle_Geom2d_Geometry HollowFigure(List<IDisposable> made)
        {
            var figure = Keep(new NCollection_Sequence_NCollection_Sequence_opencascade__handle_Geom2d_Geometry(), made);
            foreach ((double X, double Y)[] corners in new (double X, double Y)[][] { [(0, 0), (10, 0), (10, 10), (0, 10)], [(4, 4), (4, 6), (6, 6), (6, 4)] })
            {
                var contour = Keep(new NCollection_Sequence_opencascade__handle_Geom2d_Geometry(), made);
                for (int i = 0; i < 4; i++)
                {
                    (double x1, double y1) = corners[i];
                    (double x2, double y2) = corners[(i + 1) % 4];
                    var line = Keep(Handle_Geom2d_Line.Create(Q(x1, y1, made), Keep(new gp_Dir2d(x2 - x1, y2 - y1), made)), made);
                    var side = Keep(Handle_Geom2d_TrimmedCurve.Create(Keep(line.AsGeom2d_Curve(), made), 0, Math.Abs(x2 - x1) + Math.Abs(y2 - y1)), made);
                    contour.Append(Keep(side.AsGeom2d_Geometry(), made));
                }
                figure.Append(contour);
            }
            return figure;
        }

        public static void ConnectionsOfTwoLines(List<IDisposable> made)
        {
            var path = Keep(new MAT2d_MiniPath(), made);
            path.Perform(HollowFigure(made), 1, true);
            path.RunOnConnexions();
            Keep(path.Father(2), made);
        }

        public static void ConnectionsOfACircuit(List<IDisposable> made)
        {
            var circuit = Keep(Handle_MAT2d_Circuit.Create(GeomAbs_JoinType.GeomAbs_Arc, false), made);
            var closed = Keep(new NCollection_Sequence_bool(), made);
            closed.Append(true);
            closed.Append(true);
            circuit.Perform(HollowFigure(made), closed, 1, true);
            int found = 0;
            for (int i = 1; i <= circuit.NumberOfItems(); i++)
                if (circuit.ConnexionOn(i)) { Keep(circuit.Connexion(i), made); found++; }
            Require.True(found > 0, "The two lines are connected.");
        }

        // ---- Intersections

        public static void LinesOfAnInterference(List<IDisposable> made)
        {
            Intf_SectionPoint At(double x) => Keep(new Intf_SectionPoint(P(x, 0, 0, made), Intf_PIType.Intf_EDGE, 1, 1, 0.5, Intf_PIType.Intf_EDGE, 1, 1, 0.5, 1), made);
            Intf_Interference interference = Keep(new Intf_InterferencePolygon2d(), made);
            interference.Insert(At(0), At(1));
            Keep(interference.LineValue(1), made);
        }

        public static void ZonesOfAnInterference(List<IDisposable> made) // A polygon over itself.
        {
            Intf_Interference interference = Keep(new Intf_InterferencePolygon2d(SeenPolygon(false, made), SeenPolygon(false, made)), made);
            Require.True(interference.NbTangentZones() > 0, "The polygon lies on itself.");
            Keep(interference.ZoneValue(1), made);
        }

        public static void PartsOfAnIntersectionLine(List<IDisposable> made)
        {
            foreach ((string one, string two) in new[] { ("thin cylinder", "sphere"), ("cylinder", "crossed cylinder"), ("plane", "sphere"), ("plane", "crossed cylinder") })
            {
                Handle_Adaptor3d_Surface first = PatchSurface(one, made), second = PatchSurface(two, made);
                var crossing = Keep(new IntPatch_Intersection(first, Domain(first, made), second, Domain(second, made), 1e-5, 1e-5), made);
                var lines = Keep(new NCollection_Sequence_opencascade__handle_IntPatch_Line(), made);
                for (int i = 1; crossing.IsDone() && i <= crossing.NbLines(); i++) lines.Append(Keep(crossing.Line(i), made));
                for (int i = 1; i <= lines.Length(); i++)
                    for (int mode = 1; mode <= 2; mode++)
                    {
                        var parts = Keep(new IntPatch_LineConstructor(mode), made);
                        parts.Perform(lines, Keep(lines.Value(i), made), first, Domain(first, made), second, Domain(second, made), 1e-5);
                        if (parts.NbLines() > 0) { Keep(parts.Line(1), made); return; }
                    }
            }
            throw new InvalidOperationException("No line was cut into parts.");
        }

        public static void VerticesOnAWalkedLine(List<IDisposable> made)
        {
            Handle_Adaptor3d_Surface first = PatchSurface("cylinder", made), second = PatchSurface("crossed cylinder", made);
            var general = Keep(new IntPatch_PrmPrmIntersection(), made);
            general.Perform(first, Domain(first, made), second, Domain(second, made), 1e-5, 1e-5, 0.1, 0.1);
            Require.True(general.NbLines() > 0, "The cylinders cross.");
            IntPatch_RstInt.PutVertexOnLine(Keep(general.Line(1), made), first, Domain(first, made), second, true, 1e-5);
        }

        public static void VerticesOfATopologicalTool(List<IDisposable> made)
        {
            foreach (string kind in new[] { "plane", "cylinder", "sphere", "bspline" })
            {
                var tool = Keep(Handle_IntTools_TopolTool.Create(Keep(Keep(Handle_GeomAdaptor_Surface.Create(KindSurface(kind, made), 0, 1, 0, 1), made).AsAdaptor3d_Surface(), made)), made);
                tool.Init();
                Keep(tool.AsAdaptor3d_TopolTool(), made).Initialize(Keep(tool.Value(), made));
                tool.InitVertexIterator();
                if (tool.MoreVertex()) { Keep(tool.Vertex(), made); return; }
            }
            throw new InvalidOperationException("No boundary has a vertex.");
        }
    }
}
