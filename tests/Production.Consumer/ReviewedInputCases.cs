using System.Runtime.InteropServices;
using OCCT;

internal static class ReviewedInputCases
{
    internal static IEnumerable<(string, Action)> All()
    {
#if OCCT_WINDOWS
        // Win32 window cases; linux-x64 packages have no WNT_Window (its headers need <windows.h>).
        yield return ("foreign-window-handle-validated-and-not-destroyed", ForeignWindow);
        yield return ("view-set-window-uses-native-default-context", ViewWindow);
#endif
        yield return ("operation-mask-maps-bits-and-rejects-outside-width", OperationMask);
        yield return ("fill-aspect-implicit-copy-is-independent-handle", FillAspectCopy);
    }

#if OCCT_WINDOWS
    [DllImport("user32.dll", EntryPoint = "CreateWindowExW", SetLastError = true, CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern nint CreateWindowEx(int exStyle, string className, string windowName, int style,
        int x, int y, int width, int height, nint parent, nint menu, nint instance, nint parameter);

    [DllImport("user32.dll", EntryPoint = "DestroyWindow", SetLastError = true, ExactSpelling = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    internal static extern bool DestroyWindow(nint window);

    [DllImport("user32.dll", EntryPoint = "IsWindow", ExactSpelling = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool IsWindow(nint window);

    private const int PopupStyle = unchecked((int)0x80000000); // WS_POPUP, never shown

    internal static nint HiddenWindow(int width, int height)
    {
        nint window = CreateWindowEx(0, "STATIC", "OCCT consumer", PopupStyle, 0, 0, width, height, 0, 0, 0, 0);
        Require.True(window != 0, "Hidden Win32 test window was not created.");
        return window;
    }

    // W1: only an existing window is accepted, and OCCT adopts it without owning it.
    private static void ForeignWindow()
    {
        Require.Throws<ArgumentException>(() => { using var none = Handle_WNT_Window.Create(0); });
        nint window = HiddenWindow(64, 48);
        try
        {
            using (var wrapped = Handle_WNT_Window.Create(window))
            {
                int width = 0, height = 0;
                wrapped.Size(ref width, ref height);
                Require.True(width == 64 && height == 48, "Foreign window size was not read from the native window.");
            }
            GC.Collect(); GC.WaitForPendingFinalizers();
            Require.True(IsWindow(window), "Disposing the WNT_Window destroyed a caller-owned window.");
        }
        finally
        {
            Require.True(DestroyWindow(window), "Test window could not be destroyed by its owner.");
        }
        Require.Throws<ArgumentException>(() => { using var stale = Handle_WNT_Window.Create(window); });
    }

    // W2: the original SetWindow(window) form with OCCT's own rendering context.
    private static void ViewWindow()
    {
        nint window = HiddenWindow(80, 60);
        try
        {
            using var display = Handle_Aspect_DisplayConnection.Create();
            using var driver = Handle_OpenGl_GraphicDriver.Create(display, true);
            using var graphic = driver.AsGraphic3d_GraphicDriver();
            using var viewer = Handle_V3d_Viewer.Create(graphic);
            using var view = viewer.CreateView();
            using var native = Handle_WNT_Window.Create(window);
            using var aspect = native.AsAspect_Window();
            view.SetWindow(aspect);
            view.MustBeResized();
            Require.True(IsWindow(window), "Binding a view destroyed the caller-owned window.");
            view.Remove();
        }
        finally
        {
            GC.Collect(); GC.WaitForPendingFinalizers();
            DestroyWindow(window);
        }
    }

#endif

    // W5: bit i is ShapeProcess.Operation i; the native set has 18 operations.
    private static void OperationMask()
    {
        using var writer = new STEPControl_Writer();
        writer.SetShapeProcessFlags(0);
        writer.SetShapeProcessFlags(1UL << (int)ShapeProcess_Operation.SplitCommonVertex);
        writer.SetShapeProcessFlags((1UL << 18) - 1);
        Require.Throws<ArgumentException>(() => writer.SetShapeProcessFlags(1UL << 18));
        Require.Throws<ArgumentException>(() => writer.SetShapeProcessFlags(ulong.MaxValue));
        using var builder = new BRepPrimAPI_MakeBox(1, 2, 3);
        using var shape = builder.Shape();
        writer.SetShapeProcessFlags(0);
        Require.True(writer.Transfer(shape, STEPControl_StepModelType.STEPControl_AsIs) == IFSelect_ReturnStatus.IFSelect_RetDone,
            "STEP transfer with an empty operation set failed.");
    }

    // W4: Create(other) runs the implicit native copy constructor into a new Handle.
    private static void FillAspectCopy()
    {
        using var original = Handle_Graphic3d_AspectFillArea3d.Create();
        using var red = new Quantity_Color(1, 0, 0, Quantity_TypeOfColor.Quantity_TOC_RGB);
        using var blue = new Quantity_Color(0, 0, 1, Quantity_TypeOfColor.Quantity_TOC_RGB);
        original.SetInteriorColor(red);
        original.SetInteriorStyle(Aspect_InteriorStyle.Aspect_IS_HATCH);
        using var copy = Handle_Graphic3d_AspectFillArea3d.Create(original);
        Require.True(!copy.IsSameHandle(original) && copy.GetRefCount() == 1, "Copy did not create an independent native object.");
        using (var color = copy.InteriorColor())
            Require.True(color.IsEqual(red) && copy.InteriorStyle() == Aspect_InteriorStyle.Aspect_IS_HATCH, "Copy lost native aspect values.");
        copy.SetInteriorColor(blue);
        using (var kept = original.InteriorColor())
            Require.True(kept.IsEqual(red), "Changing the copy changed the original aspect.");
        using var empty = new Handle_Graphic3d_AspectFillArea3d();
        Require.Throws<InvalidOperationException>(() => { using var none = Handle_Graphic3d_AspectFillArea3d.Create(empty); });
    }
}
