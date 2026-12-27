using OCCT;

// FULL-04 step 2: one runtime case for each binding policy that had no observed member in cp91-04
// (counted per policy key of binding-plan.json members). Each case calls a real member of that policy.
internal static class RuleRuntimeCases
{
    internal static IEnumerable<(string, Action)> All(string work)
    {
        yield return ("full04-rule-raw-allocation-storage", RawAllocation);
        yield return ("full04-rule-manual-reference-count", ManualReferenceCount);
        yield return ("full04-rule-transient-this", TransientThis);
        yield return ("full04-rule-driver-returns-itself", () => DriverReturnsItself(work));
        yield return ("full04-rule-stream-alias-and-value-reference", StreamAliasAndValueReference);
        yield return ("full04-rule-buffer-view", BufferView);
        yield return ("full04-rule-allocator-storage", AllocatorStorage);
        yield return ("full04-rule-template-specialization-and-adapter", TemplateSpecialization);
        yield return ("full04-rule-exception-type-text", ExceptionText);
        yield return ("full04-rule-retained-utf8-symbol", RetainedSymbol);
        yield return ("full04-rule-indexed-array-field", IndexedField);
        yield return ("full04-rule-dynamic-vector-resize", VectorResize);
        yield return ("full04-rule-dataset-roots-and-default-argument", DataSetAndDefault);
        yield return ("full04-rule-argument-vector", ArgumentVector);
    }

    private static void RawAllocation()
    {
        NativeStorage raw = BSplCLib_CacheAllocation.AllocateRaw(64);
        Require.True(raw.Length() == 64, "Raw storage length differs.");
        raw.SetValue(3, 7);
        Require.True(raw.Value(3) == 7, "Raw storage byte differs.");
        Require.Throws<ArgumentOutOfRangeException>(() => raw.Value(64));
        NativeStorage parent = BSplCLib_CacheAllocation.AllocateRaw(64);
        NativeStorage placed = BSplCLib_CacheAllocation.PlaceRaw(16, parent, 8);
        placed.SetValue(0, 9);
        Require.True(parent.Value(8) == 9, "Placed storage is not inside its parent.");
        BSplCLib_CacheAllocation.ReleasePlacedRaw(placed);
        BSplCLib_CacheAllocation.ReleaseRaw(parent);
        BSplCLib_CacheAllocation.ReleaseRaw(raw);
        NativeStorage array = BSplCLib_CacheAllocation.AllocateRawArray(32);
        Require.True(array.Length() == 32, "Raw array length differs.");
        BSplCLib_CacheAllocation.ReleaseRawArray(array);
    }

    private static void ManualReferenceCount()
    {
        using Handle_NCollection_IncAllocator allocator = Handle_NCollection_IncAllocator.Create();
        // The sole Handle transfers its reference: the proxy becomes null and the lifetime owns the object.
        using NativeTransientLifetime lifetime = allocator.BeginManualLifetime();
        Require.True(allocator.IsNull() && lifetime.IsActive(), "The Handle did not transfer its reference.");
        int before = lifetime.GetRefCount();
        NCollection_IncAllocatorReferenceOperations.IncrementRefCounter(lifetime);
        Require.True(lifetime.GetRefCount() == before + 1, "The manual increment was not counted.");
        Require.True(NCollection_IncAllocatorReferenceOperations.DecrementRefCounter(lifetime) == before
                     && lifetime.GetRefCount() == before, "The manual decrement differs.");
        using Handle_Standard_Transient restored = lifetime.RestoreHandle();
        Require.True(!restored.IsNull(), "The Handle was not restored.");
    }

    private static void TransientThis()
    {
        using Handle_NCollection_IncAllocator allocator = Handle_NCollection_IncAllocator.Create();
        int before = allocator.GetRefCount();
        using (Handle_Standard_Transient self = allocator.This())
            Require.True(!self.IsNull() && allocator.GetRefCount() == before + 1, "This() is not a new Handle of the same object.");
        Require.True(allocator.GetRefCount() == before, "The Handle of This() was not released.");
    }

