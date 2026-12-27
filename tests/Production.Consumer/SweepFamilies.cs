// Fourth batch of step 13 (see SweepReceivers.cs), two families that follow one rule each:
//   IGES tools (IGESAppli_Tool..., IGESDefs_Tool..., and so on) take an entity of their kind: the first one of the IGES models read
//     back, else a new one that its Init filled (an entity whose content is null ended the process in steps 4 and 6). Init's arguments
//     are such entities, arrays of two elements, unit vectors and synthesized values; if it refuses them, the entity stays empty.
//     A copy goes to a new entity, parameters are read into one from forty integers 1, and the dumper, the writer, the copy and
//     share tools work on the model read back, with the protocol of IGESAppli (or IGESSolid, for its entities). The receiver of a
//     member of an entity kind that no model has is made the same way;
//   blend functions and inverted blend functions on surfaces, restrictions, curves and points, also as the receiver of their
//     abstract bases' members: over the two planes and the guide of SweepReceivers.cs, with the restriction lines (or curve) where
//     a blend of radius 5 touches them, at parameter 1; matrices and vectors have the sizes that the function says.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    // ---- IGES

    private static bool IsIgesTool(Type type)
    {
        int tool = type.Name.IndexOf("_Tool", StringComparison.Ordinal);
        return tool > 0 && Named(type, "IGES") && EntityPackages.Contains(type.Name[..tool]);
    }

    private static readonly HashSet<string> EntityOpen = new(StringComparer.Ordinal);

    private static IDisposable EmptyEntity(Type type) => (IDisposable)type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes)!.Invoke(null, null)!;

    // A new IGES entity of a kind that no model has, with the content that Init took; null if the kind has no Create without arguments.
    private static object? InitializedEntity(Type type, List<IDisposable> made)
    {
        if (!Named(type, "Handle_IGES") || type.GetMethod("Create", BindingFlags.Public | BindingFlags.Static, Type.EmptyTypes) is null) return null;
        if (!EntityOpen.Add(type.Name)) return Activator.CreateInstance(type); // An entity of the same kind within its content is a null handle.
        IDisposable entity = Keep(EmptyEntity(type), made);
        try
        {
            if (entity is Handle_IGESDefs_AttributeTable table) table.SetDefinition((Handle_IGESDefs_AttributeDef)EntityOf(typeof(Handle_IGESDefs_AttributeDef), made)!);
            if (type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly).FirstOrDefault(m => m.Name == "Init") is { } init)
                Try(() => init.Invoke(entity, [.. init.GetParameters().Select(p => EntityContent(p.ParameterType, type.Name, 0, made))]));
        }
        finally { EntityOpen.Remove(type.Name); }
        if (type.GetMethod("SetFormNumber", [typeof(int)]) is { } form) // A form that the kind has: a copy sets it again (seventh batch).
            foreach (int number in new[] { 1, 31 }) Try(() => form.Invoke(entity, [number]));
        return entity;
    }

    private static object? EntityOf(Type type, List<IDisposable> made)
    {
        if (scene!.TryGetValue(type.Name, out object? known)) return known;
        object? entity = FindEntity(type, made) ?? InitializedEntity(type, made);
        if (entity != null && EntityOpen.Count == 0) scene[type.Name] = entity;
        return entity == null ? null : Keeping(entity, made);
    }

    private static object? EntityContent(Type type, string kind, int depth, List<IDisposable> made)
    {
        if (IsModelEntity(type)) // An abstract kind (a view, a line font) is a null handle; so is a font to copy: OCCT copies one by reading its empty target.
            return (type.Name == "Handle_IGESGraph_TextFontDef" && scene!.TryGetValue("member", out object? copying) && (string)copying == "OwnCopy" ? null : EntityOf(type, made))
                   ?? Activator.CreateInstance(type);
        if (type.Name == "gp_XYZ") return Keep(new gp_XYZ(0, 0, 1), made);
        if (type.Name == "gp_XY") return Keep(new gp_XY(1, 0), made);
        if (type.Name == "Handle_Standard_Transient") // An attribute's values: an array of the kind that the running member reads.
        {
            string member = scene!.TryGetValue("member", out object? running) ? (string)running : "";
            string values = member.EndsWith("AsReal", StringComparison.Ordinal) ? "double" : member.EndsWith("AsEntity", StringComparison.Ordinal) ? "opencascade__handle_IGESData_IGESEntity"
                : member.EndsWith("AsString", StringComparison.Ordinal) ? "opencascade__handle_TCollection_HAsciiString" : "int";
            Type arrays = TypesByName()["Handle_NCollection_HArray1_" + values];
            var content = (IDisposable)EntityContent(arrays, kind, 1, made)!;
            return Keep((IDisposable)arrays.GetMethod("AsStandard_Transient", Type.EmptyTypes)!.Invoke(content, null)!, made);
        }
        // Arrays of two elements (two rows and columns), by the class's own Create(lower, upper...) and SetValue; where Init asks for
        // it, sixteen or four coefficients, and one result in each place.
        if (type.Name.Contains("HArray", StringComparison.Ordinal)
            && type.GetMethods(BindingFlags.Public | BindingFlags.Static).FirstOrDefault(m => m.Name == "Create" && m.GetParameters() is { Length: 2 or 4 } p && p.All(x => x.ParameterType == typeof(int))) is { } create
            && type.GetMethods(BindingFlags.Public | BindingFlags.Instance).FirstOrDefault(m => m.Name == "SetValue" && m.GetParameters().Length == create.GetParameters().Length / 2 + 1) is { } set)
        {
            bool grid = create.GetParameters().Length == 4, inner = depth > 0;
            int rows = kind == "Handle_IGESGeom_TransformationMatrix" ? 3 : 2, length = kind switch
            {
                "Handle_IGESGeom_TransformationMatrix" => 4,
                "Handle_IGESGeom_SplineSurface" when inner => 16, "Handle_IGESAppli_ElementResults" when inner => 1,
                "Handle_IGESGeom_SplineCurve" when type.Name.EndsWith("double", StringComparison.Ordinal) => 4, _ => 2,
            };
            var array = Keep((IDisposable)create.Invoke(null, grid ? [1, rows, 1, length] : [1, length])!, made);
            for (int i = 1; i <= (grid ? rows : length); i++)
                for (int j = 1; j <= (grid ? length : 1); j++)
                {
                    object? element = EntityContent(set.GetParameters()[^1].ParameterType, kind, depth + 1, made);
                    set.Invoke(array, grid ? [i, j, element] : [i, element]);
                }
            return array;
        }
        return Synthesize(type, made);
    }

    private static Handle_Interface_Protocol IgesProtocol(bool solid, List<IDisposable> made)
    {
        string key = solid ? "IGESSolid protocol" : "IGESAppli protocol";
        if (scene!.TryGetValue(key, out object? known)) return (Handle_Interface_Protocol)known;
        Handle_Interface_Protocol protocol;
        if (solid)
        {
            IGESSolid.Init();
            protocol = Keep(Keep(IGESSolid.Protocol(), made).AsInterface_Protocol(), made);
        }
        else
        {
            IGESAppli.Init();
            protocol = Keep(Keep(IGESAppli.Protocol(), made).AsInterface_Protocol(), made);
        }
        scene[key] = protocol;
        return protocol;
    }

    private static Handle_Interface_Check ReadingCheck(List<IDisposable> made) => Keep(Handle_Interface_Check.Create(), made);

    private static object? IgesArgument(Type owner, string call, string name, Type t, List<IDisposable> made)
    {
        bool solid = Named(owner, "IGESSolid_");
        if (IsModelEntity(t)) return name == "entto" || call == "ReadOwnParams" ? EmptyEntity(t) : EntityOf(t, made);
        Handle_Interface_InterfaceModel Model() => Keep(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made).AsInterface_InterfaceModel(), made);
        switch (t.Name)
        {
            case "IGESData_IGESDumper":
                return new IGESData_IGESDumper(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made), Keep(Handle_IGESData_Protocol.DownCast(IgesProtocol(solid, made)), made));
            case "IGESData_IGESWriter": // In the parameter section.
                return new IGESData_IGESWriter(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
            case "Interface_CopyTool":
                return new Interface_CopyTool(Model(), IgesProtocol(solid, made));
            case "Interface_ShareTool":
                return new Interface_ShareTool(Model(), IgesProtocol(solid, made));
            case "Handle_Interface_Check":
                return ReadingCheck(made);
            case "Handle_IGESData_IGESReaderData":
                return Handle_IGESData_IGESReaderData.Create(10, 100);
            case "IGESData_ParamReader":
                var parameters = Keep(Handle_Interface_ParamSet.Create(40), made);
                Utf8Symbol one = Keep(Utf8Symbol.Intern("1"), made);
                for (int i = 0; i < 40; i++) parameters.Append(one, 1, Interface_ParamType.Interface_ParamInteger, 0);
                return new IGESData_ParamReader(Keep(parameters.Params(0, 0), made), ReadingCheck(made), 0, 40, 1);
        }
        return null;
    }

    // ---- Blend functions

    private static readonly Dictionary<string, string> BlendBases = new(StringComparer.Ordinal)
    {
        ["Blend_AppFunction"] = "BlendFunc_ConstRad", ["Blend_Function"] = "BlendFunc_ConstRad", ["Blend_FuncInv"] = "BlendFunc_ConstRadInv",
        ["Blend_CSFunction"] = "BlendFunc_CSConstRad", ["Blend_RstRstFunction"] = "BRepBlend_RstRstConstRad", ["Blend_SurfRstFunction"] = "BRepBlend_SurfRstConstRad",
        ["Blend_SurfCurvFuncInv"] = "BRepBlend_SurfCurvConstRadInv", ["Blend_SurfPointFuncInv"] = "BRepBlend_SurfPointConstRadInv",
        ["Blend_CurvPointFuncInv"] = "BRepBlend_CurvPointRadInv", ["BlendFunc_GenChamfer"] = "BlendFunc_Chamfer", ["BlendFunc_GenChamfInv"] = "BlendFunc_ChamfInv",
    };

    private static bool IsBlendFunction(Type type) =>
        BlendBases.ContainsKey(type.Name)
        || Named(type, "BlendFunc_") && (type.Name.EndsWith("Inv", StringComparison.Ordinal) || type.Name is "BlendFunc_Chamfer" or "BlendFunc_CSConstRad" or "BlendFunc_CSCircular"
                                             or "BlendFunc_ConstThroat" or "BlendFunc_ConstThroatWithPenetration")
        || Named(type, "BRepBlend_") && (type.Name.EndsWith("RadInv", StringComparison.Ordinal)
                                         || type.Name is "BRepBlend_SurfRstConstRad" or "BRepBlend_SurfRstEvolRad" or "BRepBlend_RstRstConstRad" or "BRepBlend_RstRstEvolRad");

    // Where the blend touches the plane z = 0 (x = 5) or x = 0 (z = 5), as a line of that plane; its parameter is y.
    private static Handle_Adaptor2d_Curve2d Restriction(bool second, List<IDisposable> made)
    {
        Handle_Geom2d_Line line = Keep(second ? Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(0, 5), made), Keep(new gp_Dir2d(1, 0), made))
                                             : Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(5, 0), made), Keep(new gp_Dir2d(0, 1), made)), made);
        var curve = Keep(Handle_Geom2dAdaptor_Curve.Create(Keep(line.AsGeom2d_Curve(), made), 0, 10), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor2d_Curve2d()), made);
    }

    private static Handle_Adaptor3d_Curve TouchedCurve(List<IDisposable> made) // x = 0, z = 5 along y.
    {
        var line = Keep(Handle_Geom_Line.Create(Keep(new gp_Pnt(0, 0, 5), made), Keep(new gp_Dir(0, 1, 0), made)), made);
        var curve = Keep(Handle_GeomAdaptor_Curve.Create(Keep(line.AsGeom_Curve(), made), 0, 10), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor3d_Curve()), made);
    }

    private static Handle_Law_Function ConstantLaw(List<IDisposable> made)
    {
        var law = Keep(Handle_Law_Constant.Create(), made);
        law.Set(5, 0, 10);
        return Keep(law.AsLaw_Function(), made);
    }

    private static int BlendSize(object function, string member) => // NbVariables or NbEquations; the inverted functions say only the latter.
        function.GetType().GetMethod(member, Type.EmptyTypes) is { } size ? Convert.ToInt32(size.Invoke(function, null)) : 4;

    private static math_VectorBase_double_ BlendUnknowns(object function, List<IDisposable> made)
    {
        string name = function.GetType().Name;
        int size = BlendSize(function, "NbVariables");
        if (name.StartsWith("BRepBlend_SurfRst", StringComparison.Ordinal) || name.StartsWith("BlendFunc_CS", StringComparison.Ordinal)) return Vector(made, 5, 1, 1);
        if (name.EndsWith("Inv", StringComparison.Ordinal))
            return name.StartsWith("BlendFunc_", StringComparison.Ordinal) ? Vector(made, 1, 1, 1, 5) // On the restriction, along the guide, on the other plane.
                : Vector(made, [.. ((double[])[1, 1, 5, 1]).Take(size)]);
        return size == 4 ? Vector(made, 5, 1, 1, 5) : Vector(made, [.. Enumerable.Repeat(1.0, size)]);
    }

    private static object BlendFamily(string name, List<IDisposable> made)
    {
        if (BlendBases.TryGetValue(name, out string? derived)) name = derived;
        if (name == "BlendFunc_ConstRad") return Blend(name, made);
        if (scene!.TryGetValue(name, out object? known)) return known;
        Type type = TypesByName()[name];
        ConstructorInfo constructor = type.GetConstructors().Where(c => c.GetParameters().All(p => p.ParameterType != type)).OrderByDescending(c => c.GetParameters().Length).First();
        object function = Keep((IDisposable)constructor.Invoke([.. constructor.GetParameters().Select(p => FamilyArgument(constructor, p, null, made)!)]), made);
        void Set(Type[] signature, params object[] arguments)
        {
            if (type.GetMethod("Set", signature) is { } set) Try(() => set.Invoke(function, arguments)); // Some functions refuse one of them.
        }
        Set([typeof(double), typeof(double)], 0.0, 10.0);
        Set([typeof(bool), typeof(Handle_Adaptor2d_Curve2d)], true, Restriction(false, made));
        Set([typeof(Handle_Adaptor2d_Curve2d)], Restriction(false, made));
        Set([typeof(gp_Pnt)], Keep(new gp_Pnt(0, 1, 5), made));
        Set([typeof(Handle_Adaptor3d_Surface), typeof(Handle_Adaptor2d_Curve2d)], BlendPlane(true, made), Restriction(true, made));
        Set([typeof(Handle_Adaptor3d_Surface), typeof(Handle_Adaptor2d_Curve2d), typeof(Handle_Adaptor3d_Surface), typeof(Handle_Adaptor2d_Curve2d)],
            BlendPlane(false, made), Restriction(false, made), BlendPlane(true, made), Restriction(true, made));
        MethodInfo? solved = type.GetMethod("IsSolution", [typeof(math_VectorBase_double_), typeof(double)]);
        bool chamfer = name.Contains("Asym", StringComparison.Ordinal);
        for (int choice = 1; choice <= 8; choice++)
        {
            Set([typeof(double), typeof(int)], 5.0, choice);
            Set([typeof(int)], choice);
            Set([typeof(double), typeof(double), typeof(int)], 5.0, chamfer ? Math.PI / 4 : 5.0, choice);
            Set([typeof(double)], 1.0);
            try
            {
                if (solved?.Invoke(function, [BlendUnknowns(function, made), 1e-3]) is true) break;
            }
            catch (TargetInvocationException) { } // The member then runs on the last choice.
        }
        return scene[name] = function;
    }

    private static object? FamilyArgument(MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        string name = parameter.Name ?? "", call = member.Name;
        ParameterInfo[] parameters = member.GetParameters();
        bool second = name.Contains('2', StringComparison.Ordinal) || name is "SurfRst" or "Rst" or "SurfRef" or "RstRef";
        bool guided = parameters.Any(p => p.Name is "Cg" or "CG" or "CGuide" or "CGuid" or "C1");
        int variables = receiver == null ? 4 : BlendSize(receiver, "NbVariables"), equations = receiver == null ? 4 : BlendSize(receiver, "NbEquations");
        switch (parameter.ParameterType.Name)
        {
            case "Handle_Adaptor3d_Surface": return BlendPlane(second, made);
            case "Handle_Adaptor2d_Curve2d": return Restriction(name is "Rst2" or "RstRef2" or "RstRef" || name == "Rst" && member is ConstructorInfo, made);
            case "Handle_Adaptor3d_Curve": return name == "C2" || name == "C" && guided ? TouchedCurve(made) : BlendGuide(made);
            case "Handle_Law_Function": return ConstantLaw(made);
            case "Blend_Point": // With the parameters of the two sides: on surfaces, on a surface and a curve, or on two restrictions.
                gp_Pnt first = Keep(new gp_Pnt(5, 1, 0), made), other = Keep(new gp_Pnt(0, 1, 5), made);
                return variables switch
                {
                    3 => new Blend_Point(first, other, 1, 5, 1, 1, Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec2d(0, 1), made)),
                    2 => new Blend_Point(first, other, 1, 5, 1, 1, 5, 1, 1, Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec(0, 1, 0), made), Keep(new gp_Vec2d(0, 1), made),
                                         Keep(new gp_Vec2d(1, 0), made)),
                    _ => BlendPoint(1, made),
                };
            case "math_Matrix": return Keep(new math_Matrix(1, equations, 1, variables, 0.0), made);
            case "math_VectorBase_double_":
                return receiver != null && name is "X" or "Sol" ? BlendUnknowns(receiver, made)
                    : Vector(made, new double[name is "F" ? equations : name is "Tol3d" or "Tol1D" ? Math.Max(8, variables) : variables]);
            case "Int32": return null;
            case "Double": return name is "Tol" or "BoundTol" or "SurfTol" or "AngleTol" or "Tol3d" or "Tol2d" ? 1e-3 : null;
        }
        return call == "Section" && receiver?.GetType().GetMethod("GetShape") != null ? BlendArgument(call, name, parameter.ParameterType, receiver, made) : null;
    }
}
