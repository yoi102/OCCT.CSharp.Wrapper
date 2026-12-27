using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if(args.Length!=3 || File.Exists(args[0]) || File.Exists(args[1]))return 2;
if(OCCTVisualization.OcctWrapperAbiFingerprint()!=args[2])return 3;
static bool Near(double a,double b)=>Math.Abs(a-b)<1e-5;
const string unicode="轴线 日本語 🚀";
OCCTFoundation.OcctWrapperBeginMemberTrace();
for(int iteration=0;iteration<10000;iteration++)
{
    using var reviewed=new InlineTemplateFixture_Unreviewed();
    InlineTemplateFixture.SetReviewed(reviewed,1.25,2,3);
    using var reviewedCopy=new InlineTemplateFixture_Unreviewed(reviewed);
    InlineTemplateFixture.SetReviewed(reviewed,9,8,7);reviewed.Dispose();
    if(InlineTemplateFixture.ReviewedX(reviewedCopy)!=1.25)
        throw new InvalidOperationException("Newly reviewed Vec3<double> storage did not copy independently.");
    bool reviewedDisposed=false;try{_=InlineTemplateFixture.ReviewedX(reviewed);}catch(ObjectDisposedException){reviewedDisposed=true;}
    if(!reviewedDisposed)throw new InvalidOperationException("Disposed newly reviewed storage reached native code.");
    using var empty=new TCollection_ExtendedString();using var plain=new TCollection_ExtendedString("plain");
    using var name=new TCollection_ExtendedString(unicode,true);using var expected=new TCollection_ExtendedString(name);
    using var color1=new Quantity_Color();using var color2=new Quantity_Color();
    color1.SetValues(0.1,0.2,0.3,Quantity_TypeOfColor.Quantity_TOC_RGB);
    color2.SetValues(0.6,0.5,0.4,Quantity_TypeOfColor.Quantity_TOC_RGB);
    if(empty.Length()!=0 || plain.Length()!=5 || name.Length()!=unicode.Length || !name.IsEqual(expected) ||
       !Near(color1.Red(),0.1)||!Near(color1.Green(),0.2)||!Near(color1.Blue(),0.3))
        throw new InvalidOperationException("Original color or Unicode string behavior changed.");
    using var a0=new Graphic3d_GraduatedTrihedron_AxisAspect();
    using var a1=new Graphic3d_GraduatedTrihedron_AxisAspect(name);
    using var a2=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1);
    using var a3=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2);
    using var a4=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11);
    using var a5=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12);
    using var a6=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12,13);
    using var a7=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12,13,14);
    using var a8=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12,13,14,false);
    using var a9=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12,13,14,false,false);
    using var a10=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color1,color2,11,12,13,14,false,false,false);
    using var copy=new Graphic3d_GraduatedTrihedron_AxisAspect(a10);
    name.Clear();color1.SetValues(0,0,0,Quantity_TypeOfColor.Quantity_TOC_RGB);
    using var copiedName=copy.Name();using var copiedColor=copy.NameColor();
    if(!copiedName.IsEqual(expected)||!Near(copiedColor.Red(),0.1)||copy.ValuesOffset()!=11 ||copy.NameOffset()!=12||
       copy.TickmarksNumber()!=13||copy.TickmarksLength()!=14||copy.ToDrawName()||copy.ToDrawValues()||copy.ToDrawTickmarks())
        throw new InvalidOperationException("Original nested constructor/copy did not retain independent owned data.");
    using var replacement=new TCollection_ExtendedString("changed",true);
    a10.SetName(replacement);replacement.Clear();a10.SetDrawName(true);a10.SetDrawValues(true);a10.SetDrawTickmarks(true);
    a10.SetValuesOffset(20);a10.SetNameOffset(21);a10.SetTickmarksNumber(22);a10.SetTickmarksLength(23);
    a10.SetNameColor(color2);a10.SetColor(color2);color2.SetValues(0,0,0,Quantity_TypeOfColor.Quantity_TOC_RGB);
    using var storedName=a10.Name();using var storedNameColor=a10.NameColor();using var storedColor=a10.Color();
    if(storedName.Length()!=7||!a10.ToDrawName()||!a10.ToDrawValues()||!a10.ToDrawTickmarks()||
       a10.ValuesOffset()!=20||a10.NameOffset()!=21||a10.TickmarksNumber()!=22||a10.TickmarksLength()!=23||
       !Near(storedNameColor.Red(),0.6)||!Near(storedColor.Red(),0.6))
        throw new InvalidOperationException("Nested setters did not preserve native independent values.");
    a10.Dispose();a10.Dispose();
    if(storedName.Length()!=7 || !Near(storedColor.Red(),0.6) || !copiedName.IsEqual(expected))
        throw new InvalidOperationException("A copied return depended on a disposed parent.");
    bool disposed=false;try{using var bad=new Graphic3d_GraduatedTrihedron_AxisAspect(a10);}catch(ObjectDisposedException){disposed=true;}
    if(!disposed)throw new InvalidOperationException("Disposed nested copy input reached native code.");
    using var drag=new AIS_ViewInputBuffer__draggingParams();
    using var highlight=new AIS_ViewInputBuffer__highlighting();
    using var orbit=new AIS_ViewInputBuffer__orbitRotation();
    using var pan=new AIS_ViewInputBuffer__panningParams();
    using var rotation=new AIS_ViewInputBuffer__viewRotation();
    using var zrotation=new AIS_ViewInputBuffer__zrotateParams();
    using var window=new IVtkDraw_IVtkWinParams();
    if(drag.GetField_ToStart()||drag.GetField_ToConfirm()||drag.GetField_ToMove()||drag.GetField_ToStop()||drag.GetField_ToAbort()||
       highlight.GetField_ToHilight()||orbit.GetField_ToStart()||orbit.GetField_ToRotate()||pan.GetField_ToStart()||pan.GetField_ToPan()||
       rotation.GetField_ToStart()||rotation.GetField_ToRotate()||zrotation.GetField_ToRotate()||zrotation.GetField_Angle()!=0||
       window.GetField_NbMsaaSample()!=0||window.GetField_UseSRGBColorSpace())
        throw new InvalidOperationException("Original vector-containing record defaults changed.");
    drag.SetField_ToStart(true);drag.SetField_ToConfirm(true);drag.SetField_ToMove(true);drag.SetField_ToStop(true);drag.SetField_ToAbort(true);
    highlight.SetField_ToHilight(true);orbit.SetField_ToStart(true);orbit.SetField_ToRotate(true);pan.SetField_ToStart(true);pan.SetField_ToPan(true);
    rotation.SetField_ToStart(true);rotation.SetField_ToRotate(true);zrotation.SetField_ToRotate(true);zrotation.SetField_Angle(1.25);
    window.SetField_NbMsaaSample(4);window.SetField_UseSRGBColorSpace(true);
    InlineTemplateFixture.SetDragging(drag,int.MinValue,int.MaxValue);InlineTemplateFixture.SetHighlighting(highlight,7,-9);
    InlineTemplateFixture.SetOrbit(orbit,-12.5,33.25);InlineTemplateFixture.SetPanning(pan,-17,19);
    InlineTemplateFixture.SetRotation(rotation,1.25,-4.5);InlineTemplateFixture.SetZRotation(zrotation,23,29);
    InlineTemplateFixture.SetWindow(window,100,800);
    using var dragCopy=new AIS_ViewInputBuffer__draggingParams(drag);
    using var highlightCopy=new AIS_ViewInputBuffer__highlighting(highlight);
    using var orbitCopy=new AIS_ViewInputBuffer__orbitRotation(orbit);
    using var panCopy=new AIS_ViewInputBuffer__panningParams(pan);
    using var rotationCopy=new AIS_ViewInputBuffer__viewRotation(rotation);
    using var zrotationCopy=new AIS_ViewInputBuffer__zrotateParams(zrotation);
    using var windowCopy=new IVtkDraw_IVtkWinParams(window);
    InlineTemplateFixture.SetDragging(drag,0,0);InlineTemplateFixture.SetHighlighting(highlight,0,0);InlineTemplateFixture.SetOrbit(orbit,0,0);
    InlineTemplateFixture.SetPanning(pan,0,0);InlineTemplateFixture.SetRotation(rotation,0,0);InlineTemplateFixture.SetZRotation(zrotation,0,0);
    InlineTemplateFixture.SetWindow(window,0,0);
    drag.Dispose();highlight.Dispose();orbit.Dispose();pan.Dispose();rotation.Dispose();zrotation.Dispose();window.Dispose();
    if(InlineTemplateFixture.DraggingX(dragCopy)!=int.MinValue||InlineTemplateFixture.HighlightingY(highlightCopy)!=-9||
       !Near(InlineTemplateFixture.OrbitX(orbitCopy),-12.5)||InlineTemplateFixture.PanningY(panCopy)!=-17||
       !Near(InlineTemplateFixture.RotationY(rotationCopy),1.25)||InlineTemplateFixture.ZRotationX(zrotationCopy)!=23||
       InlineTemplateFixture.WindowWidth(windowCopy)!=800||!dragCopy.GetField_ToStart()||!dragCopy.GetField_ToConfirm()||
       !dragCopy.GetField_ToMove()||!dragCopy.GetField_ToStop()||!dragCopy.GetField_ToAbort()||!highlightCopy.GetField_ToHilight()||
       !orbitCopy.GetField_ToStart()||!orbitCopy.GetField_ToRotate()||!panCopy.GetField_ToStart()||!panCopy.GetField_ToPan()||
       !rotationCopy.GetField_ToStart()||!rotationCopy.GetField_ToRotate()||!zrotationCopy.GetField_ToRotate()||
       !Near(zrotationCopy.GetField_Angle(),1.25)||windowCopy.GetField_NbMsaaSample()!=4||!windowCopy.GetField_UseSRGBColorSpace())
        throw new InvalidOperationException("Real Vec2 nested records did not preserve independent copied storage.");
    bool vectorDisposed=false;try{InlineTemplateFixture.SetDragging(drag,1,2);}catch(ObjectDisposedException){vectorDisposed=true;}
    if(!vectorDisposed)throw new InvalidOperationException("Disposed vector-containing argument reached native code.");
}
InlineTemplateFixture.ArmAllocation(0);_=InlineTemplateFixture.AllocationCalls();_=InlineTemplateFixture.OutstandingAllocations();
var ids=OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n',StringSplitOptions.RemoveEmptyEntries);
static void Zero(){if(InlineTemplateFixture.OutstandingAllocations()!=0)throw new InvalidOperationException("Tracked wrapper allocation leaked.");}
Zero();
int Fault(string mode,int point)
{
    using var name=new TCollection_ExtendedString("long independent axis name",true);
    using var color=new Quantity_Color();using var axis=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color);
    IDisposable? result=null;bool failed=false;InlineTemplateFixture.ArmAllocation(point);
    try
    {
        switch(mode)
        {
            case "default":result=new Graphic3d_GraduatedTrihedron_AxisAspect();break;
            case "arguments":result=new Graphic3d_GraduatedTrihedron_AxisAspect(name,color);break;
            case "copy":result=new Graphic3d_GraduatedTrihedron_AxisAspect(axis);break;
            case "vector-default":result=new AIS_ViewInputBuffer__draggingParams();break;
            case "vector-copy":
                using(var source=new AIS_ViewInputBuffer__orbitRotation())result=new AIS_ViewInputBuffer__orbitRotation(source);
                break;
            default:throw new InvalidOperationException("Unknown allocation mode.");
        }
    }catch(OutOfMemoryException){failed=true;}
    int observed=InlineTemplateFixture.AllocationCalls();InlineTemplateFixture.ArmAllocation(0);result?.Dispose();
    if(point==int.MaxValue ? failed||observed==0 : !failed||observed!=point)
        throw new InvalidOperationException($"Wrong wrapper allocation point {mode}/{point}/{observed}/{failed}");
    if(name.Length()!=26 || axis.ValuesOffset()!=10)throw new InvalidOperationException("Allocation failure modified existing native values.");
    return observed;
}
var faults=new List<object>();
foreach(string mode in new[]{"default","arguments","copy","vector-default","vector-copy"})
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
    results=new[]{new{name="actual-nested-axis-inline-scalar-array-storage",status="passed",binding_ids=ids}}},options));
Console.WriteLine("PASS actual OCCT AxisAspect, all constructor arities, color/name copies, disposal and measured wrapper allocation faults; iterations=10000");
return 0;
