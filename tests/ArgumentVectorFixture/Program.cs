using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Runtime.CompilerServices;
using OCCT;

if(args.Length!=3 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTDraw.OcctWrapperAbiFingerprint()!=args[2])return 3;
if(typeof(Utf8Arguments).Assembly.GetName().Name!="OCCT.Wrapper.Foundation")return 4;
static bool Bounds(Action action){try{action();return false;}catch(ArgumentOutOfRangeException){return true;}}
static bool Disposed(Action action){try{action();return false;}catch(ObjectDisposedException){return true;}}
const string text="汉字 日本語 🚀";
OCCTFoundation.OcctWrapperBeginMemberTrace();
for(int iteration=0;iteration<10000;iteration++)
{
    using var parser=new ViewerTest_CmdParser("description");using var emptyParser=new ViewerTest_CmdParser();
    ulong key=parser.AddOption("text","Unicode");_=emptyParser.AddOption("text");
    using var values=Utf8Arguments.From("command","-text",text);
    using var copy=new Utf8Arguments(values);using var empty=new Utf8Arguments();
    parser.Parse(3,values);emptyParser.Parse(0,empty);
    if(values.Count()!=3 || values.At(2)!=text || ArgumentVectorFixture.Observe(3,values)!="command|-text|"+text ||
       ArgumentVectorFixture.Observe(2,values)!="command|-text" || ArgumentVectorFixture.Observe(0,empty)!="")
        throw new InvalidOperationException("Native counted argv or prefix/terminator behavior changed.");
    using var output=new Utf8String();
    if(!parser.Arg("text",0,output)||output.Value!=text||!parser.Arg(key,0,output)||parser.Arg("text",0)!=text||parser.Arg(key,0)!=text)
        throw new InvalidOperationException("Original parser did not copy Unicode arguments.");
    if(!Bounds(()=>parser.Parse(-1,values))||!Bounds(()=>parser.Parse(int.MaxValue,values))||!Bounds(()=>values.At(ulong.MaxValue)))
        throw new InvalidOperationException("Native argv count or index bounds were not checked.");
    values.Clear();values.Dispose();
    if(parser.Arg(key,0)!=text||copy.At(2)!=text)throw new InvalidOperationException("Original parser or argument copy retained freed input storage.");
    if(!Disposed(()=>parser.Parse(0,values))||!Disposed(()=>new Utf8Arguments(values)))throw new InvalidOperationException("Disposed argv reached native code.");
    bool nullInput=false;try{parser.Parse(0,null!);}catch(ArgumentNullException){nullInput=true;}
    if(!nullInput)throw new InvalidOperationException("Null argument list accepted.");
    empty.Add("");empty.Add(text);
    bool nul=false,invalid=false,missing=false;
    try{empty.Add("a\0b");}catch(ArgumentException){nul=true;}
    try{empty.Add("\uD800");}catch(ArgumentException){invalid=true;}
    try{empty.Add(null!);}catch(ArgumentNullException){missing=true;}
    if(!nul||!invalid||!missing||empty.Count()!=2||ArgumentVectorFixture.Observe(2,empty)!="|"+text)
        throw new InvalidOperationException("Strict argv string boundary modified the list.");
    if(ArgumentVectorFixture.ThrowAfter(3,copy,false)!=3)throw new InvalidOperationException("Original argv call did not execute.");
    bool failed=false;try{ArgumentVectorFixture.ThrowAfter(3,copy,true);}catch(ApplicationException){failed=true;}
    if(!failed||copy.At(2)!=text)throw new InvalidOperationException("Native exception corrupted argv storage.");
}
ArgumentVectorFixture.ArmAllocation(0);_=ArgumentVectorFixture.AllocationCalls();_=ArgumentVectorFixture.OutstandingAllocations();
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
static void Zero(){if(ArgumentVectorFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Argument-vector tracked allocation leaked.");}
Zero();
int Fault(string mode,int point)
{
    using var source=Utf8Arguments.From("command","-text",new string('x',400));
    using var parser=new ViewerTest_CmdParser("fault");_=parser.AddOption("text");
    IDisposable? result=null;bool failed=false;
    ArgumentVectorFixture.ArmAllocation(point);
    try
    {
        switch(mode)
        {
            case "constructor":result=new Utf8Arguments();break;
            case "add":source.Add(new string('y',600));break;
            case "copy":result=new Utf8Arguments(source);break;
            case "factory":result=Utf8Arguments.From(new string('a',400),new string('b',500));break;
            case "observe":_=ArgumentVectorFixture.Observe(3,source);break;
            case "parse":parser.Parse(3,source);break;
            case "at":_=source.At(2);break;
            default:throw new InvalidOperationException("Unknown allocation mode.");
        }
    }catch(OutOfMemoryException){failed=true;}
    int observed=ArgumentVectorFixture.AllocationCalls();ArgumentVectorFixture.ArmAllocation(0);result?.Dispose();
    if(point==int.MaxValue ? failed||observed==0 : !failed||observed!=point)
        throw new InvalidOperationException($"Wrong allocation point {mode}/{point}/{observed}/{failed}");
    if(source.At(2)!=new string('x',400))throw new InvalidOperationException("Allocation failure modified existing argv strings.");
    return observed;
}
var faults=new List<object>();
foreach(string mode in new[]{"constructor","add","copy","factory","observe","parse","at"})
{
    int points=Fault(mode,int.MaxValue);Zero();
    for(int point=1;point<=points;point++)for(int n=0;n<10;n++){_=Fault(mode,point);Zero();}
    _=Fault(mode,int.MaxValue);Zero();faults.Add(new{mode,points,failures=points*10,status="passed"});
}
[MethodImpl(MethodImplOptions.NoInlining)]
static WeakReference Abandon()=>new(Utf8Arguments.From(new string('g',400),new string('h',500)));
var abandoned=Enumerable.Range(0,64).Select(_=>Abandon()).ToArray();
for(int i=0;i<3;i++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
if(abandoned.Any(x=>x.IsAlive))throw new InvalidOperationException("Argument list finalizer failed.");Zero();
var artifacts=Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll").ToDictionary(p=>Path.GetFileName(p)!,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules=new List<object>();
foreach(ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name=Path.GetFileName(module.FileName);
    if(!name.StartsWith("TK",StringComparison.Ordinal)&&!name.EndsWith(".Native.dll",StringComparison.Ordinal))continue;
    modules.Add(new{file=name,path=module.FileName,sha256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName)))});
}
var options=new JsonSerializerOptions{WriteIndented=true};File.WriteAllText(args[1],JsonSerializer.Serialize(new{status="passed",modules},options));
File.WriteAllText(args[0],JsonSerializer.Serialize(new{status="passed",iterations=10000,abi=args[2],binding_artifacts=artifacts,allocator_faults=faults,
    finalizer_lists=64,outstanding_allocations=0,member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="count-checked-utf8-argv-and-original-parser",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS original parser Parse, counted/prefix argv, strict UTF-8, disposal, GC and measured native allocation failures; iterations=10000");
return 0;
