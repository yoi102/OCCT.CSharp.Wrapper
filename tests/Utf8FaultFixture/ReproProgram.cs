using System.Text;
using System.Text.Json;
using OCCT;
if (args.Length != 2 || File.Exists(args[1])) return 2;
string text = "a\0b 汉字 🚀";
bool passed = false;
string? actual = null, error = null;
try
{
    if (args[0] == "embedded-output") { actual = Utf8FixtureFunctions.Embedded(); passed = actual == text; }
    else if (args[0] == "embedded-input") { actual = Utf8FixtureFunctions.EchoValue(text); passed = actual == text; }
    else if (args[0] == "malformed-output")
    {
        try { actual = Utf8FixtureFunctions.Malformed(); }
        catch (DecoderFallbackException) { passed = true; }
    }
    else return 2;
}
catch (Exception exception) { error = exception.GetType().FullName + ": " + exception.Message; }
File.WriteAllText(args[1], JsonSerializer.Serialize(new { status = passed ? "passed" : "failed", mode = args[0], actual, error }, new JsonSerializerOptions { WriteIndented = true }));
return passed ? 0 : 1;
