using System.Reflection;
using OCCT;

// Step 13, seventh batch: walks over containers. An iterator made alone stands behind the end, where OCCT checks nothing; here it stands on the first of two values.
internal static partial class SweepCases
{
    private static readonly HashSet<string> WalkTypes = new(StringComparer.Ordinal)
    {
        "NCollection_TListIterator_HLRAlgo_Interference_", "NCollection_TListIterator_TCollection_ExtendedString_", "NCollection_TListIterator_TopoDS_Shape_", "NCollection_TListIterator_int_",
        "NCollection_TListIterator_opencascade_handle_Graphic3d_CLight__", "NCollection_TListIterator_opencascade_handle_TopOpeBRepBuild_Loop__",
        "NCollection_TListIterator_opencascade_handle_TopOpeBRepDS_Interference__", "NCollection_TListIterator_opencascade_handle_V3d_View__",
        "NCollection_DynamicArray_NCollection_List_opencascade_handle_BOPDS_PaveBlock____Dyn_5bac11993ec7c94e",
        "NCollection_DynamicArray_NCollection_List_opencascade_handle_BOPDS_PaveBlock____Dyn_d0abb6c8a5b41a4f", "NCollection_Iterator_NCollection_Array1_opencascade_handle_Graphic3d_TextureMap___",
        "NCollection_UBTree_int_Bnd_Box__TreeNode", "NCollection_DoubleMap_int_TDF_Label_", "BVH_ObjectSet_float_3_",
    };

    private static IDisposable? WalkReceiver(Type type, string name, string call, List<IDisposable> made)
    {
        if (name.StartsWith("NCollection_TListIterator_", StringComparison.Ordinal)) // Its form takes the list's base class, which the list converts to (D190).
        {
            string element = name["NCollection_TListIterator_".Length..].TrimEnd('_').Replace("opencascade_handle_", "opencascade__handle_", StringComparison.Ordinal);
            if (!TypesByName().TryGetValue("NCollection_List_" + element, out Type? kind)) return null;
            MethodInfo? form = type.GetMethods(BindingFlags.Public | BindingFlags.Static).FirstOrDefault(m => m.Name == "Create" && m.GetParameters() is [{ } list] && list.ParameterType.IsAssignableFrom(kind));
            return form == null ? null : (IDisposable?)form.Invoke(null, [Pair(kind, made)]);
        }
        if (name.StartsWith("NCollection_DynamicArray_", StringComparison.Ordinal))
        {
            Type lists = typeof(NCollection_DynamicArray_NCollection_List_opencascade_handle_BOPDS_PaveBlock___);
            return (IDisposable?)lists.GetMethods().FirstOrDefault(m => m.Name.StartsWith("begin", StringComparison.Ordinal) && m.ReturnType == type)?.Invoke(Pair(lists, made), null);
        }
        switch (name)
        {
            case "NCollection_Iterator_NCollection_Array1_opencascade_handle_Graphic3d_TextureMap___":
                return NCollection_Iterator_NCollection_Array1_opencascade_handle_Graphic3d_TextureMap___.Create(Keep(new NCollection_Array1_opencascade__handle_Graphic3d_TextureMap(1, 2), made));
            case "NCollection_UBTree_int_Bnd_Box__TreeNode" when call.EndsWith("Parent", StringComparison.Ordinal): // The root has none.
                var tree = Keep(new NCollection_UBTree_int_Bnd_Box_(), made);
                for (int i = 0; i < 4; i++) tree.Add(i, Keep(new Bnd_Box(P(i, 0, 0, made), P(i + 1, 1, 1, made)), made));
                return Keep(tree.Root(), made).Child(0);
            case "NCollection_DoubleMap_int_TDF_Label_" when call.StartsWith("Find", StringComparison.Ordinal):
                var map = new NCollection_DoubleMap_int_TDF_Label_();
                map.Bind(1, FunctionLabel(made));
                return map;
            case "BVH_ObjectSet_float_3_" when call is not "Clear":
                var set = new BVH_ObjectSet_float_3_();
                var objects = Keep(set.ViewObjectsMutable(), made);
                for (int i = 0; i < 2; i++) Keeping(objects.Append(Keep(((Handle_BVH_Triangulation_float_3_)ObjectReceiver(typeof(Handle_BVH_Triangulation_float_3_), typeof(object).GetMethod("GetType")!, made)!).AsBVH_Object_float_3_(), made)), made);
                return set;
        }
        return null;
    }

    private static IDisposable Pair(Type container, List<IDisposable> made)
    {
        var values = Keep((IDisposable)Activator.CreateInstance(container)!, made);
        MethodInfo append = container.GetMethods().First(m => m.Name == "Append" && m.GetParameters().Length == 1);
        for (int i = 0; i < 2; i++) if (append.Invoke(values, [Argument(append.GetParameters()[0], made)]) is IDisposable element) Keep(element, made);
        return values;
    }

    private static object? WalkArgument(string owner, string call, Type t, List<IDisposable> made) => owner switch
    {
        "NCollection_DoubleMap_int_TDF_Label_" when call.StartsWith("Find", StringComparison.Ordinal) => t == typeof(int) ? 1 : FunctionLabel(made),
        _ => t == typeof(int) ? 0 : t == typeof(long) ? 0L : null,
    };
}
