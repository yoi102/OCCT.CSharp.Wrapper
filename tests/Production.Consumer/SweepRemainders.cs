// Step 13 of the sweep, seventh batch: members that the earlier batches left, each with the object or argument it needs (a GL context and
// workspace, a filled set, an exchange model, the drivers of a saved document). Remainder comes first for a receiver and for an argument;
// null leaves the choice to the batches before. As in the rest of step 13, nothing of this counts as valid arguments: a fault is an OCCT
// precondition. The members of C++ named like those of System.Object, and those that take a Handle of a class no object exists for (they
// get a null one), belong to this batch too (PickRemainders).
using System.Reflection;
using OCCT;

internal static partial class SweepCases
{
    private static readonly HashSet<string> RemainderTypes = new(StringComparer.Ordinal)
    {
        // OpenGL
        "Handle_OpenGl_Workspace", "Handle_OpenGl_Window", "Handle_OpenGl_Texture", "Handle_OpenGl_PointSprite", "Handle_OpenGl_TextureBuffer", "Handle_OpenGl_UniformBuffer",
        "Handle_OpenGl_VertexBuffer", "Handle_OpenGl_FrameBuffer", "Handle_OpenGl_Font", "Handle_OpenGl_Sampler", "Handle_OpenGl_ShaderProgram", "Handle_OpenGl_ShaderManager",
        "Handle_OpenGl_SetOfShaderPrograms", "Handle_OpenGl_Structure", "Handle_OpenGl_StructureShadow", "Handle_OpenGl_TriangleSet", "Handle_OpenGl_DepthPeeling",
        "OpenGl_BackgroundArray", "OpenGl_CappingAlgo", "OpenGl_Clipping", "OpenGl_ClippingIterator", "OpenGl_Element", "OpenGl_Flipper", "OpenGl_FrameStatsPrs",
        "OpenGl_GraduatedTrihedron", "OpenGl_LayerList", "OpenGl_RaytraceGeometry", "OpenGl_StencilTest", "OpenGl_Text", "OpenGl_TileSampler",
        // Filled sets
        "BVH_ObjectSet_float_3_", "Handle_BVH_PrimitiveSet_double_2_", "Handle_BVH_PrimitiveSet_double_3_", "Handle_BVH_PrimitiveSet_float_3_", "Handle_Graphic3d_BvhCStructureSet",
        "Graphic3d_BvhCStructureSetTrsfPers", "Handle_SelectMgr_SensitiveEntitySet", "Handle_Select3D_SensitiveTriangulation", "Handle_Select3D_SensitiveWire",
        "Handle_Select3D_InteriorSensitivePointSet",
    };

    static SweepCases()
    {
        RemainderTypes.UnionWith(ExchangeTypes);
        RemainderTypes.UnionWith(EntityTypes7);
        RemainderTypes.UnionWith(HiddenTypes);
        RemainderTypes.UnionWith(CrossingTypes);
        RemainderTypes.UnionWith(SceneTypes7);
        RemainderTypes.UnionWith(MeshTypes7);
        RemainderTypes.UnionWith(ShapingTypes);
        RemainderTypes.UnionWith(FillingTypes);
        RemainderTypes.UnionWith(ApplicationTypes);
        RemainderTypes.UnionWith(NumericTypes);
        RemainderTypes.UnionWith(DocumentTypes);
        RemainderTypes.UnionWith(WalkTypes);
        RemainderTypes.UnionWith(DrawingTypes);
        RemainderTypes.UnionWith(RestTypes);
        RemainderTypes.UnionWith(TailTypes);
    }

    private static bool IsRemainder(Type type) => type.Namespace == "OCCT" && RemainderTypes.Contains(type.Name);

    private static bool IsTargeted(Type type) => IsRemainder(type) || type.Namespace == "OCCT" && EndTypes.Contains(type.Name);

