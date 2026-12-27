using System.IO;
using System.Windows.Media;
using System.Windows.Media.Media3D;
using OCCT;

namespace OcctSamples.Viewer;

internal sealed record ViewerScene(Model3D Model, double Radius, int Vertices, int Triangles, int NativeStatus)
{
    internal static ViewerScene Load(string? stepPath, CancellationToken cancellation)
    {
        OcctRuntime.Initialize();
        OcctRuntime.CheckModuleAbi("Mesh", OCCTMesh.OcctWrapperAbiFingerprint());
        MeshSnapshot mesh;
        if (stepPath is null)
        {
            using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
            using var shape = builder.Shape();
            mesh = MeshExtraction.Extract(shape, cancellation: cancellation);
        }
        else
        {
            cancellation.ThrowIfCancellationRequested();
            using var reader = new STEPControl_Reader();
            var status = reader.ReadFile(stepPath);
            if (status != IFSelect_ReturnStatus.IFSelect_RetDone) throw new IOException($"STEP ReadFile: {status}");
            cancellation.ThrowIfCancellationRequested();
            if (reader.TransferRoots() <= 0) throw new InvalidOperationException("文件中没有可导入的形状。");
            using var shape = reader.OneShape();
            mesh = MeshExtraction.Extract(shape, cancellation: cancellation);
        }
        cancellation.ThrowIfCancellationRequested();
        double minX = mesh.Positions.Min(p => p.X), maxX = mesh.Positions.Max(p => p.X);
        double minY = mesh.Positions.Min(p => p.Y), maxY = mesh.Positions.Max(p => p.Y);
        double minZ = mesh.Positions.Min(p => p.Z), maxZ = mesh.Positions.Max(p => p.Z);
        var center = new Point3D(minX / 2 + maxX / 2, minY / 2 + maxY / 2, minZ / 2 + maxZ / 2);
        double radius = new Vector3D(maxX - minX, maxY - minY, maxZ - minZ).Length / 2;
        if (!double.IsFinite(radius) || radius <= 0) throw new InvalidOperationException("模型范围无效。");
        var geometry = new MeshGeometry3D();
        foreach (MeshPoint point in mesh.Positions)
            geometry.Positions.Add(new Point3D(point.X - center.X, point.Y - center.Y, point.Z - center.Z));
        foreach (int index in mesh.Indices) geometry.TriangleIndices.Add(index);
        var front = new DiffuseMaterial(new SolidColorBrush(Color.FromRgb(82, 164, 215)));
        var back = new DiffuseMaterial(new SolidColorBrush(Color.FromRgb(133, 142, 153)));
        var model = new GeometryModel3D(geometry, front) { BackMaterial = back };
        model.Freeze(); // The UI receives frozen managed rendering data only.
        return new ViewerScene(model, radius, mesh.Positions.Count, mesh.Indices.Count / 3, mesh.NativeStatusFlags);
    }
}
