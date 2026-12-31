using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using OCCT;

internal static class Program
{
    private static int Main(string[] args)
    {
        if (args.Length == 4 && args[0] == "--expect-deployment-error")
            return ExpectDeploymentError(args[1], args[2], args[3]);
        if (args.Length != 2)
        {
            Console.Error.WriteLine("Usage: NetFramework.Consumer <report.json> <work-dir>");
            return 2;
        }
        string reportPath = Path.GetFullPath(args[0]);
        string workDir = Path.GetFullPath(args[1]);
        if (File.Exists(reportPath)) throw new IOException("Use a new report path: " + reportPath);
        Directory.CreateDirectory(Path.GetDirectoryName(reportPath)!);
        Directory.CreateDirectory(workDir);

        var results = new List<(string Name, string Status, string Detail)>();
        bool allPassed = true;
        void RunCase(string name, Func<string> action)
        {
            try
            {
                string detail = action();
                results.Add((name, "passed", detail));
                Console.WriteLine("PASS " + name + ": " + detail);
            }
            catch (Exception error)
            {
                allPassed = false;
                results.Add((name, "failed", error.ToString()));
                Console.Error.WriteLine("FAIL " + name + ": " + error);
            }
        }

        RunCase("runtime-initialize", () =>
        {
            OcctRuntime.Initialize();
            if (!OcctRuntime.IsInitialized || string.IsNullOrEmpty(OcctRuntime.AbiFingerprint))
                throw new InvalidOperationException("OcctRuntime did not initialize.");
            return "abi=" + OcctRuntime.AbiFingerprint;
        });

        RunCase("all-bridge-abis", () =>
        {
            string manifestsDir = Path.Combine(AppContext.BaseDirectory, "occt", "manifests");
            var checkedModules = new List<string>();
            foreach (string file in Directory.GetFiles(manifestsDir, "*.json").OrderBy(f => f, StringComparer.Ordinal))
            {
                string text = File.ReadAllText(file, Encoding.UTF8);
                if (!text.Contains("\"kind\": \"bridge\""))
                    continue;
                string module = Path.GetFileNameWithoutExtension(file);
                string dllPath = Path.Combine(AppContext.BaseDirectory, $"OCCT.Wrapper.{module}.dll");
                Assembly assembly = Assembly.LoadFrom(dllPath);
                Type proxy = assembly.GetType("OCCT.OCCT" + module, throwOnError: true)!;
                MethodInfo method = proxy.GetMethod("OcctWrapperAbiFingerprint", BindingFlags.Public | BindingFlags.Static, null, Type.EmptyTypes, null)
                    ?? throw new InvalidOperationException("Missing OcctWrapperAbiFingerprint on " + module);
                string fp = (string)(method.Invoke(null, null) ?? throw new InvalidOperationException("Null ABI on " + module));
                OcctRuntime.CheckModuleAbi(module, fp);
                checkedModules.Add(module);
            }
            if (checkedModules.Count < 24)
                throw new InvalidOperationException($"Expected >= 24 native bridges, checked {checkedModules.Count}.");
            return $"checked={checkedModules.Count}";
        });

        RunCase("brep-modeling-and-mesh", () =>
        {
            using var p1 = new gp_Pnt(1.0, 2.0, 3.0);
            using var p2 = new gp_Pnt(4.0, 6.0, 3.0);
            double dist = p1.Distance(p2);
            if (Math.Abs(dist - 5.0) > 1e-12) throw new InvalidOperationException("Unexpected distance: " + dist);
            using var maker = new BRepPrimAPI_MakeBox(10.0, 20.0, 30.0);
            using TopoDS_Shape shape = maker.Shape();
            using var props = new GProp_GProps();
            BRepGProp.VolumeProperties(shape, props, true, false, false);
            double vol = props.Mass();
            if (Math.Abs(vol - 6000.0) > 1e-6) throw new InvalidOperationException("Unexpected box volume: " + vol);
            using var mesh = Handle_BRepMesh_IncrementalMesh.Create(shape, 0.5);
            if (!mesh.IsDone()) throw new InvalidOperationException("BRepMesh_IncrementalMesh failed.");
            return $"dist={dist.ToString(CultureInfo.InvariantCulture)}, volume={vol.ToString(CultureInfo.InvariantCulture)}";
        });

        RunCase("scoped-callback-scope", () =>
        {
            using var reg = ShapeUpgradeCallbacks.CreateCurve3d(_ => { });
            int r = ScopedCallbackScope.Invoke(() => 42, reg);
            if (r != 42) throw new InvalidOperationException("Unexpected scoped callback return: " + r);
            return "scoped_invoke_ok=true";
        });

        RunCase("utf8-cstrings-and-strings", () =>
        {
            const string sample = "汉字 日本語 🚀";
            using var ext = TCollection_ExtendedString.FromUtf8(sample);
            if (ext.ToUtf8() != sample)
                throw new InvalidOperationException("UTF-8 round-trip mismatch: " + ext.ToUtf8());
            using var ascii = TCollection_AsciiString.FromAscii("NetFx-48-OK");
            if (ascii.ToAscii() != "NetFx-48-OK")
                throw new InvalidOperationException("ASCII round-trip mismatch: " + ascii.ToAscii());
            // Exercise const char* P/Invoke marshaling (EncodeNullTerminated without LPUTF8Str).
            using var format = new TCollection_ExtendedString("BinOcaf");
            using var doc = Handle_TDocStd_Document.Create(format);
            if (!doc.IsKind("TDocStd_Document") || !doc.IsKind("Standard_Transient") || doc.IsKind("NoSuchType_汉字"))
                throw new InvalidOperationException("const char* IsKind check failed.");
            bool rejectedNul = false;
            try { doc.IsKind("bad\0name"); } catch (ArgumentException) { rejectedNul = true; }
            if (!rejectedNul) throw new InvalidOperationException("Embedded NUL in const char* was not rejected.");
            return "utf8_ok=true, cstring_ok=true";
        });

        RunCase("step-unicode-roundtrip", () =>
        {
            string stepDir = Path.Combine(workDir, "中文 日本語 step");
            Directory.CreateDirectory(stepDir);
            string stepFile = Path.Combine(stepDir, "零件 box.step");
            using (var maker = new BRepPrimAPI_MakeBox(10.0, 20.0, 30.0))
            using (TopoDS_Shape box = maker.Shape())
            using (var writer = new STEPControl_Writer())
            {
                if (writer.Transfer(box, STEPControl_StepModelType.STEPControl_AsIs, true) != IFSelect_ReturnStatus.IFSelect_RetDone)
                    throw new InvalidOperationException("STEPControl_Writer.Transfer failed.");
                if (writer.Write(stepFile) != IFSelect_ReturnStatus.IFSelect_RetDone)
                    throw new InvalidOperationException("STEPControl_Writer.Write failed.");
            }
            if (!File.Exists(stepFile) || new FileInfo(stepFile).Length == 0)
                throw new InvalidOperationException("STEP file was not written.");
            using (var reader = new STEPControl_Reader())
            {
                if (reader.ReadFile(stepFile) != IFSelect_ReturnStatus.IFSelect_RetDone)
                    throw new InvalidOperationException("STEPControl_Reader.ReadFile failed.");
                reader.TransferRoots();
                using TopoDS_Shape loaded = reader.OneShape();
                using var props = new GProp_GProps();
                BRepGProp.VolumeProperties(loaded, props, true, false, false);
                if (Math.Abs(props.Mass() - 6000.0) > 1e-3)
                    throw new InvalidOperationException("Reloaded STEP volume mismatch: " + props.Mass());
            }
            return "step_bytes=" + new FileInfo(stepFile).Length;
        });

        RunCase("evaluator-callbacks-span", () =>
        {
            int gradients = 0;
            using var evaluator = new MathMultipleVarFunctionWithGradientEvaluator(2,
                (ReadOnlySpan<double> x, out double value, Span<double> gradient) =>
                {
                    double dx = x[0] - 1.0, dy = x[1] + 0.5;
                    value = dx * dx + 2.0 * dy * dy + 3.0;
                    if (!gradient.IsEmpty)
                    {
                        gradients++;
                        gradient[0] = 2.0 * dx;
                        gradient[1] = 4.0 * dy;
                    }
                    return true;
                });
            using var start = new math_VectorBase_double_(1, 2, 0.0);
            using var bfgs = new math_BFGS(2, 1e-12, 200);
            bfgs.Perform(evaluator, start);
            if (!bfgs.IsDone() || Math.Abs(bfgs.Minimum() - 3.0) > 1e-8 || gradients == 0)
                throw new InvalidOperationException($"BFGS failed: done={bfgs.IsDone()}, min={bfgs.Minimum()}, grads={gradients}");
            return $"min={bfgs.Minimum().ToString("G12", CultureInfo.InvariantCulture)}, grads={gradients}";
        });

        RunCase("native-exception-utf8-translation", () =>
        {
            Exception? caught = null;
            try
            {
                using var bad = new gp_Dir(0.0, 0.0, 0.0);
            }
            catch (Exception ex)
            {
                caught = ex;
            }
            if (caught is null)
                throw new InvalidOperationException("Expected native exception from gp_Dir(0, 0, 0).");
            string? nativeType = caught.Data["OCCT.Native.Type"] as string;
            bool isStdFailure = caught.Data["OCCT.Native.StandardFailure"] is true;
            if (string.IsNullOrEmpty(nativeType) || !isStdFailure)
                throw new InvalidOperationException($"Missing native exception metadata: managed={caught.GetType().Name}, msg={caught.Message}, type={nativeType}, std={isStdFailure}");
            return $"managed={caught.GetType().Name}, nativeType={nativeType}";
        });

        RunCase("dispose-and-post-dispose-guard", () =>
        {
            var pt = new gp_Pnt(1, 2, 3);
            pt.Dispose();
            pt.Dispose(); // idempotent
            bool threw = false;
            try { _ = pt.X(); } catch (ObjectDisposedException) { threw = true; }
            if (!threw) throw new InvalidOperationException("Post-dispose call did not throw ObjectDisposedException.");
            return "idempotent=true, post_dispose_guarded=true";
        });

        RunCase("loaded-native-modules", () =>
        {
            string appRoot = Path.GetFullPath(AppContext.BaseDirectory).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            string nativeRoot = Path.Combine(appRoot, "occt", "native") + Path.DirectorySeparatorChar;
            var leakedRoot = Directory.EnumerateFiles(appRoot)
                .Select(Path.GetFileName)
                .Where(n => n is not null && (n.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase) || n.StartsWith("TK", StringComparison.OrdinalIgnoreCase)))
                .ToArray();
            if (leakedRoot.Length > 0)
                throw new InvalidOperationException("Native OCCT DLLs leaked into app root instead of occt/native/: " + string.Join(", ", leakedRoot));
            var loadedBridges = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var outside = new List<string>();
            int totalOcct = 0;
            foreach (ProcessModule mod in Process.GetCurrentProcess().Modules)
            {
                string full = Path.GetFullPath(mod.FileName);
                string name = Path.GetFileName(full);
                bool isNativeOcct = name.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase)
                    || name.StartsWith("TK", StringComparison.OrdinalIgnoreCase);
                bool isManagedOcct = !isNativeOcct && name.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase);
                if (!isNativeOcct && !isManagedOcct) continue;
                totalOcct++;
                if (isNativeOcct)
                {
                    if (!full.StartsWith(nativeRoot, StringComparison.OrdinalIgnoreCase))
                        outside.Add(full);
                }
                else if (!full.StartsWith(appRoot, StringComparison.OrdinalIgnoreCase))
                {
                    outside.Add(full);
                }
                if (name.EndsWith(".Native.dll", StringComparison.OrdinalIgnoreCase))
                    loadedBridges.Add(name);
            }
            if (outside.Count > 0)
                throw new InvalidOperationException("Loaded OCCT module outside expected directory (native->occt/native/, managed->appRoot): " + string.Join("; ", outside));
            if (loadedBridges.Count < 24)
                throw new InvalidOperationException($"Expected >= 24 loaded native bridges, saw {loadedBridges.Count}.");
            return $"occt_modules={totalOcct}, bridges={loadedBridges.Count}, native_dir=occt/native";
        });

        string loadedJsonPath = Path.Combine(workDir, "loaded-native-modules.json");
        WriteLoadedModulesReport(loadedJsonPath);
        WriteResultsReport(reportPath, allPassed, results);
        return allPassed ? 0 : 1;
    }

    private static int ExpectDeploymentError(string reportPath, string expectedType, string expectedFragment)
    {
        reportPath = Path.GetFullPath(reportPath);
        if (File.Exists(reportPath)) throw new IOException("Use a new negative-case report path.");
        Directory.CreateDirectory(Path.GetDirectoryName(reportPath)!);
        Exception? actual = null;
        try { OcctRuntime.Initialize(); }
        catch (Exception error) { actual = error; }
        bool passed = actual is not null
            && actual.GetType().Name == expectedType
            && actual.Message.IndexOf(expectedFragment, StringComparison.Ordinal) >= 0
            && !OcctRuntime.IsInitialized;
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"status\": {(passed ? "\"passed\"" : "\"failed\"")},");
        sb.AppendLine($"  \"framework\": {JsonStr(RuntimeInformation.FrameworkDescription)},");
        sb.AppendLine($"  \"expected_type\": {JsonStr(expectedType)},");
        sb.AppendLine($"  \"expected_message_fragment\": {JsonStr(expectedFragment)},");
        sb.AppendLine($"  \"actual_error\": {JsonStr(actual?.ToString() ?? "")}");
        sb.AppendLine("}");
        File.WriteAllText(reportPath, sb.ToString(), Encoding.UTF8);
        return passed ? 0 : 1;
    }

    private static void WriteLoadedModulesReport(string path)
    {
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine("  \"status\": \"passed\",");
        sb.AppendLine("  \"modules\": [");
        var entries = new List<string>();
        foreach (ProcessModule mod in Process.GetCurrentProcess().Modules)
        {
            string full = Path.GetFullPath(mod.FileName);
            string name = Path.GetFileName(full);
            if (!name.StartsWith("OCCT.Wrapper.", StringComparison.OrdinalIgnoreCase) && !name.StartsWith("TK", StringComparison.OrdinalIgnoreCase))
                continue;
            using FileStream stream = File.OpenRead(full);
            using SHA256 sha = SHA256.Create();
            string hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
            entries.Add($"    {{\"file\": {JsonStr(name)}, \"path\": {JsonStr(full)}, \"sha256\": {JsonStr(hash)}}}");
        }
        sb.AppendLine(string.Join(",\n", entries));
        sb.AppendLine("  ]");
        sb.AppendLine("}");
        File.WriteAllText(path, sb.ToString(), Encoding.UTF8);
    }

    private static void WriteResultsReport(string path, bool passed, List<(string Name, string Status, string Detail)> results)
    {
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"status\": {(passed ? "\"passed\"" : "\"failed\"")},");
        sb.AppendLine($"  \"framework\": {JsonStr(RuntimeInformation.FrameworkDescription)},");
        sb.AppendLine($"  \"process_architecture\": {JsonStr(RuntimeInformation.ProcessArchitecture.ToString())},");
        sb.AppendLine($"  \"is_64bit\": {(Environment.Is64BitProcess ? "true" : "false")},");
        sb.AppendLine("  \"results\": [");
        for (int i = 0; i < results.Count; i++)
        {
            var r = results[i];
            string comma = i + 1 < results.Count ? "," : "";
            sb.AppendLine($"    {{\"name\": {JsonStr(r.Name)}, \"status\": {JsonStr(r.Status)}, \"detail\": {JsonStr(r.Detail)}}}{comma}");
        }
        sb.AppendLine("  ]");
        sb.AppendLine("}");
        File.WriteAllText(path, sb.ToString(), Encoding.UTF8);
    }

    private static string JsonStr(string value)
    {
        var sb = new StringBuilder(value.Length + 2);
        sb.Append('"');
        foreach (char c in value)
        {
            switch (c)
            {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\b': sb.Append("\\b"); break;
                case '\f': sb.Append("\\f"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                default:
                    if (c < 0x20) sb.AppendFormat(CultureInfo.InvariantCulture, "\\u{0:X4}", (int)c);
                    else sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
        return sb.ToString();
    }
}
