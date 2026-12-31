using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Buffers.Binary;
using System.Text.Json;
using System.Reflection;
using OCCT;

if (args.Length != 4 || File.Exists(args[1]) || File.Exists(args[2])) return 2;
string mode = args[0];
if (mode is not ("normal" or "input-value" or "input-reference" or "value-copy" or "reference-copy" or "borrowed-copy" or "constructor-input" or "constructor-object" or "constructor-copy" or "owner-result" or "malloc-value" or "malloc-reference")) return 2;
if (OCCTFoundation.Utf8FixtureAbi() != args[3]) return 3;
NativeDiagnostics.SetErrorMode(0x0001 | 0x0002 | 0x8000);
OCCTFoundation.Utf8InstallAllocator();
GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
var callbackHelper = typeof(OCCTFoundationPINVOKE).GetNestedType("Utf8ExceptionHelper", BindingFlags.NonPublic) ?? throw new InvalidOperationException("Missing UTF-8 exception callback helper.");
foreach (var type in callbackHelper.GetNestedTypes(BindingFlags.Public))
    foreach (var parameter in type.GetMethod("Invoke")!.GetParameters())
        if (parameter.ParameterType != typeof(IntPtr) && parameter.GetCustomAttribute<MarshalAsAttribute>()?.Value != UnmanagedType.LPUTF8Str)
            throw new InvalidOperationException("Native exception callback depends on the ANSI code page.");
