#requires -Version 5.1
#requires -PSEdition Desktop
# Drives a published Viewer.Wpf like a user and records what its window shows. Buttons are operated through UI Automation and
# the file dialog through window messages, which need neither focus nor the mouse. Rotation and zoom need real mouse input: it is sent only after
# the user has not touched mouse or keyboard for IdleSeconds; without such a pause within IdleWaitSeconds those cases are
# recorded as not run. It proves the automated cases only, not manual acceptance.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Viewer,    # Viewer.Wpf.exe published from the candidate packages.
    [Parameter(Mandatory)][string]$StepFile,  # A STEP file of one 10 x 20 x 30 box, such as ModelingStep writes.
    [Parameter(Mandatory)][string]$Output,    # A new directory.
    [string]$DotnetRoot,
    [int]$Copies = 1500,                      # Boxes in the file whose loading is cancelled.
    [int]$IdleSeconds = 30,
    [int]$IdleWaitSeconds = 600
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Output) { throw 'Choose a new output directory.' }
$null = New-Item -ItemType Directory -Path $Output
$Output = (Resolve-Path -LiteralPath $Output).Path
$Viewer = (Resolve-Path -LiteralPath $Viewer).Path
$StepFile = (Resolve-Path -LiteralPath $StepFile).Path
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;

