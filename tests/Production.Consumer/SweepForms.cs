// Step 13 of the sweep, third part of the fifth batch: extrema, local forms, fillet data, naming, transfers, the old Boolean operations and
// meshes. SweepStates.cs decides which class goes where.
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    // The same object for every call on one target.
    private static T Shared<T>(string key, Func<T> make, List<IDisposable> made) where T : IDisposable
    {
        if (scene!.TryGetValue(key, out object? known)) return (T)known;
        T value = Keep(make(), made);
        scene[key] = value;
        return value;
    }

    // ---- Extrema: the sphere of radius 5 around the origin and one of radius 2 around (20, 0, 0), or the line x = 20 along y

    private static Handle_Adaptor3d_Surface FarSphere(List<IDisposable> made)
    {
        Handle_Geom_Surface sphere = Keep(Keep(Handle_Geom_SphericalSurface.Create(Keep(new gp_Ax3(P(20, 0, 0, made), Up(made)), made), 2), made).AsGeom_Surface(), made);
        return Adapt(sphere, 2 * Math.PI, Math.PI / 2, made);
    }

    private static Handle_Adaptor3d_Curve FarLine(List<IDisposable> made)
    {
        var line = Keep(Handle_Geom_Line.Create(P(20, -10, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made);
        var curve = Keep(Handle_GeomAdaptor_Curve.Create(Keep(line.AsGeom_Curve(), made), 0, 20), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor3d_Curve()), made);
    }

    private static Handle_Adaptor2d_Curve2d FlatCurve(bool far, List<IDisposable> made) // The circle of radius 5, or the line x = 20.
    {
        Handle_Geom2d_Curve line = Keep(Keep(Handle_Geom2d_Line.Create(Keep(new gp_Pnt2d(20, -10), made), Keep(new gp_Dir2d(0, 1), made)), made).AsGeom2d_Curve(), made);
        var curve = Keep(Handle_Geom2dAdaptor_Curve.Create(far ? line : KindCurve2d("circle", made), far ? 0 : -1, far ? 20 : 1), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor2d_Curve2d()), made);
    }

    private static Handle_Adaptor3d_Curve RoundCurve(List<IDisposable> made)
    {
        var curve = Keep(Handle_GeomAdaptor_Curve.Create(KindCurve("circle", made), -1, 1), made);
        return Keep(SceneUpcast(curve, curve.AsAdaptor3d_Curve()), made);
    }

    private static int Unknowns(string owner) => owner == "Extrema_FuncExtSS" ? 4 : owner == "Extrema_FuncExtCS" ? 3 : 2;

    private static math_VectorBase_double_ Solution(string owner, List<IDisposable> made) => owner switch
    {
        "Extrema_FuncExtSS" => Vector(made, 0, 0, Math.PI, 0), "Extrema_FuncExtCS" => Vector(made, 10, 0, 0), "Extrema_FuncPSNorm" => Vector(made, 0, 0), _ => Vector(made, 0, 10),
    };

    private static bool IsExtremaState(Type type) => Named(type, "Extrema_GFuncExtPC_Adaptor") || Named(type, "Extrema_GGExtPC_Adaptor") || Named(type, "Extrema_GFuncExtCC_Adaptor");

    private static IDisposable? ExtremaReceiver(Type type, string call, List<IDisposable> made)
    {
        string name = type.Name;
        Handle_Adaptor3d_Surface Near() => PatchSurface("sphere", made);
        T Evaluated<T>(T function) where T : IDisposable // At the solution, which the members then give.
        {
            Keep(function, made);
            if (call is "Value" or "Values" or "Derivatives" or "Initialize") return function;
            int size = Unknowns(name);
            Invoke(function.GetType(), function, "Value", Solution(name, made), Vector(made, new double[size]));
            Invoke(function.GetType(), function, "GetStateNumber");
            return function;
        }
        switch (name)
        {
            case "Extrema_ExtElSS": return new Extrema_ExtElSS(Keep(new gp_Pln(), made), Keep(new gp_Pln(P(0, 0, 3, made), Up(made)), made));
            case "Extrema_ExtElCS":
                return new Extrema_ExtElCS(Keep(new gp_Lin(P(0, 0, 20, made), Keep(new gp_Dir(1, 0, 0), made)), made), Keep(new gp_Sphere(Keep(new gp_Ax3(), made), 5), made));
            case "Extrema_ExtSS": return Extrema_ExtSS.Create(Near(), FarSphere(made), 1e-6, 1e-6);
            case "Extrema_ExtPS": return Extrema_ExtPS.Create(P(20, 0, 0, made), Near(), 1e-6, 1e-6);
            case "Extrema_ExtCS": return Extrema_ExtCS.Create(FarLine(made), Near(), 1e-6, 1e-6);
            case "Extrema_ExtCC2d": return Extrema_ExtCC2d.Create(FlatCurve(false, made), FlatCurve(true, made));
            case "Extrema_FuncExtSS": return Evaluated(Extrema_FuncExtSS.Create(Near(), FarSphere(made)));
            case "Extrema_FuncExtCS": return Evaluated(Extrema_FuncExtCS.Create(FarLine(made), Near()));
            case "Extrema_FuncPSNorm": return Evaluated(Extrema_FuncPSNorm.Create(P(20, 0, 0, made), Near()));
        }
        if (!IsExtremaState(type)) return null;
        MethodInfo create = type.GetMethods(BindingFlags.Public | BindingFlags.Static).First(m => m.Name == "Create" && m.GetParameters().Length == 2);
        bool flat = create.GetParameters()[1].ParameterType == typeof(Handle_Adaptor2d_Curve2d);
        object round = flat ? FlatCurve(false, made) : RoundCurve(made), straight = flat ? FlatCurve(true, made) : FarLine(made);
        object point = flat ? Keep(new gp_Pnt2d(20, 0), made) : P(20, 0, 0, made);
        if (Named(type, "Extrema_GFuncExtCC")) return Evaluated((IDisposable)create.Invoke(null, [round, straight])!);
        var found = Keep((IDisposable)create.Invoke(null, [point, round])!, made);
        if (Named(type, "Extrema_GFuncExtPC") && call is not ("Value" or "Values" or "Derivative"))
        {
            type.GetMethod("Value", [typeof(double), typeof(double).MakeByRefType()])!.Invoke(found, [0.0, 0.0]);
            Invoke(type, found, "GetStateNumber");
        }
        return found;
    }

    private static object? ExtremaArgument(Type type, string name, Type t, List<IDisposable> made)
    {
        string owner = type.Name;
        int size = Unknowns(owner);
        return t.Name switch
        {
            "Int32" => 1,
            "math_VectorBase_double_" => name.Contains("UV", StringComparison.Ordinal) ? Solution(owner, made) : Vector(made, new double[size]),
            "math_Matrix" => Keep(new math_Matrix(1, size, 1, size, 0.0), made),
            _ => null,
        };
    }

    // ---- Local forms: a face of 20 x 20 in z = 0, a box of 10 x 20 x 30, and one of side 3 that stands on it

    private static BRepPrimAPI_MakeBox FormBox(bool added, List<IDisposable> made) => Shared(added ? "added box" : "form box", () =>
    {
        var box = added ? new BRepPrimAPI_MakeBox(P(2, 2, 30, made), 3, 3, 3) : new BRepPrimAPI_MakeBox(P(0, 0, 0, made), 10, 20, 30);
        Keep(box.Solid(), made);
        return box;
    }, made);

    private static TopoDS_Solid FormShape(bool added, List<IDisposable> made) => Shared(added ? "added solid" : "form solid", () => FormBox(added, made).Solid(), made);

    private static TopoDS_Face FormFace(bool added, List<IDisposable> made) => // Where they touch.
        Shared(added ? "added face" : "form face", () => added ? FormBox(true, made).BottomFace() : FormBox(false, made).TopFace(), made);

    private static TopoDS_Face FormBase(List<IDisposable> made) => Shared("form base", () => PlaneFace(made), made);

    private static TopoDS_Shape Part(TopoDS_Shape shape, TopAbs_ShapeEnum kind, int number, List<IDisposable> made) // The number-th one (from 0) as its own class.
    {
        var parts = Keep(new TopExp_Explorer(shape, kind), made);
        for (; number > 0; number--) parts.Next();
        TopoDS_Shape part = Keep(parts.Current(), made);
        return Keep(kind switch
        {
            TopAbs_ShapeEnum.TopAbs_VERTEX => TopoDSFunctions.Vertex(part), TopAbs_ShapeEnum.TopAbs_EDGE => TopoDSFunctions.Edge(part), TopAbs_ShapeEnum.TopAbs_WIRE => TopoDSFunctions.Wire(part),
            TopAbs_ShapeEnum.TopAbs_FACE => TopoDSFunctions.Face(part), TopAbs_ShapeEnum.TopAbs_SHELL => TopoDSFunctions.Shell(part), _ => part,
        }, made);
    }

    private static TopoDS_Edge EdgeOf(TopoDS_Shape shape, List<IDisposable> made, int number = 0) => (TopoDS_Edge)Part(shape, TopAbs_ShapeEnum.TopAbs_EDGE, number, made);

    private static TopoDS_Wire SplitWire(bool closed, List<IDisposable> made) => Shared(closed ? "closed wire" : "level wire", () =>
        closed ? Keep(new BRepBuilderAPI_MakePolygon(P(3, 3, 30, made), P(7, 3, 30, made), P(7, 7, 30, made), P(3, 7, 30, made), true), made).Wire() // Inside the top face.
               : Keep(new BRepBuilderAPI_MakeWire(Keep(Keep(new BRepBuilderAPI_MakeEdge(Segment(P(10, 0, 15, made), P(10, 20, 15, made), made)), made).Edge(), made)), made).Wire(), made); // Across the front face.

    private static TopoDS_Wire BentSpine(List<IDisposable> made) // A quarter circle that starts upwards at the origin: the pipe's curves must be no lines.
    {
        var axes = Keep(new gp_Ax2(P(20, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made), Keep(new gp_Dir(-1, 0, 0), made)), made);
        var arc = Keep(new BRepBuilderAPI_MakeEdge(Keep(new gp_Circ(axes, 20), made), 0, Math.PI / 2), made);
        return Keep(Keep(new BRepBuilderAPI_MakeWire(Keep(arc.Edge(), made)), made).Wire(), made);
    }

    private static NCollection_List_TopoDS_Shape ShapeList(List<IDisposable> made, params TopoDS_Shape[] shapes)
    {
        var list = Keep(new NCollection_List_TopoDS_Shape(), made);
        foreach (TopoDS_Shape shape in shapes) Keep(list.Append(shape), made);
        return list;
    }

    private static Handle_LocOpe_GluedShape Glued(List<IDisposable> made) => Shared("glued shape", () =>
    {
        var glued = Keep(Handle_LocOpe_GluedShape.Create(FormShape(true, made)), made);
        glued.GlueOnFace(FormFace(true, made));
        Keep(glued.OrientedFaces(), made);
        Keep(glued.GeneratingEdges(), made);
        return glued;
    }, made);

    private static TopoDS_Edge GluedEdge(List<IDisposable> made) => Keep(TopoDSFunctions.Edge(Keep(Keep(Glued(made).GeneratingEdges(), made).First(), made)), made);

    private static gp_Ax1 FormAxis(List<IDisposable> made) => Keep(new gp_Ax1(P(20, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made);

    private static IDisposable? FormReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "LocOpe_Prism": return new LocOpe_Prism(FormBase(made), Keep(new gp_Vec(0, 0, 5), made));
            case "LocOpe_LinearForm": return new LocOpe_LinearForm(FormBase(made), Keep(new gp_Vec(0, 0, 5), made), P(0, 0, 0, made), P(10, 0, 0, made));
            case "LocOpe_Revol":
                var turned = new LocOpe_Revol();
                turned.Perform(FormBase(made), FormAxis(made), 1);
                return turned;
            case "LocOpe_RevolutionForm":
                var form = new LocOpe_RevolutionForm();
                form.Perform(FormBase(made), FormAxis(made), 1);
                return form;
            case "LocOpe_Pipe":
                return new LocOpe_Pipe(BentSpine(made), FormBase(made));
            case "LocOpe_CSIntersector":
                var crossing = Keep(new LocOpe_CSIntersector(FormShape(false, made)), made);
                crossing.Perform(FormLines(made));
                return crossing;
            case "LocOpe_FindEdges":
                var same = Keep(new LocOpe_FindEdges(FormFace(false, made), FormFace(false, made)), made);
                same.InitIterator();
                return same;
            case "Handle_LocOpe_GluedShape":
                return call == "GlueOnFace" ? Handle_LocOpe_GluedShape.Create(FormShape(true, made)) : Glued(made);
            case "Handle_LocOpe_GeneratedShape": return SceneUpcast(Glued(made), Glued(made).AsLocOpe_GeneratedShape());
            case "Handle_LocOpe_WiresOnShape":
                var wires = Keep(Handle_LocOpe_WiresOnShape.Create(FormShape(false, made)), made);
                if (call.StartsWith("Bind", StringComparison.Ordinal)) return wires;
                wires.Bind(SplitWire(true, made), FormFace(false, made));
                wires.BindAll();
                wires.InitEdgeIterator();
                return wires;
            case "LocOpe_SplitShape":
                var split = Keep(new LocOpe_SplitShape(FormShape(false, made)), made);
                if (call != "Add") split.Add(SplitWire(true, made), FormFace(false, made));
                return split;
            case "LocOpe_SplitDrafts":
                var drafts = Keep(new LocOpe_SplitDrafts(FormShape(false, made)), made);
                if (call != "Perform") drafts.Perform(Keep(FormBox(false, made).FrontFace(), made), SplitWire(false, made), Up(made), Keep(new gp_Pln(P(0, 0, 15, made), Up(made)), made), 0.1);
                return drafts;
            case "LocOpe_Gluer":
                var gluer = Keep(new LocOpe_Gluer(FormShape(false, made), FormShape(true, made)), made);
                if (call == "Bind") return gluer;
                gluer.Bind(FormFace(true, made), FormFace(false, made));
                if (call != "Perform") gluer.Perform();
                return gluer;
            case "LocOpe_Generator": // The added box on the split top face, as the gluer does it.
                var holed = Keep(new LocOpe_SplitShape(FormShape(false, made)), made);
                holed.Add(Keep(TopoDSFunctions.Wire(Part(FormFace(true, made), TopAbs_ShapeEnum.TopAbs_WIRE, 0, made)), made), FormFace(false, made));
                var generator = Keep(new LocOpe_Generator(Keep(holed.Shape(), made)), made);
                if (call != "Perform") generator.Perform(Keep(SceneUpcast(Glued(made), Glued(made).AsLocOpe_GeneratedShape()), made));
                return generator;
        }
        return null;
    }

    private static NCollection_Sequence_gp_Lin FormLines(List<IDisposable> made)
    {
        var lines = Keep(new NCollection_Sequence_gp_Lin(), made);
        lines.Append(ThroughBox(made));
        return lines;
    }

    private static object? FormArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        bool form = owner is "LocOpe_Prism" or "LocOpe_Revol" or "LocOpe_LinearForm" or "LocOpe_RevolutionForm" or "LocOpe_Pipe", drafts = owner == "LocOpe_SplitDrafts";
        switch (t.Name)
        {
            case "TopoDS_Shape":
                if (form) return call == "Shapes" ? EdgeOf(FormBase(made), made) : FormBase(made);
                if (owner == "LocOpe_FindEdges") return FormFace(false, made);
                if (call is "DescendantShapes" or "ShapesFromShape") return drafts ? Keep(FormBox(false, made).FrontFace(), made) : FormFace(false, made);
                return FormShape(owner == "Handle_LocOpe_GluedShape" || name == "Snew", made);
            case "TopoDS_Face":
                return drafts ? Keep(FormBox(false, made).FrontFace(), made) : FormFace(owner == "Handle_LocOpe_GluedShape" || name == "Fnew", made);
            case "TopoDS_Wire":
                return owner == "LocOpe_Pipe" ? BentSpine(made) : SplitWire(!drafts, made);
            case "TopoDS_Edge":
                if (call == "Generated") return GluedEdge(made);
                return owner == "Handle_LocOpe_WiresOnShape" && call == "Bind" ? EdgeOf(name == "EonFace" ? FormFace(false, made) : SplitWire(true, made), made) : null;
            case "TopoDS_Vertex": return call == "Generated" ? Part(GluedEdge(made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made) : null;
            case "NCollection_List_TopoDS_Shape": return ShapeList(made, SplitWire(true, made));
            case "NCollection_Sequence_gp_Lin": return FormLines(made);
            case "NCollection_Sequence_gp_Pnt":
                var points = Keep(new NCollection_Sequence_gp_Pnt(), made);
                points.Append(P(10, 10, 0, made));
                return points;
            case "Handle_LocOpe_GeneratedShape": return SceneUpcast(Glued(made), Glued(made).AsLocOpe_GeneratedShape());
            case "gp_Vec": return new gp_Vec(0, 0, name == "V" ? 5 : 1);
            case "gp_Ax1": return FormAxis(made);
            case "gp_Dir": return Up(made);
            case "gp_Pln": return new gp_Pln(P(0, 0, 15, made), Up(made));
            case "Double": return drafts ? 0.1 : name == "Angle" ? 1.0 : null;
            case "Int32": return 1;
        }
        return null;
    }

    // ---- Data of fillets

    private static TopoDS_Shape Column(List<IDisposable> made) => Shared("column", () => Keep(new BRepPrimAPI_MakeCylinder(5, 10), made).Shape(), made);

    private static TopoDS_Edge ColumnRim(List<IDisposable> made) // A closed edge: its spine is periodic.
    {
        for (int i = 0; ; i++)
        {
            TopoDS_Edge edge = EdgeOf(Column(made), made, i);
            if (BRep_Tool.IsClosed(edge)) return edge;
        }
    }

    private static Handle_ChFiDS_Spine RoundSpine(bool chamfer, List<IDisposable> made)
    {
        if (chamfer)
        {
            var bevels = Shared("rim chamfer", () => new ChFi3d_ChBuilder(Column(made)), made);
            bevels.Add(1, ColumnRim(made));
            return Keep(bevels.Value(1), made);
        }
        var rounds = Shared("rim fillet", () => new ChFi3d_FilBuilder(Column(made)), made);
        rounds.Add(1, ColumnRim(made));
        return Keep(rounds.Value(1), made);
    }

    private static IDisposable? FilletDataReceiver(string name, string call, List<IDisposable> made)
    {
        TopoDS_Edge Edge() => S<TopoDS_Edge>("TopoDS_Edge", made);
        TopoDS_Shape Box() => S<TopoDS_Shape>("TopoDS_Shape", made);
        switch (name)
        {
            case "ChFiDS_StripeMap":
                var stripes = new ChFiDS_StripeMap();
                stripes.Add(S<TopoDS_Vertex>("TopoDS_Vertex", made), Keep(Handle_ChFiDS_Stripe.Create(), made));
                return stripes;
            case "ChFiDS_CommonPoint":
                var point = new ChFiDS_CommonPoint();
                point.SetPoint(P(0, 0, 0, made));
                point.SetArc(1e-3, Edge(), 0.5, TopAbs_Orientation.TopAbs_FORWARD);
                point.SetVector(Keep(new gp_Vec(1, 0, 0), made));
                point.SetVertex(S<TopoDS_Vertex>("TopoDS_Vertex", made));
                return point;
            case "ChFiDS_Map":
                var map = new ChFiDS_Map();
                map.Fill(Box(), TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_FACE);
                return map;
            case "Handle_ChFiDS_SurfData":
                var data = Handle_ChFiDS_SurfData.Create();
                data.SetIndexOfC1(1);
                data.SetIndexOfC2(2);
                return data;
            case "Handle_ChFiDS_Spine" or "Handle_ChFiDS_FilSpine" or "Handle_ChFiDS_ChamfSpine":
                bool chamfer = name == "Handle_ChFiDS_ChamfSpine";
                if (call is "Period" or "Circle")
                    return name switch
                    {
                        "Handle_ChFiDS_FilSpine" => Handle_ChFiDS_FilSpine.DownCast(RoundSpine(false, made)), "Handle_ChFiDS_ChamfSpine" => Handle_ChFiDS_ChamfSpine.DownCast(RoundSpine(true, made)),
                        _ => RoundSpine(false, made),
                    };
                if (call == "OffsetEdges")
                {
                    var spine = (IDisposable)Scene(name, made);
                    Invoke(spine.GetType(), spine, "SetOffsetEdges", Edge());
                    return spine;
                }
                if (call == "SetRadius") // Before the fillet is computed.
                {
                    var planned = Keep(new ChFi3d_FilBuilder(Box()), made);
                    planned.Add(1, Edge());
                    return Handle_ChFiDS_FilSpine.DownCast(Keep(planned.Value(1), made));
                }
                if (chamfer && call is "Dists" or "GetDistAngle" or "GetDist")
                {
                    var bevel = Handle_ChFiDS_ChamfSpine.Create();
                    if (call == "Dists") bevel.SetDists(1, 2);
                    else if (call == "GetDist") bevel.SetDist(1);
                    else bevel.SetDistAngle(1, 0.5);
                    return bevel;
                }
                if (name == "Handle_ChFiDS_FilSpine" && call == "ChangeLaw") // The radius varies along the edge.
                {
                    var varying = Keep(new ChFi3d_FilBuilder(Box()), made);
                    varying.Add(Edge());
                    varying.SetRadius(Keep(new gp_XY(0, 1), made), 1, 1);
                    varying.SetRadius(Keep(new gp_XY(1, 2), made), 1, 1);
                    varying.Compute();
                    return Handle_ChFiDS_FilSpine.DownCast(Keep(varying.Value(1), made));
                }
                return null;
        }
        return null;
    }

    private static object? FilletDataArgument(string owner, string call, string name, Type t, List<IDisposable> made) => t.Name switch
    {
        "TopoDS_Vertex" => S<TopoDS_Vertex>("TopoDS_Vertex", made),
        "TopoDS_Shape" => owner == "ChFiDS_Map" && call != "Fill" ? S<TopoDS_Edge>("TopoDS_Edge", made) : null,
        "TopoDS_Edge" => S<TopoDS_Edge>("TopoDS_Edge", made),
        "Int32" => 1,
        "gp_XY" => new gp_XY(0.5, 1),
        "TopAbs_ShapeEnum" => name == "T1" ? TopAbs_ShapeEnum.TopAbs_EDGE : TopAbs_ShapeEnum.TopAbs_FACE,
        _ => null,
    };

    // ---- Naming: the box of the scene modified into the second one

    private static Handle_TNaming_NamedShape NamedResult(List<IDisposable> made) => Shared("named result", () =>
    {
        var builder = Keep(TNaming_Builder.Create(NamedLabel(made)), made);
        builder.Modify(S<TopoDS_Shape>("TopoDS_Shape", made), S<TopoDS_Shape>("box2", made));
        return builder.NamedShape();
    }, made);

    private static IDisposable? NamingReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "TNaming_SameShapeIterator":
                NamedResult(made);
                return TNaming_SameShapeIterator.Create(S<TopoDS_Shape>("box2", made), NamedLabel(made));
            case "TNaming_IteratorOnShapesSet":
                return new TNaming_IteratorOnShapesSet(Keep(new TNaming_ShapesSet(S<TopoDS_Shape>("TopoDS_Shape", made)), made));
            case "TNaming_Identifier":
                Handle_TNaming_NamedShape context = NamedResult(made);
                var identifier = Keep(TNaming_Identifier.Create(NamedLabel(made), Part(S<TopoDS_Shape>("box2", made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made), context, false), made);
                if (call.EndsWith("Arg", StringComparison.Ordinal)) identifier.InitArgs();
                return identifier;
        }
        return null;
    }

    private static object? NamingArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        if (owner == "Handle_TNaming_TranslateTool" && t.Name == "TopoDS_Shape")
        {
            if (call.StartsWith("Make", StringComparison.Ordinal)) return Activator.CreateInstance(TypesByName()["TopoDS_" + call["Make".Length..]]);
            if (call == "Add") return name == "S1" ? Fresh("Compound", made) : S<TopoDS_Shape>("TopoDS_Shape", made);
            if (call == "UpdateVertex") return Keep(new BRepBuilderAPI_MakeVertex(P(name == "S1" ? 1 : 2, 0, 0, made)), made).Vertex();
            return null;
        }
        switch (t.Name)
        {
            case "Handle_TNaming_NamedShape": return NamedResult(made);
            case "TDF_Label": NamedResult(made); return call == "Replicate" ? NewLabel(made) : NamedLabel(made);
            case "gp_Trsf":
                var shift = new gp_Trsf();
                shift.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
                return shift;
            case "TNaming_Evolution": return TNaming_Evolution.TNaming_MODIFY;
            case "TopoDS_Shape":
                NamedResult(made);
                return S<TopoDS_Shape>(call is "GeneratedShape" or "BuildDescendants" || name == "From" ? "TopoDS_Shape" : "box2", made);
        }
        return null;
    }

    // ---- Transfers: the STEP file of the scene, and processes with one bound object

    private static Handle_Standard_Transient Started(List<IDisposable> made) =>
        Shared("started", () => SceneUpcast(Shared("started text", () => Handle_TCollection_HAsciiString.Create("occt"), made), Shared("started text", () => Handle_TCollection_HAsciiString.Create("occt"), made).AsStandard_Transient()), made);

    private static Handle_Transfer_Finder StartedFinder(List<IDisposable> made) => Shared("started finder", () =>
    {
        var mapper = Keep(Handle_Transfer_TransientMapper.Create(Started(made)), made);
        return SceneUpcast(mapper, mapper.AsTransfer_Finder());
    }, made);

    private static Handle_XSControl_WorkSession ReadSession(List<IDisposable> made) => Shared("read session", () => S<STEPControl_Reader>("STEPControl_Reader", made).WS(), made);

    private static Handle_Interface_InterfaceModel ReadModel(List<IDisposable> made) => Shared("read model", () => ReadSession(made).Model(), made);

    private static Handle_Transfer_ActorOfTransientProcess ReadActor(List<IDisposable> made) =>
        Shared("read actor", () => Keep(ReadSession(made).NormAdaptor(), made).ActorRead(ReadModel(made)), made);

    private static Handle_Standard_Transient ReadRoot(List<IDisposable> made) =>
        Shared("read root", () => { STEPControl_Reader reader = S<STEPControl_Reader>("STEPControl_Reader", made); reader.NbRootsForTransfer(); return reader.RootForTransfer(1); }, made);

    private static IDisposable? TransferReceiver(string name, string call, List<IDisposable> made)
    {
        bool several = call == "AddMultiple";
        switch (name)
        {
            case "TransferBRep_Reader":
                var reader = Keep(new TransferBRep_Reader(), made);
                reader.SetModel(ReadModel(made));
                reader.SetProtocol(Keep(ReadSession(made).Protocol(), made));
                reader.SetActor(ReadActor(made));
                reader.BeginTransfer();
                var process = Keep(reader.TransientProcess(), made); // The results that an actor would give.
                process.SetRootManagement(true);
                TransferBRep.SetShapeResult(process, ReadRoot(made), S<TopoDS_Shape>("TopoDS_Shape", made));
                process.SetRoot(ReadRoot(made));
                if (call == "Transient") process.Rebind(ReadRoot(made), StartedBinder(made));
                if (call != "EndTransfer") reader.EndTransfer();
                return reader;
            case "Handle_Transfer_TransientProcess" or "Handle_Transfer_ProcessForTransient":
                var entities = Keep(Handle_Transfer_TransientProcess.Create(), made);
                entities.SetRootManagement(true);
                if (several) entities.BindMultiple(Started(made));
                else entities.BindTransient(Started(made), Started(made));
                entities.SetRoot(Started(made));
                return name == "Handle_Transfer_TransientProcess" ? entities : SceneUpcast(entities, entities.AsTransfer_ProcessForTransient());
            case "Handle_Transfer_FinderProcess" or "Handle_Transfer_ProcessForFinder":
                var finders = Keep(Handle_Transfer_FinderProcess.Create(), made);
                finders.SetRootManagement(true);
                if (several) finders.BindMultiple(StartedFinder(made));
                else finders.BindTransient(StartedFinder(made), Started(made));
                finders.SetRoot(StartedFinder(made));
                return name == "Handle_Transfer_FinderProcess" ? finders : SceneUpcast(finders, finders.AsTransfer_ProcessForFinder());
            case "Handle_TransferBRep_ShapeBinder":
                return call is "Shell" or "Compound" or "CompSolid" ? Handle_TransferBRep_ShapeBinder.Create(call == "Shell" ? OfKind(call, made) : Fresh(call, made)) : null;
            case "Transfer_TransferOutput":
                var output = Keep(Handle_Transfer_TransientProcess.Create(), made);
                output.SetModel(ReadModel(made));
                output.SetGraph(Keep(Handle_Interface_HGraph.Create(ReadModel(made), Keep(ReadSession(made).Protocol(), made)), made));
                output.SetActor(Keep(ReadActor(made).AsTransfer_ActorOfProcessForTransient(), made));
                return new Transfer_TransferOutput(output, ReadModel(made));
            case "Transfer_IteratorOfProcessForTransient":
                var results = Keep(new Transfer_IteratorOfProcessForTransient(true), made);
                results.Add(StartedBinder(made), Started(made));
                results.Start();
                return results;
            case "Transfer_IteratorOfProcessForFinder":
                var written = Keep(new Transfer_IteratorOfProcessForFinder(true), made);
                written.Add(StartedBinder(made), StartedFinder(made));
                written.Start();
                return written;
            case "Handle_Transfer_MultipleBinder":
                var multiple = Handle_Transfer_MultipleBinder.Create();
                multiple.AddResult(Started(made));
                return multiple;
        }
        return null;
    }

    private static Handle_Transfer_Binder StartedBinder(List<IDisposable> made)
    {
        var binder = Keep(Handle_Transfer_SimpleBinderOfTransient.Create(), made);
        binder.SetResult(Started(made));
        return Keep(SceneUpcast(binder, binder.AsTransfer_Binder()), made);
    }

    private static object? TransferArgument(string owner, string name, Type t, List<IDisposable> made) => t.Name switch
    {
        "Int32" => 1,
        "Handle_Standard_Transient" => owner is "Transfer_TransferOutput" or "TransferBRep_Reader" ? ReadRoot(made) : name is "start" or "res" ? Started(made) : null,
        "Handle_Transfer_Finder" => StartedFinder(made),
        "Handle_Interface_InterfaceModel" => ReadModel(made),
        "Handle_Transfer_ActorOfTransientProcess" => ReadActor(made),
        _ => null,
    };

    // ---- The old Boolean operations (TopOpeBRep): the two boxes of the scene and their parts

    private static TopoDS_Shape OperationBox(bool second, List<IDisposable> made) => S<TopoDS_Shape>(second ? "box2" : "TopoDS_Shape", made);

    // A part of the first box, or of the second if the parameter's name ends with 2; the kind comes from the name's letters.
    private static TopoDS_Shape? OperationPart(string name, List<IDisposable> made)
    {
        TopoDS_Shape box = OperationBox(name.EndsWith('2'), made);
        return name.TrimEnd('1', '2') switch
        {
            "F" or "FF" or "FRef" or "aFaceObj" or "edgeFace" or "toFace" or "aFace" => Part(box, TopAbs_ShapeEnum.TopAbs_FACE, 0, made),
            "E" or "EF" or "EE" or "Eref" or "anEObj" or "anEdge" or "Ein" or "Eou" or "aPieceToPerform" or "aOriginalEdge" => EdgeOf(box, made),
            "W" => Part(box, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made),
            "V" or "aVertex" => Part(box, TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made),
            "SH" or "She" => Part(box, TopAbs_ShapeEnum.TopAbs_SHELL, 0, made),
            "SO" or "SOF" => box,
            _ => null,
        };
    }

    private static TopOpeBRepBuild_GTopo Fusion(List<IDisposable> made) => Keep(TopOpeBRepBuild_GTool.GFusUnsh(TopAbs_ShapeEnum.TopAbs_FACE, TopAbs_ShapeEnum.TopAbs_FACE), made);

    private static TopOpeBRepBuild_ShapeSet EdgeSet(List<IDisposable> made) => Shared("edge set", () => // The edges of one face, joined at their vertices.
    {
        var set = new TopOpeBRepBuild_ShapeSet(TopAbs_ShapeEnum.TopAbs_VERTEX);
        TopoDS_Shape face = OperationPart("F", made)!;
        for (int i = 0; i < 4; i++) set.AddStartElement(EdgeOf(face, made, i));
        set.AddShape(Part(face, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
        set.InitShapes();
        set.InitStartElements();
        return set;
    }, made);

    private static TopOpeBRepBuild_WireEdgeSet FaceEdges(bool filled, List<IDisposable> made)
    {
        TopoDS_Shape face = OperationPart("F", made)!;
        var set = Keep(new TopOpeBRepBuild_WireEdgeSet(face), made);
        if (filled) for (int i = 0; i < 4; i++) set.AddStartElement(EdgeOf(face, made, i));
        return set;
    }

    private static TopOpeBRepBuild_ShellFaceSet SolidFaces(bool filled, List<IDisposable> made)
    {
        var set = Keep(new TopOpeBRepBuild_ShellFaceSet(), made);
        if (filled) for (int i = 0; i < 6; i++) set.AddStartElement(Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE, i, made));
        return set;
    }

    private static TopOpeBRepBuild_PaveSet EdgePaves(bool filled, List<IDisposable> made)
    {
        TopoDS_Edge edge = EdgeOf(OperationBox(false, made), made);
        var set = Keep(new TopOpeBRepBuild_PaveSet(edge), made);
        set.RemovePV(false); // Else it drops the edge's own vertices.
        double first = 0, last = 0;
        BRep_Tool.Range(edge, ref first, ref last);
        for (int i = 0; filled && i < 2; i++)
            set.Append(Keep(Handle_TopOpeBRepBuild_Pave.Create(Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, i, made), i == 0 ? first : last, true), made));
        if (filled) set.InitLoop();
        return set;
    }

    private static Handle_TopOpeBRepBuild_Loop EdgeLoop(int number, List<IDisposable> made) => Keep(Handle_TopOpeBRepBuild_Loop.Create(EdgeOf(OperationPart("F", made)!, made, number)), made);

    // One interference of the kind, or of the two boxes' intersection.
    private static Handle_TopOpeBRepDS_Interference Interference(string kind, List<IDisposable> made)
    {
        var enters = Keep(new TopOpeBRepDS_Transition(TopAbs_State.TopAbs_OUT, TopAbs_State.TopAbs_IN), made);
        switch (kind)
        {
            case "curve":
                var curve = Keep(Handle_TopOpeBRepDS_SurfaceCurveInterference.Create(enters, TopOpeBRepDS_Kind.TopOpeBRepDS_FACE, 1, TopOpeBRepDS_Kind.TopOpeBRepDS_CURVE, 1, KindCurve2d("line", made)), made);
                return Keep(SceneUpcast(curve, curve.AsTopOpeBRepDS_Interference()), made);
            case "point":
                var point = Keep(Handle_TopOpeBRepDS_CurvePointInterference.Create(enters, TopOpeBRepDS_Kind.TopOpeBRepDS_CURVE, 1, TopOpeBRepDS_Kind.TopOpeBRepDS_POINT, 1, 0.5), made);
                return Keep(SceneUpcast(point, point.AsTopOpeBRepDS_Interference()), made);
            case "vertex":
                var vertex = Keep(Handle_TopOpeBRepDS_EdgeVertexInterference.Create(enters, TopOpeBRepDS_Kind.TopOpeBRepDS_EDGE, 1, 1, true, TopOpeBRepDS_Config.TopOpeBRepDS_SAMEORIENTED, 0.5), made);
                return Keep(SceneUpcast(vertex, vertex.AsTopOpeBRepDS_Interference()), made);
            case "surface":
                var surface = Keep(Handle_TopOpeBRepDS_SolidSurfaceInterference.Create(enters, TopOpeBRepDS_Kind.TopOpeBRepDS_SOLID, 1, TopOpeBRepDS_Kind.TopOpeBRepDS_SURFACE, 1), made);
                return Keep(SceneUpcast(surface, surface.AsTopOpeBRepDS_Interference()), made);
        }
        TopOpeBRepDS_DataStructure data = S<TopOpeBRepDS_DataStructure>("TopOpeBRepDS_DataStructure", made);
        for (int i = 1, count = data.NbShapes(); i <= count; i++)
        {
            if (Keep(data.Shape(i), made).ShapeType() != TopAbs_ShapeEnum.TopAbs_EDGE) continue;
            var found = Keep(data.ShapeInterferences(i), made);
            if (found.Size() > 0) return Keep(found.First(), made);
        }
        throw new InvalidOperationException("The boxes' edges have no interference.");
    }

    private static NCollection_List_opencascade__handle_TopOpeBRepDS_Interference Interferences(string kind, List<IDisposable> made)
    {
        var list = Keep(new NCollection_List_opencascade__handle_TopOpeBRepDS_Interference(), made);
        Keep(list.Append(Interference(kind, made)), made);
        return list;
    }

    private static TopoDS_Face SquareFace(double corner, List<IDisposable> made) => // In z = 0, of side 20.
        Shared("square face " + corner, () => Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Up(made)), made), corner, corner + 20, corner, corner + 20), made).Face(), made);

    private static (TopoDS_Edge, TopoDS_Edge) CrossingEdges(List<IDisposable> made) // Of two faces in one plane that overlap.
    {
        var trial = Keep(new TopOpeBRep_EdgesIntersector(), made);
        trial.SetFaces(SquareFace(-10, made), SquareFace(0, made));
        for (int i = 0; i < 16; i++)
        {
            (TopoDS_Edge first, TopoDS_Edge second) = (EdgeOf(SquareFace(-10, made), made, i / 4), EdgeOf(SquareFace(0, made), made, i % 4));
            trial.Perform(first, second);
            if (trial.NbPoints() > 0) return (first, second);
        }
        throw new InvalidOperationException("No edges of the faces cross.");
    }

    private static TopoDS_Edge PiercingEdge(List<IDisposable> made) => Shared("piercing edge", () => Keep(new BRepBuilderAPI_MakeEdge(P(1, 2, -5, made), P(1, 2, 5, made)), made).Edge(), made);

    private static IDisposable? OperationReceiver(string name, string call, List<IDisposable> made)
    {
        switch (name)
        {
            case "TopOpeBRepBuild_ShapeSet":
                TopOpeBRepBuild_ShapeSet set = EdgeSet(made);
                if (call.EndsWith("Neighbour", StringComparison.Ordinal)) set.InitNeighbours(EdgeOf(OperationPart("F", made)!, made));
                return set;
            case "TopOpeBRepBuild_WireEdgeSet": return FaceEdges(true, made);
            case "TopOpeBRepBuild_ShellFaceSet": return SolidFaces(true, made);
            case "TopOpeBRepBuild_PaveSet": return EdgePaves(true, made);
            case "TopOpeBRepBuild_LoopSet":
                var loops = Keep(new TopOpeBRepBuild_LoopSet(), made);
                var list = Keep(new NCollection_List_opencascade__handle_TopOpeBRepBuild_Loop(), made);
                Keep(list.Append(EdgeLoop(0, made)), made);
                loops.SetChangeListOfLoop(list);
                loops.InitLoop();
                return loops;
            case "TopOpeBRepBuild_VertexInfo":
                var info = new TopOpeBRepBuild_VertexInfo();
                info.AppendPassed(EdgeOf(OperationBox(false, made), made));
                return info;
            case "TopOpeBRepBuild_BlockBuilder":
                var blocks = new TopOpeBRepBuild_BlockBuilder(EdgeSet(made));
                blocks.InitBlock();
                return blocks;
            case "TopOpeBRepBuild_FaceBuilder":
                var faces = Keep(new TopOpeBRepBuild_FaceBuilder(FaceEdges(true, made), OperationPart("F", made)!), made);
                faces.InitFace();
                if (call != "NextFace" && call != "InitFace") faces.InitWire();
                if (call is "Edge" or "NextEdge" or "AddEdgeWire") faces.InitEdge();
                return faces;
            case "TopOpeBRepBuild_SolidBuilder":
                var solids = Keep(new TopOpeBRepBuild_SolidBuilder(SolidFaces(true, made)), made);
                solids.InitSolid();
                if (call != "NextSolid" && call != "InitSolid") solids.InitShell();
                if (call is "Face" or "NextFace") solids.InitFace();
                return solids;
            case "TopOpeBRepBuild_EdgeBuilder":
                var edges = Keep(new TopOpeBRepBuild_EdgeBuilder(EdgePaves(true, made), Keep(new TopOpeBRepBuild_PaveClassifier(EdgeOf(OperationBox(false, made), made)), made)), made);
                edges.InitEdge();
                if (call is "Vertex" or "NextVertex" or "Parameter") edges.InitVertex();
                return edges;
            case "TopOpeBRepBuild_LoopClassifier" or "TopOpeBRepBuild_CompositeClassifier" or "TopOpeBRepBuild_WireEdgeClassifier" or "TopOpeBRepBuild_ShellFaceClassifier":
                bool volumes = name == "TopOpeBRepBuild_ShellFaceClassifier";
                TopOpeBRepBuild_CompositeClassifier sides = volumes
                    ? TopOpeBRepBuild_ShellFaceClassifier.Create(Keep(new TopOpeBRepBuild_BlockBuilder(SolidFaces(true, made)), made))
                    : TopOpeBRepBuild_WireEdgeClassifier.Create(OperationPart("F", made)!, Keep(new TopOpeBRepBuild_BlockBuilder(FaceEdges(true, made)), made));
                Keep(sides, made);
                if (call is "CompareElement" or "State")
                {
                    sides.ResetElement(Part(OperationBox(true, made), volumes ? TopAbs_ShapeEnum.TopAbs_FACE : TopAbs_ShapeEnum.TopAbs_EDGE, 0, made));
                    if (call == "State") sides.CompareElement(Part(OperationBox(false, made), volumes ? TopAbs_ShapeEnum.TopAbs_FACE : TopAbs_ShapeEnum.TopAbs_EDGE, 0, made));
                }
                return sides;
            case "TopOpeBRepBuild_Builder1":
                S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made);
                var old = Keep(new TopOpeBRepBuild_Builder1(Keep(new TopOpeBRepDS_BuildTool(), made)), made);
                old.Perform(S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made), OperationBox(false, made), OperationBox(true, made));
                return old;
            case "TopOpeBRepTool_ShapeClassifier":
                if (call == "P2D")
                {
                    var flat = new TopOpeBRepTool_ShapeClassifier(OperationPart("F", made)!);
                    flat.StateP2DReference(Keep(new gp_Pnt2d(1, 1), made));
                    return flat;
                }
                var classifier = new TopOpeBRepTool_ShapeClassifier(OperationBox(false, made));
                if (call == "P3D") classifier.StateP3DReference(P(1, 1, 1, made));
                return classifier;
            case "TopOpeBRepTool_BoxSort":
                var sort = Keep(new TopOpeBRepTool_BoxSort(Keep(Handle_TopOpeBRepTool_HBoxTool.Create(), made)), made);
                sort.AddBoxesMakeCOB(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE);
                return sort;
            case "Handle_TopOpeBRepTool_HBoxTool":
                var boxes = Keep(Handle_TopOpeBRepTool_HBoxTool.Create(), made);
                boxes.AddBoxes(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE);
                return boxes;
            case "TopOpeBRepTool_CLASSI":
                var classes = Keep(new TopOpeBRepTool_CLASSI(), made);
                classes.Init2d((TopoDS_Face)OperationPart("F", made)!);
                classes.Add2d(Part(OperationPart("F", made)!, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
                return classes;
            case "TopOpeBRepTool_REGUW":
                var regular = Keep(new TopOpeBRepTool_REGUW((TopoDS_Face)OperationPart("F", made)!), made);
                regular.Init(Part(OperationPart("F", made)!, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
                if (call is not ("Init" or "MapS")) regular.MapS();
                if (call == "NextinBlock") regular.InitBlock();
                return regular;
            case "TopOpeBRepTool_REGUS":
                var shell = Keep(new TopOpeBRepTool_REGUS(), made);
                shell.Init(Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_SHELL, 0, made));
                if (call is not ("Init" or "MapS")) shell.MapS();
                return shell;
            case "TopOpeBRepDS_CurveIterator": return TopOpeBRepDS_CurveIterator.Create(Interferences("curve", made));
            case "TopOpeBRepDS_SurfaceIterator": return TopOpeBRepDS_SurfaceIterator.Create(Interferences("surface", made));
            case "TopOpeBRepDS_PointIterator": return TopOpeBRepDS_PointIterator.Create(Interferences(call.EndsWith("Oriented", StringComparison.Ordinal) ? "vertex" : "point", made));
            case "Handle_TopOpeBRepDS_GapTool":
                S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made);
                return Handle_TopOpeBRepDS_GapTool.Create(S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made));
            case "Handle_TopOpeBRepDS_HDataStructure":
                S<TopOpeBRep_DSFiller>("TopOpeBRep_DSFiller", made);
                return S<Handle_TopOpeBRepDS_HDataStructure>("Handle_TopOpeBRepDS_HDataStructure", made);
            case "TopOpeBRep_EdgesIntersector":
                var crossing = Keep(new TopOpeBRep_EdgesIntersector(), made);
                crossing.SetFaces(SquareFace(-10, made), SquareFace(0, made));
                (TopoDS_Edge first, TopoDS_Edge second) = CrossingEdges(made);
                if (call != "Perform") crossing.Perform(first, second);
                if (call != "Perform") crossing.InitPoint();
                return crossing;
            case "TopOpeBRep_FaceEdgeIntersector":
                var pierced = Keep(new TopOpeBRep_FaceEdgeIntersector(), made);
                if (call == "Perform") return pierced;
                pierced.Perform(SquareFace(-10, made), PiercingEdge(made));
                pierced.InitPoint();
                return pierced;
            case "TopOpeBRep_ShapeIntersector":
                var shapes = Keep(new TopOpeBRep_ShapeIntersector(), made);
                if (call != "InitIntersection") shapes.InitIntersection(OperationBox(false, made), OperationBox(true, made));
                return shapes;
            case "TopOpeBRep_ShapeScanner":
                var scanner = Keep(new TopOpeBRep_ShapeScanner(), made);
                scanner.AddBoxesMakeCOB(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE);
                scanner.ChangeBoxSort().HBoxTool().AddBoxes(OperationBox(true, made), TopAbs_ShapeEnum.TopAbs_FACE);
                scanner.Init(OperationPart("F2", made)!);
                return scanner;
            case "TopOpeBRep_Point2d":
                var common = new TopOpeBRep_Point2d();
                if (call == "Vertex") common.SetVertex(1, S<TopoDS_Vertex>("TopoDS_Vertex", made));
                if (call == "Pint") common.SetPint(Keep(new IntRes2d_IntersectionPoint(), made));
                return common;
            case "TopOpeBRep_WPointInterIterator":
                var walked = TopOpeBRep_WPointInterIterator.Create(S<TopOpeBRep_LineInter>("TopOpeBRep_LineInter", made));
                walked.Init();
                return walked;
            case "TopOpeBRep_VPointInterIterator":
                var ends = TopOpeBRep_VPointInterIterator.Create(S<TopOpeBRep_LineInter>("TopOpeBRep_LineInter", made));
                ends.Init();
                return ends;
        }
        return null;
    }

    private static object? OperationArgument(string owner, string call, string name, Type t, object? receiver, List<IDisposable> made)
    {
        switch (t.Name)
        {
            case "TopAbs_ShapeEnum": return owner == "TopOpeBRepBuild_ShapeSet" ? TopAbs_ShapeEnum.TopAbs_EDGE : owner.StartsWith("TopOpeBRepTool_", StringComparison.Ordinal) ? TopAbs_ShapeEnum.TopAbs_FACE : null;
            case "TopOpeBRepBuild_GTopo": return Fusion(made);
            case "TopOpeBRepBuild_ShapeSet": return EdgeSet(made);
            case "TopOpeBRepBuild_WireEdgeSet": return FaceEdges(call.Contains("Make", StringComparison.Ordinal), made);
            case "TopOpeBRepBuild_ShellFaceSet": return SolidFaces(call.Contains("Make", StringComparison.Ordinal), made);
            case "TopOpeBRepBuild_PaveSet": return EdgePaves(call.Contains("Make", StringComparison.Ordinal), made);
            case "TopOpeBRepBuild_LoopSet": return OperationReceiver(t.Name, "", made);
            case "TopOpeBRepBuild_BlockIterator": return (receiver as TopOpeBRepBuild_BlockBuilder)?.BlockIterator();
            case "Handle_TopOpeBRepBuild_Loop":
                if (!owner.EndsWith("Classifier", StringComparison.Ordinal)) return EdgeLoop(name == "L2" ? 1 : 0, made);
                return Handle_TopOpeBRepBuild_Loop.Create(Part(OperationBox(name == "L2", made), owner == "TopOpeBRepBuild_ShellFaceClassifier" ? TopAbs_ShapeEnum.TopAbs_SHELL : TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
            case "NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher" when owner == "TopOpeBRepBuild_Tools":
                var ancestors = Keep(new NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
                bool corners = name == "aMapVertexEdges";
                TopExp.MapShapesAndAncestors(OperationBox(false, made), corners ? TopAbs_ShapeEnum.TopAbs_VERTEX : TopAbs_ShapeEnum.TopAbs_EDGE, corners ? TopAbs_ShapeEnum.TopAbs_EDGE : TopAbs_ShapeEnum.TopAbs_FACE, ancestors);
                return ancestors;
            case "Handle_Geom_Curve" when call == "MakePCurveOnFace": return KindCurve("circle", made);
            case "TopOpeBRepDS_CurveIterator" or "TopOpeBRepDS_SurfaceIterator" or "TopOpeBRepDS_PointIterator": return OperationReceiver(t.Name, "", made);
            case "Handle_TopOpeBRepDS_Interference":
                return Interference(owner == "TopOpeBRepDS_InterferenceTool" ? "point" : owner is "TopOpeBRepDS_EdgeInterferenceTool" or "TopOpeBRepDS_Edge3dInterferenceTool" ? "vertex" : "", made);
            case "TopOpeBRepTool_C2DF":
                TopoDS_Face face = SquareFace(0, made);
                double first = 0, last = 0;
                Handle_Geom2d_Curve line = Keep(BRep_Tool.CurveOnSurface(EdgeOf(face, made), face, ref first, ref last), made);
                return new TopOpeBRepTool_C2DF(line, first, last, 1e-7, face);
            case "NCollection_TListIterator_int_": return receiver is TopOpeBRepTool_BoxSort sort ? sort.Compare(OperationPart("F", made)!) : null;
            case "NCollection_List_TopoDS_Shape":
                if (call == "Classilist") return ShapeList(made, Part(OperationPart("F", made)!, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made));
                if (call is "NearestE") return ShapeList(made, EdgeOf(OperationPart("F", made)!, made, 1), EdgeOf(OperationPart("F", made)!, made, 3));
                if (call is "NearestF" or "MkShell") return ShapeList(made, Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 2, made), Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 4, made));
                string part = name.TrimEnd('1', '2') switch { "LF" => "F", "LE" => "E", "LSO" => "SO", _ => "" };
                return part.Length == 0 ? null : ShapeList(made, OperationPart(part + (name.EndsWith('2') ? "2" : ""), made)!);
            case "TopoDS_Shape" or "TopoDS_Face" or "TopoDS_Edge" or "TopoDS_Vertex" or "TopoDS_Shell":
                if (owner == "TopOpeBRep_EdgesIntersector" && call == "Perform") return name == "E1" ? CrossingEdges(made).Item1 : CrossingEdges(made).Item2;
                if (owner == "TopOpeBRep_FaceEdgeIntersector" && call == "Perform") return name == "F" ? SquareFace(-10, made) : PiercingEdge(made);
                if (owner == "TopOpeBRepBuild_FaceBuilder" && call == "AddEdgeWire" && name == "W") return Fresh("Wire", made);
                if (owner is "TopOpeBRepBuild_ShapeSet" or "TopOpeBRepBuild_WireEdgeSet" or "TopOpeBRepBuild_BlockBuilder")
                    return name is "V" ? Part(EdgeOf(OperationPart("F", made)!, made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made)
                        : name == "F" ? OperationPart("F", made) : name is "E" or "S" ? EdgeOf(OperationPart("F", made)!, made) : null;
                if (owner is "TopOpeBRepTool_BoxSort" or "Handle_TopOpeBRepTool_HBoxTool") return call is "Box" or "Compare" ? OperationPart("F", made) : null;
                if (owner.EndsWith("Classifier", StringComparison.Ordinal) && name is "B" or "B1" or "B2")
                    return Part(OperationBox(name == "B2", made), owner == "TopOpeBRepBuild_ShellFaceClassifier" ? TopAbs_ShapeEnum.TopAbs_SHELL : TopAbs_ShapeEnum.TopAbs_WIRE, 0, made);
                if (owner == "TopOpeBRepTool_REGUS" && call == "NearestF") return t.Name == "TopoDS_Face" ? new TopoDS_Face() : EdgeOf(Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made), made);
                if (owner == "TopOpeBRepTool_REGUW" && name == "efound") return new TopoDS_Edge();
                if (call == "MkShell") return new TopoDS_Shell();
                if (call.StartsWith("Store", StringComparison.Ordinal)) return Keep(S<TopOpeBRepDS_DataStructure>("TopOpeBRepDS_DataStructure", made).Shape(1), made);
                if (call is "MakePCurveOnFace" && name == "S") return SquareFace(-10, made);
                if (owner == "TopOpeBRepDS_BuildTool" && call.StartsWith("Add", StringComparison.Ordinal) && name != "Ein") return name == "Eou" ? Fresh("Edge", made) : null; // SweepObjects.cs builds the others.
                if (call is "Closed" or "PeriodizeParameter") return name is "S1" or "EE" ? OperationPart("E", made) : OperationPart("F", made);
                return OperationPart(name, made);
            case "Int32": return name is "I" or "IS" or "iv" or "Index" or "IndexPoint" or "K" or "ShapeIndex" or "SI" ? 1 : null;
            case "Double" when owner == "TopOpeBRepTool_TOOL": return 0.5;
        }
        return null;
    }

    // ---- Meshes

    private static Handle_BRepMesh_DataStructureOfDelaun Triangles(List<IDisposable> made) =>
        Shared("triangles", () => (Handle_BRepMesh_DataStructureOfDelaun)PreparedOther("Handle_BRepMesh_DataStructureOfDelaun", "", made)!, made);

    private static BRepMesh_Vertex MeshVertex(double x, double y, int index, List<IDisposable> made) =>
        Keep(new BRepMesh_Vertex(Keep(new gp_XY(x, y), made), index, BRepMesh_DegreeOfFreedom.BRepMesh_Free), made);

    private static object? MeshArgument(string name, Type t, List<IDisposable> made) => t.Name switch
    {
        "BRepMesh_Vertex" => MeshVertex(0, 0, 1, made),
        "BRepMesh_Edge" => MeshLink(1, 2, made),
        "BRepMesh_Triangle" => MeshTriangle(made),
        "Int32Array3" => Int32Array3.From(1, 2, 3),
        "Int32" => name is "thePoint2" or "theLastNode" ? 2 : name is "thePoint3" ? 3 : 1,
        "Double" => 1.0,
        _ => null,
    };
}
