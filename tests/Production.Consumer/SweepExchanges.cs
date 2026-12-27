// Seventh batch of step 13, exchange classes: the read STEP model with its protocol and graph (the IGES one for IGES classes), and selections,
// dispatches, modifiers and libraries over it.
using OCCT;

internal static partial class SweepCases
{
    private static readonly string[] ExchangeTypes =
    [
        "Handle_IFSelect_Dispatch", "Handle_IFSelect_DispGlobal", "Handle_IFSelect_DispPerCount", "Handle_IFSelect_DispPerFiles", "Handle_IFSelect_DispPerOne", "Handle_IFSelect_DispPerSignature",
        "Handle_IGESSelect_DispPerDrawing", "Handle_IGESSelect_DispPerSingleView", "Handle_IFSelect_EditForm", "Handle_IFSelect_Editor", "Handle_IFSelect_ParamEditor", "Handle_IFSelect_ModelCopier",
        "Handle_IFSelect_PacketList", "Handle_IFSelect_SelectControl", "Handle_IFSelect_SelectDiff", "Handle_IFSelect_SelectCombine", "Handle_IFSelect_SelectIntersection", "Handle_IFSelect_SelectUnion",
        "Handle_IFSelect_SelectSuite", "Handle_IFSelect_SessionPilot", "Handle_IFSelect_ShareOut", "Handle_IFSelect_TransformStandard", "Handle_IFSelect_WorkSession", "Handle_XSControl_WorkSession",
        "Handle_IGESControl_ActorWrite", "Handle_IGESControl_Controller", "Handle_STEPControl_Controller", "Handle_STEPCAFControl_Controller", "Handle_XSControl_Controller", "Handle_IGESSelect_AddFileComment",
        "Handle_IGESSelect_ViewSorter", "Handle_Interface_CopyMap", "Handle_Interface_EntityCluster", "Handle_Interface_GeneralModule", "Handle_StepData_GeneralModule", "Handle_RWHeaderSection_GeneralModule",
        "Handle_IGESData_GeneralModule", "Handle_IGESData_DefaultGeneral", "Handle_Interface_InterfaceModel", "Handle_StepData_StepModel", "Handle_IGESData_IGESModel", "Handle_Interface_NodeOfGeneralLib",
        "Handle_Interface_NodeOfReaderLib", "Handle_IGESData_NodeOfSpecificLib", "Handle_IGESData_NodeOfWriterLib", "Handle_StepData_NodeOfWriterLib", "Handle_MoniTool_CaseData", "Handle_StepSelect_FileModifier",
        "Handle_StepSelect_FloatFormat", "Handle_STEPSelections_SelectDerived", "Handle_StepSelect_StepType", "Handle_STEPSelections_SelectForTransfer", "Handle_Transfer_ActorDispatch", "IFSelect_ContextModif",
        "IFSelect_ContextWrite", "IFSelect_Functions", "IFSelect_SelectionIterator", "IFSelect_SessionFile", "IFSelect_ShareOutResult", "Interface_BitMap", "Interface_CheckIterator", "Interface_CheckTool",
        "Interface_CopyTool", "Interface_EntityIterator", "Interface_FileReaderTool", "StepData_StepReaderTool", "Interface_GeneralLib", "Interface_ReaderLib", "IGESData_SpecificLib", "IGESData_WriterLib", "StepData_WriterLib",
        "Interface_Graph", "Interface_ShareFlags", "MoniTool_Stat", "STEPSelections_AssemblyExplorer", "XSControl_Utils", "XSControl_Writer", "Handle_DE_ConfigurationContext", "Handle_DE_ConfigurationNode",
    ];

    // The base class object of a value, through its As method.
    private static IDisposable As(IDisposable value, string name, List<IDisposable> made) =>
        Keep((IDisposable)(value.GetType().GetMethod("As" + name, Type.EmptyTypes) ?? throw new InvalidOperationException($"{value.GetType().Name} has no As{name}.")).Invoke(value, null)!, made);

    private static Handle_XSControl_WorkSession IgesSession(List<IDisposable> made) => Shared("iges session", () => S<IGESControl_Reader>("IGESControl_Reader", made).WS(), made);