public static class ViewerUi
{
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int L, T, R, B; }
    [StructLayout(LayoutKind.Sequential)] struct Pt { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] struct LastInput { public uint Size, Time; }
    [StructLayout(LayoutKind.Sequential)] struct Input { public uint Type; public Mouse M; }
    [StructLayout(LayoutKind.Sequential)] struct Mouse { public int X, Y, Data; public uint Flags, Time; public IntPtr Extra; }
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr window, out Rect rect);
    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr window, IntPtr dc, uint flags);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr window, IntPtr after, int x, int y, int w, int h, uint flags);
    [DllImport("user32.dll")] static extern bool GetCursorPos(out Pt point);
    [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] static extern uint SendInput(uint count, Input[] inputs, int size);
    [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LastInput info);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string name, string text);
    [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr dialog, int id);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SendMessage(IntPtr window, uint message, IntPtr w, string text);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr window);

    // The file name box and the Open button are plain child controls; the managed automation client does not list them.
    public static bool AcceptFile(IntPtr dialog, string path)
    {
        IntPtr edit = dialog, accept = GetDlgItem(dialog, 1);
        foreach (string name in new[] { "ComboBoxEx32", "ComboBox", "Edit" })
            if ((edit = FindWindowEx(edit, IntPtr.Zero, name, null)) == IntPtr.Zero) return false;
        if (accept == IntPtr.Zero || !IsWindowVisible(accept)) return false;
        SendMessage(edit, 0xC, IntPtr.Zero, path);
        return PostMessage(accept, 0xF5, IntPtr.Zero, IntPtr.Zero);
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "SendMessageW")] static extern IntPtr ReadMessage(IntPtr window, uint message, IntPtr w, StringBuilder text);

    // Returns the message and presses OK, or null while the box is not complete.
    public static string Dismiss(IntPtr box)
    {
        IntPtr text = GetDlgItem(box, 0xFFFF), button = FindWindowEx(box, IntPtr.Zero, "Button", null);
        if (text == IntPtr.Zero || button == IntPtr.Zero || !IsWindowVisible(button)) return null;
        var content = new StringBuilder(4096);
        ReadMessage(text, 0xD, new IntPtr(content.Capacity), content);
        PostMessage(button, 0xF5, IntPtr.Zero, IntPtr.Zero);
        return content.ToString();
    }

    static void Physical() { SetThreadDpiAwarenessContext(new IntPtr(-4)); }

    public static double IdleSeconds()
    {
        var info = new LastInput { Size = 8 };
        GetLastInputInfo(ref info);
        return unchecked((uint)Environment.TickCount - info.Time) / 1000.0;
    }

    public static void Capture(IntPtr window, string path)
    {
        Physical();
        Rect r; GetWindowRect(window, out r);
        using (var image = new Bitmap(r.R - r.L, r.B - r.T, PixelFormat.Format32bppArgb))
        {
            using (Graphics g = Graphics.FromImage(image))
            {
                IntPtr dc = g.GetHdc();
                bool drawn = PrintWindow(window, dc, 2);
                g.ReleaseHdc(dc);
                if (!drawn) throw new InvalidOperationException("PrintWindow failed.");
            }
            image.Save(path, ImageFormat.Png);
        }
    }

    // The middle of the window, which shows only the model and the background (27, 33, 42).
    static int[] Middle(string path)
    {
        using (var image = new Bitmap(path))
        {
            int w = image.Width * 6 / 10, h = image.Height * 6 / 10, x = image.Width / 5, y = image.Height / 5;
            BitmapData data = image.LockBits(new Rectangle(x, y, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var pixels = new int[w * h];
            for (int row = 0; row < h; row++) Marshal.Copy(data.Scan0 + row * data.Stride, pixels, row * w, w);
            image.UnlockBits(data);
            return pixels;
        }
    }

    static int Distance(int a, int b)
    {
        return Math.Abs((a >> 16 & 255) - (b >> 16 & 255)) + Math.Abs((a >> 8 & 255) - (b >> 8 & 255)) + Math.Abs((a & 255) - (b & 255));
    }

    public static double ModelShare(string path)
    {
        int[] p = Middle(path); int n = 0;
        foreach (int c in p) if (Distance(c, 27 << 16 | 33 << 8 | 42) > 40) n++;
        return (double)n / p.Length;
    }

    public static double Changed(string first, string second)
    {
        int[] a = Middle(first), b = Middle(second); int n = 0;
        if (a.Length != b.Length) return 1;
        for (int i = 0; i < a.Length; i++) if (Distance(a[i], b[i]) > 24) n++;
        return (double)n / a.Length;
    }

    static void Send(uint flags, int data)
    {
        var input = new[] { new Input { M = new Mouse { Flags = flags, Data = data } } };
        if (SendInput(1, input, Marshal.SizeOf(typeof(Input))) != 1) throw new InvalidOperationException("Mouse input was refused.");
        System.Threading.Thread.Sleep(30);
    }

    // Over the window's middle, above other windows meanwhile; the pointer returns to where it was.
    public static void Gesture(IntPtr window, int dragX, int dragY, int wheelSteps)
    {
        Physical();
        Pt before; GetCursorPos(out before);
        SetWindowPos(window, new IntPtr(-1), 0, 0, 0, 0, 0x13);
        try
        {
            Rect r; GetWindowRect(window, out r);
            int x = (r.L + r.R) / 2, y = (r.T + r.B) / 2;
            SetCursorPos(x, y); Send(1, 0);
            if (dragX != 0 || dragY != 0)
            {
                Send(2, 0);
                try { for (int i = 1; i <= 20; i++) { SetCursorPos(x + dragX * i / 20, y + dragY * i / 20); Send(1, 0); } }
                finally { Send(4, 0); }
            }
            for (int i = 0; i < Math.Abs(wheelSteps); i++) Send(0x800, 120 * Math.Sign(wheelSteps));
        }
        finally
        {
            SetWindowPos(window, new IntPtr(-2), 0, 0, 0, 0, 0x13);
            SetCursorPos(before.X, before.Y);
        }
    }

    // The same product many times: every entity number is moved by a multiple of the highest one.
    public static void Repeat(string source, string target, int copies)
    {
        string text = File.ReadAllText(source);
        int start = text.IndexOf("DATA;", StringComparison.Ordinal) + 5, end = text.IndexOf("ENDSEC;", start, StringComparison.Ordinal);
        string data = text.Substring(start, end - start);
        var number = new Regex("#([0-9]+)");
        int highest = 0;
        foreach (Match m in number.Matches(data)) highest = Math.Max(highest, int.Parse(m.Groups[1].Value));
        using (var writer = new StreamWriter(target, false, new UTF8Encoding(false)))
        {
            writer.Write(text.Substring(0, start));
            for (int i = 0; i < copies; i++)
            {
                int shift = i * (highest + 1);
                writer.Write(number.Replace(data, m => "#" + (int.Parse(m.Groups[1].Value) + shift)));
            }
            writer.Write(text.Substring(end));
        }
    }
}
'@

$uia = [Windows.Automation.AutomationElement]
$state = [ordered]@{ status = 'running'; started_at = [DateTime]::UtcNow.ToString('o'); viewer = $Viewer
    viewer_sha256 = (Get-FileHash -LiteralPath $Viewer).Hash.ToLowerInvariant(); step_file = $StepFile; copies = $Copies
    manual_acceptance = 'not_run'; cases = [Collections.Generic.List[object]]::new() }
function Save-State { $state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $Output 'observations.json') -Encoding UTF8 }
function Wait-For([scriptblock]$Condition, [string]$What, [int]$Seconds = 60) {
    $end = [DateTime]::UtcNow.AddSeconds($Seconds)
    while ($true) {
        $value = & $Condition
        if ($value) { return $value }
        if ($script:process.HasExited) { throw "The viewer ended with exit code $($script:process.ExitCode) while waiting for $What." }
        if ([DateTime]::UtcNow -gt $end) { throw "No $What within $Seconds seconds. The window says: $(Get-Status)" }
        Start-Sleep -Milliseconds 100
    }
}
function Find-Element($Root, $Type, [string]$Name) {
    $conditions = [Windows.Automation.Condition[]]@(
        [Windows.Automation.PropertyCondition]::new($uia::ControlTypeProperty, $Type),
        [Windows.Automation.PropertyCondition]::new($uia::NameProperty, $Name))
    $Root.FindFirst('Descendants', [Windows.Automation.AndCondition]::new($conditions))
}
function Get-Status {
    $texts = $script:window.FindAll('Children', [Windows.Automation.PropertyCondition]::new($uia::ControlTypeProperty, [Windows.Automation.ControlType]::Text))
    if ($texts.Count) { $texts[$texts.Count - 1].Current.Name } else { '' }
}
function Invoke-Button($Root, [string]$Name) {
    $button = Find-Element $Root ([Windows.Automation.ControlType]::Button) $Name
    if ($null -eq $button) { throw "Button not found: $Name" }
    $button.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
function Test-Enabled([string]$Name) { (Find-Element $script:window ([Windows.Automation.ControlType]::Button) $Name).Current.IsEnabled }
function Get-Dialog {
    $script:window.FindFirst('Children', [Windows.Automation.PropertyCondition]::new($uia::ClassNameProperty, '#32770'))
}
function Open-Step([string]$Path) {
    Invoke-Button $script:window '打开 STEP'
    $dialog = Wait-For { Get-Dialog } 'file dialog'
    $null = Wait-For { [ViewerUi]::AcceptFile([IntPtr]$dialog.Current.NativeWindowHandle, $Path) } 'file name box'
    $null = Wait-For { -not (Get-Dialog) -or (Get-Status) -match '失败' } 'closed file dialog'
}
function Save-Picture([string]$Name) {
    Start-Sleep -Milliseconds 400 # One more frame.
    $path = Join-Path $Output $Name
    [ViewerUi]::Capture($script:process.MainWindowHandle, $path)
    $path
}
function Add-Case([string]$Name, [string]$Status, $Detail) {
    $state.cases.Add([ordered]@{ name = $Name; status = $Status; detail = $Detail }); Save-State
    Write-Output "${Name}: $Status"
}
function Assert-True($Value, [string]$Message) { if (-not $Value) { throw $Message } }
$boxText = '24 个顶点 · 12 个三角形'

$process = $null
$saved = $env:DOTNET_ROOT
try {
    if ($DotnetRoot) { $env:DOTNET_ROOT = $DotnetRoot }
    $inputs = Join-Path $Output '输入 入力'
    $null = New-Item -ItemType Directory -Path $inputs
    $good = Join-Path $inputs '盒体 箱.step'; Copy-Item -LiteralPath $StepFile -Destination $good
    $bad = Join-Path $inputs '无效.step'; [IO.File]::WriteAllText($bad, "This is not a STEP file.`n")
    $long = Join-Path $inputs '许多盒体.step'; [ViewerUi]::Repeat($StepFile, $long, $Copies)
    $process = Start-Process -FilePath $Viewer -WorkingDirectory $Output -PassThru
    $null = $process.Handle # Keeps the exit code readable.
    $end = [DateTime]::UtcNow.AddSeconds(60)
    while ($process.MainWindowHandle -eq 0) {
        if ($process.HasExited -or [DateTime]::UtcNow -gt $end) { throw 'The viewer showed no window.' }
        Start-Sleep -Milliseconds 200; $process.Refresh()
    }
    $window = $uia::FromHandle($process.MainWindowHandle)
    # The window handle exists before WPF draws its content and the view its first frame (ui100-02 captured a blank white
    # window), so wait for the controls, then for the view background.
    $null = Wait-For { Find-Element $window ([Windows.Automation.ControlType]::Button) '示例盒体' } 'viewer controls'
    $emptyEnd = [DateTime]::UtcNow.AddSeconds(20)
    do { $empty = Save-Picture '00-empty.png'; $share = [ViewerUi]::ModelShare($empty) } while ($share -ge 0.001 -and [DateTime]::UtcNow -lt $emptyEnd)
    Assert-True ($share -lt 0.001) "The empty window shows $share of something other than the view background."

    Invoke-Button $window '示例盒体'
    $null = Wait-For { (Get-Status).StartsWith($boxText) } 'sample box'
    $box = Save-Picture '01-box.png'; $share = [ViewerUi]::ModelShare($box)
    Assert-True ($share -gt 0.05) "The sample box covers only $share of the view."
    Add-Case 'sample-box-render' 'passed' ([ordered]@{ status_text = Get-Status; model_share = $share })

    $end = [DateTime]::UtcNow.AddSeconds($IdleWaitSeconds)
    while ([ViewerUi]::IdleSeconds() -lt $IdleSeconds -and [DateTime]::UtcNow -lt $end) { Start-Sleep -Seconds 1 }
    if ([ViewerUi]::IdleSeconds() -ge $IdleSeconds) {
        [ViewerUi]::Gesture($process.MainWindowHandle, 220, 90, 0)
        $rotated = Save-Picture '02-rotated.png'; $change = [ViewerUi]::Changed($box, $rotated)
        Assert-True ($change -gt 0.02) "Dragging changed only $change of the view."
        Add-Case 'mouse-drag-rotation' 'passed' ([ordered]@{ changed_share = $change })
        [ViewerUi]::Gesture($process.MainWindowHandle, 0, 0, -6)
        $zoomed = Save-Picture '03-zoomed.png'; $small = [ViewerUi]::ModelShare($zoomed); $before = [ViewerUi]::ModelShare($rotated)
        Assert-True ($small -lt $before * 0.7) "Zooming out left $small of the view, from $before."
        Add-Case 'mouse-wheel-zoom' 'passed' ([ordered]@{ model_share_before = $before; model_share = $small })
        Invoke-Button $window '适合窗口'
        $fit = Save-Picture '04-fit.png'; $change = [ViewerUi]::Changed($rotated, $fit)
        Assert-True ($change -lt 0.005) "Fitting differs from the fitted view before the zoom by $change."
        Add-Case 'fit-to-window' 'passed' ([ordered]@{ difference_from_fitted_view = $change })
    } else {
        foreach ($name in 'mouse-drag-rotation','mouse-wheel-zoom','fit-to-window') { Add-Case $name 'not_run' 'Mouse or keyboard was in use.' }
    }

    Open-Step $good
    $null = Wait-For { $window.Current.Name -eq 'OCCT · 盒体 箱.step' -and (Get-Status).StartsWith($boxText) } 'Unicode STEP file'
    $opened = Save-Picture '05-unicode-step.png'; $share = [ViewerUi]::ModelShare($opened)
    Assert-True ($share -gt 0.05) "The opened box covers only $share of the view."
    Add-Case 'unicode-step-open' 'passed' ([ordered]@{ title = $window.Current.Name; status_text = Get-Status; model_share = $share })

    Open-Step $bad
    $dialog = Wait-For { if ((Get-Status) -eq '模型加载失败。') { Get-Dialog } } 'error message'
    $text = Wait-For { [ViewerUi]::Dismiss([IntPtr]$dialog.Current.NativeWindowHandle) } 'complete error message'
    $null = Wait-For { -not (Get-Dialog) -and (Test-Enabled '打开 STEP') } 'dismissed error message'
    $after = Save-Picture '06-after-invalid-step.png'; $change = [ViewerUi]::Changed($opened, $after)
    Assert-True ($change -lt 0.005) "The failed load changed $change of the view."
    Add-Case 'invalid-step-error-keeps-model' 'passed' ([ordered]@{ message = $text; changed_share = $change })

    Open-Step $long
    $null = Wait-For { Test-Enabled '取消' } 'running load'
    $loading = Get-Status
    Assert-True (-not (Test-Enabled '打开 STEP')) 'Opening stays possible while a file loads.'
    Invoke-Button $window '取消'
    $null = Wait-For { (Get-Status) -eq '已取消。' } 'cancelled load' 600
    Assert-True ((Test-Enabled '打开 STEP') -and -not (Test-Enabled '取消')) 'The buttons were not restored.'
    $after = Save-Picture '07-cancelled.png'; $change = [ViewerUi]::Changed($opened, $after)
    Assert-True ($change -lt 0.005) "The cancelled load changed $change of the view."
    Add-Case 'cancel-long-load' 'passed' ([ordered]@{ loading_text = $loading; changed_share = $change })
    Invoke-Button $window '示例盒体'
    $null = Wait-For { $window.Current.Name -eq 'OCCT · 示例盒体' -and (Get-Status).StartsWith($boxText) } 'box after the cancelled load'
    Add-Case 'load-after-cancel' 'passed' ([ordered]@{ status_text = Get-Status })

    Open-Step $long
    $null = Wait-For { Test-Enabled '取消' } 'second running load'
    $window.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).Close()
    Assert-True ($process.WaitForExit(600000)) 'The viewer did not end after its window was closed while loading.'
    Assert-True ($process.ExitCode -eq 0) "The viewer ended with exit code $($process.ExitCode)."
    Add-Case 'close-while-loading' 'passed' ([ordered]@{ exit_code = $process.ExitCode })
    $state.status = if ($state.cases | Where-Object { $_.status -ne 'passed' }) { 'partial' } else { 'passed_automated_local_ui' }
} catch {
    $state.status = 'failed'; $state.error = "$_"; $state.position = $_.InvocationInfo.PositionMessage
    if ($process -and -not $process.HasExited) { try { $null = Save-Picture 'failure.png' } catch { } }
    throw
} finally {
    if ($process -and -not $process.HasExited) { $process.Kill() }
    $env:DOTNET_ROOT = $saved
    $state.finished_at = [DateTime]::UtcNow.ToString('o')
    Save-State
}
