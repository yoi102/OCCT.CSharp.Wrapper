// Step 13 of the sweep, sixth batch: classes that only D189 and D190 made reachable from C# (a container or an uncounted base as a view,
// a list in its iterator class, the abstract classes with a managed version), and a few whose constructor needs a raw address or matching
// functions. As in the rest of step 13, nothing of this counts as valid arguments: a fault is an OCCT precondition.
using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

internal static partial class SweepCases
{
    private static readonly HashSet<string> BaseTypes = new(StringComparer.Ordinal)
    {
        // Base classes as views
        "NCollection_BaseList", "NCollection_BaseSequence", "NCollection_BaseMap", "NCollection_BaseList_Iterator", "NCollection_BaseSequence_Iterator",
        "BVH_Set_double_2_", "BVH_Set_double_3_", "BVH_Set_float_3_", "IMeshData_StatusOwner", "Media_IFrameQueue", "Handle_Media_PlayerContext",
        // Managed versions of abstract classes
        "AppCont_Function", "AppCont_LeastSquare", "BVH_BuildTool", "Handle_BVH_BuildThread", "RWObj_IShapeReceiver",
        "Poly_MakeLoops", "Poly_MakeLoops2D", "Poly_MakeLoops3D", "Poly_MakeLoops_Helper", "Poly_MakeLoops2D_Helper", "Poly_MakeLoops3D_Helper",
        "AdvApp2Var_ApproxAFunc2Var", "math_GaussSetIntegration",
        // A raw address, a program's variable, a plate surface, an arc, a node of the mesh
        "Handle_WNT_WClass", "BRepGProp_TFunction", "BRepGProp_UFunction", "Handle_Graphic3d_ShaderVariable", "GeomPlate_MakeApprox", "GC_MakeArcOfHyperbola",
        "BRepMesh_MeshTool_NodeClassifier", "TopoDSToStep_MakeFacetedBrep", "TopoDSToStep_MakeShellBasedSurfaceModel", "TopoDSToStep_MakeBrepWithVoids",
        "TopoDSToStep_MakeManifoldSolidBrep", "TopoDSToStep_MakeFacetedBrepAndBrepWithVoids", "TopoDSToStep_MakeGeometricCurveSet",
        // Two curves of the hidden line removal, side by side
        "HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter", "HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter",
        "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter", "HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter",
        // Finite sizes (the default conics and surfaces of gp are infinite), points of a fitted surface, a constraint in both spaces
        "GProp_CelGProps", "GProp_SelGProps", "GProp_VelGProps", "GeomConvert_FuncSphereLSDist", "GeomConvert_FuncCylinderLSDist", "GeomConvert_FuncConeLSDist",
        "AppDef_MultiPointConstraint",
    };

    private static bool IsBaseType(Type type) =>
        BaseTypes.Contains(type.Name) || Named(type, "NCollection_TListIterator_") || type.Name.Contains("Gradient_BFGSOf", StringComparison.Ordinal);

