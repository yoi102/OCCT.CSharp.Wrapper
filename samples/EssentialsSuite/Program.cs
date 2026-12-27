// References the dependency-only package OCCT.Wrapper.Essentials and nothing else. Uses each product package it brings:
// Modeling (shapes, mesh), OCAF and DataExchange (an assembly written to STEP and read again), Visualization and Rendering
// (the shape displayed in a viewer on the OpenGL driver; no window). Draw and IVtk must not be deployed.
using System.Globalization;
using System.Reflection;
using OCCT;
using OcctSamples;

if (args.Length != 1)
{
    Console.Error.WriteLine("Usage: EssentialsSuite <new-assembly.step>");
    return 2;
}
string path = Path.GetFullPath(args[0]);
if (File.Exists(path)) throw new IOException("Choose a new STEP output file.");
Directory.CreateDirectory(Path.GetDirectoryName(path)!);
OcctRuntime.Initialize();

string[] modules = ["Foundation", "Geometry", "Topology", "Modeling", "Mesh", "Visualization", "MeshVS", "OCAF", "Cascade", "DataExchange",
    "XDE", "STEP", "IGES", "STL", "OBJ", "PLY", "VRML", "GLTF", "MeshExchange", "Express", "TObj", "Rendering", "D3DHost"];
foreach (string module in modules) // Loads every bridge of the set.
{
    Type entry = Assembly.Load("OCCT.Wrapper." + module).GetType("OCCT.OCCT" + module, true)!;
    OcctRuntime.CheckModuleAbi(module, (string)entry.GetMethod("OcctWrapperAbiFingerprint", Type.EmptyTypes)!.Invoke(null, null)!);
}
string[] foreign = [.. Directory.EnumerateFiles(AppContext.BaseDirectory, "*", SearchOption.AllDirectories).Select(f => Path.GetFileName(f))
    .Where(f => f.StartsWith("OCCT.Wrapper.Draw", StringComparison.OrdinalIgnoreCase) || f.StartsWith("OCCT.Wrapper.IVtk", StringComparison.OrdinalIgnoreCase)
                || f.StartsWith("TKDraw", StringComparison.OrdinalIgnoreCase) || f.StartsWith("vtk", StringComparison.OrdinalIgnoreCase))];
if (foreign.Length > 0) throw new InvalidOperationException("Essentials deployed files of Draw or IVtk: " + string.Join(", ", foreign));

using var xde = Handle_XCAFApp_Application.GetApplication();
using var application = xde.AsTDocStd_Application();
using (var document = AssemblyModel.Create(application))
{
    try
    {
        using var writer = new STEPCAFControl_Writer();
        writer.SetNameMode(true); writer.SetColorMode(true);
        if (!writer.Transfer(document)) throw new InvalidOperationException("STEPCAF transfer failed.");
        var written = writer.Write(path);
        if (written != IFSelect_ReturnStatus.IFSelect_RetDone) throw new IOException($"STEPCAF Write: {written}");
    }
    finally { application.Close(document); }
}

using var reader = new STEPControl_Reader();
var read = reader.ReadFile(path);
if (read != IFSelect_ReturnStatus.IFSelect_RetDone) throw new IOException($"STEP ReadFile: {read}");
reader.TransferRoots();
using var shape = reader.OneShape();
using var properties = new GProp_GProps();
BRepGProp.VolumeProperties(shape, properties, true, false, false);
if (Math.Abs(properties.Mass() - 12000) > 1e-6) // Two occurrences of a 10 x 20 x 30 box.
    throw new InvalidOperationException("The assembly read again has volume " + properties.Mass().ToString("R", CultureInfo.InvariantCulture) + ".");
MeshSnapshot mesh = MeshExtraction.Extract(shape);
if (mesh.Faces.Count != 12 || mesh.Indices.Count != 72) throw new InvalidOperationException($"The mesh has {mesh.Faces.Count} faces and {mesh.Indices.Count} indices.");

using var display = Handle_Aspect_DisplayConnection.Create();
using var opengl = Handle_OpenGl_GraphicDriver.Create(display, true);
using var driver = opengl.AsGraphic3d_GraphicDriver();
using var viewer = Handle_V3d_Viewer.Create(driver);
using var context = Handle_AIS_InteractiveContext.Create(viewer);
using var presentation = Handle_AIS_Shape.Create(shape);
using var displayed = presentation.AsAIS_InteractiveObject();
context.Display(displayed, 1, 0, false); // Shaded, selectable as a whole.
if (!context.IsDisplayed(displayed)) throw new InvalidOperationException("The shape is not displayed.");
context.RemoveAll(false);
Console.WriteLine($"{modules.Length} modules, {mesh.Indices.Count / 3} triangles, {path}");
return 0;
