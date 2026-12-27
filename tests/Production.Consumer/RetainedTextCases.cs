// D182, D183: texts OCCT keeps by address, and the XML record reader.
using System.Reflection;
using OCCT;

internal static class RetainedTextCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("utf-iterator-keeps-text-after-symbol-disposal", Iterator);
        yield return ("named-timer-keeps-its-name", Timer);
        yield return ("array-stream-buffer-checks-its-extent", ArrayStream);
        yield return ("ldom-reader-records-and-integer-text", LdomReader);
    }

    private static NCollection_UtfIterator_char_ Start(string text)
    {
        using Utf8Symbol symbol = Utf8Symbol.Intern(text);
        return new NCollection_UtfIterator_char_(symbol);  // The symbol proxy is gone before the first read.
    }

    private static void Churn()
    {
        for (int i = 0; i < 50; i++) { using var noise = new TCollection_AsciiString(new string('#', 8 + i)); }
        GC.Collect(); GC.WaitForPendingFinalizers();
    }

    private static void Iterator()
    {
        for (int round = 0; round < 50; round++)
        {
            string text = $"naïve 中文 {round}";
            using NCollection_UtfIterator_char_ iterator = Start(text);
            Churn();
            Require.True(iterator.BufferHere() == text, "The iterator lost its text.");
            var runes = new List<uint>();
            for (; iterator.OperatorDereference() != 0; ) { runes.Add(iterator.OperatorDereference()); using var next = iterator.OperatorIncrement(); }
            Require.True(runes.SequenceEqual(text.EnumerateRunes().Select(r => (uint)r.Value)), "The decoded symbols differ.");
            using (Utf8Symbol other = Utf8Symbol.Intern("ab")) { iterator.Init(other); }
            Churn();
            Require.True(iterator.BufferHere() == "ab" && iterator.BufferNext() == "b", "Init lost its text.");
        }
        using Utf8Symbol none = Utf8Symbol.Null();
        Require.Throws<InvalidOperationException>(() => { using var empty = new NCollection_UtfIterator_char_(none); }); // The bridge's null-object check.
    }

    private static Handle_MoniTool_Timer Named(string name) { using Utf8Symbol symbol = Utf8Symbol.Intern(name); return Handle_MoniTool_Timer.Timer(symbol); }

    private static void Timer()
    {
        Handle_MoniTool_Timer.ClearTimers();
        using Handle_MoniTool_Timer first = Named("consumer-timer-é");
        Churn();
        using Handle_MoniTool_Timer again = Named("consumer-timer-é");
        using Handle_MoniTool_Timer other = Named("consumer-timer-2");
        Require.True(first.IsSameHandle(again) && !first.IsSameHandle(other), "The timer was not found by its name.");
        using (Utf8Symbol name = Utf8Symbol.Intern("consumer-timer-é")) { Handle_MoniTool_Timer.Start(name); Handle_MoniTool_Timer.Stop(name); }
        Require.True(first.Count() == 1, "Start and Stop used another timer.");
        Churn();
        Require.True(Handle_MoniTool_Timer.DumpTimers().Contains("consumer-timer-2"), "The dictionary lost a name.");
        Handle_MoniTool_Timer.ClearTimers();
    }

    private static void ArrayStream()
    {
        using Utf8Symbol text = Utf8Symbol.Intern("é12");  // 4 bytes
        using (var buffer = new Standard_ArrayStreamBuffer(text, 4)) { buffer.Init(text, 2); }
        Require.Throws<ArgumentOutOfRangeException>(() => { using var buffer = new Standard_ArrayStreamBuffer(text, 5); });
        using var kept = new Standard_ArrayStreamBuffer(text, 0);
        Require.Throws<ArgumentOutOfRangeException>(() => kept.Init(text, 5));
    }

    // Only the Linux libraries export LDOM_XmlReader's members (D183), so they are reached by name. The reader keeps a
    // reference to its error string, so it is made by Create, which keeps the string's proxy (D186).
    private static void LdomReader()
    {
        MethodInfo? read = typeof(LDOM_XmlReader).GetMethod("ReadRecord"), parse = typeof(LDOM_XmlReader).GetMethod("getInteger"),
                    create = typeof(LDOM_XmlReader).GetMethod("Create", BindingFlags.Public | BindingFlags.Static,
                                                              [typeof(Handle_LDOM_MemManager), typeof(TCollection_AsciiString)]);
        if (!OperatingSystem.IsLinux())
        {
            Require.True(read is null && parse is null && create is null, "Windows does not export these members.");
            return;
        }
        using var error = new TCollection_AsciiString();
        using Handle_LDOM_MemManager memory = Handle_LDOM_MemManager.Create(20000);
        object reader = create!.Invoke(null, [memory, error])!;
        using var data = new LDOM_OSStream(1024);
        using var input = new NativeMemoryStream();
        input.Reset("<a b=\"12\">text</a>"u8.ToArray());
        object?[] arguments = [input, data, true];
        var types = new List<string>();
        do { types.Add(read!.Invoke(reader, arguments)!.ToString()!); } while (types[^1] is not ("XML_EOF" or "XML_UNKNOWN") && types.Count < 9);
        ((IDisposable)reader).Dispose();
        Require.True(types.SequenceEqual(["XML_START_ELEMENT", "XML_TEXT", "XML_END_ELEMENT", "XML_EOF"]) && arguments[2] is false,
                     "The records differ: " + string.Join(",", types));
        using var value = new LDOMBasicString();
        Require.True(parse!.Invoke(null, [value, "-45\" c=", "\" c="]) is false, "The integer text was not recognized.");
        Require.True(parse.Invoke(null, [value, "12x", ""]) is true, "A non-integer text was accepted.");
        Require.Throws<TargetInvocationException>(() => parse.Invoke(null, [value, "123", "4"]));
    }
}
