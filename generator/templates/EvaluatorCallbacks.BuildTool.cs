using System;

namespace OCCT;

/// <summary>The work of BVHBuildTool for one node of a BVH_BuildQueue (D190).</summary>
/// <remarks>BVH_BuildThread calls it on its own thread. An exception does not leave it: the text of the first one is
/// in BVHBuildTool.FirstFailure. Wait for the thread before disposing it, the queue or the tool.</remarks>
public delegate void BVHBuildStep(int node);

internal static class BuildToolEvaluators
{
    internal static ulong Add(BVHBuildStep step)
    {
        if (step is null) throw new ArgumentNullException(nameof(step));
        return EvaluatorTable.Add((ref EvaluatorCall call) => step((int)call.Parameters[0]));
    }
}
