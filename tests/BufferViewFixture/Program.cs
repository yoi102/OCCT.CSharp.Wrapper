using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Runtime.CompilerServices;
using OCCT;

if(args.Length!=3 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTGeometry.OcctWrapperAbiFingerprint()!=args[2])return 3;
static bool Rejected(Action action)
{
    try{action();return false;}catch(InvalidOperationException){return true;}
}
static bool Bounds(Action action)
{
    try{action();return false;}catch(ArgumentOutOfRangeException){return true;}
}
OCCTFoundation.OcctWrapperBeginMemberTrace();
for(int iteration=0;iteration<10000;iteration++)
{
    ScalarCases.Check();
    using var xyz=new gp_XYZ(1.0,2.0,3.0);
    using var xyzDefault=new gp_XYZ();
    using var read=xyz.GetData();using var write=xyz.ChangeData();
    if(read.Length()!=3 || !read.IsReadOnly() || write.IsReadOnly() || read.Value(0)!=1 || read.Value(2)!=3)
        throw new InvalidOperationException("Original gp_XYZ pointer/length behavior changed.");
    write.SetValue(0,9.0);xyz.SetX(10.0);
    if(xyz.X()!=10.0 || write.Value(0)!=10.0)throw new InvalidOperationException("View does not use original native coordinates.");
    bool readOnly=false;try{read.SetValue(0,6.0);}catch(ArgumentException){readOnly=true;}
    if(!readOnly || !Bounds(()=>read.Value(3)) || !Bounds(()=>write.SetValue(ulong.MaxValue,0.0)))throw new InvalidOperationException("Buffer bounds/read-only checks failed.");
    using var xyzCopy=new gp_XYZ(xyz);using var copyView=xyzCopy.GetData();
    using var shared=write.Share();write.Dispose();
    if(shared.Value(0)!=10.0)throw new InvalidOperationException("Shared view depends on disposed view proxy.");
    xyz.Dispose();xyz.Dispose();
    if(!Rejected(()=>read.Value(0)) || !Rejected(()=>shared.Value(0)) || copyView.Value(0)!=10.0)throw new InvalidOperationException("Disposed original owner was read or independent copy invalidated.");
    using var owner=new BufferOwner(4);
    using var empty=new BufferOwner();using var nativeCopy=new BufferOwner(owner);
    using var view=owner.Write();using var constant=owner.Read();
    view.SetValue(3,21.0);owner.Resize(4096);view.SetValue(4095,88.0);
    if(view.Length()!=4096 || constant.Length()!=4096 || view.Value(3)!=21.0 || constant.Value(4095)!=88.0)throw new InvalidOperationException("View cached a pointer invalidated by vector growth.");
    owner.Resize(2);
    if(!Bounds(()=>view.Value(3)))throw new InvalidOperationException("View cached old buffer length.");
    using var derived=new DerivedOwner(5);using var inherited=derived.Write();inherited.SetValue(1,23.0);
    derived.Dispose();if(!Rejected(()=>inherited.Value(1)))throw new InvalidOperationException("Derived disposal did not invalidate base view.");
    using var returned=BufferViewFixture.MakeOwner(3);using var resultView=returned.Read();
    if(resultView.Length()!=3 || nativeCopy.Size()!=4 || empty.Size()!=4)throw new InvalidOperationException("Owning return or copy registration failed.");
    using var uints=new UIntOwner();using var ur=uints.Read();using var uw=uints.Write();
    using var uintCopy=new UIntOwner(uints);
    if(ur.Value(0)!=(1UL<<63|7UL) || ur.Value(1)!=ulong.MaxValue)throw new InvalidOperationException("uint64 view narrowed.");
    uw.SetValue(1,1UL<<63);if(ur.Value(1)!=1UL<<63)throw new InvalidOperationException("uint64 view mutation failed.");
    using var badNull=new NullOwner(true);using var goodNull=new NullOwner(false);
    using var goodNullRead=goodNull.Read();
    if(!Rejected(()=>badNull.Read()) || goodNullRead.Value(0)!=7.0)throw new InvalidOperationException("Null buffer validation failed.");
    using var signed=new SignedOwner(true);using var valid=new SignedOwner(false);
    bool negative=false;try{using var unexpected=signed.Read();}catch(ApplicationException){negative=true;}
    using var validRead=valid.Read();if(!negative || validRead.Length()!=1 || valid.Size()!=1)throw new InvalidOperationException("Native negative length was accepted.");
    using var arena=new ArenaOwner(31.0);using var oldArenaView=arena.Write();arena.Dispose();
    using var reused=new ArenaOwner(47.0);using var freshArenaView=reused.Write();
    if(!BufferViewFixture.ArenaReused() || !Rejected(()=>oldArenaView.Value(0)) || freshArenaView.Value(0)!=47.0)throw new InvalidOperationException("Reused native address resurrected an old view.");
    if(!BufferViewFixture.VerifyOffsetLifetime())throw new InvalidOperationException("Nonzero native base-offset lifetime was lost.");
    if(!Bounds(()=>constant.Value(ulong.MaxValue)))throw new InvalidOperationException("Native width boundary failed.");
}
ScalarCases.NumericConversions();
// Warm every allocation-diagnostic member while the trace is active, then
// measure actual allocation points after closing the trace scope.
BufferViewFixture.ArmAllocation(0);_=BufferViewFixture.AllocationCalls();_=BufferViewFixture.OutstandingAllocations();
_=BufferViewFixture.LiveOwners();_=BufferViewFixture.RegisteredOwners();_=BufferViewFixture.RegisteredAliases();_=BufferViewFixture.LiveStates();
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
static void Zero()
{
    if(BufferViewFixture.LiveOwners()!=0 || BufferViewFixture.RegisteredOwners()!=0 || BufferViewFixture.RegisteredAliases()!=0 || BufferViewFixture.LiveStates()!=0 || BufferViewFixture.OutstandingAllocations()!=0)
        throw new InvalidOperationException("Buffer owner/view registry or tracked allocation leaked.");
}
Zero();
ScalarCases.Roots();Zero();
[MethodImpl(MethodImplOptions.NoInlining)]
static (DoubleBufferView View,WeakReference Owner) AbandonOwner()
{
    var owner=new BufferOwner(16);return(owner.Write(),new WeakReference(owner));
}
var retained=AbandonOwner();
for(int i=0;i<2;i++){GC.Collect();GC.WaitForPendingFinalizers();}
if(!retained.Owner.IsAlive || retained.View.Value(0)!=3.0)throw new InvalidOperationException("A live view did not retain the owning CLR proxy.");
retained.View.Dispose();
for(int i=0;i<3;i++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
if(retained.Owner.IsAlive)throw new InvalidOperationException("Disposed view retained its owner.");
Zero();
int Fault(string mode,int point)
{
    using var source=new BufferOwner(32);using var existing=source.Read();
    using var si=new Int16Owner();using var siv=si.Read();
    using var ui=new UInt32Owner();using var uiv=ui.Read();
    using var by=new UInt8Owner();using var byv=by.Read();
    using var bo=new BooleanOwner();using var bov=bo.Read();
    IDisposable? result=null;bool failed=false;
    BufferViewFixture.ArmAllocation(point);
    try
    {
        switch(mode)
        {
            case "constructor":result=new BufferOwner(32);break;
            case "derived":result=new DerivedOwner(32);break;
            case "copy":result=new BufferOwner(source);break;
            case "return":result=BufferViewFixture.MakeOwner(32);break;
            case "view":result=source.Write();break;
            case "share":result=existing.Share();break;
            case "resize":source.Resize(8192);break;
            case "offset":if(!BufferViewFixture.VerifyOffsetLifetime())throw new InvalidOperationException("Offset lifetime verification failed.");break;
            case "int16-ctor":result=new Int16Owner();break;
            case "int16-copy":result=new Int16Owner(si);break;
            case "int16-view":result=si.Write();break;
            case "int16-share":result=siv.Share();break;
            case "uint32-ctor":result=new UInt32Owner();break;
            case "uint32-copy":result=new UInt32Owner(ui);break;
            case "uint32-view":result=ui.Write();break;
            case "uint32-share":result=uiv.Share();break;
            case "uint8-ctor":result=new UInt8Owner();break;
            case "uint8-copy":result=new UInt8Owner(by);break;
            case "uint8-view":result=by.Write();break;
            case "uint8-share":result=byv.Share();break;
            case "bool-ctor":result=new BooleanOwner();break;
            case "bool-copy":result=new BooleanOwner(bo);break;
            case "bool-view":result=bo.Write();break;
            case "bool-share":result=bov.Share();break;
            default:throw new InvalidOperationException("Unknown failure mode.");
        }
    }catch(OutOfMemoryException){failed=true;}
    int observed=BufferViewFixture.AllocationCalls();BufferViewFixture.ArmAllocation(0);result?.Dispose();
    if(point==int.MaxValue ? failed || observed==0 : !failed || observed!=point)throw new InvalidOperationException($"Wrong allocation point {mode}/{point}/{observed}/{failed}");
    if(existing.Value(0)!=3.0)throw new InvalidOperationException("Unrelated failure invalidated a live owner.");
    if(siv.Value(0)!=short.MinValue || uiv.Value(0)!=0x80000007U || byv.Value(0)!=128 || !bov.Value(0))
        throw new InvalidOperationException("Unrelated failure corrupted a scalar owner.");
    return observed;
}
var faults=new List<object>();
foreach(string mode in new[]{"constructor","derived","copy","return","view","share","resize","offset",
    "int16-ctor","int16-copy","int16-view","int16-share","uint32-ctor","uint32-copy","uint32-view","uint32-share",
    "uint8-ctor","uint8-copy","uint8-view","uint8-share","bool-ctor","bool-copy","bool-view","bool-share"})
{
    int points=Fault(mode,int.MaxValue);Zero();
    for(int point=1;point<=points;point++)for(int n=0;n<10;n++){_=Fault(mode,point);Zero();}
    _=Fault(mode,int.MaxValue);Zero();faults.Add(new{mode,points,failures=points*10,status="passed"});
}
var artifacts=Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll").ToDictionary(p=>Path.GetFileName(p)!,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules=new List<object>();
foreach(ProcessModule m in Process.GetCurrentProcess().Modules)
{
    string name=Path.GetFileName(m.FileName);if(!name.StartsWith("TK",StringComparison.Ordinal)&&!name.EndsWith(".Native.dll",StringComparison.Ordinal))continue;
    modules.Add(new{file=name,path=m.FileName,sha256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(m.FileName)))});
}
var options=new JsonSerializerOptions{WriteIndented=true};File.WriteAllText(args[1],JsonSerializer.Serialize(new{status="passed",modules},options));
File.WriteAllText(args[0],JsonSerializer.Serialize(new{status="passed",iterations=10000,abi=args[2],binding_artifacts=artifacts,allocation_faults=faults,
    scalar_view_types=new[]{"Int16","UInt32","UInt8","Boolean"},scalar_share_root_gc_cases=4,numeric_conversions="passed-original-OCCT-ctors-via-diagnostic-helpers",
    native_owners=0,registered_owners=0,registered_aliases=0,live_states=0,outstanding_allocations=0,member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="native-buffer-owner-lifecycle-and-original-gp-XYZ",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS original gp_XYZ views, dynamic storage, readonly/bounds, inheritance offsets, address reuse, GC and measured allocation failures; 10000 iterations");
return 0;
