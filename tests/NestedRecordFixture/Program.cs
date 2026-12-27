using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 3) return 2;
if (File.Exists(args[0]) || File.Exists(args[1])) throw new IOException("Use new nested-record report paths.");
OCCTFoundation.OcctWrapperBeginMemberTrace();
using (var value = new NestedFixture_Outer_Value(4))
using (var defaultValue = new NestedFixture_Outer_Value())
using (var other = new NestedFixture_Other_Value(9))
using (var deep = new NestedFixture_Outer_Level_Value(7))
using (var consumer = new NestedFixture_Consumer(20))
using (var derived = new NestedFixture_Consumer_Derived(12))
{
    if (value.Number() != 4 || defaultValue.Number() != 0 || other.GetField_Count() != 9 || deep.GetField_Number() != 7 || derived.Twice() != 24)
        throw new InvalidOperationException("Nested identities, private storage or cross-assembly inheritance failed.");
    value.SetField_PublicCount(11);
    other.SetField_Count(10);
    deep.SetField_Number(8);
    if (value.GetField_Flag() != NestedFixture_Outer_Value_Mode.High || value.Echo(NestedFixture_Outer_Value_Mode.High) != NestedFixture_Outer_Value_Mode.High)
        throw new InvalidOperationException("A nested record enum lost its native identity or 64-bit value.");
    value.SetField_Flag(NestedFixture_Outer_Value_Mode.Low);
    if (NestedFixture_Outer_Value.GetField_GridExtent(0) != 2 || NestedFixture_Outer_Value.GetField_GridExtent(1) != 3 ||
        value.GetField_Grid(0,2) != 3 || value.GetField_Grid(1,0) != 4 || value.GetField_ReadOnly(1) != 8 ||
        NestedFixture_Outer_Value.GetField_ReadOnlyExtent(0) != 2 ||
        typeof(NestedFixture_Outer_Value).GetMethod("SetField_ReadOnly") is not null)
        throw new InvalidOperationException("Array dimensions, row/column order or readonly element contract failed.");
    value.SetField_Grid(1,2,99);
    ExpectOutOfRange(() => value.GetField_Grid(-1,0));
    ExpectOutOfRange(() => value.GetField_Grid(0,3));
    ExpectOutOfRange(() => value.SetField_Grid(2,0,4));
    ExpectOutOfRange(() => value.SetField_Grid(0,long.MaxValue,4));
    ExpectOutOfRange(() => NestedFixture_Outer_Value.GetField_GridExtent(-1));
    ExpectOutOfRange(() => NestedFixture_Outer_Value.GetField_GridExtent(2));
    if (NestedFixture_Outer_Value.GetField_StaticValuesExtent(0) != 2 || NestedFixture_Outer_Value.GetField_StaticValues(1) != ulong.MaxValue)
        throw new InvalidOperationException("Static uint64 array lost its extent or full-width value.");
    NestedFixture_Outer_Value.SetField_StaticValues(0,ulong.MaxValue);
    if (NestedFixture_Outer_Value.GetField_StaticValues(0) != ulong.MaxValue) throw new InvalidOperationException("Static array write failed.");
    consumer.SetField_Values(0,other);
    using var arrayValue = consumer.GetField_Values(0);
    if (NestedFixture_Consumer.GetField_ValuesExtent(0) != 2 || arrayValue.GetField_Count() != 10)
        throw new InvalidOperationException("Cross-assembly value array element assignment/copy failed.");
    using (var disposed = new NestedFixture_Other_Value(0))
    {
        disposed.Dispose();
        bool argumentCaught = false;
        try { consumer.SetField_Values(1,disposed); } catch (ObjectDisposedException) { argumentCaught = true; }
        if (!argumentCaught) throw new InvalidOperationException("Value array accepted a disposed element argument.");
    }
    using var bucket = new NCollection_List_int();
    bucket.Append(13);
    consumer.SetField_Buckets(1,bucket);
    using var returnedBucket = consumer.GetField_Buckets(1);
    bucket.Append(17);
    if (NestedFixture_Consumer.GetField_BucketsExtent(0) != 2 || returnedBucket.Size() != 1 || returnedBucket.First() != 13)
        throw new InvalidOperationException("Container array assignment/read did not copy independent native values.");
    using var changed = value.SetNumber(5);
    using var next = value.Next();
    using var copied = consumer.Copy(value);
    using var current = consumer.Current();
    value.Dispose();
    consumer.Dispose();
    if (changed.Number() != 5 || next.Number() != 6 || copied.Number() != 5 || current.Number() != 20 ||
        changed.GetField_PublicCount() != 11 || changed.GetField_Flag() != NestedFixture_Outer_Value_Mode.Low || other.GetField_Count() != 10 || deep.GetField_Number() != 8 ||
        changed.GetField_Grid(1,2) != 99 || arrayValue.GetField_Count() != 10 || returnedBucket.Last() != 13)
        throw new InvalidOperationException("A nested value return aliases an already disposed parent.");
    bool caught = false;
    try { using var invalid = new NestedFixture_Outer_Value(value); }
    catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Nested copy accepted a disposed argument.");
    derived.Dispose();
    caught = false;
    try { derived.Number(); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Nested derived Dispose retained a live base pointer.");
}
using (var node = Handle_NestedFixture_Outer_Node.Create(31))
using (var consumer = new NestedFixture_Consumer(0))
using (var shared = consumer.Share(node))
using (var baseHandle = node.AsStandard_Transient())
{
    node.SetNumber(32);
    node.SetField_Samples(1,4.5);
    consumer.SetField_Nodes(0,node);
    using var arrayNode = consumer.GetField_Nodes(0);
    using var emptyNode = new Handle_NestedFixture_Outer_Node();
    consumer.SetField_Nodes(1,emptyNode);
    using var emptyResult = consumer.GetField_Nodes(1);
    if (!emptyResult.IsNull() || NestedFixture_Consumer.GetField_NodesExtent(0) != 2 ||
        Handle_NestedFixture_Outer_Node.GetField_SamplesExtent(0) != 2 || arrayNode.GetField_Samples(1) != 4.5)
        throw new InvalidOperationException("Handle/empty Handle array element sharing or Handle array field failed.");
    if (node.GetRefCount() < 3 || !node.IsInstance("Standard_Transient") || !node.IsKind("Standard_Transient"))
        throw new InvalidOperationException("Nested Handle inherited dispatch or shared reference count failed.");
    node.Dispose();
    if (shared.Number() != 32 || baseHandle.IsNull() || arrayNode.Number() != 32) throw new InvalidOperationException("Nested Handle sharing failed.");
    bool argumentCaught = false;
    try { consumer.SetField_Nodes(0,node); } catch (ObjectDisposedException) { argumentCaught = true; }
    if (!argumentCaught) throw new InvalidOperationException("Handle array accepted a disposed element argument.");
    consumer.Dispose();
    if (arrayNode.Number() != 32 || arrayNode.GetField_Samples(1) != 4.5)
        throw new InvalidOperationException("Handle array read aliases its disposed parent wrapper.");
    using var nullNode = new Handle_NestedFixture_Outer_Node();
    bool caught = false;
    try { nullNode.Number(); } catch (InvalidOperationException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Nested null Handle was dereferenced.");
    caught = false;
    try { nullNode.GetField_Samples(-1); } catch (InvalidOperationException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Array field dereferenced a null Handle receiver.");
}
using (var options = new AIS_Manipulator_OptionsForAttach())
using (var behavior = new AIS_Manipulator_BehaviorOnTransform())
{
    if (!options.GetField_AdjustPosition() || options.GetField_AdjustSize() || !options.GetField_EnableModes())
        throw new InvalidOperationException("Actual OCCT nested options defaults changed.");
    options.SetField_AdjustPosition(false); options.SetField_AdjustSize(true); options.SetField_EnableModes(false);
    using var returned = options.SetEnableModes(true);
    using var returnedPosition = options.SetAdjustPosition(true);
    using var returnedSize = options.SetAdjustSize(false);
    using var copy = new AIS_Manipulator_OptionsForAttach(options);
    options.Dispose();
    if (!copy.GetField_EnableModes() || !returned.GetField_EnableModes() || !returnedPosition.GetField_AdjustPosition() || returnedSize.GetField_AdjustSize())
        throw new InvalidOperationException("Actual OCCT nested fluent return/copy lifetime failed.");
    behavior.SetField_FollowTranslation(false); behavior.SetField_FollowRotation(false); behavior.SetField_FollowDragging(false);
    using var translation = behavior.SetFollowTranslation(true);
    using var rotation = behavior.SetFollowRotation(true);
    using var dragging = behavior.SetFollowDragging(true);
    if (!translation.GetField_FollowTranslation() || !rotation.GetField_FollowRotation() || !dragging.GetField_FollowDragging())
        throw new InvalidOperationException("Actual OCCT nested behavior flags failed.");
}
if (NestedFixture_Outer_Borrowed.StaticPing() != 17) throw new InvalidOperationException("Independent nested static facade failed.");
if (NestedFixture_Outer_Borrowed.GetField_GlobalExtent(0) != 2 || NestedFixture_Outer_Borrowed.GetField_Global(1) != 19)
    throw new InvalidOperationException("Static-only facade array extent/read failed.");
NestedFixture_Outer_Borrowed.SetField_Global(1,23);
if (NestedFixture_Outer_Borrowed.GetField_Global(1) != 23) throw new InvalidOperationException("Static-only facade array write failed.");
NestedFixture_FaultValue.Reset(0,false);
NestedFixture_FaultValue.ArmAllocationFailure(false);
using (var defaultFault = new NestedFixture_FaultValue())
using (var fault = new NestedFixture_FaultValue(7))
using (var copyFault = new NestedFixture_FaultValue(fault))
using (var assignedFault = copyFault.OperatorAssign(fault))
using (var returnedFault = NestedFixture_FaultValue.Make(11))
{
    if (defaultFault.Number() != 0 || copyFault.Number() != 7 || assignedFault.Number() != 7 || returnedFault.Number() != 11 ||
        NestedFixture_FaultValue.Consume(fault) != 7 || NestedFixture_FaultValue.Copies() <= 0)
        throw new InvalidOperationException("Normal fault-probe value copy/return/input semantics failed.");
}
if (NestedFixture_FaultValue.Live() != 0) throw new InvalidOperationException("Normal value marshaling retained a native object.");
using (var periodic = new BOPAlgo_MakePeriodic_PeriodicityParams())
{
    if (BOPAlgo_MakePeriodic_PeriodicityParams.GetField_myPeriodicExtent(0) != 3 ||
        BOPAlgo_MakePeriodic_PeriodicityParams.GetField_myPeriodExtent(0) != 3 ||
        BOPAlgo_MakePeriodic_PeriodicityParams.GetField_myIsTrimmedExtent(0) != 3 ||
        BOPAlgo_MakePeriodic_PeriodicityParams.GetField_myPeriodFirstExtent(0) != 3)
        throw new InvalidOperationException("Actual OCCT periodicity parameter extents changed.");
    for (int index = 0; index < 3; index++)
        if (periodic.GetField_myPeriodic(index) || periodic.GetField_myPeriod(index) != 0 ||
            !periodic.GetField_myIsTrimmed(index) || periodic.GetField_myPeriodFirst(index) != 0)
            throw new InvalidOperationException("Actual OCCT public array defaults changed.");
    periodic.SetField_myPeriodic(2,true); periodic.SetField_myPeriod(2,12.5);
    periodic.SetField_myIsTrimmed(2,false); periodic.SetField_myPeriodFirst(2,-3.25);
    using var copy = new BOPAlgo_MakePeriodic_PeriodicityParams(periodic);
    ExpectOutOfRange(() => periodic.GetField_myPeriod(3));
    ExpectOutOfRange(() => periodic.SetField_myPeriodic(long.MinValue,true));
    periodic.Dispose();
    if (!copy.GetField_myPeriodic(2) || copy.GetField_myPeriod(2) != 12.5 || copy.GetField_myIsTrimmed(2) || copy.GetField_myPeriodFirst(2) != -3.25)
        throw new InvalidOperationException("Actual OCCT array copy aliases its disposed source.");
    copy.Clear();
    if (copy.GetField_myPeriodic(2) || copy.GetField_myPeriod(2) != 0 || !copy.GetField_myIsTrimmed(2) || copy.GetField_myPeriodFirst(2) != 0)
        throw new InvalidOperationException("Actual OCCT Clear did not update the same native array storage.");
}
var optionsJson = new JsonSerializerOptions { WriteIndented = true };
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll")
    .ToDictionary(p => Path.GetFileName(p) ?? throw new InvalidOperationException("Missing artifact file name."),
                  p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
File.WriteAllText(args[0], JsonSerializer.Serialize(new { abi = args[2], binding_artifacts = artifacts,
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios", results = new[] {
        new { name = "nested-record-values-handles-and-real-occt", status = "passed", binding_ids =
            OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries) } } }, optionsJson));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (!(name.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase) && name.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase)) &&
        !name.StartsWith("TK", StringComparison.OrdinalIgnoreCase)) continue;
    if (!string.Equals(Path.GetDirectoryName(module.FileName), AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("Nested-record fixture loaded a nonlocal native image: " + name);
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, optionsJson));
Console.WriteLine("PASS nested values, deep names, cross-module inheritance/Handle sharing and actual AIS options.");
return 0;

static void ExpectOutOfRange(Action action)
{
    try { action(); }
    catch (ArgumentOutOfRangeException) { return; }
    throw new InvalidOperationException("Array access/dimension did not reject an out-of-range index.");
}
