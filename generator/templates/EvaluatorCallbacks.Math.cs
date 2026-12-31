using System;

namespace OCCT;

// D187: OCCT's abstract math function classes as delegates (native/common/MathEvaluatorCallbacks.hxx).
// Every delegate runs during the OCCT call only, on its thread; the spans must not be kept.
// Returning false tells OCCT that the function cannot be evaluated at x.

/// <summary>A real function of one variable, for math_BrentMinimum, math_FunctionRoot and the other
/// algorithms that take math_Function.</summary>
public delegate bool MathFunctionValue(double x, out double value);

/// <summary>A real function of one variable and its derivative, for math_FunctionWithDerivative
/// (math_NewtonFunctionRoot, math_FunctionRoots, math_FunctionAllRoots). Both are always asked for.</summary>
public delegate bool MathFunctionValueAndDerivative(double x, out double value, out double derivative);

/// <summary>A real function of several variables, for math_MultipleVarFunction (math_Powell, math_PSO).</summary>
public delegate bool MathMultipleVarValue(ReadOnlySpan<double> x, out double value);

/// <summary>A real function of several variables and its gradient, for math_MultipleVarFunctionWithGradient (math_BFGS).</summary>
/// <param name="gradient">One element per variable, or empty when OCCT asks only for the value.</param>
public delegate bool MathMultipleVarGradient(ReadOnlySpan<double> x, out double value, Span<double> gradient);

/// <summary>A real function of several variables with its gradient and Hessian, for
/// math_MultipleVarFunctionWithHessian (math_NewtonMinimum).</summary>
/// <param name="gradient">One element per variable, or empty when OCCT asks only for the value.</param>
/// <param name="hessian">The n × n matrix by rows, or empty when OCCT does not ask for it.</param>
public delegate bool MathMultipleVarHessian(ReadOnlySpan<double> x, out double value, Span<double> gradient, Span<double> hessian);

/// <summary>A system of equations, for math_FunctionSet.</summary>
/// <param name="values">One element per equation.</param>
public delegate bool MathEquations(ReadOnlySpan<double> x, Span<double> values);

/// <summary>A system of equations with its derivatives, for math_FunctionSetWithDerivatives (math_FunctionSetRoot).</summary>
/// <param name="values">One element per equation, or empty when OCCT asks only for the derivatives.</param>
/// <param name="derivatives">The equations × variables matrix by rows (row i holds the derivatives of equation i),
/// or empty when OCCT asks only for the values.</param>
public delegate bool MathEquationsWithDerivatives(ReadOnlySpan<double> x, Span<double> values, Span<double> derivatives);

internal static class MathEvaluators
{
    internal static ulong Add(MathFunctionValue function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            bool done = function(call.Parameters[0], out double value);
            call.Result[0] = value;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(MathFunctionValueAndDerivative function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            bool done = function(call.Parameters[0], out double value, out double derivative);
            Span<double> result = call.Result;
            result[0] = value;
            result[1] = derivative;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(MathMultipleVarValue function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            bool done = function(call.Parameters, out double value);
            call.Result[0] = value;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(MathMultipleVarGradient function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            Span<double> result = call.Result;
            int count = call.Parameters.Length;
            bool done = function(call.Parameters, out double value, call.Order >= 1 ? result.Slice(1, count) : default);
            result[0] = value;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(MathMultipleVarHessian function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            Span<double> result = call.Result;
            int count = call.Parameters.Length;
            bool done = function(call.Parameters, out double value, call.Order >= 1 ? result.Slice(1, count) : default,
                                 call.Order >= 2 ? result.Slice(1 + count, count * count) : default);
            result[0] = value;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(MathEquations function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
            call.ErrorCode = function(call.Parameters, call.Result) ? 0 : 1);
    }

    internal static ulong Add(MathEquationsWithDerivatives function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            // Order 1: values; 2: derivatives; 3: values, then derivatives (equations × variables).
            Span<double> result = call.Result;
            int variables = call.Parameters.Length;
            int equations = call.Order == 3 ? result.Length / (1 + variables) : call.Order == 2 ? result.Length / variables : result.Length;
            Span<double> values = (call.Order & 1) != 0 ? result.Slice(0, equations) : default;
            Span<double> derivatives = (call.Order & 2) != 0 ? result.Slice((call.Order & 1) != 0 ? equations : 0) : default;
            call.ErrorCode = function(call.Parameters, values, derivatives) ? 0 : 1;
        });
    }
}
