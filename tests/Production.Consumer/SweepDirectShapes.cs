using OCCT;

// Ninth batch: modelling operations that need shapes made for them (a face that is too small, a spine with an arc, two offset faces).
internal static partial class SweepCases
{
    private static partial class Direct
    {
        private static TopoDS_Wire Outline(double z, List<IDisposable> made, params (double X, double Y)[] corners)
        {
            var polygon = Keep(new BRepBuilderAPI_MakePolygon(), made);
            foreach ((double x, double y) in corners) polygon.Add(P(x, y, z, made));
            polygon.Close();
            return Keep(polygon.Wire(), made);
        }

        private static TopoDS_Face Tile(List<IDisposable> made, params (double X, double Y)[] corners) =>
            Keep(Keep(new BRepBuilderAPI_MakeFace(Outline(0, made, corners), true), made).Face(), made);

        // Four tiles like bricks: each border at x = 10 meets parts of two others. One tile has a border shorter than the tolerance, the small
        // one is smaller than it, and the sphere has degenerated edges at its poles.
        private static TopoDS_Face[] Tiles(List<IDisposable> made) =>
        [
            Tile(made, (0, 0), (10, 0), (10, 6), (0, 6)),
            Tile(made, (0, 6), (10, 6), (10, 10), (0, 10)),
            Tile(made, (10, 0), (20, 0), (20, 4), (10, 4)),
            Tile(made, (10, 4), (20, 4), (20.05, 4), (20, 10), (10, 10)),
            Tile(made, (30, 0), (30.05, 0), (30.05, 0.05), (30, 0.05)),
            SphereFace(made),
        ];

        // The general sweep gives a solid for the wire and the face. IsHole casts both without a check, so it may return a value or end the process.
        public static void HoleOfAPlate(List<IDisposable> made)
        {
            TopoDS_Face plate = Tile(made, (0, 0), (10, 0), (10, 10), (0, 10));
            if (BOPTools_AlgoTools.IsHole(Outline(0, made, (0, 0), (10, 0), (10, 10), (0, 10)), plate))
                throw new InvalidOperationException("The border of the plate is a hole.");
            if (!BOPTools_AlgoTools.IsHole(Outline(0, made, (4, 4), (4, 6), (6, 6), (6, 4)), plate))
                throw new InvalidOperationException("The wire of the opposite direction is not a hole.");
        }

        public static void SewnTiles(List<IDisposable> made)
        {
            var sewing = Keep(Handle_BRepBuilderAPI_Sewing.Create(0.2, false, true, true), made);
            sewing.SetMinTolerance(0.1);
            foreach (TopoDS_Face tile in Tiles(made)) sewing.Add(tile);
            sewing.Perform();
            int bound = 0;
            for (int i = 1; i <= sewing.NbContigousEdges(); i++)
                foreach (TopoDS_Edge part in Parts(Keep(sewing.ContigousEdgeCouple(i), made), made))
                    if (sewing.IsSectionBound(part)) { Keep(sewing.SectionToBoundary(part), made); bound++; }
            for (int i = 1; i <= sewing.NbDeletedFaces(); i++) Keep(sewing.DeletedFace(i), made);
            for (int i = 1; i <= sewing.NbDegeneratedShapes(); i++) Keep(sewing.DegeneratedShape(i), made);
            Require.True(bound > 0 && sewing.NbDeletedFaces() > 0 && sewing.NbDegeneratedShapes() > 0,
                $"Contiguous {sewing.NbContigousEdges()}, free {sewing.NbFreeEdges()}, multiple {sewing.NbMultipleEdges()}, sections {bound}, deleted faces {sewing.NbDeletedFaces()}, degenerated {sewing.NbDegeneratedShapes()}.");
        }

        private static IEnumerable<TopoDS_Edge> Parts(NCollection_List_TopoDS_Shape list, List<IDisposable> made)
        {
            while (list.Size() > 0)
            {
                yield return Keep(TopoDSFunctions.Edge(Keep(list.First(), made)), made);
                list.RemoveFirst();
            }
        }

        public static void ContiguousTiles(List<IDisposable> made)
        {
            TopoDS_Face[] tiles = Tiles(made);
            var builder = Keep(new BRep_Builder(), made); // The small tile is smaller than the tolerance of its corners.
            for (int i = 0; i < 4; i++) builder.UpdateVertex(TopoDSFunctions.Vertex(Part(tiles[4], TopAbs_ShapeEnum.TopAbs_VERTEX, i, made)), 0.15);
            BRepOffsetAPI_FindContigousEdges Finder(bool sewn)
            {
                var finder = Keep(new BRepOffsetAPI_FindContigousEdges(0.2, sewn), made);
                foreach (TopoDS_Face tile in tiles) finder.Add(tile);
                finder.Perform();
                return finder;
            }
            BRepOffsetAPI_FindContigousEdges apart = Finder(false), joined = Finder(true);
            int bound = 0, modified = 0;
            for (int i = 1; i <= apart.NbContigousEdges(); i++)
                foreach (TopoDS_Edge part in Parts(Keep(apart.ContigousEdgeCouple(i), made), made))
                    try { Keep(apart.SectionToBoundary(part), made); bound++; } catch (Exception) { } // Only a part of a longer border has one.
            foreach (TopoDS_Face tile in tiles)
                if (joined.IsModified(tile)) { Keep(joined.Modified(tile), made); modified++; }
            for (int i = 1; i <= joined.NbDegeneratedShapes(); i++) Keep(joined.DegeneratedShape(i), made);
            Require.True(bound > 0 && modified > 0 && joined.NbDegeneratedShapes() > 0, $"Sections {bound}, modified {modified}, degenerated {joined.NbDegeneratedShapes()}.");
        }