    // A member of C++ that System.Object has too: NotCalled leaves it out of the other steps.
    private static bool NamedLikeObject(MethodInfo method) =>
        (method.Name is "GetType" or "GetHashCode" or "ToString" or "Delete" || method.Name == "Share" && method.GetParameters().Length > 0) && !method.DeclaringType!.Name.EndsWith("ReferenceOperations", StringComparison.Ordinal)
        && method.GetCustomAttribute<OCCT.Diagnostics.BindingMemberAttribute>() != null;

    // A Handle of a class that has no object here: the member gets a null one, as C++ code may pass.
    private static bool IsEmptyHandle(Type type) =>
        !type.IsByRef && type.Namespace == "OCCT" && Named(type, "Handle_") && !Synthesizable(type) && type.GetConstructor(Type.EmptyTypes) != null;

    private static void PickRemainders(List<Type> types, Action<Type, MethodBase, Func<ParameterInfo, bool>> add, Func<ParameterInfo, bool> possible)
    {
        bool Taken(ParameterInfo p) => possible(p) || IsEmptyHandle(p.ParameterType) || IsCallerMemory(p) || IsEndMemory(p);
        foreach (Type type in types.Where(t => typeof(IDisposable).IsAssignableFrom(t) || IsTargeted(t)))
        {
            IEnumerable<MethodInfo> declared = type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly)
                .Where(m => !m.IsGenericMethodDefinition && !m.IsSpecialName).OrderBy(m => m.ToString(), StringComparer.Ordinal);
            foreach (MethodInfo method in declared)
                if (NamedLikeObject(method) || !NotCalled.Contains(method.Name) && (method.Name != "Create" || !method.IsStatic) && (IsTargeted(type) || method.GetParameters().Any(p => IsEmptyHandle(p.ParameterType))))
                    add(type, method, Taken);
            if (!type.IsAbstract && typeof(IDisposable).IsAssignableFrom(type))
                foreach (MethodBase form in Forms(type))
                    if (IsTargeted(type) || form.GetParameters().Any(p => IsEmptyHandle(p.ParameterType))) add(type, form, Taken);
        }
    }

    private static object? EmptyHandle(Type type) => IsEmptyHandle(type) ? Activator.CreateInstance(type) : null;

    private static IDisposable? RemainderReceiver(Type type, MethodBase member, List<IDisposable> made)
    {
        string name = type.Name, call = member.Name;
        if (EndTypes.Contains(name) && EndReceiver(name, call, made) is { } end) return end;
        if (!IsRemainder(type)) return null;
        if (TailTypes.Contains(name) && TailReceiver(name, call, made) is { } tail) return tail;
        if (RestTypes.Contains(name) && RestReceiver(name, call, made) is { } rest) return rest;
        if (name.Contains("OpenGl_", StringComparison.Ordinal)) return RenderReceiver(name, call, made);
        if (Array.IndexOf(HiddenTypes, name) >= 0) return HiddenReceiver(name, call, made);
        if (Array.IndexOf(CrossingTypes, name) >= 0) return CrossingReceiver(type, call, made);
        if (Array.IndexOf(SceneTypes7, name) >= 0) return SceneReceiver(name, call, made);
        if (Array.IndexOf(MeshTypes7, name) >= 0) return MeshReceiver(name, call, made);
        if (ShapingTypes.Contains(name)) return ShapingReceiver(name, call, made);
        if (FillingTypes.Contains(name)) return FillingReceiver(name, call, made);
        if (ApplicationTypes.Contains(name)) return ApplicationReceiver(name, call, made);
        if (NumericTypes.Contains(name)) return NumericReceiver(type, name, call, made);
        if (DocumentTypes.Contains(name)) return DocumentReceiver(type, name, call, made);
        if (WalkTypes.Contains(name)) return WalkReceiver(type, name, call, made);
        if (DrawingTypes.Contains(name)) return DrawingReceiver(type, name, call, made);
        return SetReceiver(name, made) ?? (Array.IndexOf(EntityTypes7, name) >= 0 ? EntityReceiver(type, call, made) : ExchangeReceiver(type, call, made));
    }

    private static object? RemainderArgument(Type type, MethodBase member, ParameterInfo parameter, object? receiver, List<IDisposable> made)
    {
        if (parameter.ParameterType.IsByRef) return null;
        string name = parameter.Name ?? "", call = member.Name, owner = type.Name;
        if (EndTypes.Contains(owner) && EndArgument(owner, member, name, parameter.ParameterType, made) is { } end) return end;
        if (!IsRemainder(type)) return null;
        if (TailTypes.Contains(owner) && TailArgument(owner, call, name, parameter.ParameterType, made) is { } tail) return tail;
        if (RestTypes.Contains(owner) && RestArgument(owner, call, name, parameter.ParameterType, made) is { } rest) return rest;
        if (owner.Contains("OpenGl_", StringComparison.Ordinal)) return RenderArgument(owner, call, name, parameter.ParameterType, made);
        if (Array.IndexOf(HiddenTypes, owner) >= 0) return HiddenArgument(owner, member, parameter, made);
        if (Array.IndexOf(CrossingTypes, owner) >= 0) return CrossingArgument(type, member, parameter, made);
        if (Array.IndexOf(SceneTypes7, owner) >= 0) return SceneArgument(owner, member, parameter, receiver, made);
        if (Array.IndexOf(MeshTypes7, owner) >= 0) return MeshArgument(owner, member, parameter, receiver, made);
        if (ShapingTypes.Contains(owner)) return ShapingArgument(owner, member, parameter, receiver, made);
        if (FillingTypes.Contains(owner)) return FillingArgument(owner, member, parameter, receiver, made);
        if (ApplicationTypes.Contains(owner)) return ApplicationArgument(owner, member, parameter, receiver, made);
        if (NumericTypes.Contains(owner)) return NumericArgument(owner, member, parameter, receiver, made);
        if (DocumentTypes.Contains(owner)) return DocumentArgument(type, member, parameter, receiver, made);
        if (WalkTypes.Contains(owner)) return WalkArgument(owner, call, parameter.ParameterType, made);
        if (DrawingTypes.Contains(owner)) return DrawingArgument(owner, call, name, parameter.ParameterType, made);
        if (Array.IndexOf(ExchangeTypes, owner) >= 0) return ExchangeArgument(owner, call, name, parameter.ParameterType, made);
        if (Array.IndexOf(EntityTypes7, owner) >= 0) return EntityArgument(owner, call, name, parameter.ParameterType, made);
        return parameter.ParameterType == typeof(int) ? 0 : null;
    }

    // ---- OpenGL, in the context of the scene's view

    private static Handle_OpenGl_Context Gl(List<IDisposable> made) => S<Handle_OpenGl_Context>("Handle_OpenGl_Context", made);

    private static Handle_OpenGl_Workspace Workspace(List<IDisposable> made) => Shared("workspace", () =>
    {
        Handle_OpenGl_View view = S<Handle_OpenGl_View>("Handle_OpenGl_View", made);
        return Handle_OpenGl_Workspace.Create(view, Keep(view.GlWindow(), made));
    }, made);

    private static Handle_Graphic3d_StructureManager Structures(List<IDisposable> made) =>
        Shared("structures", () => S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made).StructureManager(), made);

    private static Handle_OpenGl_Structure Rendered(List<IDisposable> made) => Shared("rendered", () => Handle_OpenGl_Structure.Create(Structures(made)), made);

    private static Handle_Image_PixMap Pixels(List<IDisposable> made) => Shared("pixels", () =>
    {
        var pixels = Handle_Image_PixMap.Create();
        pixels.InitZero(Image_Format.Image_Format_RGBA, 4, 4);
        return pixels;
    }, made);

    private static Handle_OpenGl_Texture Textured(bool filled, List<IDisposable> made)
    {
        var texture = Keep(Handle_OpenGl_Texture.Create(), made);
        if (filled) texture.Init(Gl(made), Pixels(made), Graphic3d_TypeOfTexture.Graphic3d_TypeOfTexture_2D);
        return texture;
    }

    private static Handle_OpenGl_TriangleSet Triangle(List<IDisposable> made) => Shared("triangle", () =>
    {
        var set = Handle_OpenGl_TriangleSet.Create(1, Keep(Keep(Handle_BVH_Triangulation_float_3_.Create(), made).Builder(), made));
        var corners = Keep(new NCollection_LinearVector_NCollection_Vec3_float__(), made);
        var triangles = Keep(new NCollection_LinearVector_NCollection_Vec4_int__(), made);
        foreach ((float x, float y) in new[] { (0f, 0f), (1f, 0f), (0f, 1f), (1f, 1f) }) corners.Append(Keep(new NCollection_Vec3_float_(x, y, 0), made));
        triangles.Append(Keep(new NCollection_Vec4_int_(0, 1, 2, 0), made));
        triangles.Append(Keep(new NCollection_Vec4_int_(1, 3, 2, 0), made));
        set.SetField_Vertices(corners);
        set.SetField_Elements(triangles);
        set.MarkDirty();
        return set;
    }, made);

    private static Handle_Graphic3d_SequenceOfHClipPlane Planes(List<IDisposable> made) => Shared("planes", () =>
    {
        var planes = Handle_Graphic3d_SequenceOfHClipPlane.Create();
        var plane = Keep(Handle_Graphic3d_ClipPlane.Create(Keep(new gp_Pln(0, 0, 1, -5), made)), made);
        plane.SetCapping(true);
        planes.Append(plane);
        return planes;
    }, made);

    private static OpenGl_Clipping Clipped(List<IDisposable> made) => Shared("clipped", () =>
    {
        var clipping = new OpenGl_Clipping();
        clipping.Init();
        clipping.Reset(Planes(made));
        return clipping;
    }, made);

    private static IDisposable? RenderReceiver(string name, string call, List<IDisposable> made)
    {
        Handle_OpenGl_Context context = Gl(made);
        bool creates = call is "Create" || call.StartsWith("Init", StringComparison.Ordinal);
        switch (name)
        {
            case "Handle_OpenGl_Workspace": return Workspace(made);
            case "Handle_OpenGl_Window": return Keep(S<Handle_OpenGl_View>("Handle_OpenGl_View", made).GlWindow(), made);
            case "Handle_OpenGl_Texture": return Textured(!creates, made);
            case "Handle_OpenGl_PointSprite":
                var sprite = Keep(Handle_OpenGl_PointSprite.Create(Text("sprite", made)), made);
                if (!creates) sprite.Init(context, Pixels(made), Graphic3d_TypeOfTexture.Graphic3d_TypeOfTexture_2D);
                return sprite;
            case "Handle_OpenGl_TextureBuffer":
                var texels = Keep(Handle_OpenGl_TextureBuffer.Create(), made);
                if (!creates) texels.Create(context);
                return texels;
            case "Handle_OpenGl_UniformBuffer":
                var uniforms = Keep(Handle_OpenGl_UniformBuffer.Create(), made);
                if (!creates) uniforms.Create(context);
                return uniforms;
            case "Handle_OpenGl_VertexBuffer":
                var vertices = Keep(Handle_OpenGl_VertexBuffer.Create(), made);
                if (!creates) vertices.Create(context);
                return vertices;
            case "Handle_OpenGl_FrameBuffer":
                var frame = Keep(Handle_OpenGl_FrameBuffer.Create(), made);
                if (!creates) frame.Init(context, 16, 16, 0x8058, 0x88F0); // GL_RGBA8, GL_DEPTH24_STENCIL8
                return frame;
            case "Handle_OpenGl_Font":
                var font = OpenGl_Text.FindFont(context, Keep(new OpenGl_Aspects(), made), 16, 72, Font_Hinting.Font_Hinting_Off, Text("font", made));
                if (call == "Texture") Keep(font, made).RenderGlyph(context, 'a', Keep(new OpenGl_Font_Tile(), made));
                return font;
            case "Handle_OpenGl_Sampler":
                var sampler = Keep(Handle_OpenGl_Sampler.Create(Keep(Handle_Graphic3d_TextureParams.Create(), made)), made);
                if (!creates) sampler.Create(context);
                return sampler;
            case "Handle_OpenGl_ShaderProgram":
                var program = Keep(Handle_OpenGl_ShaderProgram.Create(), made);
                if (!creates) program.Create(context);
                return program;
            case "Handle_OpenGl_ShaderManager": return Keep(context.ShaderManager(), made);
            case "Handle_OpenGl_SetOfShaderPrograms": return Handle_OpenGl_SetOfShaderPrograms.Create();
            case "Handle_OpenGl_Structure": return Rendered(made);
            case "Handle_OpenGl_StructureShadow": return Handle_OpenGl_StructureShadow.Create(Structures(made), Rendered(made));
            case "Handle_OpenGl_TriangleSet": return Triangle(made);
            case "Handle_OpenGl_DepthPeeling": return Keep(S<Handle_OpenGl_View>("Handle_OpenGl_View", made).DepthPeelingFbos(), made);
            case "OpenGl_BackgroundArray":
                var background = Keep(new OpenGl_BackgroundArray(Graphic3d_TypeOfBackground.Graphic3d_TOB_GRADIENT), made);
                background.SetGradientParameters(Keep(new Quantity_Color(1, 0, 0, Quantity_TypeOfColor.Quantity_TOC_RGB), made), Keep(new Quantity_Color(0, 0, 1, Quantity_TypeOfColor.Quantity_TOC_RGB), made),
                                                 Aspect_GradientFillMethod.Aspect_GradientFillMethod_Horizontal);
                return background;
            case "OpenGl_Clipping": return Clipped(made);
            case "OpenGl_ClippingIterator": return OpenGl_ClippingIterator.Create(Clipped(made));
            case "OpenGl_Element" or "OpenGl_Flipper": return new OpenGl_Flipper(Keep(new gp_Ax2(), made));
            case "OpenGl_FrameStatsPrs":
                var stats = Keep(new OpenGl_FrameStatsPrs(), made);
                if (call == "Render") stats.Update(Workspace(made));
                return stats;
            case "OpenGl_GraduatedTrihedron":
                var trihedron = Keep(new OpenGl_GraduatedTrihedron(), made);
                trihedron.SetValues(Keep(new Graphic3d_GraduatedTrihedron(), made));
                trihedron.SetMinMax(Keep(new NCollection_Vec3_float_(0, 0, 0), made), Keep(new NCollection_Vec3_float_(10, 10, 10), made));
                return trihedron;
            case "OpenGl_LayerList": return Keep(S<Handle_OpenGl_View>("Handle_OpenGl_View", made).LayerList(), made);
            case "OpenGl_RaytraceGeometry":
                var geometry = Keep(new OpenGl_RaytraceGeometry(), made);
                Keep(geometry.ObjectsMutable(), made).Append(Keep(Triangle(made).AsBVH_Object_float_3_(), made));
                geometry.MarkDirty();
                if (call != "QuadBVH") geometry.ProcessAcceleration();
                return geometry;
            case "OpenGl_Text":
                var label = Keep(Handle_Graphic3d_Text.Create(16), made);
                label.SetText("occt");
                return new OpenGl_Text(label);
            case "OpenGl_StencilTest": return new OpenGl_StencilTest();
            case "OpenGl_TileSampler":
                var tiles = new OpenGl_TileSampler();
                tiles.SetSize(Keep(new Graphic3d_RenderingParams(), made), Keep(new NCollection_Vec2_int_(64, 48), made));
                return tiles;
        }
        return null;
    }

    private static object? RenderArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        switch (t.Name)
        {
            case "Handle_OpenGl_Context": return Gl(made);
            case "Handle_OpenGl_Workspace": return Workspace(made);
            case "Handle_OpenGl_Structure": return Rendered(made);
            case "Handle_OpenGl_Texture": return Textured(true, made);
            case "Handle_OpenGl_FrameBuffer": return owner == "OpenGl_LayerList" ? Activator.CreateInstance(t) : Shared("frame", () => (Handle_OpenGl_FrameBuffer)RenderReceiver(t.Name, "", made)!, made);
            case "Handle_OpenGl_ShaderProgram": return Handle_OpenGl_ShaderProgram.Create(Keep(Handle_Graphic3d_ShaderProgram.Create(), made));
            case "Handle_Image_PixMap": return Pixels(made);
            case "Handle_Graphic3d_SequenceOfHClipPlane": return Planes(made);
            case "OpenGl_Clipping": return Clipped(made);
            case "OpenGl_ClippingIterator": return OpenGl_ClippingIterator.Create(Clipped(made));
            case "OpenGl_Font_Tile": return new OpenGl_Font_Tile();
            case "Graphic3d_TypeOfTexture": return Graphic3d_TypeOfTexture.Graphic3d_TypeOfTexture_2D;
            case "Graphic3d_TypeOfShadingModel": return Graphic3d_TypeOfShadingModel.Graphic3d_TypeOfShadingModel_Phong;
            case "Graphic3d_TextureUnit": return Graphic3d_TextureUnit.Graphic3d_TextureUnit_0;
            case "Image_Format": return Image_Format.Image_Format_RGBA;
            case "Graphic3d_Camera_Projection": return Graphic3d_Camera_Projection.Projection_Orthographic;
        }
        if (t == typeof(string)) return "occVertex";
        if (t == typeof(bool)) return call switch { "InitCubeMap" => false, "Render" => false, "SetEnabled" => false, _ => null };
        if (t == typeof(ulong)) return name switch { "theSize" => call == "BindBufferRange" ? 16UL : 4UL, _ => null };
        if (t == typeof(long)) return 0L;
        if (t == typeof(uint)) return name switch { "thePixelFormat" => 0x1908u, "theDataType" => 0x1401u, "theTarget" => 0x0DE1u, "theParam" => 0x2801u, "theUChar" => 97u, _ => null }; // RGBA, bytes; GL_TEXTURE_MIN_FILTER
        if (t == typeof(int))
            return name switch
            {
                "theTextFormat" => 0x8058, "theSizeX" or "theSizeY" => 4, "theNbSamples" => 0, "theValue" => 0x2601, "theWidth" or "theHeight" => 16,
                "theNodeIdx" or "theIndex" or "theIndex1" or "theAxis" or "theProgramBits" or "theLayerId" => 0, "theIndex2" => 1, _ => 0,
            };
        return null;
    }

    // ---- Sets with an element at 0 and 1

    private static Handle_SelectMgr_EntityOwner Owner(List<IDisposable> made) => Shared("owner", () => Handle_SelectMgr_EntityOwner.Create(), made);

    private static Handle_Graphic3d_CStructure Placed(bool persistent, int number, List<IDisposable> made)
    {
        var structure = Keep(Handle_OpenGl_Structure.Create(Structures(made)), made);
        var placed = Keep(structure.AsGraphic3d_CStructure(), made);
        var box = Keep(new BVH_Box_double_3_(Keep(new NCollection_Vec3_double_(number, 0, 0), made), Keep(new NCollection_Vec3_double_(number + 1, 1, 1), made)), made);
        placed.ChangeBoundingBox().Combine(box);
        return placed;
    }

    private static Handle_Select3D_SensitiveEntity Sensitive(int number, List<IDisposable> made)
    {
        var box = Keep(new Bnd_Box(), made);
        box.Update(number, 0, 0, number + 1, 1, 1);
        return Keep(Keep(Handle_Select3D_SensitiveBox.Create(Owner(made), box), made).AsSelect3D_SensitiveEntity(), made);
    }

    private static IDisposable? SetReceiver(string name, List<IDisposable> made)
    {
        switch (name)
        {
            case "BVH_ObjectSet_float_3_":
                var objects = Keep(new BVH_ObjectSet_float_3_(), made);
                for (int i = 0; i < 2; i++) Keep(objects.ObjectsMutable(), made).Append(Keep(Triangle(made).AsBVH_Object_float_3_(), made));
                return objects;
            case "Handle_BVH_PrimitiveSet_double_2_":
                var flat = Keep(Handle_BVH_BoxSet_double_2_.Create(), made);
                for (int i = 0; i < 2; i++) flat.Add(i, Keep(new BVH_Box_double_2_(Keep(new NCollection_Vec2_double_(i, 0), made), Keep(new NCollection_Vec2_double_(i + 0.5, 1), made)), made));
                return flat.AsBVH_PrimitiveSet_double_2_();
            case "Handle_BVH_PrimitiveSet_double_3_":
                var solid = Keep(Handle_BVH_BoxSet_double_3_.Create(), made);
                for (int i = 0; i < 2; i++) solid.Add(i, Keep(new BVH_Box_double_3_(Keep(new NCollection_Vec3_double_(i, 0, 0), made), Keep(new NCollection_Vec3_double_(i + 0.5, 1, 1), made)), made));
                return solid.AsBVH_PrimitiveSet_double_3_();
            case "Handle_BVH_PrimitiveSet_float_3_": return Triangle(made).AsBVH_PrimitiveSet_float_3_();
            case "Handle_Graphic3d_BvhCStructureSet":
                var structures = Keep(Handle_Graphic3d_BvhCStructureSet.Create(), made);
                for (int i = 0; i < 2; i++) structures.Add(Placed(false, i, made));
                return structures;
            case "Graphic3d_BvhCStructureSetTrsfPers":
                var persistent = Keep(new Graphic3d_BvhCStructureSetTrsfPers(Keep(Keep(Handle_Graphic3d_BvhCStructureSet.Create(), made).Builder(), made)), made);
                for (int i = 0; i < 2; i++) persistent.Add(Placed(true, i, made));
                return persistent;
            case "Handle_SelectMgr_SensitiveEntitySet":
                var entities = Keep(Handle_SelectMgr_SensitiveEntitySet.Create(Keep(Keep(Handle_Graphic3d_BvhCStructureSet.Create(), made).Builder(), made)), made);
                for (int i = 0; i < 2; i++) entities.Append(Keep(Handle_SelectMgr_SensitiveEntity.Create(Sensitive(i, made)), made));
                return entities;
            case "Handle_Select3D_SensitiveTriangulation": return Handle_Select3D_SensitiveTriangulation.Create(Owner(made), SquareMesh(made), Keep(new TopLoc_Location(), made), true);
            case "Handle_Select3D_SensitiveWire":
                var wire = Keep(Handle_Select3D_SensitiveWire.Create(Owner(made)), made);
                for (int i = 0; i < 2; i++) wire.Add(Sensitive(i, made));
                return wire;
            case "Handle_Select3D_InteriorSensitivePointSet": return Handle_Select3D_InteriorSensitivePointSet.Create(Owner(made), SquarePoints(made));
        }
        return null;
    }

    private static NCollection_Array1_gp_Pnt SquarePoints(List<IDisposable> made)
    {
        var points = Keep(new NCollection_Array1_gp_Pnt(1, 4), made);
        for (int i = 0; i < 4; i++) points.SetValue(i + 1, P(i is 1 or 2 ? 10 : 0, i / 2 * 10, 0, made));
        return points;
    }
}
