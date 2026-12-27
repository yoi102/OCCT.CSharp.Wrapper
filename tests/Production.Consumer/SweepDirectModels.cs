using OCCT;

// Ninth batch: curves, surfaces and modelling tools that need one exact situation.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        // ---- Intersections and elementary geometry

        public static void NextCurvesOfTwoQuadrics(List<IDisposable> made) // Curves follow each other only when their ends agree to 1e-10, which rounding decides: cones are tried until two do.
        {
            gp_Ax3 Frame(double x, double nx, double nz) => Keep(new gp_Ax3(P(x, 0, 0, made), Keep(new gp_Dir(nx, 0, nz), made)), made);
            bool next = false, previous = false, opposite = false;
            for (int size = 1; size <= 60 && !(next && previous); size++)
                for (int k = 1; k < 6; k++)
                {
                    var cylinder = Keep(new IntAna_Quadric(Keep(new gp_Cylinder(Frame(0.5, 1, 0.3 * k), 2), made)), made);
                    var crossing = Keep(new IntAna_IntQuadQuad(Keep(new gp_Cone(Frame(0, 0, 1), 0.13 * k, 0.37 * size), made), cylinder, 1e-6), made);
                    for (int i = 1; crossing.IsDone() && !crossing.IdenticalElements() && i <= crossing.NbCurve(); i++)
                    {
                        if (crossing.HasNextCurve(i)) { crossing.NextCurve(i, ref opposite); next = true; }
                        if (crossing.HasPreviousCurve(i)) { crossing.PreviousCurve(i, ref opposite); previous = true; }
                    }
                }
            Require.True(next && previous, $"Curves that follow others: {next}, {previous}.");
        }

        public static void CircleOnAnAxis(List<IDisposable> made) // An edge on the axis of a circle: the ball's path of radius 0.
        {
            TopoDS_Edge round = Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(Keep(new gp_Ax2(P(0, 0, 0, made), Up(made)), made), 3), made)), made).Edge(), made);
            TopoDS_Edge axis = Keep(Keep(new BRepBuilderAPI_MakeEdge(P(0, 0, 0, made), P(0, 0, 5, made)), made).Edge(), made);
            Keep(Keep(Handle_BiTgte_CurveOnEdge.Create(round, axis), made).Circle(), made);
        }

        public static void ProductOfASurface(List<IDisposable> made)
        {
            var knots = Reals(made, 0, 1);
            NCollection_Array1_int ends = Keep(new NCollection_Array1_int(1, 2), made);
            ends.SetValue(1, 2);
            ends.SetValue(2, 2);
            var poles = Keep(new NCollection_Array2_gp_Pnt(1, 2, 1, 2), made);
            var weights = Keep(new NCollection_Array2_double(1, 2, 1, 2), made);
            for (int i = 1; i <= 2; i++)
                for (int j = 1; j <= 2; j++) { poles.SetValue(i, j, P(i, j, 0, made)); weights.SetValue(i, j, 1); }
            NCollection_Array1_double flat = Reals(made, 0, 0, 1, 1);
            int status = 0;
            BSplSLib.FunctionMultiply((BSplSLib_EvaluatorFunction)Synthesize(typeof(BSplSLib_EvaluatorFunction), made)!,
                1, 1, knots, knots, ends, ends, poles, weights, flat, flat, 1, 1, Keep(new NCollection_Array2_gp_Pnt(1, 2, 1, 2), made), Keep(new NCollection_Array2_double(1, 2, 1, 2), made), ref status);
        }

        public static void OpenedSurface(List<IDisposable> made) // A periodic surface of degree 1 with three poles around.
        {
            NCollection_Array1_double knots = Reals(made, 0, 1, 2, 3);
            NCollection_Array1_int ones = Keep(new NCollection_Array1_int(1, 4), made);
            for (int i = 1; i <= 4; i++) ones.SetValue(i, 1);
            var poles = Keep(new NCollection_Array2_gp_Pnt(1, 3, 1, 2), made);
            var weights = Keep(new NCollection_Array2_double(1, 3, 1, 2), made);
            for (int i = 1; i <= 3; i++)
                for (int j = 1; j <= 2; j++) { poles.SetValue(i, j, P(i == 2 ? 1 : 0, i == 3 ? 1 : 0, j, made)); weights.SetValue(i, j, 1); }
            int count = 0, length = 0;
            BSplCLib.PrepareUnperiodize(1, ones, ref count, ref length);
            BSplSLib.Unperiodize(true, 1, ones, knots, poles, weights, Keep(new NCollection_Array1_int(1, count), made), Keep(new NCollection_Array1_double(1, count), made),
                Keep(new NCollection_Array2_gp_Pnt(1, length, 1, 2), made), Keep(new NCollection_Array2_double(1, length, 1, 2), made));
        }

        public static void ReplacedTriangle(List<IDisposable> made)
        {
            var mesh = Keep(Handle_Poly_CoherentTriangulation.Create(), made);
            int[] corners = [.. new[] { (0.0, 0.0), (1, 0), (0, 1), (1, 1) }.Select(at => mesh.SetNode(Keep(new gp_XYZ(at.Item1, at.Item2, 0), made)))];
            mesh.AddTriangle(corners[0], corners[1], corners[2]);
            Require.True(mesh.ReplaceNodes(Keep(mesh.Triangle(0), made), corners[1], corners[3], corners[2]), "The triangle is replaced.");
        }

        // ---- Medial axis, shape healing, splits

        public static void GraphOfASquare(List<IDisposable> made)
        {
            MAT2d_Tool2d tool = Keep(new MAT2d_Tool2d(), made);
            tool.Sense(MAT_Side.MAT_Left);
            tool.InitItems(Circuit(true, made));
            var axis = Keep(new MAT2d_Mat2d(), made);
            axis.CreateMat(tool);
            var roots = Keep(Handle_MAT_ListOfBisector.Create(), made);
            for (axis.Init(); axis.More(); axis.Next()) roots.BackAdd(Keep(axis.Bisector(), made));
            Keep(Handle_MAT_Graph.Create(), made).Perform(axis.SemiInfinite(), roots, tool.NumberOfItems(), axis.NumberOfBisectors());
        }

        public static void RecordedModifier(List<IDisposable> made)
        {
            TopoDS_Shape box = OperationBox(false, made);
            var modifier = Keep(new BRepTools_Modifier(box), made);
            var move = Keep(new gp_Trsf(), made);
            move.SetScale(P(0, 0, 0, made), 2);
            var change = Keep(Handle_BRepTools_TrsfModification.Create(move), made);
            modifier.Perform(Keep(change.AsBRepTools_Modification(), made));
            Require.True(modifier.IsDone(), "The box is scaled.");
            var context = Keep(Handle_ShapeProcess_ShapeContext.Create(box, "wrapper", "wrapper"), made);
            context.RecordModification(box, modifier);
            Keep(Handle_ShapeProcess_ShapeContext.Create(box, "wrapper", "wrapper"), made).RecordModification(box, modifier, Keep(Handle_ShapeExtend_MsgRegistrator.Create(), made));
        }

        public static void EdgeOfARevolvedForm(List<IDisposable> made)
        {
            TopoDS_Shape box = OperationBox(false, made);
            TopoDS_Face face = TopoDSFunctions.Face(Part(box, TopAbs_ShapeEnum.TopAbs_FACE, 0, made));
            var form = Keep(new BRepFeat_MakeRevolutionForm(), made);
            bool sliding = false;
            TopoDS_Wire wire = Keep(Keep(new BRepBuilderAPI_MakeWire(Keep(Keep(new BRepBuilderAPI_MakeEdge(P(5, -5, 10, made), P(10, -5, 5, made)), made).Edge(), made)), made).Wire(), made);
            var plane = Keep(Handle_Geom_Plane.Create(P(0, -5, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made);
            try { form.Init(box, wire, plane, Keep(new gp_Ax1(P(0, 0, 0, made), Up(made)), made), 1, 1, 1, ref sliding); } catch (Exception) { } // It stores the base first.
            form.Add(EdgeOf(face, made), face);
        }

        private static Handle_Adaptor3d_Surface PlaneAt(double nx, double ny, double nz, List<IDisposable> made)
        {
            var plane = Keep(Handle_Geom_Plane.Create(P(0, 0, 0, made), Keep(new gp_Dir(nx, ny, nz), made)), made);
            return Keep(Keep(Handle_GeomAdaptor_Surface.Create(Keep(plane.AsGeom_Surface(), made)), made).AsAdaptor3d_Surface(), made);
        }

        public static void CornerOfThreePlanes(List<IDisposable> made)
        {
            TopAbs_Orientation[] sides = [TopAbs_Orientation.TopAbs_FORWARD, TopAbs_Orientation.TopAbs_REVERSED];
            Until(Enumerable.Range(0, 16).Select(i => (Action)(() => Require.True(
                ChFiKPart_ComputeData.ComputeCorner(Keep(new TopOpeBRepDS_DataStructure(), made), Keep(Handle_ChFiDS_SurfData.Create(), made),
                    PlaneAt(0, 0, 1, made), PlaneAt(1, 0, 0, made), PlaneAt(1, 1, 0, made), sides[i & 1], sides[(i >> 1) & 1], sides[(i >> 2) & 1], sides[(i >> 3) & 1], 1), "The corner is made."))));
        }

        public static void TorusAtACorner(List<IDisposable> made) // Between a plane and a cylinder of radius 5 around its normal.
        {
            TopAbs_Orientation[] sides = [TopAbs_Orientation.TopAbs_FORWARD, TopAbs_Orientation.TopAbs_REVERSED];
            Handle_Adaptor3d_Surface round = Adapt(KindSurface("cylinder", made), 2 * Math.PI, 10, made);
            Until(Enumerable.Range(0, 16).Select(i => (Action)(() => Require.True(
                ChFiKPart_ComputeData.ComputeCorner(Keep(new TopOpeBRepDS_DataStructure(), made), Keep(Handle_ChFiDS_SurfData.Create(), made),
                    PlaneAt(0, 0, 1, made), round, sides[i & 1], sides[(i >> 1) & 1], sides[(i >> 2) & 1], sides[(i >> 3) & 1], 1, 4,
                    Q(4, 0, made), Q(0, 4, made), Q(0, 1, made), Q(Math.PI / 2, 1, made)), "The corner is made."))));
        }

        public static void CurveWalksOnASurface(List<IDisposable> made) // A ball between a straight edge and a plane.
        {
            Handle_Adaptor3d_Surface plane = PatchSurface("plane", made);
            Handle_Adaptor3d_Curve Line(double y, double z)
            {
                var line = Keep(Handle_Geom_Line.Create(P(0, y, z, made), Keep(new gp_Dir(1, 0, 0), made)), made);
                return Keep(Keep(Handle_GeomAdaptor_Curve.Create(Keep(line.AsGeom_Curve(), made), 0, 10), made).AsAdaptor3d_Curve(), made);
            }
            Handle_Adaptor3d_Curve border = Line(0, 1), guide = Line(0, 0);
            Until(new[] { 1, 2, 3, 4 }.SelectMany(choice => new[] { 1.0, -1.0 }.Select(side => (Action)(() =>
            {
                var function = Keep(new BlendFunc_CSConstRad(plane, border, guide), made);
                function.Set(2, choice);
                // The ball of radius 2 touches z = 0 and passes through the line: its centre is at height 2.
                double foot = side * Math.Sqrt(3);
                var walk = Keep(new BRepBlend_CSWalking(border, plane, Domain(plane, made)), made);
                math_VectorBase_double_ start = Vector(made, 0, foot, 0);
                walk.Perform(function, 0, 10, 1, 1e-4, 1e-4, start, 0.1);
                walk.Complete(function, 0);
                walk.Perform(function, 0, 10, 1, 1e-4, 1e-4, start, 0.1, true);
            }))));
        }
    }
}
