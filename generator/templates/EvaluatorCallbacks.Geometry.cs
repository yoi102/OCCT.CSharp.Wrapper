using System;

namespace OCCT;

/// <summary>The function approximated by AdvApprox_ApproxAFunction and AdvApprox_SimpleApprox.</summary>
/// <param name="startEnd">The first and last parameter of the interval.</param>
/// <param name="derivative">The order of the derivative to compute; 0 is the function itself.</param>
/// <param name="result">One value per dimension: the 1D, then the 2D, then the 3D subspaces.</param>
/// <returns>Zero, or an OCCT error code, which ends the approximation.</returns>
/// <remarks>Called during the OCCT call only, on its thread; the spans must not be kept.</remarks>
public delegate int AdvApproxFunction(ReadOnlySpan<double> startEnd, double parameter, int derivative, Span<double> result);

/// <summary>The function of two parameters approximated by AdvApp2Var_ApproxAFunc2Var, evaluated along an iso line.</summary>
/// <param name="favorIso">The constant parameter: 1 for U, 2 for V.</param>
/// <param name="constant">The value of the constant parameter.</param>
/// <param name="parameters">The N values of the other parameter.</param>
/// <param name="result">Dimension * N values, the dimensions of the first parameter first.</param>
/// <returns>Zero, or an OCCT error code, which ends the approximation.</returns>
/// <remarks>Called during the OCCT call only, on its thread; the spans must not be kept.</remarks>
public delegate int AdvApp2VarFunction(ReadOnlySpan<double> uStartEnd, ReadOnlySpan<double> vStartEnd, int favorIso, double constant,
                                       ReadOnlySpan<double> parameters, int uDerivative, int vDerivative, Span<double> result);

/// <summary>The curves fitted together by Approx_FitAndDivide, Approx_FitAndDivide2d and AppCont_LeastSquare (D190).</summary>
/// <param name="derivative">0 for the points at the parameter, 1 for their first derivatives.</param>
/// <param name="points3d">x, y, z of each 3D point (or derivative), one point after another.</param>
/// <param name="points2d">x, y of each 2D point (or derivative).</param>
/// <returns>False when the function cannot be evaluated there, or has no derivative.</returns>
/// <remarks>Called during the OCCT call only, on its thread; the spans must not be kept.</remarks>
public delegate bool AppContFunction(double parameter, int derivative, Span<double> points3d, Span<double> points2d);

internal static class GeometryEvaluators
{
    internal static ulong Add(AdvApproxFunction function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
            call.ErrorCode = function(call.StartEnd, call.Parameters[0], call.Order, call.Result));
    }

    internal static ulong Add(AdvApp2VarFunction function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
            call.ErrorCode = function(call.StartEnd, call.SecondStartEnd, call.Favor, call.Constant, call.Parameters, call.Order, call.SecondOrder, call.Result));
    }

    internal static ulong Add(AppContFunction function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            Span<double> result = call.Result;
            call.ErrorCode = function(call.Parameters[0], call.Order, result.Slice(0, call.SecondOrder), result.Slice(call.SecondOrder)) ? 0 : 1;
        });
    }
}
