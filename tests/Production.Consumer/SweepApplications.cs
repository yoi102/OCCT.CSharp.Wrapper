using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

// Step 13, seventh batch: two libraries whose C++ classes an application completes. TObj leaves its model abstract: the one that OCCT's
// own Draw commands define is made through them. IVtk takes VTK objects, which a C# program gets from its own VTK binding: here they
// come from the exported functions of the VTK libraries in the package.
internal static partial class SweepCases
{
    private static readonly HashSet<string> ApplicationTypes = new(StringComparer.Ordinal)
    {
        "Handle_TObj_Model", "Handle_TObj_CheckModel", "Handle_TObj_ModelIterator", "Handle_TObj_Object", "Handle_TObj_Partition", "Handle_TObj_HiddenPartition",
        "Handle_IVtkVTK_View", "Handle_IVtk_IView", "Handle_IVtkOCC_ShapePickerAlgo", "Handle_IVtk_IShapePickerAlgo", "IVtkToolsFunctions", "IVtkTools_DisplayModeFilter", "IVtkTools_ShapeDataSource",
        "IVtkTools_ShapeObject", "IVtkTools_ShapePicker", "IVtkTools_SubPolyDataFilter",
    };

    // ---- TObj

    private static Handle_TObj_Model? modelPrototype; // Of Draw's command TObjNew: one for the process, the targets work on new empty ones.

    private static Handle_TObj_Model NewModel(List<IDisposable> made)
    {
        if (modelPrototype == null)
        {
            Draw_Interpretor interpreter = Draw.GetInterpretor();
            interpreter.Init();
            TObjDRAW.Factory(interpreter);
            if (interpreter.Eval("TObjNew sweep") != 0) throw new InvalidOperationException($"TObjNew: {interpreter.Result()}");
            using Handle_TObj_Application application = Handle_TObj_Application.GetInstance();
            using Handle_TDocStd_Document document = application.GetDocument(application.NbDocuments());
            using TDF_Label main = document.Main();
            modelPrototype = Handle_TObj_Model.GetDocumentModel(main);
        }
        Handle_TObj_Model model = Keep(modelPrototype.NewEmpty(), made);
        if (!model.Load(Keep(new TCollection_ExtendedString(), made))) throw new InvalidOperationException("The new model did not make its document.");
        return model;
    }

    private static Handle_TObj_Model ObjectModel(List<IDisposable> made) => Shared("object model", () => NewModel(made), made);

    private static TCollection_ExtendedString ModelPath(List<IDisposable> made) => Keep(new TCollection_ExtendedString(Path.Combine(Path.GetTempPath(), $"sweep-{Environment.ProcessId}.cbf")), made);

    private static string ModelPartitionName => "SweepPartition";

    private static Handle_TObj_Partition ModelPartition(List<IDisposable> made) => Shared("model partition", () =>
    {
        Handle_TObj_Partition partition = ObjectModel(made).GetMainPartition();
        partition.SetName(Keep(Handle_TCollection_HExtendedString.Create(ModelPartitionName), made));
        return partition;
    }, made);

    // Beside the partition: one that is cloned below itself copies its copies without end (C00000FD).
    private static TDF_Label BesidePartition(List<IDisposable> made) => Keep(Keep(ObjectModel(made).GetLabel(), made).FindChild(77, true), made);

    // ---- VTK

    private static nint VtkExport(string library, string windows, string linux)
    {
        string file = OperatingSystem.IsWindows() ? $"{library}-9.3.dll" : $"lib{library}-9.3.so.1";
        nint module = NativeLibrary.Load(file, typeof(IVtkToolsFunctions).Assembly, null);
        return NativeLibrary.GetExport(module, OperatingSystem.IsWindows() ? windows : linux);
    }

    private delegate nint VtkMaker();
    private delegate void VtkStart();
    private delegate void VtkSetter(nint self, nint value);
    private delegate void VtkSizer(nint self, int width, int height);

    private static bool vtkStarted;

    private static nint VtkNew(string library, string type) // The object lives as long as the process.
    {
        if (!vtkStarted) // Registers the OpenGL classes as what vtkCamera::New and the other factories make.
            Marshal.GetDelegateForFunctionPointer<VtkStart>(VtkExport("vtkRenderingOpenGL2", "?vtkRenderingOpenGL2_AutoInit_Construct@@YAXXZ", "_Z38vtkRenderingOpenGL2_AutoInit_Constructv"))();
        vtkStarted = true;
        nint made = Marshal.GetDelegateForFunctionPointer<VtkMaker>(VtkExport(library, $"?New@{type}@@SAPEAV1@XZ", $"_ZN{type.Length}{type}3NewEv"))();
        return made != 0 ? made : throw new InvalidOperationException($"VTK made no {type}.");
    }

