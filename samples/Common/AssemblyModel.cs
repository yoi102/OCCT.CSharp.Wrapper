using OCCT;

namespace OcctSamples;

public static class AssemblyModel
{
    public const string AssemblyName = "装配 Assembly 日本語";
    public const string PartName = "零件 Part 日本語";

    public static Handle_TDocStd_Document Create(Handle_TDocStd_Application application)
    {
        BinXCAFDrivers.DefineFormat(application);
        var document = OcafDocuments.New(application, "BinXCAF");
        try
        {
            using var main = document.Main();
            using var shapes = Handle_XCAFDoc_DocumentTool.ShapeTool(main);
            using var colors = Handle_XCAFDoc_DocumentTool.ColorTool(main);
            using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
            using var solid = builder.Shape();
            using var part = shapes.AddShape(solid, false);
            OcafDocuments.SetName(part, PartName);
            using var color = new Quantity_Color(0.25, 0.5, 0.75, Quantity_TypeOfColor.Quantity_TOC_RGB);
            colors.SetColor(part, color, XCAFDoc_ColorType.XCAFDoc_ColorGen);
            using var assembly = shapes.NewShape();
            OcafDocuments.SetName(assembly, AssemblyName);
            using var identity = new TopLoc_Location();
            using var first = shapes.AddComponent(assembly, part, identity);
            OcafDocuments.SetName(first, "Occurrence A");
            using var offset = new gp_Vec(30, 0, 0);
            using var transform = new gp_Trsf();
            transform.SetTranslation(offset);
            using var location = new TopLoc_Location(transform);
            using var second = shapes.AddComponent(assembly, part, location);
            OcafDocuments.SetName(second, "Occurrence B");
            shapes.UpdateAssemblies();
            return document;
        }
        catch
        {
            try { application.Close(document); }
            finally { document.Dispose(); }
            throw;
        }
    }
}
