using Microsoft.Win32;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Media3D;

namespace OcctSamples.Viewer;

internal sealed class ViewerWindow : Window
{
    private readonly Viewport3D viewport = new();
    private readonly ModelVisual3D model = new();
    private readonly PerspectiveCamera camera = new() { FieldOfView = 45, UpDirection = new Vector3D(0, 0, 1) };
    private readonly TextBlock status = new() { Margin = new Thickness(12, 8, 12, 8), Text = "打开 STEP，或创建一个示例盒体。拖动旋转，滚轮缩放。" };
    private readonly Button open = new() { Content = "打开 STEP", Margin = new Thickness(4), Padding = new Thickness(12, 5, 12, 5) };
    private readonly Button box = new() { Content = "示例盒体", Margin = new Thickness(4), Padding = new Thickness(12, 5, 12, 5) };
    private readonly Button cancel = new() { Content = "取消", Margin = new Thickness(4), Padding = new Thickness(12, 5, 12, 5), IsEnabled = false };
    private CancellationTokenSource? operation;
    private bool closed, dragging;
    private Point last;
    private double radius = 1, distance = 5, yaw = Math.PI / 4, pitch = 0.5;

    internal ViewerWindow()
    {
        Title = "OCCT · 网格查看器"; Width = 1100; Height = 760;
        MinWidth = 540; MinHeight = 380;
        var root = new DockPanel();
        var toolbar = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(8) };
        var fit = new Button { Content = "适合窗口", Margin = new Thickness(4), Padding = new Thickness(12, 5, 12, 5) };
        toolbar.Children.Add(open); toolbar.Children.Add(box); toolbar.Children.Add(fit); toolbar.Children.Add(cancel);
        DockPanel.SetDock(toolbar, Dock.Top); root.Children.Add(toolbar);
        DockPanel.SetDock(status, Dock.Bottom); root.Children.Add(status);
        var surface = new Border { Background = new SolidColorBrush(Color.FromRgb(27, 33, 42)), Child = viewport, ClipToBounds = true };
        root.Children.Add(surface); Content = root;
        var lighting = new Model3DGroup();
        lighting.Children.Add(new AmbientLight(Color.FromRgb(75, 75, 75)));
        lighting.Children.Add(new DirectionalLight(Colors.White, new Vector3D(-1, -2, -3)));
        viewport.Children.Add(new ModelVisual3D { Content = lighting });
        viewport.Children.Add(model); viewport.Camera = camera;
        UpdateCamera();
        open.Click += async (_, _) =>
        {
            var dialog = new OpenFileDialog { Filter = "STEP 文件|*.step;*.stp|所有文件|*.*", CheckFileExists = true };
            if (dialog.ShowDialog(this) == true) await Load(dialog.FileName);
        };
        box.Click += async (_, _) => await Load(null);
        cancel.Click += (_, _) => { operation?.Cancel(); cancel.IsEnabled = false; status.Text = "正在取消…"; };
        fit.Click += (_, _) => Fit();
        viewport.SizeChanged += (_, _) => Fit();
        surface.MouseLeftButtonDown += (_, e) => { dragging = true; last = e.GetPosition(surface); surface.CaptureMouse(); };
        surface.MouseLeftButtonUp += (_, _) => { dragging = false; surface.ReleaseMouseCapture(); };
        surface.LostMouseCapture += (_, _) => dragging = false;
        surface.MouseMove += (_, e) =>
        {
            if (!dragging) return;
            Point next = e.GetPosition(surface);
            yaw -= (next.X - last.X) * 0.01;
            pitch = Math.Clamp(pitch + (next.Y - last.Y) * 0.01, -1.48, 1.48);
            last = next; UpdateCamera();
        };
        surface.MouseWheel += (_, e) => { distance = Math.Clamp(distance * Math.Exp(-e.Delta / 120.0 * 0.15), radius * 1.1, radius * 1000); UpdateCamera(); };
        Closed += (_, _) => { closed = true; operation?.Cancel(); };
    }

    private async Task Load(string? path)
    {
        if (operation is not null) return;
        using var cancellation = new CancellationTokenSource();
        operation = cancellation;
        open.IsEnabled = box.IsEnabled = false; cancel.IsEnabled = true;
        status.Text = "正在读取模型并生成网格…";
        try
        {
            ViewerScene scene = await Task.Run(() => ViewerScene.Load(path, cancellation.Token));
            cancellation.Token.ThrowIfCancellationRequested();
            if (closed) return;
            model.Content = scene.Model; radius = scene.Radius;
            Fit();
            Title = path is null ? "OCCT · 示例盒体" : "OCCT · " + System.IO.Path.GetFileName(path);
            status.Text = $"{scene.Vertices:N0} 个顶点 · {scene.Triangles:N0} 个三角形";
            if (scene.NativeStatus != 0) status.Text += $" · 网格状态：{scene.NativeStatus}";
        }
        catch (OperationCanceledException) { if (!closed) status.Text = "已取消。"; }
        catch (Exception error)
        {
            if (!closed) { status.Text = "模型加载失败。"; MessageBox.Show(this, error.Message, "无法加载模型", MessageBoxButton.OK, MessageBoxImage.Error); }
        }
        finally
        {
            operation = null;
            if (!closed) { open.IsEnabled = box.IsEnabled = true; cancel.IsEnabled = false; }
        }
    }

    private void Fit()
    {
        double aspect = Math.Max(1, viewport.ActualWidth) / Math.Max(1, viewport.ActualHeight);
        double tangent = Math.Tan(camera.FieldOfView * Math.PI / 360) / Math.Max(1, aspect);
        distance = radius / Math.Sin(Math.Atan(tangent)) * 1.15;
        UpdateCamera();
    }
    private void UpdateCamera()
    {
        var direction = new Vector3D(Math.Cos(pitch) * Math.Cos(yaw), Math.Cos(pitch) * Math.Sin(yaw), Math.Sin(pitch));
        camera.Position = new Point3D(direction.X * distance, direction.Y * distance, direction.Z * distance);
        camera.LookDirection = -direction * distance;
        camera.NearPlaneDistance = Math.Max(radius * 0.001, distance - radius * 2);
        camera.FarPlaneDistance = distance + radius * 4;
    }
}
