namespace OCCT.Diagnostics;

/// <summary>Identifies a generated binding overload in build and test evidence.</summary>
/// <remarks>This ID describes the generated contract, not a runtime support guarantee.</remarks>
[System.ComponentModel.EditorBrowsable(System.ComponentModel.EditorBrowsableState.Never)]
[System.AttributeUsage(System.AttributeTargets.Method | System.AttributeTargets.Constructor, Inherited = false)]
public sealed class BindingMemberAttribute(string id) : System.Attribute
{
    /// <summary>Gets the deterministic ID assigned by the SWIG input generator.</summary>
    public string Id { get; } = id;
}
