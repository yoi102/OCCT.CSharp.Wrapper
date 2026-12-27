internal static class Require
{
    internal static void True(bool actual, string message)
    {
        if (!actual) throw new InvalidOperationException(message);
    }
    internal static void Near(double expected, double actual, double tolerance = 1e-9)
    {
        if (!double.IsFinite(actual) || Math.Abs(expected - actual) > tolerance)
            throw new InvalidOperationException($"Expected {expected:R} +/- {tolerance:R}; actual {actual:R}.");
    }
    internal static void Throws<T>(Action action) where T : Exception
    {
        try { action(); }
        catch (T) { return; }
        throw new InvalidOperationException($"Expected {typeof(T).Name}.");
    }
}