    private static IDisposable? BaseReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        if (Named(type, "NCollection_TListIterator_")) return ListIterator(type, made);
        if (name.Contains("Gradient_BFGSOf", StringComparison.Ordinal)) return QuasiNewton(type, made);
        if (Named(type, "TopoDSToStep_Make")) return (IDisposable)Activator.CreateInstance(type, WrittenShape(name, made), WriteProcess(made))!;
        switch (name)
        {
            case "NCollection_BaseList": return FilledList(made).AsNCollection_BaseList();
            case "NCollection_BaseSequence": return FilledSequence(made).AsNCollection_BaseSequence();
            case "NCollection_BaseMap":
                var map = Keep(new NCollection_Map_int(), made);
                map.Add(3);
                return map.AsNCollection_BaseMap();
            case "NCollection_BaseList_Iterator": return NCollection_BaseList_Iterator.Create(Keep(FilledList(made).AsNCollection_BaseList(), made));
            case "NCollection_BaseSequence_Iterator": return NCollection_BaseSequence_Iterator.Create(Keep(FilledSequence(made).AsNCollection_BaseSequence(), made), call != "Previous");
            case "BVH_Set_double_2_":
                var flat = Keep(Handle_BVH_BoxSet_double_2_.Create(), made);
                for (int i = 0; i < 3; i++) flat.Add(i, Keep(new BVH_Box_double_2_(Keep(new NCollection_Vec2_double_(i, 0), made), Keep(new NCollection_Vec2_double_(i + 0.5, 1), made)), made));
                return Keep(flat.AsBVH_PrimitiveSet_double_2_(), made).AsBVH_Set_double_2_();
            case "BVH_Set_double_3_":
                var solid = Keep(Handle_BVH_BoxSet_double_3_.Create(), made);
                for (int i = 0; i < 3; i++) solid.Add(i, Keep(new BVH_Box_double_3_(Keep(new NCollection_Vec3_double_(i, 0, 0), made), Keep(new NCollection_Vec3_double_(i + 0.5, 1, 1), made)), made));
                return Keep(solid.AsBVH_PrimitiveSet_double_3_(), made).AsBVH_Set_double_3_();
            case "BVH_Set_float_3_": // Two triangles of a square.
                var mesh = Keep(Handle_BVH_Triangulation_float_3_.Create(), made);
                var places = Keep(new NCollection_LinearVector_NCollection_Vec3_float__(), made);
                for (int i = 0; i < 4; i++) Keep(places.Append(Keep(new NCollection_Vec3_float_(i % 2, i / 2, 0), made)), made);
                var triangles = Keep(new NCollection_LinearVector_NCollection_Vec4_int__(), made);
                for (int i = 0; i < 2; i++) Keep(triangles.Append(Keep(new NCollection_Vec4_int_(i, 1 + i, 2 + i, 0), made)), made);
                mesh.SetField_Vertices(places);
                mesh.SetField_Elements(triangles);
                return Keep(mesh.AsBVH_PrimitiveSet_float_3_(), made).AsBVH_Set_float_3_();
            case "IMeshData_StatusOwner": return MeshModel(false, made).Edge.AsIMeshData_StatusOwner();
            case "Media_IFrameQueue": return Keep(Handle_Graphic3d_MediaTextureSet.Create(), made).AsMedia_IFrameQueue();
            case "Handle_Media_PlayerContext": return Handle_Media_PlayerContext.Create(Keep(Keep(Handle_Graphic3d_MediaTextureSet.Create(), made).AsMedia_IFrameQueue(), made));

            case "AppCont_Function": return Parabola();
            case "AppCont_LeastSquare":
                return new AppCont_LeastSquare(Keep(Parabola(), made), 0, 1, AppParCurves_Constraint.AppParCurves_PassPoint, AppParCurves_Constraint.AppParCurves_PassPoint, 4, 10);
            case "BVH_BuildTool": return new BVHBuildTool(_ => { });
            case "Handle_BVH_BuildThread":
                var queue = Keep(new BVH_BuildQueue(), made);
                queue.Enqueue(1);
                return Handle_BVH_BuildThread.Create(Keep(new BVHBuildTool(_ => { }), made), queue);
            case "RWObj_IShapeReceiver": return new RWObjShapeReceiver();
            case "Poly_MakeLoops_Helper" or "Poly_MakeLoops2D_Helper": return FlatLinks();
            case "Poly_MakeLoops3D_Helper": return SolidLinks();
            case "Poly_MakeLoops" or "Poly_MakeLoops2D": return Linked(Poly_MakeLoops2D.Create(true, Keep(FlatLinks(), made), Memory(made)), call, made);
            case "Poly_MakeLoops3D": return Linked(Poly_MakeLoops3D.Create(Keep(SolidLinks(), made), Memory(made)), call, made);
            case "AdvApp2Var_ApproxAFunc2Var": return Wave(made);
            case "math_GaussSetIntegration": // One variable, two functions.
                return new math_GaussSetIntegration(Keep(OneVariable(), made),
                                                    Vector(made, 0), Vector(made, 1), Keep(new math_VectorBase_int_(1, 1, 5), made));

            case "Handle_WNT_WClass": // The class exists in Windows packages only. A process registers a name once.
                nint procedure = NativeLibrary.GetExport(NativeLibrary.Load("user32.dll"), "DefWindowProcW");
                TCollection_AsciiString Called(string text) => Keep(new TCollection_AsciiString(text), made);
                object[] all = [Called($"OCCTSweep{Environment.ProcessId}_{Interlocked.Increment(ref windowClasses)}"), procedure, 0u, 0, 0, (nint)0, (nint)0, Called("")];
                int given = call switch { "WndProc" => 4, "Name" => 5, "Instance" => 6, "DynamicType" => 7, "This" => 8, _ => 3 }; // Each static Create once.
                return (IDisposable)Invoke(type, null, "Create", all[..given])!;
            case "BRepGProp_TFunction": return new BRepGProp_TFunction(MomentFace(made), P(0, 0, 0, made), false, Plane(), 0, 1e-3);
            case "BRepGProp_UFunction": return new BRepGProp_UFunction(MomentFace(made), P(0, 0, 0, made), false, Plane());
            case "Handle_Graphic3d_ShaderVariable":
                var program = Keep(Handle_Graphic3d_ShaderProgram.Create(), made);
                program.PushVariableFloat(Keep(new TCollection_AsciiString("value"), made), 1.5f);
                return Keep(program.Variables(), made).Value(1);
            case "GeomPlate_MakeApprox":
                var surface = Keep((Handle_GeomPlate_Surface)SolutionReceiver(typeof(Handle_GeomPlate_Surface), "", made)!, made);
                if (call != "CriterionError") return new GeomPlate_MakeApprox(surface, 1e-3, 4, 8, 1e-2, 0);
                var at = Keep(new NCollection_Sequence_gp_XY(), made);
                var points = Keep(new NCollection_Sequence_gp_XYZ(), made);
                at.Append(Keep(new gp_XY(0.5, 0.5), made));
                points.Append(Keep(Keep(surface.Value(0.5, 0.5), made).XYZ(), made));
                return new GeomPlate_MakeApprox(surface, Keep(new GeomPlate_PlateG0Criterion(at, points, 1e-1), made), 1e-3, 4, 8);
            case "GC_MakeArcOfHyperbola": return new GC_MakeArcOfHyperbola(Keep(new gp_Hypr(Keep(new gp_Ax2(), made), 2, 1), made), 0, 1, true);
            case "BRepMesh_MeshTool_NodeClassifier": return BRepMesh_MeshTool_NodeClassifier.Create(MeshLink(1, 2, made), Triangles(made));

            case "HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter":
                return HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter.Create(HiddenCurve(0, made), 10, HiddenDomain(made), 1e-7);
            case "HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter":
                return HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter.Create(HiddenCurve(0, made), HiddenCurve(1, made), 1e-7);
            case "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter":
                return HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter.Create(HiddenCurve(0, made), HiddenCurve(1, made));
            case "HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter":
                var line = Keep(new gp_Lin2d(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Dir2d(1, 0), made)), made);
                return HLRBRep_MyImpParToolOfTheIntersectorOfTheIntConicCurveOfCInter.Create(Keep(new IntCurve_IConicTool(line), made), HiddenCurve(0, made));

