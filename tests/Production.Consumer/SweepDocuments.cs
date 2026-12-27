using System.Reflection;
using OCCT;
using OcctSamples;

// Step 13, seventh batch: how documents are stored. A driver that has its table of attribute drivers, a document that an application has saved,
// a plugin that a resource file names, a change that was undone, the attributes of TObj.
internal static partial class SweepCases
{
    private static readonly HashSet<string> DocumentTypes = new(StringComparer.Ordinal)
    {
        "BinDrivers", "BinLDrivers", "BinTObjDrivers", "BinXCAFDrivers", "StdDrivers", "StdLDrivers", "XmlDrivers", "XmlLDrivers", "XmlTObjDrivers", "XmlXCAFDrivers", "Plugin",
        "BinLDrivers_DocumentSection", "BinObjMgt_Persistent", "CDF_DirectoryIterator", "CDM_ReferenceIterator", "Handle_AppStdL_Application", "Handle_AppStd_Application",
        "Handle_BinDrivers_DocumentRetrievalDriver", "Handle_BinDrivers_DocumentStorageDriver", "Handle_BinMDF_DerivedDriver", "Handle_BinTObjDrivers_IntSparseArrayDriver",
        "Handle_BinTObjDrivers_ModelDriver", "Handle_BinTObjDrivers_ObjectDriver", "Handle_BinTObjDrivers_ReferenceDriver", "Handle_BinTObjDrivers_XYZDriver",
        "Handle_BinXCAFDrivers_DocumentRetrievalDriver", "Handle_BinXCAFDrivers_DocumentStorageDriver", "Handle_CDF_Application", "Handle_CDF_Directory", "Handle_CDF_FWOSDriver",
        "Handle_CDF_MetaDataDriver", "Handle_CDF_StoreList", "Handle_CDM_Document", "Handle_PCDM_ReadWriter", "Handle_PCDM_ReadWriter_1", "Handle_PCDM_ReaderFilter",
        "Handle_StdLPersistent_Function", "Handle_StdLPersistent_NamedData", "Handle_StdLPersistent_Real", "Handle_StdLPersistent_TreeNode", "Handle_StdLPersistent_Value_Integer",
        "Handle_StdLPersistent_Value_TagSource", "Handle_StdLPersistent_Variable", "Handle_StdLPersistent_XLink", "Handle_StdObjMgt_SharedObject_SharedBase_TopLoc_Datum3D_",
        "Handle_StdPersistent_DataXtd_Constraint", "Handle_StdPersistent_DataXtd_Geometry", "Handle_StdPersistent_DataXtd_PatternStd", "Handle_StdPersistent_DataXtd_Position",
        "Handle_StdPersistent_Naming_NamedShape", "Handle_StdPersistent_Naming_Naming_1", "Handle_StdPersistent_PPrsStd_AISPresentation",
        "Handle_StdPersistent_PPrsStd_AISPresentation_1", "Handle_StdPersistent_TopLoc_Datum3D", "Handle_StdStorage_TypeData", "Handle_Storage_RootData", "Handle_Storage_Schema",
        "Handle_TDF_DefaultDeltaOnRemoval", "Handle_TDF_DeltaOnForget", "Handle_TDF_DeltaOnRemoval", "Handle_TDataStd_Current", "Handle_TDataStd_TreeNode", "Handle_TDataXtd_Geometry",
        "Handle_TDataXtd_Pattern", "Handle_TDataXtd_PatternStd", "Handle_TDataXtd_Triangulation", "Handle_TDocStd_Application", "Handle_TDocStd_Document", "Handle_TDocStd_Modified",
        "Handle_TDocStd_Owner", "Handle_TDocStd_XLink", "Handle_TFunction_Scope", "Handle_TObj_Application", "Handle_TPrsStd_AISPresentation", "Handle_XCAFApp_Application",
        "Handle_XmlDrivers_DocumentRetrievalDriver", "Handle_XmlDrivers_DocumentStorageDriver", "Handle_XmlLDrivers_DocumentRetrievalDriver", "Handle_XmlMDataStd_ExtStringArrayDriver",
        "Handle_XmlMDataStd_GenericExtStringDriver", "Handle_XmlMNaming_NamedShapeDriver", "Handle_XmlMXCAFDoc_AssemblyItemRefDriver", "Handle_XmlTObjDrivers_DocumentRetrievalDriver",
        "Handle_XmlTObjDrivers_IntSparseArrayDriver", "Handle_XmlTObjDrivers_ModelDriver", "Handle_XmlTObjDrivers_ObjectDriver", "Handle_XmlTObjDrivers_ReferenceDriver",
        "Handle_XmlTObjDrivers_XYZDriver", "Handle_XmlXCAFDrivers_DocumentRetrievalDriver", "StdPersistent_TopLoc",
    };