    private static void VtkSet(string type, string member, string value, bool isVirtual, nint self, nint argument) =>
        Marshal.GetDelegateForFunctionPointer<VtkSetter>(VtkExport("vtkRenderingCore", $"?{member}@{type}@@{(isVirtual ? 'U' : 'Q')}EAAXPEAV{value}@@@Z",
                                                                   $"_ZN{type.Length}{type}{member.Length}{member}EP{value.Length}{value}"))(self, argument);

    private static readonly Dictionary<string, nint> vtkObjects = new(StringComparer.Ordinal);

    private static nint Vtk(string kind, List<IDisposable> made)
    {
        if (vtkObjects.TryGetValue(kind, out nint known)) return known;
        nint result;
        switch (kind)
        {
            case "renderer":
                result = VtkNew("vtkRenderingOpenGL2", "vtkOpenGLRenderer");
                nint window = VtkNew("vtkRenderingCore", "vtkRenderWindow"); // Never shown: the view reads its size.
                Marshal.GetDelegateForFunctionPointer<VtkSizer>(VtkExport("vtkCommonCore", "?SetSize@vtkWindow@@UEAAXHH@Z", "_ZN9vtkWindow7SetSizeEii"))(window, 300, 300);
                VtkSet("vtkRenderWindow", "AddRenderer", "vtkRenderer", true, window, result);
                break;
            case "actor":
                result = VtkNew("vtkRenderingCore", "vtkActor");
                VtkSet("vtkActor", "SetMapper", "vtkMapper", true, result, Vtk("mapper", made));
                break;
            case "mapper":
                result = VtkNew("vtkRenderingCore", "vtkPolyDataMapper");
                VtkSet("vtkPolyDataMapper", "SetInputData", "vtkPolyData", false, result, Vtk("data", made));
                break;
            case "data": // The triangles of the meshed box.
                Handle_IVtkVTK_ShapeData data = Handle_IVtkVTK_ShapeData.Create();
                Handle_IVtkOCC_Shape shape = Keep(Handle_IVtkOCC_Shape.Create(MeshedBox(made)), made);
                Keep(Handle_IVtkOCC_ShapeMesher.Create(), made).Build(Keep(shape.AsIVtk_IShape(), made), Keep(data.AsIVtk_IShapeData(), made));
                vtkKept.Add(data);
                result = data.getVtkPolyData();
                break;
            case "table": result = VtkNew("vtkCommonCore", "vtkLookupTable"); break;
            default: throw new ArgumentException(kind);
        }
        return vtkObjects[kind] = result;
    }

    private static readonly List<IDisposable> vtkKept = [];

    private static IVtkTools_ShapeDataSource BoxSource(List<IDisposable> made) => Shared("box source", () =>
    {
        IVtkTools_ShapeDataSource source = IVtkTools_ShapeDataSource.New();
        source.SetShape(Keep(Handle_IVtkOCC_Shape.Create(MeshedBox(made)), made));
        return source;
    }, made);

