using System.Diagnostics;
using System.Reflection;
using System.Text.Json;
using OCCT;

// FULL-04 sweep. A child process runs every target so that a crash, an exit or a hang names its target
// and the sweep resumes after it; a managed exception is the native API's behaviour and is recorded.
//   1. value / handle: every proxy creatable without arguments is created and disposed twice (Dispose
//      must be idempotent), then created again and released by the finalizer. A fault fails the case.
//   2. ctor / create: every constructor or static Handle Create whose arguments can be synthesized
//      (1, 1.0, true, "occt", an enum's first value, a valid fixture: the shapes of a box, a label of a
//      new data framework, an integer attribute on it, a circle, a 2D circle, a sphere, the type
//      descriptor of Standard_Transient, a display connection, an axis placement, a line, Bezier and
//      B-spline curves (3D and 2D) and surfaces, a trimmed circle (3D and 2D) and a trimmed sphere (since
//      schema 12), the shared allocator (since schema 12), a constructed handle or a valid default value
//      (below); otherwise a default proxy or a constructed argument, below) is called and disposed. A fault with
//      valid arguments only fails the case unless it is reviewed below; with a default proxy argument (an
//      empty shape, label or adaptor that OCCT requires initialized and does not check in release
//      builds) it is recorded as an OCCT precondition.
//   3. method: on an object made by the first constructor or Create of step 2 that takes valid arguments
//      only and passed in step 2 (see the phases below), every public parameterless method the type declares
//      is called (one new object each). A fault fails the case unless it is reviewed below.
//   4. call: on the same objects, every public method the type declares whose arguments can all be
//      synthesized as in step 2 is called (one new object each). With valid arguments only, a fault
//      fails the case unless it is reviewed below; with a default proxy argument it is recorded as an
//      OCCT precondition. Children read no console input and run in their own working directory, so a
//      file named by the "occt" argument stays inside the sweep directory.
//   5. static: every public static method of an OCCT class (static function classes included) whose
//      arguments can all be synthesized as in step 2 is called, apart from the Create forms of steps 1
//      and 2 and the wrapper's own allocation, reference-count and runtime members (see StaticTypes).
//      Faults are classified as in step 4.
//   6. default: types without a step-3 object but creatable without arguments: every public method the
//      type declares whose arguments can all be synthesized is called on a default object (one new object
//      each). A fault is recorded as an OCCT precondition of the default state (an empty container's
//      First(), a curve adaptor without a curve), like a default proxy argument; it is not reviewed one by
//      one, but a process end must still recur alone.
//   7. source: types still without an object of step 3 or 6 that a fixture or a constructed handle provides:
//      every public method the type declares whose arguments can all be synthesized is called on it (one new
//      object each). Classified as step 4; an object upcast from a default object is a default receiver as in
//      step 6. Since schema 12 constructed arguments (below) of types still without an object after step 8 follow
//      step 8, as default receivers.
//   8. made: types still without an object that have a form with synthesizable arguments which passed in step 2: every
//      public method the type declares whose arguments can all be synthesized is called on an object made by the first
//      such form (one new object each). A fault is an OCCT precondition of that object: occt_precondition_array_receiver
//      if the form takes a sized array (below), else occt_precondition_argument_receiver (made from default proxies).
//      Until schema 10 only a first form taking a sized array was used, whether it had passed or not.
//   9. own: the wrapper's own allocation and reference-count members, which step 5 leaves out (see StaticTypes), in pairs.
//      Each *Allocation class allocates and releases raw storage (operator new and delete, 64 bytes), places 16 bytes at
//      offset 8 of such storage and releases both (placement new and delete), allocates and releases an array (new[] and
//      delete[], 32 bytes) and, where it has that form, 48 bytes from a lease of a new NCollection_IncAllocator (operator
//      new and delete with an allocator). Each *ReferenceOperations class increments, decrements and then deletes an object
//      moved into a manual lifetime (BeginManualLifetime, which requires the exact dynamic type of its Handle): an object of
//      the class's own type, else of a derived type (by As<Base>()), made by a Create without arguments or the first Create
//      with valid arguments, else by the first Create with synthesizable arguments (then not valid, a default receiver).
//      These members touch only the reference count and delete the object as its last Handle would, so a default object is
//      a valid receiver here. Each *MemoryOperations class allocates 48 bytes (plain and optimal) from a lease of its
//      allocator and frees them: the allocator made without arguments, by the static accessor of the shared one
//      (CommonBaseAllocator, GlobalHeapAllocator) or, for NCollection_AlignedAllocator, with alignment 16 (posix_memalign
//      requires a power of two that is a multiple of the pointer size). A fault fails the case unless reviewed.
// Sized arrays: NCollection_Array1/Array2, their handles NCollection_HArray1/HArray2, math_VectorBase and math_Matrix
// have no form without arguments; an argument of such a type is made with bounds 1..3 (1..3 x 1..3) and every element
// set: numbers 1, 2, 3 (positive and increasing, as knots and weights must be; 2 on the diagonal and 1 elsewhere on
// two indices, a non-singular matrix), value types such as gp_Pnt by their constructor of doubles with i, i^2, i^3
// (i, j, i*j on two indices), other elements as a step-2 argument. Their sizes do not follow the other arguments, so
// they are not valid arguments: a fault with them is an OCCT precondition (occt_precondition_array_argument).
// Constructed handles: a Handle type that is neither a fixture nor creatable without arguments is made by its
// first Create whose arguments are all valid, or upcast (As<Base>()) from a derived handle made so, from a fixture
// or, failing those, from a default object (not valid then). Made from valid arguments, it is a valid argument like
// a fixture, so the types it unblocks (a viewer from the graphic driver of a display connection, an interactive
// context from the viewer, a presentation of a plane) get step-3 objects. Collection handles (NCollection_*) are left out.
// Valid default values (since schema 10): a default object of gp_Pnt, gp_Pnt2d, gp_XYZ, gp_XY, gp_Vec, gp_Vec2d, gp_Dir, gp_Dir2d,
// gp_Ax1, gp_Ax2, gp_Ax3, gp_Ax2d, gp_Ax22d, gp_Trsf, gp_Trsf2d, gp_GTrsf, gp_GTrsf2d, gp_Pln, gp_Lin, gp_Lin2d, gp_Quaternion or
// TopLoc_Location is a defined value (the origin, a zero vector, the X or Z axis, the reference coordinate system or plane, the
// identity; gp_Pnt.hxx and the others), unlike an empty shape, label or adaptor, so it is a valid argument. Unlike these, a default
// gp_Circ, gp_Elips, gp_Cylinder and the like is indefinite (infinite radius) and gp_Mat is singular. A form, receiver or constructed
// handle valid without these values is still chosen first (ValidBefore), so the targets of earlier runs keep their keys. An
// object made from them may still need a later call (a law's curve, a manipulator's object): such forms (NotArguments) give
// step-3 objects, but not constructed handles or valid arguments.
// Phases (since schema 11): the sweep first runs steps 1 and 2 alone, then writes the step-2 forms that did not pass (an
// exception, a process end, a hang) to failed-forms.txt in the sweep directory, and only then lists steps 3 to 9, so that the
// receivers of steps 3, 4 and 8 are made by forms known to construct (step 7's constructed handles are not filtered, see
// there). Steps 1 and 2 do not depend on that file, so their indices are the same in both phases. In cp97-03 the first valid form of 53 types threw (gp_Parab from a directrix and a focus that both default to
// the origin), which left 892 of their targets with only a receiver exception, and 37 of the 78 forms of step 8 failed.
// Constructed arguments (since schema 12): a value class without a form without arguments (Interface_Graph, IGESData_IGESDumper,
// Interface_CopyTool) or a Handle type still without a constructed handle (TDocStd_Document from a default string) is made, as an
// argument, by its first form whose arguments can all be synthesized, or upcast from a handle made so; collections (NCollection_*)
// are left out, and so are forms taking the type itself (a copy adds nothing). In the second phase a child makes such an argument
// by the first of these forms that passed step 2, if any. Such an argument is not valid: a fault with it is an OCCT precondition
// (occt_precondition_default_argument). They are not step-3 objects; step 7 uses them only for types still without an object after
// step 8, whose forms also leave out the type itself, and only if they are made from a form that passed step 2 (an upcast from such
// an object, mostly): in the batch 19 smoke the others (AppDef_Variational and the least-squares classes of AppDef, BRepApprox and
// GeomInt, whose every form had ended the process in step 2) ended the process on every method. With the forms of cp97-03, 3125
// methods of types with an object took such a type (Interface_Graph 308, IGESData_IGESDumper 300, TDocStd_Document 297,
// Interface_CopyTool 279, CDM_Document 210, Interface_ShareTool 195), besides 1433 taking IntPtr or a raw array, which stay
// unsynthesized; with them, 1837 such methods remain and 1257 types have no object instead of 1373. The trimmed fixtures replace constructed handles whose synthesized parameters were equal (U1 == U2, 201 targets),
// the shared allocator (NCollection_BaseAllocator::CommonBaseAllocator) the abstract allocator argument of 7 types without an object.
// A form whose only arguments are allocators makes an object in its default state (an empty data structure on that allocator), so
// it is neither a step-3 receiver nor a constructed handle: in the batch 19 smoke, the empty BOPDS_DS, BOPAlgo_CellsBuilder and
// Poly_CoherentTriangulation made so ended the process on their index accessors as their step-6 default objects do.
// Raw arguments (since schema 13, step 10, last): a form or method left out of the steps above only because it takes an address
// (IntPtr) or a managed array is called with the address of a zeroed 64 KiB block that is never freed, or with 16 ones. What the
// member expects there is unknown, so such an argument is never valid (a fault is occt_precondition_raw_argument), and each target
// runs alone: a member that frees or overruns the block harms no other target. Receivers are made as in the earlier steps.
// A Utf8Symbol argument (a text OCCT keeps, D182) is an interned one and valid; its default is the null symbol, which most refuse.
// Each child first calls Graphic3d_TextureRoot::TexturesFolder, which throws only on its first call in a process (see step 7), so
// that its result no longer depends on which target comes first.
// Before its first target of the Draw module, a child initializes Draw's global interpreter and XSDRAW's session, as DRAWEXE does
// (since schema 13); a Draw_Interpretor argument is that interpreter, newly initialized, and a default one is initialized too.
// Without it 160 command registrations threw (Draw_Interpretor.cxx: no Tcl interpreter) and XSDRAW read its null pilot.
// Parts (since schema 13): each phase is cut into ranges of 400 targets, run by several parents at a time (a third of the
// processors, 3 GiB of memory each, at most 8). A range has its own children, log and new working directory, so what a target can
// meet from earlier ones does not depend on timing; the logs are joined in order into sweep.jsonl and alone.jsonl.
//  11. returned (since schema 14): types still without an object after steps 1 to 10, or with only a constructed argument that did
//      not pass step 2. Many OCCT objects come only from another member (XCAFApp_Application::GetApplication, BRepGraph::Editor,
//      V3d_View::View). A child records, for every target that passed, the proxy type of its result if it is not null and, for a
//      handle, its dynamic type; the parent then picks for each open type the first strict target, else the first target, that
//      returned one (or a handle whose dynamic type has a DownCast from the returned type), writes them to returned-objects.txt
//      and lists a new round: every public method of those types ("returned"), and the forms, static members and methods of
//      types with an object that only lacked such an argument. A round's own results open the next, until none is new (at most 8
//      rounds). A class that no target returned, mostly an abstract base (math_Function, Blend_Function, BRepBuilderAPI_MakeShape),
//      uses the object of a derived proxy class, and the types of Special objects built from arrays of matching sizes, which the
//      synthesized arrays of three never match. The object is made again by running its target, with the arguments known when that target ran. It can be in any
//      state, so these targets are never valid (occt_precondition_returned_receiver, or the argument classes above).
// Since schema 15 (D186) the static Create methods of a value class are construction forms of steps 2 to 11, like its constructors:
// a constructor or copy that keeps the address of an argument has that form, and so has no public constructor.
//  12. retry (since schema 15) and 13. workflow (since schema 16; more batches in 17, 19 and 20): members that no target ran to its end run again with other inputs,
//      then on objects that an OCCT workflow made; see SweepRetries.cs, SweepWorkflows.cs, SweepBases.cs and SweepRemainders.cs. Both run once per package set, in
//      the framework-dependent deployment.
// Prepared defaults (since schema 14): the default objects of the adaptor base classes throw on every question about their geometry
// (Adaptor3d_Curve.cxx, Adaptor3d_Surface.cxx, Adaptor2d_Curve2d.cxx; about 900 exceptions in the schema-13 trial), and an OCAF
// attribute on no label throws "A null Label has no attribute" (about 500). A default argument or receiver of those types is instead
// an adaptor on the fixture circle, sphere or 2D circle, or the attribute added to a label of a new data framework. They are still
// counted as defaults (never valid). A default BRepGraph is populated with the fixture box, so that its first ids exist;
// the other adaptors, their topology tools and a plate's curve constraint are made on the same circle, sphere, face and edge, a default
// Prs3d_Drawer gets its own aspects (SetupOwnDefaults; without them each aspect accessor returns null, Prs3d_Drawer.cxx) and an
// Image_PixMap 2 x 2 zeroed pixels. An output limit (maximumBytes) is 1 MiB instead of 1, with which 1774 dumps were refused.
// A target that ends the process is run again alone in a new child (up to 20 times, for undefined behaviour
// that does not end the process every time: IGESGeom_ToolBSplineCurve.ReadOwnParams on an empty reader computes a length from an
// uninitialized integer, IGESGeom_ToolBSplineCurve.cxx:59-129; alone it ended 137 of 300 processes, and passed all 3 tries of cp97-06). A fault that never recurs alone was caused by an earlier target
// of the same child (memory it corrupted silently) or depends on it, and always fails the case; reviewed members
// known to go past the end of their storage with the synthesized arguments run alone from the start. Children end
// without native exit-time destructors (see QuickExit). A child silent for 90 s or above 4 GiB is stopped (hung,
// memory_limit) and its target not run again; time the host was suspended does not count as silence.
internal static partial class SweepCases
{
    private const string Mode = "--construct-dispose-sweep";
    private static readonly TimeSpan Silence = TimeSpan.FromSeconds(90);
    // A poll of the child, due every second, that comes this late means the host was suspended (see RunChild).
    private static readonly TimeSpan Suspended = TimeSpan.FromSeconds(30);
    private const long MemoryLimit = 4L << 30; // A child above 4 GiB is stopped (state "memory_limit", see RunChild).

    // Reviewed faults of steps 2 to 4 with valid arguments: "kind|type|member" -> cause. A wrapper defect is fixed instead.
    private static readonly Dictionary<string, string> Reviewed = new(StringComparer.Ordinal)
    {
        ["ctor|OCCT.IntPatch_PrmPrmIntersection_T3Bits|.ctor(Int32)"] =
            "OCCT precondition: size^3 must be at least 32; with size 1 the constructor allocates int[0] and its do-while writes p[-1]",
        // cp95-14 (native stacks from a diagnostic copy, diag15-01): Prs3d_DatumAspect::AxisLength <- AIS_Plane::ComputeFields <- AIS_Plane::AIS_Plane.
        ["create|OCCT.Handle_AIS_Plane|Create(Handle_Geom_Axis2Placement,AIS_TypeOfPlane)"] = AisPlaneAxis,
        ["create|OCCT.Handle_AIS_Plane|Create(Handle_Geom_Axis2Placement,AIS_TypeOfPlane,Boolean)"] = AisPlaneAxis,
    };

    private const string AisPlaneAxis =
        "OCCT defect: the axis-placement constructor calls ComputeFields, which reads the datum aspect of the object's own new drawer; it is null "
        + "until the drawer is linked to an interactive context's default drawer (AIS_Plane.cxx:105-117, 529-547; Prs3d_Drawer.cxx:504-511)";

    // Objects that a form makes without a fault but not in a valid state with the synthesized arguments; they are
    // neither step-3 objects nor constructed handles (their methods fault on that state, not on their own input).
    private static readonly Dictionary<string, string> InvalidObjects = new(StringComparer.Ordinal)
    {
        ["create|OCCT.Handle_AIS_Axis|Create(Handle_Geom_Axis2Placement,AIS_TypeOfAxis)"] =
            "AIS_TOAX_Unknown, the synthesized first value, is not one of the X, Y or Z types the axis-placement constructor expects: ComputeFields "
            + "leaves the line aspect null and Compute passes it on (AIS_Axis.cxx:64-87, 168-187, 248-300; cp95-14: OpenGl_Aspects::SetAspect "
            + "<- DsgPrs_XYZAxisPresentation::Add <- AIS_Axis::Compute under Display, Presentation and Connect)",
    };

    private static bool Usable(string key) => !Reviewed.ContainsKey(key) && !InvalidObjects.ContainsKey(key);

    // Forms made with valid arguments (since schema 10, valid default values) whose objects still need a later call before
    // another algorithm can use them: they are step-3 objects, whose members' faults are reviewed below, but not constructed
    // handles or valid arguments. In cp97-02 the draft location law became the location law of GeomFill_Sweep,
    // GeomFill_LocFunction and GeomFill_SweepFunction, whose members (and those of Approx_SweepApproximation and
    // BRepBlend_AppSurface on that sweep function) then read its null curve.
    private static readonly Dictionary<string, string> NotArguments = new(StringComparer.Ordinal)
    {
        ["create|OCCT.Handle_GeomFill_LocationDraft|Create(gp_Dir,Double)"] = NoLawCurve,
        ["create|OCCT.Handle_GeomFill_ConstantBiNormal|Create(gp_Dir)"] = NoLawCurve,
        ["create|OCCT.Handle_ProjLib_ProjectOnPlane|Create(gp_Ax3)"] =
            "a projection on a plane without the curve to project: Load sets it (ProjLib_ProjectOnPlane.cxx:428-438)",
        ["create|OCCT.Handle_AIS_Manipulator|Create(gp_Ax2)"] =
            "a manipulator attached to no object and never displayed (AIS_Manipulator.cxx:461-483)",
    };

    private const string NoLawCurve =
        "a location or trihedron law before SetCurve: its curve, and that of the trihedron law it forwards to, is null "
        + "(GeomFill_LocationDraft.cxx:47-60, 104-110, 678-791; GeomFill_DraftTrihedron.cxx:248-337; GeomFill_ConstantBiNormal.cxx:56-60, 72-284; "
        + "GeomFill_Frenet.cxx:874-877)";


