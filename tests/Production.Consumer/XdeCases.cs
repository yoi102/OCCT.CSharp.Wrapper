using OCCT;
using OcctSamples;

internal static class XdeCases
{
    internal static IEnumerable<(string, Action)> All(string work)
    {
        yield return ("xde-shared-part-assembly-name-color-location", NativeAssembly);
        yield return ("xde-stepcaf-assembly-semantic-roundtrip", () => StepAssembly(work));
        yield return ("full04-xde-binary-assembly-save-reopen", () => StoredAssembly(work, "BinXCAF", "装配 二进制.xbf"));
        yield return ("full04-xde-xml-assembly-save-reopen", () => StoredAssembly(work, "XmlXCAF", "装配 文本.xml"));
        yield return ("full04-xde-iges-colors-write-read", () => IgesColors(work));
    }

    private static void NativeAssembly()
    {
        using var xde = Handle_XCAFApp_Application.GetApplication();
        using var application = xde.AsTDocStd_Application();
        using var document = AssemblyModel.Create(application);
        try { Inspect(document, XCAFDoc_ColorType.XCAFDoc_ColorGen); }
        finally { application.Close(document); }
    }

    private static void StepAssembly(string work)
    {
        string directory = Path.Combine(work, "装配 STEP 日本語");
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, "两实例 共用零件.step");
        if (File.Exists(path)) throw new IOException("Use a new XDE fixture directory.");
        using var xde = Handle_XCAFApp_Application.GetApplication();
        using var application = xde.AsTDocStd_Application();
        using var document = AssemblyModel.Create(application);
        try
        {
            using var writer = new STEPCAFControl_Writer();
            writer.SetNameMode(true); writer.SetColorMode(true);
            Require.True(writer.Transfer(document), "STEPCAF document transfer failed.");
            var status = writer.Write(path);
            Require.True(status == IFSelect_ReturnStatus.IFSelect_RetDone, $"STEPCAF Write: {status}");
        }
        finally { application.Close(document); }
        document.Dispose();

