using OCCT;

if (args.Length != 1)
{
    Console.Error.WriteLine("Usage: ModelingStep <new-output.step>");
    return 2;
}
string path = Path.GetFullPath(args[0]);
if (File.Exists(path)) throw new IOException("Choose a new STEP output file.");
Directory.CreateDirectory(Path.GetDirectoryName(path)!);
OcctRuntime.Initialize();
OcctRuntime.CheckModuleAbi("STEP", OCCTSTEP.OcctWrapperAbiFingerprint());
using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
using var shape = builder.Shape();
if (!builder.IsDone()) throw new InvalidOperationException("Box construction did not finish.");
using var analyzer = new BRepCheck_Analyzer(shape);
if (!analyzer.IsValid()) throw new InvalidOperationException("The box is invalid.");
using var properties = new GProp_GProps();
BRepGProp.VolumeProperties(shape, properties, true, false, false);
Console.WriteLine($"Volume: {properties.Mass():R}");
using var writer = new STEPControl_Writer();
var transfer = writer.Transfer(shape, STEPControl_StepModelType.STEPControl_AsIs);
if (transfer != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new InvalidOperationException($"STEP transfer: {transfer}");
var write = writer.Write(path);
if (write != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new IOException($"STEP write: {write}");
Console.WriteLine(path);
return 0;
