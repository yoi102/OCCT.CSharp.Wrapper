using System;

namespace OCCT;

// D190: the helpers of Poly_MakeLoops2D and Poly_MakeLoops3D as delegates (native/common/PolyEvaluatorCallbacks.hxx).
// They are called by Poly_MakeLoops.Perform only, on its thread. Returning false tells OCCT that there is no
// direction; it then takes the first way it finds. The direction need not be a unit vector, but not zero.

/// <summary>The direction in which a link is travelled at one of its ends, for PolyLoops2DHelper.</summary>
/// <param name="fromNode">The node the link is left from; OCCT may travel it either way.</param>
/// <param name="toNode">The node the link leads to.</param>
/// <param name="atEnd">True for the direction at toNode, false at fromNode. They are the same for a straight link.</param>
public delegate bool PolyLoopsTangent2d(int fromNode, int toNode, bool atEnd, out double x, out double y);

/// <summary>The direction in which a link is travelled at one of its ends, for PolyLoops3DHelper.</summary>
/// <param name="fromNode">The node the link is left from; OCCT may travel it either way.</param>
/// <param name="toNode">The node the link leads to.</param>
/// <param name="atEnd">True for the direction at toNode, false at fromNode. They are the same for a straight link.</param>
public delegate bool PolyLoopsTangent3d(int fromNode, int toNode, bool atEnd, out double x, out double y, out double z);

/// <summary>The normal to the surface at a node, for PolyLoops3DHelper.</summary>
public delegate bool PolyLoopsNormal3d(int node, out double x, out double y, out double z);

internal static class PolyEvaluators
{
    internal static ulong Add(PolyLoopsTangent2d tangent)
    {
        if (tangent is null) throw new ArgumentNullException(nameof(tangent));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            bool done = tangent((int)call.Parameters[0], (int)call.Parameters[1], call.Order == 1, out double x, out double y);
            Span<double> result = call.Result;
            result[0] = x;
            result[1] = y;
            call.ErrorCode = done ? 0 : 1;
        });
    }

    internal static ulong Add(PolyLoopsTangent3d tangent, PolyLoopsNormal3d normal)
    {
        if (tangent is null) throw new ArgumentNullException(nameof(tangent));
        if (normal is null) throw new ArgumentNullException(nameof(normal));
        return EvaluatorTable.Add((ref EvaluatorCall call) =>
        {
            double x, y, z;
            bool done = call.Order == 2 ? normal((int)call.Parameters[0], out x, out y, out z) :
                tangent((int)call.Parameters[0], (int)call.Parameters[1], call.Order == 1, out x, out y, out z);
            Span<double> result = call.Result;
            result[0] = x;
            result[1] = y;
            result[2] = z;
            call.ErrorCode = done ? 0 : 1;
        });
    }
}
