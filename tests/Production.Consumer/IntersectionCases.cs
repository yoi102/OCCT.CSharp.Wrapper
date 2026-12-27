using OCCT;

internal static class IntersectionCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("curve-intersector-copy-keeps-native-result-state", Intersector);
        yield return ("polyhedron-arrays-without-their-dump", Polyhedra);
    }

    // D192: IntPolyh_Array<T>::Dump does not compile for these three types, which once left out every member of the class.
    private static void Polyhedra()
    {
        using var edges = new IntPolyh_Array_IntPolyh_Edge_(3, 2);
        Require.True(edges.GetN() == 3 && edges.NbItems() == 0, "A new array has other sizes.");
        for (int i = 0; i < 3; i++) edges.IncrementNbItems();
        Require.True(edges.GetN() == 5 && edges.NbItems() == 3, $"The array holds {edges.NbItems()} of {edges.GetN()}.");
        using IntPolyh_Edge edge = edges.Value(4);
        Require.True(edge.FirstPoint() == -1 && edge.SecondTriangle() == -1, "An unused edge has points.");
        using var copy = new IntPolyh_Array_IntPolyh_Edge_();
        copy.Copy(edges);
        edges.Dispose();
        Require.True(copy.GetN() == 5 && copy.NbItems() == 3, "The copy has other sizes.");
        using var triangles = new IntPolyh_Array_IntPolyh_Triangle_(2, 8);
        using var normals = new IntPolyh_Array_IntPolyh_PointNormal_(6, 8);
        triangles.SetNbItems(1);
        using IntPolyh_Triangle triangle = triangles.OperatorIndex(0);
        Require.True(triangles.NbItems() == 1 && normals.GetN() == 6 && triangle.FirstPoint() == -1, "The other arrays have other contents.");
    }

    // W6: IntRes2d_Intersection's copy constructor resets done; the returned
    // value must be an independent copy that still reports the native result.
    private static void Intersector()
    {
        using var origin = new gp_Pnt2d(0, 0);
        using var xAxis = new gp_Dir2d(1, 0);
        using var start = new gp_Pnt2d(2, -3);
        using var yAxis = new gp_Dir2d(0, 1);
        using var first = Handle_Geom2d_Line.Create(origin, xAxis);
        using var second = Handle_Geom2d_Line.Create(start, yAxis);
        using var firstCurve = first.AsGeom2d_Curve();
        using var secondCurve = second.AsGeom2d_Curve();
        using var algorithm = new Geom2dAPI_InterCurveCurve(firstCurve, secondCurve, 1e-7);
        Require.True(algorithm.NbPoints() == 1, "Native curve intersection count changed.");
        using var result = algorithm.Intersector();
        Require.True(result.IsDone(), "Copied intersector lost the native done state.");
        Require.True(result.NbPoints() == 1 && result.NbSegments() == 0, "Copied intersector lost its native results.");
        algorithm.Dispose(); firstCurve.Dispose(); secondCurve.Dispose(); first.Dispose(); second.Dispose();
        using (var point = result.Point(1))
        using (var value = point.Value())
        {
            Require.Near(2, value.X(), 1e-9);
            Require.Near(0, value.Y(), 1e-9);
            Require.Near(2, point.ParamOnFirst(), 1e-9);
            Require.Near(3, point.ParamOnSecond(), 1e-9);
        }
        // The managed copy constructor keeps the original native copy-constructor semantics.
        using var nativeCopy = new Geom2dInt_GInter(result);
        Require.True(!nativeCopy.IsDone(), "Native copy constructor semantics changed.");
        Require.True(result.IsDone(), "Native copy construction changed its source.");
        result.Dispose(); result.Dispose();
        Require.Throws<ObjectDisposedException>(() => result.IsDone());
    }
}
