// Step 13 of the construct-dispose sweep (since schema 16; the second batch since schema 17, the third since schema 18, the
// fourth, of classes that need a receiver or arguments of a certain content, in SweepReceivers.cs since schema 19): members
// that no target of steps 1 to 12 ran to its end run once more on objects that an OCCT workflow made, as an application would
// have them, instead of default or synthesized ones:
//   view (a hidden, virtual window: a Win32 popup on Windows; since 2026-12-16 an X window on Linux, which needs an X display,
//     else its targets are receiver exceptions; never mapped, so nothing is shown): the OpenGL driver of a display connection, a viewer with its default
//     lights, a view bound to the window and an interactive context that displays a box, fitted and redrawn; then the context's
//     selector after a pick at the view's centre, its volume manager and active volume (as its rectangular frustum classes), the
//     triangular frustum set of a polyline pick, the presentation manager, the selection, the view's Graphic3d and OpenGL views,
//     the driver's shared OpenGL context and a PBR environment on it, and a Draw test view bound to a second window;
//   storage: FSD binary, compact and text drivers open on a file in the child's working directory, for writing or, for members
//     whose name reads (Read, Get, >>), for reading a file that StdStorage wrote with empty data; the base driver (the binary one)
//     and StdObjMgt write and read data over the same driver; a driver's own reading members (since the second batch) read a
//     file that the driver wrote section by section (one type, root, reference and object, whose data are the integer 1), in
//     the section they read: the driver began reading it (after the info section, where the binary driver reads the section
//     offsets), and for values (Get, >>) also the first object's data;
//   modelling: a fillet and a chamfer builder that computed one edge of the box, with their spines; the elementary spine of a
//     fillet whose radius varies along that edge (a constant one between planes is a known case without one); a hidden-line
//     algorithm that computed the box, with its data structure and the geometry of its first edge and face; the old boolean
//     filler of the box and a second box overlapping it, with its data structure, faces filler and builder, and the
//     intersection of two planar faces with its first line and point; the pave filler of the same boxes with its data
//     structure and context; the projections of a line onto a plane;
//   approximation (second batch): a multi-line of ten points on a parabola, its Bezier and B-spline approximations, the
//     variational one, and the least-squares, function and gradient classes of AppDef over all its points (four poles, no
//     constraints, uniform parameters, B-spline knots 0 and 1 of multiplicity 4);
//   approximation of intersection lines (third batch): the same ten points as a line on two surfaces (IntSurf_LineOn2S; the
//     parameters are x and z on the first surface, x and 0 on the second), its walking line (IntPatch_WLine) and approximation
//     line (BRepApprox_ApproxLine), their multi-lines without surfaces (one 3D curve, points 1 to 10), GeomInt_WLApprox and
//     BRepApprox_Approx that approximated them, and the classes that GeomInt and BRepApprox instantiate from the generic code
//     of AppDef's (compute lines, least squares, functions and gradients), made with AppDef's arguments;
//   surface adaptor (third batch): a BRepAdaptor_Surface of the box's first face or, for a member that reads one kind of
//     surface (Cone, Torus, BSpline, NbUKnots, BasisSurface, AxeOfRevolution and the like), of a face of that kind on
//     [0, 1] x [0, 1] (see AdaptorSurface); the same face for such a member of the hidden-line surface;
//   IVtk selection (third batch): the box as an IVtk shape, a shape picker algorithm, and the selectable object that the picker
//     made when it turned on the shape's selection mode (IVtkOCC_SelectableObject has no wrapped constructor: the generator
//     leaves it out, as TKIVtk does not export the definitions its vtable needs);
//   draft law and expressions (third batch): the draft law of the box's first wire along +Z, as BRepFill_Draft makes it; the
//     unary function f(2) of f(x) = x * x and the binary one g(2, 3) of g(x, y) = x * y;
//   sweeping and conversion (third batch): the location law of a corrected Frenet trihedron along a quarter circle of radius 20,
//     as BRepFill_PipeShell makes it, with the section placement of a circle across it and the sweep along it; the circular
//     blend between two lines parallel to a third; Jacobi and Hermite-Jacobi polynomials of work degree 10 with C1
//     constraints and an FEmTool curve over two elements of the latter; a grid of one bilinear polynomial converted to poles;
//     and the receivers of the two conversion bases that have only protected constructors, a circle converted to a 2D
//     B-spline and a sphere converted to a B-spline surface;
//   exchange: a STEP writer that transferred a compound (the box, a cylinder, a sphere, a cone, a torus and a cylinder converted
//     to NURBS; the box alone before the second batch) and wrote it to a file, with its transfer writer, finder process (whose
//     model is the STEP model) and a shape mapper of the box as finder (second batch), and the XDE write actor; a STEP reader
//     that read and transferred that file, with its work session, model, transfer reader and process, controller, write actor
//     and an AP209 constructor on the session; IGES writers of the compound in BRep and in face mode and readers of their files
//     (second batch); every handle of a STEP entity class or of an IGES entity (IGESData_IGESEntity and the classes derived
//     from it) is the first entity of its kind in the models read back (second batch; since the third, an argument of a kind
//     that no model has is synthesized as in steps 1 to 11, as before the second batch); an OCAF triangulation attribute on a
//     label of a new data framework.
// Within one target the receiver and every argument of a type a workflow makes (and every shape argument: the box, its first
// sub-shape of the kind) come from one scene, built for that target and released after it, so a view's argument is that view's
// context. Other arguments are synthesized as in steps 1 to 11. Chosen are the instance members of those types, and the static
// members and construction forms that take one of them, whose binding no target traced and that no target stopped (hung or
// memory limit). A failure while making the receiver or the arguments is a receiver exception. Nothing of it is a valid
// argument, so a fault is an OCCT precondition (occt_precondition_workflow); it is not run again alone, as an earlier
// target of the same child may have caused it.
using System.Globalization;
using System.Reflection;
using OCCT;
#if OCCT_WINDOWS
using SceneWindow = OCCT.Handle_WNT_Window;
#else
using SceneWindow = OCCT.Handle_Xw_Window;
#endif

internal static partial class SweepCases
{
    private const string WorkflowFile = "workflows.txt";
#if OCCT_WINDOWS
    private const string SceneWindowType = "Handle_WNT_Window";
#else
    private const string SceneWindowType = "Handle_Xw_Window";
#endif

    // The objects of the running workflow target by name, or null outside step 13; what to undo before they are released.
    private static Dictionary<string, object>? scene;
    private static List<Action>? sceneCleanup;
    private static bool sceneReading;
    private static string? sceneSection; // See ReadSection; whether the data hold values (not before EndReadPersistentObjectData).
    private static bool sceneValues;
    private static string? sceneSurface; // See AdaptorSurface (third batch).

