using System.Runtime.InteropServices;

namespace ContractFixture;

public enum Kind : long
{
#if ALTER_CONSTANT
    Example = 2147483649L,
#else
    Example = 2147483648L,
#endif
}

[StructLayout(LayoutKind.Sequential, Pack = 8)]
public struct Point
{
    public double X;
    public double Y;
}

public interface IValue { long Value { get; } }

public class Value<T> : IValue where T : class, new()
{
    public virtual long ValueNumber { get; set; }
    long IValue.Value => ValueNumber;
    public T? Item { get; set; }
    public void Set(ref long value, int count = 2) { ValueNumber = value + count; }
    public class Nested { public const string Text = "fixture"; }
}

internal static class Imports
{
#if ALTER_MARSHAL
    [DllImport("OCCT.ContractFixture", EntryPoint = "call", CallingConvention = CallingConvention.Cdecl)]
    internal static extern long Call([MarshalAs(UnmanagedType.LPWStr)] string text, ref long value);
#else
    [DllImport("OCCT.ContractFixture", EntryPoint = "call", CallingConvention = CallingConvention.Cdecl)]
    internal static extern long Call([MarshalAs(UnmanagedType.LPUTF8Str)] string text, ref long value);
#endif
}