    // The storage format of each package's factory.
    private static string? FactoryGuid(string owner) => owner switch
    {
        "BinDrivers" or "Plugin" => "03a56835-8269-11d5-aab2-0050044b1af1", "BinLDrivers" => "13a56835-8269-11d5-aab2-0050044b1af1", "BinTObjDrivers" => "f78ff4a2-a779-11d5-aab4-0050044b1af1",
        "BinXCAFDrivers" => "a78ff496-a779-11d5-aab4-0050044b1af1", "StdDrivers" => "ad696001-5b34-11d1-b5ba-00a0c9064368", "StdLDrivers" => "bd696001-5b34-11d1-b5ba-00a0c9064368",
        "XmlDrivers" => "03a56820-8269-11d5-aab2-0050044b1af1", "XmlLDrivers" => "13a56820-8269-11d5-aab2-0050044b1af1",
        "XmlTObjDrivers" => "f78ff4a0-a779-11d5-aab4-0050044b1af1", "XmlXCAFDrivers" => "f78ff496-a779-11d5-aab4-0050044b1af1", _ => null,
    };

    private static Standard_GUID PluginGuid(List<IDisposable> made) // A resource file "Plugin" that names the library of the binary format.
    {
        string guid = FactoryGuid("Plugin")!, directory = Path.Combine(Environment.CurrentDirectory, "workflow-plugin");
        Directory.CreateDirectory(directory);
        File.WriteAllText(Path.Combine(directory, "Plugin"), $"{guid}.Location: TKBin\n");
        Keep(new OSD_Environment(Ascii("CSF_PluginDefaults", made), Ascii(directory, made)), made).Build();
        Keep(Handle_BinDrivers_DocumentStorageDriver.Create(), made);
        return new Standard_GUID(guid);
    }

    private static Handle_TDocStd_Document StoredDocument(List<IDisposable> made) // With a reference to a second document.
    {
        if (scene!.TryGetValue("stored document", out object? known)) return (Handle_TDocStd_Document)known;
        var document = (Handle_TDocStd_Document)Application("Handle_TDocStd_Document", made);
        scene["stored document"] = document;
        var referred = Keep(Handle_TDocStd_Document.DownCast(Keep(Plain(document, made).Document(1), made)), made);
        Keep(Handle_TDataStd_Integer.Set(Keep(Keep(referred.Main(), made).FindChild(1), made), 1), made);
        PCDM_StoreStatus status = ((Handle_TDocStd_Application)scene["Handle_TDocStd_Application"]).SaveAs(referred, Keep(TCollection_ExtendedString.FromUtf8(Path.Combine(Environment.CurrentDirectory, "workflow-referred.cbf")), made));
        if (status != PCDM_StoreStatus.PCDM_SS_OK) throw new InvalidOperationException($"Saving the referred document: {status}.");
        return document;
    }

    private static Handle_CDM_Document Plain(Handle_TDocStd_Document document, List<IDisposable> made) => Keep(document.AsCDM_Document(), made);

    private const string XmlDocumentFile = "workflow-document.xml";