    private static readonly HashSet<string> WorkflowTypes = new(StringComparer.Ordinal)
    {
        SceneWindowType, "Handle_Aspect_Window", "Handle_OpenGl_GraphicDriver", "Handle_Graphic3d_GraphicDriver", "Handle_V3d_Viewer",
        "Handle_V3d_View", "Handle_AIS_InteractiveContext", "Handle_AIS_Shape", "Handle_ViewerTest_V3dView", "Handle_Graphic3d_CView",
        "Handle_OpenGl_View", "Handle_OpenGl_Context", "Handle_OpenGl_PBREnvironment", "Handle_SelectMgr_ViewerSelector",
        "SelectMgr_SelectingVolumeManager", "Handle_SelectMgr_BaseIntersector", "Handle_SelectMgr_BaseFrustum", "Handle_SelectMgr_Frustum_4_",
        "Handle_SelectMgr_RectangularFrustum", "Handle_SelectMgr_TriangularFrustumSet", "Handle_PrsMgr_PresentationManager", "Handle_AIS_Selection",
        "Handle_FSD_BinaryFile", "Handle_FSD_CmpFile", "Handle_FSD_File", "Handle_Storage_BaseDriver", "StdObjMgt_WriteData", "StdObjMgt_ReadData",
        "ChFi3d_FilBuilder", "ChFi3d_ChBuilder", "ChFi3d_Builder", "Handle_ChFiDS_Spine", "Handle_ChFiDS_FilSpine", "Handle_ChFiDS_ChamfSpine",
        "Handle_ChFiDS_ElSpine", "Handle_HLRBRep_Algo", "Handle_HLRBRep_Data", "HLRBRep_Curve", "HLRBRep_Surface", "TopOpeBRep_DSFiller",
        "Handle_TopOpeBRepDS_HDataStructure", "TopOpeBRepDS_DataStructure", "TopOpeBRep_FacesFiller", "TopOpeBRep_FacesIntersector",
        "TopOpeBRep_LineInter", "TopOpeBRep_VPointInter", "Handle_TopOpeBRepBuild_HBuilder", "TopOpeBRepBuild_Builder", "BOPAlgo_PaveFiller",
        "BOPDS_DS", "Handle_IntTools_Context", "Handle_ProjLib_ProjectedCurve", "Handle_ProjLib_CompProjectedCurve", "XSControl_Reader",
        "STEPControl_Reader", "Handle_XSControl_WorkSession", "Handle_StepData_StepModel", "Handle_Interface_InterfaceModel",
        "Handle_XSControl_TransferReader", "Handle_Transfer_TransientProcess", "Handle_XSControl_Controller", "Handle_STEPControl_ActorWrite",
        "StepAP209_Construct", "Handle_TDataXtd_Triangulation",
        // Second batch.
        "STEPControl_Writer", "Handle_XSControl_TransferWriter", "Handle_Transfer_FinderProcess", "Handle_Transfer_ProcessForFinder",
        "Handle_TransferBRep_ShapeMapper", "Handle_Transfer_Finder", "Handle_STEPCAFControl_ActorWrite", "IGESControl_Writer", "IGESControl_Reader",
        "Handle_IGESData_IGESModel", "AppDef_MultiLine", "AppDef_Compute",
        "AppDef_BSplineCompute", "AppDef_Variational", "AppDef_TheLeastSquares", "AppDef_ParLeastSquareOfTheGradient",
        "AppDef_ParLeastSquareOfMyGradientOfCompute", "AppDef_ParLeastSquareOfMyGradientbisOfBSplineCompute",
        "AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute", "AppDef_TheFunction", "AppDef_ParFunctionOfTheGradient",
        "AppDef_ParFunctionOfMyGradientOfCompute", "AppDef_ParFunctionOfMyGradientbisOfBSplineCompute",
        "AppDef_BSpParFunctionOfMyBSplGradientOfBSplineCompute", "AppDef_TheGradient", "AppDef_MyGradientOfCompute",
        "AppDef_MyGradientbisOfBSplineCompute", "AppDef_MyBSplGradientOfBSplineCompute",
        // Third batch.
        "Handle_BRepAdaptor_Surface", "Handle_IntSurf_LineOn2S", "Handle_IntPatch_WLine", "Handle_BRepApprox_ApproxLine",
        "GeomInt_TheMultiLineOfWLApprox", "GeomInt_WLApprox", "GeomInt_TheComputeLineOfWLApprox", "GeomInt_TheComputeLineBezierOfWLApprox",
        "GeomInt_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfWLApprox", "GeomInt_ParLeastSquareOfMyGradientbisOfTheComputeLineOfWLApprox",
        "GeomInt_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfWLApprox", "GeomInt_ParFunctionOfMyGradientOfTheComputeLineBezierOfWLApprox",
        "GeomInt_ParFunctionOfMyGradientbisOfTheComputeLineOfWLApprox", "GeomInt_BSpParFunctionOfMyBSplGradientOfTheComputeLineOfWLApprox",
        "GeomInt_MyGradientOfTheComputeLineBezierOfWLApprox", "GeomInt_MyGradientbisOfTheComputeLineOfWLApprox",
        "GeomInt_MyBSplGradientOfTheComputeLineOfWLApprox",
        "BRepApprox_TheMultiLineOfApprox", "BRepApprox_Approx", "BRepApprox_TheComputeLineOfApprox", "BRepApprox_TheComputeLineBezierOfApprox",
        "BRepApprox_ParLeastSquareOfMyGradientOfTheComputeLineBezierOfApprox", "BRepApprox_ParLeastSquareOfMyGradientbisOfTheComputeLineOfApprox",
        "BRepApprox_BSpParLeastSquareOfMyBSplGradientOfTheComputeLineOfApprox", "BRepApprox_ParFunctionOfMyGradientOfTheComputeLineBezierOfApprox",
        "BRepApprox_ParFunctionOfMyGradientbisOfTheComputeLineOfApprox", "BRepApprox_BSpParFunctionOfMyBSplGradientOfTheComputeLineOfApprox",
        "BRepApprox_MyGradientOfTheComputeLineBezierOfApprox", "BRepApprox_MyGradientbisOfTheComputeLineOfApprox",
        "BRepApprox_MyBSplGradientOfTheComputeLineOfApprox",
        "Handle_IVtkOCC_Shape", "Handle_IVtkOCC_ShapePickerAlgo", "Handle_IVtkOCC_SelectableObject",
        "Handle_BRepFill_DraftLaw", "Handle_Expr_UnaryFunction", "Handle_Expr_BinaryFunction",
        "Handle_GeomFill_LocationLaw", "GeomFill_SectionPlacement", "GeomFill_Sweep", "Handle_GeomFill_CircularBlendFunc",
        "PLib_JacobiPolynomial", "PLib_HermitJacobi", "Handle_FEmTool_Curve", "Convert_GridPolynomialToPoles",
        "Convert_ConicToBSplineCurve", "Convert_ElementarySurfaceToBSplineSurface",
    };

    // Second batch: the entity packages of STEP and IGES; a handle of one of their classes, and of the IGESData entity classes, is
    // taken from the models read back (the first entity of its kind).
    private static readonly HashSet<string> EntityPackages = new(StringComparer.Ordinal)
    {
        "StepAP203", "StepAP209", "StepAP214", "StepAP242", "StepBasic", "StepDimTol", "StepElement", "StepFEA", "StepGeom",
        "StepKinematics", "StepRepr", "StepShape", "StepVisual", "IGESAppli", "IGESBasic", "IGESDefs", "IGESDimen", "IGESDraw",
        "IGESGeom", "IGESGraph", "IGESSolid",
    };

    private static Dictionary<string, Type>? entityTypes;

    private static bool IsModelEntity(Type type)
    {
        if (type.Namespace != "OCCT" || !type.Name.StartsWith("Handle_", StringComparison.Ordinal)) return false;
        string name = type.Name["Handle_".Length..];
        int package = name.IndexOf('_');
        if (package <= 0 || !EntityPackages.Contains(name[..package]) && !name.StartsWith("IGESData_", StringComparison.Ordinal)) return false;
        // IGES packages also hold modules, protocols and tools: only IGESData_IGESEntity and its derived classes are entities.
        return !name.StartsWith("IGES", StringComparison.Ordinal) || name == "IGESData_IGESEntity"
               || type.GetMethod("AsIGESData_IGESEntity", Type.EmptyTypes) is not null;
    }

    private static bool IsWorkflowType(Type type) => type.Namespace == "OCCT" && WorkflowTypes.Contains(type.Name) || IsModelEntity(type);

    private static readonly HashSet<string> StorageDrivers = new(StringComparer.Ordinal)
    {
        "Handle_FSD_BinaryFile", "Handle_FSD_CmpFile", "Handle_FSD_File", "Handle_Storage_BaseDriver",
    };

    private static readonly HashSet<string> ValueReads = new(StringComparer.Ordinal)
    {
        "GetBoolean", "GetCharacter", "GetExtCharacter", "GetInteger", "GetReal", "GetReference", "GetShortReal",
    };

    // The section a reading member of a storage driver reads (second batch), or null.
    private static string? ReadSection(string member) => member switch
    {
        "ReadInfo" => "info",
        "ReadComment" => "comment",
        "TypeSectionSize" or "ReadTypeInformations" => "type",
        "RootSectionSize" or "ReadRoot" => "root",
        "RefSectionSize" or "ReadReferenceType" => "ref",
        "ReadPersistentObjectHeader" => "data",
        "EndReadPersistentObjectData" => "object",
        _ when ValueReads.Contains(member) || member.StartsWith("OperatorShiftRight", StringComparison.Ordinal) => "object",
        _ => null,
    };

    // Arguments only: taken from the scene's box inside a workflow target, but they choose no members.
    private static readonly HashSet<string> SceneShapes = new(StringComparer.Ordinal)
    {
        "TopoDS_Shape", "TopoDS_Solid", "TopoDS_Shell", "TopoDS_Face", "TopoDS_Wire", "TopoDS_Edge", "TopoDS_Vertex",
    };

    private static bool FromScene(Type type) => scene != null && (IsWorkflowType(type) || type.Namespace == "OCCT" && SceneShapes.Contains(type.Name));

    private static bool TakesWorkflow(MethodBase member) => member.GetParameters().Any(p => !p.ParameterType.IsByRef && IsWorkflowType(p.ParameterType));

    private static bool Reads(MethodBase member) =>
        member.Name.Contains("Read", StringComparison.Ordinal) || member.Name.StartsWith("Get", StringComparison.Ordinal)
        || member.Name.Contains("ShiftRight", StringComparison.Ordinal);

    private static List<string[]> ReadWorkflows(string directory) =>
        File.Exists(Path.Combine(directory, WorkflowFile)) ? [.. File.ReadAllLines(Path.Combine(directory, WorkflowFile)).Select(l => l.Split('\t'))] : [];

