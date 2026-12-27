// Step 12 of the construct-dispose sweep (since schema 15): members that no target of steps 1 to 11 ran to its end are run again
// with other inputs, at most MaxVariants times. Nothing of it is a valid argument, so a fault here is an OCCT precondition. It is not
// run again alone, so an earlier retry of the same child may have caused it.
//   Arguments: containers hold three elements, arrays of primitives have room for eight vertices, edges and bounds, a TopoDS_Shape
//   is a face, an edge, a vertex or a wire, points and vectors differ from each other, and numbers, enumerations and booleans
//   differ per variant or follow the parameter's name (tolerances, degrees, counts, years).
//   Receivers: the first variant takes the object of the member's first target, the others a different one that a passed
//   construction form (the one with the most arguments first) or a passed target returned. Containers, primitive arrays, BVH
//   trees and IGES entities are filled, and variants 1 and 3 also call the receiver's own Init, Load, Build, Perform and so on.
// A type that got its first object this way gets all its members.
using System.Globalization;
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private const string RetryFile = "retries.txt";
    private const int MaxVariants = 4;

    // 0 outside step 12.
    private static int Variant;

    // Same: Producer is the member's first target, whose receiver is made again; else the receiver is what Producer makes.
    private sealed record Retry(Target? Producer, bool Same, int Variant, bool Alone);

    private static bool OwnsForm(MethodBase member, Type type) =>
        member is ConstructorInfo || member is MethodInfo { IsStatic: true, Name: "Create" } m && m.ReturnType == type;

    private static bool IsInstance(MethodBase member) => member is MethodInfo { IsStatic: false };

    private static string MemberKey(Type type, MethodBase member) => type.FullName + "|" + (member.IsStatic ? "static " : "") + Form(member);

    private static List<string[]> ReadRetries(string directory) =>
        File.Exists(Path.Combine(directory, RetryFile)) ? [.. File.ReadAllLines(Path.Combine(directory, RetryFile)).Select(l => l.Split('\t'))] : [];

    // Appends the targets the parent chose: variant, type, member, "same", "made" or "none", and the producer's key.
    private static void RetryTargets(List<Target> targets, List<string[]> lines)
    {
        if (lines.Count == 0) return;
        var known = new Dictionary<string, Target>(StringComparer.Ordinal);
        var alone = new HashSet<(Type, MethodBase)>();
        foreach (Target target in targets)
        {
            known.TryAdd(target.Key, target);
            if (target.Member != null && Alone(target)) alone.Add((target.Type, target.Member));
        }
        var types = ModuleTypes().Where(t => !t.IsGenericTypeDefinition).ToDictionary(t => t.FullName!, StringComparer.Ordinal);
        var members = new Dictionary<Type, Dictionary<string, MethodBase>>();
        foreach (string[] line in lines)
        {
            Type type = types[line[1]];
            if (!members.TryGetValue(type, out var byKey))
            {
                members[type] = byKey = new(StringComparer.Ordinal);
                foreach (MethodBase m in type.GetConstructors().Concat<MethodBase>(type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly)
                             .Where(m => !m.IsGenericMethodDefinition)).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                    byKey.TryAdd(MemberKey(type, m), m);
            }
            MethodBase member = byKey[type.FullName + "|" + line[2]];
            int variant = int.Parse(line[0], CultureInfo.InvariantCulture);
            Target? producer = line[4].Length == 0 ? null : known[line[4]];
            var retry = new Retry(producer, line[3] == "same", variant, alone.Contains((type, member)));
            var target = new Target("retry", type, member, false, false, null, $"variant {line[0]} {line[3]} {line[4]}".TrimEnd(), true, int.MaxValue, retry);
            targets.Add(target);
            known.TryAdd(target.Key, target);
        }
    }

    // The parent's choice for one variant, from the outcomes so far.
    private static List<string> PickRetries(List<Target> targets, Func<int, string?> state, IReadOnlyDictionary<int, string> returns,
                                            HashSet<string> traced, int variant)
    {
        var passed = new HashSet<(Type, MethodBase)>();
        var ended = new Dictionary<(Type, MethodBase), int>();
        var stopped = new HashSet<(Type, MethodBase)>();
        var first = new Dictionary<(Type, MethodBase), Target>();
        var forms = new Dictionary<Type, List<Target>>();
        var results = new Dictionary<string, List<Target>>(StringComparer.Ordinal);
        for (int i = 0; i < targets.Count; i++)
        {
            Target target = targets[i];
            if (target.Member == null || target.Kind == "own") continue;
            (Type, MethodBase) key = (target.Type, target.Member);
            first.TryAdd(key, target);
            string? outcome = state(i);
            if (outcome is "hung" or "memory_limit") stopped.Add(key);
            else if (outcome == "process_ended") ended[key] = ended.GetValueOrDefault(key) + 1;
            if (outcome != "passed") continue;
            passed.Add(key);
            if (Alone(target)) continue; // Its result may come from a zeroed block, or from memory it changed past its storage.
            if (OwnsForm(target.Member, target.Type))
            {
                if (target.Member.GetParameters().Any(p => p.ParameterType == target.Type) || !Usable(FormKey(target.Type, target.Member))) continue;
                if (!forms.TryGetValue(target.Type, out var list)) forms[target.Type] = list = [];
                list.Add(target);
            }
            else if (returns.TryGetValue(i, out string? text) && text.Split('|')[0] is var name)
            {
                if (!results.TryGetValue(name, out var list)) results[name] = list = [];
                if (list.Count < MaxVariants) list.Add(target);
            }
        }
        // A construction form and a returned object in turn; the form with the most arguments first.
        var candidates = new Dictionary<Type, List<Target>>();
        List<Target> Candidates(Type type, MethodBase? used)
        {
            if (!candidates.TryGetValue(type, out var list))
            {
                candidates[type] = list = [];
                List<Target> made = forms.TryGetValue(type, out var f) ? [.. f.OrderByDescending(x => x.Member!.GetParameters().Length)] : [];
                List<Target> got = results.TryGetValue(type.FullName!, out var r) ? r : [];
                for (int i = 0; i < Math.Max(made.Count, got.Count); i++)
                {
                    if (i < made.Count) list.Add(made[i]);
                    if (i < got.Count) list.Add(got[i]);
                }
            }
            return used == null ? list : [.. list.Where(x => x.Member != used)];
        }
        var lines = new List<string>();
        void Add(Type type, MethodBase member, string mode, Target? producer) =>
            lines.Add(string.Join('\t', variant.ToString(CultureInfo.InvariantCulture), type.FullName, (member.IsStatic ? "static " : "") + Form(member), mode, producer?.Key ?? ""));
        void Pick(Type type, MethodBase member, Target? original)
        {
            if (member.GetCustomAttribute<OCCT.Diagnostics.BindingMemberAttribute>()?.Id is { } id && traced.Contains(id)) return;
            if (passed.Contains((type, member)) || stopped.Contains((type, member)) || ended.GetValueOrDefault((type, member)) >= 3
                || member.GetParameters().Any(p => IsRaw(p.ParameterType))) return;
            if (!IsInstance(member)) { Add(type, member, "none", null); return; }
            List<Target> others = Candidates(type, original?.Receiver);
            if (original != null && (variant == 1 || others.Count == 0)) Add(type, member, "same", original);
            else if (others.Count > 0) Add(type, member, "made", others[(original == null ? variant - 1 : variant - 2) % others.Count]);
        }
        foreach (((Type type, MethodBase member), Target target) in first)
            Pick(type, member, target.Retry is { Same: false } ? null : target);
        // Types without an object until a retry made one.
        foreach (Type type in OpenTypes.Where(t => forms.ContainsKey(t) || results.ContainsKey(t.FullName!)).OrderBy(t => t.FullName, StringComparer.Ordinal))
            foreach (MethodInfo method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                         .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName && !NotCalled.Contains(m.Name) && !first.ContainsKey((type, m))
                                     && m.GetParameters().All(p => Synthesizable(p.ParameterType))).OrderBy(m => m.ToString(), StringComparer.Ordinal))
                Pick(type, method, null);
        return lines;
    }

    // Runs a retry; its receiver is in made at owner.
    private static object? Again(Target target, List<IDisposable> made, ref int owner)
    {
        Retry retry = target.Retry!;
        MethodBase member = target.Member!;
        int variant = Variant;
        if (Variant == 0) sequence = reals = 0;
        Variant = retry.Variant;
        try
        {
            IDisposable? receiver = null;
            if (IsInstance(member))
            {
                try
                {
                    receiver = retry.Same ? ReceiverOf(retry.Producer!, made)! : (IDisposable)Again(retry.Producer!, made);
                    if (IsNullHandle(receiver)) throw new InvalidOperationException("The target that returned this object now returned a null handle.");
                }
                catch (Exception failure)
                {
                    throw new ReceiverException(failure is TargetInvocationException { InnerException: { } cause } ? cause : failure);
                }
                made.Add(receiver);
                owner = made.Count - 1;
                Fill(receiver, made);
                if (retry.Variant % 2 == 1) Prepare(receiver, member, made);
            }
            object?[] arguments = [.. member.GetParameters().Select(p => Argument(p, made))];
            return member is ConstructorInfo constructor ? constructor.Invoke(arguments) : member.Invoke(receiver, arguments);
        }
        finally
        {
            Variant = variant;
        }
    }

    // A producer's object, with this variant's arguments or else with the ones it passed with.
    private static object Again(Target producer, List<IDisposable> made)
    {
        int level = Level, variant = Variant;
        Level = producer.Round;
        try
        {
            if (producer.Retry != null)
            {
                int ignored = -1;
                return Again(producer, made, ref ignored)!;
            }
            try { return Produce(producer, made); }
            catch (Exception) when (Variant != 0)
            {
                Variant = 0;
                return Produce(producer, made);
            }
        }
        finally
        {
            Level = level;
            Variant = variant;
        }
    }

    private static int filling;

    private static readonly string[] Fillers = ["AddLeafNode", "Append", "Bind", "Add"];
    private static readonly Dictionary<Type, MethodInfo?> FillMethods = [];

    private static MethodInfo? FillMethod(Type type)
    {
        if (FillMethods.TryGetValue(type, out MethodInfo? known)) return known;
        return FillMethods[type] = !type.Name.Contains("NCollection_", StringComparison.Ordinal) && !type.Name.Contains("BVH_", StringComparison.Ordinal) ? null
            : type.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                .Where(m => Array.IndexOf(Fillers, m.Name) >= 0 && !m.IsGenericMethodDefinition && m.GetParameters() is { Length: > 0 } p
                            && p.All(x => x.ParameterType != type && !IsRaw(x.ParameterType) && Synthesizable(x.ParameterType)))
                .OrderBy(m => Array.IndexOf(Fillers, m.Name))
                .ThenBy(m => m.GetParameters()[0].ParameterType.Name.Contains("NCollection_", StringComparison.Ordinal)) // Append(other sequence).
                .ThenBy(m => m.GetParameters().Length).ThenBy(m => m.ToString(), StringComparer.Ordinal).FirstOrDefault();
    }

    private static void Try(Action action)
    {
        try { action(); } catch (Exception) { } // The member then runs on what there is.
    }

    // Gives a container or an entity some content. Only in step 12.
    private static void Fill(object value, List<IDisposable> made)
    {
        if (filling >= 2 || value is not IDisposable || IsNullHandle(value)) return;
        filling++;
        try
        {
            Type type = value.GetType();
            if (type.Name.StartsWith("Handle_Graphic3d_ArrayOf", StringComparison.Ordinal))
            {
                MethodInfo? vertex = type.GetMethod("AddVertex", [typeof(double), typeof(double), typeof(double)]), edge = type.GetMethod("AddEdge", [typeof(int)]),
                            bound = type.GetMethod("AddBound", [typeof(int)]);
                for (int i = 1; i <= 4; i++) { double x = i; Try(() => vertex?.Invoke(value, [x, x * x, 1.0])); }
                for (int i = 1; i <= 3; i++) { int index = i; Try(() => edge?.Invoke(value, [index])); }
                Try(() => bound?.Invoke(value, [3]));
            }
            else if (type.GetMethod("AsIGESData_IGESEntity", Type.EmptyTypes) is { } upcast && type.Name != "Handle_IGESBasic_SingleParent")
            {
                Handle_IGESBasic_SingleParent parent = Handle_IGESBasic_SingleParent.Create();
                made.Add(parent);
                Handle_IGESData_IGESEntity property = parent.AsIGESData_IGESEntity(), entity = (Handle_IGESData_IGESEntity)upcast.Invoke(value, null)!;
                made.Add(property);
                made.Add(entity);
                Try(() => entity.AddProperty(property));
                Try(() => property.Associate(entity)); // Enters the property in the entity's list.
            }
            else if (FillMethod(type) is { } add)
                for (int i = 0; i < 3; i++)
                    Try(() =>
                    {
                        object?[] arguments = [.. add.GetParameters().Select(p => Argument(p, made))];
                        if (add.Invoke(value, arguments) is IDisposable element) made.Add(element);
                    });
        }
        finally
        {
            filling--;
        }
    }

    // Writes one value of each kind after the header and returns to the first.
    private static void Record(BinObjMgt_Persistent record)
    {
        record.PutInteger(1);
        for (int i = 0; i < 64; i++) record.PutReal(1);
        record.SetPosition(12);
    }

    private static readonly string[] Preparations = ["Init", "Initialize", "Load", "Open", "SetCurve", "SetSurface", "SetEdges", "MakeSDR", "Build", "Perform", "Compute"];
    private static readonly Dictionary<Type, MethodInfo[]> PrepareMethods = [];

    private static void Prepare(object receiver, MethodBase member, List<IDisposable> made)
    {
        Type type = receiver.GetType();
        if (!PrepareMethods.TryGetValue(type, out MethodInfo[]? calls))
            PrepareMethods[type] = calls = [.. Preparations.Select(name => type.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                .Where(m => m.Name == name && !m.IsGenericMethodDefinition && m.GetParameters().All(p => !IsRaw(p.ParameterType) && Synthesizable(p.ParameterType)))
                .OrderByDescending(m => m.GetParameters().Length).ThenBy(m => m.ToString(), StringComparer.Ordinal).FirstOrDefault()).OfType<MethodInfo>()];
        if (receiver is BinObjMgt_Persistent record) Try(() => Record(record));
        foreach (MethodInfo call in calls.Where(c => c != member))
            Try(() =>
            {
                object?[] arguments = [.. call.GetParameters().Select(p => Argument(p, made))];
                if (call.Invoke(receiver, arguments) is IDisposable result && !ReferenceEquals(result, receiver)) made.Add(result);
            });
    }

    // The argument of a variant, or null for the one of steps 1 to 11.
    private static object? Varied(ParameterInfo parameter, List<IDisposable> made)
    {
        Type type = parameter.ParameterType;
        string name = parameter.Name ?? "";
        bool Named(params string[] parts) => parts.Any(part => name.Contains(part, StringComparison.OrdinalIgnoreCase));
        if (type == typeof(int) && name.Contains("Max", StringComparison.Ordinal)
            && (name.EndsWith("Vertexs", StringComparison.Ordinal) || name.EndsWith("Edges", StringComparison.Ordinal) || name.EndsWith("Bounds", StringComparison.Ordinal))) return 8;
        if (type == typeof(double) && Named("tol", "eps", "prec", "defl")) return 1e-4;
        if (type == typeof(double) && Named("first", "min", "start")) return 0.0;
        if (type == typeof(int) && Variant > 1)
        {
            if (Named("year", "yyyy")) return 2000;
            if (Named("deg")) return 3;
            if (Named("nb", "number", "count", "size", "length")) return 4;
        }
        if (type == typeof(Handle_Standard_Type) && parameter.Member.Name.StartsWith("Typed", StringComparison.Ordinal))
            return Keep(Handle_IGESData_IGESEntity.get_type_descriptor(), made);
        if (type == typeof(Handle_TDF_Attribute) && parameter.Member.Name == "AddAttribute")
            return Keep(Keep(Handle_TDataStd_Real.Create(), made).AsTDF_Attribute(), made); // Not on a label yet.
        return null;
    }

    // Within one target every point, vector and, in variants 1 and 3, real number differs from those before it.
    private static int sequence, reals;

    private static object? Varied(Type type, List<IDisposable> made)
    {
        if (type == typeof(gp_Pnt) || type == typeof(gp_Vec) || type == typeof(gp_XYZ) || type == typeof(gp_Pnt2d) || type == typeof(gp_Vec2d) || type == typeof(gp_XY))
        {
            double x = ++sequence, y = x * x / 4, z = x % 2;
            return Keep<IDisposable>(type.Name switch
            {
                nameof(gp_Pnt) => new gp_Pnt(x, y, z),
                nameof(gp_Vec) => new gp_Vec(x, y, z),
                nameof(gp_XYZ) => new gp_XYZ(x, y, z),
                nameof(gp_Pnt2d) => new gp_Pnt2d(x, y),
                nameof(gp_Vec2d) => new gp_Vec2d(x, y),
                _ => new gp_XY(x, y),
            }, made);
        }
        if (type == typeof(gp_Dir))
        {
            int axis = sequence++ % 3;
            return Keep(new gp_Dir(axis == 0 ? 1 : 0, axis == 1 ? 1 : 0, axis == 2 ? 1 : 0), made);
        }
        if (type == typeof(Storage_OpenMode)) return Variant == 3 ? Storage_OpenMode.Storage_VSRead : Storage_OpenMode.Storage_VSWrite;
        if (type == typeof(bool)) return Variant % 2 == 1;
        if (type.IsEnum) return Enum.GetValues(type) is { } values ? values.GetValue(Math.Min(Variant, values.Length - 1)) : null;
        if (type == typeof(double) || type == typeof(float))
            return Convert.ChangeType(Variant switch { 1 => 0.5 * ++reals, 2 => 0.5, 3 => ++reals, _ => 0.1 }, type, CultureInfo.InvariantCulture);
        if (type.IsPrimitive && type != typeof(char)) return Convert.ChangeType(Variant switch { 2 => 2, 4 => 3, _ => 1 }, type, CultureInfo.InvariantCulture);
        if (type == typeof(TopoDS_Shape)) return Keep((IDisposable)Fixture(Variant switch { 1 => "TopoDS_Face", 2 => "TopoDS_Edge", 3 => "TopoDS_Vertex", _ => "TopoDS_Wire" }, made), made);
        if (type == typeof(Handle_Graphic3d_TransformPers)) return Keep(Handle_Graphic3d_TransformPers.Create(Graphic3d_TransModeFlags.Graphic3d_TMF_ZoomPers), made);
        return null;
    }

    // The best outcome of every binding that no child traced, for an exact account of what has not run to its end.
    private static Dictionary<string, int> WriteBindingStates(string path, List<Target> targets, Func<int, string?> state, IEnumerable<string> traced)
    {
        string[] order = ["passed", "exception", "receiver_exception", "process_ended", "memory_limit", "hung"];
        var seen = new HashSet<string>(traced, StringComparer.Ordinal);
        var best = new SortedDictionary<string, (int Rank, string Key)>(StringComparer.Ordinal);
        for (int i = 0; i < targets.Count; i++)
        {
            if (targets[i].Member?.GetCustomAttribute<OCCT.Diagnostics.BindingMemberAttribute>()?.Id is not { } id || seen.Contains(id)) continue;
            int rank = Array.IndexOf(order, state(i) ?? "");
            if (rank < 0) rank = order.Length;
            if (!best.TryGetValue(id, out var old) || rank < old.Rank) best[id] = (rank, targets[i].Key);
        }
        string Name(int rank) => rank < order.Length ? order[rank] : "missing";
        File.WriteAllLines(path, best.Select(b => b.Key + "\t" + Name(b.Value.Rank) + "\t" + b.Value.Key));
        return best.GroupBy(b => Name(b.Value.Rank)).ToDictionary(g => g.Key, g => g.Count());
    }
}
