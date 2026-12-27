using OCCT;
using OcctSamples;

// Ninth batch: documents and their persistent forms, the history of shapes, STEP entities made by hand.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        // ---- Persistent forms

        private static void InSection(bool reading, string? section, Action call) // The state that the workflows' storage drivers are made in.
        {
            (bool before, string? old, bool values) = (sceneReading, sceneSection, sceneValues);
            (sceneReading, sceneSection, sceneValues) = (reading, section, false);
            try { call(); }
            finally { (sceneReading, sceneSection, sceneValues) = (before, old, values); }
        }

        public static void RootOfAStorage(List<IDisposable> made) =>
            Until(new Func<Handle_Storage_BaseDriver>[]
            {
                () => Keep(Driver(Handle_FSD_File.Create, d => d.AsStorage_BaseDriver(), "direct-root.fsd", made), made).AsStorage_BaseDriver(),
                () => Keep(Driver(Handle_FSD_CmpFile.Create, d => d.AsStorage_BaseDriver(), "direct-root.csf", made), made).AsStorage_BaseDriver(),
                () => Keep(Driver(Handle_FSD_BinaryFile.Create, d => d.AsStorage_BaseDriver(), "direct-root.bin", made), made).AsStorage_BaseDriver(),
            }.Select(create => (Action)(() => InSection(true, "root", () =>
            {
                Handle_Storage_BaseDriver driver = Keep(create(), made);
                Require.True(driver.RootSectionSize() == 1, "The storage has one root.");
                int reference = 0;
                driver.ReadRoot(Keep(new TCollection_AsciiString(), made), ref reference, Keep(new TCollection_AsciiString(), made));
            }))));

        public static void ByteOfAStoredObject(List<IDisposable> made) =>
            Until(new Func<Handle_Storage_BaseDriver>[]
            {
                () => Keep(Driver(Handle_FSD_File.Create, d => d.AsStorage_BaseDriver(), "direct-byte.fsd", made), made).AsStorage_BaseDriver(),
                () => Keep(Driver(Handle_FSD_BinaryFile.Create, d => d.AsStorage_BaseDriver(), "direct-byte.bin", made), made).AsStorage_BaseDriver(),
            }.Select(create => (Action)(() => InSection(false, null, () =>
            {
                Handle_Storage_BaseDriver driver = Keep(create(), made);
                Written(driver.BeginWriteDataSection(), "data");
                driver.WritePersistentObjectHeader(1, 1);
                driver.BeginWritePersistentObjectData();
                OCCTOCAFFunctions.OperatorShiftRight(Keep(new StdObjMgt_WriteData(driver), made), (byte)7);
                driver.EndWritePersistentObjectData();
            }))));

        private static StdObjMgt_ReadData StoredReferences(List<IDisposable> made) => StoredObject(driver => // The only object is the one that is read.
        {
            for (int i = 0; i < 3; i++) Keep(driver.PutReference(1), made);
            for (int i = 0; i < 16; i++) Keep(driver.PutInteger(0), made);
        }, made);

        public static void StoredReference(List<IDisposable> made) => StoredReferences(made).ReadReference();

        public static void StoredObjectByReference(List<IDisposable> made) => StoredReferences(made).OperatorShiftRight(Keep(new Handle_StdObjMgt_Persistent(), made));

        public static void StoredLocation(List<IDisposable> made) => OCCTOCAFFunctions.OperatorShiftRight(StoredReferences(made), Keep(new StdObject_Location(), made));

        public static void StoredShape(List<IDisposable> made) => OCCTOCAFFunctions.OperatorShiftRight(StoredReferences(made), Keep(new StdObject_Shape(), made));

        public static void StoredPolygons(List<IDisposable> made)
        {
            var nodes = Keep(new NCollection_Array1_gp_Pnt(1, 3), made);
            nodes.SetValue(1, P(0, 0, 0, made));
            nodes.SetValue(2, P(10, 0, 0, made));
            nodes.SetValue(3, P(0, 10, 0, made));
            var triangles = Keep(new NCollection_Array1_Poly_Triangle(1, 1), made);
            triangles.SetValue(1, Keep(new Poly_Triangle(1, 2, 3), made));
            var mesh = Keep(Handle_Poly_Triangulation.Create(nodes, triangles), made);
            var side = Keep(Handle_Poly_PolygonOnTriangulation.Create(Integers(made, 1, 2), Reals(made, 0, 1)), made);
            var known = Keep(new NCollection_DataMap_opencascade__handle_Standard_Transient_opencascade__handle_StdObjMgt_Persistent(), made);
            var place = Keep(new TopLoc_Location(), made);
            var open = Keep(ShapePersistent_BRep.Translate(side, mesh, place, known), made);
            var closed = Keep(ShapePersistent_BRep.Translate(side, side, mesh, place, known), made);
            Keep(open.import(), made);
            Keep(closed.import(), made);
            open.Import(Keep(new NCollection_List_opencascade__handle_BRep_CurveRepresentation(), made));
            closed.Import(Keep(new NCollection_List_opencascade__handle_BRep_CurveRepresentation(), made));
        }

        // ---- Attributes of an old document

        private static Handle_StdStorage_RootData OldAttributes(List<IDisposable> made)
        {
            // As OCCT wrote them before version 7: two presentations with the text of their driver, and a pattern with the attributes it names.
            string[] types = ["PPrsStd_AISPresentation", "PPrsStd_AISPresentation_1", "PCollection_HExtendedString", "PDataXtd_PatternStd", "PNaming_NamedShape", "PDataStd_Real", "PDataStd_Integer"];
            const string driverName = "2a96b606-ec8b-11d0-bee7-080009dc3333";
            var path = Ascii("direct-old-document.std", made);
            var written = Keep(Handle_FSD_File.Create(), made);
            Handle_Storage_BaseDriver driver = Keep(written.AsStorage_BaseDriver(), made);
            Storage_Error status = driver.Open(path, Storage_OpenMode.Storage_VSWrite);
            Require.True(status == Storage_Error.Storage_VSOk, $"Opening the file: {status}.");
            var data = Keep(Handle_StdStorage_Data.Create(), made);
            Keep(data.HeaderData(), made).SetNumberOfObjects(types.Length);
            Require.True(Keep(data.HeaderData(), made).Write(driver), "The header was not written.");
            Handle_StdStorage_TypeData names = Keep(data.TypeData(), made);
            for (int i = 1; i <= types.Length; i++) names.AddType(Ascii(types[i - 1], made), i);
            Require.True(names.Write(driver), "The types were not written.");
            Written(driver.BeginWriteRootSection(), "root");
            driver.SetRootSectionSize(3);
            foreach (int root in new[] { 1, 2, 4 }) driver.WriteRoot(Ascii($"root{root}", made), root, Ascii(types[root - 1], made));
            Written(driver.EndWriteRootSection(), "root");
            Written(driver.BeginWriteRefSection(), "reference");
            driver.SetRefSectionSize(types.Length);
            for (int i = 1; i <= types.Length; i++) driver.WriteReferenceType(i, i);
            Written(driver.EndWriteRefSection(), "reference");
            Written(driver.BeginWriteDataSection(), "data");
            void Integer(int value) => Keep(driver.PutInteger(value), made);
            void Real(double value) => Keep(driver.PutReal(value), made);
            void Flag(bool value) => Keep(driver.PutBoolean(value), made);
            void Reference(params int[] values) { foreach (int value in values) Keep(driver.PutReference(value), made); }
            void Presentation() { Flag(true); Reference(3); Real(0.25); Integer(4); Integer(5); Real(2); }
            Action[] objects =
            [
                Presentation,
                () => { Presentation(); Integer(1); },
                () => { driver.BeginWriteObjectData(); Integer(driverName.Length); foreach (char c in driverName) Keep(driver.PutExtCharacter(c), made); driver.EndWriteObjectData(); },
                () => { Integer(1); Flag(true); Flag(false); Reference(5, 0, 6, 0, 7, 0, 0); },
                () => { Reference(0, 0); Integer(0); Integer(0); },
                () => { Real(12.5); Integer(0); },
                () => Integer(3),
            ];
            for (int i = 1; i <= objects.Length; i++)
            {
                driver.WritePersistentObjectHeader(i, i);
                driver.BeginWritePersistentObjectData();
                objects[i - 1]();
                driver.EndWritePersistentObjectData();
            }
            Written(driver.EndWriteDataSection(), "data");
            driver.Close();
            var read = Keep(Handle_StdStorage_Data.Create(), made);
            status = StdStorage.Read(path, read);
            Require.True(status == Storage_Error.Storage_VSOk, $"Reading the file: {status}.");
            return Keep(read.RootData(), made);
        }

        private static T OldAttribute<T>(Handle_StdStorage_RootData roots, int root, Func<Handle_Standard_Transient, T> downCast, List<IDisposable> made) where T : IDisposable
        {
            Handle_StdObjMgt_Persistent stored = Keep(Keep(roots.Find(Ascii($"root{root}", made)), made).Object(), made);
            Handle_TDF_Attribute attribute = Keep(stored.CreateAttribute(), made);
            stored.ImportAttribute();
            return Keep(downCast(Keep(attribute.AsStandard_Transient(), made)), made);
        }

        public static void OldPresentations(List<IDisposable> made)
        {
            Handle_StdStorage_RootData roots = OldAttributes(made);
            foreach (int root in new[] { 1, 2 })
            {
                Handle_TDataXtd_Presentation attribute = OldAttribute(roots, root, Handle_TDataXtd_Presentation.DownCast, made);
                Require.True(attribute.IsDisplayed() && attribute.Transparency() == 0.25 && attribute.Width() == 2 && attribute.MaterialIndex() == 5, "Other values were read.");
            }
        }

        public static void OldPattern(List<IDisposable> made)
        {
            Handle_TDataXtd_PatternStd attribute = OldAttribute(OldAttributes(made), 4, Handle_TDataXtd_PatternStd.DownCast, made);
            Require.True(attribute.Signature() == 1 && attribute.Axis1Reversed() && !attribute.Axis2Reversed(), "Another pattern was read.");
        }

        public static void SectionOfABinaryDocument(List<IDisposable> made)
        {
            foreach (TDocStd_FormatVersion version in new[] { TDocStd_FormatVersion.TDocStd_FormatVersion_VERSION_9, TDocStd_FormatVersion.TDocStd_FormatVersion_VERSION_12 })
            {
                var section = Keep(new BinLDrivers_DocumentSection(Keep(new TCollection_AsciiString("shapes"), made), false), made);
                section.Write(0, version);
                section.WriteBounded(0, version, 1 << 16);
            }
        }

        public static void ShapesOfAnXmlDocument(List<IDisposable> made)
        {
            var application = Keep(Keep(Handle_XCAFApp_Application.GetApplication(), made).AsTDocStd_Application(), made);
            var document = Keep(OcafDocuments.New(application, "XmlXCAF"), made);
            var driver = Keep(Handle_XmlXCAFDrivers_DocumentStorageDriver.Create(Keep(new TCollection_ExtendedString("occt"), made)), made);
            driver.Write(Keep(document.AsCDM_Document(), made), Keep(new TCollection_ExtendedString("direct-document.xml"), made)); // It makes the attributes' drivers.
            driver.WriteShapeSection(XmlElement(made), TDocStd_FormatVersion.TDocStd_FormatVersion_VERSION_12);
            driver.WriteShapeSection(XmlElement(made), TDocStd_FormatVersion.TDocStd_FormatVersion_VERSION_12, Keep(new Message_ProgressRange(), made));
        }

        // ---- The history of shapes

        private sealed class History // A face that is created, changed into another, and gives an edge.
        {
            public readonly TDF_Label[] Labels;
            public readonly TopoDS_Face Old, New;
            public readonly TopoDS_Edge Edge;
            public readonly Handle_TNaming_NamedShape Created, Changed, Derived;
            public readonly TNaming_Localizer Localizer;

            public History(List<IDisposable> made)
            {
                var data = Keep(Handle_TDF_Data.Create(), made);
                TDF_Label root = Keep(data.Root(), made);
                Labels = [.. Enumerable.Range(1, 3).Select(i => Keep(root.FindChild(i, true), made))];
                TopoDS_Face Square(double size) => Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Keep(new gp_Dir(0, 0, 1), made)), made), 0, size, 0, size), made).Face(), made);
                (Old, New, Edge) = (Square(10), Square(8), EdgeOf(Square(5), made));
                Handle_TNaming_NamedShape Record(int label, Action<TNaming_Builder> evolution)
                {
                    var builder = Keep(TNaming_Builder.Create(Labels[label]), made);
                    evolution(builder);
                    return Keep(builder.NamedShape(), made);
                }
                Created = Record(0, builder => builder.Generated(Old));
                Changed = Record(1, builder => builder.Modify(Old, New));
                Derived = Record(2, builder => builder.Generated(New, Edge));
                var used = Keep(new Handle_TNaming_UsedShapes(), made);
                using var attribute = new Handle_TDF_Attribute();
                Require.True(root.FindAttribute(Keep(Handle_TNaming_UsedShapes.GetID(), made), attribute), "The history knows its shapes.");
                Localizer = Keep(new TNaming_Localizer(), made);
                Localizer.Init(Keep(Handle_TNaming_UsedShapes.DownCast(Keep(attribute.AsStandard_Transient(), made)), made), 0);
            }
        }

        public static void ShapeNamedByItsHistory(List<IDisposable> made)
        {
            var history = new History(made);
            var identifier = Keep(TNaming_Identifier.Create(history.Labels[1], history.New, history.Changed, false), made);
            Require.True(identifier.IsDone(), "The face is identified.");
            Keep(identifier.Feature(), made);
            Keep(identifier.FeatureArg(), made);
            identifier.Identification(history.Localizer, history.Changed);
        }

        public static void EdgeNamedByItsFace(List<IDisposable> made)
        {
            var history = new History(made);
            Keep(TNaming_Identifier.Create(history.Labels[2], history.Edge, history.Derived, false), made).GeneratedIdentification(history.Localizer, history.Derived);
        }

        public static void WayBackOfAShape(List<IDisposable> made)
        {
            var history = new History(made);
            var old = Keep(new NCollection_List_TopoDS_Shape(), made);
            history.Localizer.GoBack(history.New, history.Labels[1], TNaming_Evolution.TNaming_MODIFY, old, Keep(new NCollection_List_opencascade__handle_TNaming_NamedShape(), made));
            Require.True(old.Size() == 1, "The face had one earlier form.");
            history.Localizer.Backward(history.Changed, history.New, Keep(new NCollection_Map_opencascade__handle_TNaming_NamedShape(), made), Keep(new NCollection_Map_TopoDS_Shape_TopTools_ShapeMapHasher(), made));
        }

        public static void PresentFormOfAShape(List<IDisposable> made)
        {
            var history = new History(made);
            var none = Keep(new NCollection_Map_TDF_Label(), made);
            var forms = Keep(new NCollection_IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
            TNaming_NamingTool.CurrentShapeFromShape(none, none, history.Labels[1], history.Old, forms);
            Require.True(forms.Extent() > 0, "The face has a present form.");
        }

        public static void UpdatedLink(List<IDisposable> made)
        {
            var document = Keep(Handle_TDocStd_Document.Create(Keep(new TCollection_ExtendedString("BinOcaf"), made)), made);
            TDF_Label main = Keep(document.Main(), made), source = Keep(main.FindChild(1, true), made), target = Keep(main.FindChild(2, true), made);
            Keep(Handle_TDataStd_Integer.Set(source, 7), made);
            Keep(Handle_TDF_Reference.Set(target, source), made);
            Keep(new TDocStd_XLinkTool(), made).UpdateLink(target);
        }

        // ---- STEP

        private static Handle_TCollection_HAsciiString Said(string text, List<IDisposable> made) => Keep(Handle_TCollection_HAsciiString.Create(text), made);

        public static void ModifiersOfADimension(List<IDisposable> made)
        {
            var parts = Keep(Handle_NCollection_HArray1_opencascade__handle_StepRepr_RepresentationItem.Create(1, 1), made);
            var said = Keep(Handle_StepRepr_DescriptiveRepresentationItem.Create(), made);
            said.Init(Said("", made), Said("square", made));
            parts.SetValue(1, Keep(said.AsStepRepr_RepresentationItem(), made));
            var whole = Keep(Handle_StepRepr_CompoundRepresentationItem.Create(), made);
            whole.Init(Said("", made), parts);
            var found = Keep(new NCollection_Sequence_XCAFDimTolObjects_DimensionModif(), made);
            STEPCAFControl_GDTProperty.GetDimModifiers(whole, found);
            Require.True(found.Length() == 1, "The modifier is found.");
        }

        public static void InstanceOfAnAssembly(List<IDisposable> made)
        {
            var document = Keep(Handle_TDocStd_Document.Create(Keep(new TCollection_ExtendedString("BinXCAF"), made)), made);
            var shapes = Keep(Handle_XCAFDoc_DocumentTool.ShapeTool(Keep(document.Main(), made)), made);
            Keep(STEPCAFControl_Reader.FindInstance(Keep(Handle_StepRepr_NextAssemblyUsageOccurrence.Create(), made), shapes, Keep(new STEPConstruct_Tool(GraphSession(made)), made),
                Keep(new NCollection_DataMap_TopoDS_Shape_TDF_Label_TopTools_ShapeMapHasher(), made)), made); // The process holds no result for it: an empty label.
        }

        public static void StyleOfAWholeRepresentation(List<IDisposable> made) // A root style belongs to a shape representation, not to one of its items.
        {
            Handle_XSControl_WorkSession session = GraphSession(made);
            Handle_StepShape_ShapeRepresentation whole = Read<Handle_StepShape_ShapeRepresentation>(made);
            var target = Keep(new StepVisual_StyledItemTarget(), made);
            target.SetValue(Keep(whole.AsStandard_Transient(), made));
            var style = Keep(Handle_StepVisual_StyledItem.Create(), made);
            style.Init(Said("", made), Keep(Handle_NCollection_HArray1_opencascade__handle_StepVisual_PresentationStyleAssignment.Create(1, 1), made), Keep(new Handle_Standard_Transient(), made));
            style.SetItem(target);
            Keep(session.Model(), made).AddEntity(Keep(style.AsStandard_Transient(), made));
            var styles = Keep(new STEPConstruct_Styles(session), made);
            styles.LoadStyles();
            Require.True(styles.NbRootStyles() > 0, $"Styles {styles.NbStyles()}, of roots {styles.NbRootStyles()}.");
            Keep(styles.RootStyle(1), made);
        }

        public static void EntitiesOfAp203(List<IDisposable> made) // The product's security classification has to be in the model's graph.
        {
            Handle_XSControl_WorkSession session = GraphSession(made);
            Handle_Interface_InterfaceModel model = Keep(session.Model(), made);
            Handle_StepBasic_ProductDefinition definition = Read<Handle_StepBasic_ProductDefinition>(made);
            var level = Keep(Handle_StepBasic_SecurityClassificationLevel.Create(), made);
            level.Init(Said("unclassified", made));
            var security = Keep(Handle_StepBasic_SecurityClassification.Create(), made);
            security.Init(Said("", made), Said("", made), level);
            var item = Keep(new StepAP214_SecurityClassificationItem(), made);
            item.SetValue(Keep(Keep(definition.Formation(), made).AsStandard_Transient(), made));
            var items = Keep(Handle_NCollection_HArray1_StepAP214_SecurityClassificationItem.Create(1, 1), made);
            items.SetValue(1, item);
            var assignment = Keep(Handle_StepAP214_AppliedSecurityClassificationAssignment.Create(), made);
            assignment.Init(security, items);
            model.AddWithRefs(Keep(assignment.AsStandard_Transient(), made));
            session.ComputeGraph(true);
            Keep(new StepAP209_Construct(session), made).CreateAdding203Entities(definition, Keep(Handle_StepData_StepModel.DownCast(Keep(model.AsStandard_Transient(), made)), made));
        }

        public static void SettingsOfAnExchange(List<IDisposable> made)
        {
            File.WriteAllText("direct-exchange.txt", "global.priority.STEP : OCC\nprovider.STEP.OCC.read.precision.val : 0.0001\n");
            Keep(Keep(Handle_DESTEP_ConfigurationNode.Create(), made).AsDE_ConfigurationNode(), made).Load(Keep(new TCollection_AsciiString("direct-exchange.txt"), made));
        }

        public static void PacketsOfASplit(List<IDisposable> made)
        {
            IFSelect_ShareOutResult result = Shares(made);
            Require.True(result.More(), "There is a packet.");
            Keep(result.PacketRoot(), made);
            Keep(result.PacketContent(), made);
        }

        public static void SettingsOfAFormat(List<IDisposable> made)
        {
            var settings = Keep(Keep(Handle_DEBREP_ConfigurationNode.Create(), made).AsDE_ConfigurationNode(), made);
            var file = Keep(new TCollection_AsciiString("direct-settings.rc"), made);
            Require.True(settings.Save(file), "The settings are written.");
            Require.True(settings.Load(file), "The settings are read again.");
        }

        // ---- A stream of the C library

        [System.Runtime.InteropServices.DllImport("ucrtbase", EntryPoint = "fopen")]
        private static extern nint OpenOnWindows(byte[] path, byte[] mode);

        [System.Runtime.InteropServices.DllImport("ucrtbase", EntryPoint = "fclose")]
        private static extern int CloseOnWindows(nint stream);

        [System.Runtime.InteropServices.DllImport("libc", EntryPoint = "fopen")]
        private static extern nint OpenOnLinux(byte[] path, byte[] mode);

        [System.Runtime.InteropServices.DllImport("libc", EntryPoint = "fclose")]
        private static extern int CloseOnLinux(nint stream);

        public static void TextInAStream(List<IDisposable> made)
        {
            bool windows = OperatingSystem.IsWindows();
            byte[] path = "direct-stream.txt\0"u8.ToArray(), mode = "wb\0"u8.ToArray();
            nint stream = windows ? OpenOnWindows(path, mode) : OpenOnLinux(path, mode);
            Require.True(stream != 0, "The C library opens the file.");
            int written = OCCTFoundationFunctions.Fprintf(stream, "text");
            _ = windows ? CloseOnWindows(stream) : CloseOnLinux(stream);
            Require.True(written == 4 && File.ReadAllText("direct-stream.txt") == "text", $"The text is in the file: {written}.");
        }
    }
}