        using var reopened = OcafDocuments.New(application, "BinXCAF");
        try
        {
            using var reader = new STEPCAFControl_Reader();
            reader.SetNameMode(true); reader.SetColorMode(true);
            var status = reader.ReadFile(path);
            Require.True(status == IFSelect_ReturnStatus.IFSelect_RetDone, $"STEPCAF ReadFile: {status}");
            Require.True(reader.Transfer(reopened), "STEPCAF reader could not transfer document.");
            reader.Dispose();
            // STEP encodes the generic color as surface and curve styles;
            // OCCT's reader restores those two explicit color categories.
            Inspect(reopened, XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorCurv);
        }
        finally { application.Close(reopened); }
    }

    // FULL-04: the whole assembly, with its names, colors and locations, survives a save in either format of XDE.
    private static void StoredAssembly(string work, string format, string file)
    {
        string path = Path.Combine(work, "xde-" + format, file);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        if (File.Exists(path)) throw new IOException("Use a new XDE fixture directory.");
        using var xde = Handle_XCAFApp_Application.GetApplication();
        using var application = xde.AsTDocStd_Application();
        XmlXCAFDrivers.DefineFormat(application);
        using var nativePath = TCollection_ExtendedString.FromUtf8(path);
        using (var document = AssemblyModel.Create(application)) // It defines the binary format.
        {
            try
            {
                using var storage = TCollection_ExtendedString.FromUtf8(format);
                document.ChangeStorageFormat(storage);
                var stored = application.SaveAs(document, nativePath);
                Require.True(stored == PCDM_StoreStatus.PCDM_SS_OK, $"{format} SaveAs: {stored}");
            }
            finally { application.Close(document); }
        }
        byte[] start = new byte[5];
        using (FileStream stream = File.OpenRead(path))
        {
            int offset = 0;
            while (offset < start.Length)
            {
                int read = stream.Read(start, offset, start.Length - offset);
                Require.True(read > 0, $"The {format} file ended after {offset} bytes.");
                offset += read;
            }
        }
        Require.True((format == "XmlXCAF") == start.AsSpan().SequenceEqual("<?xml"u8), $"The {format} file starts with {Convert.ToHexString(start)}.");
        using var reopened = new Handle_TDocStd_Document();
        var status = application.Open(nativePath, reopened);
        Require.True(status == PCDM_ReaderStatus.PCDM_RS_OK && !reopened.IsNull(), $"{format} Open: {status}");
        try { Inspect(reopened, format == "XmlXCAF", XCAFDoc_ColorType.XCAFDoc_ColorGen); }
        finally { application.Close(reopened); }
    }

    // IGES keeps no assembly here, but the geometry, its place and its color.
    private static void IgesColors(string work)
    {
        string path = Path.Combine(work, "xde-iges", "装配 颜色.igs");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        if (File.Exists(path)) throw new IOException("Use a new XDE fixture directory.");
        using var xde = Handle_XCAFApp_Application.GetApplication();
        using var application = xde.AsTDocStd_Application();
        using (var document = AssemblyModel.Create(application))
        {
            try
            {
                using var writer = new IGESCAFControl_Writer();
                writer.SetColorMode(true); writer.SetNameMode(true);
                Require.True(writer.Perform(document, path), "IGESCAF could not write the document.");
            }
            finally { application.Close(document); }
        }
        using var reopened = OcafDocuments.New(application, "BinXCAF");
        try
        {
            using var reader = new IGESCAFControl_Reader();
            reader.SetColorMode(true); reader.SetNameMode(true);
            Require.True(reader.Perform(path, reopened), "IGESCAF could not read the document.");
            using var main = reopened.Main();
            using var shapes = Handle_XCAFDoc_DocumentTool.ShapeTool(main);
            using var free = new NCollection_Sequence_TDF_Label();
            shapes.GetFreeShapes(free);
            Require.True(free.Length() > 0, "The IGES file gave no shape.");
            double[] low = [double.MaxValue, double.MaxValue, double.MaxValue], high = [double.MinValue, double.MinValue, double.MinValue];
            for (int i = 1; i <= free.Length(); i++)
            {
                using var label = free.Value(i);
                using var shape = Handle_XCAFDoc_ShapeTool.GetShape(label);
                double[] bounds = ModelingCases.Bounds(shape);
                for (int k = 0; k < 3; k++) { low[k] = Math.Min(low[k], bounds[k]); high[k] = Math.Max(high[k], bounds[k + 3]); }
            }
            double[] expected = [40, 20, 30];
            for (int k = 0; k < 3; k++) { Require.Near(0, low[k], 1e-4); Require.Near(expected[k], high[k], 1e-4); }
            using var colors = Handle_XCAFDoc_DocumentTool.ColorTool(main);
            using var labels = new NCollection_Sequence_TDF_Label();
            colors.GetColors(labels);
            Require.True(labels.Length() == 1, $"The IGES file gave {labels.Length()} colors instead of one.");
            using var found = labels.Value(1);
            using var color = new Quantity_Color();
            Require.True(Handle_XCAFDoc_ColorTool.GetColor(found, color), "The color label is empty.");
            Require.Near(0.25, color.Red(), 1e-3); Require.Near(0.5, color.Green(), 1e-3); Require.Near(0.75, color.Blue(), 1e-3);
        }
        finally { application.Close(reopened); }
    }

    private static void Inspect(Handle_TDocStd_Document document, params XCAFDoc_ColorType[] colorTypes) => Inspect(document, false, colorTypes);

    // The XML format keeps only the named color next to the given one (XmlMXCAFDoc_ColorDriver stores GetNOC()).
    private static void Inspect(Handle_TDocStd_Document document, bool namedColor, params XCAFDoc_ColorType[] colorTypes)
    {
        using var given = new Quantity_Color(0.25, 0.5, 0.75, Quantity_TypeOfColor.Quantity_TOC_RGB);
        using var expectedColor = namedColor ? new Quantity_Color(given.Name()) : new Quantity_Color(given);
        using var main = document.Main();
        using var shapes = Handle_XCAFDoc_DocumentTool.ShapeTool(main);
        using var free = new NCollection_Sequence_TDF_Label();
        shapes.GetFreeShapes(free);
        Require.True(free.Length() == 1, "Expected one free assembly root.");
        using var assembly = free.Value(1);
        Require.True(Handle_XCAFDoc_ShapeTool.IsAssembly(assembly), "Root is not an assembly.");
        Require.True(OcafDocuments.Name(assembly) == AssemblyModel.AssemblyName, "Assembly name differs.");
        using var components = new NCollection_Sequence_TDF_Label();
        Require.True(Handle_XCAFDoc_ShapeTool.GetComponents(assembly, components, false), "Cannot enumerate components.");
        Require.True(components.Length() == 2, "Expected two component occurrences.");
        using var firstDefinition = new TDF_Label();
        var offsets = new List<double>();
        var names = new HashSet<string>(StringComparer.Ordinal);
        for (int index = 1; index <= components.Length(); ++index)
        {
            using var component = components.Value(index);
            using var definition = new TDF_Label();
            Require.True(Handle_XCAFDoc_ShapeTool.GetReferredShape(component, definition), "Occurrence has no referenced part.");
            if (index == 1)
                Require.True(Handle_XCAFDoc_ShapeTool.GetReferredShape(component, firstDefinition), "First referenced part is absent.");
            else
                Require.True(firstDefinition.IsEqual(definition), "Occurrences no longer share the same part definition.");
            Require.True(OcafDocuments.Name(definition) == AssemblyModel.PartName, "Part name differs.");
            names.Add(OcafDocuments.Name(component));
            foreach (XCAFDoc_ColorType colorType in colorTypes)
            {
                using var color = new Quantity_Color();
                Require.True(Handle_XCAFDoc_ColorTool.GetColor(definition, colorType, color), $"Part {colorType} color is absent.");
                Require.Near(expectedColor.Red(), color.Red(), 1e-6);
                Require.Near(expectedColor.Green(), color.Green(), 1e-6);
                Require.Near(expectedColor.Blue(), color.Blue(), 1e-6);
            }
            using var location = Handle_XCAFDoc_ShapeTool.GetLocation(component);
            using var transform = location.Transformation();
            using var origin = new gp_Pnt();
            using var translated = origin.Transformed(transform);
            offsets.Add(translated.X());
            Require.Near(0, translated.Y(), 1e-6); Require.Near(0, translated.Z(), 1e-6);
            using var part = Handle_XCAFDoc_ShapeTool.GetShape(component);
            ModelingCases.Valid(part); ModelingCases.Volume(part, 6000);
        }
        offsets.Sort();
        Require.Near(0, offsets[0], 1e-6); Require.Near(30, offsets[1], 1e-6);
        Require.True(names.SetEquals(["Occurrence A", "Occurrence B"]), "Occurrence names differ.");
        using var whole = Handle_XCAFDoc_ShapeTool.GetShape(assembly);
        ModelingCases.Valid(whole); ModelingCases.Volume(whole, 12000);
        double[] bounds = ModelingCases.Bounds(whole), expected = [0, 0, 0, 40, 20, 30];
        for (int index = 0; index < 6; ++index) Require.Near(expected[index], bounds[index], 1e-6);
    }
}
