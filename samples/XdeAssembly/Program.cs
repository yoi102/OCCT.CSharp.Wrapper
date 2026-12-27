using OCCT;
using OcctSamples;

if (args.Length != 1)
{
    Console.Error.WriteLine("Usage: XdeAssembly <new-assembly.step>");
    return 2;
}
string path = Path.GetFullPath(args[0]);
if (File.Exists(path)) throw new IOException("Choose a new STEP output file.");
Directory.CreateDirectory(Path.GetDirectoryName(path)!);
OcctRuntime.Initialize();
OcctRuntime.CheckModuleAbi("XDE", OCCTXDE.OcctWrapperAbiFingerprint());
using var xde = Handle_XCAFApp_Application.GetApplication();
using var application = xde.AsTDocStd_Application();
using var document = AssemblyModel.Create(application);
try
{
    using var writer = new STEPCAFControl_Writer();
    writer.SetNameMode(true); writer.SetColorMode(true);
    if (!writer.Transfer(document)) throw new InvalidOperationException("STEPCAF transfer failed.");
    var status = writer.Write(path);
    if (status != IFSelect_ReturnStatus.IFSelect_RetDone) throw new IOException($"STEPCAF Write: {status}");
    Console.WriteLine(path);
}
finally { application.Close(document); }
return 0;
