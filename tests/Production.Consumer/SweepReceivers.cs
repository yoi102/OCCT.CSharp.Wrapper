// Fourth batch of step 13 of the construct-dispose sweep (since schema 19): classes whose own members need an object with a certain
// content, or arguments of certain sizes, rather than the result of one OCCT workflow. Chosen are the instance members, static
// members and construction forms of those classes that no target of steps 1 to 12 ran to its end (PickWorkflows); the receiver and
// the arguments are chosen for the member:
//   BRepGraph family: a graph populated from a compound (a compsolid of two boxes, and a box), with a product of its first solid.
//     Identifiers are the first of their kind, identifier lists hold that one, and every other class of the family is reached from
//     the graph: by a form that takes the graph, an identifier or another class of the family, else by a member of one of its views
//     (Definition, Mut, MutRef, Current, begin, ...); a layer is the registered one of that class. BRepGraphInc_Storage holds two of
//     everything it can append;
//   adaptors: a surface or curve adaptor, or the argument of a static tool, over a surface or curve of the kind that the member
//     reads (Plane, Torus, BSpline, NbPoles, Ellipse, ...), as the third batch does for BRepAdaptor_Surface;
//   arrays of primitives: eight vertices with normals and colours, one bound, two edges, of the primitive type the member needs;
//   BVH trees: three nodes; mathematical vectors and matrices: 3 and 3 x 3; B-splines: degree 2, knots 0, 1, 2, rational, periodic
//     for the members that need it, with arrays of the sizes that the number of poles and knots asks for; lists of
//     NCollection_LinearVector and NCollection_DynamicArray (and its iterators): three elements; NCollection_Vec divisors: ones;
//   approximations: GeomFill_AppSurf between two sections, GeomFill_AppSweep of a pipe, BRepBlend_AppSurf along the blend of two
//     planes, BRepBlend_AppSurface and Approx_SweepApproximation of a section swept along a quarter circle;
//   blend functions (constant and evolving radius, asymmetric chamfer, ruled) between two planes, at their solution;
//   others: fillet surfaces of one edge, half a cylinder, the intersections of two conics over their domains, texts and enumerations
//     as typed values, checks with messages, a hidden-line result of the meshed box, a mesh data structure of one triangle, two
//     hatchers with one hatching, wire analyses of the box's wire, files, OCAF applications with a saved document, and so on.
// Two more families, IGES tools and blend functions, are in SweepFamilies.cs.
// As in the rest of step 13, nothing of this counts as valid arguments: a fault is an OCCT precondition.
using System.Globalization;
using System.Reflection;
using OCCT;
using OcctSamples;

internal static partial class SweepCases
{
    private static readonly HashSet<string> PreparedTypes = new(StringComparer.Ordinal)
    {
        "Handle_GeomAdaptor_Surface", "Handle_Adaptor3d_Surface", "Handle_GeomAdaptor_TransformedSurface", "Handle_GeomAdaptor_SurfaceOfRevolution",
        "Handle_GeomAdaptor_SurfaceOfLinearExtrusion", "Adaptor3d_HSurfaceTool", "Handle_GeomAdaptor_Curve", "Handle_Adaptor3d_Curve",
        "Handle_GeomAdaptor_TransformedCurve", "Handle_BRepAdaptor_Curve", "Handle_BRepAdaptor_CompCurve", "Handle_Adaptor3d_CurveOnSurface",
        "Handle_Adaptor3d_IsoCurve", "Handle_Geom2dAdaptor_Curve", "Handle_Adaptor2d_OffsetCurve", "Handle_Adaptor2d_Curve2d", "Extrema_CurveTool",
        "HLRBRep_BCurveTool",
        "math_Matrix", "math_VectorBase_double_", "math_VectorBase_int_",
        "Handle_Geom_BSplineCurve", "Handle_Geom2d_BSplineCurve", "Handle_Law_BSpline", "Handle_Geom_BSplineSurface", "GeomConvert", "Geom2dConvert",
        "BSplCLib", "PLib", "Convert_CompPolynomialToPoles",
        "Handle_RWMesh_TriangulationSource", "Handle_RWGltf_GltfLatePrimitiveArray",
        "AppBlend_Approx", "GeomFill_AppSurf", "GeomFill_AppSweep", "BRepBlend_AppSurf", "BRepBlend_AppSurface", "Approx_SweepApproximation",
        "BlendFunc_ConstRad", "BlendFunc_EvolRad", "BlendFunc_ChAsym", "BlendFunc_Ruled",
        "FilletSurf_Builder", "FilletSurf_InternalBuilder", "BRepPrim_OneAxis", "BRepPrimAPI_MakeRevolution", "IntCurve_IntConicConic", "BRepOffset_Offset",
        "Handle_MoniTool_TypedValue", "Handle_Interface_TypedValue", "Handle_Interface_Static", "Handle_Interface_Check",
        "HLRBRep_PolyHLRToShape", "Handle_BRepFill_LocationLaw", "Handle_BRepMesh_DataStructureOfDelaun", "Handle_MAT_ListOfEdge",
        "Handle_MAT_ListOfBisector", "AppParCurves_MultiCurve", "ShapeAnalysis_WireVertex", "ShapeFix_WireSegment", "Geom2dHatch_Hatcher",
        "Hatch_Hatcher", "StdPrs_ShapeTool", "GeomInt_IntSS", "GeomPlate_BuildPlateSurface", "Transfer_TransferIterator", "OSD_File",
        "Handle_CDF_Application", "Handle_TDocStd_Application", "Handle_AppStd_Application", "Handle_AppStdL_Application", "Handle_XCAFApp_Application",
        "Handle_TObj_Application", "Handle_TDocStd_Document", "Handle_CDM_Document", "OCCTFoundationFunctions",
        // Of the first three batches; a member whose receiver is not changed here keeps that of its workflow.
        "Handle_ProjLib_ProjectedCurve", "Handle_ProjLib_CompProjectedCurve", "Handle_ChFiDS_ElSpine", "PLib_HermitJacobi", "PLib_JacobiPolynomial",
        "GeomInt_WLApprox", "BRepApprox_Approx",
    };

    // The functions of AppDef, GeomInt and BRepApprox: their argument is the vector of the ten parameters.
    private static bool IsApproximationFunction(Type type) =>
        (Named(type, "AppDef_") || Named(type, "GeomInt_") || Named(type, "BRepApprox_"))
        && (type.Name.Contains("ParFunctionOf", StringComparison.Ordinal) || type.Name == "AppDef_TheFunction");

    private static bool Named(Type type, string prefix) => type.Name.StartsWith(prefix, StringComparison.Ordinal);

    private static bool IsVec(Type type) => Named(type, "NCollection_Vec2_") || Named(type, "NCollection_Vec3_") || Named(type, "NCollection_Vec4_");

    private const string DynamicIterator = "__DynamicIterator_";

    private static bool IsGraphType(Type type) =>
        type.Namespace == "OCCT" && (Named(type, "BRepGraph") || Named(type, "Handle_BRepGraph_") || Named(type, "NCollection_ForwardRangeIterator_BRepGraph")
                                     || Named(type, "NCollection_LinearVector_BRepGraph_"));

    private static bool IsPreparedType(Type type) =>
        type.Namespace == "OCCT" && (PreparedTypes.Contains(type.Name) || IsGraphType(type) || Named(type, "Handle_Graphic3d_ArrayOf") || Named(type, "Handle_BVH_Tree")
                                     || Named(type, "NCollection_LinearVector_") || type.Name.Contains(DynamicIterator, StringComparison.Ordinal) || IsVec(type)
                                     || IsApproximationFunction(type) || IsIgesTool(type) || IsBlendFunction(type)
                                     || Named(type, "Handle_IGES") && IsModelEntity(type) || IsObjectType(type)); // The last: the fifth batch (SweepObjects.cs).

    private static Dictionary<string, Type> TypesByName() =>
        typesByName ??= ModuleTypes().Where(t => t.Namespace == "OCCT").GroupBy(t => t.Name, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => g.First(), StringComparer.Ordinal);

    // The receiver of a prepared class's member, or null: then the scene's, if the class is one a workflow makes, else a synthesized one.
    private static IDisposable? PreparedReceiver(Type type, MethodBase member, List<IDisposable> made)
    {
        if (IsObjectType(type) && ObjectReceiver(type, member, made) is { } prepared) return prepared;
        string name = type.Name, call = member.Name;
        if (Named(type, "NCollection_LinearVector_")) return Elements(type, 3, made);
        if (name.Contains(DynamicIterator, StringComparison.Ordinal))
        {
            MethodInfo create = type.GetMethods(BindingFlags.Public | BindingFlags.Static).First(m => m.Name == "Create" && m.GetParameters() is [{ } array] && array.ParameterType != type);
            return (IDisposable)create.Invoke(null, [Elements(create.GetParameters()[0].ParameterType, 3, made)])!;
        }
        if (IsVec(type)) return Ones(type);
        if (Named(type, "Handle_BVH_Tree")) return type.GetMethod("SetField_myNodeInfoBuffer") is null ? null : BvhTree(type, made);
        if (Named(type, "Handle_Graphic3d_ArrayOf")) return PrimitiveArray(type, call, made);
        if (IsGraphType(type)) return (IDisposable?)GraphValue(type, made);
        if (IsBlendFunction(type)) return (IDisposable)BlendFamily(name, made);
        if (IsApproximationFunction(type) && call is "CurveValue" or "FunctionMatrix" or "DerivativeFunctionMatrix") // After an evaluation.
        {
            var function = (IDisposable)Scene(name, made);
            type.GetMethod("Value", [typeof(math_VectorBase_double_), typeof(double).MakeByRefType()])!.Invoke(function, [ApproxParameters(made), 0.0]);
            return function;
        }
        return name switch
        {
            "Handle_GeomAdaptor_Surface" or "Handle_Adaptor3d_Surface" or "Handle_GeomAdaptor_TransformedSurface" or "Handle_GeomAdaptor_SurfaceOfRevolution"
                or "Handle_GeomAdaptor_SurfaceOfLinearExtrusion" => SurfaceAdaptor(name, call, made),
            "Handle_GeomAdaptor_Curve" or "Handle_Adaptor3d_Curve" or "Handle_GeomAdaptor_TransformedCurve" or "Handle_BRepAdaptor_Curve" or "Handle_BRepAdaptor_CompCurve"
                or "Handle_Adaptor3d_CurveOnSurface" or "Handle_Adaptor3d_IsoCurve" or "Handle_Geom2dAdaptor_Curve" or "Handle_Adaptor2d_OffsetCurve"
                or "Handle_Adaptor2d_Curve2d" => CurveAdaptor(name, CurveKind(call), made),
            "math_Matrix" => Matrix(3, made),
            "math_VectorBase_double_" => Vector(made, 1, 2, 3),
            "math_VectorBase_int_" => IntVector(3, made),
            "Handle_Geom_BSplineCurve" => SplineCurve(Periodic(call), made),
            "Handle_Geom2d_BSplineCurve" => SplineCurve2d(Periodic(call), made),
            "Handle_Law_BSpline" => SplineLaw(Periodic(call), made),
            "Handle_Geom_BSplineSurface" => SplineSurface(Periodic(call), made),
            "Convert_CompPolynomialToPoles" => new Convert_CompPolynomialToPoles(1, 1, 1, Reals(made, 0, 1), Reals(made, 0, 1), Reals(made, 0, 1)),
            "Handle_RWMesh_TriangulationSource" or "Handle_RWGltf_GltfLatePrimitiveArray" => LateTriangulation(name, made),
            "AppBlend_Approx" or "GeomFill_AppSurf" or "GeomFill_AppSweep" or "BRepBlend_AppSurf" or "BRepBlend_AppSurface" or "Approx_SweepApproximation" =>
                Approximation(name, call, made),
            "BlendFunc_ConstRad" or "BlendFunc_EvolRad" or "BlendFunc_ChAsym" or "BlendFunc_Ruled" => (IDisposable)Blend(name, made),
            _ => PreparedOther(name, call, made),
        };
    }

