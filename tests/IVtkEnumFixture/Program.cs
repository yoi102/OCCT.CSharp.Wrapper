using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 3) return 2;
if (File.Exists(args[0]) || File.Exists(args[1])) throw new IOException("Use new IVtk probe report paths.");
OCCTFoundation.OcctWrapperBeginMemberTrace();
using (var picker = Handle_IVtkOCC_ShapePickerAlgo.Create())
using (var basePicker = picker.AsIVtk_IShapePickerAlgo())
using (var emptyShape = new Handle_IVtk_IShape())
using (var concreteResult = picker.GetSelectionModes(emptyShape))
using (var virtualResult = basePicker.GetSelectionModes(emptyShape))
{
    if (!concreteResult.IsEmpty() || !virtualResult.IsEmpty())
        throw new InvalidOperationException("The native empty-shape selection contract changed.");
    picker.SetSelectionMode(emptyShape, IVtk_SelectionMode.SM_Compound);
    picker.SetSelectionMode(emptyShape, IVtk_SelectionMode.SM_None, false);
    concreteResult.Append(IVtk_SelectionMode.SM_Compound);
    concreteResult.Prepend(IVtk_SelectionMode.SM_None);
    using var copied = new NCollection_List_IVtk_SelectionMode(concreteResult);
    copied.Append(IVtk_SelectionMode.SM_Solid);
    if (concreteResult.First() != IVtk_SelectionMode.SM_None || concreteResult.Last() != IVtk_SelectionMode.SM_Compound ||
        copied.First() != IVtk_SelectionMode.SM_None || copied.Last() != IVtk_SelectionMode.SM_Solid ||
        copied.Value(2) != IVtk_SelectionMode.SM_Compound || !virtualResult.IsEmpty())
        throw new InvalidOperationException("Actual IVtk anonymous enum typedef identity was lost in a native list.");
    using var disposedShape = new Handle_IVtk_IShape();
    disposedShape.Dispose();
    bool disposedCaught = false;
    try { using var invalid = picker.GetSelectionModes(disposedShape); }
    catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("IVtk accepted a disposed Handle argument.");
    using var nullPicker = new Handle_IVtkOCC_ShapePickerAlgo();
    bool nullCaught = false;
    try { using var invalid = nullPicker.GetSelectionModes(emptyShape); }
    catch (InvalidOperationException) { nullCaught = true; }
    if (!nullCaught) throw new InvalidOperationException("IVtk dereferenced a null picker Handle.");
    picker.Dispose();
    using var recovered = basePicker.GetSelectionModes(emptyShape);
    if (!recovered.IsEmpty() || copied.Value(2) != IVtk_SelectionMode.SM_Compound)
        throw new InvalidOperationException("IVtk alias/exception recovery or independent list lifetime failed.");
}
var artifacts = new Dictionary<string, string>();
foreach (string path in Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll"))
    artifacts[Path.GetFileName(path)] = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
var options = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(args[0], JsonSerializer.Serialize(new
{
    abi = args[2],
    binding_artifacts = artifacts,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    results = new[] { new { name = "actual-ivtk-anonymous-enum-container", status = "passed",
        binding_ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries) } },
}, options));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    bool bridge = name.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase) && name.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase);
    if (!bridge && !name.StartsWith("TK", StringComparison.OrdinalIgnoreCase) && !name.StartsWith("vtk", StringComparison.OrdinalIgnoreCase)) continue;
    if (!string.Equals(Path.GetDirectoryName(module.FileName), AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("IVtk loaded an image outside the current deployment: " + name);
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, options));
Console.WriteLine("PASS actual IVtk selection-mode typedef, virtual/concrete list returns, copies and lifetime guards.");
return 0;