string text = string.Concat(Enumerable.Repeat("汉字 日本語 🚀 \0 ", 24));
var options = new JsonSerializerOptions { WriteIndented = true };
void Counts(int owners)
{
    if (OCCTFoundation.Utf8Owners() != owners || OCCTFoundation.Utf8TrackedNewLive() != 0 || OCCTFoundation.Utf8MallocLive() != 0)
        throw new InvalidOperationException("UTF-8 conversion leaked its owner, input/result temporary or native buffer.");
}
bool Catch<T>(Action action) where T : Exception
{
    try { action(); } catch (T) { return true; }
    return false;
}
void Recovery()
{
    if (Utf8FixtureFunctions.EchoValue(text) != text || Utf8FixtureFunctions.EchoReference(text) != text ||
        Utf8FixtureFunctions.BorrowReference(text) != text || Utf8FixtureFunctions.Embedded() != "a\0b 汉字 🚀" ||
        Utf8FixtureFunctions.CString("汉字 日本語 🚀") != "汉字 日本語 🚀" || Utf8FixtureFunctions.EchoValue("") != "")
        throw new InvalidOperationException("Length-aware UTF-8 value/reference round-trip changed.");
    const string boundaries = "\u007f\u0080\u07ff\u0800\uffff\U00010000\U0010ffffe\u0301";
    if (Utf8FixtureFunctions.EchoReference(boundaries) != boundaries) throw new InvalidOperationException("UTF-8 boundary or normalization changed.");
    using (var owner = new Utf8Owner(text))
    {
        if (owner.Value() != text || owner.Text() != text) throw new InvalidOperationException("Native string reference result was not copied in time.");
        using var copy = new Utf8Owner(owner);
        owner.Dispose();
        if (copy.Text() != text) throw new InvalidOperationException("Copied native string depended on disposed source.");
        bool disposed = Catch<ObjectDisposedException>(() => owner.Text());
        if (!disposed) throw new InvalidOperationException("Disposed UTF-8 receiver reached native code.");
    }
    if (!Catch<DecoderFallbackException>(() => Utf8FixtureFunctions.Malformed())) throw new InvalidOperationException("Invalid native UTF-8 was silently replaced.");
    for (int index = 0; index < 6; index++)
        if (!Catch<DecoderFallbackException>(() => Utf8FixtureFunctions.MalformedVariant(index))) throw new InvalidOperationException("A malformed native UTF-8 category was silently replaced.");
    bool unicodeError = false, unicodeArgument = false;
    try { Utf8FixtureFunctions.Fail(true); } catch (ApplicationException error) { unicodeError = error.Message.Contains("汉字 🚀", StringComparison.Ordinal); }
    try { OCCTFoundation.Utf8ArgumentDiagnostic(); } catch (ArgumentException error) { unicodeArgument = error.ParamName == "名称" && error.Message.Contains("参数 汉字 🚀", StringComparison.Ordinal); }
    if (!unicodeError || !unicodeArgument || Utf8FixtureFunctions.Fail(false) != "ok")
        throw new InvalidOperationException("Native string action error or pending-exception recovery failed.");
    int before = OCCTFoundation.Utf8BodyCalls();
    if (!Catch<ArgumentNullException>(() => Utf8FixtureFunctions.EchoValue(null!)) ||
        !Catch<EncoderFallbackException>(() => Utf8FixtureFunctions.EchoReference("\ud800")) ||
        !Catch<EncoderFallbackException>(() => Utf8FixtureFunctions.EchoReference("\udc00")) ||
        !Catch<EncoderFallbackException>(() => Utf8FixtureFunctions.EchoReference("\ud800x\udc00")) ||
        !Catch<ArgumentException>(() => Utf8FixtureFunctions.CString("a\0b")) || before != OCCTFoundation.Utf8BodyCalls())
        throw new InvalidOperationException("Invalid managed text reached native code.");
    using (var extended = TCollection_ExtendedString.FromUtf8("汉字 日本語 🚀"))
    using (var ascii = TCollection_AsciiString.FromAscii("ASCII 123"))
    {
        if (extended.ToUtf8() != "汉字 日本語 🚀" || extended.Length() != "汉字 日本語 🚀".Length ||
            ascii.ToAscii() != "ASCII 123" || ascii.Length() != 9)
            throw new InvalidOperationException("Actual OCCT string adapter changed its encoding or length.");
    }
    if (!Catch<ArgumentException>(() => { using var invalid = TCollection_ExtendedString.FromUtf8("a\0b"); }) ||
        !Catch<ArgumentException>(() => { using var invalid = TCollection_AsciiString.FromAscii("a\0b"); }))
        throw new InvalidOperationException("C-string backed adapters truncated embedded NUL.");
    IntPtr badLength = Marshal.AllocHGlobal(sizeof(ulong));
    try
    {
        Marshal.WriteInt64(badLength, -1);
        if (!Catch<InvalidDataException>(() => Utf8Interop.Decode(badLength))) throw new InvalidOperationException("Oversized native packet length was accepted.");
    }
    finally { Marshal.FreeHGlobal(badLength); }
    byte[] rawBytes = [0, 255, 192, 128, 237, 160, 128, 0, 1];
    byte[] encodedBytes = Utf8Interop.EncodeBytes(rawBytes);
    if (BinaryPrimitives.ReadUInt64LittleEndian(encodedBytes) != (ulong)rawBytes.Length ||
        !encodedBytes.AsSpan(sizeof(ulong)).SequenceEqual(rawBytes))
        throw new InvalidOperationException("Raw stream input byte packet changed its length or contents.");
    if (!Catch<ArgumentNullException>(() => Utf8Interop.EncodeBytes(null)))
        throw new InvalidOperationException("Null stream byte input was accepted.");
    IntPtr rawPacket = Marshal.AllocHGlobal(sizeof(ulong) + rawBytes.Length);
    try
    {
        Marshal.WriteInt64(rawPacket, rawBytes.Length);
        Marshal.Copy(rawBytes, 0, IntPtr.Add(rawPacket, sizeof(ulong)), rawBytes.Length);
        if (!Utf8Interop.DecodeBytes(rawPacket).AsSpan().SequenceEqual(rawBytes))
            throw new InvalidOperationException("Binary stream bytes were decoded as text or truncated at NUL.");
        Marshal.WriteInt64(rawPacket, 0);
        if (Utf8Interop.DecodeBytes(rawPacket).Length != 0) throw new InvalidOperationException("Empty byte output changed.");
        Marshal.WriteInt64(rawPacket, -1);
        if (!Catch<InvalidDataException>(() => Utf8Interop.DecodeBytes(rawPacket)))
            throw new InvalidOperationException("Oversized native byte packet length was accepted.");
    }
    finally { Marshal.FreeHGlobal(rawPacket); }
    if (!Catch<InvalidOperationException>(() => Utf8Interop.DecodeBytes(IntPtr.Zero)))
        throw new InvalidOperationException("Null stream byte output without pending exception was accepted.");
    Counts(0);
}
OCCTFoundation.OcctWrapperBeginMemberTrace();
int iterations = mode == "normal" ? 10000 : 10;
for (int iteration = 0; iteration < iterations; iteration++)
{
    if (mode == "normal") { Recovery(); continue; }
    Utf8Owner? source = mode == "owner-result" ? new Utf8Owner(text) : null;
    int fault = mode is "constructor-copy" or "value-copy" ? 3 : mode is "reference-copy" or "borrowed-copy" or "constructor-object" ? 2 : 1;
    bool malloc = mode.StartsWith("malloc-", StringComparison.Ordinal);
    OCCTFoundation.Utf8ArmNewFault(malloc ? 0 : fault);
    OCCTFoundation.Utf8ArmMallocFault(malloc ? 1 : 0);
    Exception? actual = null;
    try
    {
        if (mode.StartsWith("constructor-", StringComparison.Ordinal)) { using var invalid = new Utf8Owner(text); }
        else if (mode == "owner-result") { source!.Text(); }
        else if (mode == "borrowed-copy") { Utf8FixtureFunctions.BorrowReference(text); }
        else if (mode is "input-reference" or "reference-copy" or "malloc-reference") { Utf8FixtureFunctions.EchoReference(text); }
        else { Utf8FixtureFunctions.EchoValue(text); }
    }
    catch (Exception error) { actual = error; }
    int calls = malloc ? OCCTFoundation.Utf8MallocCalls() : OCCTFoundation.Utf8NewCalls();
    OCCTFoundation.Utf8ArmNewFault(0);OCCTFoundation.Utf8ArmMallocFault(0);
    if (actual?.GetType() != typeof(OutOfMemoryException) || calls != (malloc ? 1 : fault))
    {
        File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "failed", mode, expected_fault = malloc ? 1 : fault, observed_allocations = calls,
            actual = actual?.GetType().FullName, message = actual?.Message, native_owners = OCCTFoundation.Utf8Owners(),
            tracked_new_live = OCCTFoundation.Utf8TrackedNewLive(), native_buffers = OCCTFoundation.Utf8MallocLive() }, options));
        return 1;
    }
    Counts(source is null ? 0 : 1);
    source?.Dispose();Counts(0);
    Recovery();
}
Counts(0);
string[] ids = OCCTFoundation.OcctWrapperEndMemberTrace().Split('\n', StringSplitOptions.RemoveEmptyEntries);
Counts(0);
var artifacts = Directory.EnumerateFiles(AppContext.BaseDirectory, "OCCT.Wrapper.*.dll")
    .ToDictionary(p => Path.GetFileName(p)!, p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))));
var modules = new List<object>();
foreach (ProcessModule module in Process.GetCurrentProcess().Modules)
{
    string name = Path.GetFileName(module.FileName);
    if (name != "TKernel.dll" && name != "OCCT.Wrapper.Foundation.Native.dll") continue;
    modules.Add(new { file = name, path = module.FileName, sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(module.FileName))) });
}
File.WriteAllText(args[2], JsonSerializer.Serialize(new { status = "passed", modules }, options));
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = "passed", mode, iterations, abi = args[3], binding_artifacts = artifacts,
    windows_ansi_code_page = OCCTFoundation.Utf8AnsiCodePage(),
    member_trace_scope = "current_thread_completed_native_actions_in_passing_scenarios", native_owners = OCCTFoundation.Utf8Owners(),
    tracked_new_live = OCCTFoundation.Utf8TrackedNewLive(), native_buffers = OCCTFoundation.Utf8MallocLive(),
    results = new[] { new { name = "length-aware-UTF8-" + mode, status = "passed", binding_ids = ids } } }, options));
Console.WriteLine("PASS UTF-8 " + mode + "; iterations=" + iterations);
return 0;

static class NativeDiagnostics
{
    [DllImport("kernel32.dll")] internal static extern uint SetErrorMode(uint flags);
}