    private static Handle_TDocStd_Application XmlApplication(List<IDisposable> made) // Saves a document in the XML format.
    {
        var application = Keep(Handle_TDocStd_Application.Create(), made);
        XmlDrivers.DefineFormat(application);
        if (scene!.ContainsKey("xml saved")) return application;
        var document = Keep(OcafDocuments.New(application, "XmlOcaf"), made);
        Keep(Handle_TDataStd_Integer.Set(Keep(Keep(document.Main(), made).FindChild(1), made), 1), made);
        PCDM_StoreStatus status = application.SaveAs(document, Keep(TCollection_ExtendedString.FromUtf8(Path.Combine(Environment.CurrentDirectory, XmlDocumentFile)), made));
        if (status != PCDM_StoreStatus.PCDM_SS_OK) throw new InvalidOperationException($"Saving {XmlDocumentFile}: {status}.");
        scene["xml saved"] = true;
        return application;
    }

    private static LDOM_Element XmlElement(List<IDisposable> made) =>
        Keep(Keep(LDOM_Document.createDocument(Keep(new LDOMString("occt"), made)), made).getDocumentElement(), made);

    private static Action<Handle_Storage_BaseDriver>? sceneContent; // See WriteSections: the values of the stored object, in place of the zeros.

    private static StdObjMgt_ReadData StoredObject(Action<Handle_Storage_BaseDriver> content, List<IDisposable> made)
    {
        (bool reading, string? section, bool values) = (sceneReading, sceneSection, sceneValues);
        (sceneReading, sceneSection, sceneValues, sceneContent) = (true, "object", false, content);
        try
        {
            var driver = Keep(Driver(Handle_FSD_BinaryFile.Create, d => d.AsStorage_BaseDriver(), "workflow-content.fsd", made), made);
            return Keep(new StdObjMgt_ReadData(Keep(driver.AsStorage_BaseDriver(), made), 1), made);
        }
        finally { (sceneReading, sceneSection, sceneValues, sceneContent) = (reading, section, values, null); }
    }

    private static StdObjMgt_ReadData StoredDatum(List<IDisposable> made) => StoredObject(driver => // Scale, form, the matrix and the translation.
    {
        Keep(driver.PutReal(1), made);
        Keep(driver.PutInteger(0), made);
        foreach (double value in new double[] { 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 2, 3 }) Keep(driver.PutReal(value), made);
        for (int i = 0; i < 64; i++) Keep(driver.PutInteger(0), made);
    }, made);

    private static bool IsStoredDatum(string owner) => owner is "Handle_StdObjMgt_SharedObject_SharedBase_TopLoc_Datum3D_" or "Handle_StdPersistent_TopLoc_Datum3D";

    // A value that was forgotten in a transaction: the change of the given kind that the transaction recorded. A second one is open for its Apply.
    private static IDisposable? Recorded(Type type, List<IDisposable> made)
    {
        var data = Keep(Handle_TDF_Data.Create(), made);
        var label = Keep(Keep(data.Root(), made).NewChild(), made);
        Keep(Handle_TDataStd_Integer.Set(label, 1), made);
        if (type == typeof(Handle_TDF_DeltaOnForget)) Keep(new TDF_Transaction(data), made).Open(); // Recorded by an inner transaction only.
        var transaction = Keep(new TDF_Transaction(data), made);
        transaction.Open();
        label.ForgetAttribute(Keep(Handle_TDataStd_Integer.GetID(), made));
        var recorded = Keep(Keep(transaction.Commit(true), made).AttributeDeltas(), made);
        transaction.Open();
        MethodInfo cast = type.GetMethod("DownCast", [typeof(Handle_Standard_Transient)])!;
        for (int i = 1; i <= recorded.Size(); i++)
        {
            var change = Keep(recorded.Value(i), made);
            var found = Keep((IDisposable)cast.Invoke(null, [Keep(change.AsStandard_Transient(), made)])!, made);
            if (!(bool)type.GetMethod("IsNull", Type.EmptyTypes)!.Invoke(found, null)!) return found;
        }
        throw new InvalidOperationException($"The transaction recorded no {type.Name["Handle_".Length..]}.");
    }

