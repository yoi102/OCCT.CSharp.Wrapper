using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using OCCT;

if (args.Length != 2) return 2;
if (File.Exists(args[0]) || File.Exists(args[1])) throw new IOException("Use new fixture report paths.");
OCCTFoundation.OcctWrapperBeginMemberTrace();
using (var aliasList = OCCT.MathFunctions.AliasList())
using (var referenceCopy = OCCT.MathFunctions.AliasListRef())
using (var copiedList = new AliasModeList(aliasList))
{
    copiedList.Append(AliasMode.AliasLow);
    copiedList.Prepend(AliasMode.AliasLow);
    if (aliasList.First() != AliasMode.AliasHigh || referenceCopy.Last() != AliasMode.AliasHigh ||
        copiedList.First() != AliasMode.AliasLow || copiedList.Last() != AliasMode.AliasLow || copiedList.Value(2) != AliasMode.AliasHigh)
        throw new InvalidOperationException("Anonymous enum typedef identity was lost inside native container types.");
    aliasList.Dispose();
    if (referenceCopy.Value(1) != AliasMode.AliasHigh || copiedList.Value(2) != AliasMode.AliasHigh)
        throw new InvalidOperationException("Anonymous enum container return borrowed a disposed value.");
}
if (typeof(FieldBag).GetMethod("SetField_Limit") is not null ||
    typeof(FieldBag).GetMethod("SetField_Maximum") is not null ||
    typeof(FieldBag).GetMethod("GetField_Raw") is not null || typeof(FieldBag).GetMethod("SetField_Raw") is not null)
    throw new InvalidOperationException("Readonly or unapproved raw-pointer fields were exposed.");
using (var bag = new FieldBag())
using (var otherBag = new FieldBag())
using (var previousPosition = bag.GetField_Position())
using (var previousObject = bag.GetField_Object())
using (var initialItems = bag.GetField_Items())
{
    if (bag.GetField_Count() != 5 || bag.GetField_Limit() != 12 || bag.GetField_Bits() != 1 ||
        bag.GetField_Mode() != WideUnsigned.High || FieldBag.GetField_Maximum() != ulong.MaxValue)
        throw new InvalidOperationException("Native field initialization, width, constness or enum storage changed.");
    bag.SetField_Count(23);
    bag.SetField_Bits(15);
    bag.SetField_Mode(WideUnsigned.All);
    if (bag.GetField_Count() != 23 || otherBag.GetField_Count() != 5 || bag.GetField_Bits() != 7 || bag.GetField_Mode() != WideUnsigned.All)
        throw new InvalidOperationException("Native scalar/bitfield/enum field writes changed their C++ semantics.");
    using var replacementPosition = new Point(61);
    bag.SetField_Position(replacementPosition);
    replacementPosition.Dispose();
    using var newPosition = bag.GetField_Position();
    if (previousPosition.X() != 21 || newPosition.X() != 61)
        throw new InvalidOperationException("Value field read or assignment retained an unsafe alias.");
    bool disposedCaught = false;
    try { bag.SetField_Position(replacementPosition); } catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("Field setter accepted a disposed cross-module value.");
    using var replacementObject = Handle_Transient.Create(91);
    if (previousObject.Value() != 37 || previousObject.GetField_PublicScore() != 8)
        throw new InvalidOperationException("Handle field read lost the underlying native object.");
    previousObject.SetField_PublicScore(44);
    using var sharedObject = previousObject.Share();
    if (sharedObject.GetField_PublicScore() != 44)
        throw new InvalidOperationException("Field access through shared Handle proxies lost native object identity.");
    bag.SetField_Object(replacementObject);
    replacementObject.Dispose();
    using var newObject = bag.GetField_Object();
    if (newObject.Value() != 91 || previousObject.Value() != 37)
        throw new InvalidOperationException("Handle field assignment released a still-owned native object.");
    using var items = new IntSequence();
    items.Append(71);
    bag.SetField_Items(items);
    items.Clear();
    using var copiedItems = bag.GetField_Items();
    if (initialItems.Length() != 0 || copiedItems.Length() != 1 || copiedItems.Value(1) != 71)
        throw new InvalidOperationException("Container field getter or setter failed to copy independently.");
    if (FieldBag.GetField_Global() != 9 || StaticOnly.GetField_Global() != 17)
        throw new InvalidOperationException("Static field initial values changed.");
    FieldBag.SetField_Global(31);
    StaticOnly.SetField_Global(47);
    if (FieldBag.GetField_Global() != 31 || StaticOnly.GetField_Global() != 47)
        throw new InvalidOperationException("Static field forwarders did not call the native data member.");
    using var emptyField = new Handle_Transient();
    bag.SetField_Object(emptyField);
    using var emptySnapshot = bag.GetField_Object();
    if (!emptySnapshot.IsNull() || newObject.Value() != 91)
        throw new InvalidOperationException("Null Handle field assignment invalidated another owning proxy.");
    bag.Dispose();
    if (newPosition.X() != 61 || previousObject.Value() != 37 || newObject.Value() != 91 || copiedItems.Value(1) != 71)
        throw new InvalidOperationException("Field results depended on a disposed parent wrapper.");
    disposedCaught = false;
    try { bag.GetField_Count(); } catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("Field getter bypassed the disposed receiver guard.");
    using var nullObject = new Handle_Transient();
    bool fieldNullCaught = false;
    try { nullObject.GetField_PublicScore(); } catch (InvalidOperationException) { fieldNullCaught = true; }
    if (!fieldNullCaught) throw new InvalidOperationException("Field getter dereferenced a null Handle.");
    newObject.Dispose();
    disposedCaught = false;
    try { newObject.SetField_PublicScore(1); } catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("Field setter entered a disposed Handle receiver.");
}
using (var definition = new BRepGraphInc_BaseDef())
{
    if (definition.GetField_UID() != 0 || definition.GetField_OwnGen() != 0 ||
        definition.GetField_SubtreeGen() != 0 || definition.GetField_LastPropWave() != 0)
        throw new InvalidOperationException("Actual OCCT BaseDef field initialization changed.");
    definition.SetField_UID(uint.MaxValue);
    definition.SetField_OwnGen(123);
    definition.SetField_SubtreeGen(456);
    definition.SetField_LastPropWave(789);
    using var copy = new BRepGraphInc_BaseDef(definition);
    definition.Dispose();
    if (copy.GetField_UID() != uint.MaxValue || copy.GetField_OwnGen() != 123 ||
        copy.GetField_SubtreeGen() != 456 || copy.GetField_LastPropWave() != 789)
        throw new InvalidOperationException("Actual OCCT field width, mutation or value copy was lost.");
}
if (!typeof(StaticOnly).IsAbstract || !typeof(StaticOnly).IsSealed ||
    typeof(StaticOnly).GetConstructors().Length != 0 || typeof(IDisposable).IsAssignableFrom(typeof(StaticOnly)))
    throw new InvalidOperationException("Static facade unexpectedly exposes native instance ownership.");