    private static Handle_Interface_InterfaceModel TheModel(bool iges, List<IDisposable> made) => iges ? Shared("iges model", () => IgesSession(made).Model(), made) : ReadModel(made);

    private static Handle_Interface_Protocol TheProtocol(bool iges, List<IDisposable> made) => Shared("protocol " + iges, () => (iges ? IgesSession(made) : ReadSession(made)).Protocol(), made);

    private static Interface_Graph TheGraph(bool iges, List<IDisposable> made) =>
        Shared("graph " + iges, () => Keep(Handle_Interface_HGraph.Create(TheModel(iges, made), TheProtocol(iges, made)), made).Graph(), made);

    private static Handle_Standard_Transient TheItem(bool iges, List<IDisposable> made) => Shared("item " + iges, () => TheModel(iges, made).Value(1), made);

    private static Handle_IFSelect_Selection Everything(List<IDisposable> made) =>
        Shared("everything", () => Keep(Handle_IFSelect_SelectModelEntities.Create(), made).AsIFSelect_Selection(), made);

    private static Handle_IFSelect_DispPerOne EachOne(List<IDisposable> made) => Shared("each one", () =>
    {
        var dispatch = Handle_IFSelect_DispPerOne.Create();
        dispatch.SetFinalSelection(Everything(made));
        return dispatch;
    }, made);

    private static Handle_IFSelect_ModifReorder Reorder(List<IDisposable> made) => Shared("reorder", () => Handle_IFSelect_ModifReorder.Create(), made);

    private static Handle_IFSelect_ParamEditor ParameterEditor(List<IDisposable> made) => Shared("parameter editor", () =>
    {
        var editor = Handle_IFSelect_ParamEditor.Create(10, "editor");
        editor.AddConstantText("first", "one");
        editor.AddConstantText("second", "two");
        return editor;
    }, made);

    private static Handle_IFSelect_EditForm ParameterForm(List<IDisposable> made) => Shared("parameter form", () =>
    {
        var form = Handle_IFSelect_EditForm.Create(Keep(ParameterEditor(made).AsIFSelect_Editor(), made), false, true);
        form.LoadDefault();
        return form;
    }, made);

    private static Handle_Interface_Check Remark(List<IDisposable> made) => Shared("remark", () =>
    {
        var check = Handle_Interface_Check.Create(TheItem(false, made));
        check.AddWarning("warning");
        return check;
    }, made);

    private static Handle_IFSelect_WorkLibrary StepLibrary(List<IDisposable> made) => Shared("step library", () => Keep(Handle_StepSelect_WorkLibrary.Create(true), made).AsIFSelect_WorkLibrary(), made);

    private static IFSelect_ShareOutResult Shares(List<IDisposable> made)
    {
        var shares = Keep(Handle_IFSelect_ShareOut.Create(), made);
        shares.AddDispatch(Keep(EachOne(made).AsIFSelect_Dispatch(), made));
        var result = Keep(new IFSelect_ShareOutResult(shares, TheGraph(false, made)), made);
        result.Evaluate();
        return result;
    }


    // A node of a library list with one module and its protocol.
    private static IDisposable LibraryNode(Type node, List<IDisposable> made)
    {
        string name = node.Name; // Handle_<package>_NodeOf<library>
        bool iges = Named(node, "Handle_IGESData_");
        Type global = TypesByName()[name.Replace("_NodeOf", "_GlobalNodeOf", StringComparison.Ordinal)];
        IDisposable module = name switch
        {
            "Handle_Interface_NodeOfGeneralLib" => Keep(Handle_RWHeaderSection_GeneralModule.Create(), made),
            "Handle_Interface_NodeOfReaderLib" or "Handle_StepData_NodeOfWriterLib" => Keep(Handle_RWHeaderSection_ReadWriteModule.Create(), made),
            "Handle_IGESData_NodeOfSpecificLib" => Keep(Handle_IGESGeom_SpecificModule.Create(), made),
            _ => Keep(Handle_IGESGeom_ReadWriteModule.Create(), made),
        };
        IDisposable protocol = iges ? As(Keep(Handle_IGESGeom_Protocol.Create(), made), "IGESData_Protocol", made) : Keep(Handle_HeaderSection_Protocol.Create(), made);
        IDisposable first = Keep((IDisposable)Default(global, made), made);
        var add = global.GetMethod("Add") ?? throw new InvalidOperationException(global.Name + " has no Add.");
        object[] arguments = [.. add.GetParameters().Select(p => Suited(p.ParameterType, p.Position == 0 ? module : protocol, made))];
        add.Invoke(first, arguments);
        IDisposable head = Keep((IDisposable)Default(node, made), made);
        Invoke(node, head, "AddNode", first);
        return head;
    }

