using OCCT;

internal static class ModelingCases
{
    // Millimetres and cubic millimetres for these fixed fixtures.
    private const double LengthTolerance = 1e-6;
    private const double VolumeTolerance = 1e-5;

    internal static IEnumerable<(string, Action)> All(string work)
    {
        yield return ("box-solid-validity-volume-bounds", Box);
        yield return ("boolean-overlapping-boxes", Overlap);
        yield return ("boolean-disjoint-boxes", Disjoint);
        yield return ("boolean-null-input-error-and-recovery", FailedBoolean);
        yield return ("shape-translation-and-independent-result", Transform);
        yield return ("single-edge-fillet-and-chamfer", EdgeTreatments);
        yield return ("shape-healing-valid-shape", Heal);
        yield return ("step-unicode-roundtrip", () => StepRoundTrip(work));
        yield return ("step-invalid-input-and-recovery", () => InvalidStep(work));
        yield return ("repeated-step-roundtrips", () => RepeatedStep(work));
    }

    internal static void Volume(TopoDS_Shape shape, double expected)
    {
        using var properties = new GProp_GProps();
        BRepGProp.VolumeProperties(shape, properties, true, false, false);
        Require.Near(expected, properties.Mass(), VolumeTolerance);
    }
    internal static void Valid(TopoDS_Shape shape)
    {
        Require.True(!shape.IsNull(), "Expected a non-null result.");
        using var analyzer = new BRepCheck_Analyzer(shape);
        Require.True(analyzer.IsValid(), "BRepCheck reports an invalid result.");
    }
    internal static double[] Bounds(TopoDS_Shape shape)
    {
        using var bounds = new Bnd_Box();
        BRepBndLib.AddOptimal(shape, bounds, false, false);
        double x0 = 0, y0 = 0, z0 = 0, x1 = 0, y1 = 0, z1 = 0;
        bounds.Get(ref x0, ref y0, ref z0, ref x1, ref y1, ref z1);
        return [x0, y0, z0, x1, y1, z1];
    }
    private static void Box()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        Require.True(builder.IsDone(), "Box builder is not done.");
        Require.True(shape.ShapeType() == TopAbs_ShapeEnum.TopAbs_SOLID, "Box must be a solid.");
        Valid(shape); Volume(shape, 6000);
        double[] expected = [0, 0, 0, 10, 20, 30], actual = Bounds(shape);
        for (int index = 0; index < expected.Length; ++index)
            Require.Near(expected[index], actual[index], LengthTolerance);
    }
    private static void Overlap()
    {
        using var a = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var origin = new gp_Pnt(5, 0, 0);
        using var b = new BRepPrimAPI_MakeBox(origin, 10, 20, 30);
        using var sa = a.Shape(); using var sb = b.Shape();
        using var common = new BRepAlgoAPI_Common(sa, sb);
        using var fuse = new BRepAlgoAPI_Fuse(sa, sb);
        using var cut = new BRepAlgoAPI_Cut(sa, sb);
        Require.True(common.IsDone() && !common.HasErrors(), "Common failed.");
        Require.True(fuse.IsDone() && !fuse.HasErrors(), "Fuse failed.");
        Require.True(cut.IsDone() && !cut.HasErrors(), "Cut failed.");
        using var intersection = common.Shape(); using var union = fuse.Shape(); using var difference = cut.Shape();
        Valid(intersection); Valid(union); Valid(difference);
        Volume(intersection, 3000); Volume(union, 9000); Volume(difference, 3000);
    }
    private static void Disjoint()
    {
        using var a = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var origin = new gp_Pnt(30, 0, 0);
        using var b = new BRepPrimAPI_MakeBox(origin, 10, 20, 30);
        using var sa = a.Shape(); using var sb = b.Shape();
        using var common = new BRepAlgoAPI_Common(sa, sb);
        using var fuse = new BRepAlgoAPI_Fuse(sa, sb);
        using var cut = new BRepAlgoAPI_Cut(sa, sb);
        Require.True(common.IsDone() && !common.HasErrors(), "Disjoint common is a valid empty result.");
        Require.True(fuse.IsDone() && !fuse.HasErrors(), "Disjoint fuse failed.");
        Require.True(cut.IsDone() && !cut.HasErrors(), "Disjoint cut failed.");
        using var empty = common.Shape(); using var union = fuse.Shape(); using var difference = cut.Shape();
        Valid(empty); Valid(union); Valid(difference);
        Volume(empty, 0); Volume(union, 12000); Volume(difference, 6000);
    }
    private static void FailedBoolean()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var empty = new TopoDS_Shape();
        using var failed = new BRepAlgoAPI_Common(shape, empty);
        Require.True(failed.HasErrors() && !failed.IsDone(), "Null input must retain the native error status.");
        using var recovered = new BRepAlgoAPI_Common(shape, shape);
        Require.True(recovered.IsDone() && !recovered.HasErrors(), "Error leaked into the next operation.");
        using var result = recovered.Shape();
        Valid(result); Volume(result, 6000);
    }
    private static void Transform()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var original = builder.Shape();
        using var transform = new gp_Trsf();
        using var vector = new gp_Vec(100, -50, 25);
        transform.SetTranslation(vector);
        using var operation = new BRepBuilderAPI_Transform(original, transform, true, false);
        Require.True(operation.IsDone(), "Transform did not complete.");
        using var result = operation.Shape();
        operation.Dispose(); builder.Dispose(); transform.Dispose();
        Valid(result); Volume(result, 6000);
        double[] before = Bounds(original), after = Bounds(result), translation = [100, -50, 25];
        for (int index = 0; index < 6; ++index)
            Require.Near(before[index] + translation[index % 3], after[index], LengthTolerance);
    }
    private static void EdgeTreatments()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var original = builder.Shape();
        using var explorer = new TopExp_Explorer(original, TopAbs_ShapeEnum.TopAbs_EDGE);
        Require.True(explorer.More(), "Box has no edge.");
        using var current = explorer.Current();
        using var edge = TopoDSFunctions.Edge(current);
        using var length = new GProp_GProps();
        BRepGProp.LinearProperties(edge, length);
        double edgeLength = length.Mass();
        const double radius = 1, distance = 1;
        using var fillet = new BRepFilletAPI_MakeFillet(original);
        fillet.Add(radius, edge); fillet.Build();
        Require.True(fillet.IsDone(), "Single-edge fillet failed.");
        using var rounded = fillet.Shape();
        Valid(rounded);
        Volume(rounded, 6000 - (1 - Math.PI / 4) * radius * radius * edgeLength);
        using var chamfer = new BRepFilletAPI_MakeChamfer(original);
        chamfer.Add(distance, edge); chamfer.Build();
        Require.True(chamfer.IsDone(), "Symmetric single-edge chamfer failed.");
        using var beveled = chamfer.Shape();
        Valid(beveled); Volume(beveled, 6000 - distance * distance * edgeLength / 2);
        Volume(original, 6000);
    }
    private static void Heal()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var original = builder.Shape();
        using var fixer = Handle_ShapeFix_Shape.Create(original);
        // Perform reports whether changes occurred; false can mean no fix was needed.
        bool changed = fixer.Perform();
        using var result = fixer.Shape();
        fixer.Dispose();
        Valid(result); Volume(result, 6000);
        Console.WriteLine($"ShapeFix_Shape changed: {changed}");
    }
    private static void RepeatedStep(string work)
    {
        for (int iteration = 0; iteration < 20; ++iteration)
            StepRoundTrip(Path.Combine(work, "repeated", iteration.ToString("D3")));
        // Behavioral repetition is separate from native allocation/leak evidence.
    }
    private static void StepRoundTrip(string work)
    {
        string directory = Path.Combine(work, "中文 日本語 STEP");
        Directory.CreateDirectory(directory);
        string file = Path.Combine(directory, "箱体 10×20×30.step");
        if (File.Exists(file)) throw new IOException("STEP fixture already exists; use a new work directory.");
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var writer = new STEPControl_Writer();
        Require.True(writer.Transfer(shape, STEPControl_StepModelType.STEPControl_AsIs) == IFSelect_ReturnStatus.IFSelect_RetDone, "STEP transfer failed.");
        Require.True(writer.Write(file) == IFSelect_ReturnStatus.IFSelect_RetDone, "STEP write failed.");
        using var reader = new STEPControl_Reader();
        Require.True(reader.ReadFile(file) == IFSelect_ReturnStatus.IFSelect_RetDone, "STEP read failed.");
        Require.True(reader.TransferRoots() > 0, "No STEP roots transferred.");
        // Null until a header protocol is registered (OCCT then reads through a null pointer, see SweepCases.Reviewed).
        using (Handle_StepData_Protocol header = StepData.HeaderProtocol()) Require.True(!header.IsNull(), "STEP header protocol was not registered.");
        using var restored = reader.OneShape();
        reader.Dispose(); writer.Dispose(); builder.Dispose();
        Valid(restored); Volume(restored, 6000);
        double[] before = Bounds(shape), after = Bounds(restored);
        for (int index = 0; index < before.Length; ++index)
            Require.Near(before[index], after[index], LengthTolerance);
    }
    private static void InvalidStep(string work)
    {
        string malformed = Path.Combine(work, "malformed.step");
        File.WriteAllText(malformed, "This is not an ISO-10303-21 STEP file.");
        using var reader = new STEPControl_Reader();
        Require.True(reader.ReadFile(malformed) != IFSelect_ReturnStatus.IFSelect_RetDone, "Malformed STEP unexpectedly read successfully.");
        Require.True(reader.ReadFile(Path.Combine(work, "missing.step")) != IFSelect_ReturnStatus.IFSelect_RetDone, "Missing STEP unexpectedly read successfully.");
        string valid = Path.Combine(work, "中文 日本語 STEP", "箱体 10×20×30.step");
        Require.True(reader.ReadFile(valid) == IFSelect_ReturnStatus.IFSelect_RetDone, "Reader did not recover after failed input.");
        Require.True(reader.TransferRoots() > 0, "Recovered reader has no roots.");
        using var restored = reader.OneShape();
        Valid(restored); Volume(restored, 6000);
    }
}