    internal static IEnumerable<(string, Action)> All(string work)
    {
        yield return ("full04-construct-dispose-sweep", () => Sweep(Path.Combine(work, "construct-dispose-sweep")));
    }

    internal static bool IsChild(string[] args) => args.Length is >= 3 and <= 5 && args[0] == Mode;

    // Reviewed members that go past the end of their storage with the synthesized arguments: a write that does not
    // end the process makes a later target of the same child fail instead, and a read ends the process or not
    // depending on what earlier targets left in the memory it reads (lc31-01). Each runs in its own child, as do
    // reviewed static members that hang only after an earlier target of the same child (cp95-02), and the static
    // members of PLib, BSplCLib and BSplSLib with a double reference, which may be the first element of a flat array
    // that OCCT reads and writes past the single synthesized double (lc31-07). BRepCheck_Edge and BRepCheck_Face::Init
    // with a solid read it as an edge or face (undefined behaviour, reviewed below): after earlier targets the
    // process ended, and 3 tries alone passed (cp95-09), so they run alone from the start. OpenGl_FrameBuffer's
    // ColorTexture(1) on a default object copies a handle from index 1 of its one-element NCollection_DynamicArray
    // (Value is noexcept and unchecked, OpenGl_FrameBuffer.hxx:241-244, 385, 403; OpenGl_FrameBuffer.cxx:86-89):
    // the copy and its release change memory past the array, and glibc aborted at the next target (lc31-10). The same
    // member of D3DHost_FrameBuffer (derived; Windows desktop only) ended a later target of the child (cp95-17).
    // BOPTools_AlgoTools::IsHole (an unchecked cast, reviewed below) and TNaming_TranslateTool::UpdateVertex on default
    // shapes ended the process after earlier targets and passed alone (cp95-14). ViewerTest::InitViewName binds the
    // synthesized view in ViewerTest's global view map; the view keeps its viewer only as a raw pointer
    // (V3d_View.hxx:1210), which is released with the target's objects, and a later RemoveView by name in the same
    // child used it (ViewerTest_ViewerCommands.cxx:490-494, 1583-1640; c75-08). Run alone, the binding ends with its child.
    // Geom2dAPI_PointsToBSpline from Y values with the default minimum degree 3 (constructor and Init): 3 values are
    // too few for degree 3, so the approximation interpolates and takes its knots from the parameters, which start at
    // X0 / (X0 + length) = 1/3 for X0 = 1 instead of 0 (Geom2dAPI_PointsToBSpline.cxx:193-196; Approx_BSplComputeLine.gxx:
    // 952-956, 1333). Inserting those knots into the [0, 1] line overflows Knots(1, nk) (Geom2dAPI_PointsToBSpline.cxx:
    // 233, 267): BSplCLib::InsertKnots writes through an unchecked view longer than NewKnots (BSplCLib.cxx:2146) before
    // a checked access throws. Alone, 9 of 30 runs ended with a corrupted heap (0xC0000374) and 21 threw; after it, a
    // later target of the same child ended the process (cp96-04, diag16-01). The static members of PLib, BSplCLib and
    // BSplSLib with an array argument also run alone: their output arrays must be sized by the caller from degrees,
    // knots and dimension, and they write through raw pointers into the array's storage. BSplSLib::BuildCache writes
    // (d1 + 1) * (d2 + 1) * 4 coefficients into the flat storage of a 3 x 3 cache (BSplSLib.cxx:2618-2640), and the
    // next target of the child ended the process (cp96-06: 1 of 12 runs of the pair, never alone). NCollection_Handle's
    // constructor from an object takes ownership of the pointer and deletes it with the handle
    // (NCollection_Handle.hxx:46-50, 79-82); while the argument's proxy also owned and deleted it, 11 of 12 runs alone of
    // the DynamicArray form ended the process (cp96-06). Since D181 the constructor adopts an independent copy of the
    // argument (generator/occtwrap/adopted_copies.py) and runs in its child like any other target.
    // The smoothing forms of GeomAPI_PointsToBSpline, Geom2dAPI_PointsToBSpline and GeomAPI_PointsToBSplineSurface
    // (points and three criterion weights, approximated by AppDef_Variational; GeomAPI_PointsToBSplineSurface.cxx:486-620)
    // do not behave the same on every run with the same arguments. The surface Init with continuity C0 and Tol3D 1
    // ended the process as the first target of its child; alone, 1 of 113 runs grew to an 11.9 GB working set in 14 s
    // and ended with an access violation, the others took 0.2 GB and 1.2 s. The same form without Tol3D ended a child
    // after 70 earlier targets, and passed 124 runs alone and 11 runs of that child's range (cp96-07, diag16-02). The
    // cause inside AppDef_Variational is not identified; run alone, each fault is the target's own.
    // BSplSLib_Cache made without weights holds 3 doubles per coefficient (BSplSLib_Cache.cxx:232-248); BuildCache with
    // weights makes BSplSLib::BuildCache write 4 per coefficient into it (BSplSLib.cxx:2595-2640), past its storage, and
    // a later target of the same child ended the process (c75-11: in a rerun of that child's range, 2 of 10 runs ended
    // with 0xC0000374 at a later BSplSLib_Cache target).
    // GeomFill_LocFunction::DN copies 12 doubles (96 bytes) through its `double& Result` output parameter
    // (GeomFill_LocFunction.cxx:98-132); passing a single boxed double via reflection overwrites 88 bytes of the managed
    // GC heap past the boxed double and makes libcoreclr.so SIGSEGV on a later GC outside any target (lc39-03, part-258938).
    // Interface_MSG::TDate (Interface_MSG.cxx:514) and Interface_FloatWriter::Convert (Interface_FloatWriter.cxx:125)
    // cast their `const char* const text` parameter to `char*` and Sprintf formatted output directly into the pinned
    // 5-byte managed UTF-8 buffer ("occt\0"), corrupting adjacent GC heap objects and causing 0xC0000005 on a later GC
    // (c87-01, part-059243: 10/10 repro on 59517..59643, 0/1 when skipping 59572).
    private static readonly System.Text.RegularExpressions.Regex RunAlone =
        new(@"^((call|default|returned)\|OCCT\.(NCollection_LinearVector_[^|]*\|(Set|View)?Operator(Call|Index)(Mutable)?|ViewerTest_CmdParser\|GetOptionNameByKey|Handle_BRepCheck_(Edge|Face)\|Init|Handle_(OpenGl|D3DHost)_FrameBuffer\|ColorTexture|Handle_TNaming_TranslateTool\|UpdateVertex)\(|(call|default|returned|workflow)\|OCCT\.GeomFill_LocFunction\|DN\(|static\|OCCT\.BOPTools_AlgoTools\|IsHole\(|static\|OCCT\.(Interface_MSG\|TDate|Interface_FloatWriter\|Convert)\(|static\|OCCT\.(ViewerTest\|(PickShapes?|ViewerInit|InitViewName)\(|Units\|DictionaryOfUnits\(Boolean\)|(PLib|BSplCLib|BSplSLib)\|[^|]*(Double&|NCollection_(H?Array|LocalArray)))|(ctor|call|default)\|OCCT\.Geom2dAPI_PointsToBSpline\|(\.ctor|Init)\(NCollection_Array1_double,Double,Double\)( |$)|(ctor|call|default|made)\|OCCT\.Geom(2d)?API_PointsToBSpline(Surface)?\|[^|]*(\.ctor|Init)\(NCollection_Array[12]_gp_Pnt(2d)?,Double,Double,Double[,)])"
            + @"|made\|OCCT\.Handle_BSplSLib_Cache\|BuildCache\([^)]*,NCollection_Array2_double\) ");