    private static object Suited(Type type, IDisposable value, List<IDisposable> made) => value.GetType() == type ? value : As(value, type.Name["Handle_".Length..], made);

    private static IDisposable? ExchangeReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        bool iges = name.Contains("IGES", StringComparison.Ordinal);
        switch (name)
        {
            case "Handle_IFSelect_Dispatch": return EachOne(made).AsIFSelect_Dispatch();
            case "Handle_IFSelect_DispGlobal" or "Handle_IFSelect_DispPerCount" or "Handle_IFSelect_DispPerFiles" or "Handle_IFSelect_DispPerOne" or "Handle_IFSelect_DispPerSignature"
                or "Handle_IGESSelect_DispPerDrawing" or "Handle_IGESSelect_DispPerSingleView":
                IDisposable dispatch = Keep((IDisposable)Default(type, made), made);
                Invoke(type, dispatch, "SetFinalSelection", Everything(made));
                if (dispatch is Handle_IFSelect_DispPerSignature signed) signed.SetSignCounter(Counter(made));
                return dispatch;
            case "Handle_IFSelect_EditForm": return ParameterForm(made);
            case "Handle_IFSelect_Editor": return ParameterEditor(made).AsIFSelect_Editor();
            case "Handle_IFSelect_ParamEditor": return ParameterEditor(made);
            case "Handle_IFSelect_ModelCopier":
                var copier = Keep(Handle_IFSelect_ModelCopier.Create(), made);
                copier.AddFile(Text("workflow-copy.stp", made), ReadModel(made));
                var applied = Keep(Handle_IFSelect_AppliedModifiers.Create(2, ReadModel(made).NbEntities()), made);
                copier.SetAppliedModifiers(1, applied);
                return copier;
            case "Handle_IFSelect_PacketList":
                var packets = Keep(Handle_IFSelect_PacketList.Create(ReadModel(made)), made);
                packets.AddPacket();
                return packets;
            case "Handle_IFSelect_SelectControl" or "Handle_IFSelect_SelectDiff":
                var difference = Keep(Handle_IFSelect_SelectDiff.Create(), made);
                difference.SetMainInput(Everything(made));
                difference.SetSecondInput(Keep(Keep(Handle_IFSelect_SelectModelRoots.Create(), made).AsIFSelect_Selection(), made));
                return name == "Handle_IFSelect_SelectDiff" ? difference : As(difference, "IFSelect_SelectControl", made);
            case "Handle_IFSelect_SelectCombine" or "Handle_IFSelect_SelectUnion":
                var union = Keep(Handle_IFSelect_SelectUnion.Create(), made);
                union.Add(Everything(made));
                return name == "Handle_IFSelect_SelectUnion" ? union : union.AsIFSelect_SelectCombine();
            case "Handle_IFSelect_SelectIntersection":
                var intersection = Keep(Handle_IFSelect_SelectIntersection.Create(), made);
                intersection.Add(Everything(made));
                return intersection;
            case "Handle_IFSelect_SelectSuite":
                var suite = Keep(Handle_IFSelect_SelectSuite.Create(), made);
                suite.AddPrevious(Keep(Keep(Handle_IFSelect_SelectRoots.Create(), made).AsIFSelect_SelectDeduct(), made));
                return suite;
            case "Handle_IFSelect_SessionPilot":
                var pilot = Keep(Handle_IFSelect_SessionPilot.Create("test"), made);
                pilot.SetSession(Keep(ReadSession(made).AsIFSelect_WorkSession(), made));
                pilot.SetLibrary(StepLibrary(made));
                pilot.SetRecordMode(true);
                if (call is "Command" or "ExecuteCounter") pilot.Execute(Text("xstep one two three", made));
                return pilot;
            case "Handle_IFSelect_ShareOut":
                var shares = Keep(Handle_IFSelect_ShareOut.Create(), made);
                shares.AddDispatch(Keep(EachOne(made).AsIFSelect_Dispatch(), made));
                shares.AddModif(Keep(Reorder(made).AsIFSelect_GeneralModifier(), made), true);
                shares.AddModif(Keep(Reorder(made).AsIFSelect_GeneralModifier(), made), false);
                return shares;
            case "Handle_IFSelect_TransformStandard":
                var transform = Keep(Handle_IFSelect_TransformStandard.Create(), made);
                transform.AddModifier(Keep(Reorder(made).AsIFSelect_Modifier(), made));
                return transform;
            case "Handle_IFSelect_WorkSession" or "Handle_XSControl_WorkSession":
                ReadSession(made).ComputeGraph(true);
                return name == "Handle_XSControl_WorkSession" ? ReadSession(made) : ReadSession(made).AsIFSelect_WorkSession();
            case "Handle_IGESControl_Controller" or "Handle_STEPControl_Controller" or "Handle_STEPCAFControl_Controller":
                IDisposable controller = Keep((IDisposable)Default(type, made), made);
                if (call == "SessionItem") Invoke(type, controller, "AddSessionItem", Started(made), "occt");
                return controller;
            case "Handle_XSControl_Controller":
                var norm = Keep(Keep(Handle_STEPControl_Controller.Create(), made).AsXSControl_Controller(), made);
                norm.AddSessionItem(Started(made), "occt");
                return norm;
            case "Handle_IGESSelect_AddFileComment":
                var comment = Keep(Handle_IGESSelect_AddFileComment.Create(), made);
                comment.AddLine("comment");
                return comment;
            case "Handle_IGESSelect_ViewSorter":
                var sorter = Keep(Handle_IGESSelect_ViewSorter.Create(), made);
                sorter.SetModel(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
                sorter.AddModel(TheModel(true, made));
                if (call != "Clear") sorter.SortDrawings(TheGraph(true, made));
                return sorter;
            case "Handle_Interface_CopyMap": return Handle_Interface_CopyMap.Create(ReadModel(made));
            case "Handle_Interface_EntityCluster": return Handle_Interface_EntityCluster.Create(TheItem(false, made));
            case "Handle_RWHeaderSection_GeneralModule": return Handle_RWHeaderSection_GeneralModule.Create();
            case "Handle_Interface_GeneralModule" or "Handle_StepData_GeneralModule": return As(Keep(Handle_RWHeaderSection_GeneralModule.Create(), made), name["Handle_".Length..], made);
            case "Handle_IGESData_GeneralModule": return As(Keep(Handle_IGESGeom_GeneralModule.Create(), made), "IGESData_GeneralModule", made);
            case "Handle_IGESData_DefaultGeneral": return Handle_IGESData_DefaultGeneral.Create();
            case "Handle_Interface_InterfaceModel": return ReadModel(made);
            case "Handle_StepData_StepModel": return StepModel(made);
            case "Handle_IGESData_IGESModel": return S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made);
            case "Handle_Interface_NodeOfGeneralLib" or "Handle_Interface_NodeOfReaderLib" or "Handle_IGESData_NodeOfSpecificLib" or "Handle_IGESData_NodeOfWriterLib" or "Handle_StepData_NodeOfWriterLib":
                return LibraryNode(type, made);
            case "Handle_MoniTool_CaseData":
                var data = Keep(Handle_MoniTool_CaseData.Create("case"), made);
                data.AddInteger(5);
                return data;
            case "Handle_StepSelect_FileModifier" or "Handle_StepSelect_FloatFormat":
                var format = Keep(Handle_StepSelect_FloatFormat.Create(), made);
                format.SetFormatForRange("", 0, 1); // Without the range that Create sets: Label prints it into 30 characters, which overflow (StepSelect_FloatFormat.cxx:115).
                return name == "Handle_StepSelect_FloatFormat" ? format : As(format, "StepSelect_FileModifier", made);
            case "Handle_STEPSelections_SelectDerived" or "Handle_StepSelect_StepType":
                IDisposable kind = Keep((IDisposable)Default(type, made), made);
                if (call != "SetProtocol") Invoke(type, kind, "SetProtocol", TheProtocol(false, made));
                return kind;
            case "Handle_STEPSelections_SelectForTransfer": return Handle_STEPSelections_SelectForTransfer.Create(S<Handle_XSControl_TransferReader>("Handle_XSControl_TransferReader", made));
            case "Handle_Transfer_ActorDispatch":
                var actors = Keep(Handle_Transfer_ActorDispatch.Create(ReadModel(made), TheProtocol(false, made)), made);
                actors.AddActor(Keep(Handle_Transfer_ActorOfTransientProcess.Create(), made)); // Transfers nothing: the dispatch copies the entity itself.
                return actors;
            case "IFSelect_ContextModif":
                var change = Keep(new IFSelect_ContextModif(TheGraph(false, made), "workflow.stp"), made);
                change.Select(Items(made));
                change.Start();
                return change;
            case "IFSelect_ContextWrite":
                var uses = Keep(Handle_IFSelect_AppliedModifiers.Create(2, ReadModel(made).NbEntities()), made);
                uses.AddModif(Keep(Reorder(made).AsIFSelect_GeneralModifier(), made));
                uses.AddNum(1);
                var writing = Keep(new IFSelect_ContextWrite(ReadModel(made), TheProtocol(false, made), uses, "workflow.stp"), made);
                writing.SetModifier(1);
                writing.Start();
                return writing;
            case "IFSelect_SelectionIterator":
                var selections = Keep(new IFSelect_SelectionIterator(), made);
                selections.AddItem(Everything(made));
                return selections;
            case "IFSelect_SessionFile":
                var session = Keep(new IFSelect_SessionFile(Keep(ReadSession(made).AsIFSelect_WorkSession(), made)), made);
                if (call is "ParamValue") session.SplitLine("one two three");
                if (call is "Line") session.AddLine("line");
                if (call is "AddItem") session.SplitLine("#1 item");
                if (call is "NewItem") ReadSession(made).AddNamedItem("named", TheItem(false, made));
                return session;
            case "IFSelect_ShareOutResult": return Shares(made);
            case "Interface_BitMap":
                var bits = Keep(new Interface_BitMap(10, 1), made);
                bits.AddFlag("flag");
                return bits;
            case "Interface_CheckIterator":
                var checks = Keep(new Interface_CheckIterator("checks"), made);
                checks.Add(Remark(made), 1);
                checks.Start();
                return checks;
            case "Interface_CheckTool": return new Interface_CheckTool(ReadModel(made), TheProtocol(false, made));
            case "Interface_CopyTool": return new Interface_CopyTool(ReadModel(made), TheProtocol(false, made));
            case "Interface_EntityIterator": return Items(made);
            case "Interface_FileReaderTool" or "StepData_StepReaderTool":
                Handle_StepData_StepReaderData records = Records(made);
                records.BindEntity(1, Keep(FileName(made).AsStandard_Transient(), made));
                records.BindEntity(3, Keep(Keep(Handle_StepData_UndefinedEntity.Create(), made).AsStandard_Transient(), made));
                var tool = Keep(new StepData_StepReaderTool(records, Keep(Handle_StepData_Protocol.DownCast(TheProtocol(false, made)), made)), made);
                tool.Prepare(false);
                var target = Keep(Handle_StepData_StepModel.Create(), made);
                tool.SetModel(Keep(target.AsInterface_InterfaceModel(), made));
                return tool; // The C# class derives from Interface_FileReaderTool.
            case "Interface_GeneralLib":
                var general = Keep(new Interface_GeneralLib(TheProtocol(false, made)), made);
                general.Start();
                return general;
            case "Interface_ReaderLib":
                var readers = Keep(new Interface_ReaderLib(TheProtocol(false, made)), made);
                readers.Start();
                return readers;
            case "IGESData_SpecificLib":
                var specific = Keep(new IGESData_SpecificLib(Keep(Handle_IGESData_Protocol.DownCast(TheProtocol(true, made)), made)), made);
                specific.Start();
                return specific;
            case "IGESData_WriterLib":
                var writers = Keep(new IGESData_WriterLib(Keep(Handle_IGESData_Protocol.DownCast(TheProtocol(true, made)), made)), made);
                writers.Start();
                return writers;
            case "StepData_WriterLib":
                var steps = Keep(new StepData_WriterLib(Keep(Handle_StepData_Protocol.DownCast(TheProtocol(false, made)), made)), made);
                steps.Start();
                return steps;
            case "Interface_Graph": return new Interface_Graph(TheGraph(false, made), true);
            case "Interface_ShareFlags": return new Interface_ShareFlags(TheGraph(false, made));
            case "MoniTool_Stat":
                var progress = Keep(new MoniTool_Stat("progress"), made);
                progress.Open(10);
                progress.Add(1);
                return progress;
            case "STEPSelections_AssemblyExplorer": return new STEPSelections_AssemblyExplorer(TheGraph(false, made));
            case "XSControl_Utils": return new XSControl_Utils();
            case "XSControl_Writer": return new XSControl_Writer(Keep(S<STEPControl_Writer>("STEPControl_Writer", made).WS(), made), false);
            case "Handle_DE_ConfigurationContext": return Handle_DE_ConfigurationContext.Create();
            case "Handle_DE_ConfigurationNode": return Keep(Handle_DESTEP_ConfigurationNode.Create(), made).AsDE_ConfigurationNode();
            case "Handle_IGESControl_ActorWrite": return Handle_IGESControl_ActorWrite.Create();
        }
        return null;
    }

    private static Handle_Interface_InterfaceModel NewModel(bool iges, List<IDisposable> made) => Shared("new model " + iges, () => iges
        ? Keep(Keep(Handle_IGESControl_Controller.Create(), made).AsXSControl_Controller(), made).NewModel() : Keep(Keep(Handle_STEPControl_Controller.Create(), made).AsXSControl_Controller(), made).NewModel(), made);

    private static Handle_HeaderSection_FileName FileName(List<IDisposable> made)
    {
        var names = Keep(Handle_NCollection_HArray1_opencascade__handle_TCollection_HAsciiString.Create(1, 1), made);
        names.SetValue(1, Word("name", made));
        var file = Keep(Handle_HeaderSection_FileName.Create(), made);
        file.Init(Word("name", made), Word("time", made), names, names, Word("version", made), Word("system", made), Word("authorisation", made));
        return file;
    }

    private static Handle_IFSelect_SignCounter Counter(List<IDisposable> made) =>
        Shared("counter", () => Handle_IFSelect_SignCounter.Create(Keep(Keep(Handle_IFSelect_SignType.Create(true), made).AsIFSelect_Signature(), made), true, true), made);

    private static Interface_EntityIterator Items(List<IDisposable> made)
    {
        var items = Keep(new Interface_EntityIterator(), made);
        items.AddItem(TheItem(false, made));
        items.Start();
        return items;
    }

    private static Handle_NCollection_HSequence_opencascade__handle_Standard_Transient ItemList(List<IDisposable> made)
    {
        var list = Keep(Handle_NCollection_HSequence_opencascade__handle_Standard_Transient.Create(), made);
        list.Append(TheItem(false, made));
        return list;
    }

    private static object? ExchangeArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        bool iges = owner.Contains("IGES", StringComparison.Ordinal), header = owner is "Handle_Interface_GeneralModule" or "Handle_StepData_GeneralModule" or "Handle_RWHeaderSection_GeneralModule";
        switch (t.Name)
        {
            case "Interface_Graph": return TheGraph(iges, made);
            case "IFGraph_SubPartsIterator": return PartsOfModel(made);
            case "IFSelect_ShareOutResult": return Shares(made);
            case "Handle_IFSelect_WorkLibrary": return StepLibrary(made);
            case "Handle_Interface_Protocol": return TheProtocol(iges, made);
            case "Handle_IFSelect_EditForm": return ParameterForm(made);
            case "Handle_IFSelect_WorkSession":
                ReadSession(made).AddNamedItem("occt", Keep(EachOne(made).AsStandard_Transient(), made));
                return ReadSession(made).AsIFSelect_WorkSession();
            case "Handle_IFSelect_SignCounter": return Counter(made);
            case "Handle_IFSelect_GeneralModifier": return Reorder(made).AsIFSelect_GeneralModifier();
            case "Interface_EntityIterator": return Items(made);
            case "Interface_CopyTool": return new Interface_CopyTool(TheModel(iges, made), TheProtocol(iges, made));
            case "Interface_ShareTool": return new Interface_ShareTool(TheModel(iges, made), TheProtocol(iges, made));
            case "Handle_Interface_Check": return Handle_Interface_Check.Create();
            case "Handle_Interface_ReportEntity": return Handle_Interface_ReportEntity.Create(Remark(made), TheItem(owner == "Handle_IGESData_IGESModel", made));
            case "Handle_Interface_InterfaceModel":
                if (call == "TransferWriteShape") return NewModel(iges, made);
                return call is "LoadModel" or "BeginRead" ? Keep(Handle_StepData_StepModel.Create(), made).AsInterface_InterfaceModel() : TheModel(iges, made);
            case "Handle_Transfer_FinderProcess" or "Handle_Transfer_ProcessForFinder":
                var process = Shared("shape process", () =>
                {
                    var writing = Handle_Transfer_FinderProcess.Create();
                    writing.SetModel(NewModel(iges, made));
                    return writing;
                }, made);
                return t.Name == "Handle_Transfer_FinderProcess" ? process : process.AsTransfer_ProcessForFinder();
            case "Handle_Transfer_Finder": return Keep(Handle_TransferBRep_ShapeMapper.Create(S<TopoDS_Shape>("TopoDS_Shape", made)), made).AsTransfer_Finder();
            case "Handle_Transfer_TransientProcess": return ReadProcess(made);
            case "Handle_Transfer_ProcessForTransient": return ReadProcess(made).AsTransfer_ProcessForTransient();
            case "Handle_NCollection_HSequence_opencascade__handle_Standard_Transient": return ItemList(made);
            case "Handle_STEPSelections_AssemblyComponent":
                var component = Keep(Handle_STEPSelections_AssemblyComponent.Create(), made);
                component.SetSDR(Product(made));
                return component;
            case "Handle_IGESData_IGESEntity": return owner == "Handle_IGESData_DefaultGeneral" ? Keep(Handle_IGESData_UndefinedEntity.Create(), made).AsIGESData_IGESEntity() : IgesLine(made);
            case "Handle_Standard_Type": return owner == "Handle_StepData_StepModel" ? Handle_HeaderSection_FileName.get_type_descriptor() : null;
            case "Handle_Standard_Transient":
                if (call == "AnalyseRecord") return Keep(Handle_StepData_UndefinedEntity.Create(), made).AsStandard_Transient();
                if (owner == "XSControl_Utils")
                {
                    if (call == "SeqToArr") return ItemList(made).AsStandard_Transient();
                    var row = Keep(Handle_NCollection_HArray1_opencascade__handle_Standard_Transient.Create(1, 1), made);
                    row.SetValue(1, TheItem(false, made));
                    return row.AsStandard_Transient();
                }
                if (header) return FileName(made).AsStandard_Transient();
                if (owner == "Handle_IGESData_GeneralModule") return IgesLine(made).AsStandard_Transient();
                if (owner == "Handle_IGESData_DefaultGeneral") return Keep(Handle_IGESData_UndefinedEntity.Create(), made).AsStandard_Transient();
                return owner is "Handle_Transfer_ActorDispatch" ? ReadRoot(made) : TheItem(iges, made);
            case "TCollection_AsciiString":
                if (owner.Contains("DE_Configuration", StringComparison.Ordinal))
                {
                    File.WriteAllText("workflow-exchange.cfg", "global.general.length.unit : \t 1\nprovider.STEP.OCC.read.precision.val : \t 0.0001\n");
                    return Text("workflow-exchange.cfg", made);
                }
                return owner == "Handle_IFSelect_SessionPilot" ? Text("xstep one two", made) : null;
            case "Int32": return name switch { "num" when call is "LoadedEntity" or "AnalyseRecord" => 3, "ident" => 1, "CN" => owner == "Handle_IGESData_GeneralModule" ? 12 : 1, "atnum" => 0, "modetrans" => 0, "mode" when call == "GiveListCombined" => 1, _ => null };
            case "Boolean": return owner == "Handle_IGESSelect_ViewSorter" ? false : null;
            case "Message_ProgressRange": return new Message_ProgressRange();
        }
        return null;
    }
}
