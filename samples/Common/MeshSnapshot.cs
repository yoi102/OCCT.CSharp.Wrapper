using OCCT;

namespace OcctSamples;

public readonly record struct MeshPoint(double X, double Y, double Z);
public readonly record struct MeshFace(int FirstIndex, int IndexCount, bool Reversed);
public sealed record MeshSnapshot(IReadOnlyList<MeshPoint> Positions, IReadOnlyList<int> Indices,
    IReadOnlyList<MeshFace> Faces, int NativeStatusFlags, double LinearDeflection, double AngularDeflection);

public static class MeshExtraction
{
    /// <summary>Meshes on the calling thread and copies native data into managed arrays.</summary>
    /// <remarks>The caller serializes access to the shape. Cancellation is checked between faces;
    /// it cannot interrupt an OCCT operation already executing.</remarks>
    public static MeshSnapshot Extract(TopoDS_Shape shape, double linearDeflection = 0.1,
        double angularDeflection = 0.3, CancellationToken cancellation = default)
    {
        ArgumentNullException.ThrowIfNull(shape);
        if (shape.IsNull()) throw new ArgumentException("Shape is null.", nameof(shape));
        if (!double.IsFinite(linearDeflection) || linearDeflection <= 0)
            throw new ArgumentOutOfRangeException(nameof(linearDeflection));
        if (!double.IsFinite(angularDeflection) || angularDeflection <= 0 || angularDeflection >= Math.PI)
            throw new ArgumentOutOfRangeException(nameof(angularDeflection));
        cancellation.ThrowIfCancellationRequested();
        using var mesher = Handle_BRepMesh_IncrementalMesh.Create(shape, linearDeflection, false, angularDeflection, false);
        if (!mesher.IsDone()) throw new InvalidOperationException($"OCCT meshing failed; status flags: {mesher.GetStatusFlags()}.");
        int status = mesher.GetStatusFlags();
        var positions = new List<MeshPoint>();
        var indices = new List<int>();
        var faces = new List<MeshFace>();
        using var explorer = new TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE);
        for (; explorer.More(); explorer.Next())
        {
            cancellation.ThrowIfCancellationRequested();
            using var current = explorer.Current();
            using var face = TopoDSFunctions.Face(current);
            using var location = new TopLoc_Location();
            using var triangulation = BRep_Tool.Triangulation(face, location);
            if (triangulation.IsNull() || !triangulation.HasGeometry())
                throw new InvalidOperationException("A face has no triangulation after meshing.");
            using var transform = location.Transformation();
            bool reversed = (face.Orientation() == TopAbs_Orientation.TopAbs_REVERSED) ^ transform.IsNegative();
            int offset = positions.Count, firstIndex = indices.Count;
            int nodeCount = triangulation.NbNodes();
            for (int node = 1; node <= nodeCount; ++node)
            {
                using var local = triangulation.Node(node);
                using var world = local.Transformed(transform);
                double x = world.X(), y = world.Y(), z = world.Z();
                if (!double.IsFinite(x) || !double.IsFinite(y) || !double.IsFinite(z))
                    throw new InvalidOperationException("Triangulation contains a non-finite position.");
                positions.Add(new MeshPoint(x, y, z));
            }
            for (int index = 1; index <= triangulation.NbTriangles(); ++index)
            {
                using var triangle = triangulation.Triangle(index);
                int a = 0, b = 0, c = 0;
                triangle.Get(ref a, ref b, ref c);
                if (a < 1 || b < 1 || c < 1 || a > nodeCount || b > nodeCount || c > nodeCount)
                    throw new InvalidOperationException("OCCT triangle contains an invalid 1-based node index.");
                if (reversed) (b, c) = (c, b);
                indices.Add(checked(offset + a - 1));
                indices.Add(checked(offset + b - 1));
                indices.Add(checked(offset + c - 1));
            }
            faces.Add(new MeshFace(firstIndex, indices.Count - firstIndex, reversed));
        }
        if (faces.Count == 0) throw new InvalidOperationException("Shape has no meshable faces.");
        return new MeshSnapshot(Array.AsReadOnly(positions.ToArray()), Array.AsReadOnly(indices.ToArray()),
            Array.AsReadOnly(faces.ToArray()), status, linearDeflection, angularDeflection);
    }
}
