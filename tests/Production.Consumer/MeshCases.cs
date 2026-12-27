using OCCT;
using OcctSamples;

internal static class MeshCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("poly-triangulation-copy-and-parent-disposal", PolyCopy);
        yield return ("mesh-box-node-index-orientation-volume", BoxMesh);
        yield return ("mesh-location-and-reversed-orientation", LocatedMesh);
        yield return ("mesh-extraction-cancellation-before-native-call", Cancellation);
    }

    private static void PolyCopy()
    {
        using var nodes = new NCollection_Array1_gp_Pnt(1, 3);
        using var a = new gp_Pnt(0, 0, 0);
        using var b = new gp_Pnt(1, 0, 0);
        using var c = new gp_Pnt(0, 1, 0);
        nodes.SetValue(1, a); nodes.SetValue(2, b); nodes.SetValue(3, c);
        using var triangles = new NCollection_Array1_Poly_Triangle(1, 1);
        using var first = new Poly_Triangle(1, 2, 3);
        triangles.SetValue(1, first);
        using var mesh = Handle_Poly_Triangulation.Create(nodes, triangles);
        using var copy = mesh.Copy();
        nodes.Dispose(); triangles.Dispose();
        using var moved = new gp_Pnt(9, 8, 7);
        mesh.SetNode(1, moved);
        using var independent = copy.Node(1);
        Require.Near(0, independent.X());
        mesh.Dispose();
        using var triangle = copy.Triangle(1);
        copy.Dispose();
        int n1 = 0, n2 = 0, n3 = 0;
        triangle.Get(ref n1, ref n2, ref n3);
        Require.True(n1 == 1 && n2 == 2 && n3 == 3, "Copied triangle lost node indices after parent disposal.");
    }

    private static MeshSnapshot Box()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        return MeshExtraction.Extract(shape);
    }
    private static void BoxMesh()
    {
        MeshSnapshot mesh = Box(); // All native parents have been disposed.
        Require.True(mesh.Faces.Count == 6, "Box mesh must contain six face ranges.");
        Require.True(mesh.Indices.Count >= 36 && mesh.Indices.Count % 3 == 0, "Box triangle data is incomplete.");
        Require.True(mesh.NativeStatusFlags == 0, "Box mesher reported status flags.");
        Require.Near(6000, SignedVolume(mesh), 1e-5);
        Require.Near(0, mesh.Positions.Min(p => p.X)); Require.Near(10, mesh.Positions.Max(p => p.X));
        Require.Near(0, mesh.Positions.Min(p => p.Y)); Require.Near(20, mesh.Positions.Max(p => p.Y));
        Require.Near(0, mesh.Positions.Min(p => p.Z)); Require.Near(30, mesh.Positions.Max(p => p.Z));
    }
    private static void LocatedMesh()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var transform = new gp_Trsf();
        using var offset = new gp_Vec(100, -25, 50);
        transform.SetTranslation(offset);
        using var location = new TopLoc_Location(transform);
        using var located = shape.Moved(location);
        MeshSnapshot mesh = MeshExtraction.Extract(located);
        Require.Near(100, mesh.Positions.Min(p => p.X)); Require.Near(110, mesh.Positions.Max(p => p.X));
        Require.Near(-25, mesh.Positions.Min(p => p.Y)); Require.Near(50, mesh.Positions.Min(p => p.Z));
        Require.Near(6000, SignedVolume(mesh), 1e-5);
        using var reversed = located.Reversed();
        Require.Near(-6000, SignedVolume(MeshExtraction.Extract(reversed)), 1e-5);
    }
    private static void Cancellation()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var cancellation = new CancellationTokenSource();
        cancellation.Cancel();
        Require.Throws<OperationCanceledException>(() => MeshExtraction.Extract(shape, cancellation: cancellation.Token));
    }
    private static double SignedVolume(MeshSnapshot mesh)
    {
        double volume = 0;
        for (int index = 0; index < mesh.Indices.Count; index += 3)
        {
            MeshPoint a = mesh.Positions[mesh.Indices[index]], b = mesh.Positions[mesh.Indices[index + 1]], c = mesh.Positions[mesh.Indices[index + 2]];
            volume += a.X * (b.Y * c.Z - b.Z * c.Y) + a.Y * (b.Z * c.X - b.X * c.Z) + a.Z * (b.X * c.Y - b.Y * c.X);
        }
        return volume / 6;
    }
}