    private static void DriverReturnsItself(string work)
    {
        string directory = Path.Combine(work, "rule-runtime");
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, "values.bin");
        using Handle_FSD_BinaryFile file = Handle_FSD_BinaryFile.Create();
        using var name = new TCollection_AsciiString(path);
        Require.True(file.Open(name, Storage_OpenMode.Storage_VSWrite) == Storage_Error.Storage_VSOk, "The binary file was not opened.");
        int before = file.GetRefCount();
        using (Handle_Storage_BaseDriver same = file.PutBoolean(true))
        {
            Require.True(!same.IsNull() && file.GetRefCount() == before + 1, "PutBoolean did not return the same driver.");
            using Handle_Storage_BaseDriver again = same.PutInteger(42);
            Require.True(file.GetRefCount() == before + 2, "PutInteger did not return the same driver.");
        }
        Require.True(file.Close() == Storage_Error.Storage_VSOk && new FileInfo(path).Length > 0, "The binary file was not written.");
    }

    private static void StreamAliasAndValueReference()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using TopoDS_Shape box = builder.Shape();
        using var set = new TopTools_ShapeSet();
        Require.True(set.Add(box) > 0 && set.NbShapes() > 1, "The shape set is empty.");
        byte[] extent = set.DumpExtent();
        Require.True(extent.Length > 0, "DumpExtent wrote nothing.");
        using TopTools_LocationSet locations = set.ChangeLocations();
        using var location = new TopLoc_Location();
        Require.True(locations.Add(location) == 0 && locations.Dump().Length > 0, "The location set differs.");
    }

    private static void BufferView()
    {
        using var xyz = new gp_XYZ(1, 2, 3);
        using DoubleBufferView read = xyz.GetData();
        Require.True(read.Length() == 3 && read.Value(1) == 2 && read.IsReadOnly(), "The read-only view differs.");
        Require.Throws<ArgumentException>(() => read.SetValue(0, 5));
        using DoubleBufferView write = xyz.ChangeData();
        write.SetValue(2, 9);
        Require.True(!write.IsReadOnly() && xyz.Z() == 9, "The writable view did not write.");
        xyz.Dispose();
        Require.Throws<InvalidOperationException>(() => write.Value(0)); // The view was invalidated with its owner.
    }

    private static void AllocatorStorage()
    {
        using Handle_NCollection_AccAllocator allocator = Handle_NCollection_AccAllocator.Create();
        using NativeAllocator lease = allocator.BeginAllocatorStorage();
        NativeStorage block = NCollection_AccAllocatorMemoryOperations.Allocate(lease, 48);
        Require.True(block.Length() >= 48 && lease.LiveBlocks() == 1, "The allocator block differs.");
        block.SetValue(47, 5);
        NCollection_AccAllocatorMemoryOperations.Free(lease, block);
        Require.True(lease.LiveBlocks() == 0, "The allocator block was not freed.");
    }

    private static void TemplateSpecialization()
    {
        using var value = new NCollection_Vec2_double_(0, 2.5);
        using var flags = new NCollection_Vec2_bool_(value);
        Require.True(!flags.x() && flags.y(), "The converting constructor differs.");
        using var signed = new NCollection_Vec2_int_(-3, 4);
        using NCollection_Vec2_int_ absolute = signed.cwiseAbs();
        Require.True(absolute.x() == 3 && absolute.y() == 4, "cwiseAbs differs.");
    }

    private static void ExceptionText()
    {
        using var failure = new Standard_Failure("boom 中文");
        Require.True(failure.ExceptionType() == "Standard_Failure" && failure.GetMessageString() == "boom 中文", "The exception texts differ.");
    }

    private static void RetainedSymbol()
    {
        using var evolved = new BRepFill_AdvancedEvolved();
        using Utf8Symbol directory = Utf8Symbol.Intern(Path.GetTempPath());
        evolved.SetTemporaryDirectory(directory);
        Require.True(!directory.IsNull() && directory.Get() == Path.GetTempPath(), "The interned path differs.");
    }

    private static void IndexedField()
    {
        using var pair = new Poly_CoherentTriangulation_TwoIntegers(3, 4);
        Require.True(Poly_CoherentTriangulation_TwoIntegers.GetField_myValueExtent(0) == 2, "The array field extent differs.");
        Require.True(pair.GetField_myValue(0) == 3 && pair.GetField_myValue(1) == 4, "The array field differs.");
        pair.SetField_myValue(1, 9);
        Require.True(pair.GetField_myValue(1) == 9, "The array field was not set.");
        Require.Throws<ArgumentOutOfRangeException>(() => pair.GetField_myValue(2));
    }

    private static void VectorResize()
    {
        using var vector = new math_VectorBase_double_(1, 3, 1.5);
        vector.Resize(5);
        Require.True(vector.Length() == 5 && vector.Value(1) == 1.5, "Resize differs.");
    }

    private static void DataSetAndDefault()
    {
        using Handle_TDF_DataSet set = Handle_TDF_DataSet.Create();
        using NCollection_List_TDF_Label roots = set.Roots();
        Require.True(set.IsEmpty() && roots.IsEmpty() && roots.Size() == 0, "A new data set has roots.");
        using Handle_TDF_Data data = Handle_TDF_Data.Create();
        using Handle_DDF_Browser browser = Handle_DDF_Browser.Create(data);
        using TCollection_AsciiString information = browser.Information();
        Require.True(information.ToCString() != null, "The browser gave no information.");
    }

    private static void ArgumentVector()
    {
        using var parser = new ViewerTest_CmdParser("test parser");
        ulong key = parser.AddOption("width|w", "width in pixels");
        using Utf8Arguments arguments = Utf8Arguments.From("test", "-width", "640");
        parser.Parse((int)arguments.Count(), arguments);
        Require.True(parser.Arg("width", 0) == "640" && parser.Arg(key, 0) == "640", "The parsed option differs.");
    }
}
