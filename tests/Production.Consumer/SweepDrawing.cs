using System.Reflection;
using System.Runtime.InteropServices;
using OCCT;

// Step 13, seventh batch: the drawables of the Draw harness, drawn in a view. On Windows the view draws to a buffer of the scene's hidden window;
// on Linux Draw opened no display, so its batch mode is on, in which every drawing call returns at once.
internal static partial class SweepCases
{
    private static readonly HashSet<string> DrawingTypes = new(StringComparer.Ordinal)
    {
        "Draw", "Draw_Display", "Draw_Viewer", "Handle_BOPTest_DrawableShape", "Handle_DBRep_DrawableShape", "Handle_DrawDim_Angle", "Handle_DrawDim_Dimension", "Handle_DrawDim_Distance",
        "Handle_DrawDim_PlanarAngle", "Handle_DrawDim_PlanarDiameter", "Handle_DrawDim_PlanarDimension", "Handle_DrawDim_PlanarDistance", "Handle_DrawDim_PlanarRadius", "Handle_DrawDim_Radius",
        "Handle_DrawFairCurve_Batten", "Handle_DrawFairCurve_MinimalVariation", "Handle_DrawTrSurf_BSplineCurve", "Handle_DrawTrSurf_BSplineCurve2d", "Handle_DrawTrSurf_BSplineSurface",
        "Handle_DrawTrSurf_BezierCurve", "Handle_DrawTrSurf_BezierCurve2d", "Handle_DrawTrSurf_BezierSurface", "Handle_DrawTrSurf_Curve", "Handle_DrawTrSurf_Curve2d", "Handle_DrawTrSurf_Drawable",
        "Handle_DrawTrSurf_Point", "Handle_DrawTrSurf_Polygon2D", "Handle_DrawTrSurf_Polygon3D", "Handle_DrawTrSurf_Surface", "Handle_DrawTrSurf_Triangulation", "Handle_Draw_Axis2D",
        "Handle_Draw_Axis3D", "Handle_Draw_Circle2D", "Handle_Draw_Circle3D", "Handle_Draw_Drawable2D", "Handle_Draw_Drawable3D", "Handle_Draw_Marker2D", "Handle_Draw_Marker3D",
        "Handle_Draw_Segment2D", "Handle_Draw_Segment3D", "Handle_Draw_Text2D", "Handle_Draw_Text3D", "Handle_GeometryTest_DrawableQualifiedCurve2d", "Handle_ViewerTest_EventManager", "Handle_ViewerTest_V3dView", "ViewerTest",
    };

    private static Draw_Viewer DrawingViewer(List<IDisposable> made) => Shared("draw viewer", () =>
    {
        if (!OperatingSystem.IsWindows())
        {
            Marshal.WriteByte(NativeLibrary.GetExport(NativeLibrary.Load("libTKDraw.so.8.0", typeof(Draw_Viewer).Assembly, null), "Draw_Batch"), 1);
            return new Draw_Viewer();
        }
#if OCCT_WINDOWS
        var viewer = new Draw_Viewer();
        viewer.MakeView(1, "AXON", 0, 0, 200, 200, S<Handle_WNT_Window>("Handle_WNT_Window", made).HWindow(), true);
        if (!viewer.HasView(1)) throw new InvalidOperationException("Draw made no view.");
        return viewer;
#else
        throw new PlatformNotSupportedException();
#endif
    }, made);

    private static Draw_Display Display(List<IDisposable> made) => Shared("draw display", () => DrawingViewer(made).MakeDisplay(1), made);

    private static nint Words(string word, List<IDisposable> made) // Three times the word, as a command gets its arguments.
    {
        nint text = Keep(new CallerMemory(0, 0), made).Address, words = Keep(new CallerMemory(0, 0, 0), made).Address;
        for (int i = 0; i <= word.Length; i++) Marshal.WriteByte(text, i, i < word.Length ? (byte)word[i] : (byte)0);
        for (int i = 0; i < 3; i++) Marshal.WriteIntPtr(words, i * sizeof(double), text);
        return words;
    }

    private sealed class ClosingViews : IDisposable // The harness keeps its views in static maps; a window left open ends the process with an error.
    {
        public void Dispose() => ViewerTest.Clear();
    }

    private static void RegisterDriver(List<IDisposable> made) => Shared("viewer driver", () =>
    {
        nint module = NativeLibrary.Load(OperatingSystem.IsWindows() ? "TKDraw.dll" : "libTKDraw.so.8.0", typeof(Draw_Viewer).Assembly, null);
        Marshal.WriteByte(NativeLibrary.GetExport(module, OperatingSystem.IsWindows() ? "?Draw_VirtualWindows@@3_NA" : "Draw_VirtualWindows"), 1); // Never shown.
        var factory = Handle_OpenGl_GraphicDriverFactory.Create();
        Handle_Graphic3d_GraphicDriverFactory.RegisterFactory(Keep(factory.AsGraphic3d_GraphicDriverFactory(), made));
        return factory;
    }, made);