    // Reviewed step-3 and step-4 categories (cp93-05, cp94-03; each fault read): the object is valid but not in the state the
    // member requires, which OCCT does not check in release builds. Keys are "method|type|member on form".
    private static readonly (System.Text.RegularExpressions.Regex Pattern, string Cause)[] ReviewedStates =
    [
        (new(@"^method\|OCCT\.NCollection_\w+\|(First|Last|(View)?ChangeFirst|(View)?ChangeLast)\(\) on "),
         "element access of an empty container"),
        (new(@"^method\|OCCT\.GeomLProp_[CS]LPropsBase_[^|]*\|"),
         "curve or surface properties requested before a geometry and parameter are set"),
        (new(@"^(method\|OCCT\.(BRepClass3d_SolidExplorer|BRepClass_FaceExplorer|StdPrs_ShapeTool|LocOpe_FindEdges|LocOpe_FindEdgesInFace|MAT2d_Mat2d|Handle_HLRBRep_Data)\||call\|OCCT\.StdPrs_ShapeTool\|CurrentTriangulation\()"),
         "an explorer or iterator advanced or read before Init, or past its end"),
        // Trial b2, native stacks from a diagnostic copy.
        (new(@"^method\|OCCT\.TNaming_(New|Old|Same)ShapeIterator\|Next\(\) on Create\("),
         "a naming iterator advanced past its end: nothing in the label's document names the shape (TNaming_NamedShape.cxx:1135, 1292, 1358-1384)"),
        (new(@"^call\|OCCT\.TNaming_Selector\|Select\(TopoDS_Shape[^)]*\) on Create\("),
         "a shape selected in a document that names no shape: the localizer reads the label of the missing TNaming_UsedShapes "
         + "(TNaming_Selector::Select, TNaming_Identifier.cxx:239, TNaming_Localizer.cxx:129)"),
        (new(@"^method\|OCCT\.(BRepFilletAPI_MakeFillet|HLRAppli_ReflectLines|Handle_ShapeUpgrade_\w+|BRepFill_Filling|BRepOffsetAPI_MakeFilling|AppDef_BSplineCompute|BRepApprox_TheComputeLineOfApprox|GeomInt_TheComputeLineOfWLApprox|AppParCurves_MultiBSpCurve)\|"),
         "a result requested before the algorithm ran or before its data were set"),
        (new(@"^method\|OCCT\.Handle_(AIS_\w+|PrsDim_\w+|StdSelect_Shape|XCAFPrs_AISObject)\|(Material|UserAngle|BoundingBox|UpdateAttributes|UnsetMaterial)\(\) "),
         "a presentation attribute read before the object has drawer aspects or an interactive context"),
        (new(@"^method\|OCCT\.(Handle_IFSelect_SessionPilot\|Library|Handle_Transfer_TransientProcess\|Graph|Units_Measurement\|Dump|Handle_PCDM_ReaderFilter\|(IsPassed|Up)|TNaming_RefShape\|(NamedShape|Label)|Handle_FEmTool_Linear\w+\|Value|Handle_ChFiDS_\w*Spine\|(LastParameter|Reset)|Handle_GeomFill_CorrectedFrenet\|IsConstant|IntPatch_PolyLine\|NbPoints|BRepGProp_Face\|NaturalRestriction)\("),
         "the object lacks the content the member reads (no work session, model, known unit, current path, named shape, set criterion, spine edges, curve or face)"),
        // lc30-01: the POSIX DlClose() passes its handle straight to dlclose, which glibc dereferences when it is null.
        (new(@"^method\|OCCT\.OSD_SharedLibrary\|DlClose\(\) on "),
         "a shared library closed before DlOpen succeeded (OSD_SharedLibrary.cxx: the POSIX branch calls dlclose(nullptr))"),
        // Step 4 (cp94-03, each fault read in OCCT source; no wrapper adapter changes the arguments or the result).
        (new(@"^call\|OCCT\.(NCollection_DynamicArray_[^|]*\|(Set|View)?(ChangeValue|Value|ChangeFirst|ChangeLast|Operator(Call|Index)(Mutable)?)|Handle_Interface_ParamList\|(Value|OperatorCall)|BRepExtrema_SelfIntersection\|GetSubShape|BRepExtrema_ShapeProximity\|GetSubShape[12]|Handle_BRepMeshData_Model\|Get(Face|Edge)|BRepBuilderAPI_VertexInspector\|Inspect)\("),
         "index 1 past the end of an empty NCollection_DynamicArray (a constructor argument is its block increment; Value, operator() and at() are noexcept and unchecked)"),
        (new(@"^call\|OCCT\.NCollection_LinearVector_[^|]*\|(Set|View)?Operator(Call|Index)(Mutable)?\("),
         "index 1 past the end of an empty NCollection_LinearVector (the constructor argument is its capacity; operator() and operator[] do not check, unlike Value)"),
        (new(@"^call\|OCCT\.ViewerTest_CmdParser\|GetOptionNameByKey\("),
         "option key 1 past the end of the option storage, which holds only the help option at key 0 (ViewerTest_CmdParser.cxx:182 indexes a std::vector unchecked and copies the string found there; "
         + "Linux only, the member is not exported on Windows; lc31-01: ended the process in the sweep child, threw bad_alloc or length_error alone)"),
        (new(@"^call\|OCCT\.(BRepFilletAPI_MakeChamfer\|(NbEdges|Edge|IsSymetric|IsTwoDistances|IsDistanceAngle|GetDist|Dists|GetDistAngle)|ChFi3d_ChBuilder\|(IsChamfer|GetDist|Dists|GetDistAngle)|BRepFilletAPI_MakeFillet\|(NbEdges|Edge|StripeStatus|ComputedSurface))\("),
         "a fillet or chamfer contour index used before any contour was added (ChFi3d_Builder walks an empty stripe list)"),
        (new(@"^call\|OCCT\.(BRepFill_Filling\|G[012]Error|BRepOffsetAPI_MakeFilling\|G[012]Error|BRepFilletAPI_MakeFillet\|NewFaces|FilletSurf_InternalBuilder\|(NbSection|Section)|GeomFill_ConstrainedFilling\|(Boundary|CheckApprox|CheckCoonsAlgPatch|CheckResult)|BiTgte_Blend\|IndicesOfBranche|HLRAppli_ReflectLines\|GetCompoundOf3dEdges|Handle_ShapeUpgrade_SplitSurfaceAngle\|(Build|Compute|Perform)|Handle_HLRBRep_PolyAlgo\|(View)?Show|Handle_HLRBRep_Data\|EdgeState|GeomFill_SweepSectionGenerator\|GetShape)\("),
         "a result requested before the algorithm ran or before its data were set (Build, Perform, Init, Update or the hiding loop; "
         + "GeomFill_SweepSectionGenerator.GetShape reads the first section that only Perform builds, GeomFill_SweepSectionGenerator.cxx:298-317, 389-394, cp95-08)"),
        (new(@"^call\|OCCT\.TopOpeBRepTool_CurveTool\|MakeCurves\("),
         "the curves must be the B-splines of an approximation: MakeCurves down-casts C3D, PC1 and PC2 to Geom_BSplineCurve/Geom2d_BSplineCurve and uses them "
         + "unchecked (TopOpeBRepTool_CurveTool.cxx, MakeCurves); the fixture curve is a circle (cp95-08, new curve fixtures)"),
        (new(@"^call\|OCCT\.(Handle_ChFiDS_\w*Spine\|\w+|Handle_GeomFill_CorrectedFrenet\|(NbIntervals|SetInterval|GetInterval|D[012])|GeomLProp_[CS]LPropsBase_[^|]*\|(SetParameters?|TangentU|TangentV)|BRepGProp_Face\|(Value2d|D12d|Normal)|AppDef_MultiPointConstraint\|(Tang|Curv)|IntPatch_PolyLine\|Point|IntTools_SurfaceRangeLocalizeData\|([GS]etGridPoint|[GS]et[UV]Param)|TopOpeBRepTool_CORRISO\|GetnewS|Handle_StepData_ESDescr\|Field|Handle_IFSelect_SessionPilot\|Number|Handle_PCDM_ReaderFilter\|Down)\("),
         "the object lacks the content the member reads (spine edges, curve, surface, face, tangency or curvature data, line, grid, shape, field descriptions, work session or iteration state)"),
        (new(@"^call\|OCCT\.(Units_Measurement\|(Divide|Multiply|OperatorDivide|OperatorMultiply|Power)|XSControl_Writer\|PrintStatsTransfer)\("),
         "an object made with an unknown unit or norm (\"occt\") has no token or controller"),
        // cp94-04: undefined behaviour, so the process ends in most runs only.
        (new(@"^call\|OCCT\.Handle_BRepCheck_(Edge|Face)\|Init\(TopoDS_Shape\) "),
         "a shape of another type (the box solid) given to BRepCheck_Edge or BRepCheck_Face::Init, whose Minimum() casts its TShape to BRep_TEdge or BRep_TFace without a check"),
        (new(@"^call\|OCCT\.Handle_TObj_Partition\|Clone\(TDF_Label\) "),
         "an object cloned to a label outside a TDocStd_Document (TObj_Object::Clone reads the label's document)"),
        // OCCT defects: the inputs are valid, but OCCT dereferences null before or instead of its own check.
        (new(@"^call\|OCCT\.Handle_(AIS_\w+|PrsDim_\w+|StdSelect_Shape)\|PolygonOffsets\("),
         "OCCT defect: PrsMgr_PresentableObject::HasPolygonOffsets is inverted and returns true without a shading aspect, so PolygonOffsets dereferences null for an object never displayed"),
        (new(@"^call\|OCCT\.Interface_BitMap\|(FlagName|RemoveFlag|SetFlagName)\("),
         "OCCT defect: Interface_BitMap's range check reads thenames, which is null until a flag is added"),
        (new(@"^call\|OCCT\.XSControl_Reader\|PrintStatsTransfer(Overload|Bounded)?\("),
         "OCCT defect: XSControl_TransferReader::PrintStatsOnList uses TP->Messenger() before its TP.IsNull() check (null before any transfer)"),
        // Open defects of this wrapper, found by step 11 (trial f21w) and to be fixed in the generator inputs (next ABI version). The
        // arguments are not valid ones, so these rows only name the cause in the report; they let no fault pass that would fail.
        // Step 5 (cp95-02, each fault read in OCCT source).
        // The second group passed in every sweep because LoadSession ran earlier in the same child; alone each ends the process (b19 lone check, cc17-01).
        (new(@"^static\|OCCT\.XSDRAW\|(GetList|Entity|GetEntity|FinderProcess|TransientProcess|Controller|TransferReader|Session"
             + @"|SetNorm|Execute|GetEntityNumber|NewModel|Model|Protocol|InitTransferReader)\("),
         "XSDRAW's session functions used before XSDRAW::LoadSession: the global session pilot is null (XSDRAW.cxx:58, 207-349); GetList() without arguments reads std::cin "
         + "and at end of input calls itself again without end (XSDRAW.cxx:351-372, a stack overflow)"),
        (new(@"^static\|OCCT\.OCCTFoundationFunctions\|OSD_OpenFile\(String,String\)"),
         "an fopen mode that is not one (\"occt\"): on Windows _wfopen calls the MSVC runtime's invalid-parameter handler, which ends the process (OSD_OpenFile.cxx:89)"),
        (new(@"^static\|OCCT\.ViewerTest\|PickShapes?\("),
         "waits in the viewer's event loop for the user to pick a shape when a viewer is open (ViewerTest.cxx:5821-5840; in cp95-02 an earlier ViewerInit of the same child had opened one); "
         + "runs alone, where there is no viewer and it returns at once"),
        (new(@"^static\|OCCT\.ViewerTest\|ViewerInit\("),
         "a Draw harness member: without a registered Graphic3d_GraphicDriverFactory, ViewerTest::ViewerInit evaluates \"pload OPENGL\" in Draw's global interpreter, which exists only in DRAWEXE "
         + "(ViewerTest_ViewerCommands.cxx:531-537; alone it ends the process, cp95-03). After an earlier target of the same child registered a factory it opened a window, and the child then ended "
         + "with 0xC000041D at exit (cp95-03), so it runs alone"),
        (new(@"^static\|OCCT\.Units\|DictionaryOfUnits\(Boolean\)"),
         "OCCT defect: rebuilding the units dictionary in a process that already built it did not end (cp95-02: alone it passed in 1 s, after DictionaryOfUnits() it was killed after 150 s; "
         + "Units_UnitsDictionary::Creates, not stepped through); runs alone"),
        // cp97-05: passed in earlier sweeps only because an earlier target of the same child had registered the protocol.
        (new(@"^static\|OCCT\.StepData\|HeaderProtocol\("),
         "OCCT defect: before the first AddHeaderProtocol, StepData::HeaderProtocol reads its static handle through a null pointer (StepData.cxx:56-60, Interface_Statics.hxx:73-76) "
         + "instead of returning the null handle its header documents; the STEP round trip case reads it after the STEP controller registered the header protocol"),
        (new(@"^static\|OCCT\.UnitsAPI\|AnyFromLS\("),
         "OCCT defect: UnitsAPI::AnyFromLS dereferences the dimensions that Units::FromSI leaves null for an unknown unit (UnitsAPI.cxx:368-369, Units.cxx:264-266)"),
        (new(@"^static\|OCCT\.BOPTools_AlgoTools\|IsHole\("),
         "a shape of another type (the box solid) where a wire and a face are required; BOPTools_AlgoTools::IsHole casts them without a check (BOPTools_AlgoTools.cxx:1551, 1559)"),
        (new(@"^static\|OCCT\.TNaming\|SubstituteSShape\("),
         "a label whose data framework holds no TNaming_UsedShapes (no named shape was built); TNaming::SubstituteSShape uses FindAttribute's result without a check (TNaming.cxx:183-184)"),
        // Step 5 on Linux (lc31-07, each fault read in OCCT source; members exported only on Linux or failing only without a display).
        (new(@"^static\|OCCT\.(PLib\|[^|]*|BSplSLib\|RationalDerivative\(|BSplCLib\|(BuildBoor|BuildEval|BuildKnots|SolveBandedSystem|AntiBoorScheme|Bohm|BoorScheme|Derivative|FunctionMultiply|FunctionReparameterise|GetPole|Interpolate|MovePointAndTangent|TangExtendToConstraint)\()[^|]*Double&"),
         "a double reference that is the first element of a flat array whose length follows from the other arguments (members whose every overload with a double "
         + "reference takes such an array; PLib.cxx:274-325, RationalDerivative: "
         + "double* PolesArray = &Ders); the sweep passes one double, so OCCT reads and writes past it (C# callers pass ref array[0]). lc31-07: "
         + "PLib.RationalDerivative ended a child with exit code 1 after other targets and not alone, memory corrupted silently; runs alone"),
        (new(@"^static\|OCCT\.OCCTModelingFunctions\|(ChFi3d|ChFiKPart)_InPeriod\("),
         "an internal fillet helper exported only on Linux: with ULast equal to UFirst the period is 0 and the loop u -= period never ends while Eps > ULast - u "
         + "(ChFi3d_Builder_0.cxx:93-110, ChFiKPart_ComputeData_Fcts.cxx:36-52; the sweep passes 1 for every double)"),
        (new(@"^static\|OCCT\.Draw_Window\|(DefineColor|Flush)\("),
         "Draw harness X11 window functions before Draw opened its display: Draw_WindowDisplay is null (Draw_Window.cxx:219) and XParseColor or XFlush "
         + "dereference it (Draw_Window.cxx:653-672, 780-785); Linux only, the Windows build has no Xlib"),
        // Step 7 and constructed handles (cp95-14; each group's native stack read in diag15-01, then the OCCT source).
        (new(@"^method\|OCCT\.Handle_AIS_InteractiveContext\|(HasApplicative|Applicative|DetectedInteractive|DetectedShape|NextCurrent|NextSelected)\(\) "),
         "the detected or selected object read with nothing detected or selected: myLastPicked is null and the selection iterator was not "
         + "initialized; the header says to check HasDetected()/InitSelected() and MoreSelected() first (AIS_InteractiveContext.hxx:442-457, 696-735)"),
        (new(@"^method\|OCCT\.Handle_(V3d_Viewer|V3d_View|ViewerTest_V3dView)\|(ActiveLight|DefinedLight|ActiveView|DefinedView|NextActiveLights)\(\) "),
         "a light or view iterator read or advanced before InitActiveLights, InitDefinedLights, InitActiveViews or InitDefinedViews "
         + "(inline NCollection iterator accessors, V3d_Viewer.hxx:505-558)"),
        (new(@"^(method|call|static)\|OCCT\.(Handle_(V3d_View|ViewerTest_V3dView)\|(Dump|Place)|V3d\|SwitchViewsinWindow|Handle_ViewerTest_EventManager\|(ProcessConfigure|handleViewRotation))\("),
         "a view without a window: V3d_View::Dump and Place, ViewerTest_EventManager::ProcessConfigure and AIS_ViewController::handleViewRotation "
         + "read the view's window, and SwitchViewsinWindow gives the second view the first one's null window (V3d_View.cxx:2815-2822; "
         + "ViewerTest_EventManager.cxx:268-296; AIS_ViewController.cxx:1792-1840; OpenGl_Window::Init)"),
        (new(@"^(method|call)\|OCCT\.(Handle_AIS_Trihedron\|(Size|ToDrawArrows|ArrowColor|TextColor|DatumPartColor)|Handle_AIS_Axis\|(UnsetColor|UnsetWidth|SetWidth)|Handle_AIS_InteractiveContext\|(UnsetColor|UnsetWidth)|Handle_StdSelect_Shape\|Compute|Handle_AIS_Plane\|(Size|SetSize|SetMinimumSize|SetAxis2Placement|RecomputePrimitives)|Handle_IVtkOCC_SelectableObject\|(Material|PolygonOffsets))\("),
         "a presentation attribute of an object never displayed: its drawer has no own datum, line or shading aspect and no link to a context's "
         + "default drawer, so the aspect is null (Prs3d_Drawer.cxx:349-356, 504-511; AIS_Trihedron.cxx:147-150, 565-573, 650-686; "
         + "AIS_Axis.cxx:217-332; AIS_Plane.cxx:140-148, 307-404 (cp95-15); StdPrs_ShadedShape; the context's UnsetColor/UnsetWidth call the object's directly; "
         + "PrsMgr_PresentableObject::Material and PolygonOffsets, whose HasPolygonOffsets is true without an own or linked shading aspect, "
         + "PrsMgr_PresentableObject.cxx:661-664, 749-764 (lc31-14))"),
        (new(@"^method\|OCCT\.SelectMgr_BVHThreadPool_Sentry\|Lock\(\) on "),
         "the constructor already locks every thread's std::mutex (SelectMgr_BVHThreadPool.hxx:109-128); locking a non-recursive mutex the "
         + "thread holds is undefined behaviour: MSVC throws resource_deadlock_would_occur (cp95-18), glibc blocks (lc31-14 hung)"),
        (new(@"^call\|OCCT\.Handle_StdSelect_BRepOwner\|(IsHilighted|Unhilight)\(Handle_PrsMgr_PresentationManager"),
         "an owner made with a priority only has no selectable object or shape presentation: IsHilighted and Unhilight pass the null Selectable() "
         + "to the presentation manager (StdSelect_BRepOwner.cxx:66-75; PrsMgr_PresentationManager.cxx:287-291)"),
        (new(@"^(method|call)\|OCCT\.(HLRBRep_EdgeInterferenceTool\|(LoadEdge|EdgeGeometry)|Handle_HLRBRep_Data\|(Write|LocalFEGeometry2D|LocalLEGeometry2D))\("),
         "hidden-line data of size 1 without loaded shapes: LoadEdge reads the current edge, which is set only by HLRBRep_Data::InitEdge, and Write "
         + "copies the other data's edges and faces after offset 1, past the end of the arrays (HLRBRep_EdgeInterferenceTool.cxx:33-43; "
         + "HLRBRep_Data.cxx:548-575); LocalLEGeometry2D (and EdgeGeometry, which calls it) evaluates the curve properties that InitEdge sets, "
         + "LocalFEGeometry2D the geometry of edge 1, never loaded (HLRBRep_Data.cxx:1532-1567; HLRBRep_EdgeInterferenceTool.cxx:50-59; cp97-02)"),
        (new(@"^call\|OCCT\.IGESToBRep_TopoCurve\|Approx2?d?BSplineCurve\("),
         "the shape healing algorithm container is created by ShapeAlgo::Init (called when the IGES or STEP controller is initialized); before "
         + "that ShapeAlgo::AlgoContainer() is null (ShapeAlgo.cxx:20-50; IGESToBRep_TopoCurve.cxx:1488-1492)"),
        // Objects made with valid default values (schema 10) that need a later call; cp97-02, each fault read in OCCT source.
        (new(@"^(method|call)\|OCCT\.Handle_GeomFill_(LocationDraft\|\w+\([^)]*\) on Create\(gp_Dir,Double\)|ConstantBiNormal\|\w+\([^)]*\) on Create\(gp_Dir\))$"),
         NoLawCurve),
        (new(@"^(method|call)\|OCCT\.Handle_ProjLib_ProjectOnPlane\|\w+\([^)]*\) on Create\(gp_Ax3\)$"),
         "a projection on a plane before Load: the plane-only constructor leaves the curve null, and the evaluators, Continuity, IsClosed, "
         + "IsPeriodic and Period read it (ProjLib_ProjectOnPlane.cxx:428-438, 1028-1135)"),
        (new(@"^(method|call)\|OCCT\.Handle_AIS_Manipulator\|(Object|StartTransformation|ObjectTransformation|StartTransform|Transform)\([^)]*\) on Create\(gp_Ax2\)$"),
         "a manipulator attached to no object: Objects() and the owner are null; Object(i) and StartTransformation(i) dereference them in their "
         + "index checks before any null check (the Raise_if checks are compiled in), ObjectTransformation, StartTransform and Transform iterate them "
         + "(AIS_Manipulator.cxx:461-483, 494-507, 741-751, 1024-1035; AIS_Manipulator.hxx:278-283)"),
        (new(@"^call\|OCCT\.Handle_AIS_Manipulator\|RecomputePrimitives\(Int32\) on Create\(gp_Ax2\)$"),
         "selection mode 1 (translation) of a manipulator never displayed: RecomputePrimitives computes a new selection, whose sensitive "
         + "triangulations come from each axis's triangle array, built only by Compute (SelectMgr_SelectableObject.cxx:93-125; AIS_Manipulator.cxx:1417-1468)"),
        (new(@"^call\|OCCT\.Handle_IntPatch_RLine\|IsOut(Box|Surf1Box|Surf2Box)\("),
         "a restriction line without its points: the line on two surfaces is null until SetCurve or the first Add, and the box checks forward to it "
         + "(IntPatch_RLine.hxx:151-163; IntPatch_RLine.cxx:24-40)"),
        (new(@"^call\|OCCT\.Handle_ViewerTest_EventManager\|handleXRMoveTo\("),
         "an XR pose handled by a view without an XR session: Graphic3d_CView::PoseXRToWorld reads the base XR camera, null until the XR "
         + "session sets it (AIS_ViewController.cxx:3305-3311; Graphic3d_CView.hxx:584-611)"),
        // Schema 11 receivers (cc17-01 smoke of batch 18, read in OCCT source).
        (new(@"^call\|OCCT\.GeomPlate_BuildPlateSurface\|G[012]Error\(Int32\) on "),
         "the error at a curve constraint before Perform: it reads the constraint's parameters, which Discretise allocates during Perform; before "
         + "that the container is null (and the plate has no curve constraint) (GeomPlate_BuildPlateSurface.cxx:438-651, 751-757, 1260-1325, 2158-2169)"),
        (new(@"^create\|OCCT\.Handle_Xw_Window\|Create\(Handle_Aspect_DisplayConnection,UInt64\)"),
         "an X window that does not exist (the sweep passes 1): the constructor reads its attributes, the server answers BadWindow, and Xlib's default "
         + "error handler ends the process with exit code 1 (Xw_Window.cxx:158); OCCT sets no handler there; Linux with an X display only"),
        (new(@"^static\|OCCT\.OCCTDrawFunctions\|Init_Appli\(\)"),
         "the Draw harness application start (Linux form without arguments): without an X display Tk_MainWindow is null and Init_Appli calls exit(1) "
         + "(Draw_Window.cxx:1262-1291); the exit code becomes 0 through Draw's global interpreter destructor, which calls Tcl_Exit(0) (Draw_Interpretor.cxx:501-525)"),
    ];

    private static string? ReviewedCause(string key)
    {
        string? Direct(string k) => Reviewed.TryGetValue(k, out string? cause) ? cause : ReviewedStates.FirstOrDefault(r => r.Pattern.IsMatch(k)).Cause;
        return Direct(key) ?? (Equivalent(key) is { } same ? Direct(same) : null);
    }

    // A step-7 target on a handle upcast from a derived object made by a form calls the same virtual member on the same
    // object as the step-3/4 target of the derived type: "source|OCCT.Handle_Base|M(..) from Handle_D.AsBase() of FORM"
    // is reviewed and run alone as "call|OCCT.Handle_D|M(..) on FORM" ("method" without arguments).
    private static readonly System.Text.RegularExpressions.Regex Upcast =
        new(@"^source\|OCCT\.\w+\|(?<member>\w+\((?<args>[^)]*)\)) from (?<derived>\w+)\.As\w+\(\) of (?<form>(Create|\.ctor)\([^)]*\))$");

    private static string? Equivalent(string key) =>
        Upcast.Match(key) is { Success: true } m
            ? (m.Groups["args"].Length == 0 ? "method" : "call") + "|OCCT." + m.Groups["derived"].Value + "|" + m.Groups["member"].Value + " on " + m.Groups["form"].Value
            : null;

    private static bool Alone(string key) => RunAlone.IsMatch(key) || Equivalent(key) is { } same && RunAlone.IsMatch(same);

    private static bool Alone(Target target) => target.Retry is { } retry ? retry.Alone : Alone(target.Key) || target.Member != null && target.Member.GetParameters().Any(p => IsRaw(p.ParameterType));

    private static readonly HashSet<string> NotCalled = new(StringComparer.Ordinal)
    {
        "Dispose", "GetHashCode", "GetType", "ToString", "Equals", "Share", "Delete",
    };

    private sealed record Target(string Kind, Type Type, MethodBase? Member, bool Phase1, bool Strict = true, MethodBase? Receiver = null,
                                 string? Via = null, bool DefaultReceiver = false, int Round = 0, Retry? Retry = null)
    {
        public string Name => Member == null ? "" : Form(Member) + (Receiver == null ? "" : " on " + Form(Receiver)) + (Via == null ? "" : " from " + Via);
        public string Key => Kind + "|" + Type.FullName + "|" + Name;
    }

    private static string Form(MethodBase member) => member.Name + "(" + string.Join(",", member.GetParameters().Select(p => p.ParameterType.Name)) + ")";

    // Constructed handles (see the header), built once per process by Targets() in rounds: a source uses only types
    // that had one before, so making one never loops.
    // Defaults: made in the second round, valid only with the valid default values (see the header).
    // ArgumentOnly: a constructed argument (see the header), made in the third round; never valid.
    // Forms: a constructed argument's candidate forms, in order (Form is the first).
    private sealed record Source(MethodBase? Form, Type? From, MethodInfo? Upcast, bool Valid, string Via, bool Defaults = false, bool ArgumentOnly = false,
                                 MethodBase[]? Forms = null);

    // Step 11 (see the header). Round: the round that added the object; DownCast: from the result to the type, if they differ.
    // ReceiverOnly: the target's receiver (an object of a derived class), not its result; From is null for a special object.
    private sealed record ReturnedObject(Target? From, MethodInfo? DownCast, int Round, bool ReceiverOnly = false);
    private const string FromReceiver = "receiver", FromSpecial = "special"; // In returned-objects.txt, instead of a cast's source type.

    // How the type's other methods got their object, for every type with one (after the last list).
    private static Dictionary<Type, Target> Receivers = [];

