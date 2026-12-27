using System.Runtime.CompilerServices;
using OCCT;

internal static class FoundationCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("gp-point-vector-coordinates-and-operations", Coordinates);
        yield return ("gp-disposed-receiver-and-cross-module-arguments", DisposedValues);
        yield return ("gp-native-exception-and-recovery", ExceptionRecovery);
        yield return ("ten-thousand-gp-value-lifetimes-and-gc", LifetimeLoop);
    }

    private static void Coordinates()
    {
        using var point = new gp_Pnt(1, 2, 3);
        using var vector = new gp_Vec(10, 20, 30);
        Require.Near(1, point.X()); Require.Near(2, point.Y()); Require.Near(3, point.Z());
        Require.Near(10, vector.X()); Require.Near(20, vector.Y()); Require.Near(30, vector.Z());
        using var moved = point.Translated(vector);
        Require.Near(11, moved.X()); Require.Near(22, moved.Y()); Require.Near(33, moved.Z());
        Require.Near(Math.Sqrt(1400), point.Distance(moved));
        Require.Near(1, point.X()); // Translated returns a value and leaves its receiver unchanged.
        point.Dispose(); vector.Dispose();
        moved.SetX(17);
        Require.Near(17, moved.X()); Require.Near(22, moved.Y()); Require.Near(33, moved.Z());
    }

    private static void DisposedValues()
    {
        using var point = new gp_Pnt(1, 2, 3);
        using var livePoint = new gp_Pnt(4, 5, 6);
        using var vector = new gp_Vec(1, 0, 0);
        using var direction = new gp_Dir(1, 0, 0);
        using var line = Handle_Geom_Line.Create(livePoint, direction);
        point.Dispose(); point.Dispose(); vector.Dispose(); vector.Dispose();
        Require.Throws<ObjectDisposedException>(() => point.X());
        Require.Throws<ObjectDisposedException>(() => point.SetX(5));
        Require.Throws<ObjectDisposedException>(() => vector.Magnitude());
        Require.Throws<ObjectDisposedException>(() => { using var moved = livePoint.Translated(vector); });
        Require.Throws<ObjectDisposedException>(() => livePoint.Distance(point));
        Require.Throws<ObjectDisposedException>(() => { using var between = new gp_Vec(point, livePoint); });
        Require.Throws<ObjectDisposedException>(() => line.SetLocation(point));
        using var valid = line.Value(0);
        Require.Near(4, valid.X()); Require.Near(5, valid.Y()); Require.Near(6, valid.Z());
    }

    private static void ExceptionRecovery()
    {
        using var point = new gp_Pnt(1, 2, 3);
        using var vector = new gp_Vec(10, 20, 30);
        Require.Throws<ArgumentOutOfRangeException>(() => point.Coord(0));
        Require.Throws<ArgumentOutOfRangeException>(() => vector.Coord(4));
        Require.Near(1, point.Coord(1)); Require.Near(30, vector.Coord(3));
        using var valid = point.Translated(vector);
        Require.Near(11, valid.X());
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference AbandonPoint() => new(new gp_Pnt(1, 2, 3));

    private static void LifetimeLoop()
    {
        for (int index = 0; index < 10_000; ++index)
        {
            using var point = new gp_Pnt(index, 2, 3);
            using var vector = new gp_Vec(1, 2, 3);
            using var result = point.Translated(vector);
            point.Dispose(); vector.Dispose();
            Require.Near(index + 1, result.X()); Require.Near(4, result.Y()); Require.Near(6, result.Z());
        }
        WeakReference abandoned = AbandonPoint();
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        Require.True(!abandoned.IsAlive, "Value proxy must be collectible after its last managed owner is lost.");
        // Process/managed statistics are recorded by the runner, separately from native leak evidence.
    }
}