    private static void OpenViewer(List<IDisposable> made) => Shared("viewer test", () =>
    {
        RegisterDriver(made);
        Keep(ViewerTest.ViewerInit(), made);
        return new ClosingViews();
    }, made);

    private static IDisposable? DrawingReceiver(Type type, string name, string call, List<IDisposable> made)
    {
        if (name == "Draw_Display") return call == "Dispose" ? null : Display(made);
        if (name == "Draw_Viewer" && call == "MakeDisplay") return DrawingViewer(made);
        if (name == "Handle_ViewerTest_V3dView")
        {
            if (call is not ("ActiveLight" or "NextActiveLights")) return null;
            OpenViewer(made);
            return Handle_ViewerTest_V3dView.DownCast(Keep(Keep(ViewerTest.CurrentView(), made).AsStandard_Transient(), made));
        }
        if (name == "Handle_ViewerTest_EventManager")
        {
            if (call is not ("PickPoint" or "handleViewRotation" or "ProcessConfigure")) return null;
            OpenViewer(made);
            return ViewerTest.CurrentEventManager();
        }
        if (name.StartsWith("Handle_DrawFairCurve_", StringComparison.Ordinal))
        {
            if (!call.StartsWith("Draw", StringComparison.Ordinal) && call != "FindPole") return null;
            gp_Pnt2d start = Keep(new gp_Pnt2d(0, 0), made), end = Keep(new gp_Pnt2d(10, 0), made);
            return name == "Handle_DrawFairCurve_Batten" ? Handle_DrawFairCurve_Batten.Create(Keep(new FairCurve_Batten(start, end, 1), made))
                : Handle_DrawFairCurve_MinimalVariation.Create(Keep(new FairCurve_MinimalVariation(start, end, 1), made));
        }
        if (!name.StartsWith("Handle_DrawDim_", StringComparison.Ordinal) || call is not ("DrawText" or "GetValue" or "DrawOn")) return null;
        if (Synthesize(type, made) is not IDisposable dimension) return null; // With a name and a value.
        type.GetMethod("Name", [typeof(Utf8Symbol)])!.Invoke(dimension, [Keep(Utf8Symbol.Intern("size"), made)]);
        type.GetMethod("SetValue", [typeof(double)])!.Invoke(dimension, [12.345]); // It is cut two decimals after the point.
        return dimension;
    }

    private static object? DrawingArgument(string owner, string call, string name, Type t, List<IDisposable> made)
    {
        if (t == typeof(Draw_Display)) return Display(made);
        if (owner is "ViewerTest" or "Handle_ViewerTest_EventManager")
        {
            if (call == "ViewerInit")
            {
                RegisterDriver(made);
                Shared("viewer test", () => new ClosingViews(), made);
                return name == "theViewToClone" ? new Handle_V3d_View() : name is "thePxWidth" or "thePxHeight" ? 200 : null;
            }
            if (call is not ("GetSelectedShapes" or "PickPoint" or "handleViewRotation")) return null;
            OpenViewer(made);
            return t == typeof(Handle_V3d_View) ? ViewerTest.CurrentView() : t == typeof(Handle_AIS_InteractiveContext) ? ViewerTest.GetAISContext() : null;
        }
        if (call == "Restore" && t == typeof(NativeMemoryStream))
        {
            string text = owner == "Handle_DrawTrSurf_BSplineSurface" ? Keep(Handle_DrawTrSurf_BSplineSurface.Create(SplinePatch(made)), made).Save()
                : owner == "Handle_DrawTrSurf_Triangulation" ? Keep(Handle_DrawTrSurf_Triangulation.Create(SquareMesh(made)), made).Save() : "";
            return text.Length == 0 ? null : Stream(System.Text.Encoding.ASCII.GetBytes(text), made);
        }
        if (call == "DrawIsoCurveOn")
            return t == typeof(Handle_Adaptor3d_IsoCurve) ? Handle_Adaptor3d_IsoCurve.Create(BlendPlane(false, made)) : t == typeof(GeomAbs_IsoType) ? GeomAbs_IsoType.GeomAbs_IsoU
                : t == typeof(double) ? name switch { "P" => 0.5, "F" => 0.0, _ => 1.0 } : null;
        if (call is "ParseColor" or "ParseOnOffNoIterator" or "ParseOnOffIterator") return t == typeof(nint) ? Words(call == "ParseColor" ? "RED" : "on", made) : t == typeof(int) ? 3 : null;
        if (call == "addMeshNormals" && t == typeof(TopoDS_Face))
        {
            var faces = Keep(new TopExp_Explorer(Meshed(made), TopAbs_ShapeEnum.TopAbs_FACE), made);
            return TopoDSFunctions.Face(Keep(faces.Current(), made));
        }
        return owner == "Draw_Viewer" && t == typeof(int) ? 1 : null;
    }
}
