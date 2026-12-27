using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 3 || File.Exists(args[0]) || File.Exists(args[1])) return 2;
if (OCCTMesh.OcctWrapperAbiFingerprint() != args[2]) return 3;
OCCTFoundation.OcctWrapperBeginMemberTrace();
for (int iteration=0;iteration<10000;iteration++)
{
    using var edge=MeshClosureFixture.Edge();
    edge.OperatorCall(0);
    if (!MeshClosureFixture.EdgeCorrect(edge)) throw new InvalidOperationException("Native edge discretization changed.");
    if (iteration==0) Console.WriteLine("edge: correct");
    using var simple=MeshClosureFixture.Checker(false);
    using var crossing=MeshClosureFixture.Checker(true);
    simple.OperatorCall(0); crossing.OperatorCall(0);
    if (MeshClosureFixture.Intersections(simple)!=0 || MeshClosureFixture.Intersections(crossing)!=2)
        throw new InvalidOperationException("Native face intersection classification changed.");
    if (iteration==0) Console.WriteLine("checker: simple=0 crossing=2");
    using var healer=MeshClosureFixture.Healer();
    if (MeshClosureFixture.HealerCorrect(healer)) throw new InvalidOperationException("Fixture must start with actual UV gaps.");
    healer.OperatorCall(0);
    if (!MeshClosureFixture.HealerCorrect(healer)) throw new InvalidOperationException("Native indexed face healing changed.");
    if (iteration==0) Console.WriteLine("healer: indexed gaps closed");
    using var byFace=MeshClosureFixture.Healer();
    using var face=MeshClosureFixture.Face(byFace);
    byFace.OperatorCall(face);
    if (!MeshClosureFixture.HealerCorrect(byFace)) throw new InvalidOperationException("Native handle face healing changed.");
    if (iteration==0) Console.WriteLine("healer: Handle gaps closed");
    face.Dispose();
    bool argument=false,receiver=false;
    try { byFace.OperatorCall(face); } catch (ObjectDisposedException) { argument=true; }
    edge.Dispose(); edge.Dispose();
    try { edge.OperatorCall(0); } catch (ObjectDisposedException) { receiver=true; }
    if (!argument || !receiver) throw new InvalidOperationException("Disposed mesh proxy reached native body.");
    if (iteration==0) Console.WriteLine("disposal guards: correct");
}
if (MeshClosureFixture.LiveContexts()!=0) throw new InvalidOperationException("Mesh fixture models/checker contexts leaked.");
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
var artifacts=Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll")
    .ToDictionary(p=>Path.GetFileName(p)!,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules=new List<object>();
foreach(ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name=Path.GetFileName(module.FileName);
    if (!name.StartsWith("TK",StringComparison.Ordinal) && !name.EndsWith(".Native.dll",StringComparison.Ordinal)) continue;
    modules.Add(new {file=name,path=module.FileName,sha256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName)))});
}
var options=new JsonSerializerOptions{WriteIndented=true};
File.WriteAllText(args[1],JsonSerializer.Serialize(new {status="passed",modules},options));
File.WriteAllText(args[0],JsonSerializer.Serialize(new {status="passed",iterations=10000,live_contexts=0,abi=args[2],binding_artifacts=artifacts,
    member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="mesh-pristine-private-definition-closure",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS original Mesh call operators: free edge discretization, simple/crossing wires, indexed/Handle face healing, disposal; 10000 iterations");
return 0;
