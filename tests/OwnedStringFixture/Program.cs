using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OCCT;

if(args.Length!=3 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTVisualization.OcctWrapperAbiFingerprint()!=args[2])return 3;
const string unicode="汉字 日本語 🚀";
OCCTFoundation.OcctWrapperBeginMemberTrace();
for(int iteration=0;iteration<10000;iteration++)
{
    using var empty=new TCollection_AsciiString();using var source=new TCollection_AsciiString(unicode);
    using var expected=new TCollection_AsciiString(source);using var emptyShader=new Graphic3d_ShaderObject_ShaderVariable();
    using var shader=new Graphic3d_ShaderObject_ShaderVariable(source,3);
    if(empty.Length()!=0 || source.Length()!=Encoding.UTF8.GetByteCount(unicode) || !source.IsEqual(expected))
        throw new InvalidOperationException("Original OCCT UTF-8 value-copy behavior changed.");
    source.Clear();
    using var first=shader.GetField_Name();using var blank=emptyShader.GetField_Name();
    if(!first.IsEqual(expected) || blank.Length()!=0 || shader.GetField_Stages()!=3 || emptyShader.GetField_Stages()!=0)
        throw new InvalidOperationException("Actual shader nested storage aliased its source.");
    using var copy=new Graphic3d_ShaderObject_ShaderVariable(shader);
    shader.SetField_Stages(7);using var newName=new TCollection_AsciiString("replacement");
    shader.SetField_Name(newName);newName.Clear();using var replaced=shader.GetField_Name();
    if(copy.GetField_Stages()!=3 || replaced.Length()!=11)throw new InvalidOperationException("Shader copy or field assignment was not independent.");
    shader.Dispose();first.Clear();using var copiedName=copy.GetField_Name();
    if(!copiedName.IsEqual(expected))throw new InvalidOperationException("Disposed source or returned value changed a native nested copy.");
    using var wide=new TCollection_ExtendedString(unicode,true);using var wideExpected=new TCollection_ExtendedString(wide);
    using var plain=new TCollection_ExtendedString("plain");using var blankWide=new TCollection_ExtendedString();
    using var box=new OwnedStringFixture_Box(wide);using var emptyBox=new OwnedStringFixture_Box();using var returned=OwnedStringFixture.Make(wide);
    if(wide.Length()!=unicode.Length || plain.Length()!=5 || blankWide.Length()!=0 || !wide.IsEqual(wideExpected))
        throw new InvalidOperationException("Original OCCT UTF-16 value-copy behavior changed.");
    wide.Clear();using var boxName=box.GetField_Name();using var blankName=emptyBox.GetField_Name();
    if(!boxName.IsEqual(wideExpected) || blankName.Length()!=0)throw new InvalidOperationException("Nested UTF-16 storage aliased the source.");
    using var boxCopy=new OwnedStringFixture_Box(box);box.SetField_Name(plain);plain.Clear();box.Dispose();
    using var copiedWide=boxCopy.GetField_Name();using var returnedWide=returned.GetField_Name();
    if(!copiedWide.IsEqual(wideExpected)||!returnedWide.IsEqual(wideExpected))throw new InvalidOperationException("UTF-16 nested copy retained a disposed owner.");
    bool disposed=false;try{using var bad=new OwnedStringFixture_Box(box);}catch(ObjectDisposedException){disposed=true;}
    if(!disposed)throw new InvalidOperationException("Disposed nested input reached native code.");
}
OwnedStringFixture.ArmAllocation(0);_=OwnedStringFixture.AllocationCalls();_=OwnedStringFixture.OutstandingAllocations();
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
static void Zero(){if(OwnedStringFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Tracked wrapper allocation leaked.");}
Zero();
int Fault(string mode,int point)
{
    using var ascii=new TCollection_AsciiString("a long independent string for testing");
    using var shader=new Graphic3d_ShaderObject_ShaderVariable(ascii,3);
    using var wide=new TCollection_ExtendedString("another independent string",true);using var box=new OwnedStringFixture_Box(wide);
    IDisposable? result=null;bool failed=false;
    OwnedStringFixture.ArmAllocation(point);
    try
    {
        switch(mode)
        {
            case "shader-copy":result=new Graphic3d_ShaderObject_ShaderVariable(shader);break;
            case "box-copy":result=new OwnedStringFixture_Box(box);break;
            case "box-return":result=OwnedStringFixture.Make(wide);break;
            default:throw new InvalidOperationException("Unknown allocation mode.");
        }
    }catch(OutOfMemoryException){failed=true;}
    int observed=OwnedStringFixture.AllocationCalls();OwnedStringFixture.ArmAllocation(0);result?.Dispose();
    if(point==int.MaxValue ? failed||observed==0 : !failed||observed!=point)
        throw new InvalidOperationException($"Wrong wrapper allocation point {mode}/{point}/{observed}/{failed}");
    if(shader.GetField_Stages()!=3 || wide.Length()!=26)throw new InvalidOperationException("Allocation failure modified existing native values.");
    return observed;
}
var faults=new List<object>();
foreach(string mode in new[]{"shader-copy","box-copy","box-return"})
{
    int points=Fault(mode,int.MaxValue);Zero();
    for(int point=1;point<=points;point++)for(int n=0;n<10;n++){_=Fault(mode,point);Zero();}
    _=Fault(mode,int.MaxValue);Zero();faults.Add(new{mode,points,failures=points*10,status="passed"});
}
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
    outstanding_allocations=0,member_trace_scope="current_thread_completed_native_actions_in_passing_scenarios",
    results=new[]{new{name="nested-owned-ascii-and-extended-occt-strings",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS actual OCCT shader nested value and owned strings, independent copies, disposal and measured wrapper allocation faults; iterations=10000");
return 0;
