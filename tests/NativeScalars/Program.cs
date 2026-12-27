using ScalarChecks;

static void Equal<T>(T expected, T actual) where T : IEquatable<T>
{
    if (!expected.Equals(actual)) throw new InvalidOperationException($"Expected {expected}, got {actual}");
}
static void OutOfRange(Action action)
{
    try { action(); }
    catch (ArgumentOutOfRangeException) { return; }
    throw new InvalidOperationException("Expected native-width range rejection.");
}
Equal(OperatingSystem.IsWindows() ? 32 : 64, ScalarFixture.NativeLongBits());
Equal(-17L, ScalarFixture.EchoLong(-17));
Equal(19UL, ScalarFixture.EchoUnsignedLong(19));
Equal(-21L, ScalarFixture.ReadLong(-21));
long signed = 1;
ulong unsigned = 2;
ScalarFixture.ChangeLong(ref signed);
ScalarFixture.ChangeUnsignedLong(ref unsigned);
Equal(-17L, signed);
Equal(19UL, unsigned);
bool thrown = false;
try { ScalarFixture.ChangeThenThrow(ref signed); }
catch (ApplicationException error) when (error.Message.Contains("scalar mutation")) { thrown = true; }
if (!thrown) throw new InvalidOperationException("Expected translated native exception.");
Equal(-23L, signed);
if (OperatingSystem.IsWindows())
{
    OutOfRange(() => ScalarFixture.EchoLong((long)int.MaxValue + 1));
    OutOfRange(() => ScalarFixture.ReadLong((long)int.MinValue - 1));
    OutOfRange(() => ScalarFixture.EchoUnsignedLong((ulong)uint.MaxValue + 1));
    signed = long.MaxValue;
    OutOfRange(() => ScalarFixture.ChangeLong(ref signed));
    Equal(long.MaxValue, signed);
}
else
{
    Equal(long.MinValue, ScalarFixture.EchoLong(long.MinValue));
    Equal(long.MaxValue, ScalarFixture.ReadLong(long.MaxValue));
    Equal(ulong.MaxValue, ScalarFixture.EchoUnsignedLong(ulong.MaxValue));
}
Equal(7L, ScalarFixture.EchoLong(7));
Console.WriteLine("Native long scalar checks passed for this host only.");
