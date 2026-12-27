using System.Text.Json;
using OCCT;

// Source-only fixture. No package/native load and no automatic invocation.
static string Select(string json, string rid)
{
    using JsonDocument document = JsonDocument.Parse(json);
    return DeploymentManifest.Select(document.RootElement, rid).GetProperty("rid").GetString()!;
}

static void Reject<T>(string json, string rid) where T : Exception
{
    try { Select(json, rid); }
    catch (T) { return; }
    throw new InvalidOperationException("Expected " + typeof(T).Name);
}

const string single = """{"schema_version":1,"rid":"win-x64"}""";
const string merged = """
{"schema_version":2,"variants":{
  "win-x64":{"schema_version":1,"rid":"win-x64"},
  "linux-arm64":{"schema_version":1,"rid":"linux-arm64"}
}}
""";
if (Select(single, "win-x64") != "win-x64" || Select(merged, "linux-arm64") != "linux-arm64")
    throw new InvalidOperationException("Wrong selected RID.");
Reject<BadImageFormatException>(merged, "osx-arm64");
Reject<BadImageFormatException>(merged.Replace("\"rid\":\"linux-arm64\"", "\"rid\":\"linux-x64\""), "linux-arm64");
Reject<InvalidOperationException>("""{"schema_version":3}""", "win-x64");
Reject<InvalidOperationException>("""{"schema_version":2,"variants":[]}""", "win-x64");
Reject<InvalidOperationException>("""{"schema_version":2,"variants":{"win-x64":{"schema_version":2,"rid":"win-x64"}}}""", "win-x64");
Reject<InvalidOperationException>("""{"schema_version":2,"variants":{"win-x64":{},"win-x64":{}}}""", "win-x64");
Console.WriteLine("Deployment manifest selection fixtures passed.");