    private static readonly string[] SpecialTypes =
        ["Handle_Law_BSpline", "Handle_GeomEval_AHTBezierCurve", "Handle_GeomEval_AHTBezierSurface", "Handle_Geom2dEval_AHTBezierCurve", "Handle_Graphic3d_CubeMapSeparate",
         "Handle_TNaming_UsedShapes",
#if OCCT_WINDOWS
         "Handle_WNT_Window",
#endif
        ];

#if OCCT_WINDOWS
    [System.Runtime.InteropServices.DllImport("user32.dll", EntryPoint = "CreateWindowExW", ExactSpelling = true, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
    private static extern nint CreateWindowEx(int extendedStyle, string className, string title, int style, int x, int y, int width, int height,
                                              nint parent, nint menu, nint instance, nint parameter);
#endif

    private static object Special(string name, List<IDisposable> made)
    {
        switch (name)
        {
            case "Handle_Law_BSpline": // Degree 2, three poles, knots 0 and 1 of multiplicity 3.
                return Handle_Law_BSpline.Create(Reals(made, 1, 2, 3), Reals(made, 0, 1), Integers(made, 3, 3), 2);
            // Algebraic degree n without exponential or trigonometric terms: n + 1 poles.
            case "Handle_GeomEval_AHTBezierCurve":
                return Handle_GeomEval_AHTBezierCurve.Create(Points(made), 2, 0, 0);
            case "Handle_GeomEval_AHTBezierSurface":
                return Handle_GeomEval_AHTBezierSurface.Create(Net(made), 1, 1, 0, 0, 0, 0);
            case "Handle_Geom2dEval_AHTBezierCurve":
                return Handle_Geom2dEval_AHTBezierCurve.Create(Points2d(made), 2, 0, 0);
            case "Handle_TNaming_UsedShapes": // The builder puts it on the root label.
                var label = (TDF_Label)Keep((IDisposable)Fixture("TDF_Label", made), made);
                Keep(TNaming_Builder.Create(label), made);
                Handle_TDF_Attribute used = Keep(new Handle_TDF_Attribute(), made);
                Keep(label.Root(), made).FindAttribute(Keep(Handle_TNaming_UsedShapes.GetID(), made), used);
                return Handle_TNaming_UsedShapes.DownCast(used);
#if OCCT_WINDOWS
            case "Handle_WNT_Window": // A popup that is never shown; it ends with the child.
                return Handle_WNT_Window.Create(CreateWindowEx(0, "STATIC", "OCCT sweep", unchecked((int)0x80000000), 0, 0, 64, 48, 0, 0, 0, 0));
#endif
            default: // Six paths of files that do not exist; OCCT reads them at 0 to 5.
                var paths = Keep(new NCollection_Array1_TCollection_AsciiString(0, 5), made);
                for (int i = 0; i < 6; i++) paths.SetValue(i, Keep(new TCollection_AsciiString("occt"), made));
                return Handle_Graphic3d_CubeMapSeparate.Create(paths);
        }
    }
    private static readonly Dictionary<Type, ReturnedObject> ReturnedObjects = [];
    private const string ReturnedFile = "returned-objects.txt";
    private const int MaxRounds = 8;

    // The types still without an object after the last list, and the handle types they derive from.
    private static readonly HashSet<Type> OpenTypes = [];
    private static readonly HashSet<Type> OpenBases = [];

    // Objects of later rounds than the running target's are not used while its receiver's or argument's own target runs again.
    private static int Level = int.MaxValue;

    private static bool IsReturned(Type type) => ReturnedObjects.TryGetValue(type, out ReturnedObject? o) && o.Round <= Level;

    private static bool IsNullHandle(object value) =>
        value.GetType().GetMethod("IsNull", Type.EmptyTypes) is { } isNull && isNull.ReturnType == typeof(bool)
        && value.GetType().Name.StartsWith("Handle_", StringComparison.Ordinal) && (bool)isNull.Invoke(value, null)!;

    private static object MakeReturned(Type type, List<IDisposable> made)
    {
        ReturnedObject source = ReturnedObjects[type];
        if (source.From == null) return Special(type.Name, made);
        int level = Level;
        Level = source.From.Round;
        try
        {
            object result = source.ReceiverOnly ? ReceiverOf(source.From, made)! : Produce(source.From, made);
            if (IsNullHandle(result)) throw new InvalidOperationException("The target that returned this object now returned a null handle.");
            if (source.DownCast == null) return result;
            made.Add((IDisposable)result);
            object cast = source.DownCast.Invoke(null, [result])!;
            UpcastFrom.AddOrUpdate(cast, (IDisposable)result);
            return cast;
        }
        finally
        {
            Level = level;
        }
    }

    // Runs a target for its result, which is not added to made (what it is made from is).
    private static object Produce(Target target, List<IDisposable> made)
    {
        if (target.Kind is "ctor" or "create") return Construct(target.Member!, made);
        IDisposable? receiver = ReceiverOf(target, made);
        if (receiver != null) made.Add(receiver);
        object?[] arguments = [.. target.Member!.GetParameters().Select(p => Argument(p, made))];
        object result = target.Member.Invoke(receiver, arguments)!;
        if (receiver != null && target.Member.Name == "As" + result.GetType().Name.Replace("Handle_", "", StringComparison.Ordinal)) UpcastFrom.AddOrUpdate(result, receiver);
        return result;
    }

    private static IDisposable? ReceiverOf(Target target, List<IDisposable> made)
    {
        IDisposable? receiver = target.Kind switch
        {
            "static" => null,
            "default" => Default(target.Type, made),
            "source" or "returned" => (IDisposable)Make(target.Type, made),
            _ => Construct(target.Receiver!, made),
        };
        if (target.Kind == "default" && receiver is Draw_Interpretor interpreter) interpreter.Init();
        return receiver;
    }

    // What a passed target's result can be used for (see the header): its type and, for a handle, "|" and its dynamic type's name.
    private static string? Returns(object? result)
    {
        if (result is not IDisposable || result.GetType() is not { } type || type.Namespace != "OCCT" || type.Name.StartsWith("Native", StringComparison.Ordinal)) return null;
        try
        {
            if (IsNullHandle(result)) return null;
            if (!OpenTypes.Contains(type) && !OpenBases.Contains(type)) return type.FullName; // For step 12.
            if (!type.Name.StartsWith("Handle_", StringComparison.Ordinal) || type.GetMethod("DynamicType", Type.EmptyTypes) is not { } dynamicType) return type.FullName;
            using var descriptor = (Handle_Standard_Type)dynamicType.Invoke(result, null)!;
            return type.FullName + "|" + descriptor.Name();
        }
        catch (Exception)
        {
            return null;
        }
    }

    private static List<(int Round, string Type, string Key, string? From)> ReadReturned(string directory) =>
        File.Exists(Path.Combine(directory, ReturnedFile))
            ? [.. File.ReadAllLines(Path.Combine(directory, ReturnedFile)).Select(l => l.Split('\t'))
                .Select(p => (int.Parse(p[0], System.Globalization.CultureInfo.InvariantCulture), p[1], p[2], p.Length > 3 ? p[3] : null))] : [];

    // The step-2 forms that did not pass, in a child of the second phase (see the phases in the header); else null.
    private static HashSet<string>? Failed;

    private static string FormKind(MethodBase form) => form is ConstructorInfo ? "ctor" : "create";

    private static string FormKey(Type type, MethodBase form) => FormKind(form) + "|" + type.FullName + "|" + Form(form);

    // The forms that make an object of a type: the static Create methods of a handle type; the constructors of a value class and,
    // since schema 15, its static Create methods (D186: a constructor or copy that keeps an address), after the constructors.
    private static IEnumerable<MethodBase> Forms(Type type)
    {
        IEnumerable<MethodBase> creates = type.GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly)
            .Where(m => m.Name == "Create" && m.ReturnType == type).OrderBy(m => m.ToString(), StringComparer.Ordinal);
        return type.Name.StartsWith("Handle_", StringComparison.Ordinal) ? creates
            : type.GetConstructors().OrderBy(c => c.ToString(), StringComparer.Ordinal).Concat<MethodBase>(creates);
    }

    // A form whose only arguments are allocators (see the header).
    private static bool AllocatorOnly(MethodBase form) =>
        form.GetParameters() is { Length: > 0 } p && p.All(x => x.ParameterType.Name == "Handle_NCollection_BaseAllocator");
    private static readonly Dictionary<Type, Source> Sources = [];

    // Each handle type and the handle types its As<Base>() upcasts return (filled by BuildSources).
    private static readonly Dictionary<Type, List<Type>> DirectBases = [];

    // A handle made by an upcast, and the handle it was upcast from: both own the same object (see Run's release order).
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<object, IDisposable> UpcastFrom = new();

    private static bool IsFixture(Type type) => Array.IndexOf(FixtureTypes, type.Name) >= 0;

    private static void BuildSources(List<Type> types)
    {
        if (Sources.Count > 0) return;
        var upcasts = new Dictionary<Type, List<(Type From, MethodInfo Upcast)>>();
        foreach (Type from in types.Where(t => t.Name.StartsWith("Handle_", StringComparison.Ordinal)))
            foreach (MethodInfo m in from.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                         .Where(m => m.Name.StartsWith("As", StringComparison.Ordinal) && m.GetParameters().Length == 0 && m.ReturnType != from
                                     && m.ReturnType.Name.StartsWith("Handle_", StringComparison.Ordinal)
                                     && m.Name == "As" + m.ReturnType.Name["Handle_".Length..]).OrderBy(m => m.Name, StringComparer.Ordinal))
            {
                if (!upcasts.TryGetValue(m.ReturnType, out var list)) upcasts[m.ReturnType] = list = [];
                list.Add((from, m));
                if (!DirectBases.TryGetValue(from, out var bases)) DirectBases[from] = bases = [];
                bases.Add(m.ReturnType);
            }
        bool Open(Type t) => t.Name.StartsWith("Handle_", StringComparison.Ordinal) && !t.Name.Contains("NCollection_", StringComparison.Ordinal)
                             && DefaultCreate(t) == null && !IsFixture(t) && !Sources.ContainsKey(t);
        // First as before schema 10, so that those sources stay the same; then with the valid default values for the types still open.
        foreach (bool defaults in (bool[])[false, true])
            for (bool changed = true; changed;)
            {
                changed = false;
                foreach (Type type in types.Where(Open).ToList())
                {
                    MethodInfo? form = type.GetMethods(BindingFlags.Public | BindingFlags.Static)
                        .Where(m => m.Name == "Create" && m.ReturnType == type && m.GetParameters().Length > 0 && Usable("create|" + type.FullName + "|" + Form(m))
                                    && !NotArguments.ContainsKey("create|" + type.FullName + "|" + Form(m)) && !AllocatorOnly(m)
                                    && m.GetParameters().All(p => Synthesizable(p.ParameterType) && ValidIn(p.ParameterType, defaults)))
                        .OrderBy(m => m.ToString(), StringComparer.Ordinal).FirstOrDefault();
                    if (form == null) continue;
                    Sources[type] = new Source(form, null, null, true, Form(form), defaults);
                    changed = true;
                }
                foreach (Type type in types.Where(Open).ToList())
                {
                    if (!upcasts.TryGetValue(type, out var candidates)) continue;
                    bool ValidFrom(Type from) => IsFixture(from) || Sources.TryGetValue(from, out Source? s) && s.Valid && (defaults || !s.Defaults);
                    (Type From, MethodInfo Upcast)? pick = candidates.Where(c => ValidFrom(c.From)).Select(c => ((Type, MethodInfo)?)c).FirstOrDefault()
                        ?? candidates.Where(c => Sources.ContainsKey(c.From) || DefaultCreate(c.From) != null).Select(c => ((Type, MethodInfo)?)c).FirstOrDefault();
                    if (pick is not { } chosen) continue;
                    (Type from, MethodInfo upcast) = chosen;
                    string via = IsFixture(from) ? "fixture" : Sources.TryGetValue(from, out Source? f) ? f.Via : "default";
                    Sources[type] = new Source(null, from, upcast, ValidFrom(from), from.Name + "." + upcast.Name + "() of " + via, defaults);
                    changed = true;
                }
            }
        // Constructed arguments (since schema 12): value classes too, by their first form with synthesizable arguments.
        bool OpenArgument(Type t) => !t.IsAbstract && !t.Name.Contains("NCollection_", StringComparison.Ordinal) && !IsFixture(t) && !Sources.ContainsKey(t)
                                     && (t.Name.StartsWith("Handle_", StringComparison.Ordinal) ? DefaultCreate(t) == null
                                         : t.GetConstructor(Type.EmptyTypes) == null && !SizedName.IsMatch(t.Name));
        for (bool changed = true; changed;)
        {
            changed = false;
            foreach (Type type in types.Where(OpenArgument).ToList())
            {
                MethodBase[] candidates = [.. Forms(type)
                    .Where(m => m.GetParameters().Length > 0 && FormKey(type, m) is { } key && Usable(key) && !NotArguments.ContainsKey(key)
                                && m.GetParameters().All(p => p.ParameterType != type && Synthesizable(p.ParameterType)))];
                if (candidates.Length == 0) continue;
                Sources[type] = new Source(candidates[0], null, null, false, Form(candidates[0]), true, true, candidates);
                changed = true;
            }
            foreach (Type type in types.Where(t => OpenArgument(t) && t.Name.StartsWith("Handle_", StringComparison.Ordinal)).ToList())
            {
                if (!upcasts.TryGetValue(type, out var candidates)) continue;
                (Type From, MethodInfo Upcast)? pick = candidates.Where(c => Sources.ContainsKey(c.From)).Select(c => ((Type, MethodInfo)?)c).FirstOrDefault();
                if (pick is not { } chosen) continue;
                (Type from, MethodInfo upcast) = chosen;
                Sources[type] = new Source(null, from, upcast, false, from.Name + "." + upcast.Name + "() of " + Sources[from].Via, true, true);
                changed = true;
            }
        }
    }

    // A handle type's bases, transitively (memoized).
    private static readonly Dictionary<Type, HashSet<Type>> AllBases = [];

    private static HashSet<Type> Bases(Type handle)
    {
        if (AllBases.TryGetValue(handle, out HashSet<Type>? known)) return known;
        var bases = AllBases[handle] = [];
        foreach (Type direct in DirectBases.GetValueOrDefault(handle) ?? [])
        {
            bases.Add(direct);
            bases.UnionWith(Bases(direct));
        }
        return bases;
    }

    // A fixture or a constructed handle (not yet in "made"; what it is made from is).
    private static object Make(Type type, List<IDisposable> made)
    {
        if (IsFixture(type)) return Fixture(type.Name, made);
        if (IsReturned(type)) return MakeReturned(type, made);
        Source source = Sources[type];
        if (source.Form != null)
            return Construct(source.Forms?.FirstOrDefault(f => Failed != null && !Failed.Contains(FormKey(type, f))) ?? source.Form, made);
        var from = (IDisposable)(IsFixture(source.From!) || Sources.ContainsKey(source.From!) ? Make(source.From!, made) : Default(source.From!, made));
        made.Add(from);
        object upcast = source.Upcast!.Invoke(from, null)!;
        UpcastFrom.AddOrUpdate(upcast, from);
        return upcast;
    }

    private static IEnumerable<Type> ProxyTypes() =>
        ModuleTypes().Where(type => !type.IsAbstract && !type.IsGenericTypeDefinition && typeof(IDisposable).IsAssignableFrom(type));

    // Step 5's classes. Left out: the wrapper's operator new/delete and reference-count adapters (*Allocation,
    // *MemoryOperations, *ReferenceOperations), which free or release what they are given and are run in pairs by
    // RuleRuntimeCases and CoverageRuleCases, and OcctRuntime; OcctWrapper* members (the ABI and the member trace
    // this sweep records) are left out by StaticMembers.
    private static IEnumerable<Type> StaticTypes() =>
        ModuleTypes().Where(type => !type.IsGenericTypeDefinition && type.FullName != typeof(OcctRuntime).FullName
                                    && !type.Name.EndsWith("Allocation", StringComparison.Ordinal)
                                    && !type.Name.EndsWith("MemoryOperations", StringComparison.Ordinal)
                                    && !type.Name.EndsWith("ReferenceOperations", StringComparison.Ordinal));

    private static IEnumerable<MethodInfo> StaticMembers(Type type)
    {
        return type.GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly)
            .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name)
                        && !m.Name.StartsWith("OcctWrapper", StringComparison.Ordinal)
                        && !(m.Name == "Create" && m.ReturnType == type)) // Steps 1 and 2 (see Forms).
            .OrderBy(m => m.ToString(), StringComparer.Ordinal);
    }

    private static IEnumerable<Type> ModuleTypes()
    {
        var modules = new SortedSet<string>(StringComparer.Ordinal);
        foreach (string file in Directory.GetFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll"))
        {
            string name = Path.GetFileNameWithoutExtension(file)["OCCT.Wrapper.".Length..];
            if (name.Contains('.', StringComparison.Ordinal)) continue; // Native bridges and runtime helpers.
            try { AssemblyName.GetAssemblyName(file); }
            catch (BadImageFormatException) { continue; }
            modules.Add(name);
        }
        foreach (string module in modules)
        {
            Assembly assembly = Assembly.LoadFrom(Path.Combine(AppContext.BaseDirectory, $"OCCT.Wrapper.{module}.dll"));
            foreach (Type type in assembly.GetExportedTypes().OrderBy(t => t.FullName, StringComparer.Ordinal))
                if (type.IsClass && type.Namespace == "OCCT")
                    yield return type;
        }
    }

    private static MethodInfo? DefaultCreate(Type type) =>
        type.Name.StartsWith("Handle_", StringComparison.Ordinal) && type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is { } create
        && create.ReturnType == type ? create : null;

    private static bool CanCreate(Type type) =>
        DefaultCreate(type) != null || !type.Name.StartsWith("Handle_", StringComparison.Ordinal) && type.GetConstructor(Type.EmptyTypes) != null;

    private static object CreateDefault(Type type) =>
        DefaultCreate(type) is { } create ? create.Invoke(null, null)! : Activator.CreateInstance(type)!;

    // An address or a managed array of numbers or texts (see the raw arguments in the header).
    private static bool IsRaw(Type type)
    {
        Type t = type.IsByRef ? type.GetElementType()! : type;
        return t == typeof(nint) || !type.IsByRef && t.IsSZArray && t.GetElementType() is { } e && (e == typeof(string) || e.IsPrimitive && e != typeof(nint) && e != typeof(nuint));
    }

    private static object Raw(Type type)
    {
        Type t = type.IsByRef ? type.GetElementType()! : type;
        if (t == typeof(nint))
        {
            nint block = System.Runtime.InteropServices.Marshal.AllocHGlobal(65536); // Never freed: the child ends after this target.
            System.Runtime.InteropServices.Marshal.Copy(new byte[65536], 0, block, 65536);
            return block;
        }
        var array = Array.CreateInstance(t.GetElementType()!, 16);
        for (int i = 0; i < array.Length; i++) array.SetValue(Synthesize(t.GetElementType()!, []), i);
        return array;
    }

    private static bool Synthesizable(Type type)
    {
        Type t = type.IsByRef ? type.GetElementType()! : type;
        return t.IsPrimitive && t != typeof(nint) && t != typeof(nuint) || t == typeof(string) || t.IsEnum && Enum.GetValues(t).Length > 0
               || !type.IsByRef && typeof(IDisposable).IsAssignableFrom(t) && t.Namespace == "OCCT" && !t.IsAbstract
                  && (CanCreate(t) || IsFixture(t) || Sources.ContainsKey(t) || IsReturned(t) || SizedForm(t) != null);
    }

    // Sized arrays (see the header): the form taking bounds and the element setter, or null.
    private static readonly System.Text.RegularExpressions.Regex SizedName = new(@"^(Handle_)?(NCollection_H?Array[12]_|math_VectorBase_)|^math_Matrix$");
    private static readonly Dictionary<Type, (MethodBase Form, MethodInfo Setter)?> SizedForms = [];

    private static (MethodBase Form, MethodInfo Setter)? SizedForm(Type type)
    {
        if (!SizedName.IsMatch(type.Name)) return null;
        if (SizedForms.TryGetValue(type, out var known)) return known;
        SizedForms[type] = null; // While the element type is checked.
        bool two = type.Name.Contains("Array2_", StringComparison.Ordinal) || type.Name == "math_Matrix";
        Type[] bounds = two ? [typeof(int), typeof(int), typeof(int), typeof(int)] : [typeof(int), typeof(int)];
        MethodBase? form = type.Name.StartsWith("Handle_", StringComparison.Ordinal)
            ? type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, bounds) is { } create && create.ReturnType == type ? create : null
            : type.GetConstructor(bounds);
        MethodInfo? setter = type.GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .Where(m => m.Name is "SetValue" or "SetValueMutable" && m.GetParameters() is { } p && p.Length == bounds.Length / 2 + 1
                        && p.Take(p.Length - 1).All(x => x.ParameterType == typeof(int)) && Synthesizable(p[^1].ParameterType))
            .OrderBy(m => m.Name, StringComparer.Ordinal).FirstOrDefault();
        return SizedForms[type] = form != null && setter != null ? (form, setter) : null;
    }

    private static bool IsSized(Type type) => SizedForm(type.IsByRef ? type.GetElementType()! : type) != null;

    private static object Sized(Type type, List<IDisposable> made)
    {
        (MethodBase form, MethodInfo setter) = SizedForm(type)!.Value;
        bool two = setter.GetParameters().Length == 3;
        object?[] bounds = two ? [1, 3, 1, 3] : [1, 3];
        var array = (IDisposable)(form is ConstructorInfo constructor ? constructor.Invoke(bounds) : form.Invoke(null, bounds)!);
        made.Add(array);
        Type element = setter.GetParameters()[^1].ParameterType;
        for (int i = 1; i <= 3; i++)
            for (int j = 1; j <= (two ? 3 : 1); j++)
                setter.Invoke(array, two ? [i, j, Element(element, i, j, two, made)] : [i, Element(element, i, j, two, made)]);
        made.Remove(array); // Synthesize adds it after its elements.
        return array;
    }

    private static object? Element(Type type, int i, int j, bool two, List<IDisposable> made)
    {
        if (type.IsPrimitive && type != typeof(bool) && type != typeof(char))
            return Convert.ChangeType(two ? (i == j ? 2 : 1) : i, type, System.Globalization.CultureInfo.InvariantCulture);
        ConstructorInfo? doubles = type.IsPrimitive || type.IsEnum || type == typeof(string) ? null
            : type.GetConstructors().Where(c => c.GetParameters() is { Length: >= 2 and <= 4 } p && p.All(x => x.ParameterType == typeof(double)))
                .OrderByDescending(c => c.GetParameters().Length).FirstOrDefault();
        if (doubles == null) return Synthesize(type, made);
        double[] values = two ? [i, j, i * j, 1] : [i, i * i, i * i * i, 1];
        return Keep((IDisposable)doubles.Invoke([.. values.Take(doubles.GetParameters().Length).Cast<object>()]), made);
    }

    private static readonly string[] FixtureTypes =
        ["TopoDS_Shape", "TopoDS_Solid", "TopoDS_Shell", "TopoDS_Face", "TopoDS_Wire", "TopoDS_Edge", "TopoDS_Vertex", "TDF_Label",
         "Handle_TDF_Attribute", "Handle_Geom_Curve", "Handle_Geom2d_Curve", "Handle_Geom_Surface", "Handle_Standard_Type",
         "Handle_Aspect_DisplayConnection", "Handle_Geom_Axis2Placement", "Handle_Geom_Line", "Handle_Geom_Circle",
         "Handle_Geom_BezierCurve", "Handle_Geom_BSplineCurve", "Handle_Geom2d_BezierCurve", "Handle_Geom2d_BSplineCurve",
         "Handle_Geom_BezierSurface", "Handle_Geom_BSplineSurface", "Handle_Geom_TrimmedCurve", "Handle_Geom2d_TrimmedCurve",
         "Handle_Geom_RectangularTrimmedSurface", "Handle_NCollection_BaseAllocator", "Draw_Interpretor",
         "BSplCLib_EvaluatorFunction", "BSplSLib_EvaluatorFunction", "AdvApprox_EvaluatorFunction", "AdvApp2Var_EvaluatorFunc2Var"];

    // Valid default values (see the header).
    private static readonly HashSet<string> ValidDefaults = new(StringComparer.Ordinal)
    {
        "gp_Pnt", "gp_Pnt2d", "gp_XYZ", "gp_XY", "gp_Vec", "gp_Vec2d", "gp_Dir", "gp_Dir2d", "gp_Ax1", "gp_Ax2", "gp_Ax3", "gp_Ax2d", "gp_Ax22d",
        "gp_Trsf", "gp_Trsf2d", "gp_GTrsf", "gp_GTrsf2d", "gp_Pln", "gp_Lin", "gp_Lin2d", "gp_Quaternion", "TopLoc_Location",
    };

    private static bool Valid(Type type) => ValidIn(type, true);

    // Validity before schema 10, without the valid default values and the sources they made.
    private static bool ValidBefore(Type type) => ValidIn(type, false);

    private static bool ValidIn(Type type, bool defaults)
    {
        Type t = type.IsByRef ? type.GetElementType()! : type;
        return !typeof(IDisposable).IsAssignableFrom(t) && !IsRaw(type) || IsFixture(t)
               || t == typeof(Utf8Symbol)
               || defaults && t.Namespace == "OCCT" && ValidDefaults.Contains(t.Name) && CanCreate(t)
               || Sources.TryGetValue(t, out Source? source) && source.Valid && (defaults || !source.Defaults);
    }

    private static object Fixture(string name, List<IDisposable> made)
    {
        switch (name)
        {
            case "TDF_Label" or "Handle_TDF_Attribute":
                Handle_TDF_Data data = Handle_TDF_Data.Create();
                made.Add(data);
                TDF_Label root = data.Root();
                made.Add(root);
                TDF_Label label = root.FindChild(1, true);
                if (name == "TDF_Label") return label;
                made.Add(label);
                Handle_TDataStd_Integer integer = Handle_TDataStd_Integer.Set(label, 1);
                made.Add(integer);
                return integer.AsTDF_Attribute();
            case "Handle_Standard_Type":
                return Handle_Standard_Transient.get_type_descriptor();
            case "Handle_Geom_Curve":
                var ax2 = new gp_Ax2();
                made.Add(ax2);
                Handle_Geom_Circle circle = Handle_Geom_Circle.Create(ax2, 10);
                made.Add(circle);
                return circle.AsGeom_Curve();
            case "Handle_Geom2d_Curve":
                var ax2d = new gp_Ax2d();
                made.Add(ax2d);
                Handle_Geom2d_Circle circle2d = Handle_Geom2d_Circle.Create(ax2d, 10);
                made.Add(circle2d);
                return circle2d.AsGeom2d_Curve();
            case "Handle_Geom_Surface":
                var ax3 = new gp_Ax3();
                made.Add(ax3);
                Handle_Geom_SphericalSurface sphere = Handle_Geom_SphericalSurface.Create(ax3, 10);
                made.Add(sphere);
                return sphere.AsGeom_Surface();
            case "Handle_Aspect_DisplayConnection":
                needsDisplayGc = true;
                return Handle_Aspect_DisplayConnection.Create(); // Linux: needs an X display, else Init throws.
            case "Handle_Geom_Axis2Placement":
                return Handle_Geom_Axis2Placement.Create(Keep(new gp_Ax2(), made));
            case "Handle_Geom_Line":
                return Handle_Geom_Line.Create(Keep(new gp_Ax1(), made));
            case "Handle_Geom_Circle":
                return Handle_Geom_Circle.Create(Keep(new gp_Ax2(), made), 10);
            case "Handle_Geom_BezierCurve":
                return Handle_Geom_BezierCurve.Create(Points(made));
            case "Handle_Geom_BSplineCurve": // Degree 2, three poles, knots 0 and 1 of multiplicity 3.
                return Handle_Geom_BSplineCurve.Create(Points(made), Reals(made, 0, 1), Integers(made, 3, 3), 2);
            case "Handle_Geom2d_BezierCurve":
                return Handle_Geom2d_BezierCurve.Create(Points2d(made));
            case "Handle_Geom2d_BSplineCurve":
                return Handle_Geom2d_BSplineCurve.Create(Points2d(made), Reals(made, 0, 1), Integers(made, 3, 3), 2);
            case "Handle_Geom_BezierSurface":
                return Handle_Geom_BezierSurface.Create(Net(made));
            case "Handle_Geom_BSplineSurface": // Bilinear, 2 x 2 poles.
                return Handle_Geom_BSplineSurface.Create(Net(made), Reals(made, 0, 1), Reals(made, 0, 1), Integers(made, 2, 2), Integers(made, 2, 2), 1, 1);
            // The bounds must differ (U1 == U2 throws: Geom_TrimmedCurve.cxx, Geom_RectangularTrimmedSurface.cxx), which the
            // synthesized 1.0 for every parameter never gives: the circle of radius 10 from 0 to 1, the sphere on [0, 1] x [-0.5, 0.5].
            case "Handle_Geom_TrimmedCurve":
                return Handle_Geom_TrimmedCurve.Create((Handle_Geom_Curve)Keep((IDisposable)Fixture("Handle_Geom_Curve", made), made), 0, 1);
            case "Handle_Geom2d_TrimmedCurve":
                return Handle_Geom2d_TrimmedCurve.Create((Handle_Geom2d_Curve)Keep((IDisposable)Fixture("Handle_Geom2d_Curve", made), made), 0, 1);
            case "Handle_Geom_RectangularTrimmedSurface":
                return Handle_Geom_RectangularTrimmedSurface.Create((Handle_Geom_Surface)Keep((IDisposable)Fixture("Handle_Geom_Surface", made), made), 0, 1, -0.5, 0.5);
            case "Handle_NCollection_BaseAllocator": // The shared allocator, alive until the process ends.
                return Handle_NCollection_BaseAllocator.CommonBaseAllocator();
            // Since schema 13: a managed constant function (D184), which no other object of these abstract classes could give.
            case "BSplCLib_EvaluatorFunction":
                return new BSplCurveEvaluator((int derivative, ReadOnlySpan<double> range, double t, out double result) => { result = derivative == 0 ? 1 : 0; return 0; });
            case "BSplSLib_EvaluatorFunction":
                return new BSplSurfaceEvaluator((int derivative, double u, double v, out double result) => { result = derivative == 0 ? 1 : 0; return 0; });
            case "AdvApprox_EvaluatorFunction":
                return new AdvApproxEvaluator((range, t, derivative, result) => { result.Fill(derivative == 0 ? 1 : 0); return 0; });
            case "AdvApp2Var_EvaluatorFunc2Var":
                return new AdvApp2VarEvaluator((u, v, favorIso, constant, parameters, du, dv, result) => { result.Fill(du + dv == 0 ? 1 : 0); return 0; });
            case "Draw_Interpretor": // Since schema 13, see the header.
                Draw_Interpretor interpreter = Draw.GetInterpretor();
                interpreter.Init();
                return interpreter;
        }
        var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        made.Add(builder);
        TopoDS_Shape box = builder.Shape();
        if (name == "TopoDS_Shape") return box;
        made.Add(box);
        if (name == "TopoDS_Solid") return TopoDSFunctions.Solid(box);
        TopAbs_ShapeEnum kind = name switch
        {
            "TopoDS_Shell" => TopAbs_ShapeEnum.TopAbs_SHELL, "TopoDS_Face" => TopAbs_ShapeEnum.TopAbs_FACE,
            "TopoDS_Wire" => TopAbs_ShapeEnum.TopAbs_WIRE, "TopoDS_Edge" => TopAbs_ShapeEnum.TopAbs_EDGE, _ => TopAbs_ShapeEnum.TopAbs_VERTEX,
        };
        var explorer = new TopExp_Explorer(box, kind);
        made.Add(explorer);
        TopoDS_Shape first = explorer.Current();
        made.Add(first);
        return name switch
        {
            "TopoDS_Shell" => TopoDSFunctions.Shell(first), "TopoDS_Face" => TopoDSFunctions.Face(first),
            "TopoDS_Wire" => TopoDSFunctions.Wire(first), "TopoDS_Edge" => TopoDSFunctions.Edge(first), _ => TopoDSFunctions.Vertex(first),
        };
    }

    private static T Keep<T>(T value, List<IDisposable> made) where T : IDisposable
    {
        made.Add(value);
        return value;
    }

    private static NCollection_Array1_gp_Pnt Points(List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt(1, 3), made);
        for (int i = 1; i <= 3; i++) poles.SetValue(i, Keep(new gp_Pnt(i, i * i, 0), made));
        return poles;
    }

    private static NCollection_Array1_gp_Pnt2d Points2d(List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt2d(1, 3), made);
        for (int i = 1; i <= 3; i++) poles.SetValue(i, Keep(new gp_Pnt2d(i, i * i), made));
        return poles;
    }

    private static NCollection_Array2_gp_Pnt Net(List<IDisposable> made)
    {
        var poles = Keep(new NCollection_Array2_gp_Pnt(1, 2, 1, 2), made);
        for (int i = 1; i <= 2; i++)
            for (int j = 1; j <= 2; j++)
                poles.SetValue(i, j, Keep(new gp_Pnt(i, j, i * j), made));
        return poles;
    }

    private static NCollection_Array1_double Reals(List<IDisposable> made, params double[] values)
    {
        var array = Keep(new NCollection_Array1_double(1, values.Length), made);
        for (int i = 0; i < values.Length; i++) array.SetValue(i + 1, values[i]);
        return array;
    }

    private static NCollection_Array1_int Integers(List<IDisposable> made, params int[] values)
    {
        var array = Keep(new NCollection_Array1_int(1, values.Length), made);
        for (int i = 0; i < values.Length; i++) array.SetValue(i + 1, values[i]);
        return array;
    }

    // See the prepared defaults in the header.
    private static IDisposable Default(Type type, List<IDisposable> made)
    {
        T Up<T>(IDisposable from, T upcast) where T : IDisposable
        {
            made.Add(from);
            UpcastFrom.AddOrUpdate(upcast, from);
            return upcast;
        }
        Handle_GeomAdaptor_Curve Curve() => Handle_GeomAdaptor_Curve.Create((Handle_Geom_Curve)Keep((IDisposable)Fixture("Handle_Geom_Curve", made), made));
        Handle_GeomAdaptor_Surface Surface() => Handle_GeomAdaptor_Surface.Create((Handle_Geom_Surface)Keep((IDisposable)Fixture("Handle_Geom_Surface", made), made));
        Handle_Geom2dAdaptor_Curve Curve2d() => Handle_Geom2dAdaptor_Curve.Create((Handle_Geom2d_Curve)Keep((IDisposable)Fixture("Handle_Geom2d_Curve", made), made));
        Handle_Adaptor3d_Curve AnyCurve() => (Handle_Adaptor3d_Curve)Keep(Default(typeof(Handle_Adaptor3d_Curve), made), made);
        Handle_Adaptor3d_Surface AnySurface() => (Handle_Adaptor3d_Surface)Keep(Default(typeof(Handle_Adaptor3d_Surface), made), made);
        Handle_Adaptor2d_Curve2d AnyCurve2d() => (Handle_Adaptor2d_Curve2d)Keep(Default(typeof(Handle_Adaptor2d_Curve2d), made), made);
        T Shape<T>(string name) => (T)(object)Keep((IDisposable)Fixture(name, made), made);
        switch (type.Name)
        {
            case "Handle_BRepAdaptor_Surface": return Handle_BRepAdaptor_Surface.Create(Shape<TopoDS_Face>("TopoDS_Face"));
            case "Handle_BRepAdaptor_Curve": return Handle_BRepAdaptor_Curve.Create(Shape<TopoDS_Edge>("TopoDS_Edge"));
            case "Handle_Adaptor3d_CurveOnSurface": return Handle_Adaptor3d_CurveOnSurface.Create(AnyCurve2d(), AnySurface());
            case "Handle_GeomAdaptor_SurfaceOfRevolution": return Handle_GeomAdaptor_SurfaceOfRevolution.Create(AnyCurve(), Keep(new gp_Ax1(), made));
            case "Handle_GeomAdaptor_SurfaceOfLinearExtrusion": return Handle_GeomAdaptor_SurfaceOfLinearExtrusion.Create(AnyCurve(), Keep(new gp_Dir(0, 0, 1), made));
            case "Handle_Adaptor2d_OffsetCurve": return Handle_Adaptor2d_OffsetCurve.Create(AnyCurve2d(), 1);
            case "Handle_BRepTopAdaptor_TopolTool":
                Handle_BRepAdaptor_Surface face = Handle_BRepAdaptor_Surface.Create(Shape<TopoDS_Face>("TopoDS_Face"));
                return Handle_BRepTopAdaptor_TopolTool.Create(Keep(Up(face, face.AsAdaptor3d_Surface()), made));
            case "Handle_Adaptor3d_TopolTool": return Handle_Adaptor3d_TopolTool.Create(AnySurface());
            case "Handle_IntTools_TopolTool": return Handle_IntTools_TopolTool.Create(AnySurface());
            case "Handle_Adaptor3d_IsoCurve": return Handle_Adaptor3d_IsoCurve.Create(AnySurface(), GeomAbs_IsoType.GeomAbs_IsoU, 0.5);
            case "Handle_GeomPlate_CurveConstraint": return Handle_GeomPlate_CurveConstraint.Create(AnyCurve(), 0);
            case "Handle_Prs3d_Drawer":
                Handle_Prs3d_Drawer drawer = Handle_Prs3d_Drawer.Create();
                drawer.SetupOwnDefaults();
                return drawer;
            case "Handle_Image_PixMap":
                Handle_Image_PixMap image = Handle_Image_PixMap.Create();
                image.InitZero(Image_Format.Image_Format_RGB, 2, 2);
                return image;
            case "Handle_GeomAdaptor_Curve": return Curve();
            case "Handle_GeomAdaptor_Surface": return Surface();
            case "Handle_Geom2dAdaptor_Curve": return Curve2d();
            case "Handle_Adaptor3d_Curve": Handle_GeomAdaptor_Curve curve = Curve(); return Up(curve, curve.AsAdaptor3d_Curve());
            case "Handle_Adaptor3d_Surface": Handle_GeomAdaptor_Surface surface = Surface(); return Up(surface, surface.AsAdaptor3d_Surface());
            case "Handle_Adaptor2d_Curve2d": Handle_Geom2dAdaptor_Curve curve2d = Curve2d(); return Up(curve2d, curve2d.AsAdaptor2d_Curve2d());
        }
        if (type.Name == "BRepGraph")
        {
            var graph = new BRepGraph();
            BRepGraphInc_Populate.Perform(graph, (TopoDS_Shape)Keep((IDisposable)Fixture("TopoDS_Shape", made), made), false);
            return graph;
        }
        if (type.GetMethod("AsTDF_Attribute", Type.EmptyTypes) is { } attribute)
        {
            var label = (TDF_Label)Keep((IDisposable)Fixture("TDF_Label", made), made);
            var added = (IDisposable)CreateDefault(type);
            using var upcast = (Handle_TDF_Attribute)attribute.Invoke(added, null)!;
            try { label.AddAttribute(upcast); } catch (Exception) { } // Then as before: an attribute on no label.
            return added;
        }
        return (IDisposable)CreateDefault(type);
    }

    private static object? Argument(ParameterInfo parameter, List<IDisposable> made) =>
        parameter.Name == "maximumBytes" && parameter.ParameterType == typeof(ulong) ? 1UL << 20
            : Variant > 0 && Varied(parameter, made) is { } varied ? varied : Synthesize(parameter.ParameterType, made);

    private static object? Synthesize(Type type, List<IDisposable> made)
    {
        Type t = type.IsByRef ? type.GetElementType()! : type;
        if (IsRaw(type)) return Raw(type);
        if (!type.IsByRef && FromScene(t) && SceneArgument(t, made) is { } fromScene) return fromScene; // Step 13.
        if (Variant > 0 && Varied(t, made) is { } varied) return varied;
        if (t == typeof(string)) return "occt";
        if (t == typeof(Utf8Symbol)) return Keep(Utf8Symbol.Intern("occt"), made);
        if (t == typeof(bool)) return true;
        if (t == typeof(char)) return 'a';
        if (t.IsEnum) return Enum.GetValues(t).GetValue(0);
        if (t.IsPrimitive) return Convert.ChangeType(1, t, System.Globalization.CultureInfo.InvariantCulture);
        var value = (IDisposable)(IsFixture(t) || Sources.ContainsKey(t) || IsReturned(t) ? Make(t, made) : CanCreate(t) ? Default(t, made) : Sized(t, made));
        made.Add(value);
        if (Variant > 0) Fill(value, made);
        return value;
    }

    private const string FailedForms = "failed-forms.txt";
    private const int PartSize = 400;

    // The step-2 forms that did not pass in this sweep (see the phases in the header), or null in the first phase.
    private static HashSet<string>? ReadFailedForms(string directory) =>
        File.Exists(Path.Combine(directory, FailedForms))
            ? new HashSet<string>(File.ReadAllLines(Path.Combine(directory, FailedForms)), StringComparer.Ordinal) : null;

    // Steps 1 and 2 only in the first phase (failed is null), all steps in the second.
    private static List<Target> Targets(HashSet<string>? failed, List<(int Round, string Type, string Key, string? From)>? returned = null, List<string[]>? retries = null,
                                        List<string[]>? workflows = null)
    {
        var targets = new List<Target>();
        ReturnedObjects.Clear();
        List<Type> types = [.. ProxyTypes()];
        BuildSources(types);
        SizedForms.Clear(); // What it found while the sources were incomplete; whether elements can be made also depends on the round (step 11).
        foreach (Type type in types)
        {
            bool handle = type.Name.StartsWith("Handle_", StringComparison.Ordinal);
            if (handle ? DefaultCreate(type) != null : type.GetConstructor(Type.EmptyTypes) != null)
                targets.Add(new Target(handle ? "handle" : "value", type, null, true));
        }
        foreach (Type type in types)
        {
            foreach (MethodBase form in Forms(type))
            {
                ParameterInfo[] parameters = form.GetParameters();
                if (parameters.Length > 0 && parameters.All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target(FormKind(form), type, form, false, parameters.All(p => Valid(p.ParameterType))));
            }
        }
        if (failed == null) return targets;
        // The first form valid without the valid default values (as before schema 10), else the first valid one; either
        // only if it passed in step 2 (since schema 11).
        List<Target> receivers = [.. targets.Where(x => !x.Phase1 && x.Strict && Usable(x.Key) && !failed.Contains(x.Key) && !AllocatorOnly(x.Member!)).GroupBy(x => x.Type)
            .Select(g => g.FirstOrDefault(x => x.Member!.GetParameters().All(p => ValidBefore(p.ParameterType))) ?? g.First())];
        IEnumerable<MethodInfo> Declared(Type type) => type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
            .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name)).OrderBy(m => m.ToString(), StringComparer.Ordinal);
        foreach (Target first in receivers)
            foreach (MethodInfo method in Declared(first.Type).Where(m => m.GetParameters().Length == 0))
                targets.Add(new Target("method", first.Type, method, false, true, first.Member));
        foreach (Target first in receivers)
            foreach (MethodInfo method in Declared(first.Type))
            {
                ParameterInfo[] parameters = method.GetParameters();
                if (parameters.Length > 0 && parameters.All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target("call", first.Type, method, false, parameters.All(p => Valid(p.ParameterType)), first.Member));
            }
        // Steps 5 and 6 last, so that the indices of the earlier steps stay comparable with earlier runs (new
        // fixtures add targets within steps 2 to 5).
        foreach (Type type in StaticTypes())
            foreach (MethodInfo method in StaticMembers(type))
            {
                ParameterInfo[] parameters = method.GetParameters();
                if (parameters.All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target("static", type, method, false, parameters.All(p => Valid(p.ParameterType))));
            }
        var withObject = new HashSet<Type>(receivers.Select(r => r.Type));
        foreach (Type type in types.Where(t => !withObject.Contains(t) && CanCreate(t)))
            foreach (MethodInfo method in Declared(type))
                if (method.GetParameters().All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target("default", type, method, false, false));
        withObject.UnionWith(types.Where(CanCreate));
        // A constructed handle is used here even if its Create did not pass in step 2: Graphic3d_TextureRoot::TexturesFolder
        // throws only on its first call in a process (it sets IsDefined before checking; Graphic3d_TextureRoot.cxx:40-83,
        // called by Graphic3d_Texture1D.cxx:42), so the step-2 Create of
        // Graphic3d_Texture1Dmanual failed while the handles upcast from it constructed in later children (cp97-03, 103 targets).
        bool Provided(Type t) => IsFixture(t) || Sources.TryGetValue(t, out Source? s) && !s.ArgumentOnly;
        void Source7(Type type)
        {
            bool valid = IsFixture(type) || Sources[type].Valid;
            string via = IsFixture(type) ? "fixture" : Sources[type].Via;
            foreach (MethodInfo method in Declared(type))
            {
                ParameterInfo[] parameters = method.GetParameters();
                if (parameters.All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target("source", type, method, false, valid && parameters.All(p => Valid(p.ParameterType)), null, via, !valid));
            }
        }
        foreach (Type type in types.Where(t => !withObject.Contains(t) && Provided(t)))
            Source7(type);
        withObject.UnionWith(types.Where(Provided));
        var madeTypes = new List<Type>();
        foreach (Type type in types.Where(t => !withObject.Contains(t)))
        {
            MethodBase? form = Forms(type)
                .FirstOrDefault(f => f.GetParameters() is { Length: > 0 } p && p.All(x => x.ParameterType != type && Synthesizable(x.ParameterType))
                                     && FormKey(type, f) is { } key && Usable(key) && !failed.Contains(key));
            if (form == null) continue;
            madeTypes.Add(type);
            foreach (MethodInfo method in Declared(type))
                if (method.GetParameters().All(p => Synthesizable(p.ParameterType)))
                    targets.Add(new Target("made", type, method, false, false, form));
        }
        withObject.UnionWith(madeTypes);
        // Whether what a constructed argument is made from passed step 2 (a fixture or a default object counts).
        bool Passing(Type t) => !Sources.TryGetValue(t, out Source? s) || (s.Form != null
            ? (s.Forms ?? [s.Form]).Any(f => !failed.Contains(FormKey(t, f))) : Passing(s.From!));
        foreach (Type type in types.Where(t => !withObject.Contains(t) && Sources.TryGetValue(t, out Source? s) && s.ArgumentOnly && Passing(t)))
        {
            Source7(type);
            withObject.Add(type);
        }
        targets.AddRange(OwnTargets(types));
        targets.AddRange(RawTargets(types, [.. targets]));
        ReturnedTargets(types, withObject, targets, returned ?? []);
        RetryTargets(targets, retries ?? []);
        WorkflowTargets(targets, workflows ?? []);
        return targets;
    }

    // Step 11 (see the header): appends the rounds written so far, then sets the open types.
    private static void ReturnedTargets(List<Type> types, HashSet<Type> withObject, List<Target> targets, List<(int Round, string Type, string Key, string? From)> returned)
    {
        var byName = types.ToDictionary(t => t.FullName!, StringComparer.Ordinal);
        var known = new Dictionary<string, Target>(StringComparer.Ordinal);
        foreach (Target target in targets) known.TryAdd(target.Key, target);
        var members = new HashSet<(Type, MethodBase)>(targets.Where(t => t.Member != null).Select(t => (t.Type, t.Member!)));
        Dictionary<Type, Target> like = targets.Where(x => x.Kind is "method" or "call" or "default" or "source" or "made").GroupBy(x => x.Type).ToDictionary(g => g.Key, g => g.First());
        bool Possible(MethodBase member) => member.GetParameters().All(x => IsRaw(x.ParameterType) || Synthesizable(x.ParameterType));
        IEnumerable<MethodInfo> Declared(Type type) => type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
            .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name)).OrderBy(m => m.ToString(), StringComparer.Ordinal);
        foreach (var group in returned.GroupBy(r => r.Round).OrderBy(g => g.Key))
        {
            int round = group.Key;
            var added = new Dictionary<Type, Target>(); // Added to like together: a derived class's own object is one of an earlier round.
            foreach ((_, string name, string key, string? from) in group)
            {
                Type type = byName[name];
                Target? source = from switch { FromSpecial => null, FromReceiver => like[byName[key]], _ => known[key] };
                MethodInfo? cast = from is null or FromSpecial or FromReceiver ? null : type.GetMethod("DownCast", BindingFlags.Public | BindingFlags.Static, [byName[from]])!;
                ReturnedObjects[type] = new ReturnedObject(source, cast, round, from == FromReceiver);
                withObject.Add(type);
                string via = from is FromSpecial or FromReceiver ? from + " " + key : known[key].Key + (cast == null ? "" : " cast");
                added[type] = new Target("returned", type, null, false, false, null, via.Replace("OCCT.", "", StringComparison.Ordinal), true, round);
            }
            foreach ((Type type, Target target) in added) like[type] = target;
            SizedForms.Clear();
            void Add(Target target)
            {
                if (!members.Add((target.Type, target.Member!))) return;
                targets.Add(target with { Strict = false, Round = round });
                known.TryAdd(target.Key, targets[^1]);
            }
            foreach (Type type in types)
                foreach (MethodBase form in Forms(type).Where(m => m.GetParameters().Length > 0 && Possible(m)))
                    Add(new Target(FormKind(form), type, form, false));
            foreach (Type type in StaticTypes())
                foreach (MethodInfo method in StaticMembers(type).Where(Possible))
                    Add(new Target("static", type, method, false));
            foreach (Type type in types.Where(like.ContainsKey))
                foreach (MethodInfo method in Declared(type).Where(Possible))
                    Add(like[type] with { Kind = like[type].Kind == "method" ? "call" : like[type].Kind, Member = method });
        }
        Receivers = like;
        OpenTypes.Clear();
        OpenBases.Clear();
        OpenTypes.UnionWith(types.Where(t => !withObject.Contains(t) && !t.Name.StartsWith("Native", StringComparison.Ordinal)));
        foreach (Type type in OpenTypes.Where(t => t.Name.StartsWith("Handle_", StringComparison.Ordinal))) OpenBases.UnionWith(Bases(type));
    }

    // The parent's choice for the next round (see the header), from what the passed targets returned ("type" or "type|dynamic name").
    private static List<string> PickReturned(List<Target> targets, IReadOnlyDictionary<int, string> returns, int round)
    {
        var first = new Dictionary<string, int>(StringComparer.Ordinal); // The proxy type's or, for a cast, "dynamic name|proxy type"'s target.
        var casts = new Dictionary<string, List<(int Index, string From)>>(StringComparer.Ordinal);
        int Rank(int i) => targets[i].Strict ? i : i + targets.Count;
        // Not a target that runs alone: what it returns may come from a zeroed block, or from memory it changed past its storage.
        foreach ((int index, string text) in returns.Where(r => !Alone(targets[r.Key])).OrderBy(r => Rank(r.Key)))
        {
            string[] parts = text.Split('|');
            first.TryAdd(parts[0], index);
            if (parts.Length == 1) continue;
            string handle = "OCCT.Handle_" + parts[1];
            if (handle == parts[0]) continue;
            if (!casts.TryGetValue(handle, out var list)) casts[handle] = list = [];
            if (list.All(x => x.From != parts[0])) list.Add((index, parts[0]));
        }
        var lines = new List<string>();
        foreach (Type type in OpenTypes.OrderBy(t => t.FullName, StringComparer.Ordinal))
        {
            string prefix = round.ToString(System.Globalization.CultureInfo.InvariantCulture) + "\t" + type.FullName + "\t";
            if (first.TryGetValue(type.FullName!, out int index)) lines.Add(prefix + targets[index].Key);
            else if (casts.TryGetValue(type.FullName!, out var list)
                     && list.FirstOrDefault(c => type.GetMethods(BindingFlags.Public | BindingFlags.Static)
                            .Any(m => m.Name == "DownCast" && m.GetParameters() is [{ } p] && p.ParameterType.FullName == c.From)) is { From: not null } cast)
                lines.Add(prefix + targets[cast.Index].Key + "\t" + cast.From);
            else if (SpecialTypes.Contains(type.Name)) lines.Add(prefix + "-\t" + FromSpecial);
            else if (Receivers.Where(r => r.Key.IsSubclassOf(type)).OrderBy(r => Array.IndexOf((string[])["method", "call", "default", "source", "made", "returned"], r.Value.Kind))
                         .ThenBy(r => r.Key.FullName, StringComparer.Ordinal).Select(r => r.Key.FullName).FirstOrDefault() is { } derived)
                lines.Add(prefix + derived + "\t" + FromReceiver);
        }
        return lines;
    }

    // Step 10 (see the header): the forms and methods left out above only because of raw arguments. An instance method is called on
    // the object on which the earlier steps called the type's other methods.
    private static IEnumerable<Target> RawTargets(List<Type> types, List<Target> earlier)
    {
        bool Takes(MethodBase member) => member.GetParameters() is { } p && p.Any(x => IsRaw(x.ParameterType))
                                         && p.All(x => IsRaw(x.ParameterType) || Synthesizable(x.ParameterType));
        foreach (Type type in types)
            foreach (MethodBase form in Forms(type).Where(Takes))
                yield return new Target(FormKind(form), type, form, false, false);
        foreach (Type type in StaticTypes())
            foreach (MethodInfo method in StaticMembers(type).Where(Takes))
                yield return new Target("static", type, method, false, false);
        var like = earlier.Where(x => x.Kind is "method" or "call" or "default" or "source" or "made").GroupBy(x => x.Type).ToDictionary(g => g.Key, g => g.First());
        foreach (Type type in types.Where(like.ContainsKey))
            foreach (MethodInfo method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                         .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name) && Takes(m)).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                yield return like[type] with { Kind = like[type].Kind == "method" ? "call" : like[type].Kind, Member = method, Strict = false };
    }

    // Step 9 (see the header): one target per pair or protocol, keyed by its first member.
    private static readonly Dictionary<string, string> OwnRelease = new(StringComparer.Ordinal)
    {
        ["AllocateRaw"] = "ReleaseRaw", ["AllocateRawArray"] = "ReleaseRawArray", ["PlaceRaw"] = "ReleasePlacedRaw",
        ["AllocateRawWithAllocator"] = "ReleaseRawWithAllocator",
    };

    private static MethodInfo? OwnMember(Type type, string name) =>
        type.GetMethod(name, BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly);

    private static IEnumerable<Target> OwnTargets(List<Type> types)
    {
        List<Type> handles = [.. types.Where(t => t.Name.StartsWith("Handle_", StringComparison.Ordinal))];
        Dictionary<string, Type> byName = handles.ToDictionary(t => t.Name, StringComparer.Ordinal);
        var derived = new Dictionary<Type, List<Type>>(); // A handle type and the handle types that can enter a manual lifetime and derive from it.
        foreach (Type handle in handles.Where(t => t.GetMethod("BeginManualLifetime", Type.EmptyTypes) != null))
            foreach (Type b in Bases(handle))
            {
                if (!derived.TryGetValue(b, out var list)) derived[b] = list = [];
                list.Add(handle);
            }
        foreach (Type type in ModuleTypes().Where(t => t.IsAbstract && t.IsSealed))
        {
            if (type.Name.EndsWith("Allocation", StringComparison.Ordinal))
            {
                foreach ((string allocate, string release) in OwnRelease)
                    if (OwnMember(type, allocate) is { } member && OwnMember(type, release) != null && (allocate != "PlaceRaw" || OwnMember(type, "AllocateRaw") != null))
                        yield return new Target("own", type, member, false);
            }
            else if (type.Name.EndsWith("ReferenceOperations", StringComparison.Ordinal) && OwnMember(type, "IncrementRefCounter") is { } increment
                     && byName.TryGetValue("Handle_" + type.Name[..^"ReferenceOperations".Length], out Type? self))
            {
                List<Type> candidates = [self, .. derived.GetValueOrDefault(self) ?? []];
                candidates.RemoveAll(t => t.GetMethod("BeginManualLifetime", Type.EmptyTypes) == null);
                (Type Handle, MethodBase Form, bool Valid)? pick = null;
                foreach (Type handle in candidates)
                    if (pick == null && ExactForm(handle, true) is { } form)
                        pick = (handle, form, true);
                // Else the form with the fewest arguments that are not valid (cp97 smoke test: the first derived type's form with
                // two default proxies ended the process, as its step-2 target does), the own type first on a tie.
                pick ??= candidates.Select(h => ExactForm(h, false) is { } f ? (h, f, false) : ((Type, MethodBase, bool)?)null).OfType<(Type, MethodBase, bool)>()
                    .OrderBy(c => c.Item2.GetParameters().Count(p => !Valid(p.ParameterType))).Select(c => ((Type, MethodBase, bool)?)c).FirstOrDefault();
                if (pick is { } p)
                    yield return new Target("own", type, increment, false, p.Valid, p.Form, p.Handle.Name, !p.Valid);
            }
            else if (type.Name.EndsWith("MemoryOperations", StringComparison.Ordinal)
                     && byName.TryGetValue("Handle_" + type.Name[..^"MemoryOperations".Length], out Type? allocator)
                     && allocator.GetMethod("BeginAllocatorStorage", Type.EmptyTypes) != null)
            {
                MethodBase? form = DefaultCreate(allocator)
                    ?? allocator.GetMethods(BindingFlags.Public | BindingFlags.Static)
                        .Where(m => m.Name != "Create" && m.ReturnType == allocator && m.GetParameters().Length == 0).OrderBy(m => m.Name, StringComparer.Ordinal).FirstOrDefault()
                    ?? allocator.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, [typeof(ulong)]);
                if (form == null) continue;
                foreach (string name in (string[])["Allocate", "AllocateOptimal"])
                    if (OwnMember(type, name) is { } member && OwnMember(type, "Free") != null)
                        yield return new Target("own", type, member, false, true, form, allocator.Name);
            }
        }
    }

    // A form that makes an object of exactly this handle type, as BeginManualLifetime requires: a Create without arguments, else
    // the first Create whose arguments are all valid or, if not valid, all synthesizable.
    private static MethodBase? ExactForm(Type handle, bool valid) =>
        DefaultCreate(handle) ?? handle.GetMethods(BindingFlags.Public | BindingFlags.Static)
            .Where(m => m.Name == "Create" && m.ReturnType == handle && m.GetParameters().Length > 0 && Usable("create|" + handle.FullName + "|" + Form(m))
                        && m.GetParameters().All(p => Synthesizable(p.ParameterType) && (!valid || Valid(p.ParameterType))))
            .OrderBy(m => m.ToString(), StringComparer.Ordinal).FirstOrDefault();

    // Step 9's target. Each storage, lifetime and lease is also kept in made, so that Run releases what a fault left.
    private static void Own(Target target, List<IDisposable> made)
    {
        object? Call(string name, params object?[] arguments)
        {
            object? result = OwnMember(target.Type, name)!.Invoke(null, arguments);
            if (result is IDisposable disposable) made.Add(disposable);
            return result;
        }
        IDisposable Receiver(bool allocator)
        {
            try
            {
                MethodBase form = target.Receiver!;
                // An allocator's only argument is NCollection_AlignedAllocator's alignment (see the header).
                var receiver = (IDisposable)(allocator && form.GetParameters().Length == 1 ? form.Invoke(null, [16UL])! : Construct(form, made));
                made.Add(receiver);
                return receiver;
            }
            catch (Exception failure)
            {
                throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
            }
        }
        object Begin(IDisposable owner, string name)
        {
            try
            {
                var begun = (IDisposable)owner.GetType().GetMethod(name, Type.EmptyTypes)!.Invoke(owner, null)!;
                made.Add(begun);
                return begun;
            }
            catch (Exception failure)
            {
                throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
            }
        }
        switch (target.Member!.Name)
        {
            case "AllocateRaw":
                Call("ReleaseRaw", Call("AllocateRaw", 64UL));
                break;
            case "AllocateRawArray":
                Call("ReleaseRawArray", Call("AllocateRawArray", 32UL));
                break;
            case "PlaceRaw":
                object? parent = Call("AllocateRaw", 64UL);
                Call("ReleasePlacedRaw", Call("PlaceRaw", 16UL, parent, 8UL));
                Call("ReleaseRaw", parent);
                break;
            case "AllocateRawWithAllocator":
                object incLease = Begin(Keep(Handle_NCollection_IncAllocator.Create(), made), "BeginAllocatorStorage");
                Call("ReleaseRawWithAllocator", Call("AllocateRawWithAllocator", 48UL, incLease), incLease);
                break;
            case "IncrementRefCounter":
                object lifetime = Begin(Receiver(false), "BeginManualLifetime");
                Call("IncrementRefCounter", lifetime);
                Call("DecrementRefCounter", lifetime);
                Call("Delete", lifetime);
                break;
            default: // Allocate, AllocateOptimal.
                object lease = Begin(Receiver(true), "BeginAllocatorStorage");
                Call("Free", lease, Call(target.Member.Name, lease, 48UL));
                break;
        }
    }

    private static string? Run(Target target)
    {
        var made = new List<IDisposable>();
        string? returns = null;
        int owner = -1; // The receiver's index in made.
        IDisposable? output = null;
        try
        {
            switch (target.Kind)
            {
                case "value":
                case "handle":
                    var disposable = (IDisposable)CreateDefault(target.Type);
                    disposable.Dispose();
                    disposable.Dispose();
                    Abandon(target.Type); // Again, released by the finalizer thread instead of Dispose.
                    GC.Collect();
                    GC.WaitForPendingFinalizers();
                    break;
                case "ctor":
                case "create":
                    IDisposable constructed = Construct(target.Member!, made);
                    made.Add(constructed);
                    returns = Returns(constructed);
                    break;
                case "default":
                    IDisposable empty;
                    try
                    {
                        empty = Default(target.Type, made);
                        if (empty is Draw_Interpretor interpreter) interpreter.Init();
                    }
                    catch (Exception failure)
                    {
                        throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
                    }
                    made.Add(empty);
                    owner = made.Count - 1;
                    object?[] inputs = [.. target.Member!.GetParameters().Select(p => Argument(p, made))];
                    if (target.Member.Invoke(empty, inputs) is IDisposable returned) made.Add(output = returned);
                    returns = Returns(output);
                    break;
                case "source":
                case "returned":
                    IDisposable made7;
                    try
                    {
                        made7 = (IDisposable)Make(target.Type, made);
                    }
                    catch (Exception failure)
                    {
                        throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
                    }
                    made.Add(made7);
                    owner = made.Count - 1;
                    object?[] given = [.. target.Member!.GetParameters().Select(p => Argument(p, made))];
                    if (target.Member.Invoke(made7, given) is IDisposable got) made.Add(output = got);
                    returns = Returns(output);
                    break;
                case "static":
                    object?[] values = [.. target.Member!.GetParameters().Select(p => Argument(p, made))];
                    if (target.Member.Invoke(null, values) is IDisposable value)
                    {
                        made.Add(value);
                        returns = Returns(value);
                    }
                    break;
                case "own":
                    Own(target, made);
                    break;
                case "retry":
                    if (Again(target, made, ref owner) is IDisposable again) made.Add(output = again);
                    returns = Returns(output);
                    break;
                case "workflow":
                    if (RunWorkflow(target, made, ref owner) is IDisposable done) made.Add(output = done);
                    returns = Returns(output);
                    break;
                default:
                    IDisposable receiver;
                    try
                    {
                        receiver = Construct(target.Receiver!, made);
                    }
                    catch (Exception failure)
                    {
                        // The receiver is step 2's target; its exception is not this method's.
                        throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
                    }
                    made.Add(receiver);
                    owner = made.Count - 1;
                    object?[] arguments = [.. target.Member!.GetParameters().Select(p => Argument(p, made))];
                    if (target.Member.Invoke(receiver, arguments) is IDisposable result) made.Add(output = result);
                    returns = Returns(output);
                    break;
            }
        }
        finally
        {
            // The result, then the receiver, then the arguments and what the receiver was made from (each in reverse
            // order of creation): a receiver that keeps an argument (a collection its item) releases it while what the
            // argument was made from is still alive. A Graphic3d_Group keeps its structure only as a raw pointer
            // (Graphic3d_Group.hxx:323) and reads it in its destructor (Graphic3d_Group.cxx:43-90); released with its
            // structure gone, a default sequence's Append and Prepend of a constructed group read freed memory (c75-09).
            // A receiver made by an upcast is released with the handles it was upcast from, which own the same object:
            // otherwise the object outlived the arguments. OpenGl_Structure (upcast to Graphic3d_CStructure) keeps the
            // group that NewGroup made for the structure argument, and released after that structure, the group's
            // destructor read it (Graphic3d_Group.cxx:43-76; c75-11: 1 of 10 reruns of that child's range ended there).
            // Join any BVH_BuildThread started by Run() before disposing the thread, its BVH_BuildTool delegate,
            // and its BVH_BuildQueue; otherwise the background pthread dereferences freed objects (lc39-06, part-252946).
            if (owner >= 0 && made[owner] is Handle_BVH_BuildThread bvhThread && target.Member?.Name == "Run")
                try { if (!bvhThread.IsNull()) bvhThread.Wait(); } catch (Exception) { }
            // Break OCCT's strong-handle cycle (OpenGl_GraphicDriver::myMapOfView -> OpenGl_View ->
            // Graphic3d_StructureManager -> OpenGl_GraphicDriver) before disposing views, and flag targets that
            // opened a display connection so Child() finalizes BorrowedDependents.Hold(view, viewer.Share())
            // before Xwayland hits MaxClients (lc39-04: 37386/58564).
            if (target.Kind != "workflow")
                for (int i = made.Count - 1; i >= 0; i--)
                {
                    if (made[i] is Handle_V3d_View v3dView)
                    {
                        needsDisplayGc = true;
                        try { if (!v3dView.IsNull()) v3dView.Remove(); } catch (Exception) { }
                    }
                    else if (made[i] is Handle_ViewerTest_V3dView vtView)
                    {
                        needsDisplayGc = true;
                        try { if (!vtView.IsNull()) vtView.Remove(); } catch (Exception) { }
                    }
                    else if (made[i] is Handle_Aspect_DisplayConnection)
                    {
                        needsDisplayGc = true;
                    }
                }
            output?.Dispose();
            if (owner >= 0)
                for (object? held = made[owner]; held != null; held = UpcastFrom.TryGetValue(held, out IDisposable? from) ? from : null)
                    ((IDisposable)held).Dispose();
            for (int i = made.Count - 1; i >= 0; i--) made[i].Dispose(); // Dispose is idempotent: for the two above it does nothing again.
        }
        return returns;
    }

    // Not valid only because of sized arrays: every other argument is valid.
    private static bool ArraysOnly(Target target) =>
        target.Member!.GetParameters() is { } p && p.Any(x => IsSized(x.ParameterType)) && p.All(x => IsSized(x.ParameterType) || Valid(x.ParameterType));

    private sealed class ReceiverException(Exception inner) : Exception(inner.Message, inner);

    private static IDisposable Construct(MethodBase form, List<IDisposable> made)
    {
        object?[] arguments = [.. form.GetParameters().Select(p => Argument(p, made))];
        return (IDisposable)(form is ConstructorInfo constructor ? constructor.Invoke(arguments) : form.Invoke(null, arguments)!);
    }

    private static bool needsDisplayGc;

    // Child: one line before and one after each target, flushed, so the parent can name a crash. A target run
    // again alone (args[3]) has already ended a sweep child, so what it reaches is not member evidence: its member
    // trace is not recorded. Such a target can also corrupt memory and still return: in c75-04, the first alone
    // run of IntTools_Context.SurfaceAdaptor on a default object passed and decremented the first byte of a binding
    // ID that the trace had already recorded ("b_" became "a_"), and the second ended the process.
    internal static int Child(string[] args)
    {
        OcctRuntime.Initialize();
        string home = Environment.CurrentDirectory;
        string sweep = Path.GetDirectoryName(Path.GetFullPath(args[1]))!;
        Failed = ReadFailedForms(sweep);
        List<Target> targets = Targets(Failed, ReadReturned(sweep), ReadRetries(sweep), ReadWorkflows(sweep));
        int start = int.Parse(args[2], System.Globalization.CultureInfo.InvariantCulture);
        int end = args.Length >= 4 ? start + int.Parse(args[3], System.Globalization.CultureInfo.InvariantCulture) : targets.Count;
        try { Handle_Graphic3d_TextureRoot.TexturesFolder(); } catch (Exception) { } // See the header; only its first call throws.
        using var log = new StreamWriter(args[1], append: true) { AutoFlush = true };
        bool alone = args.Length == 4, draw = false;
        string trace = Path.Combine(Path.GetDirectoryName(args[1])!, $"trace-{start}.txt");
        // Saved after every target (each new ID once per child), so that a later target ending the process keeps what the
        // earlier ones ran: with saves every 250 targets, 318 of cp95-16's 8220 children had left a trace.
        var written = new HashSet<string>(StringComparer.Ordinal);
        void Save()
        {
            if (alone) return;
            string[] fresh = [.. OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries).Where(written.Add)];
            if (fresh.Length > 0) File.AppendAllText(trace, string.Join('\n', fresh) + "\n");
        }
        if (!alone) OCCTFoundation.OcctWrapperBeginMemberTrace();
        for (int index = start; index < end; index++)
        {
            if (index != start && Alone(targets[index]) || index == start + 1 && Alone(targets[start]))
            {
                log.WriteLine(JsonSerializer.Serialize(new { index, state = "yield" })); // The parent starts a new child here.
                Save();
                return QuickExit(log);
            }
            Target target = targets[index];
            if (!draw && target.Type.Assembly == typeof(Draw_Interpretor).Assembly)
            {
                draw = true;
                Draw.GetInterpretor().Init();
                XSDRAW.LoadSession();
            }
            if (Environment.CurrentDirectory != home) Environment.CurrentDirectory = home; // An earlier target may have changed it.
            log.WriteLine(JsonSerializer.Serialize(new { index, key = target.Key, state = "start" }));
            string state = "passed";
            string? error = null, returns = null;
            needsDisplayGc = false;
            try
            {
                returns = Run(target);
            }
            catch (Exception failure)
            {
                Exception inner = failure is TargetInvocationException { InnerException: { } cause } ? cause : failure;
                state = inner is ReceiverException ? "receiver_exception" : "exception";
                inner = inner is ReceiverException { InnerException: { } original } ? original : inner;
                error = inner.GetType().FullName + ": " + inner.Message;
            }
            if (needsDisplayGc)
            {
                GC.Collect();
                GC.WaitForPendingFinalizers();
                GC.Collect();
                GC.WaitForPendingFinalizers();
            }
            Save();
            if (!alone) OCCTFoundation.OcctWrapperBeginMemberTrace();
            log.WriteLine(returns == null ? JsonSerializer.Serialize(new { index, key = target.Key, state, error })
                                          : JsonSerializer.Serialize(new { index, key = target.Key, state, error, returns }));
        }
        Save();
        if (!alone) log.WriteLine(JsonSerializer.Serialize(new { index = end, state = "done" }));
        return QuickExit(log);
    }

    // A child ends without running native exit-time destructors: the state OCCT's process-wide statics are left in
    // by thousands of unrelated targets is not any member's, and destroying it can fault with no target to name
    // (cp95-03, cp95-04: Draw harness viewer statics, 0xC000041D at exit after several ViewerTest targets, each fine
    // alone). Exit-time destruction is therefore outside the sweep; the consumer's own process still exits normally.
    private static int QuickExit(StreamWriter log)
    {
        log.Flush();
        log.Dispose();
        if (OperatingSystem.IsWindows()) TerminateProcess(GetCurrentProcess(), 0);
        else if (OperatingSystem.IsLinux()) LinuxExit(0);
        else if (OperatingSystem.IsMacOS()) MacExit(0);
        return 0; // Not reached on a supported platform.
    }

    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern nint GetCurrentProcess();

    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern bool TerminateProcess(nint process, uint exitCode);

    [System.Runtime.InteropServices.DllImport("libc.so.6", EntryPoint = "_exit")]
    private static extern void LinuxExit(int status);

    [System.Runtime.InteropServices.DllImport("/usr/lib/libSystem.B.dylib", EntryPoint = "_exit")]
    private static extern void MacExit(int status);

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static void Abandon(Type type) => _ = CreateDefault(type);

    private static readonly List<string> childBindings = [];

    // Binding IDs the sweep's children ran, for the case's runtime attribution.
    internal static string[] TakeChildBindings()
    {
        string[] taken = [.. childBindings.Distinct(StringComparer.Ordinal)];
        childBindings.Clear();
        return taken;
    }

    private static void Sweep(string directory)
    {
        Directory.CreateDirectory(directory);
        string sweepLog = Path.Combine(directory, "sweep.jsonl");
        if (File.Exists(sweepLog)) throw new IOException("Use a fresh sweep directory.");
        List<Target> targets = Targets(null); // Steps 1 and 2; the rest once they are done (see the phases in the header).
        int total = targets.Count, formsEnd = total;
        var outcomes = new System.Collections.Concurrent.ConcurrentDictionary<int, (string State, string? Error)>();
        var faults = new List<(Target Target, string State, int? ExitCode, int ChildStart, string Alone, int Index)>();
        var returnTypes = new System.Collections.Concurrent.ConcurrentDictionary<int, string>(); // Step 11.
        int children = 0;
        (int ExitCode, string? Stopped) RunChild(string childLog, string home, int from, int count, bool alone)
        {
            if (Interlocked.Increment(ref children) > 150000) throw new InvalidOperationException("Too many sweep restarts.");
            var info = new ProcessStartInfo(Environment.ProcessPath!)
            {
                UseShellExecute = false, RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
                WorkingDirectory = home,
            };
            if (Path.GetFileNameWithoutExtension(Environment.ProcessPath!).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
                info.ArgumentList.Add(Assembly.GetEntryAssembly()!.Location); // Started as "dotnet Production.Consumer.dll".
            info.ArgumentList.Add(Mode);
            info.ArgumentList.Add(childLog);
            info.ArgumentList.Add(from.ToString(System.Globalization.CultureInfo.InvariantCulture));
            info.ArgumentList.Add(count.ToString(System.Globalization.CultureInfo.InvariantCulture));
            if (!alone) info.ArgumentList.Add("part");
            using var child = Process.Start(info)!;
            child.StandardInput.Close(); // A member that reads the console gets end of input.
            child.OutputDataReceived += (_, _) => { };
            child.ErrorDataReceived += (_, _) => { };
            child.BeginOutputReadLine();
            child.BeginErrorReadLine();
            long seen = -1;
            var quiet = Stopwatch.StartNew();
            var poll = Stopwatch.StartNew();
            while (!child.WaitForExit(1000))
            {
                // The child was suspended with the host, and the stopwatch counted the sleep: not the child's silence.
                // cp102-01 and c80-01: after a sleep of 90 minutes every running child was stopped as hung, all of
                // them still starting, and the sweep ended with "outside a target".
                if (poll.Elapsed > Suspended) quiet.Restart();
                poll.Restart();
                long length = new FileInfo(childLog).Exists ? new FileInfo(childLog).Length : 0;
                if (length != seen) { seen = length; quiet.Restart(); }
                child.Refresh();
                bool large = false;
                try { large = child.WorkingSet64 > MemoryLimit; } catch (InvalidOperationException) { } // Ended meanwhile.
                // A target that keeps allocating is stopped like one that hangs, before the system runs out of
                // memory and ends the matrix (lc31-04: BRepGraph_Tool_Shell.IsClosed on an empty graph, 15 GiB on Linux).
                // It is not run again alone, as a hang is not.
                if (large || quiet.Elapsed > Silence) { child.Kill(entireProcessTree: true); child.WaitForExit(); return (child.ExitCode, large ? "memory_limit" : "hung"); }
            }
            return (child.ExitCode, null);
        }
        void Part(int from, int to)
        {
            // A new working directory for the range: a target can only meet files of earlier ones of the same range.
            string log = Path.Combine(directory, $"part-{from:D6}.jsonl"), aloneLog = Path.Combine(directory, $"alone-{from:D6}.jsonl");
            string home = Path.Combine(directory, "cwd", from.ToString("D6", System.Globalization.CultureInfo.InvariantCulture));
            Directory.CreateDirectory(home);
            int start = from;
            while (start < to)
            {
                (int exitCode, string? stopped) = RunChild(log, home, start, to - start, false);
                bool hung = stopped != null;
                int? lastStart = null, yieldAt = null, lastEnded = null;
                bool done = false;
                foreach (string line in File.ReadLines(log))
                {
                    using JsonDocument row = JsonDocument.Parse(line);
                    JsonElement r = row.RootElement;
                    string state = r.GetProperty("state").GetString()!;
                    yieldAt = null;
                    int index = r.GetProperty("index").GetInt32();
                    if (state == "done") { done = index == to; continue; }
                    if (state == "yield") { yieldAt = index; continue; }
                    if (state == "start") { lastStart = index; continue; }
                    outcomes[index] = (state, r.TryGetProperty("error", out JsonElement e) && e.ValueKind == JsonValueKind.String ? e.GetString() : null);
                    if (state == "passed" && r.TryGetProperty("returns", out JsonElement kind) && kind.GetString() is { } text) returnTypes[index] = text;
                    lastEnded = index;
                    if (lastStart == index) lastStart = null;
                }
                if (done) return;
                if (yieldAt is int next && !hung && exitCode == 0) { start = next; continue; }
                // A target run alone that returned, after which its child ended before yielding: nothing else ran in that
                // child, so the fault is the target's. BSplCLib::BuildBoor writes its poles at every second double from
                // the single synthesized double reference (BSplCLib.cxx: poles += 2 * Dimension), here 16 bytes past a boxed
                // double, over the next managed object, and the child faulted at a later garbage collection (cp96-05). It may also
                // fault while it exits, after the yield (BSplSLib::BuildCache with arrays of three, trial f21u).
                bool afterReturn = !hung && exitCode != 0 && lastStart == null && (yieldAt == null || yieldAt == start + 1) && lastEnded == start && Alone(targets[start]);
                if (!afterReturn && (lastStart is not int open || outcomes.ContainsKey(open)))
                    throw new InvalidOperationException($"The sweep child ended (exit code {exitCode}) outside a target.");
                int failedAt = afterReturn ? start : lastStart!.Value;
                // Step 13 has members that write outside their arrays without a fault of their own: an earlier one of this child may have damaged the
                // heap (wf-smoke-13: Convert_CompPolynomialToPoles.Knots, C0000374, which always runs alone). Again, as the first of a new child.
                if (!hung && failedAt != start && targets[failedAt].Kind == "workflow") { start = failedAt; continue; }
                string fault = stopped ?? "process_ended";
                outcomes[failedAt] = (fault, hung ? null : afterReturn ? $"exit code {exitCode} after the target returned" : $"exit code {exitCode}");
                // Again alone: a fault caused by an earlier target of the same child does not recur. A fault of
                // undefined behaviour may not recur every time either (BRepCheck_Edge reading a solid), so up to 20 tries.
                string alone = hung ? "not_rerun_" + stopped : start == failedAt ? "first_in_child" : targets[failedAt].Retry != null ? "retry_not_rerun" : "not_reproduced";
                for (int attempt = 0; alone == "not_reproduced" && attempt < 20; attempt++)
                {
                    int before = File.Exists(aloneLog) ? File.ReadLines(aloneLog).Count() : 0;
                    RunChild(aloneLog, home, failedAt, 1, true);
                    string[] rows = [.. File.ReadLines(aloneLog).Skip(before)];
                    if (rows.Length == 0) throw new InvalidOperationException($"The sweep child for target {failedAt} alone ended before the target.");
                    if (rows[^1].Contains("\"state\":\"start\"", StringComparison.Ordinal)) alone = "reproduced";
                }
                lock (faults) faults.Add((targets[failedAt], fault, hung ? null : exitCode, start, alone, failedAt));
                File.AppendAllText(log, JsonSerializer.Serialize(new { index = failedAt, key = targets[failedAt].Key, state = fault, alone }) + Environment.NewLine);
                start = failedAt + 1;
            }
        }
        int degree = (int)Math.Clamp(Math.Min(Environment.ProcessorCount / 3, GC.GetGCMemoryInfo().TotalAvailableMemoryBytes / (3L << 30)), 1, 8);
        void Phase(int from, int to)
        {
            int[] starts = [.. Enumerable.Range(0, (to - from + PartSize - 1) / PartSize).Select(i => from + i * PartSize)];
            Parallel.ForEach(System.Collections.Concurrent.Partitioner.Create(starts, System.Collections.Concurrent.EnumerablePartitionerOptions.NoBuffering),
                             new ParallelOptions { MaxDegreeOfParallelism = degree }, s => Part(s, Math.Min(s + PartSize, to)));
        }
        Phase(0, formsEnd);
        // Steps 1 and 2 are done: the forms that did not pass, then all steps (the phases in the header).
        File.WriteAllLines(Path.Combine(directory, FailedForms), Enumerable.Range(0, formsEnd)
            .Where(i => targets[i].Kind is "ctor" or "create" && (!outcomes.TryGetValue(i, out var o) || o.State != "passed"))
            .Select(i => targets[i].Key).OrderBy(static k => k, StringComparer.Ordinal));
        List<Target> all = Targets(ReadFailedForms(directory));
        if (!all.Take(formsEnd).Select(t => t.Key).SequenceEqual(targets.Select(t => t.Key), StringComparer.Ordinal))
            throw new InvalidOperationException("Steps 1 and 2 differ between the phases of the sweep.");
        targets = all;
        total = targets.Count;
        Phase(formsEnd, total);
        int listed = total, rounds = 0, opened = 0;
        for (int round = 1; round <= MaxRounds; round++)
        {
            List<string> picked = PickReturned(targets, returnTypes, round);
            if (picked.Count == 0) break;
            rounds = round;
            opened += picked.Count;
            File.AppendAllLines(Path.Combine(directory, ReturnedFile), picked);
            List<Target> next = Targets(ReadFailedForms(directory), ReadReturned(directory));
            if (!next.Take(total).Select(t => t.Key).SequenceEqual(targets.Select(t => t.Key), StringComparer.Ordinal))
                throw new InvalidOperationException("The earlier targets differ between the rounds of step 11.");
            int from = total;
            targets = next;
            total = targets.Count;
            Phase(from, total);
        }
        int returnedEnd = total;
        string? State(int index) => outcomes.TryGetValue(index, out var o) ? o.State : null;
        // Step 12, once per package set: the same bridges and proxies run in the self-contained deployment, which ends with step 11.
        bool selfContained = Directory.EnumerateFiles(AppContext.BaseDirectory).Any(f => Path.GetFileName(f) is "coreclr.dll" or "libcoreclr.so" or "libcoreclr.dylib");
        // A member that any child's target reached, also as another target's argument or receiver, has run.
        HashSet<string> traced = new(StringComparer.Ordinal), tracesRead = new(StringComparer.Ordinal);
        HashSet<string> Traced() // Of the children that have ended; each file is read once.
        {
            foreach (string file in Directory.GetFiles(directory, "trace-*.txt").Where(tracesRead.Add))
                traced.UnionWith(File.ReadLines(file).Where(id => id.Length > 0));
            return traced;
        }
        for (int variant = 1; variant <= MaxVariants && !selfContained; variant++)
        {
            List<string> picked = PickRetries(targets, State, returnTypes, Traced(), variant);
            if (picked.Count == 0) continue;
            File.AppendAllLines(Path.Combine(directory, RetryFile), picked);
            List<Target> next = Targets(ReadFailedForms(directory), ReadReturned(directory), ReadRetries(directory));
            if (!next.Take(total).Select(t => t.Key).SequenceEqual(targets.Select(t => t.Key), StringComparer.Ordinal))
                throw new InvalidOperationException("The earlier targets differ between the variants of step 12.");
            int from = total;
            targets = next;
            total = targets.Count;
            Phase(from, total);
        }
        int retriesEnd = total;
        // Step 13 (SweepWorkflows.cs), after step 12 and like it once per package set.
        if (!selfContained && PickWorkflows(targets, State, Traced()) is { Count: > 0 } workflows)
        {
            File.WriteAllLines(Path.Combine(directory, WorkflowFile), workflows);
            List<Target> next = Targets(ReadFailedForms(directory), ReadReturned(directory), ReadRetries(directory), ReadWorkflows(directory));
            if (!next.Take(total).Select(t => t.Key).SequenceEqual(targets.Select(t => t.Key), StringComparer.Ordinal))
                throw new InvalidOperationException("The earlier targets differ before step 13.");
            int from = total;
            targets = next;
            total = targets.Count;
            Phase(from, total);
        }
        string[] open = [.. OpenTypes.Select(t => t.FullName!).OrderBy(static n => n, StringComparer.Ordinal)];
        foreach ((string pattern, string joined) in ((string, string)[])[("part-*.jsonl", sweepLog), ("alone-*.jsonl", Path.Combine(directory, "alone.jsonl"))])
        {
            string[] parts = [.. Directory.GetFiles(directory, pattern).OrderBy(static p => p, StringComparer.Ordinal)];
            File.WriteAllLines(joined, parts.SelectMany(File.ReadLines));
            foreach (string file in parts) File.Delete(file);
        }
        faults.Sort((x, y) => x.Index.CompareTo(y.Index));
        var byKind = targets.Select((t, i) => (t.Kind, State: outcomes.TryGetValue(i, out var o) ? o.State : "missing"))
            .GroupBy(x => x.Kind).ToDictionary(g => g.Key, g => g.GroupBy(x => x.State).ToDictionary(s => s.Key, s => s.Count()));
        var unreviewed = faults.Where(f => !f.Target.Phase1 && f.Target.Strict && ReviewedCause(f.Target.Key) == null).ToList();
        var notAlone = faults.Where(f => f.Alone == "not_reproduced").ToList();
        childBindings.AddRange(Traced());
        File.WriteAllText(Path.Combine(directory, "sweep.json"), JsonSerializer.Serialize(new
        {
            schema_version = 20,
            parallel = degree,
            x_display = OperatingSystem.IsWindows() ? null : Environment.GetEnvironmentVariable("DISPLAY"), // The view members need one on Linux.
            part_size = PartSize,
            definition = "See SweepCases.cs: 1. value/handle creation and disposal, 2. ctor/create with synthesized arguments (valid fixtures, or default proxies whose faults are OCCT preconditions), 3. parameterless methods on objects made with valid arguments, 4. methods with synthesized arguments on the same objects, 5. static methods with synthesized arguments, 6. methods with synthesized arguments on default objects of types without a step-3 object, 7. the same on fixtures and constructed handles (a Create with valid arguments or an As<Base>() upcast) of types still without an object, 8. the same on objects made by the first form with synthesizable arguments that passed step 2 (sized arrays with bounds 1..3 and elements set, or default proxies) of types still without an object, 9. the wrapper's own allocation members (operator new/delete, placement, arrays, with an allocator lease), reference-count members (increment, decrement and delete in a manual lifetime) and allocator members (allocate and free from a lease), in pairs; sized arrays are synthesized arguments, not valid ones; since schema 10 default gp values (points, vectors, directions, axes, placements, transformations, planes, lines, quaternions) and TopLoc_Location are valid arguments, and forms valid without them are chosen first; since schema 11 steps 1 and 2 run first and the step-2 forms that did not pass (failed-forms.txt) are not used as receivers in steps 3, 4 and 8; since schema 12 value classes without a form without arguments and Handle types without a constructed handle are synthesized arguments (not valid) made by their first form with synthesizable arguments, and used by step 7 after step 8 for types still without an object (forms taking the type itself left out, a passing form preferred in the second phase; a form taking only allocators makes no step-3 receiver or constructed handle), and trimmed curves and surfaces and the shared allocator are fixtures; since schema 13 10. forms and methods left out only for an address or a managed array, with a zeroed block or 16 ones (never valid, each alone), interned symbols are valid arguments, and the phases run in parallel ranges with their own children and working directory; since schema 14 11. types still without an object use one that a passed target returned (or its DownCast to the dynamic type), in rounds, with the members that only lacked such an argument (never valid); since schema 15 the static Create methods of value classes are construction forms, and 12. members that no target ran to its end run again with other arguments and receivers (SweepRetries.cs; never valid); since schema 16 13. members that no target of steps 1 to 12 ran to its end, of types that an OCCT workflow makes (a view with an interactive context, on Linux only with an X display, open storage drivers, fillet, hidden-line and boolean algorithms that computed boxes, projections, a STEP model read back, a triangulation attribute) or taking such a type, run on and with that workflow's objects (SweepWorkflows.cs; never valid, not run again alone); since schema 17 step 13 also makes a STEP writer with its finder process, IGES writers and readers in BRep and face mode, the elementary spine of a fillet of varying radius, AppDef approximations of ten points, and storage files written section by section for the drivers' own reading members, and every STEP or IGES entity handle is the first entity of its kind in the models read back; since schema 18 step 13 also makes the approximations that GeomInt and BRepApprox instantiate from AppDef's generic code, over a line on two surfaces of the same ten points, a surface adaptor of the box's face, the IVtk selectable object that a shape picker made for the box, a draft law of the box's wire, unary and binary expression functions, a sweep location law with its section placement and sweep, a circular blend function, Jacobi and Hermite-Jacobi polynomials with an FEmTool curve, a polynomial grid converted to poles, and derived converters as receivers of the two conversion bases, and an entity argument of a kind that no model has is synthesized; since schema 19 step 13 also runs the untraced members of classes that need a receiver or arguments of a certain content (SweepReceivers.cs: the BRepGraph family over a populated graph, adaptors over the kind of curve or surface that the member reads, arrays of primitives, BVH trees, vectors and matrices, B-splines, lists and vectors, approximations of surfaces, blend functions and fillets, conic intersections, typed values, OCAF applications and others; never valid); each target in a child process, which ends without native exit-time destructors; a child silent for 90 s is stopped (hung), one above 4 GiB working set too (memory_limit).",
            targets = total,
            forms_end = formsEnd,
            failed_forms = File.ReadAllLines(Path.Combine(directory, FailedForms)).Length,
            returned_rounds = rounds,
            returned_types = opened,
            returned_targets = returnedEnd - listed,
            retries = selfContained ? "left to the framework-dependent deployment" : "step 12",
            retry_targets = retriesEnd - returnedEnd,
            workflows = selfContained ? "left to the framework-dependent deployment" : "step 13",
            workflow_targets = total - retriesEnd,
            bindings_without_a_completed_call = WriteBindingStates(Path.Combine(directory, "bindings-not-completed.tsv"), targets, State, childBindings),
            types_without_object = open,
            by_kind = byKind,
            passed = outcomes.Values.Count(o => o.State == "passed"),
            exceptions = outcomes.Values.Count(o => o.State == "exception"),
            strict_targets = targets.Count(x => !x.Phase1 && x.Strict),
            precondition_faults = faults.Count(f => !f.Target.Phase1 && !f.Target.Strict),
            faults = faults.Select(f => new { f.Target.Kind, type = f.Target.Type.FullName, member = f.Target.Name, key = f.Target.Key, f.State, exit_code = f.ExitCode,
                                              alone = f.Alone, child_start = f.ChildStart,
                                              classification = f.Target.Phase1 ? "creation" : f.Target.Strict ? "valid_arguments"
                                                  : f.Target.Member!.GetParameters().Any(p => IsRaw(p.ParameterType)) ? "occt_precondition_raw_argument"
                                                  : f.Target.Kind == "retry" ? "occt_precondition_retry"
                                                  : f.Target.Kind == "workflow" ? "occt_precondition_workflow"
                                                  : f.Target.Kind == "returned" ? "occt_precondition_returned_receiver"
                                                  : f.Target.Kind == "made" ? (f.Target.Receiver!.GetParameters().Any(p => IsSized(p.ParameterType))
                                                      ? "occt_precondition_array_receiver" : "occt_precondition_argument_receiver")
                                                  : f.Target.Kind == "default" || f.Target.DefaultReceiver ? "occt_precondition_default_receiver"
                                                  : ArraysOnly(f.Target) ? "occt_precondition_array_argument" : "occt_precondition_default_argument",
                                              reviewed = ReviewedCause(f.Target.Key) }),
            children,
            exception_rows = outcomes.OrderBy(o => o.Key).Where(o => o.Value.State == "exception")
                .Select(o => new { targets[o.Key].Kind, type = targets[o.Key].Type.FullName, member = targets[o.Key].Name, error = o.Value.Error }),
        }, new JsonSerializerOptions { WriteIndented = true }));
        Require.True(outcomes.Count == total, $"The sweep recorded {outcomes.Count} of {total} targets.");
        int creation = faults.Count(f => f.Target.Phase1);
        Require.True(creation == 0 && unreviewed.Count == 0 && notAlone.Count == 0,
                     $"{creation} creation, {unreviewed.Count} unreviewed faults with valid arguments and {notAlone.Count} faults that did not recur alone "
                     + $"ended, hung or exhausted the process; see {Path.Combine(directory, "sweep.json")}.");
    }
}
