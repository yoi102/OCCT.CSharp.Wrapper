using OCCT.Diagnostics;

namespace ContractFixture;

// Only read this assembly with PEReader. Its fictional native library is never
// present and must not be loaded or invoked by the metadata fixture.
public sealed class BindingFixture
{
    [BindingMember("b_0000000000000000000000000000000000000000000000000000000000000000")]
    public long Direct(string text, ref long value) => Imports.Call(text, ref value);

    [BindingMember("b_1111111111111111111111111111111111111111111111111111111111111111")]
    public BindingFixture(string text) : this(Construct(text)) { }

    private BindingFixture(long value) { Value = value; }
    public long Value { get; }

    // SWIG can also apply the constructor attribute to its private helper.
    [BindingMember("b_1111111111111111111111111111111111111111111111111111111111111111")]
    private static long Construct(string text)
    {
        long value = 0;
        return Imports.Call(text, ref value);
    }

    [BindingMember("b_2222222222222222222222222222222222222222222222222222222222222222")]
    public long NoNativeCall(int value) => value switch { 0 => 3, 1 => 5, 2 => 7, 3 => 11, 4 => 13, _ => 0 };

    private delegate long NativeCall(string text, ref long value);

    [BindingMember("b_3333333333333333333333333333333333333333333333333333333333333333")]
    public object FunctionReferenceOnly() => (NativeCall)Imports.Call;
}
