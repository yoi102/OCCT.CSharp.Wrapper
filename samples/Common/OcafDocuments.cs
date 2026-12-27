using OCCT;

namespace OcctSamples;

// Consumer orchestration, deliberately outside the generated binding assemblies.
public static class OcafDocuments
{
    public static Handle_TDocStd_Document New(Handle_TDocStd_Application application, string format)
    {
        using var nativeFormat = TCollection_ExtendedString.FromUtf8(format);
        var document = new Handle_TDocStd_Document();
        try
        {
            application.NewDocument(nativeFormat, document);
            if (document.IsNull()) throw new InvalidOperationException("NewDocument returned a null Handle.");
            return document;
        }
        catch { document.Dispose(); throw; }
    }

    public static void SetName(TDF_Label label, string name)
    {
        using var text = TCollection_ExtendedString.FromUtf8(name);
        using var attribute = Handle_TDataStd_Name.Set(label, text);
    }

    public static string Name(TDF_Label label)
    {
        using var id = Handle_TDataStd_Name.GetID();
        using var found = new Handle_TDF_Attribute();
        if (!label.FindAttribute(id, found)) throw new InvalidOperationException("Label has no name attribute.");
        using var name = Handle_TDataStd_Name.DownCast(found);
        if (name.IsNull()) throw new InvalidOperationException("Name GUID has an unexpected attribute type.");
        using var text = name.Get();
        return text.ToUtf8();
    }
}
