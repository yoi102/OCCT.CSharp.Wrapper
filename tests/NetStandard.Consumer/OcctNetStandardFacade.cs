using System;
using System.Globalization;
using System.IO;
using OCCT;

namespace NetStandardConsumer;

/// <summary>Verifies consuming OCCT.Wrapper packages from a netstandard2.0 class library.</summary>
public static class OcctNetStandardFacade
{
    public static string RunSmoke(string workDirectory)
    {
        OcctRuntime.Initialize();
        Directory.CreateDirectory(workDirectory);

        using var maker = new BRepPrimAPI_MakeBox(10.0, 20.0, 30.0);
        using TopoDS_Shape box = maker.Shape();
        using var props = new GProp_GProps();
        BRepGProp.VolumeProperties(box, props, true, false, false);
        double volume = props.Mass();
        if (Math.Abs(volume - 6000.0) > 1e-6)
            throw new InvalidOperationException("Unexpected box volume: " + volume);

        int evals = 0;
        using var fn = new MathMultipleVarFunctionWithGradientEvaluator(2,
            (ReadOnlySpan<double> x, out double value, Span<double> gradient) =>
            {
                double dx = x[0] - 2.0, dy = x[1] + 1.0;
                value = dx * dx + dy * dy + 5.0;
                if (!gradient.IsEmpty)
                {
                    evals++;
                    gradient[0] = 2.0 * dx;
                    gradient[1] = 2.0 * dy;
                }
                return true;
            });
        using var start = new math_VectorBase_double_(1, 2, 0.0);
        using var bfgs = new math_BFGS(2, 1e-12, 200);
        bfgs.Perform(fn, start);
        if (!bfgs.IsDone() || Math.Abs(bfgs.Minimum() - 5.0) > 1e-8 || evals == 0)
            throw new InvalidOperationException("Evaluator callback failed inside netstandard2.0 library.");

        string stepPath = Path.Combine(workDirectory, "netstandard20-汉字.step");
        using (var writer = new STEPControl_Writer())
        {
            if (writer.Transfer(box, STEPControl_StepModelType.STEPControl_AsIs, true) != IFSelect_ReturnStatus.IFSelect_RetDone)
                throw new InvalidOperationException("STEP transfer failed.");
            if (writer.Write(stepPath) != IFSelect_ReturnStatus.IFSelect_RetDone)
                throw new InvalidOperationException("STEP write failed.");
        }
        if (!File.Exists(stepPath) || new FileInfo(stepPath).Length == 0)
            throw new InvalidOperationException("STEP output missing.");

        return string.Format(
            CultureInfo.InvariantCulture,
            "volume={0:F1};min={1:F6};evals={2};step={3}",
            volume,
            bfgs.Minimum(),
            evals,
            new FileInfo(stepPath).Length);
    }
}