    private static Handle_TPrsStd_AISPresentation ShownAttribute(List<IDisposable> made) => Handle_TPrsStd_AISPresentation.Set(NewLabel(made), Keep(Handle_TDataXtd_Axis.GetID(), made));

    private static Handle_TNaming_NamedShape Named(string kind, List<IDisposable> made)
    {
        var builder = Keep(TNaming_Builder.Create(NewLabel(made)), made);
        builder.Generated(OfKind(kind, made));
        return Keep(builder.NamedShape(), made);
    }

    private static Handle_TDataXtd_PatternStd Pattern(bool mirrored, List<IDisposable> made)
    {
        var pattern = Keep(Handle_TDataXtd_PatternStd.Set(NewLabel(made)), made);
        if (mirrored) { pattern.Signature(5); pattern.Mirror(Named("Face", made)); return pattern; }
        pattern.Signature(1); // Three steps along an edge.
        pattern.Axis1(Named("Edge", made));
        pattern.Value1(Keep(Handle_TDataStd_Real.Set(NewLabel(made), 2), made));
        pattern.NbInstances1(Keep(Handle_TDataStd_Integer.Set(NewLabel(made), 3), made));
        return pattern;
    }

    private static Handle_Poly_Triangulation DetailedMesh(List<IDisposable> made) // One triangle with normals and parameters.
    {
        var mesh = Keep(Handle_Poly_Triangulation.Create(3, 1, true), made);
        for (int i = 1; i <= 3; i++) mesh.SetNode(i, P(i % 2, i / 2, 0, made));
        mesh.SetTriangle(1, Keep(new Poly_Triangle(1, 2, 3), made));
        mesh.AddNormals();
        for (int i = 1; i <= 3; i++) mesh.SetNormal(i, Up(made));
        return mesh;
    }

    // An attribute of the kind that the TObj driver stores, with content.
    private static Handle_TDF_Attribute? ModelAttribute(string driver, List<IDisposable> made)
    {
        TDF_Label label = Keep(BesidePartition(made).NewChild(), made);
        Handle_TObj_Object Owned() => Keep(ModelPartition(made).AsTObj_Object(), made);
        switch (driver[(driver.IndexOf("Drivers_", StringComparison.Ordinal) + "Drivers_".Length)..])
        {
            case "XYZDriver": return Keep(Keep(Handle_TObj_TXYZ.Set(label, Keep(new gp_XYZ(1, 2, 3), made)), made).AsTDF_Attribute(), made);
            case "IntSparseArrayDriver":
                var array = Keep(Handle_TObj_TIntSparseArray.Set(label), made);
                array.SetValue(1, 5);
                array.SetValue(4, 6);
                return Keep(array.AsTDF_Attribute(), made);
            case "ObjectDriver": return Keep(Keep(Handle_TObj_TObject.Set(label, Owned()), made).AsTDF_Attribute(), made);
            case "ReferenceDriver": return Keep(Keep(Handle_TObj_TReference.Set(label, Owned(), Owned()), made).AsTDF_Attribute(), made);
            case "ModelDriver":
                var found = Keep(new Handle_TDF_Attribute(), made);
                return Keep(ObjectModel(made).GetLabel(), made).FindAttribute(Keep(Handle_TObj_TModel.GetID(), made), found) ? found : throw new InvalidOperationException("The model's label has no TObj_TModel.");
            default: return null;
        }
    }

