using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if(args.Length!=4 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTRendering.OcctWrapperAbiFingerprint()!=args[2])return 3;
if(OCCTD3DHost.OcctWrapperAbiFingerprint()!=args[2])return 4;
OCCTFoundation.OcctWrapperBeginMemberTrace();
for(int iteration=0;iteration<10000;iteration++)
{
    using var original=new OpenGl_GraduatedTrihedron();
    using var copy=new OpenGl_GraduatedTrihedron(original);
    using var returned=TrihedronFixture.Make();
    using var crossCopy=TrihedronFixture.Copy(original);
    string before=TrihedronFixture.Dump(original);
    if(!TrihedronFixture.Distinct(original,copy) || before.Length==0 || TrihedronFixture.Dump(copy)!=before)
        throw new InvalidOperationException("Original trihedron copy/dump semantics changed.");
    copy.SynchronizeAspects();
    if(copy.IsFillDrawMode() || copy.EstimatedDataSize()!=0)
        throw new InvalidOperationException("Actual base-class virtual calls changed.");
    original.Dispose();original.Dispose();
    if(TrihedronFixture.Dump(copy)!=before || TrihedronFixture.Dump(crossCopy)!=before || TrihedronFixture.Dump(returned).Length==0)
        throw new InvalidOperationException("Independent trihedron lifetime changed.");
    bool disposed=false;
    try{using var bad=new OpenGl_GraduatedTrihedron(original);}catch(ObjectDisposedException){disposed=true;}
    if(!disposed)throw new InvalidOperationException("Disposed copy input reached native code.");
}
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
var artifacts=Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll")
    .ToDictionary(p=>Path.GetFileName(p)!,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules=new List<object>();
using var deployment=JsonDocument.Parse(File.ReadAllText(args[3]));
var nativeNames=deployment.RootElement.GetProperty("files").EnumerateArray()
    .Select(row=>row.GetProperty("file").GetString()!).ToHashSet(StringComparer.OrdinalIgnoreCase);
foreach(ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name=Path.GetFileName(module.FileName);
    if(!nativeNames.Contains(name))continue;
    modules.Add(new{file=name,path=module.FileName,sha256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName)))});
}
var options=new JsonSerializerOptions{WriteIndented=true};
File.WriteAllText(args[1],JsonSerializer.Serialize(new{status="passed",modules},options));
File.WriteAllText(args[0],JsonSerializer.Serialize(new{status="passed",iterations=10000,abi=args[2],binding_artifacts=artifacts,
    member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="trihedron-pristine-private-destructor-copy-without-GL-resources",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS real trihedron constructors/copies/owning returns/dumps/disposal; iterations=10000; GPU resources not initialized");
return 0;
