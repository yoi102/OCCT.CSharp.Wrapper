using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if(args.Length!=3 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTDraw.OcctWrapperAbiFingerprint()!=args[2])return 3;
if(typeof(Utf8String).Assembly.GetName().Name!="OCCT.Wrapper.Foundation")return 4;
OCCTFoundation.OcctWrapperBeginMemberTrace();
const string text="汉字 日本語 🚀";
for(int iteration=0;iteration<10000;iteration++)
{
    using var parser=new ViewerTest_CmdParser("description");
    using var emptyParser=new ViewerTest_CmdParser();
    ulong key=parser.AddOption("text|t","Unicode");
    _=emptyParser.AddOption("text");
    MutableStringFixture.Populate(parser,text);
    using var directArgs=Utf8Arguments.From("command","-text",text);
    emptyParser.Parse(3,directArgs);
    if(emptyParser.Arg("text",0)!=text)throw new InvalidOperationException("Original direct argv Parse failed.");
    using var output=new Utf8String();
    if(output.Value!=string.Empty)throw new InvalidOperationException("Default mutable string is not empty.");
    if(!parser.Arg("text",0,output) || output.Value!=text)throw new InvalidOperationException("Original name output-reference failed.");
    output.Value="before";
    if(!parser.Arg(key,0,output) || output.Value!=text)throw new InvalidOperationException("Original key output-reference failed.");
    if(parser.Arg(key,8,output) || output.Value!=text || parser.Arg("text",0)!=text || parser.Arg(key,0)!=text)
        throw new InvalidOperationException("Original missing/value-return behavior changed.");
    using var embedded=new Utf8String("a\0汉字");
    MutableStringFixture.Append(embedded,"\0🚀");
    if(embedded.Value!="a\0汉字\0🚀")throw new InvalidOperationException("Mutable UTF-8/NUL truncation.");
    using var copy=new Utf8String(embedded);
    embedded.Dispose();
    if(copy.Get()!="a\0汉字\0🚀")throw new InvalidOperationException("Buffer copy depends on disposed source.");
    copy.Set("seed");
    if(!MutableStringFixture.Alias(copy,copy) || copy.Value!="first|second")throw new InvalidOperationException("Same native std::string alias was lost.");
    using var other=new Utf8String("other");
    if(MutableStringFixture.Alias(copy,other) || copy.Value!="first" || other.Value!="other|second")throw new InvalidOperationException("Distinct buffers alias.");
    if(MutableStringFixture.Overload("const")!=1 || MutableStringFixture.Overload(copy)!=2 || copy.Value!="first|mutable")
        throw new InvalidOperationException("Const/mutable overload selection lost a native entry.");
    bool failed=false;
    try{MutableStringFixture.FailAfter(copy,true);}catch(ApplicationException error){failed=error.Message.Contains("native mutation retained",StringComparison.Ordinal);}
    if(!failed || copy.Value!="first|mutable|before-error")throw new InvalidOperationException("Mutation before native exception was lost.");
    using var owner=new MutableStringOwner(copy,false);
    using var ownerCopy=new MutableStringOwner(owner);
    if(owner.Value()!="first|mutable|before-error" || ownerCopy.Value()!=owner.Value() || !copy.Value.EndsWith("|constructor",StringComparison.Ordinal))
        throw new InvalidOperationException("Mutable constructor or owned result failed.");
    failed=false;
    try{using var unexpected=new MutableStringOwner(copy,true);}catch(ApplicationException error){failed=error.Message.Contains("mutable constructor failed",StringComparison.Ordinal);}
    if(!failed || !copy.Value.EndsWith("|constructor|constructor",StringComparison.Ordinal))throw new InvalidOperationException("Throwing constructor mutation lost.");
    MutableStringFixture.FailAfter(copy,false);
    MutableStringFixture.Malformed(copy);
    bool malformed=false;
    try { _=copy.Value; } catch(System.Text.DecoderFallbackException) { malformed=true; }
    if(!malformed)throw new InvalidOperationException("Invalid bytes written through mutable reference were silently replaced.");
    copy.Value="recovered";
    other.Dispose(); other.Dispose();
    bool disposed=false,nullRejected=false,invalid=false;
    try{MutableStringFixture.Append(other,"x");}catch(ObjectDisposedException){disposed=true;}
    try{MutableStringFixture.Append(null!,"x");}catch(ArgumentNullException){nullRejected=true;}
    try{copy.Set("\uD800");}catch(System.Text.EncoderFallbackException){invalid=true;}
    if(!disposed || !nullRejected || !invalid || copy.Value!="recovered")throw new InvalidOperationException("Mutable argument safety failed.");
}
if(MutableStringFixture.LiveOwners()!=0)throw new InvalidOperationException("Mutable owner leaked.");
MutableStringFixture.ArmAllocation(0);
_=MutableStringFixture.AllocationCalls();
if(MutableStringFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Allocator fixture must start empty.");
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
// Allocation faults run outside the trace scope: diagnostic trace-set
// allocations must not consume an operation's measured allocation index.
int AllocationCase(string mode,int target)
{
    using var source=new Utf8String(new string('x',200));
    using var parser=new ViewerTest_CmdParser();
    ulong key=parser.AddOption("text");
    MutableStringFixture.Populate(parser,new string('y',400));
    using var output=new Utf8String();
    IDisposable? created=null;
    bool failed=false;
    MutableStringFixture.ArmAllocation(target);
    try
    {
        switch(mode)
        {
            case "buffer-constructor": created=new Utf8String(new string('z',400)); break;
            case "owner-constructor": created=new MutableStringOwner(source,false); break;
            case "append": MutableStringFixture.Append(source,new string('s',600)); break;
            case "parser-name": if(!parser.Arg("text",0,output))throw new InvalidOperationException("Expected option."); break;
            case "parser-key": if(!parser.Arg(key,0,output))throw new InvalidOperationException("Expected option."); break;
            case "get": _=source.Value; break;
            default: throw new InvalidOperationException("Unknown allocation mode.");
        }
    }
    catch(OutOfMemoryException) { failed=true; }
    int observed=MutableStringFixture.AllocationCalls();
    MutableStringFixture.ArmAllocation(0);
    created?.Dispose();
    if(target==int.MaxValue ? failed || observed==0 : !failed || observed!=target)
        throw new InvalidOperationException($"Fault did not reach exact native allocation: {mode}/{target}/{observed}/{failed}");
    if(MutableStringFixture.LiveOwners()!=0)throw new InvalidOperationException("Failed native constructor leaked a result.");
    if(source.Value!=new string('x',200) && source.Value!=new string('x',200)+"|constructor" &&
       !(target==int.MaxValue && mode=="append" && source.Value==new string('x',200)+new string('s',600)))
        throw new InvalidOperationException("Unexpected native mutable string state after failure.");
    return observed;
}
var faults=new List<object>();
foreach(string mode in new[]{"buffer-constructor","owner-constructor","append","parser-name","parser-key","get"})
{
    int points=AllocationCase(mode,int.MaxValue);
    if(MutableStringFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Measured allocation leaked.");
    for(int point=1;point<=points;point++)
    for(int repetition=0;repetition<10;repetition++)
    {
        _=AllocationCase(mode,point);
        if(MutableStringFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Failed allocation leaked.");
    }
    _=AllocationCase(mode,int.MaxValue); // Successful recovery using the same production code.
    if(MutableStringFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Recovery allocation leaked.");
    faults.Add(new{mode,points,failures=points*10,status="passed"});
}
[System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
static WeakReference AbandonBuffer() => new(new Utf8String(new string('g',400)));
MutableStringFixture.ArmAllocation(int.MaxValue);
var abandoned=Enumerable.Range(0,64).Select(_=>AbandonBuffer()).ToArray();
MutableStringFixture.ArmAllocation(0);
if(MutableStringFixture.OutstandingAllocations()==0)throw new InvalidOperationException("Finalizer probe did not retain actual allocations.");
for(int attempt=0;attempt<3;attempt++) { GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); }
if(abandoned.Any(w=>w.IsAlive) || MutableStringFixture.OutstandingAllocations()!=0)
    throw new InvalidOperationException("Abandoned mutable string finalizers leaked native storage.");
var artifacts=Directory.EnumerateFiles(AppContext.BaseDirectory,"OCCT.Wrapper.*.dll").ToDictionary(p=>Path.GetFileName(p)!,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules=new List<object>();
foreach(ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name=Path.GetFileName(module.FileName);
    if(!name.StartsWith("TK",StringComparison.Ordinal) && !name.EndsWith(".Native.dll",StringComparison.Ordinal) &&
       name is not "tcl86t.dll" and not "tk86t.dll" and not "freetype.dll" and not "zlib1.dll" && !name.StartsWith("vtk",StringComparison.OrdinalIgnoreCase))continue;
    modules.Add(new{file=name,path=module.FileName,sha256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName)))});
}
var options=new JsonSerializerOptions{WriteIndented=true};
File.WriteAllText(args[1],JsonSerializer.Serialize(new{status="passed",modules},options));
File.WriteAllText(args[0],JsonSerializer.Serialize(new{status="passed",iterations=10000,finalizer_buffers=64,live_owners=0,outstanding_allocations=0,allocator_faults=faults,abi=args[2],binding_artifacts=artifacts,member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="mutable-native-strings-and-real-command-parser",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS native mutable strings, aliasing, const/mutable overloads, constructors/exceptions, original ViewerTest parser output-reference overloads; 10000 iterations");
return 0;
