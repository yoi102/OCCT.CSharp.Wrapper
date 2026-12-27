using OCCT;
using OcctSamples;

internal static class OcafCases
{
    internal static IEnumerable<(string, Action)> All(string work)
    {
        yield return ("ocaf-binary-save-close-reopen-unicode", () => Persistence(work));
        yield return ("ocaf-failed-open-status-and-empty-output", () => MissingDocument(work));
    }

    private static void Persistence(string work)
    {
        string directory = Path.Combine(work, "文档 日本語");
        Directory.CreateDirectory(directory);
        string path = Path.Combine(directory, "事务 数据.cbf");
        if (File.Exists(path)) throw new IOException("Use a fresh OCAF fixture directory.");
        using var application = Handle_TDocStd_Application.Create();
        BinDrivers.DefineFormat(application);
        using var document = OcafDocuments.New(application, "BinOcaf");
        try
        {
            using var main = document.Main();
            using var child = main.FindChild(71);
            OcafDocuments.SetName(child, "齿轮 日本語 😀");
            using var integer = Handle_TDataStd_Integer.Set(child, 2048);
            using var fileName = TCollection_ExtendedString.FromUtf8(path);
            var saved = application.SaveAs(document, fileName);
            Require.True(saved == PCDM_StoreStatus.PCDM_SS_OK, $"OCAF SaveAs: {saved}");
        }
        finally { application.Close(document); }
        document.Dispose();
        using var reopened = new Handle_TDocStd_Document();
        using var nativePath = TCollection_ExtendedString.FromUtf8(path);
        var opened = application.Open(nativePath, reopened);
        Require.True(opened == PCDM_ReaderStatus.PCDM_RS_OK && !reopened.IsNull(), $"OCAF Open: {opened}");
        try
        {
            using var main = reopened.Main();
            using var child = main.FindChild(71, false);
            Require.True(!child.IsNull(), "Persisted label is absent.");
            Require.True(OcafDocuments.Name(child) == "齿轮 日本語 😀", "Persisted Unicode name differs.");
            using var id = Handle_TDataStd_Integer.GetID();
            using var found = new Handle_TDF_Attribute();
            Require.True(child.FindAttribute(id, found), "Persisted integer is absent.");
            using var integer = Handle_TDataStd_Integer.DownCast(found);
            Require.True(integer.Get() == 2048, "Persisted integer value differs.");
        }
        finally { application.Close(reopened); }
    }

    private static void MissingDocument(string work)
    {
        using var application = Handle_TDocStd_Application.Create();
        BinDrivers.DefineFormat(application);
        using var document = new Handle_TDocStd_Document();
        using var missing = TCollection_ExtendedString.FromUtf8(Path.Combine(work, "不存在.cbf"));
        var status = application.Open(missing, document);
        Require.True(status != PCDM_ReaderStatus.PCDM_RS_OK, "Missing OCAF document reported success.");
        Require.True(document.IsNull(), "Failed Open must not expose a usable document.");
    }
}