    // An argument chosen for the member, or null: then one of the scene or a synthesized one.
    private static object? PreparedArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        Type t = parameter.ParameterType;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (IsObjectType(type) && ObjectArgument(type, member, parameter, receiver, made) is { } chosen) return chosen;
        if (t.IsByRef) return null;
        if (Named(type, "Handle_IGES") && IsModelEntity(type)) return call == "Init" ? EntityContent(t, type.Name, 0, made) : null;
        if (IsIgesTool(type)) return IgesArgument(type, call, name, t, made);
        if (IsBlendFunction(type)) return FamilyArgument(member, parameter, receiver, made);
        if (Named(type, "NCollection_LinearVector_") && call == "Erase") return name == "theTo" ? 2UL : 0UL;
        if (IsGraphType(type) || IsGraphType(t)) return IsGraphType(t) ? GraphValue(t, made) : null;
        if (IsVec(t) && (IsVec(type) || owner == "OCCTFoundationFunctions")) return Ones(t);
        if (Named(type, "Handle_Graphic3d_ArrayOf"))
            return t.Name switch
            {
                "Int32" when name.StartsWith("theVertexIndex", StringComparison.Ordinal) && name.Length == 15 => name[^1] - '0',
                "Int32" when name == "theVertexUpper" => 4,
                "NCollection_Vec3_int_" => new NCollection_Vec3_int_(1, 2, 3),
                "NCollection_Vec4_int_" => new NCollection_Vec4_int_(1, 2, 3, 4),
                _ => null,
            };
        switch (owner)
        {
            case "Adaptor3d_HSurfaceTool" when t.Name == "Handle_Adaptor3d_Surface":
                return SurfaceAdaptor(t.Name, call, made);
            case "Extrema_CurveTool" when t.Name == "Handle_Adaptor3d_Curve":
            case "HLRBRep_BCurveTool" when t.Name == "Handle_BRepAdaptor_Curve":
                return CurveAdaptor(t.Name, CurveKind(call), made);
            case "math_Matrix" or "math_VectorBase_double_" or "math_VectorBase_int_":
                int size = call == "Set" ? 1 : 3;
                return t.Name switch
                {
                    "math_Matrix" => Matrix(size, made),
                    "math_VectorBase_double_" => size == 1 ? Vector(made, 1) : Vector(made, 1, 2, 3),
                    "math_VectorBase_int_" => IntVector(size, made),
                    _ => null,
                };
            case "Handle_Geom_BSplineCurve" or "Handle_Geom2d_BSplineCurve" or "Handle_Law_BSpline" or "Handle_Geom_BSplineSurface" or "GeomConvert" or "Geom2dConvert":
                return SplineArgument(member, name, t, made);
            case "BSplCLib" or "PLib":
                return PolynomialArgument(owner, member, name, t, made);
            case "Convert_CompPolynomialToPoles":
                return t.Name switch // One linear polynomial of one dimension on [0, 1].
                {
                    "NCollection_Array1_int" => Integers(made, name == "Continuity" ? 0 : 2),
                    "NCollection_Array1_double" => Reals(made, 0, 1),
                    "NCollection_Array2_double" => UnitIntervals(made),
                    "Handle_NCollection_HArray1_int" => Handle_NCollection_HArray1_int.Create(Integers(made, name == "theMults" ? [2, 2] : [2])),
                    _ => null,
                };
            case "Handle_RWMesh_TriangulationSource" or "Handle_RWGltf_GltfLatePrimitiveArray":
                return t.Name == "Handle_NCollection_HArray1_float" ? Handle_NCollection_HArray1_float.Create(1, 9) : null;
            case "AppBlend_Approx" or "GeomFill_AppSurf" or "GeomFill_AppSweep" or "BRepBlend_AppSurf" or "BRepBlend_AppSurface" or "Approx_SweepApproximation":
                return ApproximationArgument(name, t, receiver, made);
            case "BlendFunc_ConstRad" or "BlendFunc_EvolRad" or "BlendFunc_ChAsym" or "BlendFunc_Ruled":
                return BlendArgument(call, name, t, receiver, made);
            case "IntCurve_IntConicConic":
                return t.Name == "IntRes2d_Domain" ? ConicDomain((IDisposable)Conic(member.GetParameters()[parameter.Position - 1], made), made)
                    : t == typeof(double) ? 1e-7 : Conic(parameter, made);
            case "BRepOffset_Offset":
                return OffsetArgument(name, t, made);
            case "GeomInt_WLApprox" or "BRepApprox_Approx":
                return name switch { "indicemin" => 1, "indicemax" => 10, _ => null };
            case "PLib_HermitJacobi" or "PLib_JacobiPolynomial": // Work degree 10; 15 Gauss points, of which 0 to 7 are kept.
                return t.Name switch
                {
                    "NCollection_Array1_double" => Keep(new NCollection_Array1_double(0, call == "Points" ? 7 : 10), made),
                    "NCollection_Array2_double" => Keep(new NCollection_Array2_double(0, 7, 0, 10), made),
                    "Int32" => name switch { "theNbGaussPoints" => 15, "Degree" => 10, _ => null },
                    "Double" => 0.5,
                    _ => null,
                };
            default:
                if (IsApproximationFunction(type) && t.Name == "math_VectorBase_double_") return ApproxParameters(made);
                return OtherArgument(owner, member, name, t, made);
        }
    }

    // ---- Collections and vectors

    // Elements of the type that the class's Append or sized constructor takes; a list or array of that many.
    private static IDisposable Elements(Type type, int count, List<IDisposable> made)
    {
        ConstructorInfo? sized = type.GetConstructors().FirstOrDefault(c => c.GetParameters() is [{ } size, { } value] && size.ParameterType == typeof(ulong)
                                                                            && value.Name == "theValue");
        if (sized != null)
        {
            Type element = sized.GetParameters()[1].ParameterType;
            return Keep((IDisposable)sized.Invoke([(ulong)count, IsGraphType(element) && GraphValue(element, made) is { } graph ? graph : Synthesize(element, made)]), made);
        }
        IDisposable list = Keep((IDisposable)Activator.CreateInstance(type)!, made);
        MethodInfo append = type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly).First(m => m.Name == "Append" && m.GetParameters().Length == 1);
        for (int i = 0; i < count; i++)
            if (append.Invoke(list, [Synthesize(append.GetParameters()[0].ParameterType, made)]) is IDisposable added) made.Add(added);
        return list;
    }

    private static IDisposable Ones(Type vector)
    {
        ConstructorInfo components = vector.GetConstructors().Where(c => c.GetParameters().Length > 0 && c.GetParameters().All(p => p.ParameterType.IsPrimitive && !IsRaw(p.ParameterType)))
            .OrderByDescending(c => c.GetParameters().Length).First();
        return (IDisposable)components.Invoke([.. components.GetParameters().Select(p => p.ParameterType == typeof(bool) ? true
            : Convert.ChangeType(1, p.ParameterType, CultureInfo.InvariantCulture))]);
    }

    // Three nodes: the buffers of the nodes' boxes and children, as a builder fills them.
    private static IDisposable BvhTree(Type type, List<IDisposable> made)
    {
        IDisposable tree = Keep((IDisposable)CreateDefault(type), made);
        foreach (string field in (string[])["SetField_myMinPointBuffer", "SetField_myMaxPointBuffer", "SetField_myNodeInfoBuffer"])
        {
            MethodInfo set = type.GetMethod(field)!;
            set.Invoke(tree, [Elements(set.GetParameters()[0].ParameterType, 3, made)]);
        }
        return tree;
    }

    private static math_Matrix Matrix(int size, List<IDisposable> made)
    {
        var matrix = Keep(new math_Matrix(1, size, 1, size, 1.0), made);
        for (int i = 1; i <= size; i++) matrix.SetValueMutable(i, i, size + 1); // Regular.
        return matrix;
    }

    private static math_VectorBase_double_ Vector(List<IDisposable> made, params double[] values)
    {
        var vector = Keep(new math_VectorBase_double_(1, values.Length), made);
        for (int i = 1; i <= values.Length; i++) vector.SetValueMutable(i, values[i - 1]);
        return vector;
    }

    private static math_VectorBase_int_ IntVector(int size, List<IDisposable> made) => Keep(new math_VectorBase_int_(1, size, 1), made);

    private static NCollection_Array2_double UnitIntervals(List<IDisposable> made)
    {
        var intervals = Keep(new NCollection_Array2_double(1, 1, 1, 2), made);
        intervals.SetValue(1, 1, 0);
        intervals.SetValue(1, 2, 1);
        return intervals;
    }

    private static NCollection_Array1_gp_Pnt Points(int count, List<IDisposable> made)
    {
        var points = Keep(new NCollection_Array1_gp_Pnt(1, count), made);
        for (int i = 1; i <= count; i++) points.SetValue(i, Keep(new gp_Pnt(i, i * i, 0), made));
        return points;
    }

    private static NCollection_Array1_gp_Pnt2d Points2d(int count, List<IDisposable> made)
    {
        var points = Keep(new NCollection_Array1_gp_Pnt2d(1, count), made);
        for (int i = 1; i <= count; i++) points.SetValue(i, Keep(new gp_Pnt2d(i, i * i), made));
        return points;
    }

    private static NCollection_Array2_gp_Pnt Grid(int rows, int columns, List<IDisposable> made)
    {
        var points = Keep(new NCollection_Array2_gp_Pnt(1, rows, 1, columns), made);
        for (int i = 1; i <= rows; i++)
            for (int j = 1; j <= columns; j++) points.SetValue(i, j, Keep(new gp_Pnt(i, j, i * j), made));
        return points;
    }

    private static NCollection_Array2_double GridWeights(int rows, int columns, List<IDisposable> made)
    {
        var weights = Keep(new NCollection_Array2_double(1, rows, 1, columns), made);
        for (int i = 1; i <= rows; i++)
            for (int j = 1; j <= columns; j++) weights.SetValue(i, j, i == 2 && j == 2 ? 2 : 1);
        return weights;
    }

    private static NCollection_Array1_double Weights(int count, List<IDisposable> made) => Reals(made, [.. Enumerable.Range(1, count).Select(i => i == 2 ? 2.0 : 1.0)]);

    // ---- B-splines: degree 2, knots 0, 1, 2; multiplicities 3, 1, 3 and four poles, or periodic 2, 1, 2 and three poles

    private static bool Periodic(string member) => member is "Period" or "UPeriod" or "VPeriod" or "SetOrigin" or "SetUOrigin" or "SetVOrigin";

    private static NCollection_Array1_double Knots(List<IDisposable> made) => Reals(made, 0, 1, 2);

    private static NCollection_Array1_int Multiplicities(bool periodic, List<IDisposable> made) => periodic ? Integers(made, 2, 1, 2) : Integers(made, 3, 1, 3);

    private static Handle_Geom_BSplineCurve SplineCurve(bool periodic, List<IDisposable> made) =>
        Keep(Handle_Geom_BSplineCurve.Create(Points(periodic ? 3 : 4, made), Weights(periodic ? 3 : 4, made), Knots(made), Multiplicities(periodic, made), 2, periodic), made);

    private static Handle_Geom2d_BSplineCurve SplineCurve2d(bool periodic, List<IDisposable> made) =>
        Keep(Handle_Geom2d_BSplineCurve.Create(Points2d(periodic ? 3 : 4, made), Weights(periodic ? 3 : 4, made), Knots(made), Multiplicities(periodic, made), 2, periodic), made);

    private static Handle_Law_BSpline SplineLaw(bool periodic, List<IDisposable> made) =>
        Keep(Handle_Law_BSpline.Create(Reals(made, periodic ? [1, 2, 3] : [1, 2, 3, 4]), Weights(periodic ? 3 : 4, made), Knots(made), Multiplicities(periodic, made), 2, periodic), made);

    private static Handle_Geom_BSplineSurface SplineSurface(bool periodic, List<IDisposable> made)
    {
        int poles = periodic ? 3 : 4;
        return Keep(Handle_Geom_BSplineSurface.Create(Grid(poles, poles, made), GridWeights(poles, poles, made), Knots(made), Knots(made), Multiplicities(periodic, made),
                                                      Multiplicities(periodic, made), 2, 2, periodic, periodic), made);
    }

    private static object? SplineArgument(MethodBase member, string name, Type t, List<IDisposable> made)
    {
        string call = member.Name;
        ParameterInfo[] parameters = member.GetParameters();
        // Synthesized Boolean arguments are true, so a form with a Periodic argument makes a periodic curve or direction.
        bool uPeriodic = parameters.Any(p => p.Name is "Periodic" or "UPeriodic"), vPeriodic = parameters.Any(p => p.Name == "VPeriodic");
        bool periodic = name.StartsWith('V') ? vPeriodic : uPeriodic, insert = call.StartsWith("Insert", StringComparison.Ordinal);
        int rows = uPeriodic ? 3 : 4, columns = vPeriodic ? 3 : 4;
        switch (t.Name)
        {
            case "Handle_Geom_BSplineCurve": return SplineCurve(false, made);
            case "Handle_Geom2d_BSplineCurve": return SplineCurve2d(false, made);
            case "Handle_Geom_BSplineSurface": return SplineSurface(false, made);
            case "NCollection_Array1_opencascade__handle_Geom_BSplineCurve": // Concat...: from index 0, with the tolerance of the one joint.
                var curves = Keep(new NCollection_Array1_opencascade__handle_Geom_BSplineCurve(0, 1), made);
                for (int i = 0; i < 2; i++) curves.SetValue(i, SplineCurve(false, made));
                return curves;
            case "NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve":
                var curves2d = Keep(new NCollection_Array1_opencascade__handle_Geom2d_BSplineCurve(0, 1), made);
                for (int i = 0; i < 2; i++) curves2d.SetValue(i, SplineCurve2d(false, made));
                return curves2d;
            case "NCollection_Array1_double" when name == "ArrayOfToler": return Keep(new NCollection_Array1_double(0, 0), made);
            case "NCollection_Array2_gp_Pnt": return Grid(rows, columns, made);
            case "NCollection_Array2_double": return GridWeights(rows, columns, made);
            case "NCollection_Array1_gp_Pnt": return Points(rows, made);
            case "NCollection_Array1_gp_Pnt2d": return Points2d(rows, made);
            case "NCollection_Array1_int": return insert ? Integers(made, 1) : Multiplicities(periodic, made);
            case "NCollection_Array1_double":
                if (name == "Poles") return Reals(made, rows == 3 ? [1, 2, 3] : [1, 2, 3, 4]);
                if (name.Contains("Weights", StringComparison.Ordinal)) return Weights(rows, made);
                if (call.EndsWith("KnotSequence", StringComparison.Ordinal)) return Reals(made, new double[7]);
                return insert ? Reals(made, 0.5) : call.StartsWith("Set", StringComparison.Ordinal) ? Reals(made, 0, 1, 3) : Knots(made);
            case "Int32":
                return name switch
                {
                    "ToK2" or "ToUK2" or "ToVK2" or "Degree" or "UDegree" or "VDegree" => 2,
                    "Index" when call.StartsWith("Remove", StringComparison.Ordinal) || Periodic(call) => 2,
                    "M" => 0,
                    _ => null,
                };
            case "Double":
                return name switch
                {
                    "U" or "V" => Periodic(call) ? 1.0 : 0.5,
                    "Tolerance" => 1e10, // Whatever the curve becomes, the knot goes.
                    "Tol" or "ParametricTolerance" => 1e-7,
                    _ => null,
                };
        }
        return null;
    }

    private static object? PolynomialArgument(string owner, MethodBase member, string name, Type t, List<IDisposable> made)
    {
        string call = member.Name;
        ParameterInfo[] parameters = member.GetParameters();
        if (owner == "PLib")
        {
            // Three poles; the flat array holds their coordinates (and weights).
            int flat = parameters.Any(p => p.Name == "Weights") ? 1 : 0;
            bool hermite = call == "HermiteInterpolate"; // One dimension, first derivatives at both ends: four coefficients from 0.
            return name switch
            {
                "FP" => Reals(made, [.. Enumerable.Range(1, 3 * (flat + (parameters.Any(p => p.ParameterType.Name == "NCollection_Array1_gp_Pnt") ? 3 : 2))).Select(i => (double)i)]),
                "FirstConstr" or "LastConstr" when hermite => Keep(new NCollection_Array2_double(1, 1, 0, 1), made),
                "Coefficients" when hermite => Keep(new NCollection_Array1_double(0, 3), made),
                "FirstParameter" when hermite => 0.0,
                _ => null,
            };
        }
        bool unperiodize = call == "Unperiodize", cache = call == "BuildCache", sequence = call == "KnotSequence";
        int poles = unperiodize ? 3 : 4;
        double[] Count(int count) => [.. Enumerable.Range(1, count).Select(i => (double)i)];
        switch (t.Name)
        {
            case "NCollection_Array1_gp_Pnt": return Points(name == "CachePoles" ? 3 : name == "NewPoles" ? 4 : poles, made);
            case "NCollection_Array1_gp_Pnt2d": return Points2d(name == "CachePoles" ? 3 : name == "NewPoles" ? 4 : poles, made);
            case "NCollection_Array2_double":
                return cache ? Keep(new NCollection_Array2_double(1, 3, 1, parameters.Any(p => p.ParameterType.Name == "NCollection_Array1_gp_Pnt") ? 4 : 3), made) : null;
            case "NCollection_Array1_int":
                return name switch
                {
                    "ContactOrderArray" => Integers(made, 0, 0, 0, 0),
                    "NewMults" => unperiodize ? Integers(made, 1, 2, 1, 2, 1) : Integers(made, 3, 1, 3),
                    "Mults" when unperiodize || sequence && parameters.Any(p => p.Name == "Degree") => Integers(made, 2, 1, 2),
                    "Mults" when sequence && parameters.Any(p => p.Name == "Periodic") => Integers(made, 1, 1, 1),
                    "Mults" => Integers(made, 3, 1, 3),
                    _ => null,
                };
            case "NCollection_Array1_double":
                return name switch
                {
                    "FlatKnots" or "theFlatKnots" or "BSplineFlatKnots" => Reals(made, 0, 0, 0, 1, 2, 2, 2),
                    "Parameters" => Reals(made, 0, 0.5, 1.5, 2),
                    "Knots" => Knots(made),
                    "NewKnots" => unperiodize ? Reals(made, -1, 0, 1, 2, 3) : Reals(made, 0, 1, 2),
                    "KnotSeq" => Reals(made, new double[parameters.Any(p => p.Name == "Degree") || parameters.All(p => p.Name != "Periodic") ? 7 : 5]),
                    "Weights" or "theWeights" => Weights(poles, made),
                    "CacheWeights" => Weights(3, made),
                    "NewWeights" => Weights(4, made),
                    "Poles" => Reals(made, Count(poles)),
                    "NewPoles" => Reals(made, Count(4)),
                    _ => null,
                };
            case "Int32":
                return name switch
                {
                    "Degree" or "theDegree" or "BSplineDegree" or "NewDegree" => 2,
                    "Index2" => 4,
                    "theSpanIndex" => 3,
                    _ => null,
                };
            case "Double":
                return name is "U" or "theParameter" ? 0.5 : null;
            case "Boolean":
                return cache ? false : null;
        }
        return null;
    }

    // ---- Adaptors

    private static IDisposable SurfaceAdaptor(string name, string call, List<IDisposable> made)
    {
        string kind = AdaptorSurface(call) ?? "plane";
        switch (name)
        {
            case "Handle_GeomAdaptor_Surface":
                return Handle_GeomAdaptor_Surface.Create(KindSurface(kind, made), 0, 1, 0, 1);
            case "Handle_GeomAdaptor_TransformedSurface":
                return Handle_GeomAdaptor_TransformedSurface.Create(KindSurface(kind, made), 0, 1, 0, 1, Keep(new gp_Trsf(), made));
            case "Handle_GeomAdaptor_SurfaceOfRevolution": // Around the z axis; the kind follows from the basis curve.
                string basis = call is "VDegree" or "NbVPoles" or "NbVKnots" or "IsVRational" ? "bspline" : kind switch
                {
                    "cylinder" => "parallel", "cone" => "inclined", "sphere" => "meridian", "torus" => "meridian off the axis", _ => "line",
                };
                return Handle_GeomAdaptor_SurfaceOfRevolution.Create((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", basis, made), Keep(new gp_Ax1(), made));
            case "Handle_GeomAdaptor_SurfaceOfLinearExtrusion": // Along z: of a line a plane, of a circle a cylinder.
                string section = call is "UDegree" or "NbUPoles" or "NbUKnots" or "IsURational" ? "bspline" : kind == "cylinder" ? "circle" : "line";
                return Handle_GeomAdaptor_SurfaceOfLinearExtrusion.Create((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", section, made),
                                                                         Keep(new gp_Dir(0, 0, 1), made));
            default:
                var surface = Keep(Handle_GeomAdaptor_Surface.Create(KindSurface(kind, made), 0, 1, 0, 1), made);
                return Keep(SceneUpcast(surface, surface.AsAdaptor3d_Surface()), made);
        }
    }

    private static string CurveKind(string member) => member switch
    {
        "Circle" => "circle",
        "Ellipse" => "ellipse",
        "Hyperbola" => "hyperbola",
        "Parabola" => "parabola",
        "Bezier" => "bezier",
        "BSpline" or "NbKnots" or "NbPoles" or "Degree" or "IsRational" => "bspline",
        "OffsetCurve" => "offset",
        _ => "line",
    };

    private static Handle_Geom_Curve KindCurve(string kind, List<IDisposable> made)
    {
        gp_Ax2 frame = Keep(new gp_Ax2(), made);
        gp_Ax2 Meridian(double x) => Keep(new gp_Ax2(Keep(new gp_Pnt(x, 0, 0), made), Keep(new gp_Dir(0, -1, 0), made)), made); // In the plane y = 0.
        Handle_Geom_Curve Line(double x, double z) =>
            Keep(Keep(Handle_Geom_Line.Create(Keep(new gp_Pnt(5, 0, 0), made), Keep(new gp_Dir(x, 0, z), made)), made).AsGeom_Curve(), made);
        Handle_Geom_Curve Circle(gp_Ax2 axes, double radius) => Keep(Keep(Handle_Geom_Circle.Create(axes, radius), made).AsGeom_Curve(), made);
        return kind switch
        {
            "circle" => Circle(frame, 5),
            "meridian" => Circle(Meridian(0), 5),
            "meridian off the axis" => Circle(Meridian(10), 5),
            "ellipse" => Keep(Keep(Handle_Geom_Ellipse.Create(frame, 6, 3), made).AsGeom_Curve(), made),
            "hyperbola" => Keep(Keep(Handle_Geom_Hyperbola.Create(frame, 2, 1), made).AsGeom_Curve(), made),
            "parabola" => Keep(Keep(Handle_Geom_Parabola.Create(frame, 1), made).AsGeom_Curve(), made),
            "bezier" => Keep(Keep(Handle_Geom_BezierCurve.Create(Points(3, made)), made).AsGeom_Curve(), made),
            "bspline" => Keep(SplineCurve(false, made).AsGeom_Curve(), made),
            "offset" => Keep(Keep(Handle_Geom_OffsetCurve.Create(Circle(frame, 5), 1, Keep(new gp_Dir(0, 0, 1), made)), made).AsGeom_Curve(), made),
            "parallel" => Line(0, 1),
            "inclined" => Line(1, 1),
            _ => Line(1, 0),
        };
    }

    private static Handle_Geom2d_Curve KindCurve2d(string kind, List<IDisposable> made)
    {
        gp_Ax2d axis = Keep(new gp_Ax2d(), made);
        return kind switch
        {
            "circle" => Keep(Keep(Handle_Geom2d_Circle.Create(axis, 5), made).AsGeom2d_Curve(), made),
            "ellipse" => Keep(Keep(Handle_Geom2d_Ellipse.Create(axis, 6, 3), made).AsGeom2d_Curve(), made),
            "hyperbola" => Keep(Keep(Handle_Geom2d_Hyperbola.Create(axis, 2, 1), made).AsGeom2d_Curve(), made),
            "parabola" => Keep(Keep(Handle_Geom2d_Parabola.Create(axis, 1), made).AsGeom2d_Curve(), made),
            "bezier" => Keep(Keep(Handle_Geom2d_BezierCurve.Create(Points2d(3, made)), made).AsGeom2d_Curve(), made),
            "bspline" => Keep(SplineCurve2d(false, made).AsGeom2d_Curve(), made),
            _ => Keep(Keep(Handle_Geom2d_Line.Create(axis), made).AsGeom2d_Curve(), made),
        };
    }

    private static IDisposable CurveAdaptor(string name, string kind, List<IDisposable> made)
    {
        TopoDS_Edge Edge() => Keep(Keep(new BRepBuilderAPI_MakeEdge(KindCurve(kind, made), 0, 1), made).Edge(), made);
        Handle_Adaptor2d_Curve2d Curve2d()
        {
            var curve2d = Keep(Handle_Geom2dAdaptor_Curve.Create(KindCurve2d(kind, made), 0, 1), made);
            return Keep(SceneUpcast(curve2d, curve2d.AsAdaptor2d_Curve2d()), made);
        }
        switch (name)
        {
            case "Handle_GeomAdaptor_Curve": return Handle_GeomAdaptor_Curve.Create(KindCurve(kind, made), 0, 1);
            case "Handle_GeomAdaptor_TransformedCurve": return Handle_GeomAdaptor_TransformedCurve.Create(KindCurve(kind, made), 0, 1, Keep(new gp_Trsf(), made));
            case "Handle_BRepAdaptor_Curve": return Handle_BRepAdaptor_Curve.Create(Edge());
            case "Handle_BRepAdaptor_CompCurve": return Handle_BRepAdaptor_CompCurve.Create(Keep(Keep(new BRepBuilderAPI_MakeWire(Edge()), made).Wire(), made));
            case "Handle_Geom2dAdaptor_Curve": return Handle_Geom2dAdaptor_Curve.Create(KindCurve2d(kind, made), 0, 1);
            case "Handle_Adaptor2d_Curve2d": return Curve2d();
            case "Handle_Adaptor2d_OffsetCurve": return Handle_Adaptor2d_OffsetCurve.Create(Curve2d(), 0); // Offset 0 keeps the kind.
            case "Handle_Adaptor3d_CurveOnSurface": // On a plane the curve keeps the kind of its 2D curve.
                return Handle_Adaptor3d_CurveOnSurface.Create(Curve2d(), (Handle_Adaptor3d_Surface)SurfaceAdaptor("Handle_Adaptor3d_Surface", "Plane", made));
            case "Handle_Adaptor3d_IsoCurve":
                bool patch = kind is "bezier" or "bspline";
                Handle_Geom_Surface geometry = patch ? KindSurface(kind, made)
                    : Keep(Keep(Handle_Geom_SurfaceOfLinearExtrusion.Create(KindCurve(kind, made), Keep(new gp_Dir(0, 0, 1), made)), made).AsGeom_Surface(), made);
                var adaptor = Keep(Handle_GeomAdaptor_Surface.Create(geometry, 0, 1, 0, 1), made);
                return Handle_Adaptor3d_IsoCurve.Create(Keep(SceneUpcast(adaptor, adaptor.AsAdaptor3d_Surface()), made), patch ? GeomAbs_IsoType.GeomAbs_IsoU : GeomAbs_IsoType.GeomAbs_IsoV, 0.5);
            default:
                var curve = Keep(Handle_GeomAdaptor_Curve.Create(KindCurve(kind, made), 0, 1), made);
                return Keep(SceneUpcast(curve, curve.AsAdaptor3d_Curve()), made);
        }
    }

    // ---- Arrays of primitives and triangulations that are loaded later

    private static IDisposable PrimitiveArray(Type type, string call, List<IDisposable> made)
    {
        const int vertices = 8, bounds = 2, edges = 12, flags = 0x01 | 0x02 | 0x10; // Vertex normals and colours, bound colours.
        IDisposable made1;
        if (type.Name == "Handle_Graphic3d_ArrayOfPrimitives")
        {
            Graphic3d_TypeOfPrimitiveArray primitive = call.Contains("Triangle", StringComparison.Ordinal) ? Graphic3d_TypeOfPrimitiveArray.Graphic3d_TOPA_TRIANGLES
                : call is "AddSegmentEdges" or "AddPolylineEdges" ? Graphic3d_TypeOfPrimitiveArray.Graphic3d_TOPA_SEGMENTS
                : call == "AddQuadEdges" ? Graphic3d_TypeOfPrimitiveArray.Graphic3d_TOPA_QUADRANGLES : Graphic3d_TypeOfPrimitiveArray.Graphic3d_TOPA_POLYGONS;
            made1 = Handle_Graphic3d_ArrayOfPrimitives.CreateArray(primitive, vertices, bounds, edges, flags);
        }
        else
        {
            MethodInfo create = type.GetMethods(BindingFlags.Public | BindingFlags.Static)
                .Where(m => m.Name == "Create" && m.GetParameters() is { Length: > 0 } p && p.All(x => x.ParameterType == typeof(int)) && p[^1].Name == "theArrayFlags").First();
            made1 = (IDisposable)create.Invoke(null, [.. create.GetParameters().Select(p => (object)(p.Name switch
            {
                "theMaxVertexs" => vertices, "theMaxEdges" => edges, "theArrayFlags" => flags, _ => bounds,
            }))])!;
        }
        Keep(made1, made);
        // Every class of the family declares the base class's members itself.
        object? Call(string name, params object[] arguments) => type.GetMethod(name, [.. arguments.Select(a => a.GetType())])!.Invoke(made1, arguments);
        gp_Dir normal = Keep(new gp_Dir(0, 0, 1), made);
        for (int i = 0; i < vertices; i++) Call("AddVertex", Keep(new gp_Pnt(i % 4, i / 4, 0), made), normal);
        if (call is "Edge" or "AddBound" || call.StartsWith("Bound", StringComparison.Ordinal))
            for (int i = 1; i <= 4; i++) Try(() => Call("AddEdge", i));
        if (call.StartsWith("Bound", StringComparison.Ordinal)) Try(() => Call("AddBound", 4, Keep(new Quantity_Color(), made)));
        return made1;
    }

    private static IDisposable LateTriangulation(string name, List<IDisposable> made)
    {
        IDisposable late = name == "Handle_RWMesh_TriangulationSource" ? Handle_RWMesh_TriangulationSource.Create()
            : Handle_RWGltf_GltfLatePrimitiveArray.Create(Keep(new TCollection_AsciiString("id"), made), Keep(new TCollection_AsciiString("name"), made));
        Keep(late, made);
        object? Call(string member, params object[] arguments) => late.GetType().GetMethod(member, [.. arguments.Select(a => a.GetType())])!.Invoke(late, arguments);
        Call("ResizeNodes", 3, false);
        Call("ResizeTriangles", 1, false);
        Call("ResizeEdges", 3, false);
        for (int i = 1; i <= 3; i++)
        {
            Call("SetNode", i, Keep(new gp_Pnt(i == 2 ? 1 : 0, i == 3 ? 1 : 0, 0), made));
            Call("SetEdge", i, i);
        }
        Call("SetTriangle", 1, Keep(new Poly_Triangle(1, 2, 3), made));
        Call("AddNormals");
        Call("AddUVNodes");
        for (int i = 1; i <= 3; i++) Call("SetNormal", i, Keep(new gp_Dir(0, 0, 1), made));
        return late;
    }

    // ---- The BRepGraph family

    private static Dictionary<Type, List<MethodInfo>>? graphMembers; // By what they return.
    private static readonly HashSet<Type> GraphOpen = [];
    private static readonly string[] GraphChanges = ["Set", "Remove", "Clear", "Operator", "Append", "Add", "Insert", "Reset", "Bump", "Begin", "End", "Commit", "Erase", "Copy",
                                                     "Unregister", "Register", "Replace", "Create", "Share", "Get"];

    private static BRepGraph Graph(List<IDisposable> made)
    {
        if (scene!.TryGetValue("BRepGraph", out object? known)) return (BRepGraph)known;
        var builder = Keep(new BRep_Builder(), made);
        var solids = Keep(new TopoDS_CompSolid(), made);
        builder.MakeCompSolid(solids);
        builder.Add(solids, S<TopoDS_Shape>("TopoDS_Shape", made));
        builder.Add(solids, S<TopoDS_Shape>("box2", made));
        var compound = Keep(new TopoDS_Compound(), made);
        builder.MakeCompound(compound);
        builder.Add(compound, solids);
        builder.Add(compound, Keep(Keep(new BRepPrimAPI_MakeBox(Keep(new gp_Pnt(50, 0, 0), made), 10, 20, 30), made).Shape(), made));
        var graph = Keep(new BRepGraph(), made);
        BRepGraphInc_Populate.Perform(graph, compound, false);
        scene["BRepGraph"] = graph;
        var solid = Keep(BRepGraph_NodeId_Typed_BRepGraph_NodeId_Kind_Solid_.Start(), made);
        var products = Keep(Keep(graph.Editor(), made).Products(), made);
        products.AppendDocumentRoot(Keep(products.Add(Keep(solid.OperatorConvertTo_BRepGraph_NodeId(), made)), made));
        return graph;
    }

    private static object? GraphValue(Type type, List<IDisposable> made)
    {
        if (scene!.TryGetValue("graph " + type.Name, out object? known)) return known;
        if (!GraphOpen.Add(type)) return null;
        try
        {
            object? value = MakeGraphValue(type, made);
            if (value == null || IsNullHandle(value)) return null;
            // An instance of a definition: the first definition of its kind (the default one is none).
            if (Named(type, "BRepGraphInc_Instance_") && type.GetMethod("SetField_DefId") is { } define && GraphValue(define.GetParameters()[0].ParameterType, made) is { } first)
                define.Invoke(value, [first]);
            if (!made.Any(m => ReferenceEquals(m, value))) made.Add((IDisposable)value);
            return scene["graph " + type.Name] = value;
        }
        finally { GraphOpen.Remove(type); }
    }

    private static object? MakeGraphValue(Type type, List<IDisposable> made)
    {
        string name = type.Name;
        if (type.IsAbstract && type.IsSealed || !typeof(IDisposable).IsAssignableFrom(type)) return null;
        switch (name)
        {
            case "BRepGraph": return Graph(made);
            case "BRepGraph_NodeId":
                Graph(made);
                return Keep(BRepGraph_NodeId_Typed_BRepGraph_NodeId_Kind_Face_.Start(), made).OperatorConvertTo_BRepGraph_NodeId();
            case "BRepGraphInc_Storage":
                var storage = new BRepGraphInc_Storage();
                for (int i = 0; i < 2; i++)
                    foreach (MethodInfo append in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                                 .Where(m => m.Name.StartsWith("Append", StringComparison.Ordinal) && m.GetParameters().Length == 0).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                        if (append.Invoke(storage, null) is IDisposable added) made.Add(added);
                return storage;
            case "BRepGraphInc_BitFlags":
                var flags = new BRepGraphInc_BitFlags();
                flags.Resize(8);
                return flags;
            case "BRepGraph_UsagePath":
                var path = new BRepGraph_UsagePath();
                for (int i = 0; i < 3; i++) path.Append(Keep(new BRepGraph_UsagePath_Step(), made));
                return path;
            case "BRepGraph_LayerDeferred_Entry_RepresentationStorage":
                var representations = new BRepGraph_LayerDeferred_Entry_RepresentationStorage();
                for (int i = 0; i < 2; i++) representations.Append(Keep(new BRepGraph_LayerDeferred_Representation(), made));
                return representations;
        }
        if (type.GetMethod("Start", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is { } start && start.ReturnType == type)
        {
            Graph(made);
            return start.Invoke(null, null); // The first identifier of its kind.
        }
        if (Named(type, "NCollection_LinearVector_")) return Elements(type, 1, made);
        // A layer that the graph registers, by its class.
        if (Named(type, "Handle_BRepGraph_Layer")
            && type.GetMethod("DownCast", BindingFlags.Public | BindingFlags.Static, [typeof(Handle_BRepGraph_Layer)]) is { } cast)
        {
            using var layers = BRepGraph_LayerIterator.Create(Keep(Graph(made).LayerRegistry(), made));
            for (; layers.More(); layers.Next())
                if (cast.Invoke(null, [Keep(layers.Value(), made)]) is { } layer && !IsNullHandle(layer)) return layer;
        }
        // A cache that the graph's registry holds.
        if (Named(type, "Handle_BRepGraph_Cache") && type.Name != "Handle_BRepGraph_Cache"
            && type.GetMethod("DownCast", BindingFlags.Public | BindingFlags.Static, [typeof(Handle_BRepGraph_Cache)]) is { } found)
        {
            var registry = Keep(Graph(made).CacheRegistry(), made);
            for (uint slot = 0; slot < registry.NbCaches(); slot++)
                if (found.Invoke(null, [Keep(registry.Cache(slot), made)]) is { } cache && !IsNullHandle(cache)) return cache;
            if (type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is { } fresh && type.GetMethod("AsBRepGraph_Cache", Type.EmptyTypes) is { } general)
            {
                var cache = (IDisposable)fresh.Invoke(null, null)!;
                registry.Register(Keep((Handle_BRepGraph_Cache)general.Invoke(cache, null)!, made));
                return cache;
            }
        }
        bool Reached(ParameterInfo p) => !p.ParameterType.IsByRef && IsGraphType(p.ParameterType) && p.ParameterType != type;
        object? Invoke(MethodBase member, object? on)
        {
            var arguments = new List<object?>();
            foreach (ParameterInfo p in member.GetParameters())
                if ((Reached(p) ? GraphValue(p.ParameterType, made) : Argument(p, made)) is { } argument) arguments.Add(argument);
                else return null;
            try
            {
                object? value = member is ConstructorInfo constructor ? constructor.Invoke([.. arguments]) : member.Invoke(on, [.. arguments]);
                return value == null || IsNullHandle(value) ? null : value;
            }
            catch (TargetInvocationException) { return null; } // The next way.
        }
        bool Usual(MethodBase m) => m.GetParameters().All(p => !IsRaw(p.ParameterType) && (Reached(p) || p.ParameterType != type && Synthesizable(p.ParameterType)));
        foreach (MethodBase form in Forms(type).Where(f => f.GetParameters().Any(Reached) && Usual(f)).OrderBy(f => f.GetParameters().Length).ThenBy(f => f.ToString(), StringComparer.Ordinal).Take(3))
            if (Invoke(form, null) is { } made1) return made1;
        if (graphMembers == null)
        {
            graphMembers = [];
            foreach (MethodInfo method in ModuleTypes().Where(t => IsGraphType(t) && !t.IsGenericTypeDefinition && !Named(t, "BRepGraph_MutGuard_"))
                         .SelectMany(t => t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                         .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && IsGraphType(m.ReturnType) && m.ReturnType != m.DeclaringType
                                     && !GraphChanges.Any(c => m.Name.StartsWith(c, StringComparison.Ordinal))))
                (graphMembers.TryGetValue(method.ReturnType, out var list) ? list : graphMembers[method.ReturnType] = []).Add(method);
        }
        int Rank(MethodInfo m) => m.DeclaringType!.Name == "BRepGraph" ? 0 : m.DeclaringType.Name.Contains("View", StringComparison.Ordinal) ? 1 : 2;
        if (graphMembers.TryGetValue(type, out List<MethodInfo>? ways))
            foreach (MethodInfo way in ways.Where(Usual).OrderBy(Rank).ThenBy(m => m.GetParameters().Length).ThenBy(m => m.DeclaringType!.Name + "." + m, StringComparer.Ordinal).Take(5))
                if (GraphValue(way.DeclaringType!, made) is { } from && Invoke(way, from) is { } got) return got;
        return CanCreate(type) ? Default(type, made) : null;
    }

    // ---- Approximations of surfaces

    private const double QuarterTurn = Math.PI / 2;

    private static Handle_GeomFill_Line SectionLine(int count, List<IDisposable> made) => Keep(Handle_GeomFill_Line.Create(count), made);

    private static GeomFill_SectionGenerator Sections(List<IDisposable> made) // Two parabolas, at z = 0 and z = 10.
    {
        var sections = Keep(new GeomFill_SectionGenerator(), made);
        foreach (double z in (double[])[0, 10])
        {
            var poles = Keep(new NCollection_Array1_gp_Pnt(1, 3), made);
            for (int i = 1; i <= 3; i++) poles.SetValue(i, Keep(new gp_Pnt(i, i == 2 ? 1 : 0, z), made));
            sections.AddCurve(Keep(Keep(Handle_Geom_BezierCurve.Create(poles), made).AsGeom_Curve(), made));
        }
        sections.Perform(1e-7);
        return sections;
    }

    private static GeomFill_SweepSectionGenerator SweepSections(List<IDisposable> made) // A pipe of radius 1 along a circle of radius 5.
    {
        var sections = Keep(new GeomFill_SweepSectionGenerator(KindCurve("circle", made), 1), made);
        sections.Perform(true);
        return sections;
    }

    private static Handle_Approx_SweepFunction SweepFunction(List<IDisposable> made)
    {
        Handle_Geom_Circle section = Keep(Handle_Geom_Circle.Create(Keep(new gp_Ax2(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(0, 0, 1), made)), made), 2), made);
        Handle_GeomFill_UniformSection uniform = Keep(Handle_GeomFill_UniformSection.Create(Keep(section.AsGeom_Curve(), made)), made);
        Handle_GeomFill_SweepFunction function = Keep(Handle_GeomFill_SweepFunction.Create(Keep(uniform.AsGeomFill_SectionLaw(), made),
                                                                                           S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made), 0, 0, 1), made);
        return Keep(function.AsApprox_SweepFunction(), made);
    }

    // The blend of the two planes as a sweep function: it has two 2D curves.
    private static Handle_Approx_SweepFunction BlendSweep(List<IDisposable> made) =>
        Keep(Keep(Handle_BRepBlend_AppFunc.Create(BlendLine(made), (BlendFunc_ConstRad)Blend("BlendFunc_ConstRad", made), 1e-3, 1e-5), made).AsApprox_SweepFunction(), made);

    private static IDisposable Approximation(string name, string call, List<IDisposable> made)
    {
        bool before = call.StartsWith("Perform", StringComparison.Ordinal);
        switch (name)
        {
            case "GeomFill_AppSurf":
                var surface = Keep(new GeomFill_AppSurf(3, 8, 1e-3, 1e-3, 0), made);
                if (!before) surface.Perform(SectionLine(2, made), Sections(made));
                return surface;
            case "GeomFill_AppSweep":
                var sweep = Keep(new GeomFill_AppSweep(4, 8, 1e-3, 1e-3, 4), made);
                if (!before)
                {
                    GeomFill_SweepSectionGenerator sections = SweepSections(made);
                    sweep.Perform(SectionLine(sections.NbSections(), made), sections);
                }
                return sweep;
            case "BRepBlend_AppSurface" when call.Contains("2d", StringComparison.Ordinal) || call == "TolCurveOnSurf":
                return new BRepBlend_AppSurface(BlendSweep(made), 0, 10, 1e-3, 1e-3, 1e-2, GeomAbs_Shape.GeomAbs_C1, 11, 30);
            case "Approx_SweepApproximation" when call.Contains("2d", StringComparison.Ordinal) || call == "TolCurveOnSurf":
                var along = Keep(new Approx_SweepApproximation(BlendSweep(made)), made);
                along.Perform(0, 10, 1e-3, 1e-3, 1e-3, 1e-2, GeomAbs_Shape.GeomAbs_C1, 11, 30);
                return along;
            case "BRepBlend_AppSurface":
                return new BRepBlend_AppSurface(SweepFunction(made), 0, QuarterTurn, 1e-3, 1e-3, 1e-2, GeomAbs_Shape.GeomAbs_C1, 11, 30);
            case "Approx_SweepApproximation":
                var approximation = Keep(new Approx_SweepApproximation(SweepFunction(made)), made);
                if (!before) approximation.Perform(0, QuarterTurn, 1e-3, 1e-3, 1e-3, 1e-2, GeomAbs_Shape.GeomAbs_C1, 11, 30);
                return approximation;
            default: // BRepBlend_AppSurf, also for its base AppBlend_Approx: it has 2D curves.
                var blend = Keep(new BRepBlend_AppSurf(3, 8, 1e-3, 1e-5, 0), made);
                if (!before) blend.Perform(BlendLine(made), (BlendFunc_ConstRad)Blend("BlendFunc_ConstRad", made));
                return blend;
        }
    }

    // What a member that writes ref integers says, on the receiver's own class.
    private static int[] Sizes(object receiver, string member, int count)
    {
        object[] sizes = [.. Enumerable.Repeat((object)0, count)];
        receiver.GetType().GetMethod(member, [.. Enumerable.Repeat(typeof(int).MakeByRefType(), count)])!.Invoke(receiver, sizes);
        return [.. sizes.Cast<int>()];
    }

    private static object? ApproximationArgument(string name, Type t, object? receiver, List<IDisposable> made)
    {
        switch (t.Name)
        {
            case "Handle_GeomFill_Line": return SectionLine(receiver is GeomFill_AppSweep ? SweepSections(made).NbSections() : 2, made);
            case "GeomFill_SectionGenerator": return Sections(made);
            case "GeomFill_SweepSectionGenerator": return SweepSections(made);
            case "Handle_BRepBlend_Line": return BlendLine(made);
            case "Blend_AppFunction": return Blend("BlendFunc_ConstRad", made);
            case "Handle_Approx_SweepFunction": return SweepFunction(made);
            case "GeomAbs_Shape": return GeomAbs_Shape.GeomAbs_C1;
            case "Double": return name switch { "First" => 0.0, "Last" => QuarterTurn, "TolAngular" => 1e-2, _ => 1e-3 };
            case "Int32": return name switch { "Degmax" => 11, "Segmax" => 30, "NbMaxP" => 10, _ => null };
        }
        if (receiver == null) return null;
        if (name is "TPoles" or "TWeights" or "TUKnots" or "TVKnots" or "TUMults" or "TVMults")
        {
            if (t.Name == "NCollection_Array1_gp_Pnt2d") return Points2d(Sizes(receiver, "Curves2dShape", 3)[1], made);
            int[] shape = Sizes(receiver, "SurfShape", 6);
            return name switch
            {
                "TPoles" => Keep(new NCollection_Array2_gp_Pnt(1, shape[2], 1, shape[3]), made),
                "TWeights" => Keep(new NCollection_Array2_double(1, shape[2], 1, shape[3]), made),
                "TUKnots" => Keep(new NCollection_Array1_double(1, shape[4]), made),
                "TVKnots" => Keep(new NCollection_Array1_double(1, shape[5]), made),
                "TUMults" => Keep(new NCollection_Array1_int(1, shape[4]), made),
                _ => Keep(new NCollection_Array1_int(1, shape[5]), made),
            };
        }
        return name switch
        {
            "TKnots" => Keep(new NCollection_Array1_double(1, Sizes(receiver, "Curves2dShape", 3)[2]), made),
            "TMults" => Keep(new NCollection_Array1_int(1, Sizes(receiver, "Curves2dShape", 3)[2]), made),
            _ => null,
        };
    }

    // ---- Blends between the planes z = 0 and x = 0 along the y axis: radius 5 (or a chamfer of 5 at 45 degrees), solution (5, w, w, 5)

    private static Handle_Adaptor3d_Surface BlendPlane(bool second, List<IDisposable> made)
    {
        gp_Ax3 frame = second ? Keep(new gp_Ax3(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(1, 0, 0), made), Keep(new gp_Dir(0, 1, 0), made)), made) : Keep(new gp_Ax3(), made);
        var plane = Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(frame), made).AsGeom_Surface(), made), -50, 50, -50, 50), made);
        return Keep(SceneUpcast(plane, plane.AsAdaptor3d_Surface()), made);
    }

    private static Handle_Adaptor3d_Curve BlendGuide(List<IDisposable> made)
    {
        var line = Keep(Handle_Geom_Line.Create(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(0, 1, 0), made)), made);
        var guide = Keep(Handle_GeomAdaptor_Curve.Create(Keep(line.AsGeom_Curve(), made), 0, 10), made);
        return Keep(SceneUpcast(guide, guide.AsAdaptor3d_Curve()), made);
    }

    private static math_VectorBase_double_ BlendSolution(double w, List<IDisposable> made) => Vector(made, 5, w, w, 5);

    private static object Blend(string name, List<IDisposable> made)
    {
        if (scene!.TryGetValue(name, out object? known)) return known;
        Handle_Adaptor3d_Surface first = BlendPlane(false, made), second = BlendPlane(true, made);
        Handle_Adaptor3d_Curve guide = BlendGuide(made);
        object function;
        switch (name)
        {
            case "BlendFunc_EvolRad":
                var law = Keep(Handle_Law_Constant.Create(), made);
                law.Set(5, 0, 10);
                var evolving = Keep(new BlendFunc_EvolRad(first, second, guide, Keep(law.AsLaw_Function(), made)), made);
                Solve(evolving.Set, evolving.Set, evolving.Set, evolving.IsSolution);
                function = evolving;
                break;
            case "BlendFunc_ChAsym":
                var chamfer = Keep(new BlendFunc_ChAsym(first, second, guide), made);
                Solve(chamfer.Set, chamfer.Set, choice => chamfer.Set(5, Math.PI / 4, choice), chamfer.IsSolution);
                function = chamfer;
                break;
            case "BlendFunc_Ruled":
                var ruled = Keep(new BlendFunc_Ruled(first, second, guide), made);
                Try(() => ruled.Set(0, 10));
                Try(() => ruled.Set(1));
                ruled.IsSolution(BlendSolution(1, made), 1e-3);
                function = ruled;
                break;
            default:
                var constant = Keep(new BlendFunc_ConstRad(first, second, guide), made);
                Solve(constant.Set, constant.Set, choice => constant.Set(5.0, choice), constant.IsSolution);
                function = constant;
                break;
        }
        return scene[name] = function;

        // The side of the planes that holds the solution is one of eight choices.
        void Solve(Action<double, double> bounds, Action<double> parameter, Action<int> side, Func<math_VectorBase_double_, double, bool> solved)
        {
            bounds(0, 10);
            for (int choice = 1; choice <= 8; choice++)
            {
                side(choice);
                parameter(1);
                if (solved(BlendSolution(1, made), 1e-3)) return;
            }
            throw new InvalidOperationException($"{name} has no solution between the two planes.");
        }
    }

    private static Blend_Point BlendPoint(double w, List<IDisposable> made) =>
        Keep(new Blend_Point(Keep(new gp_Pnt(5, w, 0), made), Keep(new gp_Pnt(0, w, 5), made), w, 5, w, w, 5, Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec(0, 1, 0), made),
                             Keep(new gp_Vec2d(0, 1), made), Keep(new gp_Vec2d(1, 0), made)), made);

    private static Handle_BRepBlend_Line BlendLine(List<IDisposable> made)
    {
        var line = Keep(Handle_BRepBlend_Line.Create(), made);
        for (int i = 0; i <= 5; i++) line.Append(BlendPoint(2 * i, made));
        return line;
    }

    private static object? BlendArgument(string call, string name, Type t, object? receiver, List<IDisposable> made)
    {
        int Poles(bool two) => receiver == null ? 3 : Sizes(receiver, "GetShape", 4)[two ? 3 : 0];
        switch (t.Name)
        {
            case "Handle_Adaptor3d_Surface": return BlendPlane(name == "S2", made);
            case "Handle_Adaptor3d_Curve": return BlendGuide(made);
            case "math_Matrix": return Keep(new math_Matrix(1, 4, 1, 4, 0.0), made);
            case "math_VectorBase_double_": return name is "Sol" or "X" ? BlendSolution(1, made) : Vector(made, name is "Tol3d" or "Tol1D" ? new double[Math.Max(4, Poles(false))] : new double[4]);
            case "Blend_Point": return BlendPoint(1, made);
            case "Double": return name switch { "U1" or "V2" => 5.0, "Tol" or "BoundTol" or "SurfTol" or "AngleTol" => 1e-3, _ => null };
        }
        if (call == "Intervals") return t.Name == "NCollection_Array1_double" ? Reals(made, 0, 10) : null;
        if (call != "Section") return null;
        return t.Name switch
        {
            "NCollection_Array1_gp_Pnt" => Keep(new NCollection_Array1_gp_Pnt(1, Poles(false)), made),
            "NCollection_Array1_gp_Vec" => Keep(new NCollection_Array1_gp_Vec(1, Poles(false)), made),
            "NCollection_Array1_double" => Keep(new NCollection_Array1_double(1, Poles(false)), made),
            "NCollection_Array1_gp_Pnt2d" => Keep(new NCollection_Array1_gp_Pnt2d(1, Poles(true)), made),
            "NCollection_Array1_gp_Vec2d" => Keep(new NCollection_Array1_gp_Vec2d(1, Poles(true)), made),
            _ => null,
        };
    }

    // ---- Intersections of conics and offsets of edges

    private static object Conic(ParameterInfo parameter, List<IDisposable> made)
    {
        gp_Ax2d axis = Keep(new gp_Ax2d(Keep(new gp_Pnt2d(parameter.Position < 2 ? 0 : 3, 0), made), Keep(new gp_Dir2d(1, 0), made)), made); // The second is moved.
        return Keep<IDisposable>(parameter.ParameterType.Name switch
        {
            "gp_Circ2d" => new gp_Circ2d(axis, 5),
            "gp_Elips2d" => new gp_Elips2d(axis, 6, 3),
            "gp_Hypr2d" => new gp_Hypr2d(axis, 2, 1),
            "gp_Parab2d" => new gp_Parab2d(axis, 1),
            _ => parameter.Position < 2 ? new gp_Lin2d(axis) : new gp_Lin2d(Keep(new gp_Pnt2d(3, 0), made), Keep(new gp_Dir2d(0, 1), made)),
        }, made);
    }

    private static IntRes2d_Domain ConicDomain(IDisposable conic, List<IDisposable> made)
    {
        double last = conic is gp_Circ2d or gp_Elips2d ? 2 * Math.PI : conic is gp_Lin2d ? 20 : 2, first = conic is gp_Circ2d or gp_Elips2d ? 0 : -last;
        gp_Pnt2d Point(double u) => Keep(conic switch
        {
            gp_Circ2d c => ElCLib.Value(u, c), gp_Elips2d e => ElCLib.Value(u, e), gp_Hypr2d h => ElCLib.Value(u, h), gp_Parab2d p => ElCLib.Value(u, p),
            var l => ElCLib.Value(u, (gp_Lin2d)l),
        }, made);
        var domain = Keep(new IntRes2d_Domain(Point(first), first, 1e-7, Point(last), last, 1e-7), made);
        if (first == 0) domain.SetEquivalentParameters(0, last);
        return domain;
    }

    // A quarter of a pipe of radius 5 around the z axis, from z = 0 to 10, or an eighth of a sphere of radius 5 around the origin.
    private static object? OffsetArgument(string name, Type t, List<IDisposable> made)
    {
        TopoDS_Edge Segment(double x, double y) =>
            Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Pnt(x, y, 0), made), Keep(new gp_Pnt(x, y, 10), made)), made).Edge(), made);
        TopoDS_Edge Arc(double z, gp_Dir normal, gp_Dir start) => // A quarter circle of radius 5 from the direction start.
            Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(Keep(new gp_Ax2(Keep(new gp_Pnt(0, 0, z), made), normal, start), made), 5), made), 0, QuarterTurn), made).Edge(), made);
        gp_Dir x = Keep(new gp_Dir(1, 0, 0), made), y = Keep(new gp_Dir(0, 1, 0), made), zAxis = Keep(new gp_Dir(0, 0, 1), made);
        switch (name)
        {
            case "Path": return Segment(0, 0);
            case "Edge1": return Segment(5, 0);
            case "Edge2": return Segment(0, 5);
            case "FirstEdge": return Arc(0, zAxis, x);
            case "LastEdge": return Arc(10, zAxis, x);
            case "Offset": return 5.0;
            case "Tol": return 1e-4;
            case "Polynomial": return false;
            case "Vertex": return Keep(Keep(new BRepBuilderAPI_MakeVertex(Keep(new gp_Pnt(0, 0, 0), made)), made).Vertex(), made);
            case "LEdge":
                var edges = Keep(new NCollection_List_TopoDS_Shape(), made);
                Keep(edges.Append(Arc(0, zAxis, x)), made);
                Keep(edges.Append(Arc(0, x, y)), made);
                Keep(edges.Append(Arc(0, y, zAxis)), made);
                return edges;
        }
        return t.Name == "GeomAbs_Shape" ? GeomAbs_Shape.GeomAbs_C1 : null;
    }

    // ---- Others

    private static NCollection_List_TopoDS_Shape OneEdge(List<IDisposable> made)
    {
        var edges = Keep(new NCollection_List_TopoDS_Shape(), made);
        Keep(edges.Append(S<TopoDS_Edge>("TopoDS_Edge", made)), made);
        return edges;
    }

    private static TopoDS_Shape Meshed(List<IDisposable> made)
    {
        TopoDS_Shape shape = S<TopoDS_Shape>("TopoDS_Shape", made);
        Keep(Handle_BRepMesh_IncrementalMesh.Create(shape, 1), made);
        return shape;
    }

    private static Handle_ShapeExtend_WireData WireData(List<IDisposable> made) => Keep(Handle_ShapeExtend_WireData.Create(S<TopoDS_Wire>("TopoDS_Wire", made)), made);

    private static BRepMesh_Edge MeshLink(int first, int last, List<IDisposable> made) =>
        Keep(new BRepMesh_Edge(first, last, BRepMesh_DegreeOfFreedom.BRepMesh_Free), made);

    private static BRepMesh_Triangle MeshTriangle(List<IDisposable> made) =>
        Keep(new BRepMesh_Triangle(Keep(Int32Array3.From(1, 2, 3), made), Keep(BooleanArray3.From(true, true, true), made), BRepMesh_DegreeOfFreedom.BRepMesh_Free), made);

    private static Handle_TDocStd_Application OcafApplication(string name, List<IDisposable> made)
    {
        if (name == "Handle_TDocStd_Application")
        {
            Handle_TDocStd_Application plain = Keep(Handle_TDocStd_Application.Create(), made);
            scene![name] = plain;
            return plain;
        }
        Handle_TDocStd_Application Up<T>(T application, Func<T, Handle_TDocStd_Application> upcast) where T : IDisposable
        {
            scene![name] = Keep(application, made);
            return Keep(SceneUpcast(application, upcast(application)), made);
        }
        return name switch
        {
            "Handle_AppStd_Application" => Up(Handle_AppStd_Application.Create(), a => a.AsTDocStd_Application()),
            "Handle_AppStdL_Application" => Up(Handle_AppStdL_Application.Create(), a => a.AsTDocStd_Application()),
            "Handle_XCAFApp_Application" => Up(Handle_XCAFApp_Application.GetApplication(), a => a.AsTDocStd_Application()),
            _ => Up(Handle_TObj_Application.GetInstance(), a => a.AsTDocStd_Application()),
        };
    }

    private const string DocumentFile = "workflow-document.cbf";

    // An application that knows the binary format, with a document saved to a file of the child's working directory.
    private static IDisposable Application(string name, List<IDisposable> made)
    {
        bool isBase = name is "Handle_CDF_Application" or "Handle_TDocStd_Document" or "Handle_CDM_Document";
        Handle_TDocStd_Application application = OcafApplication(isBase ? "Handle_TDocStd_Application" : name, made);
        BinDrivers.DefineFormat(application);
        var document = Keep(OcafDocuments.New(application, "BinOcaf"), made);
        scene!["ocaf document"] = document;
        Keep(Handle_TDataStd_Integer.Set(Keep(Keep(document.Main(), made).FindChild(1), made), 1), made); // A document without data is not saved.
        // Its first reference is to another open document.
        var referred = Keep(OcafDocuments.New(application, "BinOcaf"), made);
        Keep(document.AsCDM_Document(), made).CreateReference(Keep(referred.AsCDM_Document(), made));
        PCDM_StoreStatus status = application.SaveAs(document, Keep(TCollection_ExtendedString.FromUtf8(Path.Combine(Environment.CurrentDirectory, DocumentFile)), made));
        if (status != PCDM_StoreStatus.PCDM_SS_OK) throw new InvalidOperationException($"Saving {DocumentFile}: {status}.");
        return name switch
        {
            "Handle_CDF_Application" => Keep(SceneUpcast(application, application.AsCDF_Application()), made),
            "Handle_TDocStd_Document" => document,
            "Handle_CDM_Document" => Keep(SceneUpcast(document, document.AsCDM_Document()), made),
            _ => (IDisposable)scene[name],
        };
    }

    private static OSD_File FileReceiver(string call, List<IDisposable> made)
    {
        const string path = "workflow-file.txt";
        File.WriteAllText(path, "first line\nsecond line\n");
        var file = new OSD_File(Keep(new OSD_Path(Keep(new TCollection_AsciiString(path), made)), made));
        var protection = Keep(new OSD_Protection(), made);
        if (call == "Write") file.Build(OSD_OpenMode.OSD_ReadWrite, protection);
        else if (call is not ("Build" or "Append" or "Open" or "KindOfFile")) file.Open(OSD_OpenMode.OSD_ReadWrite, protection);
        if (call == "UnLock")
        {
            file.SetLock(OSD_LockType.OSD_WriteLock);
            // On Linux UnLock passes a lock description that OCCT left unset, fails, and the destructor of a file with an error throws, which ends the process.
            sceneCleanup!.Add(() => { file.Reset(); file.Close(); });
        }
        return file;
    }

    private static IDisposable? PreparedOther(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "GeomPlate_BuildPlateSurface": // Through a circle and a point above its centre.
                var plate = new GeomPlate_BuildPlateSurface(3, 10, 3);
                plate.Add(Keep(Handle_GeomPlate_CurveConstraint.Create((Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", "circle", made), 0, 10), made));
                plate.Add(Keep(Handle_GeomPlate_PointConstraint.Create(Keep(new gp_Pnt(0, 0, 1), made), 0), made));
                if (call is not ("Add" or "Perform" or "Init" or "LoadInitSurface")) plate.Perform();
                return plate;
            case "Handle_ProjLib_ProjectedCurve" when CurveKind(call) != "line": // In its plane the curve keeps its kind.
                return Handle_ProjLib_ProjectedCurve.Create(S<Handle_Adaptor3d_Surface>("plane", made), (Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", CurveKind(call), made));
            case "Handle_ProjLib_CompProjectedCurve" when call.StartsWith("GetResult", StringComparison.Ordinal):
                var across = Handle_ProjLib_CompProjectedCurve.Create(S<Handle_Adaptor3d_Surface>("plane", made),
                    call.EndsWith('P') ? (Handle_Adaptor3d_Curve)CurveAdaptor("Handle_Adaptor3d_Curve", "parallel", made) : S<Handle_Adaptor3d_Curve>("line", made), 1e-6, 1e-6);
                across.SetProj3d(true); // A line across the plane projects to a point.
                across.Perform();
                return across;
            case "Handle_ChFiDS_ElSpine" when call is "Line" or "Circle" or "Ellipse" or "Hyperbola" or "Parabola" or "Bezier" or "BSpline" or "Period" or "SetOrigin" or "VertexWithTangent":
                var spine = Handle_ChFiDS_ElSpine.Create();
                spine.SetCurve(call is "Period" or "SetOrigin" ? Keep(SplineCurve(true, made).AsGeom_Curve(), made) : KindCurve(CurveKind(call), made));
                spine.AddVertexWithTangent(Keep(new gp_Ax1(), made));
                spine.SetPeriodic(call is "Period" or "SetOrigin");
                return spine;
            case "FilletSurf_Builder":
                var fillets = new FilletSurf_Builder(S<TopoDS_Shape>("TopoDS_Shape", made), OneEdge(made), 1);
                if (call is "NbSection" or "Section") fillets.Simulate();
                else if (call is not ("Perform" or "Simulate")) fillets.Perform();
                return fillets;
            case "FilletSurf_InternalBuilder":
                var inside = new FilletSurf_InternalBuilder(S<TopoDS_Shape>("TopoDS_Shape", made));
                inside.Add(OneEdge(made), 1);
                if (call is "NbSection" or "Section") inside.Simulate();
                else if (call is not ("Perform" or "Simulate")) inside.Perform();
                return inside;
            case "BRepPrim_OneAxis": // Half a cylinder: it has sides, a top and a bottom.
                var half = call is "AxisStartWire" or "AxisEndWire" ? new BRepPrim_Cylinder(5) : new BRepPrim_Cylinder(5, 10); // Those are of an infinite one.
                half.Angle(Math.PI);
                return half;
            case "BRepPrimAPI_MakeRevolution":
                return new BRepPrimAPI_MakeRevolution(Meridian(made), 0, 1);
            case "Handle_MoniTool_TypedValue":
                return Handle_MoniTool_TypedValue.Create("occt-typed", call == "SetRealLimit" ? MoniTool_ValueType.MoniTool_ValueReal
                    : call == "SetObjectType" ? MoniTool_ValueType.MoniTool_ValueIdent : MoniTool_ValueType.MoniTool_ValueEnum);
            case "Handle_Interface_TypedValue":
                return Handle_Interface_TypedValue.Create("occt-typed", ParameterType(call));
            case "Handle_Interface_Static":
                return Handle_Interface_Static.Create("occt", "occt-static", ParameterType(call));
            case "Handle_Interface_Check":
                var check = Handle_Interface_Check.Create();
                check.AddFail("fail");
                check.AddWarning("warning");
                check.SendMsg(Keep(new Message_Msg(), made));
                return check;
            case "HLRBRep_PolyHLRToShape":
                var algorithm = Keep(Handle_HLRBRep_PolyAlgo.Create(), made);
                algorithm.Load(Meshed(made));
                algorithm.Projector(Keep(new HLRAlgo_Projector(Keep(new gp_Ax2(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(1, 1, 1), made)), made)), made));
                algorithm.Update();
                var hidden = new HLRBRep_PolyHLRToShape();
                hidden.Update(algorithm);
                return hidden;
            case "Handle_BRepFill_LocationLaw": // The trihedron of the quarter circle's law along the box's wire.
                var along = Keep(Handle_BRepFill_Edge3DLaw.Create(S<TopoDS_Wire>("TopoDS_Wire", made), S<Handle_GeomFill_LocationLaw>("Handle_GeomFill_LocationLaw", made)), made);
                return SceneUpcast(along, along.AsBRepFill_LocationLaw());
            case "Handle_BRepMesh_DataStructureOfDelaun":
                var mesh = Handle_BRepMesh_DataStructureOfDelaun.Create(Keep(Handle_NCollection_IncAllocator.Create(), made), 10);
                for (int i = 0; i < 4; i++)
                    mesh.AddNode(Keep(new BRepMesh_Vertex(Keep(new gp_XY(i % 2, i / 2), made), i + 1, BRepMesh_DegreeOfFreedom.BRepMesh_Free), made));
                if (call == "AddLink") return mesh;
                mesh.AddLink(MeshLink(1, 2, made));
                mesh.AddLink(MeshLink(2, 3, made));
                mesh.AddLink(MeshLink(3, 1, made));
                if (call is not ("AddElement" or "RemoveLink" or "SubstituteLink")) mesh.AddElement(MeshTriangle(made));
                return mesh;
            case "Handle_MAT_ListOfEdge":
                var edges = Handle_MAT_ListOfEdge.Create();
                for (int i = 0; i < 3; i++) edges.BackAdd(Keep(Handle_MAT_Edge.Create(), made));
                edges.First();
                if (call == "PreviousItem") edges.Next();
                return edges;
            case "Handle_MAT_ListOfBisector":
                var bisectors = Handle_MAT_ListOfBisector.Create();
                for (int i = 0; i < 3; i++) bisectors.BackAdd(Keep(Handle_MAT_Bisector.Create(), made));
                bisectors.First();
                if (call == "PreviousItem") bisectors.Next();
                return bisectors;
            case "AppParCurves_MultiCurve": // Three poles of one 3D and one 2D curve.
                var curves = new AppParCurves_MultiCurve(3);
                for (int i = 1; i <= 3; i++)
                {
                    var point = Keep(new AppParCurves_MultiPoint(1, 1), made);
                    point.SetPoint(1, Keep(new gp_Pnt(i, i * i, 0), made));
                    point.SetPoint2d(2, Keep(new gp_Pnt2d(i, i * i), made));
                    curves.SetValue(i, point);
                }
                return curves;
            case "ShapeAnalysis_WireVertex":
                var vertices = new ShapeAnalysis_WireVertex();
                vertices.Init(WireData(made), 1e-3);
                return vertices;
            case "ShapeFix_WireSegment":
                return new ShapeFix_WireSegment(WireData(made), TopAbs_Orientation.TopAbs_FORWARD);
            case "Geom2dHatch_Hatcher": // The x axis hatching a circle of radius 5.
                var hatcher = new Geom2dHatch_Hatcher(Keep(new Geom2dHatch_Intersector(1e-7, 1e-7), made), 1e-7, 1e-7, true, true);
                hatcher.AddElement(Keep(Handle_Geom2dAdaptor_Curve.Create(KindCurve2d("circle", made)), made), TopAbs_Orientation.TopAbs_FORWARD);
                hatcher.AddHatching(Keep(Handle_Geom2dAdaptor_Curve.Create(KindCurve2d("line", made)), made));
                if (call == "Trim") return hatcher;
                hatcher.Trim();
                if (call != "ComputeDomains") hatcher.ComputeDomains();
                return hatcher;
            case "Hatch_Hatcher":
                var hatches = new Hatch_Hatcher(1e-7);
                hatches.AddXLine(1);
                hatches.Trim(Keep(new gp_Pnt2d(0, 0), made), Keep(new gp_Pnt2d(10, 0), made));
                hatches.Trim(Keep(new gp_Pnt2d(10, 5), made), Keep(new gp_Pnt2d(0, 5), made));
                return hatches;
            case "StdPrs_ShapeTool":
                var tool = new StdPrs_ShapeTool(Meshed(made));
                tool.InitFace();
                tool.InitCurve();
                tool.InitVertex();
                return tool;
            case "GeomInt_IntSS": // Two planes crossing in a line, or a sphere touching a plane in a point.
                var crossing = new GeomInt_IntSS();
                bool touching = call is "Point" or "Pnt2d";
                Handle_Geom_Surface Plane(double x, double z) =>
                    Keep(Keep(Handle_Geom_Plane.Create(Keep(new gp_Pnt(0, 0, 0), made), Keep(new gp_Dir(x, 0, z), made)), made).AsGeom_Surface(), made);
                Handle_Geom_Surface other = touching
                    ? Keep(Keep(Handle_Geom_SphericalSurface.Create(Keep(new gp_Ax3(Keep(new gp_Pnt(0, 0, 5), made), Keep(new gp_Dir(0, 1, 0), made)), made), 5), made).AsGeom_Surface(), made)
                    : Plane(1, 0);
                crossing.Perform(Plane(0, 1), other, 1e-7, true, true, true);
                return crossing;
            case "Transfer_TransferIterator":
                var results = S<Handle_Transfer_TransientProcess>("Handle_Transfer_TransientProcess", made).RootResult(true);
                results.Start();
                return results;
            case "OSD_File":
                return FileReceiver(call, made);
            case "Handle_CDF_Application" or "Handle_TDocStd_Application" or "Handle_AppStd_Application" or "Handle_AppStdL_Application" or "Handle_XCAFApp_Application"
                or "Handle_TObj_Application" or "Handle_TDocStd_Document" or "Handle_CDM_Document":
                return Application(name, made);
        }
        return null;
    }

    private static Interface_ParamType ParameterType(string call) =>
        call == "SetRealLimit" ? Interface_ParamType.Interface_ParamReal : call == "SetObjectType" ? Interface_ParamType.Interface_ParamIdent : Interface_ParamType.Interface_ParamEnum;

    private static Handle_Geom_Curve Meridian(List<IDisposable> made) // The segment x = 5 from z = 0 to 10, on [0, 1].
    {
        var poles = Keep(new NCollection_Array1_gp_Pnt(1, 2), made);
        poles.SetValue(1, Keep(new gp_Pnt(5, 0, 0), made));
        poles.SetValue(2, Keep(new gp_Pnt(5, 0, 10), made));
        return Keep(Keep(Handle_Geom_BezierCurve.Create(poles), made).AsGeom_Curve(), made);
    }

    private static object? OtherArgument(string owner, MethodBase member, string name, Type t, List<IDisposable> made)
    {
        string call = member.Name;
        switch (owner)
        {
            case "BRepPrimAPI_MakeRevolution":
                return t.Name == "Handle_Geom_Curve" ? Meridian(made) : name == "VMin" ? 0.0 : null;
            case "AppParCurves_MultiCurve":
                return name == "CuIndex" && call != "Dimension"
                       && (call.Contains("2d", StringComparison.Ordinal) || member.GetParameters().Any(p => p.ParameterType.Name.Contains("2d", StringComparison.Ordinal))) ? 2 : null;
            case "Handle_BRepMesh_DataStructureOfDelaun":
                return t.Name switch { "BRepMesh_Edge" => MeshLink(1, 2, made), "BRepMesh_Triangle" => MeshTriangle(made), _ => null };
            case "GeomInt_IntSS":
                return name == "ifin" ? 10 : null;
            case "GeomPlate_BuildPlateSurface":
                return name == "Degree" ? 3 : name switch
                {
                    "Tang" => Handle_NCollection_HArray1_int.Create(Integers(made, 0, 0, 0, 0, 0, 0, 0, 0)), // As many as there can be curves.
                    "NPoints" => Handle_NCollection_HArray1_int.Create(Integers(made, 10, 10, 10, 10, 10, 10, 10, 10)),
                    _ => null,
                };
            case "Geom2dHatch_Hatcher" when t == typeof(double):
                return 1e-7;
            case "OSD_File":
                return name is "Mode" ? OSD_OpenMode.OSD_ReadWrite : null;
            case "OCCTFoundationFunctions" when call == "OSD_OpenFile" && t == typeof(string):
                return name == "theMode" ? "rb" : Path.Combine(AppContext.BaseDirectory, "Production.Consumer.deps.json");
            case "Handle_CDF_Application" or "Handle_TDocStd_Application" or "Handle_AppStd_Application" or "Handle_AppStdL_Application" or "Handle_XCAFApp_Application"
                or "Handle_TObj_Application":
                if (t.Name == "Handle_TDocStd_Document" && scene!.TryGetValue("ocaf document", out object? saved)) return saved;
                if (t.Name == "Handle_CDM_Document" && scene!.TryGetValue("ocaf document", out object? document))
                    return Keep(((Handle_TDocStd_Document)document).AsCDM_Document(), made);
                if (t.Name != "TCollection_ExtendedString") return null;
                string? text = name switch
                {
                    "aFolder" => Environment.CurrentDirectory,
                    "aName" => DocumentFile,
                    "aVersion" => "",
                    "aFileName" => Path.Combine(Environment.CurrentDirectory, DocumentFile),
                    "aFormat" => "BinOcaf",
                    _ => null,
                };
                return text == null ? null : Keep(TCollection_ExtendedString.FromUtf8(text), made);
        }
        return null;
    }
}