using (var source = new Point(31))
using (var copied = StaticOnly.Copy(source))
using (var borrowedCopy = StaticOnly.Borrow(source))
{
    if (StaticOnly.Echo() != 71) throw new InvalidOperationException("Static facade selected the private/defaulted native overload.");
    bool caught = false;
    try { StaticOnly.Fail(true); }
    catch (ApplicationException error) when (error.Message.Contains("fixture static failure", StringComparison.Ordinal)) { caught = true; }
    if (!caught || StaticOnly.Echo() != 71) throw new InvalidOperationException("Static facade exception/recovery failed.");
    StaticOnly.Fail(false);
    source.Dispose();
    if (copied.X() != 31 || borrowedCopy.X() != 31) throw new InvalidOperationException("Static facade returned a borrowed value.");
    caught = false;
    try { using var invalid = StaticOnly.Copy(source); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Static facade accepted a disposed cross-module argument.");
}
using (var callable = new Point(17))
using (var copiedCall = callable.OperatorCall())
{
    if (callable.OperatorCall(3) != 51) throw new InvalidOperationException("Native call operator lost its scalar overload.");
    bool caught = false;
    try { callable.OperatorCall(-1); }
    catch (ApplicationException error) when (error.Message.Contains("fixture call failure", StringComparison.Ordinal)) { caught = true; }
    if (!caught || callable.OperatorCall(2) != 34) throw new InvalidOperationException("Call operator exception/recovery failed.");
    callable.Dispose();
    if (copiedCall.X() != 17) throw new InvalidOperationException("Call operator reference result borrowed a disposed parent.");
    caught = false;
    try { callable.OperatorCall(1); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Call operator bypassed the disposed receiver guard.");
}
using (var callable = Handle_Transient.Create(37))
using (var emptyCall = new Handle_Transient())
{
    if (callable.OperatorCall(5) != 42) throw new InvalidOperationException("Handle call operator changed its native result.");
    bool caught = false;
    try { emptyCall.OperatorCall(1); } catch (InvalidOperationException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Call operator dereferenced a null Handle.");
    caught = false;
    try { callable.OperatorCall(-1); }
    catch (ApplicationException error) when (error.Message.Contains("fixture Handle call failure", StringComparison.Ordinal)) { caught = true; }
    if (!caught || callable.OperatorCall(0) != 37) throw new InvalidOperationException("Handle call exception/recovery failed.");
    callable.Dispose();
    caught = false;
    try { callable.OperatorCall(0); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Handle call accepted a disposed proxy.");
}
using (var matrix = new gp_Mat(1, 2, 3, 4, 5, 6, 7, 8, 9))
{
    double copiedEntry = matrix.OperatorCall(2, 3);
    matrix.SetValue(2, 3, 61);
    if (copiedEntry != 6 || matrix.OperatorCall(2, 3) != 61 || matrix.OperatorCall(3, 2) != 8)
        throw new InvalidOperationException("Real gp_Mat call operator changed coordinates or returned an aliased scalar.");
    bool caught = false;
    try { matrix.OperatorCall(0, 1); } catch (ArgumentOutOfRangeException) { caught = true; }
    if (!caught || matrix.OperatorCall(1, 2) != 2) throw new InvalidOperationException("Real call operator bounds exception/recovery failed.");
    matrix.Dispose();
    if (copiedEntry != 6) throw new InvalidOperationException("Real matrix scalar result depended on disposed storage.");
    caught = false;
    try { matrix.OperatorCall(1, 1); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Real call operator bypassed the disposed receiver guard.");
}
using (var first = new gp_Vec(1, 0, 0))
using (var second = new gp_Vec(0, 1, 0))
using (var zeroDerivative = new gp_Vec(0, 0, 0))
using (var normal = new gp_Dir())
{
    var derivativeStatus = CSLib_DerivativeStatus.CSLib_D1IsNull;
    var normalStatus = CSLib_NormalStatus.CSLib_Singular;
    CSLib.Normal(first, second, 0.01, ref derivativeStatus, normal);
    if (derivativeStatus != CSLib_DerivativeStatus.CSLib_Done || normal.X() != 0 || normal.Y() != 0 || normal.Z() != 1)
        throw new InvalidOperationException("Real derivative enum overload or output direction was lost.");
    CSLib.Normal(first, second, 0.01, ref normalStatus, normal);
    if (normalStatus != CSLib_NormalStatus.CSLib_Defined || normal.Z() != 1)
        throw new InvalidOperationException("Real normal enum overload or copy-back was lost.");
    CSLib.Normal(zeroDerivative, second, 0.01, ref derivativeStatus, normal);
    CSLib.Normal(zeroDerivative, second, 0.01, ref normalStatus, normal);
    if (derivativeStatus != CSLib_DerivativeStatus.CSLib_D1uIsNull || normalStatus != CSLib_NormalStatus.CSLib_Singular)
        throw new InvalidOperationException("Distinct native enum overloads called the same implementation.");
    first.Dispose();
    bool disposedRejected = false;
    try { CSLib.Normal(first, second, 0.01, ref normalStatus, normal); }
    catch (ObjectDisposedException) { disposedRejected = true; }
    if (!disposedRejected || normalStatus != CSLib_NormalStatus.CSLib_Singular)
        throw new InvalidOperationException("Enum overload bypassed the disposed argument guard.");
}
var overloadedPhase = Phase.Idle;
var overloadedNestedPhase = OtherEnumOwner_Phase.Waiting;
var overloadedWide = WideUnsigned.Zero;
var overloadedNestedWide = EnumOwner_Flags.Zero;
int overloadedInt = 0;
ulong overloadedUnsigned = 0;
if (OCCT.MathFunctions.EnumOverload(ref overloadedPhase) != 1 || overloadedPhase != Phase.Done ||
    OCCT.MathFunctions.EnumOverload(ref overloadedNestedPhase) != 2 || overloadedNestedPhase != OtherEnumOwner_Phase.Finished ||
    OCCT.MathFunctions.EnumOverload(ref overloadedWide) != 3 || overloadedWide != WideUnsigned.All ||
    OCCT.MathFunctions.EnumOverload(ref overloadedNestedWide) != 4 || overloadedNestedWide != EnumOwner_Flags.All ||
    OCCT.MathFunctions.EnumOverload(ref overloadedInt) != 5 || overloadedInt != -101 ||
    OCCT.MathFunctions.EnumOverload(ref overloadedUnsigned) != 6 || overloadedUnsigned != ulong.MaxValue)
    throw new InvalidOperationException("Same-width enums or primitive reference overloads lost native identity.");
using (var left = new Point(6))
using (var right = new Point(2))
using (var sum = left.OperatorAdd(right))
using (var negative = left.OperatorSubtract())
using (var scaled = left.OperatorMultiply(3))
using (var quotient = left.OperatorDivide(2))
using (var assignedCopy = left.OperatorAddAssign(right))
{
    if (sum.X() != 8 || negative.X() != -6 || scaled.X() != 18 || quotient.X() != 3 ||
        left.X() != 8 || assignedCopy.X() != 8 || !left.OperatorEqual(sum) || left.OperatorEqual(right))
        throw new InvalidOperationException("Named native operator result or receiver mutation was lost.");
    bool divisionCaught = false;
    try { using var invalid = left.OperatorDivide(0); }
    catch (ApplicationException error) when (error.Message.Contains("fixture division by zero", StringComparison.Ordinal)) { divisionCaught = true; }
    using var recovery = left.OperatorDivide(4);
    if (!divisionCaught || recovery.X() != 2)
        throw new InvalidOperationException("Operator exception translation/recovery was lost.");
    right.Dispose();
    bool disposedArgumentCaught = false;
    try { using var invalid = left.OperatorAdd(right); }
    catch (ObjectDisposedException) { disposedArgumentCaught = true; }
    left.Dispose();
    if (!disposedArgumentCaught || assignedCopy.X() != 8)
        throw new InvalidOperationException("Operator argument guard or reference-result copy lifetime failed.");
}
if (!typeof(OCCT.MathFunctions).IsAbstract || !typeof(OCCT.MathFunctions).IsSealed ||
    typeof(IDisposable).IsAssignableFrom(typeof(OCCT.MathFunctions)))
    throw new InvalidOperationException("Namespace forwarders unexpectedly expose native instance ownership.");
using (var pointType = new Point())
using (var derivedType = new DerivedCallProbe())
{
    if (pointType.GetType() != 31 || derivedType.GetType() != 37)
        throw new InvalidOperationException("Native GetType semantics were lost.");
    pointType.Dispose();
    derivedType.Dispose();
    int caught = 0;
    try { pointType.GetType(); }
    catch (ObjectDisposedException error) when (error.ObjectName == typeof(Point).FullName) { ++caught; }
    try { derivedType.GetType(); }
    catch (ObjectDisposedException error) when (error.ObjectName == typeof(DerivedCallProbe).FullName) { ++caught; }
    if (caught != 2) throw new InvalidOperationException("GetType hid the managed disposal type check.");
}
using (AbstractViewProbe view = new ConcreteViewProbe())
{
    if (view.Value() != 19) throw new InvalidOperationException("Abstract inheritance view lost virtual dispatch.");
    view.Dispose();
    view.Dispose();
}
if (OCCTFoundation.FixtureViewDestructions() != 1)
    throw new InvalidOperationException("Nonvirtual abstract base view did not release its concrete owner exactly once.");
char characterOutput = '\0';
foreach (char character in new[] { '\0', 'A', '\u00ff' })
    if (OCCT.MathFunctions.EchoCharacter(character, ref characterOutput) != character || characterOutput != character)
        throw new InvalidOperationException("Native octet character round-trip failed.");
bool wideCharacterRejected = false;
try { OCCT.MathFunctions.EchoCharacter('\u0100', ref characterOutput); }
catch (ArgumentOutOfRangeException) { wideCharacterRejected = true; }
if (!wideCharacterRejected || OCCT.MathFunctions.EchoCharacter('Z', ref characterOutput) != 'Z' || characterOutput != 'Z')
    throw new InvalidOperationException("Native character range failure or recovery was lost.");
using (var phases = new PhaseMap())
{
    phases.Bind(1, Phase.Done);
    Phase phase = Phase.Idle;
    if (!phases.Find(1, ref phase) || phase != Phase.Done)
        throw new InvalidOperationException("Enum container output reference did not copy back.");
    if (phases.Find(2, ref phase) || phase != Phase.Done)
        throw new InvalidOperationException("Missing enum map key changed the output reference.");
    phases.Bind(3, Phase.Idle);
    if (phases.Find(3) != Phase.Idle)
        throw new InvalidOperationException("Negative enum value did not survive the container ABI.");
}
Phase enumOutput = Phase.Done;
if (OCCT.MathFunctions.RoundTripPhase(Phase.Idle, ref enumOutput) != Phase.Done || enumOutput != Phase.Idle ||
    OCCT.MathFunctions.RoundTripPhase(Phase.Done, ref enumOutput) != Phase.Idle || enumOutput != Phase.Done)
    throw new InvalidOperationException("Cross-module enum const/ref parameters lost signed values or copy-back.");
var enumParameters = typeof(OCCT.MathFunctions).GetMethod("RoundTripPhase")!.GetParameters();
if (enumParameters[0].ParameterType != typeof(Phase) || enumParameters[1].ParameterType != typeof(Phase).MakeByRefType())
    throw new InvalidOperationException("Enum references exposed an opaque pointer or lost the public ref enum contract.");
static void CheckEnumStorage<T>(string function, Type underlying, params T[] values) where T : struct, Enum
{
    if (Enum.GetUnderlyingType(typeof(T)) != underlying)
        throw new InvalidOperationException($"Wrong enum storage for {typeof(T)}.");
    var method = typeof(OCCT.MathFunctions).GetMethod(function)!;
    var parameters = method.GetParameters();
    if (method.ReturnType != typeof(T) || parameters[0].ParameterType != typeof(T) ||
        parameters[1].ParameterType != typeof(T).MakeByRefType())
        throw new InvalidOperationException($"Wrong public enum/ref contract for {function}.");
    foreach (T input in values)
    foreach (T previous in values)
    {
        object[] parametersAndOutput = [input, previous];
        object result = method.Invoke(null, parametersAndOutput)!;
        if (!result.Equals(previous) || !parametersAndOutput[1].Equals(input))
            throw new InvalidOperationException($"Enum value, const-ref input or ref output lost bits in {function}.");
    }
}
if ((ulong)WideUnsigned.High != 0x8000000000000000UL || (ulong)WideUnsigned.All != ulong.MaxValue ||
    (long)WideSigned.Low != long.MinValue || (long)WideSigned.High != long.MaxValue ||
    (uint)UnsignedIntMode.High != uint.MaxValue || (ushort)UnsignedShortMode.High != ushort.MaxValue ||
    (short)ShortMode.Low != short.MinValue || (sbyte)SignedByteMode.Low != sbyte.MinValue || (byte)ByteMode.High != byte.MaxValue)
    throw new InvalidOperationException("Generated enum constants were truncated or changed signedness.");
CheckEnumStorage("RoundTripWideUnsigned", typeof(ulong), WideUnsigned.Zero, WideUnsigned.High, WideUnsigned.All);
CheckEnumStorage("RoundTripWideSigned", typeof(long), WideSigned.Low, WideSigned.Negative, WideSigned.High);
CheckEnumStorage("RoundTripByte", typeof(byte), ByteMode.Low, ByteMode.High);
CheckEnumStorage("RoundTripSignedByte", typeof(sbyte), SignedByteMode.Low, SignedByteMode.High);
CheckEnumStorage("RoundTripShort", typeof(short), ShortMode.Low, ShortMode.High);
CheckEnumStorage("RoundTripUnsignedShort", typeof(ushort), UnsignedShortMode.Low, UnsignedShortMode.High);
CheckEnumStorage("RoundTripUnsignedInt", typeof(uint), UnsignedIntMode.Low, UnsignedIntMode.High);
CheckEnumStorage("RoundTripNestedPhase", typeof(int), EnumOwner_Phase.Waiting, EnumOwner_Phase.Finished);
CheckEnumStorage("RoundTripOtherNestedPhase", typeof(int), OtherEnumOwner_Phase.Waiting, OtherEnumOwner_Phase.Finished);
CheckEnumStorage("RoundTripNestedFlags", typeof(ulong), EnumOwner_Flags.Zero, EnumOwner_Flags.High, EnumOwner_Flags.All);
using (var bits = new FlagsValue(12))
using (var mask = new FlagsValue(10))
using (var intersection = bits.OperatorAnd(mask))
using (var left = bits.OperatorShiftLeft(1))
using (var right = bits.OperatorShiftRight(2))
{
    if (intersection.Bits() != 8 || left.Bits() != 24 || right.Bits() != 3 || bits.Bits() != 12)
        throw new InvalidOperationException("Bitwise/shift conversion lost values or unexpectedly mutated its receiver.");
    using var assigned = bits.OperatorAndAssign(mask);
    if (bits.Bits() != 8 || assigned.Bits() != 8) throw new InvalidOperationException("And-assign did not mutate the native receiver.");
    using var shiftedLeft = bits.OperatorShiftLeftAssign(1);
    using var shiftedRight = bits.OperatorShiftRightAssign(2);
    if (shiftedLeft.Bits() != 16 || shiftedRight.Bits() != 4 || bits.Bits() != 4 || assigned.Bits() != 8)
        throw new InvalidOperationException("Compound shift returned an aliased result or lost receiver mutation.");
    using var assignment = bits.OperatorAssign(mask);
    mask.Dispose(); bits.Dispose();
    if (assignment.Bits() != 10 || assigned.Bits() != 8 || shiftedLeft.Bits() != 16)
        throw new InvalidOperationException("Assignment result borrowed storage from a disposed receiver/argument.");
}
using (var counter = new FlagsValue(5))
{
    using var preIncrement = counter.OperatorIncrement();
    using var postIncrement = counter.OperatorIncrement(0);
    using var explicitPostIncrement = counter.OperatorIncrement(3);
    if (preIncrement.Bits() != 6 || postIncrement.Bits() != 6 || explicitPostIncrement.Bits() != 7 || counter.Bits() != 10)
        throw new InvalidOperationException("Prefix/postfix increment lost its native return/explicit marker semantics.");
    using var preDecrement = counter.OperatorDecrement();
    using var postDecrement = counter.OperatorDecrement(0);
    using var explicitPostDecrement = counter.OperatorDecrement(2);
    if (preDecrement.Bits() != 9 || postDecrement.Bits() != 9 || explicitPostDecrement.Bits() != 8 || counter.Bits() != 6)
        throw new InvalidOperationException("Prefix/postfix decrement lost its native return/explicit marker semantics.");
    bool caught = false;
    try { using var invalid = counter.OperatorShiftLeft(32); }
    catch (ApplicationException error) when (error.Message.Contains("fixture shift range", StringComparison.Ordinal)) { caught = true; }
    using var recovered = counter.OperatorShiftRight(1);
    if (!caught || recovered.Bits() != 3 || counter.Bits() != 6) throw new InvalidOperationException("Shift error translation or recovery failed.");
    using var disposedMask = new FlagsValue(1); disposedMask.Dispose();
    bool disposedCaught = false;
    try { using var invalid = counter.OperatorAnd(disposedMask); } catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("Bitwise operator accepted a disposed argument.");
}
using (var maximum = new FlagsValue(uint.MaxValue))
using (var wrapped = maximum.OperatorIncrement())
    if (maximum.Bits() != 0 || wrapped.Bits() != 0) throw new InvalidOperationException("Unsigned increment did not preserve native wraparound.");
using (var zero = new Point())
using (var point = new Point(23))
{
    if (zero.OperatorConvertTo_bool() || !point.OperatorConvertTo_bool() || point.OperatorConvertTo_double() != 23 ||
        zero.OperatorConvertTo_Point__Kind() != Point_Kind.Low || point.OperatorConvertTo_Point__Kind() != Point_Kind.High)
        throw new InvalidOperationException("Native conversion operator result differs from the original bool/double/enum semantics.");
    using var negative = new Point(-1);
    bool convertedException = false;
    try { negative.OperatorConvertTo_double(); }
    catch (ApplicationException error) when (error.Message.Contains("fixture conversion failure", StringComparison.Ordinal)) { convertedException = true; }
    if (!convertedException || point.OperatorConvertTo_double() != 23)
        throw new InvalidOperationException("Conversion exception translation or subsequent recovery failed.");
    point.Dispose();
    bool caught = false;
    try { point.OperatorConvertTo_bool(); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Conversion bypassed the disposed receiver guard.");
}
using (var value = Handle_Transient.Create(41))
using (var empty = new Handle_Transient())
{
    if (value.OperatorConvertTo_int() != 41) throw new InvalidOperationException("Conversion through an owning Handle changed the native result.");
    bool caught = false;
    try { empty.OperatorConvertTo_int(); } catch (InvalidOperationException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Conversion dereferenced a null native Handle.");
}
using (var source = new PointSource(29))
using (var copied = source.OperatorConvertTo_Point())
{
    source.Dispose();
    if (copied.X() != 29) throw new InvalidOperationException("Reference conversion exposed a child borrowed from a disposed source.");
}
using (var vector = new gp_Vec(1,2,3))
using (var builder = new gce_MakeTranslation(vector))
using (var converted = builder.OperatorConvertTo_gp_Trsf())
{
    builder.Dispose(); vector.Dispose();
    if (converted.Value(1,4) != 1 || converted.Value(2,4) != 2 || converted.Value(3,4) != 3)
        throw new InvalidOperationException("Real OCCT translation conversion lost native values or independent ownership.");
    bool caught = false;
    try { using var invalid = new gce_MakeTranslation(vector); } catch (ObjectDisposedException) { caught = true; }
    if (!caught) throw new InvalidOperationException("Real OCCT conversion fixture accepted a disposed cross-module argument.");
}
foreach (var (name, function, underlying) in new[] { ("BoolMode", "RoundTripBool", typeof(byte)),
    ("CharacterMode", "RoundTripCharacter", typeof(sbyte)), ("LargeDefaultMode", "RoundTripLargeDefault", typeof(int)) })
{
    Type? type = typeof(Phase).Assembly.GetType("OCCT." + name);
    if (type is null) continue; // Enabled only by the fixture's actual compiler measurement input.
    if (Enum.GetUnderlyingType(type) != underlying) throw new InvalidOperationException($"Measured storage changed for {name}.");
    var method = typeof(OCCT.MathFunctions).GetMethod(function)!;
    var parameters = method.GetParameters();
    if (method.ReturnType != type || parameters[0].ParameterType != type || parameters[1].ParameterType != type.MakeByRefType())
        throw new InvalidOperationException($"Measured enum/ref public contract changed for {name}.");
    foreach (object input in Enum.GetValues(type))
    foreach (object previous in Enum.GetValues(type))
    {
        object[] values = [input, previous];
        object result = method.Invoke(null, values)!;
        if (!result.Equals(previous) || !values[1].Equals(input)) throw new InvalidOperationException($"Measured enum roundtrip lost data for {name}.");
    }
    if (name == "LargeDefaultMode" && (Convert.ToInt64(Enum.Parse(type, "LargeDefaultLow")) != OCCTFoundation.FixtureLargeDefaultLow() ||
        Convert.ToInt64(Enum.Parse(type, "LargeDefaultHigh")) != OCCTFoundation.FixtureLargeDefaultHigh() ||
        Convert.ToInt64(Enum.Parse(type, "LargeDefaultAll")) != OCCTFoundation.FixtureLargeDefaultAll()))
        throw new InvalidOperationException("Compiler-chosen enum constants differ from the actual native values.");
}
if (Enum.GetUnderlyingType(typeof(Point_Kind)) != typeof(ushort) ||
    typeof(OCCT.MathFunctions).GetMethod("RoundTripNestedPhase")!.ReturnType.Assembly != typeof(Point).Assembly ||
    typeof(Point).Assembly.GetType("OCCT.EnumOwner") is not null)
    throw new InvalidOperationException("Nested enum ownership, storage or unwrapped-owner independence changed.");
using (var point = new Point(9))
{
    Point_Kind output = Point_Kind.Low;
    if (point.RoundTripKind(Point_Kind.High, ref output) != Point_Kind.Low || output != Point_Kind.High)
        throw new InvalidOperationException("Nested enum on a generated native owner lost the value/ref contract.");
    point.Dispose();
    bool disposedCaught = false;
    try { point.RoundTripKind(Point_Kind.Low, ref output); }
    catch (ObjectDisposedException) { disposedCaught = true; }
    if (!disposedCaught) throw new InvalidOperationException("Nested enum call bypassed the disposed receiver guard.");
}
using (var wideMap = new WideMap())
{
    wideMap.Bind(1, WideUnsigned.All);
    WideUnsigned output = WideUnsigned.Zero;
    if (!wideMap.Find(1, ref output) || output != WideUnsigned.All || wideMap.Find(1) != WideUnsigned.All)
        throw new InvalidOperationException("Wide enum container value/ref marshaling lost upper bits.");
}
using (var direct = new CallProbe())
using (CallProbe derived = new DerivedCallProbe())
{
    if (direct.Run() != 7 || derived.Run() != 13)
        throw new InvalidOperationException("Exact overload selection lost native virtual dispatch.");
}
bool mismatchCaught = false, nullCaught = false;
try { OCCTFoundation.FixtureTypeMismatch(); } catch (InvalidCastException) { mismatchCaught = true; }
try { OCCTFoundation.FixtureNullObject(); } catch (InvalidOperationException) { nullCaught = true; }
if (!mismatchCaught || !nullCaught) throw new InvalidOperationException("Derived native exceptions were not translated to their specific managed types.");
foreach (IDisposable probe in new IDisposable[] { new DisposeProbe(), new DerivedDisposeProbe() })
{
    bool caught = false;
    try { probe.Dispose(); }
    catch (ApplicationException error) when (error.Message.Contains("fixture destructor failure", StringComparison.Ordinal)) { caught = true; }
    if (!caught) throw new InvalidOperationException("Explicit Dispose lost its native pending exception.");
    probe.Dispose();
    using var recovery = new Point(17);
    if (recovery.X() != 17) throw new InvalidOperationException("Dispose contaminated the next native call.");
}
if (!OCCTFoundation.FixtureRegistryEmpty()) throw new InvalidOperationException("Throwing Dispose left a freed proxy in the native owner registry.");
[System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
static WeakReference FinalizerProbe() => new(new DerivedDisposeProbe());
var finalizerProbe = FinalizerProbe();
GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
if (finalizerProbe.IsAlive) throw new InvalidOperationException("Finalizer fixture was not collected.");
if (!OCCTFoundation.FixtureRegistryEmpty()) throw new InvalidOperationException("Throwing finalizer left a freed proxy in the native owner registry.");
using (var zero = new Point())
using (var point = new Point(3))
using (var child = point.Child())
using (var transient = Handle_Transient.Create(7))
using (var sameValue = Handle_Transient.Create(7))
using (var shared = transient.Share())
using (var output = new Handle_Transient())
{
    if (!transient.IsSame(sameValue) || transient.IsSameHandle(sameValue) || !transient.IsSameHandle(shared))
        throw new InvalidOperationException("Native IsSame semantics collided with Handle identity comparison.");
    OCCT.MathFunctions.Fill(output);
    if (output.Value() != 11) throw new InvalidOperationException("Mutable Handle reference did not update the independently owned proxy.");
    if (zero.X() != 0 || point.X() != 3 || child.X() != 3 || transient.Value() != 7 || OCCT.MathFunctions.Twice(4) != 8)
        throw new InvalidOperationException("Cross-module fixture returned an incorrect value.");
    if (!point.IsEqual(child) || point.IsEqual(zero) || !Point.IsEqual(point, child) || Point.IsEqual(point, zero))
        throw new InvalidOperationException("Static/instance overloads were lost or called the wrong native method.");
    point.Dispose();
    if (child.X() != 3) throw new InvalidOperationException("Value-copy fixture returned a borrowed child.");
}
if (!OCCTFoundation.FixtureRegistryEmpty()) throw new InvalidOperationException("Completed fixture left tracked native proxies.");
string[] bindings = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
var artifacts = new Dictionary<string, string>();
foreach (string path in Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll"))
    artifacts[Path.GetFileName(path)] = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
var options = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(args[0], JsonSerializer.Serialize(new
{
    abi = "synthetic-member-fixture",
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios",
    binding_artifacts = artifacts,
    results = new[] { new { name = "cross-module-values", status = "passed", binding_ids = bindings } },
}, options));
var modules = new List<object>();
var expectedKernelFiles = new HashSet<string>(new[] { "TKernel.dll", "TKMath.dll", "TKG2d.dll", "TKG3d.dll", "TKGeomBase.dll" }, StringComparer.OrdinalIgnoreCase);
var observedKernelFiles = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    bool bridge = name.StartsWith("OCCT.Wrapper.") && name.EndsWith(".Native.dll");
    if (!bridge && !expectedKernelFiles.Contains(name)) continue;
    if (!string.Equals(Path.GetDirectoryName(module.FileName), AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("Fixture native image loaded outside the current deployment: " + name);
    if (expectedKernelFiles.Contains(name)) observedKernelFiles.Add(name);
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
if (!expectedKernelFiles.SetEquals(observedKernelFiles)) throw new InvalidOperationException("Actual OCCT Toolkit load evidence is incomplete.");
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", modules }, options));
Console.WriteLine($"PASS synthetic cross-module fixture: {bindings.Length} native binding variants observed.");
return 0;
