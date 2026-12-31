using System;
using System.Collections.Generic;
#if NETSTANDARD2_0
using JsonElement = OCCT.MinimalJsonElement;
using JsonProperty = OCCT.MinimalJsonProperty;
using JsonValueKind = OCCT.MinimalJsonValueKind;
#else
using System.Text.Json;
#endif

namespace OCCT;

internal static class DeploymentManifest
{
    // Caller retains the JsonDocument while using the selected element.
    internal static JsonElement Select(JsonElement root, string rid)
    {
        int schema = root.GetProperty("schema_version").GetInt32();
        if (schema == 1) return root;
        if (schema != 2) throw new InvalidOperationException("Unsupported OCCT deployment manifest schema.");
        JsonElement variants = root.GetProperty("variants");
        if (variants.ValueKind != JsonValueKind.Object)
            throw new InvalidOperationException("OCCT multi-RID manifest variants must be an object.");
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (JsonProperty variant in variants.EnumerateObject())
            if (!names.Add(variant.Name)) throw new InvalidOperationException("Duplicate OCCT manifest RID: " + variant.Name);
        if (!variants.TryGetProperty(rid, out JsonElement selected))
            throw new BadImageFormatException($"OCCT package has no deployment variant for {rid}; this process requires {rid}.");
        if (selected.GetProperty("schema_version").GetInt32() != 1)
            throw new InvalidOperationException("OCCT multi-RID variants must contain a single-RID schema 1 manifest.");
        // A nested variant cannot redirect selection to another architecture.
        if (selected.GetProperty("rid").GetString() != rid)
            throw new BadImageFormatException($"OCCT variant targets another RID; this process requires {rid}.");
        return selected;
    }
}
