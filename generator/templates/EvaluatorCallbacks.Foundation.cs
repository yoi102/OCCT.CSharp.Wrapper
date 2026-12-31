using System;
using System.Collections.Concurrent;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

namespace OCCT;

/// <summary>A real function of one parameter for BSplCLib.FunctionMultiply and FunctionReparameterise.</summary>
/// <param name="derivative">The order of the derivative to compute; 0 is the function itself.</param>
/// <param name="startEnd">The first and last parameter.</param>
/// <returns>Zero, or an OCCT error code.</returns>
/// <remarks>Called during the OCCT call only, on its thread; the spans must not be kept.</remarks>
public delegate int BSplCurveFunction(int derivative, ReadOnlySpan<double> startEnd, double parameter, out double result);

/// <summary>A real function of two parameters for BSplSLib.FunctionMultiply.</summary>
/// <param name="derivative">The order of the derivative to compute; 0 is the function itself.</param>
/// <returns>Zero, or an OCCT error code.</returns>
public delegate int BSplSurfaceFunction(int derivative, double u, double v, out double result);

// One evaluation: the layout of EvaluatorCall in native/common/EvaluatorCallbacks.hxx.
[StructLayout(LayoutKind.Sequential)]
internal struct EvaluatorCall
{
    private readonly nint startEnd, secondStartEnd, parameters, result;
    internal readonly double Constant;
    private readonly long resultCount;
    private readonly int parameterCount;
    internal readonly int Order, SecondOrder, Favor;
    internal int ErrorCode;
    private readonly int reserved;

    internal readonly ReadOnlySpan<double> StartEnd => Read(startEnd, 2);
    internal readonly ReadOnlySpan<double> SecondStartEnd => Read(secondStartEnd, 2);
    internal readonly ReadOnlySpan<double> Parameters => Read(parameters, parameterCount);
#if NETSTANDARD2_0
    internal readonly unsafe Span<double> Result => new((void*)result, checked((int)resultCount));
    private static unsafe ReadOnlySpan<double> Read(nint address, int count) =>
        address == 0 ? default : new ReadOnlySpan<double>((void*)address, count);
#else
    internal readonly Span<double> Result => MemoryMarshal.CreateSpan(ref At(result), checked((int)resultCount));

    private static ref double At(nint address) => ref Unsafe.AddByteOffset(ref Unsafe.NullRef<double>(), address);
    private static ReadOnlySpan<double> Read(nint address, int count) =>
        address == 0 ? default : MemoryMarshal.CreateReadOnlySpan(ref At(address), count);
#endif
}

internal delegate void EvaluatorTarget(ref EvaluatorCall call);

// The delegates behind the native evaluators, by key. An entry lives until its native evaluator is destroyed.
internal static class EvaluatorTable
{
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int DispatchEntry(ulong key, ref EvaluatorCall call, nint message, int messageSize);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void ReleaseEntry(ulong key);

    private static readonly ConcurrentDictionary<ulong, EvaluatorTarget> Targets = new();
    private static readonly DispatchEntry DispatchRoot = Call; // Rooted: native evaluators keep the two addresses.
    private static readonly ReleaseEntry ReleaseRoot = static key => Targets.TryRemove(key, out _);
    private static long last;

    internal static readonly ulong Dispatch = (ulong)Marshal.GetFunctionPointerForDelegate(DispatchRoot);
    internal static readonly ulong Release = (ulong)Marshal.GetFunctionPointerForDelegate(ReleaseRoot);

    internal static int Count => Targets.Count;

    internal static ulong Add(EvaluatorTarget target)
    {
        ulong key = unchecked((ulong)Interlocked.Increment(ref last));
        Targets[key] = target;
        return key;
    }

    internal static ulong Add(BSplCurveFunction function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return Add((ref EvaluatorCall call) =>
        {
            call.ErrorCode = function(call.Order, call.StartEnd, call.Parameters[0], out double result);
            call.Result[0] = result;
        });
    }

    internal static ulong Add(BSplSurfaceFunction function)
    {
        if (function is null) throw new ArgumentNullException(nameof(function));
        return Add((ref EvaluatorCall call) =>
        {
            call.ErrorCode = function(call.Order, call.Parameters[0], call.Parameters[1], out double result);
            call.Result[0] = result;
        });
    }

    private static int Call(ulong key, ref EvaluatorCall call, nint message, int messageSize)
    {
        try
        {
            if (!Targets.TryGetValue(key, out EvaluatorTarget? target)) throw new ObjectDisposedException("evaluator");
            target(ref call);
            return 0;
        }
        catch (Exception error)
        {
            // A managed exception must not cross the reverse P/Invoke; the native side throws with this text.
            try
            {
                string text = "The managed evaluator failed: " + error.GetType().FullName + ": " + error.Message;
                byte[] bytes = new byte[messageSize];
#if NETSTANDARD2_0
                char[] chars = text.ToCharArray();
                Encoding.UTF8.GetEncoder().Convert(chars, 0, chars.Length, bytes, 0, messageSize - 1, true, out _, out _, out _);
#else
                Encoding.UTF8.GetEncoder().Convert(text, bytes.AsSpan(0, messageSize - 1), true, out _, out _, out _);
#endif
                Marshal.Copy(bytes, 0, message, messageSize);
            }
            catch { /* The native side throws without the text. */ }
            return 1;
        }
    }
}
