using OCCT;

// D179 runtime cases: one real call per automatic admission rule, through the
// packaged assemblies only. Names follow the generated C# surface.
internal static class CoverageRuleCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("d179-math-vector-concrete-template", MathVector);
        yield return ("d179-const-cstring-result-snapshot", CStringResult);
        yield return ("d179-utf16-argument-and-result", Utf16Strings);
        yield return ("d179-string-view-argument", StringView);
        yield return ("d179-borrowed-view-invalidated-with-owner", BorrowedView);
        yield return ("d179-char16-code-unit-scalar", Char16Scalar);
        yield return ("d179-std-optional-value", OptionalValue);
        yield return ("d179-alias-template-instances", AliasTemplateInstances);
        yield return ("d179-using-directive-base", UsingDirectiveBase);
        yield return ("d179-used-template-instance", UsedTemplateInstance);
        yield return ("d179-size-result-is-64-bit", SizeResult);
        yield return ("d179-function-address-field", FunctionAddressField);
        yield return ("d179-pinned-array-argument", PinnedArray);
        yield return ("d179-address-result", AddressResult);
        yield return ("d179-address-reference", AddressReference);
        yield return ("d179-nullable-transient-pointer", NullableTransientPointer);
        yield return ("d179-receiver-holds-argument", ReceiverHoldsArgument);
        yield return ("d179-container-base-instance", ContainerBase);
        yield return ("d179-default-hash-key", DefaultHashKey);
        yield return ("d179-member-template-iterator", MemberTemplateIterator);
        yield return ("d179-inline-outer-view", InlineOuterView);
        yield return ("d179-move-constructor-of-copy", MoveConstructorOfCopy);
        yield return ("d179-move-only-object", MoveOnlyObject);
        yield return ("d179-text-stream-argument", TextStreamArgument);
        yield return ("d179-string-view-constructor-and-result", StringViewConstructor);
        yield return ("d179-std-values", StandardValues);
        yield return ("d179-shared-container", SharedContainer);
        yield return ("d179-postfix-increment-value", PostfixIncrement);
        yield return ("d179-non-owning-reference", NonOwningReference);
        yield return ("d179-vtk-object", VtkObject);
        yield return ("d179-shared-file-stream", SharedFileStream);
        yield return ("d179-variadic-calls", VariadicCalls);
        yield return ("d179-initializer-list", InitializerList);
        yield return ("d179-allocator-owned-object", AllocatorOwnedObject);
        yield return ("d179-own-allocation-handle", OwnAllocationHandle);
        yield return ("d179-constructor-keeps-stream", ConstructorKeepsStream);
        yield return ("d179-unnamed-template-base", UnnamedTemplateBase);
        yield return ("d179-moved-numeric-vector", MovedNumericVector);
        yield return ("d179-opaque-iterator-value", OpaqueIteratorValue);
    }

    private static void ContainerBase()
    {
        // BinObjMgt_RRelocationTable derives from NCollection_DataMap<int, Handle>; nothing else names that map.
        using var table = new BinObjMgt_RRelocationTable();
        using Handle_TCollection_HAsciiString text = Handle_TCollection_HAsciiString.Create("kept");
        using Handle_Standard_Transient value = text.AsStandard_Transient();
        Require.True(table.Bind(7, value) && table.IsBound(7) && !table.IsBound(8), "Inherited map binding differs.");
        using Handle_Standard_Transient found = table.Find(7);
        Require.True(found.IsSameHandle(value) && table.Extent() == 1, "Inherited map value differs.");
        table.Clear();
        Require.True(table.Extent() == 0, "Derived Clear did not empty the map.");
    }

    private static void DefaultHashKey()
    {
        using var map = new NCollection_Map_BOPDS_Pair();
        using var first = new BOPDS_Pair(2, 5);
        using var same = new BOPDS_Pair(5, 2);
        using var other = new BOPDS_Pair(2, 6);
        Require.True(map.Add(first) && !map.Add(same) && map.Add(other), "Native hash/equality differs.");
        Require.True(map.Extent() == 2 && map.Contains(same) && map.Remove(first) && !map.Contains(same), "Map content differs.");
    }

    private static void MemberTemplateIterator()
    {
        var array = new NCollection_DynamicArray_int_();
        for (int value = 1; value <= 300; value++)
            array.Append(value);
        int sum = 0;
        using var iterator = array.begin();
        using var end = array.end();
        for (; iterator.OperatorNotEqual(end); iterator.OperatorIncrement())
            sum += iterator.OperatorDereference();
        Require.True(sum == 300 * 301 / 2 && end.OperatorSubtract(iterator) == 0, "Iterated values differ.");
        array.Dispose();
        Require.Throws<ObjectDisposedException>(() => iterator.OperatorDereference());
        Require.Throws<ObjectDisposedException>(() => end.OperatorNotEqual(iterator));
    }

    private static void InlineOuterView()
    {
        var graph = new BRepGraph();
        using var topology = graph.Topo();
        using var edges = topology.Edges();
        Require.True(edges.Nb() == 0 && edges.NbActive() == 0, "Empty graph has edges.");
        using var start = edges.StartId();
        using var last = edges.EndId();
        Require.True(start.GetField_Index() == last.GetField_Index(), "Empty edge range differs.");
        graph.Dispose();
        Require.Throws<ObjectDisposedException>(() => edges.Nb());
    }

    private static void PinnedArray()
    {
        // The arrays are pinned for one call; their lengths are the caller's contract.
        byte[] data = [1, 2, 3, 250, 251];
        using TCollection_AsciiString encoded = FSD_Base64.Encode(data, (ulong)data.Length);
        Require.True(encoded.ToCString() == Convert.ToBase64String(data), "Encoded bytes differ.");
        const string text = "0123abcd-4567-89ab-cdef-0123456789ab";
        using var guid = new Standard_GUID(text);
        var characters = new byte[64];
        guid.ToCString(characters);
        Require.True(string.Equals(text, System.Text.Encoding.ASCII.GetString(characters, 0, 36), StringComparison.OrdinalIgnoreCase),
            "Native writes into the pinned array are not visible.");
    }

    private static void AddressResult()
    {
        using var values = new NCollection_LinearVector_int_();
        values.Append(4);
        values.Append(7);
        nint address = values.Data();
        Require.True(address != 0 && System.Runtime.InteropServices.Marshal.ReadInt32(address, sizeof(int)) == 7,
            "Returned address does not point to the elements.");
        GC.KeepAlive(values);
    }

    private static void AddressReference()
    {
        nint buffer = System.Runtime.InteropServices.Marshal.AllocHGlobal(128);
        try
        {
            nint address = buffer;
            Require.True(OSD.RealToCString(1.5, ref address) && address == buffer, "The caller's address changed.");
            string text = System.Runtime.InteropServices.Marshal.PtrToStringAnsi(buffer)!;
            Require.Near(1.5, double.Parse(text, System.Globalization.CultureInfo.InvariantCulture));
        }
        finally { System.Runtime.InteropServices.Marshal.FreeHGlobal(buffer); }
    }

    private static void NullableTransientPointer()
    {
        // A null Handle is the original null pointer; an uninitialized sampler releases nothing.
        using Handle_Graphic3d_TextureParams parameters = Handle_Graphic3d_TextureParams.Create();
        using Handle_OpenGl_Sampler sampler = Handle_OpenGl_Sampler.Create(parameters);
        using var context = new Handle_OpenGl_Context();
        Require.True(context.IsNull(), "Default Handle is not null.");
        sampler.Release(context);
        Require.True(!sampler.IsNull(), "Sampler Handle was lost.");
    }

    private static void ReceiverHoldsArgument()
    {
        // Extrema_ExtPS keeps the raw address of its surface; the proxy holds a shared Handle.
        using var tool = new Extrema_ExtPS();
        Initialize(tool);
        GC.Collect();
        GC.WaitForPendingFinalizers();
        using var point = new gp_Pnt(0, 0, 5);
        tool.Perform(point);
        Require.True(tool.IsDone() && tool.NbExt() == 1, "Distance to the retained surface was not computed.");
        Require.Near(25, tool.SquareDistance(1), 1e-6);

        static void Initialize(Extrema_ExtPS tool)
        {
            using Handle_Geom_Plane plane = Handle_Geom_Plane.Create(0, 0, 1, 0);
            using Handle_Geom_Surface surface = plane.AsGeom_Surface();
            using Handle_GeomAdaptor_Surface adaptor = Handle_GeomAdaptor_Surface.Create(surface);
            using Handle_Adaptor3d_Surface original = adaptor.AsAdaptor3d_Surface();
            tool.Initialize(original, -10, 10, -10, 10, 1e-7, 1e-7);
        }
    }

    private static void UsingDirectiveBase()
    {
        // MathOpt::GlobalConfig derives from MathUtils::NDimConfig through a using-directive.
        using var config = new MathOpt_GlobalConfig();
        Require.Near(0.9, config.GetField_CrossoverProb());
        config.SetField_CrossoverProb(0.5);
        Require.Near(0.5, config.GetField_CrossoverProb());
        Require.True(config is MathUtils_NDimConfig, "Inherited configuration base is absent.");
    }

    private static void UsedTemplateInstance()
    {
        // Bnd_Tools names BVH_Box<double, 3> only as a result; its base is a partial specialization.
        using var low = new gp_Pnt(0, 0, 0);
        using var high = new gp_Pnt(1, 2, 3);
        using var bounds = new Bnd_Box(low, high);
        using BVH_Box_double_3_ box = Bnd_Tools.Bnd2BVH(bounds);
        Require.True(box.IsValid(), "Converted box is empty.");
        using var empty = new BVH_Box_double_3_();
        Require.True(!empty.IsValid(), "Default box is not empty.");
    }

    private static void SizeResult()
    {
        ulong limit = NCollection_LinearVector_int_.MaxSize();
        Require.True(limit > uint.MaxValue, "size_t result is truncated to 32 bits.");
        using var values = new NCollection_LinearVector_int_();
        values.Append(4);
        Require.True(values.Size() == 1ul && values.Value(0ul) == 4, "Linear vector content differs.");
    }

    private static void FunctionAddressField()
    {
        // The table is only stored and read; no entry is ever called here.
        using var table = new OpenGl_GlFunctions();
        table.SetField_glClear(0);
        Require.True(table.GetField_glClear() == 0, "Cleared entry is not null.");
        nint address = System.Runtime.InteropServices.NativeLibrary.GetExport(
            System.Runtime.InteropServices.NativeLibrary.Load(OperatingSystem.IsWindows() ? "kernel32.dll" : "libc.so.6"),
            OperatingSystem.IsWindows() ? "GetCurrentProcessId" : "getpid");
        table.SetField_glClear(address);
        Require.True(table.GetField_glClear() == address, "Stored entry address differs.");
        table.SetField_glClear(0);
        Require.True(table.GetField_glClear() == 0, "Entry was not reset to null.");
    }

    private static void Char16Scalar()
    {
        // One char16_t is one UTF-16 code unit: a lone surrogate half crosses unchanged.
        using var text = TCollection_ExtendedString.FromUtf8("A😀");
        Require.True(text.Value(1) == 'A', "char16_t result differs.");
        Require.True(text.Value(2) == '\uD83D' && text.Value(3) == '\uDE00', "Surrogate code units differ.");
    }

    private static void OptionalValue()
    {
        using var empty = new Bnd_Range();
        using var none = empty.Min();
        Require.True(!none.HasValue(), "Void range minimum has a value.");
        Require.Throws<InvalidOperationException>(() => none.Value());
        using var range = new Bnd_Range(1, 3);
        using var center = range.Center();
        Require.True(center.HasValue(), "Range center is empty.");
        Require.Near(2, center.Value());
        using var owned = new std_optional_double(5);
        owned.Reset();
        Require.True(!owned.HasValue(), "Reset optional still has a value.");
    }

    private static void AliasTemplateInstances()
    {
        // TColStd_PackedMapOfInteger = NCollection_PackedMap<int>; BRepGraph_EdgeId = Typed<Kind::Edge>.
        using var map = new NCollection_PackedMap_int_();
        Require.True(map.Add(3) && map.Add(7) && !map.Add(3), "Packed map insertion differs.");
        Require.True(map.Extent() == 2 && map.Contains(7) && !map.Contains(5), "Packed map content differs.");
        using var edge = new BRepGraph_NodeId_Typed_BRepGraph_NodeId_Kind_Edge_(5u);
        Require.True(edge.IsValid() && edge.GetField_Index() == 5u, "Typed edge id differs.");
        using var invalid = new BRepGraph_NodeId_Typed_BRepGraph_NodeId_Kind_Edge_();
        Require.True(!invalid.IsValid(), "Default typed id is valid.");
        Require.True(BRepGraph_NodeId_Typed_BRepGraph_NodeId_Kind_Edge_.GetField_THE_INVALID_INDEX() == uint.MaxValue,
            "Typed id invalid index differs.");
    }

    private static void MathVector()
    {
        using var source = new gp_XYZ(1, 2, 3);
        using var vector = new math_VectorBase_double_(source);
        Require.True(vector.Length() == 3, "math_Vector length differs.");
        Require.Near(2, vector.Value(vector.Lower() + 1));
        Require.Near(Math.Sqrt(14), vector.Norm());
        vector.Init(5);
        Require.Near(5, vector.Value(vector.Upper()));
    }

    private static void CStringResult()
    {
        string? name = Message.MetricToString(Message_MetricType.Message_MetricType_ThreadCPUUserTime);
        Require.True(!string.IsNullOrEmpty(name), "Metric name snapshot is empty.");
        Require.True(name == Message.MetricToString(Message_MetricType.Message_MetricType_ThreadCPUUserTime),
            "Repeated metric name snapshots differ.");
    }

    private static void Utf16Strings()
    {
        const string value = "中文 日本語 😀";
        using var text = TCollection_ExtendedString.FromUtf8(value);
        Require.True(text.ToExtString() == value, "UTF-16 result does not round-trip.");
        Require.True(text.EndsWith("😀"), "UTF-16 argument comparison failed.");
        Require.True(!text.EndsWith("中文"), "UTF-16 argument comparison accepted a wrong suffix.");
    }

    private static void StringView()
    {
        using var text = new TCollection_AsciiString("OCCT view");
        Require.True(TCollection_AsciiString.IsEqual("OCCT view", text), "string_view equality failed.");
        Require.True(!TCollection_AsciiString.IsEqual("OCCT", text), "string_view equality accepted a prefix.");
    }

    private static void BorrowedView()
    {
        string directory = Path.Combine(Path.GetTempPath(), "occt-d179-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        try
        {
            File.WriteAllText(Path.Combine(directory, "a.txt"), "a");
            using var mask = new TCollection_AsciiString("*.txt");
            using var name = new TCollection_AsciiString(directory.Replace('\\', '/') + "/");
            var path = new OSD_Path(name);
            using var iterator = OSD_DirectoryIterator.Create(path, mask);
            _ = iterator.More();
            path.Dispose();
            Require.Throws<ObjectDisposedException>(() => iterator.More());
            Require.Throws<ObjectDisposedException>(() => iterator.Next());
        }
        finally
        {
            Directory.Delete(directory, true);
        }
    }

    private static void MoveConstructorOfCopy()
    {
        using var source = new NCollection_DynamicArray_int_();
        source.Append(4);
        source.Append(9);
        using var moved = NCollection_DynamicArray_int_.CreateOverload(source);
        Require.True(moved.Length() == 2 && moved.Value(1) == 9, "Moved array content differs.");
        Require.True(source.Length() == 2, "The caller's copyable object was moved from.");
    }

    private static void MoveOnlyObject()
    {
        var source = new BRepGraph();
        int roots; using (var ids = source.RootProductIds()) roots = (int)ids.Size();
        using var target = BRepGraph.Create(source);
        Check(target, roots);
        source.Dispose();
        Check(target, roots);

        static void Check(BRepGraph graph, int expected)
        {
            using var ids = graph.RootProductIds();
            Require.True((int)ids.Size() == expected, "The moved graph state differs.");
        }
    }

    private static void TextStreamArgument()
    {
        using var source = new gp_Pnt(1.5, -2, 3);
        using var target = new gp_Pnt();
        int position = 1;
        Require.True(target.InitFromJson(source.DumpJson(), ref position), "JSON text was rejected.");
        Require.Near(0, source.Distance(target));
        Require.True(position > 1, "The stream position was not advanced.");
    }

    private static void StringViewConstructor()
    {
        using var ascii = TCollection_AsciiString.CreateOverload("view text");
        Require.True(ascii.ToCString() == "view text", "string_view constructor text differs.");
#if OCCT_WINDOWS
        using var text = TCollection_ExtendedString.FromUtf8("中文 😀");
        Require.True(text.OperatorConvertTo_std__basic_string_view_char16_t_() == "中文 😀", "UTF-16 view result differs.");
#endif
    }

    private static void StandardValues()
    {
        using var pair = new std_pair_double_double(1, 2);
        pair.SetSecond(5);
        using var copy = new std_pair_double_double(pair);
        pair.SetFirst(7);
        Require.Near(1, copy.GetFirst());
        Require.Near(5, copy.GetSecond());
        using var array = new std_array_double_3();
        Require.True(array.Size() == 3, "std::array extent differs.");
        Require.Near(0, array.Value(2));
        array.SetValue(2, 4.5);
        Require.Near(4.5, array.Value(2));
        Require.Throws<ArgumentOutOfRangeException>(() => array.Value(3));
        using var complex = new std_complex_double(3, -4);
        Require.Near(-4, complex.Imaginary());
        using var bits = new std_bitset_18();
        bits.Set(17, true);
        Require.True(bits.Test(17) && !bits.Test(0) && bits.Count() == 1 && bits.Size() == 18, "std::bitset differs.");
    }

    private static void SharedContainer()
    {
        using var values = new NCollection_List_int();
        values.Append(3);
        values.Append(8);
        using var shared = Handle_NCollection_Shared_NCollection_List_int__.Create();
        shared.AssignContainer(values);
        values.Clear();
        using var copy = shared.CopyContainer();
        Require.True(copy.Size() == 2 && copy.Last() == 8, "Shared container content differs.");
        using var empty = new Handle_NCollection_Shared_NCollection_List_int__();
        Require.Throws<InvalidOperationException>(() => empty.CopyContainer());
    }

    private static void PostfixIncrement()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var explorer = new TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE);
        using var iterator = NCollection_ForwardRangeIterator_TopExp_Explorer_.Create(explorer);
        using TopoDS_Shape first = explorer.Current();
        using TopoDS_Shape before = iterator.OperatorIncrement(0);
        using TopoDS_Shape after = iterator.OperatorDereference();
        Require.True(before.IsSame(first) && !after.IsSame(first), "Postfix increment value differs.");
    }

    private static void NonOwningReference()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        _ = builder;
        using Handle_Geom_Plane plane = Handle_Geom_Plane.Create(0, 0, 1, 0);
        using Handle_Geom_Surface surface = plane.AsGeom_Surface();
        using var point = new gp_Pnt(0, 0, 5);
        var tool = new GeomAPI_ProjectPointOnSurf(point, surface);
        Extrema_ExtPS extrema = tool.Extrema();
        Require.True(extrema.IsDone() && extrema.NbExt() == tool.NbPoints(), "The referenced object differs.");
        extrema.Dispose();
        Require.True(tool.NbPoints() == 1, "Disposing a non-owning proxy destroyed its object.");
        Extrema_ExtPS again = tool.Extrema();
        tool.Dispose();
        Require.Throws<ObjectDisposedException>(() => again.IsDone());
    }

    private static void VtkObject()
    {
        using var source = IVtkTools_ShapeDataSource.New();
        Require.True(source.IsA("vtkPolyDataAlgorithm") == 1 && source.IsA("vtkActor") == 0, "VTK type query differs.");
        source.FastTransformModeOn();
        using var other = source.NewInstance();
        Require.True(other.IsA("IVtkTools_ShapeDataSource") == 1, "VTK instance type differs.");
        using var filter = IVtkTools_DisplayModeFilter.New();
        Require.True(filter.IsA("IVtkTools_SubPolyDataFilter") == 1, "VTK derived type query differs.");
    }

    private static void SharedFileStream()
    {
        // std::ios bits of the native library: out | binary and in | binary.
        (int write, int read) = OperatingSystem.IsWindows() ? (0x22, 0x21) : (0x14, 0x0C);
        string path = Path.Combine(Path.GetTempPath(), "occt-d179-" + Guid.NewGuid().ToString("N") + ".bin");
        byte[] content = { 0, 1, 2, 250, 10, 13 };
        try
        {
            using Handle_OSD_LocalFileSystem files = Handle_OSD_LocalFileSystem.Create();
            using var url = new TCollection_AsciiString(path);
            using (NativeObject output = files.OpenOStream(url, write))
            {
                Require.True(!output.IsNull() && output.Address() != 0 && output.Target() != 0, "Output stream is null.");
                output.Write(content);
                Require.Throws<ApplicationException>(() => output.Read(1));
            }
            NativeObject input = files.OpenIStream(url, read);
            Require.True(input.Read(100).AsSpan().SequenceEqual(content), "Shared stream bytes differ.");
            files.Dispose();
            Require.Throws<ObjectDisposedException>(() => input.Read(1));
        }
        finally
        {
            File.Delete(path);
        }
    }

    private static void VariadicCalls()
    {
        using var values = new NCollection_Array1_double(1, 2);
        values.SetValue(1, 1.5);
        values.SetValue(2, 2.5);
        Require.True(Standard_Dump.DumpRealValues(values) == "1.5, 2.5", "Variadic values differ.");
        using var read = new NCollection_Array1_double(1, 2);
        using var text = new TCollection_AsciiString("[7.25, 8.5]");
        int position = 1;
        Require.True(Standard_Dump.InitRealValues(text, ref position, read), "Variadic output call failed.");
        Require.True(read.Value(1) == 7.25 && read.Value(2) == 8.5, "Variadic output values differ.");
        // The text is data, never a format string.
        var buffer = new byte[32];
        Require.True(OCCTFoundationFunctions.Sprintf(buffer, "50%d%n") == 6, "Formatted length differs.");
        Require.True(System.Text.Encoding.UTF8.GetString(buffer, 0, 6) == "50%d%n" && buffer[6] == 0, "Formatted text differs.");
        using var many = new NCollection_Array1_double(1, 33);
        Require.Throws<ArgumentException>(() => Standard_Dump.DumpRealValues(many));
    }

    private static void InitializerList()
    {
        using var values = new NCollection_Array1_double(1, 3);
        values.SetValue(1, 1);
        values.SetValue(2, 2);
        values.SetValue(3, 3);
        using var polynomial = new MathUtils_Polynomial(values);
        Require.True(polynomial.Degree() == 2 && polynomial.Coefficient(0) == 1 && polynomial.Coefficient(2) == 3, "Initializer list differs.");
        double result = 0;
        Require.True(polynomial.Value(2, ref result) && result == 17, "Polynomial value differs.");
    }

    private static void AllocatorOwnedObject()
    {
        using var first = new NCollection_SeqNode();
        using var second = new NCollection_SeqNode();
        Require.True(first.Next() == 0, "A new node is linked.");
        first.SetNext(second);
        second.SetPrevious(first);
        Require.True(first.Next() != 0 && second.Previous() != 0 && first.Next() != second.Previous(), "Node links differ.");
        using var range = new Message_ProgressRange();
        using var scope = new Message_LazyProgressScope(range, "lazy", 10, 2);
        Require.True(scope.More(), "A new lazy scope is aborted.");
    }

    private static void OwnAllocationHandle()
    {
        using Handle_NCollection_IncAllocator allocator = Handle_NCollection_IncAllocator.Create();
        using Handle_BRepMeshData_Curve curve = Handle_BRepMeshData_Curve.Create(allocator);
        using var point = new gp_Pnt(1, 2, 3);
        curve.AddPoint(point, 0.5);
        using gp_Pnt stored = curve.GetPoint(0);
        Require.True(curve.ParametersNb() == 1 && curve.GetParameter(0) == 0.5 && stored.Z() == 3, "Curve data differs.");
        using Handle_BRepMeshData_Curve shared = curve.Share();
        Require.True(shared.GetRefCount() == 2, "Handle count differs.");
    }

    private static void ConstructorKeepsStream()
    {
        var stream = new NativeMemoryStream();
        using NativeMemoryStream observer = stream.Share();
        using BinTools_OStream output = BinTools_OStream.Create(stream);
        stream.Dispose();
        output.PutBools(true, false, true);
        Require.True(observer.Length() == 1, "The kept stream was not written.");
        using BinTools_IStream input = BinTools_IStream.Create(observer);
        bool first = false, second = true, third = false;
        input.ReadBools(ref first, ref second, ref third);
        Require.True(first && !second && third, "The kept stream was not read.");
        using var path = new TCollection_AsciiString("part.stp");
        using DE_Provider_ReadStreamNode node = DE_Provider_ReadStreamNode.Create(path, observer);
        Require.True(node.GetField_Stream() != 0, "The stream field has no address.");
    }

    private static void UnnamedTemplateBase()
    {
        using Handle_StdLPersistent_Value_Integer value = Handle_StdLPersistent_Value_Integer.Create();
        Require.True(value.PName() == "PDataStd_Integer", "Persistent name differs.");
        using Handle_TDF_Attribute attribute = value.CreateAttribute();
        using Handle_StdObjMgt_Persistent persistent = value.AsStdObjMgt_Persistent();
        Require.True(!attribute.IsNull() && !persistent.IsNull() && persistent.PName() == "PDataStd_Integer", "Persistent base differs.");
    }

    private static void MovedNumericVector()
    {
        using var source = new math_VectorBase_double_(1, 3, 4.5);
        using math_VectorBase_double_ moved = math_VectorBase_double_.CreateOverload(source);
        Require.True(moved.Value(3) == 4.5 && source.Value(1) == 4.5, "A move must take a temporary copy.");
        double[] data = { 1, 2, 3 };
        var pin = System.Runtime.InteropServices.GCHandle.Alloc(data, System.Runtime.InteropServices.GCHandleType.Pinned);
        try
        {
            using var view = new math_VectorBase_double_(pin.AddrOfPinnedObject(), 1, 3);
            Require.True(view.Value(2) == 2, "Wrapped values differ.");
        }
        finally
        {
            pin.Free();
        }
    }

    private static void OpaqueIteratorValue()
    {
        var scene = new VrmlData_Scene();
        NativeObject iterator = scene.NamedNodesIterator();
        Require.True(iterator.Address() != 0, "An opaque value has an address.");
        Require.Throws<ApplicationException>(() => iterator.Write(new byte[] { 1 }));
        scene.Dispose();
        Require.Throws<ObjectDisposedException>(() => iterator.Address());
    }
}
