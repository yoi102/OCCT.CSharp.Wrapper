using OCCT;

// FULL-04: what the packaged renderer draws, read back from its own buffer. The window is never shown.
internal static class RenderCases
{
    private const int Width = 128, Height = 96;

    internal static IEnumerable<(string, Action)> All()
    {
        // Linux needs an X display; without one the case is missing from the report instead of passing.
        if (OperatingSystem.IsWindows() || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DISPLAY")))
            yield return ("full04-render-box-read-pixels-and-pick", BoxImage);
    }

    private static void BoxImage()
    {
        using var display = Handle_Aspect_DisplayConnection.Create();
#if OCCT_WINDOWS
        nint native = ReviewedInputCases.HiddenWindow(Width, Height);
        try
        {
            using var window = Handle_WNT_Window.Create(native);
            window.SetVirtual(true);
            using var aspect = window.AsAspect_Window();
            Draw(display, aspect);
        }
        finally { ReviewedInputCases.DestroyWindow(native); }
#else
        using var window = Handle_Xw_Window.Create(display, "OCCT consumer", 0, 0, Width, Height);
        window.SetVirtual(true);
        using var aspect = window.AsAspect_Window();
        Draw(display, aspect);
#endif
    }

    private static void Draw(Handle_Aspect_DisplayConnection display, Handle_Aspect_Window window)
    {
        using var driver = Handle_OpenGl_GraphicDriver.Create(display, true);
        using var graphic = driver.AsGraphic3d_GraphicDriver();
        using var viewer = Handle_V3d_Viewer.Create(graphic);
        viewer.SetDefaultLights();
        viewer.SetLightOn();
        using var context = Handle_AIS_InteractiveContext.Create(viewer);
        using var view = viewer.CreateView();
        using var builder = new BRepPrimAPI_MakeBox(10, 10, 10);
        using TopoDS_Shape box = builder.Shape();
        using var shape = Handle_AIS_Shape.Create(box);
        using var item = shape.AsAIS_InteractiveObject();
        using var red = new Quantity_Color(1, 0, 0, Quantity_TypeOfColor.Quantity_TOC_RGB);
        using var green = new Quantity_Color(0, 1, 0, Quantity_TypeOfColor.Quantity_TOC_RGB);
        using var blue = new Quantity_Color(0, 0, 1, Quantity_TypeOfColor.Quantity_TOC_RGB);
        using var dull = new Graphic3d_MaterialAspect(Graphic3d_NameOfMaterial.Graphic3d_NameOfMaterial_Plastered); // Else the lit face is white.
        try
        {
            view.SetWindow(window);
            view.SetBackgroundColor(blue);
            view.SetProj(V3d_TypeOfOrientation.V3d_Zpos); // From above: a square in the middle of the wider view.
            context.Display(item, 1, 0, false);           // Shaded, selectable as a whole.
            context.SetMaterial(item, dull, false);
            context.SetColor(item, red, false);
            view.FitAll(0.01, false);

            using var image = Handle_Image_PixMap.Create();
            int boxPixels = Read(view, image, out string middle, out string border);
            Require.True(middle == "red" && border == "blue", $"The image has {middle} in the middle and {border} at the border.");
            double part = (double)boxPixels / (Width * Height); // A square as high as the view covers 96 / 128 of it.
            Require.True(part > 0.65 && part <= 0.76, $"The box covers {part:P1} of the view.");

            context.SetColor(item, green, false);
            Read(view, image, out middle, out _);
            Require.True(middle == "green", $"The box is {middle} after its color changed to green.");

            context.MoveTo(Width / 2, Height / 2, view, false);
            Require.True(context.HasDetected(), "Nothing was detected in the middle of the box.");
            context.SelectDetected();
            Require.True(context.NbSelected() == 1 && context.IsSelected(item), "The box was not selected.");
            context.ClearSelected(false);
            context.MoveTo(2, 2, view, false);
            Require.True(!context.HasDetected(), "Something was detected beside the box.");

            context.Erase(item, false);
            boxPixels = Read(view, image, out middle, out _);
            Require.True(boxPixels == 0 && middle == "blue", $"{boxPixels} pixels are left of the erased box.");
        }
        finally
        {
            context.RemoveAll(false);
            view.Remove();
        }
    }

    // Draws the view into an image; returns how many pixels are not the background.
    private static int Read(Handle_V3d_View view, Handle_Image_PixMap image, out string middle, out string border)
    {
        Require.True(view.ToPixMap(image, Width, Height), "The view was not drawn into the image.");
        Require.True(image.Width() == Width && image.Height() == Height, $"The image has {image.Width()} x {image.Height()} pixels.");
        string Name(int x, int y)
        {
            using Quantity_ColorRGBA pixel = image.PixelColor(x, y);
            using Quantity_Color color = pixel.GetRGB();
            (double r, double g, double b) = (color.Red(), color.Green(), color.Blue());
            return r > 0.25 && r > 2 * g && r > 2 * b ? "red" : g > 0.25 && g > 2 * r && g > 2 * b ? "green"
                : b > 0.95 && r < 0.05 && g < 0.05 ? "blue" : FormattableString.Invariant($"({r:F2}, {g:F2}, {b:F2})");
        }
        middle = Name(Width / 2, Height / 2);
        border = Name(2, Height / 2);
        int count = 0;
        for (int y = 0; y < Height; y++)
            for (int x = 0; x < Width; x++)
                if (Name(x, y) != "blue") count++;
        return count;
    }
}
