using System.Globalization;
using System.Text;
using OCCT;
using OcctSamples;

if (args.Length is < 1 or > 2)
{
    Console.Error.WriteLine("Usage: MeshExport <new-output.obj> [input.step]; without input, export a 10x20x30 box.");
    return 2;
}
string output = Path.GetFullPath(args[0]);
if (File.Exists(output)) throw new IOException("Choose a new OBJ output file.");
OcctRuntime.Initialize();
OcctRuntime.CheckModuleAbi("Mesh", OCCTMesh.OcctWrapperAbiFingerprint());
MeshSnapshot mesh;
if (args.Length == 2)
{
    using var reader = new STEPControl_Reader();
    var status = reader.ReadFile(Path.GetFullPath(args[1]));
    if (status != IFSelect_ReturnStatus.IFSelect_RetDone) throw new IOException($"STEP ReadFile: {status}");
    if (reader.TransferRoots() <= 0) throw new InvalidOperationException("STEP file contains no transferable root.");
    using var shape = reader.OneShape();
    mesh = MeshExtraction.Extract(shape);
}
else
{
    using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
    using var shape = builder.Shape();
    mesh = MeshExtraction.Extract(shape);
}
Directory.CreateDirectory(Path.GetDirectoryName(output)!);
using (var file = new FileStream(output, FileMode.CreateNew, FileAccess.Write, FileShare.None))
using (var writer = new StreamWriter(file, new UTF8Encoding(false)))
{
    writer.NewLine = "\n";
    writer.WriteLine("# OCCT mesh snapshot; source coordinate units are preserved.");
    foreach (MeshPoint point in mesh.Positions)
        writer.WriteLine(string.Create(CultureInfo.InvariantCulture, $"v {point.X:R} {point.Y:R} {point.Z:R}"));
    for (int index = 0; index < mesh.Indices.Count; index += 3)
        writer.WriteLine($"f {mesh.Indices[index] + 1} {mesh.Indices[index + 1] + 1} {mesh.Indices[index + 2] + 1}");
}
Console.WriteLine($"{mesh.Positions.Count} vertices, {mesh.Indices.Count / 3} triangles; native status flags: {mesh.NativeStatusFlags}");
Console.WriteLine(output);
return 0;