    // The parent's choice after step 12: type and member (as in retries.txt).
    private static List<string> PickWorkflows(List<Target> targets, Func<int, string?> state, HashSet<string> traced)
    {
        var stopped = new HashSet<(Type, MethodBase)>();
        for (int i = 0; i < targets.Count; i++)
            if (targets[i].Member is { } member && state(i) is "hung" or "memory_limit") stopped.Add((targets[i].Type, member));
        var lines = new List<string>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        bool Possible(ParameterInfo p) => !IsRaw(p.ParameterType) && (!p.ParameterType.IsByRef && IsWorkflowType(p.ParameterType) || Synthesizable(p.ParameterType));
        bool Prepared(ParameterInfo p) => Possible(p) || IsGraphType(p.ParameterType) || IsBaseType(p.ParameterType); // Base classes and abstract classes: SweepBases.cs.
        void Add(Type type, MethodBase member) => AddIf(type, member, IsPreparedType(type) ? Prepared : Possible);
        void AddIf(Type type, MethodBase member, Func<ParameterInfo, bool> takes)
        {
            if (stopped.Contains((type, member)) || !member.GetParameters().All(takes)) return;
            if (member.GetCustomAttribute<OCCT.Diagnostics.BindingMemberAttribute>()?.Id is not { } id || traced.Contains(id)) return;
            string line = type.FullName + "\t" + (member.IsStatic ? "static " : "") + Form(member);
            if (seen.Add(line)) lines.Add(line);
        }
        List<Type> types = [.. ModuleTypes().Where(t => !t.IsGenericTypeDefinition)];
        foreach (Type type in types.Where(IsWorkflowType))
            foreach (MethodInfo method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                         .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name)).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                Add(type, method);
        foreach (Type type in StaticTypes())
            foreach (MethodInfo method in StaticMembers(type).Where(TakesWorkflow))
                Add(type, method);
        foreach (Type type in types.Where(t => !t.IsAbstract && typeof(IDisposable).IsAssignableFrom(t)))
            foreach (MethodBase form in Forms(type).Where(TakesWorkflow))
                Add(type, form);
        foreach (Type type in types.Where(IsPreparedType)) // Fourth and fifth batch, after the others: their targets keep their order.
        {
            bool only = IsObjectType(type) && !IsWorkflowType(type); // A family of the fifth batch: the members named there.
            foreach (MethodInfo method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                         .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name)).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                if (!only || IsObjectMember(type, method)) Add(type, method);
            foreach (MethodInfo method in StaticMembers(type)) if (!only || IsObjectMember(type, method)) Add(type, method);
            if (!type.IsAbstract && typeof(IDisposable).IsAssignableFrom(type))
                foreach (MethodBase form in Forms(type)) if (!only || IsObjectMember(type, form)) Add(type, form);
        }
        PickRemainders(types, AddIf, Prepared); // Seventh batch (SweepRemainders.cs).
        lines.AddRange(DirectCalls.Select(m => DirectLine + "\t" + m.Name)); // Ninth batch (SweepDirect.cs), always.
        return lines;
    }

    private static void WorkflowTargets(List<Target> targets, List<string[]> lines)
    {
        if (lines.Count == 0) return;
        var types = ModuleTypes().Where(t => !t.IsGenericTypeDefinition).ToDictionary(t => t.FullName!, StringComparer.Ordinal);
        var members = new Dictionary<Type, Dictionary<string, MethodBase>>();
        foreach (string[] line in lines)
        {
            if (line[0] == DirectLine)
            {
                targets.Add(new Target("workflow", typeof(Direct), typeof(Direct).GetMethod(line[1])!, false, false, null, "workflow", false, int.MaxValue));
                continue;
            }
            Type type = types[line[0]];
            if (!members.TryGetValue(type, out var byKey))
            {
                members[type] = byKey = new(StringComparer.Ordinal);
                foreach (MethodBase m in type.GetConstructors().Concat<MethodBase>(type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly)
                             .Where(m => !m.IsGenericMethodDefinition)).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                    byKey.TryAdd(MemberKey(type, m), m);
            }
            targets.Add(new Target("workflow", type, byKey[type.FullName + "|" + line[1]], false, false, null, "workflow", false, int.MaxValue));
        }
    }

    // Runs a workflow target; its receiver, if any, is in made at owner.
    private static object? RunWorkflow(Target target, List<IDisposable> made, ref int owner)
    {
        MethodBase member = target.Member!;
        bool prepared = IsPreparedType(target.Type), kept = IsKept(target); // Fourth and fifth batch (SweepReceivers.cs, SweepObjects.cs); SweepKept.cs.
        scene = new(StringComparer.Ordinal) { ["member"] = member.Name };
        sceneCleanup = [];
        sceneSection = StorageDrivers.Contains(target.Type.Name) ? ReadSection(member.Name) : null;
        sceneValues = sceneSection == "object" && member.Name != "EndReadPersistentObjectData";
        sceneReading = Reads(member) || sceneSection != null;
        sceneSurface = AdaptorSurface(member.Name);
        try
        {
            if (target.Type == typeof(Direct)) return member.Invoke(null, [made]);
            IDisposable? receiver = null;
            object?[] arguments;
            try
            {
                if (IsInstance(member))
                {
                    receiver = (kept ? null : RemainderReceiver(target.Type, member, made)) ?? (prepared ? PreparedReceiver(target.Type, member, made) : null);
                    if (receiver == null)
                        receiver = IsWorkflowType(target.Type) ? (IDisposable)Scene(target.Type.Name, made) : (IDisposable)Synthesize(target.Type, made)!;
                    else if (IsNullHandle(receiver)) throw new InvalidOperationException($"The prepared {target.Type.Name} is null.");
                    else if (!made.Any(m => ReferenceEquals(m, receiver))) made.Add(receiver);
                    owner = made.FindIndex(m => ReferenceEquals(m, receiver));
                }
                arguments = [.. member.GetParameters().Select(p => Keeping((kept ? null : RemainderArgument(target.Type, member, p, receiver, made)) ?? (prepared ? PreparedArgument(target.Type, member, p, receiver, made) : null) ?? (kept ? null : EmptyHandle(p.ParameterType)), made) ?? Argument(p, made))];
            }
            catch (Exception failure)
            {
                throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
            }
            return member is ConstructorInfo constructor ? constructor.Invoke(arguments) : member.Invoke(receiver, arguments);
        }
        finally
        {
            for (int i = sceneCleanup.Count - 1; i >= 0; i--) Try(sceneCleanup[i]);
            scene = null;
            sceneCleanup = null;
            sceneSection = null;
            sceneSurface = null;
        }
    }

    private static object? Keeping(object? argument, List<IDisposable> made)
    {
        if (argument is IDisposable owned && !made.Any(m => ReferenceEquals(m, owned))) made.Add(owned);
        return argument;
    }

    // A scene object, made once per target; it is in made.
    private static object Scene(string name, List<IDisposable> made)
    {
        if (scene!.TryGetValue(name, out object? known)) return known;
        object value = Build(name, made);
        if (IsNullHandle(value)) throw new InvalidOperationException($"The workflow made a null {name}.");
        if (!made.Any(m => ReferenceEquals(m, value))) made.Add((IDisposable)value);
        scene[name] = value;
        return value;
    }

    private static T S<T>(string name, List<IDisposable> made) => (T)Scene(name, made);

    // An argument of a type a workflow makes (Synthesize, step 13). Since the third batch, an entity of a kind that no model read
    // back has is null, and the argument is synthesized as in steps 1 to 11: the second batch made such a target a receiver
    // exception, and the bindings that schema 16 had run with a synthesized entity (StepAP209_Construct.GetElements1D and four
    // more, two StepToTopoDS_TranslateCompositeCurve forms) lost their run in c80-05. A receiver of such a kind stays an exception.
    private static object? SceneArgument(Type type, List<IDisposable> made)
    {
        if (!IsModelEntity(type) || scene!.ContainsKey(type.Name)) return Scene(type.Name, made);
        if (FindEntity(type, made) is not { } entity) return null;
        if (!made.Any(m => ReferenceEquals(m, entity))) made.Add((IDisposable)entity);
        scene[type.Name] = entity;
        return entity;
    }

    private static T SceneUpcast<T>(IDisposable from, T upcast) where T : IDisposable
    {
        UpcastFrom.AddOrUpdate(upcast, from);
        return upcast;
    }

    private static TopoDS_Shape SubShape(TopAbs_ShapeEnum kind, List<IDisposable> made)
    {
        var explorer = Keep(new TopExp_Explorer(S<TopoDS_Shape>("TopoDS_Shape", made), kind), made);
        return Keep(explorer.Current(), made);
    }

    private static Handle_StdStorage_Data EmptyStorage(List<IDisposable> made) => Keep(Handle_StdStorage_Data.Create(), made);

    // A driver of the type, open for writing on a new file or for reading a file that StdStorage wrote with empty data.
    private static T Driver<T>(Func<T> create, Func<T, Handle_Storage_BaseDriver> upcast, string file, List<IDisposable> made) where T : IDisposable
    {
        var path = Keep(new TCollection_AsciiString(file), made);
        T writer = Keep(create(), made);
        Handle_Storage_BaseDriver written = Keep(upcast(writer), made);
        Storage_Error status = written.Open(path, Storage_OpenMode.Storage_VSWrite);
        if (status != Storage_Error.Storage_VSOk) throw new InvalidOperationException($"Opening {file} for writing: {status}.");
        if (!sceneReading) return writer;
        if (sceneSection == null)
        {
            status = StdStorage.Write(written, EmptyStorage(made));
            if (status != Storage_Error.Storage_VSOk) throw new InvalidOperationException($"Writing {file}: {status}.");
        }
        else WriteSections(written, made);
        written.Close();
        T reader = create();
        Handle_Storage_BaseDriver read = Keep(upcast(reader), made);
        status = read.Open(path, Storage_OpenMode.Storage_VSRead);
        if (status != Storage_Error.Storage_VSOk) throw new InvalidOperationException($"Opening {file} for reading: {status}.");
        if (sceneSection != null) EnterSection(read, sceneSection);
        return reader;
    }

    private static void Written(Storage_Error status, string section)
    {
        if (status != Storage_Error.Storage_VSOk) throw new InvalidOperationException($"Writing the {section} section: {status}.");
    }

    // What StdStorage would write for one root object of one type, written by the driver itself (second batch).
    private static void WriteSections(Handle_Storage_BaseDriver driver, List<IDisposable> made)
    {
        TCollection_AsciiString Ascii(string text) => Keep(new TCollection_AsciiString(text), made);
        TCollection_ExtendedString Extended(string text) => Keep(new TCollection_ExtendedString(text), made);
        Written(driver.BeginWriteInfoSection(), "info");
        driver.WriteInfo(1, Ascii("1"), Ascii("2026-12-14"), Ascii("occt"), Ascii("1"), Extended("occt"), Ascii("1"), Extended("occt"),
                         Keep(new NCollection_Sequence_TCollection_AsciiString(), made));
        Written(driver.EndWriteInfoSection(), "info");
        Written(driver.BeginWriteCommentSection(), "comment");
        driver.WriteComment(Keep(new NCollection_Sequence_TCollection_ExtendedString(), made));
        Written(driver.EndWriteCommentSection(), "comment");
        Written(driver.BeginWriteTypeSection(), "type");
        driver.SetTypeSectionSize(1);
        driver.WriteTypeInformations(1, Ascii("occt"));
        Written(driver.EndWriteTypeSection(), "type");
        Written(driver.BeginWriteRootSection(), "root");
        driver.SetRootSectionSize(1);
        driver.WriteRoot(Ascii("root"), 1, Ascii("occt"));
        Written(driver.EndWriteRootSection(), "root");
        Written(driver.BeginWriteRefSection(), "reference");
        driver.SetRefSectionSize(1);
        driver.WriteReferenceType(1, 1);
        Written(driver.EndWriteRefSection(), "reference");
        Written(driver.BeginWriteDataSection(), "data");
        driver.WritePersistentObjectHeader(1, 1);
        driver.BeginWritePersistentObjectData();
        // Every text and binary reading of a value accepts the integer 1 (a Boolean, a character code, a real).
        if (sceneValues) for (int i = 0; i < 4; i++) Keep(driver.PutInteger(1), made);
        for (int i = 0; i < sceneZeros; i++) Keep(sceneFalling ? driver.PutReal(1.4 / (1 + 0.1 * i)) : driver.PutInteger(0), made); // For the persistent classes (SweepObjects.cs).
        sceneContent?.Invoke(driver); // Seventh batch (SweepDocuments.cs).
        driver.EndWritePersistentObjectData();
        Written(driver.EndWriteDataSection(), "data");
    }

    private static void EnterSection(Handle_Storage_BaseDriver driver, string section)
    {
        // FSD_BinaryFile loads the section offsets in BeginReadInfoSection; the text drivers find later sections by searching forward.
        if (section != "info" && driver.BeginReadInfoSection() is var info && info != Storage_Error.Storage_VSOk)
            throw new InvalidOperationException($"Reading the info section before the {section} section: {info}.");
        Storage_Error status = section switch
        {
            "info" => driver.BeginReadInfoSection(),
            "comment" => driver.BeginReadCommentSection(),
            "type" => driver.BeginReadTypeSection(),
            "root" => driver.BeginReadRootSection(),
            "ref" => driver.BeginReadRefSection(),
            _ => driver.BeginReadDataSection(),
        };
        if (status != Storage_Error.Storage_VSOk) throw new InvalidOperationException($"Reading the {section} section: {status}.");
        if (section != "object") return;
        int reference = 0, type = 0;
        driver.ReadPersistentObjectHeader(ref reference, ref type);
        driver.BeginReadPersistentObjectData();
    }

    private static object Entity(Type type, List<IDisposable> made) =>
        FindEntity(type, made) ?? InitializedEntity(type, made) ?? throw new InvalidOperationException($"No model read back has a {type.Name["Handle_".Length..]}.");

    // The first entity of the type's kind in the STEP model, or in the IGES models (BRep mode first); null if none has one.
    private static object? FindEntity(Type type, List<IDisposable> made)
    {
        string kind = type.Name["Handle_".Length..];
        MethodInfo downCast = type.GetMethod("DownCast", BindingFlags.Public | BindingFlags.Static, [typeof(Handle_Standard_Transient)])
                              ?? throw new InvalidOperationException($"{type.Name} has no DownCast from Standard_Transient.");
        string[] models = kind.StartsWith("Step", StringComparison.Ordinal) ? ["Handle_StepData_StepModel"] : ["Handle_IGESData_IGESModel", "iges faces model"];
        foreach (string model in models)
        {
            (int count, Func<int, Handle_Standard_Transient> value) = Scene(model, made) switch
            {
                Handle_StepData_StepModel step => (step.NbEntities(), (Func<int, Handle_Standard_Transient>)step.Value),
                Handle_IGESData_IGESModel iges => (iges.NbEntities(), (Func<int, Handle_Standard_Transient>)iges.Value),
                var other => throw new InvalidOperationException($"{other.GetType().Name} is not a model."),
            };
            for (int i = 1; i <= count; i++)
            {
                Handle_Standard_Transient item = Keep(value(i), made);
                if (item.IsKind(kind)) return downCast.Invoke(null, [item])!;
            }
        }
        return null;
    }

    private static math_VectorBase_double_ ApproxParameters(List<IDisposable> made)
    {
        var parameters = Keep(new math_VectorBase_double_(1, 10), made);
        for (int i = 1; i <= 10; i++) parameters.SetValueMutable(i, (i - 1) / 9.0);
        return parameters;
    }

    private static Handle_NCollection_HArray1_AppParCurves_ConstraintCouple ApproxConstraints(List<IDisposable> made)
    {
        var constraints = Keep(Handle_NCollection_HArray1_AppParCurves_ConstraintCouple.Create(1, 2), made);
        constraints.SetValue(1, Keep(new AppParCurves_ConstraintCouple(1, AppParCurves_Constraint.AppParCurves_NoConstraint), made));
        constraints.SetValue(2, Keep(new AppParCurves_ConstraintCouple(10, AppParCurves_Constraint.AppParCurves_NoConstraint), made));
        return constraints;
    }

    private static NCollection_Array1_double ApproxKnots(List<IDisposable> made)
    {
        var knots = Keep(new NCollection_Array1_double(1, 2), made);
        knots.SetValue(1, 0);
        knots.SetValue(2, 1);
        return knots;
    }

    private static NCollection_Array1_int ApproxMults(List<IDisposable> made)
    {
        var mults = Keep(new NCollection_Array1_int(1, 2), made);
        mults.SetValue(1, 4);
        mults.SetValue(2, 4);
        return mults;
    }

    // Third batch: the kind of surface that a member of a surface adaptor or tool reads, or null for the box's face (wf-smoke-04:
    // on the planar face these members raised GeomAdaptor_Surface's type errors, and UPeriod and VPeriod Standard_NoSuchObject).
    private static string? AdaptorSurface(string member) => member switch
    {
        "Cone" => "cone",
        "Cylinder" or "UPeriod" => "cylinder",
        "Sphere" => "sphere",
        "Torus" or "VPeriod" => "torus",
        "BSpline" or "NbUKnots" or "NbVKnots" or "NbUPoles" or "NbVPoles" or "UDegree" or "VDegree" or "IsURational" or "IsVRational" => "bspline",
        "Bezier" => "bezier",
        "BasisSurface" or "OffsetValue" => "offset",
        "BasisCurve" or "Direction" => "extrusion",
        "AxeOfRevolution" => "revolution",
        _ => null,
    };

    // A face of that kind on [0, 1] x [0, 1].
    private static TopoDS_Face KindFace(string kind, List<IDisposable> made) =>
        Keep(Keep(new BRepBuilderAPI_MakeFace(KindSurface(kind, made), 0, 1, 0, 1, 1e-7), made).Face(), made);

    // A surface of that kind (since the fourth batch also a plane); the B-spline is the Bezier patch converted.
    private static Handle_Geom_Surface KindSurface(string kind, List<IDisposable> made)
    {
        gp_Ax3 frame = Keep(new gp_Ax3(), made);
        Handle_Geom_Surface Up<T>(T surface, Func<T, Handle_Geom_Surface> upcast) where T : IDisposable => Keep(upcast(Keep(surface, made)), made);
        Handle_Geom_Surface Bezier()
        {
            var poles = Keep(new NCollection_Array2_gp_Pnt(1, 2, 1, 2), made);
            for (int i = 1; i <= 2; i++)
                for (int j = 1; j <= 2; j++) poles.SetValue(i, j, Keep(new gp_Pnt(10 * (i - 1), 10 * (j - 1), i == 2 && j == 2 ? 1 : 0), made));
            return Up(Handle_Geom_BezierSurface.Create(poles), s => s.AsGeom_Surface());
        }
        Handle_Geom_Curve Circle() => Keep(Keep(Handle_Geom_Circle.Create(Keep(new gp_Ax2(), made), 5), made).AsGeom_Curve(), made);
        return kind switch
        {
            "plane" => Up(Handle_Geom_Plane.Create(frame), s => s.AsGeom_Surface()),
            "cone" => Up(Handle_Geom_ConicalSurface.Create(frame, 0.3, 5), s => s.AsGeom_Surface()),
            "cylinder" => Up(Handle_Geom_CylindricalSurface.Create(frame, 5), s => s.AsGeom_Surface()),
            "sphere" => Up(Handle_Geom_SphericalSurface.Create(frame, 5), s => s.AsGeom_Surface()),
            "torus" => Up(Handle_Geom_ToroidalSurface.Create(frame, 5, 1), s => s.AsGeom_Surface()),
            "bezier" => Bezier(),
            "bspline" => Up(GeomConvert.SurfaceToBSplineSurface(Bezier()), s => s.AsGeom_Surface()),
            "offset" => Up(Handle_Geom_OffsetSurface.Create(Up(Handle_Geom_Plane.Create(frame), s => s.AsGeom_Surface()), 1), s => s.AsGeom_Surface()),
            "extrusion" => Up(Handle_Geom_SurfaceOfLinearExtrusion.Create(Circle(), Keep(new gp_Dir(0, 0, 1), made)), s => s.AsGeom_Surface()),
            _ => Up(Handle_Geom_SurfaceOfRevolution.Create(Circle(), Keep(new gp_Ax1(Keep(new gp_Pnt(20, 0, 0), made), Keep(new gp_Dir(0, 1, 0), made)), made)),
                    s => s.AsGeom_Surface()),
        };
    }

    // Third batch: f(x) = x * x, or g(x, y) = x * y, as a general function.
    private static Handle_Expr_GeneralFunction ExprFunction(int variables, List<IDisposable> made)
    {
        var unknowns = Keep(new NCollection_Array1_opencascade__handle_Expr_NamedUnknown(1, variables), made);
        var operands = new Handle_Expr_GeneralExpression[variables];
        for (int i = 1; i <= variables; i++)
        {
            Handle_Expr_NamedUnknown unknown = Keep(Handle_Expr_NamedUnknown.Create(Keep(new TCollection_AsciiString(i == 1 ? "x" : "y"), made)), made);
            unknowns.SetValue(i, unknown);
            operands[i - 1] = Keep(unknown.AsExpr_GeneralExpression(), made);
        }
        Handle_Expr_Product product = Keep(Handle_Expr_Product.Create(operands[0], operands[variables - 1]), made);
        Handle_Expr_NamedFunction function = Keep(Handle_Expr_NamedFunction.Create(Keep(new TCollection_AsciiString(variables == 1 ? "f" : "g"), made),
                                                                                  Keep(product.AsExpr_GeneralExpression(), made), unknowns), made);
        return Keep(function.AsExpr_GeneralFunction(), made);
    }

    private static Handle_Expr_GeneralExpression ExprNumber(double value, List<IDisposable> made) =>
        Keep(Keep(Handle_Expr_NumericValue.Create(value), made).AsExpr_GeneralExpression(), made);

    private static Dictionary<string, Type>? typesByName;

    // Third batch: a class that GeomInt or BRepApprox instantiates from the generic code of AppDef's, made over the multi-line of
    // its package with the arguments that Build gives the AppDef class of the same kind. Its form is a constructor or, for the
    // functions (math_MultipleVarFunctionWithGradient, directors here), a static Create with the same parameters. Null for other names.
    private static object? LineApproximation(string name, List<IDisposable> made)
    {
        string? lineName = name.StartsWith("GeomInt_", StringComparison.Ordinal) ? "GeomInt_TheMultiLineOfWLApprox"
            : name.StartsWith("BRepApprox_", StringComparison.Ordinal) ? "BRepApprox_TheMultiLineOfApprox" : null;
        if (lineName is null) return null;
        string kind = name[(name.IndexOf('_') + 1)..];
        bool Is(string prefix) => kind.StartsWith(prefix, StringComparison.Ordinal);
        // The BSpline kinds first: their names contain the others'.
        int form = Is("TheComputeLine") ? 0 : Is("BSpParLeastSquareOf") ? 1 : Is("ParLeastSquareOf") ? 2 : Is("BSpParFunctionOf") ? 3
            : Is("ParFunctionOf") ? 4 : Is("MyBSplGradientOf") ? 5 : Is("MyGradient") ? 6 : -1;
        if (form < 0) return null;
        object line = Scene(lineName, made);
        const AppParCurves_Constraint none = AppParCurves_Constraint.AppParCurves_NoConstraint;
        object[] arguments = form switch
        {
            0 => [line],
            1 => [line, ApproxKnots(made), ApproxMults(made), 1, 10, none, none, ApproxParameters(made), 4],
            2 => [line, 1, 10, none, none, ApproxParameters(made), 4],
            3 => [line, 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 4],
            4 => [line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3],
            5 => [line, 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6],
            _ => [line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3, 1e-3, 1e-6],
        };
        Type type = TypesByName()[name];
        Type[] signature = [.. arguments.Select(a => a.GetType())];
        if (type.GetConstructor(signature) is { } constructor) return constructor.Invoke(arguments);
        if (type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, signature) is { } create) return create.Invoke(null, arguments)!;
        throw new InvalidOperationException($"{name} has no form ({string.Join(", ", signature.Select(t => t.Name))}).");
    }

    private static object Build(string name, List<IDisposable> made)
    {
        switch (name)
        {
            case "TopoDS_Shape":
                return Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Shape();
            case "box2": // Overlaps the box.
                return Keep(new BRepPrimAPI_MakeBox(Keep(new gp_Pnt(5, 5, 5), made), 10, 20, 30), made).Shape();
            case "TopoDS_Solid": return TopoDSFunctions.Solid(S<TopoDS_Shape>("TopoDS_Shape", made));
            case "TopoDS_Shell": return TopoDSFunctions.Shell(SubShape(TopAbs_ShapeEnum.TopAbs_SHELL, made));
            case "TopoDS_Face": return TopoDSFunctions.Face(SubShape(TopAbs_ShapeEnum.TopAbs_FACE, made));
            case "TopoDS_Wire": return TopoDSFunctions.Wire(SubShape(TopAbs_ShapeEnum.TopAbs_WIRE, made));
            case "TopoDS_Edge": return TopoDSFunctions.Edge(SubShape(TopAbs_ShapeEnum.TopAbs_EDGE, made));
            case "TopoDS_Vertex": return TopoDSFunctions.Vertex(SubShape(TopAbs_ShapeEnum.TopAbs_VERTEX, made));
            case SceneWindowType:
            case "window2":
#if OCCT_WINDOWS
                // A popup that is never shown and is not destroyed before the child ends; virtual, so OCCT treats it as mapped.
                SceneWindow window = SceneWindow.Create(CreateWindowEx(0, "STATIC", "OCCT sweep", unchecked((int)0x80000000), 0, 0, 64, 48, 0, 0, 0, 0));
#else
                // An X window that OCCT creates and destroys, on the display connection of the scene's driver; virtual, so it is never mapped.
                SceneWindow window = SceneWindow.Create(S<Handle_Aspect_DisplayConnection>("scene display", made), "OCCT sweep", 0, 0, 64, 48);
#endif
                window.SetVirtual(true);
                return window;
            case "Handle_Aspect_Window":
                SceneWindow own = S<SceneWindow>(SceneWindowType, made);
                return SceneUpcast(own, own.AsAspect_Window());
            case "scene display": return Handle_Aspect_DisplayConnection.Create();
            case "Handle_OpenGl_GraphicDriver":
                return Handle_OpenGl_GraphicDriver.Create(S<Handle_Aspect_DisplayConnection>("scene display", made), true);
            case "Handle_Graphic3d_GraphicDriver":
                Handle_OpenGl_GraphicDriver driver = S<Handle_OpenGl_GraphicDriver>("Handle_OpenGl_GraphicDriver", made);
                return SceneUpcast(driver, driver.AsGraphic3d_GraphicDriver());
            case "Handle_V3d_Viewer":
                Handle_V3d_Viewer viewer = Handle_V3d_Viewer.Create(S<Handle_Graphic3d_GraphicDriver>("Handle_Graphic3d_GraphicDriver", made));
                viewer.SetDefaultLights();
                viewer.SetLightOn();
                return viewer;
            case "Handle_AIS_Shape":
                return Handle_AIS_Shape.Create(S<TopoDS_Shape>("TopoDS_Shape", made));
            case "Handle_AIS_InteractiveContext":
                Handle_AIS_InteractiveContext context = Keep(Handle_AIS_InteractiveContext.Create(S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made)), made);
                context.Display(Keep(S<Handle_AIS_Shape>("Handle_AIS_Shape", made).AsAIS_InteractiveObject(), made), false);
                return context;
            case "Handle_V3d_View":
                Handle_V3d_View view = Keep(S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made).CreateView(), made);
                sceneCleanup!.Add(view.Remove); // Else the viewer keeps it.
                view.SetWindow(S<Handle_Aspect_Window>("Handle_Aspect_Window", made));
                S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made);
                view.FitAll();
                view.Redraw();
                return view;
            case "Handle_ViewerTest_V3dView":
                Handle_ViewerTest_V3dView test = Keep(Handle_ViewerTest_V3dView.Create(S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made)), made);
                sceneCleanup!.Add(test.Remove);
                SceneWindow second = S<SceneWindow>("window2", made);
                test.SetWindow(Keep(second.AsAspect_Window(), made));
                S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made);
                test.FitAll();
                test.Redraw();
                return test;
            case "Handle_Graphic3d_CView":
                return S<Handle_V3d_View>("Handle_V3d_View", made).View();
            case "Handle_OpenGl_View":
                return Handle_OpenGl_View.DownCast(S<Handle_Graphic3d_CView>("Handle_Graphic3d_CView", made));
            case "Handle_OpenGl_Context":
                S<Handle_V3d_View>("Handle_V3d_View", made); // Its window made the context.
                return S<Handle_OpenGl_GraphicDriver>("Handle_OpenGl_GraphicDriver", made).GetSharedContext();
            case "Handle_OpenGl_PBREnvironment":
                return Handle_OpenGl_PBREnvironment.Create(S<Handle_OpenGl_Context>("Handle_OpenGl_Context", made));
            case "picked": // The context after a pick at the view's centre, which it selects.
                Handle_AIS_InteractiveContext picking = S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made);
                picking.MoveTo(32, 24, S<Handle_V3d_View>("Handle_V3d_View", made), false);
                picking.SelectDetected();
                return picking;
            case "Handle_SelectMgr_ViewerSelector":
                return S<Handle_AIS_InteractiveContext>("picked", made).MainSelector();
            case "SelectMgr_SelectingVolumeManager":
                return S<Handle_SelectMgr_ViewerSelector>("Handle_SelectMgr_ViewerSelector", made).GetManager();
            case "Handle_SelectMgr_BaseIntersector":
                return S<SelectMgr_SelectingVolumeManager>("SelectMgr_SelectingVolumeManager", made).ActiveVolume();
            case "Handle_SelectMgr_BaseFrustum":
                return Handle_SelectMgr_BaseFrustum.DownCast(S<Handle_SelectMgr_BaseIntersector>("Handle_SelectMgr_BaseIntersector", made));
            case "Handle_SelectMgr_Frustum_4_":
                return Handle_SelectMgr_Frustum_4_.DownCast(S<Handle_SelectMgr_BaseIntersector>("Handle_SelectMgr_BaseIntersector", made));
            case "Handle_SelectMgr_RectangularFrustum":
                return Handle_SelectMgr_RectangularFrustum.DownCast(S<Handle_SelectMgr_BaseIntersector>("Handle_SelectMgr_BaseIntersector", made));
            case "Handle_SelectMgr_TriangularFrustumSet": // A triangle around the centre, picked as a polyline.
                var polyline = Keep(new NCollection_Array1_gp_Pnt2d(1, 3), made);
                polyline.SetValue(1, Keep(new gp_Pnt2d(16, 12), made));
                polyline.SetValue(2, Keep(new gp_Pnt2d(48, 12), made));
                polyline.SetValue(3, Keep(new gp_Pnt2d(32, 40), made));
                Handle_SelectMgr_ViewerSelector selector = Keep(S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made).MainSelector(), made);
                selector.Pick(polyline, S<Handle_V3d_View>("Handle_V3d_View", made));
                return Handle_SelectMgr_TriangularFrustumSet.DownCast(Keep(Keep(selector.GetManager(), made).ActiveVolume(), made));
            case "Handle_PrsMgr_PresentationManager":
                return S<Handle_AIS_InteractiveContext>("Handle_AIS_InteractiveContext", made).MainPrsMgr();
            case "Handle_AIS_Selection":
                return S<Handle_AIS_InteractiveContext>("picked", made).Selection();
            case "Handle_FSD_BinaryFile": return Driver(Handle_FSD_BinaryFile.Create, d => d.AsStorage_BaseDriver(), "workflow-binary.fsd", made);
            case "Handle_FSD_CmpFile": return Driver(Handle_FSD_CmpFile.Create, d => d.AsStorage_BaseDriver(), "workflow-compact.fsd", made);
            case "Handle_FSD_File": return Driver(Handle_FSD_File.Create, d => d.AsStorage_BaseDriver(), "workflow-text.fsd", made);
            case "Handle_Storage_BaseDriver":
                Handle_FSD_BinaryFile binary = S<Handle_FSD_BinaryFile>("Handle_FSD_BinaryFile", made);
                return SceneUpcast(binary, binary.AsStorage_BaseDriver());
            case "StdObjMgt_WriteData":
                return new StdObjMgt_WriteData(S<Handle_Storage_BaseDriver>("Handle_Storage_BaseDriver", made));
            case "StdObjMgt_ReadData":
                return new StdObjMgt_ReadData(S<Handle_Storage_BaseDriver>("Handle_Storage_BaseDriver", made), 1);
            case "ChFi3d_FilBuilder":
                var fillet = Keep(new ChFi3d_FilBuilder(S<TopoDS_Shape>("TopoDS_Shape", made)), made);
                fillet.Add(1, S<TopoDS_Edge>("TopoDS_Edge", made));
                fillet.Compute();
                return fillet;
            case "ChFi3d_Builder":
                return S<ChFi3d_FilBuilder>("ChFi3d_FilBuilder", made);
            case "ChFi3d_ChBuilder":
                var chamfer = Keep(new ChFi3d_ChBuilder(S<TopoDS_Shape>("TopoDS_Shape", made)), made);
                chamfer.Add(1, S<TopoDS_Edge>("TopoDS_Edge", made));
                chamfer.Compute();
                return chamfer;
            case "Handle_ChFiDS_Spine":
                return S<ChFi3d_FilBuilder>("ChFi3d_FilBuilder", made).Value(1);
            case "Handle_ChFiDS_FilSpine":
                return Handle_ChFiDS_FilSpine.DownCast(S<Handle_ChFiDS_Spine>("Handle_ChFiDS_Spine", made));
            case "Handle_ChFiDS_ChamfSpine":
                return Handle_ChFiDS_ChamfSpine.DownCast(Keep(S<ChFi3d_ChBuilder>("ChFi3d_ChBuilder", made).Value(1), made));
            case "Handle_ChFiDS_ElSpine": // The radius varies from 1 to 2 along the edge.
                var varying = Keep(new ChFi3d_FilBuilder(S<TopoDS_Shape>("TopoDS_Shape", made)), made);
                varying.Add(S<TopoDS_Edge>("TopoDS_Edge", made));
                varying.SetRadius(Keep(new gp_XY(0, 1), made), 1, 1);
                varying.SetRadius(Keep(new gp_XY(1, 2), made), 1, 1);
                varying.Compute();
                return Keep(varying.Value(1), made).ElSpine(1);
            case "Handle_HLRBRep_Algo":
                Handle_HLRBRep_Algo hidden = Keep(Handle_HLRBRep_Algo.Create(), made);
                hidden.Add(S<TopoDS_Shape>("TopoDS_Shape", made));
                hidden.Projector(Keep(new HLRAlgo_Projector(Keep(new gp_Ax2(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(1, 1, 1), made)), made)), made));
                hidden.Update();
                return hidden;
            case "Handle_HLRBRep_Data":
                return S<Handle_HLRBRep_Algo>("Handle_HLRBRep_Algo", made).DataStructure();
            case "HLRBRep_Curve":
                return Keep(Keep(S<Handle_HLRBRep_Data>("Handle_HLRBRep_Data", made).EDataArray(), made).Value(1), made).ChangeGeometry();
            case "HLRBRep_Surface":
                if (sceneSurface is { } hiddenSurfaceKind) // Third batch: as for the surface adaptor (wf-smoke-05).
                {
                    var kindSurface = new HLRBRep_Surface();
                    kindSurface.Surface(KindFace(hiddenSurfaceKind, made));
                    return kindSurface;
                }
                return Keep(Keep(S<Handle_HLRBRep_Data>("Handle_HLRBRep_Data", made).FDataArray(), made).Value(1), made).Geometry();
            case "Handle_TopOpeBRepDS_HDataStructure":
                return Handle_TopOpeBRepDS_HDataStructure.Create();
            case "TopOpeBRep_DSFiller":
                var old = Keep(new TopOpeBRep_DSFiller(), made);
                old.Insert(S<TopoDS_Shape>("TopoDS_Shape", made), S<TopoDS_Shape>("box2", made), S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made));
                return old;
            case "TopOpeBRepDS_DataStructure":
                S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made);
                return S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made).ChangeDS();
            case "TopOpeBRep_FacesFiller":
                return S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made).ChangeFacesFiller();
            case "Handle_TopOpeBRepBuild_HBuilder":
                Handle_TopOpeBRepBuild_HBuilder build = Handle_TopOpeBRepBuild_HBuilder.Create(Keep(new TopOpeBRepDS_BuildTool(), made));
                Keep(build, made);
                S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made);
                build.Perform(S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made), S<TopoDS_Shape>("TopoDS_Shape", made), S<TopoDS_Shape>("box2", made));
                return build;
            case "TopOpeBRepBuild_Builder":
                return S<Handle_TopOpeBRepBuild_HBuilder>("Handle_TopOpeBRepBuild_HBuilder", made).ChangeBuilder();
            case "TopOpeBRep_FacesIntersector": // Two square faces on the planes z = 0 and x = 0, crossing on the y axis.
                var faces = Keep(new TopOpeBRep_FacesIntersector(), made);
                gp_Pln z = Keep(new gp_Pln(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(0, 0, 1), made)), made);
                gp_Pln x = Keep(new gp_Pln(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(1, 0, 0), made)), made);
                faces.Perform(Keep(Keep(new BRepBuilderAPI_MakeFace(z, -10, 10, -10, 10), made).Face(), made),
                              Keep(Keep(new BRepBuilderAPI_MakeFace(x, -10, 10, -10, 10), made).Face(), made));
                return faces;
            case "TopOpeBRep_LineInter":
                return S<TopOpeBRep_FacesIntersector>("TopOpeBRep_FacesIntersector", made).ChangeLine(1);
            case "TopOpeBRep_VPointInter":
                return S<TopOpeBRep_LineInter>("TopOpeBRep_LineInter", made).ChangeVPoint(1);
            case "BOPAlgo_PaveFiller":
                var shapes = Keep(new NCollection_List_TopoDS_Shape(), made);
                Keep(shapes.Append(S<TopoDS_Shape>("TopoDS_Shape", made)), made);
                Keep(shapes.Append(S<TopoDS_Shape>("box2", made)), made);
                var pave = Keep(new BOPAlgo_PaveFiller(), made);
                pave.SetArguments(shapes);
                pave.Perform();
                return pave;
            case "BOPDS_DS":
                return S<BOPAlgo_PaveFiller>("BOPAlgo_PaveFiller", made).DS();
            case "Handle_IntTools_Context":
                return S<BOPAlgo_PaveFiller>("BOPAlgo_PaveFiller", made).Context();
            case "plane": // The plane z = 0 and a line in it from the origin, length 10.
                Handle_Geom_Plane geomPlane = Keep(Handle_Geom_Plane.Create(Keep(new gp_Ax3(), made)), made);
                Handle_GeomAdaptor_Surface planeAdaptor = Keep(Handle_GeomAdaptor_Surface.Create(Keep(geomPlane.AsGeom_Surface(), made)), made);
                return SceneUpcast(planeAdaptor, planeAdaptor.AsAdaptor3d_Surface());
            case "line":
                Handle_Geom_Line geomLine = Keep(Handle_Geom_Line.Create(Keep(new gp_Ax1(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(1, 1, 0), made)), made)), made);
                Handle_GeomAdaptor_Curve lineAdaptor = Keep(Handle_GeomAdaptor_Curve.Create(Keep(geomLine.AsGeom_Curve(), made), 0, 10), made);
                return SceneUpcast(lineAdaptor, lineAdaptor.AsAdaptor3d_Curve());
            case "Handle_ProjLib_ProjectedCurve":
                return Handle_ProjLib_ProjectedCurve.Create(S<Handle_Adaptor3d_Surface>("plane", made), S<Handle_Adaptor3d_Curve>("line", made));
            case "Handle_ProjLib_CompProjectedCurve":
                Handle_ProjLib_CompProjectedCurve projection = Handle_ProjLib_CompProjectedCurve.Create(S<Handle_Adaptor3d_Surface>("plane", made), S<Handle_Adaptor3d_Curve>("line", made), 1e-6, 1e-6);
                projection.Perform();
                return projection;
            case "exchange": // The box, a cylinder, a sphere, a cone and a torus in a compound.
                var compound = Keep(new TopoDS_Compound(), made);
                var compounder = Keep(new BRep_Builder(), made);
                compounder.MakeCompound(compound);
                compounder.Add(compound, S<TopoDS_Shape>("TopoDS_Shape", made));
                gp_Ax2 Axis(double x) => Keep(new gp_Ax2(Keep(new gp_Pnt(x, 0, 0), made), Keep(new gp_Dir(0, 0, 1), made)), made);
                compounder.Add(compound, Keep(Keep(new BRepPrimAPI_MakeCylinder(Axis(40), 5, 10), made).Shape(), made));
                compounder.Add(compound, Keep(Keep(new BRepPrimAPI_MakeSphere(Axis(60), 5), made).Shape(), made));
                compounder.Add(compound, Keep(Keep(new BRepPrimAPI_MakeCone(Axis(80), 1, 5, 10), made).Shape(), made));
                compounder.Add(compound, Keep(Keep(new BRepPrimAPI_MakeTorus(Axis(100), 5, 1), made).Shape(), made));
                // A cylinder converted to NURBS, so that the models also hold B-spline curve and surface entities.
                var nurbs = Keep(new BRepBuilderAPI_NurbsConvert(Keep(Keep(new BRepPrimAPI_MakeCylinder(Axis(120), 5, 10), made).Shape(), made), true), made);
                compounder.Add(compound, Keep(nurbs.Shape(), made));
                return compound;
            case "IGESControl_Writer": // In BRep mode (IGESSolid entities).
            case "iges faces writer": // In face mode (trimmed surfaces).
                bool brep = name == "IGESControl_Writer";
                var igesWriter = Keep(new IGESControl_Writer("MM", brep ? 1 : 0), made);
                if (!igesWriter.AddShape(S<TopoDS_Compound>("exchange", made))) throw new InvalidOperationException("Adding the shape to IGES failed.");
                igesWriter.ComputeModel();
                if (!igesWriter.Write(brep ? "workflow-brep.igs" : "workflow-faces.igs")) throw new InvalidOperationException("Writing IGES failed.");
                return igesWriter;
            case "IGESControl_Reader": // The written files read back.
            case "iges faces reader":
                bool brepFile = name == "IGESControl_Reader";
                S<IGESControl_Writer>(brepFile ? "IGESControl_Writer" : "iges faces writer", made);
                var igesReader = Keep(new IGESControl_Reader(), made);
                if (igesReader.ReadFile(brepFile ? "workflow-brep.igs" : "workflow-faces.igs") != IFSelect_ReturnStatus.IFSelect_RetDone || igesReader.TransferRoots() == 0)
                    throw new InvalidOperationException("Reading IGES failed.");
                return igesReader;
            case "Handle_IGESData_IGESModel":
                return S<IGESControl_Reader>("IGESControl_Reader", made).IGESModel();
            case "iges faces model":
                return S<IGESControl_Reader>("iges faces reader", made).IGESModel();
            case "STEPControl_Writer": // The compound transferred and written to a STEP file.
                var stepWriter = Keep(new STEPControl_Writer(), made);
                if (stepWriter.Transfer(S<TopoDS_Compound>("exchange", made), STEPControl_StepModelType.STEPControl_AsIs) != IFSelect_ReturnStatus.IFSelect_RetDone
                    || stepWriter.Write("workflow.stp") != IFSelect_ReturnStatus.IFSelect_RetDone)
                    throw new InvalidOperationException("Writing workflow.stp failed.");
                return stepWriter;
            case "Handle_XSControl_TransferWriter":
                return Keep(S<STEPControl_Writer>("STEPControl_Writer", made).WS(), made).TransferWriter();
            case "Handle_Transfer_FinderProcess": // Its model is the STEP model of the writer.
                return S<Handle_XSControl_TransferWriter>("Handle_XSControl_TransferWriter", made).FinderProcess();
            case "Handle_Transfer_ProcessForFinder":
                Handle_Transfer_FinderProcess finders = S<Handle_Transfer_FinderProcess>("Handle_Transfer_FinderProcess", made);
                return SceneUpcast(finders, finders.AsTransfer_ProcessForFinder());
            case "Handle_TransferBRep_ShapeMapper":
                return Handle_TransferBRep_ShapeMapper.Create(S<TopoDS_Shape>("TopoDS_Shape", made));
            case "Handle_Transfer_Finder":
                Handle_TransferBRep_ShapeMapper mapper = S<Handle_TransferBRep_ShapeMapper>("Handle_TransferBRep_ShapeMapper", made);
                return SceneUpcast(mapper, mapper.AsTransfer_Finder());
            case "Handle_STEPCAFControl_ActorWrite":
                return Handle_STEPCAFControl_ActorWrite.Create();
            case "XSControl_Reader":
            case "STEPControl_Reader": // The written file read back.
                S<STEPControl_Writer>("STEPControl_Writer", made);
                var stepReader = Keep(new STEPControl_Reader(), made);
                if (stepReader.ReadFile("workflow.stp") != IFSelect_ReturnStatus.IFSelect_RetDone || stepReader.TransferRoots() == 0)
                    throw new InvalidOperationException("Reading workflow.stp failed.");
                scene!["XSControl_Reader"] = scene["STEPControl_Reader"] = stepReader;
                return stepReader;
            case "Handle_XSControl_WorkSession":
                return S<XSControl_Reader>("XSControl_Reader", made).WS();
            case "Handle_StepData_StepModel":
                return S<STEPControl_Reader>("STEPControl_Reader", made).StepModel();
            case "Handle_Interface_InterfaceModel":
                return S<Handle_XSControl_WorkSession>("Handle_XSControl_WorkSession", made).Model();
            case "Handle_XSControl_TransferReader":
                return S<Handle_XSControl_WorkSession>("Handle_XSControl_WorkSession", made).TransferReader();
            case "Handle_Transfer_TransientProcess":
                return S<Handle_XSControl_TransferReader>("Handle_XSControl_TransferReader", made).TransientProcess();
            case "Handle_XSControl_Controller":
                return S<Handle_XSControl_WorkSession>("Handle_XSControl_WorkSession", made).NormAdaptor();
            case "Handle_STEPControl_ActorWrite":
                return Handle_STEPControl_ActorWrite.DownCast(Keep(S<Handle_XSControl_Controller>("Handle_XSControl_Controller", made).ActorWrite(), made));
            case "StepAP209_Construct":
                return new StepAP209_Construct(S<Handle_XSControl_WorkSession>("Handle_XSControl_WorkSession", made));
            case "Handle_TDataXtd_Triangulation": // One triangle on a label of a new data framework.
                Handle_Poly_Triangulation triangulation = Keep(Handle_Poly_Triangulation.Create(3, 1, false), made);
                for (int i = 1; i <= 3; i++) triangulation.SetNode(i, Keep(new gp_Pnt(i == 2 ? 1 : 0, i == 3 ? 1 : 0, 0), made));
                triangulation.SetTriangle(1, Keep(new Poly_Triangle(1, 2, 3), made));
                return Handle_TDataXtd_Triangulation.Set((TDF_Label)Keep((IDisposable)Fixture("TDF_Label", made), made), triangulation);
            case "AppDef_MultiLine": // Ten points on the parabola z = x * x / 10 in the plane y = 0.
                var points = Keep(new NCollection_Array1_gp_Pnt(1, 10), made);
                for (int i = 1; i <= 10; i++) points.SetValue(i, Keep(new gp_Pnt(i, 0, i * i / 10.0), made));
                return new AppDef_MultiLine(points);
            case "AppDef_Compute":
                return new AppDef_Compute(S<AppDef_MultiLine>("AppDef_MultiLine", made));
            case "AppDef_BSplineCompute":
                return new AppDef_BSplineCompute(S<AppDef_MultiLine>("AppDef_MultiLine", made));
            case "AppDef_Variational":
                var variational = Keep(new AppDef_Variational(S<AppDef_MultiLine>("AppDef_MultiLine", made), 1, 10, ApproxConstraints(made)), made);
                variational.Approximate();
                return variational;
            // Third batch.
            case "Handle_BRepAdaptor_Surface":
                return Handle_BRepAdaptor_Surface.Create(sceneSurface is { } surfaceKind ? KindFace(surfaceKind, made) : S<TopoDS_Face>("TopoDS_Face", made));
            case "Handle_IntSurf_LineOn2S": // The ten points of AppDef_MultiLine, at (x, z) on the first surface and (x, 0) on the second.
                Handle_IntSurf_LineOn2S pointsOn2S = Keep(Handle_IntSurf_LineOn2S.Create(), made);
                for (int i = 1; i <= 10; i++)
                {
                    var pointOn2S = Keep(new IntSurf_PntOn2S(), made);
                    pointOn2S.SetValue(Keep(new gp_Pnt(i, 0, i * i / 10.0), made), i, i * i / 10.0, i, 0);
                    pointsOn2S.Add(pointOn2S);
                }
                return pointsOn2S;
            case "Handle_IntPatch_WLine":
                return Handle_IntPatch_WLine.Create(S<Handle_IntSurf_LineOn2S>("Handle_IntSurf_LineOn2S", made), false);
            case "Handle_BRepApprox_ApproxLine":
                return Handle_BRepApprox_ApproxLine.Create(S<Handle_IntSurf_LineOn2S>("Handle_IntSurf_LineOn2S", made));
            case "GeomInt_TheMultiLineOfWLApprox": // One 3D curve, no 2D curve, no offset, points 1 to 10; without surfaces.
                return new GeomInt_TheMultiLineOfWLApprox(S<Handle_IntPatch_WLine>("Handle_IntPatch_WLine", made), 1, 0, false, false, 0, 0, 0, 0, 0, 0, 0, false, 1, 10);
            case "BRepApprox_TheMultiLineOfApprox":
                return new BRepApprox_TheMultiLineOfApprox(S<Handle_BRepApprox_ApproxLine>("Handle_BRepApprox_ApproxLine", made), 1, 0, false, false, 0, 0, 0, 0, 0, 0, 0, false, 1, 10);
            case "GeomInt_WLApprox": // The 3D curve of points 1 to 10, without surfaces (ApproxInt_Approx.gxx:184-218).
                var walkingApprox = Keep(new GeomInt_WLApprox(), made);
                walkingApprox.Perform(S<Handle_IntPatch_WLine>("Handle_IntPatch_WLine", made), true, false, false, 1, 10);
                return walkingApprox;
            case "BRepApprox_Approx":
                var lineApprox = Keep(new BRepApprox_Approx(), made);
                lineApprox.Perform(S<Handle_BRepApprox_ApproxLine>("Handle_BRepApprox_ApproxLine", made), true, false, false, 1, 10);
                return lineApprox;
            case "Handle_IVtkOCC_Shape":
                return Handle_IVtkOCC_Shape.Create(S<TopoDS_Shape>("TopoDS_Shape", made));
            case "Handle_IVtkOCC_ShapePickerAlgo":
                return Handle_IVtkOCC_ShapePickerAlgo.Create();
            case "Handle_IVtkOCC_SelectableObject": // Made by the picker for the shape's selection mode (IVtkOCC_ShapePickerAlgo.cxx:79-145).
                Handle_IVtkOCC_Shape ivtkShape = S<Handle_IVtkOCC_Shape>("Handle_IVtkOCC_Shape", made);
                S<Handle_IVtkOCC_ShapePickerAlgo>("Handle_IVtkOCC_ShapePickerAlgo", made)
                    .SetSelectionMode(Keep(ivtkShape.AsIVtk_IShape(), made), IVtk_SelectionMode.SM_Shape, true);
                return Handle_IVtkOCC_SelectableObject.DownCast(Keep(ivtkShape.GetSelectableObject(), made));
            case "Handle_BRepFill_DraftLaw": // As BRepFill_Draft makes it (BRepFill_Draft.cxx, Perform).
                return Handle_BRepFill_DraftLaw.Create(S<TopoDS_Wire>("TopoDS_Wire", made),
                                                       Keep(Handle_GeomFill_LocationDraft.Create(Keep(new gp_Dir(0, 0, 1), made), 0.1), made));
            case "Handle_Expr_UnaryFunction":
                return Handle_Expr_UnaryFunction.Create(ExprFunction(1, made), ExprNumber(2, made));
            case "Handle_Expr_BinaryFunction":
                return Handle_Expr_BinaryFunction.Create(ExprFunction(2, made), ExprNumber(2, made), ExprNumber(3, made));
            case "Handle_GeomFill_LocationLaw": // As BRepFill_PipeShell makes it, along a quarter circle.
            {
                Handle_Geom_Curve path = Keep(Keep(Handle_Geom_Circle.Create(Keep(new gp_Ax2(), made), 20), made).AsGeom_Curve(), made);
                Handle_GeomFill_CurveAndTrihedron law =
                    Keep(Handle_GeomFill_CurveAndTrihedron.Create(Keep(Keep(Handle_GeomFill_CorrectedFrenet.Create(), made).AsGeomFill_TrihedronLaw(), made)), made);
                if (!law.SetCurve(Keep(Keep(Handle_GeomAdaptor_Curve.Create(path, 0, Math.PI / 2), made).AsAdaptor3d_Curve(), made)))
                    throw new InvalidOperationException("The location law did not take the quarter circle.");
                return SceneUpcast(law, law.AsGeomFill_LocationLaw());
            }
            case "GeomFill_SectionPlacement": // A circle of radius 2 across the start of the path.
            {
                Handle_Geom_Circle section = Keep(Handle_Geom_Circle.Create(Keep(new gp_Ax2(Keep(new gp_Pnt(20, 0, 0), made), Keep(new gp_Dir(0, 1, 0), made)), made), 2), made);
                return new GeomFill_SectionPlacement(S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made), Keep(section.AsGeom_Geometry(), made));
            }
            case "GeomFill_Sweep":
                return new GeomFill_Sweep(S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made), true);
            case "Handle_GeomFill_CircularBlendFunc": // Centres on the Z axis, ends on the lines at x = 5 and y = 5.
            {
                Handle_Adaptor3d_Curve Line(double x, double y) =>
                    Keep(Keep(Handle_GeomAdaptor_Curve.Create(Keep(Keep(Handle_Geom_Line.Create(Keep(new gp_Pnt(x, y, 0), made), Keep(new gp_Dir(0, 0, 1), made)), made).AsGeom_Curve(), made), 0, 10),
                              made).AsAdaptor3d_Curve(), made);
                return Handle_GeomFill_CircularBlendFunc.Create(Line(0, 0), Line(5, 0), Line(0, 5), 5);
            }
            case "PLib_JacobiPolynomial": // Work degree 10 with C1 constraints: degree 10 - 2 * (1 + 1) = 6.
                return new PLib_JacobiPolynomial(10, GeomAbs_Shape.GeomAbs_C1);
            case "PLib_HermitJacobi":
                return new PLib_HermitJacobi(10, GeomAbs_Shape.GeomAbs_C1);
            case "Handle_FEmTool_Curve": // One dimension, two elements.
                return Handle_FEmTool_Curve.Create(1, 2, S<PLib_HermitJacobi>("PLib_HermitJacobi", made), 1e-3);
            case "Convert_GridPolynomialToPoles": // One bilinear patch on [0, 1] x [0, 1]: 2 x 2 coefficients of 3 coordinates.
            {
                var numCoeff = Keep(new NCollection_Array1_int(1, 2), made);
                numCoeff.SetValue(1, 2);
                numCoeff.SetValue(2, 2);
                var coefficients = Keep(new NCollection_Array1_double(1, 12), made);
                double[] bilinear = [0, 0, 0, 0, 10, 0, 10, 0, 0, 0, 0, 1];
                for (int i = 0; i < bilinear.Length; i++) coefficients.SetValue(i + 1, bilinear[i]);
                NCollection_Array1_double Unit()
                {
                    var interval = Keep(new NCollection_Array1_double(1, 2), made);
                    interval.SetValue(1, 0);
                    interval.SetValue(2, 1);
                    return interval;
                }
                return new Convert_GridPolynomialToPoles(1, 1, numCoeff, coefficients, Unit(), Unit());
            }
            case "Convert_ConicToBSplineCurve": // Only protected constructors: a derived converter is the receiver.
                return new Convert_CircleToBSplineCurve(Keep(new gp_Circ2d(Keep(new gp_Ax2d(), made), 5), made));
            case "Convert_ElementarySurfaceToBSplineSurface":
                return new Convert_SphereToBSplineSurface(Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made));
        }
        if (LineApproximation(name, made) is { } approximation) return approximation;
        entityTypes ??=ModuleTypes().Where(IsModelEntity).ToDictionary(t => t.Name, StringComparer.Ordinal);
        if (entityTypes.TryGetValue(name, out Type? entity)) return Entity(entity, made);
        const AppParCurves_Constraint none = AppParCurves_Constraint.AppParCurves_NoConstraint;
        if (name.StartsWith("AppDef_", StringComparison.Ordinal)) // Four poles over all the points: degree 3.
        {
            AppDef_MultiLine line = S<AppDef_MultiLine>("AppDef_MultiLine", made);
            switch (name)
            {
                case "AppDef_TheLeastSquares": return new AppDef_TheLeastSquares(line, 1, 10, none, none, ApproxParameters(made), 4);
                case "AppDef_ParLeastSquareOfTheGradient": return new AppDef_ParLeastSquareOfTheGradient(line, 1, 10, none, none, ApproxParameters(made), 4);
                case "AppDef_ParLeastSquareOfMyGradientOfCompute": return new AppDef_ParLeastSquareOfMyGradientOfCompute(line, 1, 10, none, none, ApproxParameters(made), 4);
                case "AppDef_ParLeastSquareOfMyGradientbisOfBSplineCompute":
                    return new AppDef_ParLeastSquareOfMyGradientbisOfBSplineCompute(line, 1, 10, none, none, ApproxParameters(made), 4);
                case "AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute":
                    return new AppDef_BSpParLeastSquareOfMyBSplGradientOfBSplineCompute(line, ApproxKnots(made), ApproxMults(made), 1, 10, none, none, ApproxParameters(made), 4);
                case "AppDef_TheFunction": return new AppDef_TheFunction(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3);
                case "AppDef_ParFunctionOfTheGradient": return new AppDef_ParFunctionOfTheGradient(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3);
                case "AppDef_ParFunctionOfMyGradientOfCompute": return new AppDef_ParFunctionOfMyGradientOfCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3);
                case "AppDef_ParFunctionOfMyGradientbisOfBSplineCompute":
                    return new AppDef_ParFunctionOfMyGradientbisOfBSplineCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3);
                case "AppDef_BSpParFunctionOfMyBSplGradientOfBSplineCompute":
                    return new AppDef_BSpParFunctionOfMyBSplGradientOfBSplineCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 4);
                case "AppDef_TheGradient": return new AppDef_TheGradient(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3, 1e-3, 1e-6);
                case "AppDef_MyGradientOfCompute": return new AppDef_MyGradientOfCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3, 1e-3, 1e-6);
                case "AppDef_MyGradientbisOfBSplineCompute": return new AppDef_MyGradientbisOfBSplineCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), 3, 1e-3, 1e-6);
                case "AppDef_MyBSplGradientOfBSplineCompute":
                    return new AppDef_MyBSplGradientOfBSplineCompute(line, 1, 10, ApproxConstraints(made), ApproxParameters(made), ApproxKnots(made), ApproxMults(made), 3, 1e-3, 1e-6);
            }
        }
        throw new InvalidOperationException($"No workflow makes {name}.");
    }
}
