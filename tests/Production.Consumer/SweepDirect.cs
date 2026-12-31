using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

// Step 13 of the sweep, ninth batch. The other steps choose a member and then make its object and its arguments one by one. The members here
// need a whole piece of work first (a solution with several curves, two objects that belong together, a file on disk). Each method of Direct
// is one target: ordinary code of a user of the packages that calls such members. The trace of the target shows which of them came back.
internal static partial class SweepCases
{
    private const string DirectLine = "direct"; // The first column of workflows.txt for a target of this file.

    private static IEnumerable<MethodInfo> DirectCalls =>
        typeof(Direct).GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly).OrderBy(m => m.Name, StringComparer.Ordinal);

    private static gp_Pnt2d Q(double x, double y, List<IDisposable> made) => Keep(new gp_Pnt2d(x, y), made);

    private static gp_Ax2d FlatAxis(double x, double y, List<IDisposable> made) => Keep(new gp_Ax2d(Q(x, y, made), Keep(new gp_Dir2d(1, 0), made)), made);

    private static gp_Circ2d FlatCircle(double x, double y, double radius, List<IDisposable> made) => Keep(new gp_Circ2d(FlatAxis(x, y, made), radius), made);

    private static Handle_Geom2dAdaptor_Curve FlatCurve(gp_Circ2d circle, List<IDisposable> made)
    {
        Handle_Geom2d_Circle curve = Keep(Handle_Geom2d_Circle.Create(circle), made);
        return Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(curve.AsGeom2d_Curve(), made)), made);
    }

    private static TopoDS_Shape Block(double x, double size, List<IDisposable> made) =>
        Keep(Keep(new BRepPrimAPI_MakeBox(P(x, 0, 0, made), size, size, size), made).Shape(), made);

    // Memory of the caller that OCCT reads as char **: the strings, and then the addresses.
    private static nint Words(params string[] words)
    {
        nint memory = Marshal.AllocHGlobal(words.Length * IntPtr.Size);
        nint[] texts = [.. words.Select(Marshal.StringToHGlobalAnsi)];
        Marshal.Copy(texts, 0, memory, texts.Length);
        sceneCleanup!.Add(() => { foreach (nint text in texts) Marshal.FreeHGlobal(text); Marshal.FreeHGlobal(memory); });
        return memory;
    }

    private static partial class Direct
    {
        // ---- Approximation and evaluators

        public static void ApproximationOfThreeSpaces(List<IDisposable> made)
        {
            var function = Keep(new AdvApproxEvaluator((range, t, derivative, result) =>
            {
                for (int i = 0; i < result.Length; i++) result[i] = derivative switch { 0 => Math.Sin(t + i), 1 => Math.Cos(t + i), _ => -Math.Sin(t + i) };
                return 0;
            }), made);
            var solution = Keep(new AdvApprox_ApproxAFunction(1, 1, 1, HeldReals(made, 1e-5), HeldReals(made, 1e-5), HeldReals(made, 1e-5), 0, 1, GeomAbs_Shape.GeomAbs_C1, 8, 16, function), made);
            int count = solution.NbPoles();
            solution.Poles1d(1, Reals(made, new double[count]));
            var flat = Keep(new NCollection_Array1_gp_Pnt2d(1, count), made);
            solution.Poles2d(1, flat);
            Require.True(Math.Abs(Keep(flat.Value(1), made).X() - Math.Sin(1)) < 1e-3, "The first pole of the plane curve is its start.");
        }

        public static void EvaluateOneParameter(List<IDisposable> made)
        {
            var function = Keep(new AdvApproxEvaluator((range, t, derivative, result) => { result.Fill(2 * t); return 0; }), made);
            double[] result = new double[3];
            function.Evaluate([3], [0, 1], [0.25], [0], result, new int[1]);
            Require.True(result[2] == 0.5, "The delegate gave the result.");
            function.OperatorCall([3], [0, 1], [0.5], [0], result, new int[1]);
            Require.True(result[2] == 1, "The delegate gave the result of the operator.");
        }

        public static void EvaluateTwoParameters(List<IDisposable> made)
        {
            var function = Keep(new AdvApp2VarEvaluator((u, v, favorIso, constant, parameters, du, dv, result) => { result.Fill(constant); return 0; }), made);
            double[] result = new double[3];
            function.Evaluate([3], [0, 1], [0, 1], [1], [0.25], [1], [0.5], [0], [0], result, new int[1]);
            Require.True(result[2] == 0.25, "The delegate gave the result.");
            function.OperatorCall([3], [0, 1], [0, 1], [1], [0.75], [1], [0.5], [0], [0], result, new int[1]);
            Require.True(result[2] == 0.75, "The delegate gave the result of the operator.");
        }

        public static void EvaluateCurveFactor(List<IDisposable> made)
        {
            var function = Keep(new BSplCurveEvaluator((int derivative, ReadOnlySpan<double> range, double t, out double value) => { value = 3 * t; return 0; }), made);
            double result = 0;
            int error = 0;
            function.Evaluate(0, [0, 1], 0.5, ref result, ref error);
            Require.True(result == 1.5, "The delegate gave the result.");
            function.OperatorCall(0, [0, 1], 1, ref result, ref error);
            Require.True(result == 3, "The delegate gave the result of the operator.");
        }

        // ---- Plane curves

        public static void FlatSegmentsInCommon(List<IDisposable> made)
        {
            var crossing = Keep(new Geom2dAPI_InterCurveCurve(FlatSegment(0, 0, made), FlatSegment(0, 0, made), 1e-6), made);
            Geom2dInt_GInter lines = Keep(crossing.Intersector(), made);
            Require.True(lines.NbSegments() > 0, "The curve lies on itself.");
            Keep(lines.Segment(1), made);
        }

        private static Geom2dGcc_QCurve Outside(double x, List<IDisposable> made) => Keep(new Geom2dGcc_QCurve(FlatCurve(FlatCircle(x, 0, 2, made), made), GccEnt_Position.GccEnt_outside), made);

        public static void CircleTangentToTwoCurvesOnCurve(List<IDisposable> made)
        {
            var first = Keep(new Geom2dGcc_QualifiedCurve(FlatCurve(FlatCircle(-5, 0, 2, made), made), GccEnt_Position.GccEnt_unqualified), made);
            var second = Keep(new Geom2dGcc_QualifiedCurve(FlatCurve(FlatCircle(5, 0, 2, made), made), GccEnt_Position.GccEnt_unqualified), made);
            Keep(new Geom2dGcc_Circ2d2TanOn(first, second, FlatCurve(FlatCircle(0, 0, 4, made), made), 1e-6, 0.9, 2.2, 1.57), made);
        }

        public static void ExtremaOfCircleAndEllipse(List<IDisposable> made)
        {
            var ellipse = Keep(new gp_Elips2d(FlatAxis(0, 0, made), 5, 3), made);
            Keep(new Extrema_ExtElC2d(FlatCircle(10, 1, 2, made), ellipse), made);
        }

        public static void BisectorOfEdges(List<IDisposable> made)
        {
            var bisector = Keep(Handle_MAT_Bisector.Create(), made);
            var first = Keep(Handle_MAT_Edge.Create(), made);
            var second = Keep(Handle_MAT_Edge.Create(), made);
            first.EdgeNumber(1);
            second.EdgeNumber(2);
            bisector.FirstEdge(first);
            bisector.SecondEdge(second);
            bisector.Dump(1, 0);
        }

        // ---- Surfaces

        public static void CurvesOfTwoQuadrics(List<IDisposable> made)
        {
            var cylinder = Keep(new gp_Cylinder(Keep(new gp_Ax3(P(0, 0, 0, made), Up(made)), made), 2), made);
            var ball = Keep(new IntAna_Quadric(Keep(new gp_Sphere(Keep(new gp_Ax3(P(1, 0, 0, made), Up(made)), made), 2), made)), made);
            var crossing = Keep(new IntAna_IntQuadQuad(cylinder, ball, 1e-6), made);
            bool opposite = false;
            for (int i = 1; i <= crossing.NbCurve(); i++)
            {
                if (crossing.HasNextCurve(i)) crossing.NextCurve(i, ref opposite);
                if (crossing.HasPreviousCurve(i)) crossing.PreviousCurve(i, ref opposite);
            }
        }

        public static void BoxOfTheHierarchy(List<IDisposable> made)
        {
            var viewer = S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made);
            var structure = Keep(Handle_OpenGl_Structure.Create(Keep(viewer.StructureManager(), made)), made);
            Keep(Keep(structure.AsGraphic3d_CStructure(), made).BoundingBox(), made);
        }

        public static void BitsOfTriangles(List<IDisposable> made)
        {
            var bits = Keep(new IntPatch_PrmPrmIntersection_T3Bits(128), made);
            var crossing = Keep(new IntPatch_PrmPrmIntersection(), made);
            crossing.Remplit(1, 2, 3, bits);
            crossing.RemplitLin(1, 1, 1, 5, 5, 5, bits);
            crossing.RemplitTri(1, 1, 1, 5, 1, 1, 1, 5, 1, bits);
        }

        public static void ModelOfAMesh(List<IDisposable> made)
        {
            Handle_Poly_Triangulation mesh = Keep(Handle_Poly_Triangulation.Create(3, 1, false, true), made);
            mesh.SetNode(1, P(0, 0, 0, made));
            mesh.SetNode(2, P(1, 0, 0, made));
            mesh.SetNode(3, P(0, 1, 0, made));
            mesh.SetTriangle(1, Keep(new Poly_Triangle(1, 2, 3), made));
            var attribute = Keep(Handle_TDataXtd_Triangulation.Set(NewLabel(made), mesh), made);
            attribute.SetNormal(1, Up(made));
            Require.True(Keep(attribute.Normal(1), made).Z() > 0.99, "The normal was stored.");
        }

        // ---- Documents

        public static void LinksOfADocument(List<IDisposable> made)
        {
            Handle_TDocStd_Document document = Keep(Handle_TDocStd_Document.Create(Keep(new TCollection_ExtendedString("BinOcaf"), made)), made);
            TDF_Label root = Keep(document.Main(), made);
            Keep(Handle_TDocStd_XLink.Set(Keep(root.FindChild(901), made)), made);
            Keep(Handle_TDocStd_XLink.Set(Keep(root.FindChild(902), made)), made);
            var links = Keep(TDocStd_XLinkIterator.Create(document), made);
            for (; links.More(); links.Next()) { }
        }

        public static void NameOfAStoredDocument(List<IDisposable> made)
        {
            var application = Keep(Handle_TDocStd_Application.Create(), made);
            BinDrivers.DefineFormat(application);
            Handle_TDocStd_Document document = Keep(Handle_TDocStd_Document.Create(Keep(new TCollection_ExtendedString("BinOcaf"), made)), made);
            application.NewDocument(Keep(new TCollection_ExtendedString("BinOcaf"), made), document);
            application.SaveAs(document, Keep(new TCollection_ExtendedString(Path.GetFullPath("stored.cbf")), made));
            Keep(document.Name(0), made);
            Keep(Keep(document.AsCDM_Document(), made).Name(0), made);
            application.Close(document);
        }

        // ---- Draw, with memory of the caller

        public static void ColorsFromWords(List<IDisposable> made)
        {
            nint words = Words("RED", "0.5");
            Require.True(ViewerTest.ParseColor(1, words, Keep(new Quantity_Color(), made)) == 1, "One word names the colour.");
            ViewerTest.ParseColor(2, words, Keep(new Quantity_ColorRGBA(), made));
        }

        public static void StatusesOfSewing(List<IDisposable> made)
        {
            var sewing = Keep(Handle_BRepBuilderAPI_FastSewing.Create(1e-6), made);
            sewing.Add(Block(0, 1, made));
            sewing.Perform();
            sewing.GetStatuses(0);
        }

        public static void EqualIterators(List<IDisposable> made)
        {
            var text = Keep(new NCollection_UtfIterator_char_(Keep(Utf8Symbol.Intern("sweep"), made)), made);
            Require.True(text.OperatorEqual(text), "An iterator equals itself.");
        }
    }
}