    private static IDisposable? DocumentReceiver(Type type, string name, string call, List<IDisposable> made)
    {
        Handle_Message_Messenger Messenger() => Keep(Message.DefaultMessenger(), made);
        if (type.GetMethod("Read", [typeof(StdObjMgt_ReadData)]) is { } read && call is "Read" or "Write" or "CreateAttribute" or "ImportAttribute")
        {
            if (type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is not { } create) return null;
            var stored = Keep((IDisposable)create.Invoke(null, null)!, made);
            if (call == "Read") return stored;
            type.GetMethod("Read", [typeof(StdObjMgt_ReadData)])!.Invoke(stored, [IsStoredDatum(name) ? StoredDatum(made) : Zeros(made)]);
            if (call == "ImportAttribute")
                NewLabel(made).AddAttribute(Keep((Handle_TDF_Attribute)type.GetMethod("CreateAttribute", Type.EmptyTypes)!.Invoke(stored, null)!, made));
            return stored;
        }
        switch (name)
        {
            case "Handle_BinDrivers_DocumentStorageDriver" when call is "Clear" || call.StartsWith("WriteShapeSection", StringComparison.Ordinal):
                return BinaryWriter(made);
            case "Handle_BinXCAFDrivers_DocumentStorageDriver" when call is "Clear" || call.StartsWith("WriteShapeSection", StringComparison.Ordinal):
                var assemblyWriter = Handle_BinXCAFDrivers_DocumentStorageDriver.Create();
                assemblyWriter.EnableQuickPartWriting(Messenger(), false);
                return assemblyWriter;
            case "Handle_BinDrivers_DocumentRetrievalDriver" when call is "Clear" or "ReadShapeSection":
                var reader = Handle_BinDrivers_DocumentRetrievalDriver.Create();
                reader.EnableQuickPartReading(Messenger(), false);
                return reader;
            case "Handle_BinXCAFDrivers_DocumentRetrievalDriver" when call is "Clear" or "ReadShapeSection":
                var assemblyReader = Handle_BinXCAFDrivers_DocumentRetrievalDriver.Create();
                assemblyReader.EnableQuickPartReading(Messenger(), false);
                return assemblyReader;
            case "Handle_XmlDrivers_DocumentStorageDriver" when call == "WriteShapeSection":
                var xml = Handle_XmlDrivers_DocumentStorageDriver.Create(Keep(new TCollection_ExtendedString("occt"), made));
                xml.Write(Plain(StoredDocument(made), made)); // Which makes the table of attribute drivers.
                return xml;
            case "BinObjMgt_Persistent" when call is "GetIStream" or "GetOStream":
                var record = new BinObjMgt_Persistent();
                if (call == "GetIStream") record.SetIStream(Stream(new byte[64], made));
                else record.SetOStream(Keep(new NativeMemoryStream(), made));
                return record;
            case "CDF_DirectoryIterator" or "Handle_CDF_Directory":
                var directory = Keep(Handle_CDF_Directory.Create(), made);
                if (call != "Add") directory.Add(Plain(StoredDocument(made), made));
                if (name == "Handle_CDF_Directory") return directory;
                var documents = CDF_DirectoryIterator.Create(directory);
                documents.MoreDocument();
                return documents;
            case "CDM_ReferenceIterator": return CDM_ReferenceIterator.Create(Plain(StoredDocument(made), made));
            case "Handle_CDF_StoreList":
                Keep(Plain(StoredDocument(made), made).Document(1), made).Modify(); // It lists the referred documents that were modified.
                var list = Handle_CDF_StoreList.Create(Plain(StoredDocument(made), made));
                list.Init();
                return list;
            case "Handle_CDM_Document" or "Handle_TDocStd_Document" when call is "RequestedPreviousVersion" or "GetModified" or "Name" or "Update":
                Handle_TDocStd_Document document = StoredDocument(made);
                if (call == "RequestedPreviousVersion") document.SetRequestedPreviousVersion(Keep(new TCollection_ExtendedString("1"), made));
                if (call == "GetModified") document.SetModified(Keep(Keep(document.Main(), made).FindChild(1), made));
                return name == "Handle_CDM_Document" ? Plain(document, made) : document;
            case "Handle_PCDM_ReaderFilter" when call is "Down" or "Up" or "IsPassed" or "IsSubPassed":
                var filter = Handle_PCDM_ReaderFilter.Create(Ascii("0:1:2", made));
                filter.StartIteration();
                if (call != "Down") filter.Down(1);
                return filter;
            case "Handle_StdStorage_TypeData" when call is "Type" or "Instantiator":
                var types = Keep(Handle_StdStorage_Data.Create(), made).TypeData();
                types.AddType(Ascii("PDataStd_Integer", made), 1);
                return types;
            case "Handle_Storage_RootData":
                var roots = Handle_Storage_RootData.Create();
                roots.AddRoot(Keep(Handle_Storage_Root.Create(Ascii("occt", made), 1, Ascii("occt", made)), made));
                return roots;
            case "Handle_TDF_DefaultDeltaOnRemoval" or "Handle_TDF_DeltaOnForget" or "Handle_TDF_DeltaOnRemoval" when call == "Apply": return Recorded(type, made);
            case "Handle_TDataStd_TreeNode" when call == "InsertBefore":
                var father = Keep(Handle_TDataStd_TreeNode.Set(NewLabel(made)), made);
                var child = Handle_TDataStd_TreeNode.Set(NewLabel(made));
                father.Append(child);
                return child;
            case "Handle_TDataXtd_PatternStd" when call == "ComputeTrsfs": return Pattern(false, made);
            case "Handle_TDataXtd_Pattern" when call == "ComputeTrsfs": return Pattern(true, made).AsTDataXtd_Pattern();
            case "Handle_TDataXtd_Triangulation" when call is "Normal" or "SetNormal" or "SetUVNode" or "UVNode": return Handle_TDataXtd_Triangulation.Set(NewLabel(made), DetailedMesh(made));
            case "Handle_BinMDF_DerivedDriver":
                var driver = Keep(Keep(Handle_BinMDataStd_IntegerDriver.Create(Keep(Message.DefaultMessenger(), made)), made).AsBinMDF_ADriver(), made);
                return Handle_BinMDF_DerivedDriver.Create(Keep(Keep(Handle_TDataStd_Integer.Create(), made).AsTDF_Attribute(), made), driver);
            case "Handle_TPrsStd_AISPresentation" when call == "Paste": return ShownAttribute(made);
            case "Handle_TDocStd_XLink" when call == "Update":
                var link = Handle_TDocStd_XLink.Set(Keep(Keep(StoredDocument(made).Main(), made).FindChild(5), made));
                link.DocumentEntry(Ascii("1", made));
                link.LabelEntry(Ascii("0:1", made));
                return link;
            case "Handle_TFunction_Scope" when call == "GetFunction":
                var scope = Handle_TFunction_Scope.Set(NewLabel(made));
                scope.AddFunction(FunctionLabel(made));
                return scope;
        }
        return null;
    }