        private static TopoDS_Face SketchAt(double z, List<IDisposable> made) =>
            Keep(Keep(new BRepBuilderAPI_MakeFace(Outline(z, made, (4, 4), (6, 4), (6, 6), (4, 6)), true), made).Face(), made);

        private static TopoDS_Face Level(double z, List<IDisposable> made) =>
            Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, z, made), Up(made)), made), -50, 50, -50, 50), made).Face(), made);

        public static void DeletedFacesOfASlot(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            var slot = Keep(new BRepFeat_MakeLinearForm(box, SlotWire(made), SlotPlane(made), Keep(new gp_Vec(0, 2, 0), made), Keep(new gp_Vec(0, -2, 0), made), 1, true), made);
            slot.Perform();
            BRepFeat_RibSlot shared = slot;
            shared.IsDeleted(BoxFace(0, made));
        }

        private static TopoDS_Face Shifted(TopoDS_Face face, double by, List<IDisposable> made) =>
            Keep(Keep(new BRepOffset_Offset(face, by, Keep(new NCollection_DataMap_TopoDS_Shape_TopoDS_Shape_TopTools_ShapeMapHasher(), made)), made).Face(), made);

        public static void MeetingOfOffsetFaces(List<IDisposable> made)
        {
            var images = Keep(new BRepAlgo_Image(), made);
            TopoDS_Face first = BoxFace(0, made), second = BoxFace(2, made);
            TopoDS_Face firstImage = Shifted(first, 1, made), secondImage = Shifted(second, 1, made);
            images.SetRoot(first);
            images.SetRoot(second);
            images.Bind(first, firstImage);
            images.Bind(second, secondImage);
            var meeting = Keep(new BRepOffset_Inter3d(Keep(Handle_BRepAlgo_AsDes.Create(), made), TopAbs_State.TopAbs_OUT, 1e-6), made);
            meeting.FaceInter(firstImage, secondImage, images);
        }

        private static TopoDS_Wire Across(List<IDisposable> made) // Over the top face of the form box (10 x 20 x 30), between two of its borders.
            => Keep(Keep(new BRepBuilderAPI_MakeWire(StraightEdge(P(0, 10, 30, made), P(10, 10, 30, made), made)), made).Wire(), made);

        public static void LawsOfADraft(List<IDisposable> made)
        {
            var law = Keep(Handle_GeomFill_LocationDraft.Create(Up(made), 0.1), made);
            var laws = Keep(Handle_BRepFill_DraftLaw.Create(Outline(0, made, (0, 0), (10, 0), (10, 10), (0, 10)), law), made);
            laws.TransformInG0Law();
            laws.CleanLaw(0.01);
        }

        public static void CompatibleLawsOfADraft(List<IDisposable> made)
        {
            var law = Keep(Handle_GeomFill_LocationDraft.Create(Up(made), 0.1), made);
            var laws = Keep(Handle_BRepFill_DraftLaw.Create(Outline(0, made, (0, 0), (10, 0), (10, 10), (0, 10)), law), made);
            laws.TransformInCompatibleLaw(0.01);
        }

        public static void PlaceOnADraft(List<IDisposable> made)
        {
            var law = Keep(Handle_GeomFill_LocationDraft.Create(Up(made), 0.1), made);
            var laws = Keep(Handle_BRepFill_DraftLaw.Create(Outline(0, made, (0, 0), (10, 0), (10, 10), (0, 10)), law), made);
            laws.D0(0.5, Outline(0, made, (0, 0), (1, 0), (1, 1)));
        }

        public static void OpenBorderOfAFace(List<IDisposable> made) // Three borders of a square only.
        {
            var builder = Keep(new BRep_Builder(), made);
            TopoDS_Face face = Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Up(made)), made)), made).Face(), made);
            var open = Keep(new BRepBuilderAPI_MakePolygon(P(0, 0, 0, made), P(10, 0, 0, made), P(10, 10, 0, made), P(0, 10, 0, made)), made);
            builder.Add(face, Keep(open.Wire(), made));
            var bounds = Keep(new ShapeAnalysis_FreeBoundsProperties(ShapeOf(made, face)), made);
            bounds.Perform();
            Require.True(bounds.NbOpenFreeBounds() > 0, "The border is open.");
            Keep(bounds.OpenFreeBound(1), made);
        }

        private static TopoDS_Shape ShapeOf(List<IDisposable> made, params TopoDS_Shape[] parts)
        {
            var builder = Keep(new BRep_Builder(), made);
            var compound = Keep(new TopoDS_Compound(), made);
            builder.MakeCompound(compound);
            foreach (TopoDS_Shape part in parts) builder.Add(compound, part);
            return compound;
        }

        public static void TangentCircleFunction(List<IDisposable> made)
        {
            var function = Keep(new Geom2dGcc_FunctionTanCuCuOnCu(FlatCurve(FlatCircle(-5, 0, 2, made), made), FlatCurve(FlatCircle(5, 0, 2, made), made), FlatCurve(FlatCircle(0, 0, 4, made), made), 1), made);
            var at = Keep(new math_VectorBase_double_(1, 4, 1.0), made);
            var values = Keep(new math_VectorBase_double_(1, 4, 0.0), made);
            var slopes = Keep(new math_Matrix(1, 4, 1, 4, 0.0), made);
            function.Value(at, values);
            function.Derivatives(at, slopes);
            function.Values(at, values, slopes);
        }
    }
}
