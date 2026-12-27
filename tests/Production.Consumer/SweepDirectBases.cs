using OCCT;

// Ninth batch: calls that need a list iterator, a base class or an array of the polyhedra (D190, D192).
internal static partial class SweepCases
{
    private static partial class Direct
    {
        public static void VerticesOfAnEdge(List<IDisposable> made)
        {
            int crossings = 0;
            EdgeTool(made).InitVertices();
            var list = Keep(new HLRBRep_VertexList(EdgeTool(made), Keep(NCollection_TListIterator_HLRAlgo_Interference_.Create(Crossings(made)), made)), made);
            for (; list.More(); list.Next())
                if (list.IsInterference()) { list.Transition(); list.BoundaryTransition(); crossings++; }
            Require.True(crossings > 0, "The edge has a crossing.");
        }

        public static void PartsOfAnEdge(List<IDisposable> made)
        {
            int vertices = 0;
            foreach (TopAbs_State state in new[] { TopAbs_State.TopAbs_IN, TopAbs_State.TopAbs_OUT, TopAbs_State.TopAbs_ON })
            {
                EdgeTool(made).InitVertices();
                var list = Keep(new HLRBRep_VertexList(EdgeTool(made), Keep(NCollection_TListIterator_HLRAlgo_Interference_.Create(Crossings(made)), made)), made);
                var builder = Keep(new HLRBRep_EdgeBuilder(list), made);
                builder.Builds(state);
                for (int i = 0; i < 10 && builder.MoreVertices(); i++, builder.NextVertex())
                {
                    Keep(builder.Current(), made);
                    builder.IsBoundary();
                    builder.IsInterference();
                    vertices++;
                }
            }
            Require.True(vertices > 0, "A part of the edge has a vertex.");
        }

        public static void LoopsTakenFromAList(List<IDisposable> made) // The iterator stands on the element that goes.
        {
            var area = Keep(new TopOpeBRepBuild_AreaBuilder(), made);
            var line = Keep(new TopOpeBRepBuild_Area1dBuilder(), made);
            var list = Keep(new NCollection_List_opencascade__handle_TopOpeBRepBuild_Loop(), made);
            for (int i = 0; i < 4; i++) list.Append(EdgeLoop(i, made));
            NCollection_TListIterator_opencascade_handle_TopOpeBRepBuild_Loop__ First() => Keep(NCollection_TListIterator_opencascade_handle_TopOpeBRepBuild_Loop__.Create(list), made);
            area.REM_Loop_FROM_LISTOFLoop(First(), list);
            area.REM_Loop_FROM_LISTOFLoop(First(), list, 0);
            line.REM_Loop_FROM_LISTOFLoop(First(), list);
            line.REM_Loop_FROM_LISTOFLoop(First(), list, 0);
            Require.True(list.IsEmpty(), "All four loops are gone.");
        }

        public static void TreeOfAFlatSet(List<IDisposable> made)
        {
            var boxes = Keep(Handle_BVH_BoxSet_double_2_.Create(), made);
            for (int i = 0; i < 8; i++)
                boxes.Add(i, Keep(new BVH_Box_double_2_(Keep(new NCollection_Vec2_double_(i, 0), made), Keep(new NCollection_Vec2_double_(i + 0.5, 1), made)), made));
            var set = Keep(Keep(boxes.AsBVH_PrimitiveSet_double_2_(), made).AsBVH_Set_double_2_(), made);
            var tree = Keep(Handle_BVH_Tree_double_2_.Create(), made);
            Keep(boxes.Builder(), made).Build(set, tree, Keep(boxes.Box(), made));
            Require.True(tree.Length() > 1, "The tree has nodes.");
        }

        public static void ShiftedMesh(List<IDisposable> made) // Points of a surface moved along its normals, and triangles cut in two.
        {
            Handle_Adaptor3d_Surface ball = PatchSurface("sphere", made);
            var mesh = Keep(new IntPolyh_MaillageAffinage(PatchSurface("plane", made), 6, 6, ball, 6, 6, 0), made);
            mesh.FillArrayOfPnt(2);
            mesh.FillArrayOfTriangles(2);
            mesh.FillArrayOfEdges(2);
            var along = Keep(new NCollection_Array1_double(1, 6), made);
            var across = Keep(new NCollection_Array1_double(1, 6), made);
            for (int i = 1; i <= 6; i++)
            {
                along.SetValue(i, ball.FirstUParameter() + (ball.LastUParameter() - ball.FirstUParameter()) * (i - 1) / 5);
                across.SetValue(i, ball.FirstVParameter() + (ball.LastVParameter() - ball.FirstVParameter()) * (i - 1) / 5);
            }
            var normals = Keep(new IntPolyh_Array_IntPolyh_PointNormal_(36, 8), made);
            IntPolyh_Tools.FillArrayOfPointNormal(ball, along, across, normals);
            Require.True(normals.NbItems() == 36, $"The surface has {normals.NbItems()} points.");
            mesh.FillArrayOfPnt(2, true, normals, along, across, 0.1);

            var points = Keep(mesh.GetArrayOfPoints(2), made);
            var edges = Keep(mesh.GetArrayOfEdges(2), made);
            var triangles = Keep(mesh.GetArrayOfTriangles(2), made);
            int before = triangles.NbItems();
            Keep(triangles.Value(0), made).MiddleRefinement(0, ball, points, triangles, edges);
            Require.True(triangles.NbItems() > before, "The triangle is cut.");
            before = triangles.NbItems();
            Keep(triangles.Value(3), made).MultipleMiddleRefinement(0.01, Keep(mesh.GetBox(2), made), 3, ball, points, triangles, edges);
            Require.True(triangles.NbItems() > before, "The triangles are cut.");
        }
    }
}