    private static Handle_BinDrivers_DocumentStorageDriver BinaryWriter(List<IDisposable> made)
    {
        var writer = Keep(Handle_BinDrivers_DocumentStorageDriver.Create(), made);
        writer.EnableQuickPartWriting(Keep(Message.DefaultMessenger(), made), false);
        return writer;
    }

    private static BinLDrivers_DocumentSection ShapeSection(List<IDisposable> made) => Keep(new BinLDrivers_DocumentSection(Ascii("SHAPE_SECTION", made), false), made);

    private static object? DocumentArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string owner = type.Name, call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        TCollection_ExtendedString Text(string text) => Keep(TCollection_ExtendedString.FromUtf8(text), made);
        if (t == typeof(StdObjMgt_ReadData)) return IsStoredDatum(owner) ? StoredDatum(made) : Zeros(made);
        if (call == "Factory" && t == typeof(Standard_GUID)) return FactoryGuid(owner) is { } guid ? new Standard_GUID(guid) : null;
        if (call == "Load" && t == typeof(Standard_GUID)) return PluginGuid(made);
        if (call == "ReadShapeSection" && owner.StartsWith("Handle_Bin", StringComparison.Ordinal))
            return t.Name switch
            {
                "BinLDrivers_DocumentSection" => ShapeSection(made), "NativeMemoryStream" => Stream(BinaryWriter(made).WriteShapeSection(ShapeSection(made), TDocStd_FormatVersion.TDocStd_FormatVersion_CURRENT), made),
                _ => null,
            };
        if (call.StartsWith("WriteShapeSection", StringComparison.Ordinal))
            return t.Name switch
            {
                "BinLDrivers_DocumentSection" => ShapeSection(made), "LDOM_Element" => XmlElement(made), "TDocStd_FormatVersion" => TDocStd_FormatVersion.TDocStd_FormatVersion_CURRENT, _ => null,
            };
        if (owner.Contains("TObjDrivers_", StringComparison.Ordinal) && call == "Paste" && receiver != null) return ModelDriverArgument(owner, member, parameter, receiver, made);
        switch (owner)
        {
            case "Handle_CDF_FWOSDriver" or "Handle_CDF_MetaDataDriver" or "Handle_CDF_StoreList" or "Handle_CDF_Directory":
                return t.Name switch
                {
                    "Handle_CDM_Document" => Plain(StoredDocument(made), made), "TCollection_ExtendedString" => Text(name is "aFolder" ? Environment.CurrentDirectory : call == "CreateMetaData" ? Path.Combine(Environment.CurrentDirectory, DocumentFile) : DocumentFile),
                    _ => null,
                };
            case "Handle_CDM_Document" or "Handle_TDocStd_Document": return call is "Name" or "Update" && t == typeof(int) ? 1 : call == "Update" && t == typeof(nint) ? (nint)0 : call == "Update" && t.Name == "Handle_CDM_Document" ? Plain(StoredDocument(made), made) : null;
            case "Handle_PCDM_ReadWriter" or "Handle_PCDM_ReadWriter_1" when call == "Open":
                return t.Name switch
                {
                    "Handle_Storage_BaseDriver" => Keep(Keep(Handle_FSD_BinaryFile.Create(), made).AsStorage_BaseDriver(), made), "TCollection_ExtendedString" => Text("workflow-open.fsd"),
                    "Storage_OpenMode" => Storage_OpenMode.Storage_VSWrite, _ => null,
                };
            case "Handle_PCDM_ReaderFilter" when call == "Down": return 1;
            case "Handle_StdStorage_TypeData" when call is "Type" or "Instantiator": return t == typeof(int) ? 1 : Ascii("PDataStd_Integer", made);
            case "Handle_Storage_RootData" when t == typeof(TCollection_AsciiString): return Ascii("occt", made);
            case "Handle_Storage_Schema" when t.Name == "Handle_Standard_Persistent": return new Handle_Standard_Persistent(); // Null: "the object has no reference".
            case "Handle_TDataStd_Current" when call == "Get":
                var current = NewLabel(made);
                Handle_TDataStd_Current.Set(current);
                return current;
            case "Handle_TDataStd_TreeNode" when call == "InsertBefore": return Handle_TDataStd_TreeNode.Set(NewLabel(made));
            case "Handle_TDataXtd_Geometry" when t == typeof(Handle_TNaming_NamedShape): return Named("Edge", made);
            case "Handle_TDataXtd_PatternStd" or "Handle_TDataXtd_Pattern":
                return t.Name == "Handle_TNaming_NamedShape" ? Named(call == "Mirror" ? "Face" : "Edge", made) : t.Name == "NCollection_Array1_gp_Trsf" ? Keep(new NCollection_Array1_gp_Trsf(1, 4), made) : null;
            case "Handle_TDataXtd_Triangulation" when t == typeof(int): return 1;
            case "Handle_TDocStd_Modified" when call == "Get":
                var changed = NewLabel(made);
                Handle_TDocStd_Modified.Add(changed);
                return changed;
            case "Handle_TDocStd_Owner" when call == "GetDocument": return Keep(StoredDocument(made).GetData(), made);
            case "Handle_TFunction_Scope" when call == "GetFunction": return t == typeof(int) ? ((Handle_TFunction_Scope)receiver!).GetFunction(FunctionLabel(made)) : FunctionLabel(made);
            case "Handle_TPrsStd_AISPresentation" when call == "Paste" && t == typeof(Handle_TDF_Attribute):
                return Keep(ShownAttribute(made).AsTDF_Attribute(), made);
            case "Handle_XmlMDataStd_ExtStringArrayDriver" when t == typeof(XmlObjMgt_SRelocationTable): // The stored version chooses the separator.
                var header = Keep(Handle_Storage_HeaderData.Create(), made);
                header.SetStorageVersion(12);
                var table = new XmlObjMgt_SRelocationTable();
                table.SetHeaderData(header);
                return table;
            case "Handle_XmlMNaming_NamedShapeDriver" when t.Name == "LDOM_Element": return XmlElement(made);
            case "Handle_XmlMXCAFDoc_AssemblyItemRefDriver" when t == typeof(Handle_TDF_Attribute) && member.GetParameters()[0].ParameterType == t:
                return Keep(Keep(Handle_XCAFDoc_AssemblyItemRef.Set(NewLabel(made), Keep(new XCAFDoc_AssemblyItemId(Ascii("0:1:1:1", made)), made)), made).AsTDF_Attribute(), made);
            case "Handle_XmlMDataStd_GenericExtStringDriver" when t == typeof(Handle_TDF_Attribute):
                var text = Keep(Handle_TDataStd_Name.Set(NewLabel(made), Text("occt")), made);
                return Keep(text.AsTDF_Attribute(), made);
            case "StdPersistent_TopLoc" when t == typeof(TopLoc_Location): // One that moves: the identity has no stored object.
                var move = Keep(new gp_Trsf(), made);
                move.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
                return new TopLoc_Location(move);
        }
        if (call == "Read" && owner.StartsWith("Handle_Xml", StringComparison.Ordinal) && member.GetParameters()[0].ParameterType == typeof(TCollection_ExtendedString))
            return t.Name switch
            {
                "TCollection_ExtendedString" when XmlApplication(made) != null => Text(Path.Combine(Environment.CurrentDirectory, XmlDocumentFile)),
                "Handle_CDM_Document" => Plain(Keep(Handle_TDocStd_Document.Create(Text("XmlOcaf")), made), made), "Handle_CDM_Application" => Keep(XmlApplication(made).AsCDM_Application(), made), _ => null,
            };
        return null;
    }

    private static object? ModelDriverArgument(string owner, MethodBase member, ParameterInfo parameter, object receiver, List<IDisposable> made)
    {
        bool writes = member.GetParameters()[0].ParameterType == typeof(Handle_TDF_Attribute);
        if (parameter.ParameterType == typeof(Handle_TDF_Attribute) && writes) return ModelAttribute(owner, made);
        if (parameter.ParameterType.Name is not ("BinObjMgt_Persistent" or "XmlObjMgt_Persistent")) return DriverArgument(member, parameter, receiver, made);
        MethodInfo write = receiver.GetType().GetMethods().First(m => m.Name == "Paste" && m.GetParameters()[0].ParameterType == typeof(Handle_TDF_Attribute));
        object record = parameter.ParameterType == typeof(BinObjMgt_Persistent) ? Keep(new BinObjMgt_Persistent(), made) : DriverArgument(write, write.GetParameters()[1], receiver, made)!;
        if (writes) return record;
        if (owner.EndsWith("ModelDriver", StringComparison.Ordinal)) TObj_Assistant.SetCurrentModel(ObjectModel(made)); // The model that is being read.
        object table = record is BinObjMgt_Persistent ? Keep(new NCollection_IndexedMap_opencascade__handle_Standard_Transient(), made) : Keep(new XmlObjMgt_SRelocationTable(), made);
        write.Invoke(receiver, [ModelAttribute(owner, made), record, table]);
        if (record is BinObjMgt_Persistent written) written.SetPosition(12); // After the record's head.
        return record;
    }
}