            case "GProp_CelGProps" or "GProp_SelGProps" or "GProp_VelGProps": return (IDisposable)Activator.CreateInstance(type)!;
            case "GeomConvert_FuncSphereLSDist": return new GeomConvert_FuncSphereLSDist(Cloud(made));
            case "GeomConvert_FuncCylinderLSDist": return new GeomConvert_FuncCylinderLSDist(Cloud(made), Up(made));
            case "GeomConvert_FuncConeLSDist": return new GeomConvert_FuncConeLSDist(Cloud(made), Up(made));
            case "AppDef_MultiPointConstraint": // One point in space (index 1) and one in the plane (index 2), with tangents and curvatures.
                var both = new AppDef_MultiPointConstraint(1, 1);
                both.SetPoint(1, P(0, 0, 0, made));
                both.SetPoint2d(2, Keep(new gp_Pnt2d(0, 0), made));
                both.SetTang(1, Keep(new gp_Vec(1, 0, 0), made));
                both.SetTang2d(2, Keep(new gp_Vec2d(1, 0), made));
                both.SetCurv(1, Keep(new gp_Vec(0, 1, 0), made));
                both.SetCurv2d(2, Keep(new gp_Vec2d(0, 1), made));
                return both;
        }
        return null;
    }

    private static object? BaseArgument(Type type, MethodBase member, ParameterInfo parameter, List<IDisposable> made)
    {
        Type t = parameter.ParameterType;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (t.IsByRef) return null;
        if (Named(type, "NCollection_TListIterator_")) // A list of the iterator's own element type: the base class does not check it.
            return Named(t, "NCollection_List_") ? ListOf(t, made) : t.Name == "NCollection_BaseList" ? BaseListOf(type, made) : t == type ? ListIterator(type, made) : null;
        if (owner.Contains("Gradient_BFGSOf", StringComparison.Ordinal))
            return t.Name switch
            {
                "math_MultipleVarFunctionWithGradient" => GradientFunction(owner, made), "math_VectorBase_double_" => ApproxParameters(made),
                _ when t == type => QuasiNewton(type, made), _ when t == typeof(double) => 1e-3, _ => null,
            };
        if (Named(type, "TopoDSToStep_Make"))
            return t.Name switch
            {
                "Handle_Transfer_FinderProcess" => WriteProcess(made), "StepData_Factors" => new StepData_Factors(),
                "TopoDS_Shape" or "TopoDS_Solid" or "TopoDS_Shell" or "TopoDS_Face" => WrittenShape(owner, made, t.Name), _ => null,
            };
        if (Named(type, "GProp_"))
            return t.Name switch
            {
                "gp_Circ" => new gp_Circ(Keep(new gp_Ax2(), made), 2), "gp_Cylinder" => new gp_Cylinder(Keep(new gp_Ax3(), made), 2),
                "gp_Cone" => new gp_Cone(Keep(new gp_Ax3(), made), 0.3, 2), "gp_Sphere" => new gp_Sphere(Keep(new gp_Ax3(), made), 2),
                "gp_Torus" => new gp_Torus(Keep(new gp_Ax3(), made), 5, 2), "gp_Pnt" => P(0, 0, 0, made), _ when t == typeof(double) => name.EndsWith('2') ? 1.0 : 0.0, _ => null,
            };
        if (Named(type, "GeomConvert_Func"))
            return t.Name switch
            {
                "math_VectorBase_double_" => owner == "GeomConvert_FuncConeLSDist" ? Vector(made, 0, 0, 0, 0.3, 5) : Vector(made, 0, 0, 0, 5),
                "Handle_NCollection_HArray1_gp_XYZ" => Cloud(made), "gp_Dir" => Up(made), _ => null,
            };
        if (owner == "AppDef_MultiPointConstraint" && t == typeof(int)) return call.EndsWith("2d", StringComparison.Ordinal) ? 2 : 1;
        switch (t.Name)
        {
            case "NCollection_BaseList": return FilledList(made).AsNCollection_BaseList();
            case "NCollection_BaseSequence": return FilledSequence(made).AsNCollection_BaseSequence();
            case "Media_IFrameQueue": return BaseReceiver(t, "", made);
            case "NCollection_Array1_gp_Pnt2d" when owner == "AppCont_Function": return new NCollection_Array1_gp_Pnt2d(1, 1); // One curve in the plane and one in space.
            case "NCollection_Array1_gp_Pnt" when owner == "AppCont_Function": return new NCollection_Array1_gp_Pnt(1, 1);
            case "NCollection_Array1_gp_Vec2d" when owner == "AppCont_Function": return new NCollection_Array1_gp_Vec2d(1, 1);
            case "NCollection_Array1_gp_Vec" when owner == "AppCont_Function": return new NCollection_Array1_gp_Vec(1, 1);
            case "math_FunctionSet" when owner == "math_GaussSetIntegration": return OneVariable();
            case "math_VectorBase_double_" when owner == "math_GaussSetIntegration": return name == "Lower" ? Vector(made, 0) : Vector(made, 1);
            case "math_VectorBase_int_" when owner == "math_GaussSetIntegration": return new math_VectorBase_int_(1, 1, 5);
            case "AppCont_Function": return Parabola();
            case "BVH_BuildTool": return new BVHBuildTool(_ => { });
            case "Poly_MakeLoops_Helper" or "Poly_MakeLoops2D_Helper": return owner == "Poly_MakeLoops3D" ? SolidLinks() : FlatLinks();
            case "Poly_MakeLoops3D_Helper": return SolidLinks();
            case "Poly_MakeLoops_Link": return call == "AddLink" ? new Poly_MakeLoops_Link(2, 4) : new Poly_MakeLoops_Link(1, 2);
            case "Handle_NCollection_BaseAllocator": return Memory(made);
            case "AppParCurves_Constraint": return AppParCurves_Constraint.AppParCurves_PassPoint;
            case "HLRBRep_Curve": return HiddenCurve(name is "C2" or "curve2" ? 1 : 0, made);
            case "IntRes2d_Domain": return HiddenDomain(made);
            case "IMeshData_Status": return IMeshData_Status.IMeshData_Outdated;
        }
        return owner switch
        {
            "AdvApp2Var_ApproxAFunc2Var" when t == typeof(int) => name == "Dimension" ? 3 : 1,
            "AppCont_LeastSquare" when t == typeof(int) => name == "Deg" ? 4 : 10,
            "AppCont_LeastSquare" when t == typeof(double) => name == "U0" ? 0.0 : 1.0,
            "GC_MakeArcOfHyperbola" when t.Name == "gp_Hypr" => new gp_Hypr(Keep(new gp_Ax2(), made), 2, 1),
            "GC_MakeArcOfHyperbola" when t == typeof(double) => name.EndsWith('2') ? 1.0 : 0.0,
            "GC_MakeArcOfHyperbola" when t.Name == "gp_Pnt" => name.EndsWith('2') ? P(2 * Math.Cosh(1), Math.Sinh(1), 0, made) : P(2, 0, 0, made),
            "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter" when t.Name == "math_VectorBase_double_" => Vector(made, 0.5, 0.5),
            "HLRBRep_TheDistBetweenPCurvesOfTheIntPCurvePCurveOfCInter" when t.Name == "math_Matrix" => Matrix(2, made),
            "Handle_Media_PlayerContext" when t.Name == "TCollection_AsciiString" => new TCollection_AsciiString("sweep-missing-file.mp4"),
            "Handle_Media_PlayerContext" when t == typeof(bool) => false, // SetInput would wait for the player's thread.
            "BRepGProp_TFunction" when t == typeof(int) => 15,
            "BRepMesh_MeshTool_NodeClassifier" when t == typeof(int) => 3,
            _ when Named(type, "BVH_Set_") && t == typeof(int) => name == "theIndex2" ? 1 : 0,
            _ when Named(type, "Poly_MakeLoops") && t == typeof(int) => 1,
            _ => null,
        };
    }

    private static int windowClasses;

    // ---- Lists

    private static NCollection_List_int FilledList(List<IDisposable> made)
    {
        var list = Keep(new NCollection_List_int(), made);
        list.Append(5);
        list.Append(7);
        return list;
    }

    private static NCollection_Sequence_int FilledSequence(List<IDisposable> made)
    {
        var sequence = Keep(new NCollection_Sequence_int(), made);
        sequence.Append(5);
        sequence.Append(7);
        return sequence;
    }

    // The list type that the iterator's Create takes (D190), with two elements where one can be made.
    private static IDisposable IteratedList(Type iterator, List<IDisposable> made)
    {
        Type list = iterator.GetMethods(BindingFlags.Public | BindingFlags.Static).Where(m => m.Name == "Create").Select(m => m.GetParameters())
            .Where(p => p.Length == 1 && Named(p[0].ParameterType, "NCollection_List_")).Select(p => p[0].ParameterType).FirstOrDefault()
            ?? throw new InvalidOperationException($"{iterator.Name} takes no list of its own.");
        return ListOf(list, made);
    }

    private static IDisposable ListOf(Type list, List<IDisposable> made)
    {
        var value = Keep((IDisposable)Activator.CreateInstance(list)!, made);
        MethodInfo append = list.GetMethods().First(m => m.Name == "Append" && m.GetParameters() is [{ } one] && one.ParameterType != list && !one.ParameterType.IsByRef);
        for (int i = 0; i < 2; i++) append.Invoke(value, [Argument(append.GetParameters()[0], made)]);
        return value;
    }

    private static object BaseListOf(Type iterator, List<IDisposable> made)
    {
        IDisposable list = IteratedList(iterator, made);
        return Invoke(list.GetType(), list, "AsNCollection_BaseList")!;
    }

    private static IDisposable ListIterator(Type iterator, List<IDisposable> made) => (IDisposable)Invoke(iterator, null, "Create", IteratedList(iterator, made))!;

    // ---- Functions

    private static MathFunctionSetEvaluator OneVariable() => new(1, 2, (x, values) => { (values[0], values[1]) = (x[0], x[0] * x[0]); return true; });

    private static AppContEvaluator Parabola() => new(1, 1, 0, 1, (double t, int derivative, Span<double> space, Span<double> plane) =>
    {
        (space[0], space[1], space[2]) = derivative == 0 ? (t, t * t, 0) : (1, 2 * t, 0);
        (plane[0], plane[1]) = derivative == 0 ? (t, t * t) : (1, 2 * t);
        return true;
    });

    private static AdvApp2Var_ApproxAFunc2Var Wave(List<IDisposable> made)
    {
        Handle_NCollection_HArray1_double Line(double value)
        {
            var line = Keep(Handle_NCollection_HArray1_double.Create(1, 1), made);
            line.SetValue(1, value);
            return line;
        }
        Handle_NCollection_HArray2_double Frontier(double value)
        {
            var frontier = Keep(Handle_NCollection_HArray2_double.Create(1, 1, 1, 4), made);
            for (int side = 1; side <= 4; side++) frontier.SetValue(1, side, value);
            return frontier;
        }
        var wave = Keep(new AdvApp2VarEvaluator((_, _, favorIso, constant, parameters, du, dv, result) =>
        {
            for (int i = 0; i < parameters.Length; i++)
            {
                (double u, double v) = favorIso == 1 ? (constant, parameters[i]) : (parameters[i], constant);
                result[3 * i] = (du, dv) switch { (0, 0) => u, (1, 0) => 1, _ => 0 };
                result[3 * i + 1] = (du, dv) switch { (0, 0) => v, (0, 1) => 1, _ => 0 };
                result[3 * i + 2] = Math.Sin(u + du * Math.PI / 2) * Math.Cos(v + dv * Math.PI / 2);
            }
            return 0;
        }), made);
        return new AdvApp2Var_ApproxAFunc2Var(0, 0, 1, Line(0), Line(0), Line(1e-4), Frontier(0), Frontier(0), Frontier(1e-5), 0, 1, 0, 1, GeomAbs_IsoType.GeomAbs_IsoU,
            GeomAbs_Shape.GeomAbs_C1, GeomAbs_Shape.GeomAbs_C1, 0, 8, 8, 16, wave, Keep(new AdvApprox_DichoCutting(), made), Keep(new AdvApprox_DichoCutting(), made));
    }

    // AppParCurves_Gradient runs this minimisation on its own function of the parameters; IsSolutionReached casts to that class.
    private static math_MultipleVarFunctionWithGradient GradientFunction(string owner, List<IDisposable> made) =>
        S<math_MultipleVarFunctionWithGradient>(owner.Replace("Gradient_BFGSOf", "ParFunctionOf", StringComparison.Ordinal), made);

    private static IDisposable QuasiNewton(Type type, List<IDisposable> made) =>
        (IDisposable)Activator.CreateInstance(type, GradientFunction(type.Name, made), ApproxParameters(made), 1e-3, 1e-3, 1e-6)!;

    // ---- A square with a diagonal, for Poly_MakeLoops

    private static readonly double[,] corners = { { 0, 0 }, { 0, 0 }, { 1, 0 }, { 1, 1 }, { 0, 1 } };
    private static readonly (int From, int To)[] sides = [(1, 2), (2, 3), (3, 4), (4, 1), (1, 3)];

    private static bool Direction(int from, int to, bool atEnd, out double x, out double y)
    {
        (x, y) = (corners[to, 0] - corners[from, 0], corners[to, 1] - corners[from, 1]);
        return true;
    }

    private static PolyLoops2DHelper FlatLinks()
    {
        var helper = new PolyLoops2DHelper(Direction);
        foreach ((int from, int to) in sides) helper.AddLink(from, to);
        return helper;
    }

    private static PolyLoops3DHelper SolidLinks()
    {
        var helper = new PolyLoops3DHelper((int from, int to, bool atEnd, out double x, out double y, out double z) => { z = 0; return Direction(from, to, atEnd, out x, out y); },
                                           (int node, out double x, out double y, out double z) => { (x, y, z) = (0, 0, 1); return true; });
        foreach ((int from, int to) in sides) helper.AddLink(from, to);
        return helper;
    }

    private static Handle_NCollection_BaseAllocator Memory(List<IDisposable> made) => Keep(Keep(Handle_NCollection_IncAllocator.Create(), made).AsNCollection_BaseAllocator(), made);

    private static Poly_MakeLoops Linked(Poly_MakeLoops loops, string call, List<IDisposable> made)
    {
        foreach ((int from, int to) in sides)
        {
            Poly_MakeLoops_Link link = Keep(new Poly_MakeLoops_Link(from, to), made);
            if ((from, to) == (1, 3)) link.SetField_flags((int)Poly_MakeLoops_LinkFlag.LF_Both);
            loops.AddLink(link);
        }
        if (call is "GetLoop" or "GetNbLoops" or "GetNbHanging" or "GetHangingLinks") loops.Perform();
        return loops;
    }

    // ---- Moments of a face, a written shape, curves of the hidden line removal

    private static BRepGProp_Face MomentFace(List<IDisposable> made) => Keep(new BRepGProp_Face(SphereFace(made)), made);

    private static nint Plane() // The plane z = 0 as four coefficients; OCCT keeps the address. Never freed, as in Synthesize.
    {
        nint coefficients = Marshal.AllocHGlobal(4 * sizeof(double));
        Marshal.Copy([0.0, 0.0, 1.0, 0.0], 0, coefficients, 4);
        return coefficients;
    }

    private static TopoDS_Shape WrittenShape(string owner, List<IDisposable> made, string? kind = null)
    {
        kind ??= owner switch
        {
            "TopoDSToStep_MakeShellBasedSurfaceModel" => "TopoDS_Shell", "TopoDSToStep_MakeGeometricCurveSet" => "TopoDS_Shape", _ => "TopoDS_Solid",
        };
        TopoDS_Shape box = FormShape(false, made);
        return kind switch
        {
            "TopoDS_Solid" => Part(box, TopAbs_ShapeEnum.TopAbs_SOLID, 0, made), "TopoDS_Shell" => Part(box, TopAbs_ShapeEnum.TopAbs_SHELL, 0, made),
            "TopoDS_Face" => Part(box, TopAbs_ShapeEnum.TopAbs_FACE, 0, made), _ => box,
        };
    }

    private static Handle_NCollection_HArray1_gp_XYZ Cloud(List<IDisposable> made) // Ten points at the distance 5 from the z axis.
    {
        var cloud = Keep(Handle_NCollection_HArray1_gp_XYZ.Create(1, 10), made);
        for (int i = 1; i <= 10; i++) cloud.SetValue(i, Keep(new gp_XYZ(5 * Math.Cos(i), 5 * Math.Sin(i), i * 0.1), made));
        return cloud;
    }

    private static HLRBRep_Curve HiddenCurve(int index, List<IDisposable> made) =>
        Shared($"hidden curve {index}", () => Keep(Keep(S<Handle_HLRBRep_Data>("Handle_HLRBRep_Data", made).EDataArray(), made).Value(1 + index), made).ChangeGeometry(), made);

    private static IntRes2d_Domain HiddenDomain(List<IDisposable> made)
    {
        HLRBRep_Curve curve = HiddenCurve(0, made);
        double first = curve.FirstParameter(), last = curve.LastParameter();
        return Keep(new IntRes2d_Domain(Keep(curve.Value(first), made), first, 1e-7, Keep(curve.Value(last), made), last, 1e-7), made);
    }
}