    private static IDisposable? ApplicationReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "Handle_TObj_Model":
                Handle_TObj_Model model = NewModel(made);
                scene!["object model"] = model;
                if (call == "Save") model.SaveAs(ModelPath(made));
                if (call is "CommitCommand" or "AbortCommand") model.OpenCommand();
                if (call is "FindObject" or "IsRegisteredName" or "UnRegisterName") ModelPartition(made);
                return model;
            case "Handle_TObj_CheckModel": return Handle_TObj_CheckModel.Create(ObjectModel(made));
            case "Handle_TObj_ModelIterator": return Handle_TObj_ModelIterator.Create(ObjectModel(made));
            case "Handle_TObj_Partition": return ModelPartition(made);
            case "Handle_TObj_Object": return SceneUpcast(ModelPartition(made), ModelPartition(made).AsTObj_Object());
            case "Handle_TObj_HiddenPartition": return Handle_TObj_HiddenPartition.CreateOverload(Keep(ModelPartition(made).NewLabel(), made));
            case "Handle_IVtkVTK_View": return Handle_IVtkVTK_View.Create(Vtk("renderer", made));
            case "Handle_IVtk_IView":
                Handle_IVtkVTK_View view = Keep(Handle_IVtkVTK_View.Create(Vtk("renderer", made)), made);
                return SceneUpcast(view, view.AsIVtk_IView());
            case "Handle_IVtkOCC_ShapePickerAlgo" or "Handle_IVtk_IShapePickerAlgo":
                Handle_IVtkOCC_ShapePickerAlgo picker = Handle_IVtkOCC_ShapePickerAlgo.Create();
                picker.SetView(Keep(Keep(Handle_IVtkVTK_View.Create(Vtk("renderer", made)), made).AsIVtk_IView(), made));
                return name == "Handle_IVtkOCC_ShapePickerAlgo" ? picker : SceneUpcast(Keep(picker, made), picker.AsIVtk_IShapePickerAlgo());
            case "IVtkTools_ShapePicker":
                IVtkTools_ShapePicker tool = IVtkTools_ShapePicker.New();
                if (call != "SetRenderer") tool.SetRenderer(Vtk("renderer", made));
                return tool;
        }
        return null;
    }

    private static object? ApplicationArgument(string owner, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string call = member.Name, name = parameter.Name ?? "";
        Type t = parameter.ParameterType;
        if (t.IsByRef) t = t.GetElementType()!;
        if (owner.StartsWith("Handle_TObj_", StringComparison.Ordinal))
            switch (t.Name)
            {
                case "Handle_TObj_Model": return member is ConstructorInfo || call == "Create" ? ObjectModel(made) : NewModel(made);
                case "Handle_TDF_RelocationTable": return Handle_TDF_RelocationTable.Create();
                case "Handle_TObj_TNameContainer": return ObjectModel(made).GetDictionary();
                case "Handle_TCollection_HExtendedString": return Handle_TCollection_HExtendedString.Create(call is "RegisterName" or "SetStatus" or "SetName" ? "SweepName" : ModelPartitionName);
                case "TDF_Label": return call == "Clone" ? BesidePartition(made) : owner == "Handle_TObj_Model" ? ObjectModel(made).GetLabel() : null;
                case "Handle_TDocStd_Document": return ObjectModel(made).GetDocument();
                case "Handle_Message_Messenger": return Message.DefaultMessenger();
                case "TCollection_ExtendedString" when call is "Load" or "SaveAs":
                    if (call == "Load") NewModel(made).SaveAs(ModelPath(made));
                    return ModelPath(made);
                case "NativeMemoryStream":
                    var stream = new NativeMemoryStream();
                    if (call == "Load") NewModel(made).SaveAs(stream);
                    return stream;
            }
        if (t == typeof(nint))
            return name switch
            {
                "theRenderer" => Vtk("renderer", made), "theActor" or "theShapeActor" => Vtk("actor", made), "theMapper" => Vtk("mapper", made), "theColorTable" => Vtk("table", made), "theData" => Vtk("data", made),
                "o" => Vtk("actor", made), "poly" => Keep(new CallerMemory(100, 100, 0, 200, 100, 0, 150, 200, 0), made).Address, "thePos" => Keep(new CallerMemory(150, 150, 0, 160, 160, 0, 0, 0), made).Address,
                "thePolyLine" or "argument0" => PolylineRows(made), _ => (nint)0,
            };
        return t.Name switch
        {
            "IVtkTools_ShapeDataSource" => BoxSource(made), "Int32" when name is "theNbPoints" => 3, "Double" when owner.StartsWith("IVtkToolsFunctions", StringComparison.Ordinal) => 0.5,
            "Double" => name.Contains("Max", StringComparison.Ordinal) || name.EndsWith('1') ? 200.0 : 100.0, "IVtk_MeshType" => IVtk_MeshType.MT_ShadedFace, _ => null,
        };
    }

    private static nint PolylineRows(List<IDisposable> made) // Three points, each a pointer to its x and y.
    {
        nint points = Keep(new CallerMemory(100, 100, 200, 100, 150, 200), made).Address;
        nint rows = Keep(new CallerMemory(0, 0, 0), made).Address;
        for (int i = 0; i < 3; i++) Marshal.WriteIntPtr(rows, i * IntPtr.Size, points + 2 * i * sizeof(double));
        return rows;
    }
}
