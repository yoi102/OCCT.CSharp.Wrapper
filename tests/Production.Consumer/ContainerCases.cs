using OCCT;

internal static class ContainerCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("indexed-shape-map-preserves-native-hasher", ShapeMap);
        yield return ("label-datamap-retains-key-and-value-documents", LabelDataMap);
    }

    private static void ShapeMap()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = builder.Shape();
        using var reversed = shape.Reversed();
        using var map = new NCollection_IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher();
        Require.True(map.Add(shape) == 1, "First native map index must be 1.");
        Require.True(map.Add(reversed) == 1, "ShapeMapHasher ignores orientation, preserving OCCT IsSame semantics.");
        Require.True(map.Extent() == 1, "Reversed partner should not add a second native key.");
        using var copiedMap = new NCollection_IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher(map);
        using var result = copiedMap.FindKey(1);
        Require.True(result.IsSame(shape), "Copied key must preserve native shape identity.");
        map.Clear(); copiedMap.Dispose(); shape.Dispose(); reversed.Dispose(); builder.Dispose();
        ModelingCases.Volume(result, 6000);
        Require.Throws<ArgumentOutOfRangeException>(() => { using var missing = map.FindKey(0); });
    }

    private static void LabelDataMap()
    {
        using var format = TCollection_ExtendedString.FromUtf8("BinOcaf");
        using var keyDocument = Handle_TDocStd_Document.Create(format);
        using var valueDocument = Handle_TDocStd_Document.Create(format);
        using var keyRoot = keyDocument.Main();
        using var valueRoot = valueDocument.Main();
        using var key = keyRoot.FindChild(41);
        using var value = valueRoot.FindChild(73);
        using var replacement = valueRoot.FindChild(74);
        using var map = new NCollection_DataMap_TDF_Label_TDF_Label();
        Require.True(map.Bind(key, value), "First Bind must return true.");
        Require.True(!map.Bind(key, replacement), "Rebinding must retain native false status while replacing value.");
        Require.True(!map.TryBind(key, value), "TryBind must leave the existing value unchanged.");
        using var snapshot = map.KeysSnapshot();
        using var copied = new NCollection_DataMap_TDF_Label_TDF_Label(map);
        keyDocument.Dispose(); valueDocument.Dispose(); keyRoot.Dispose(); valueRoot.Dispose();
        key.Dispose(); value.Dispose(); replacement.Dispose();
        map.Clear(); map.Dispose();
        using var retainedKey = snapshot.Value(1);
        snapshot.Dispose();
        using var retainedValue = copied.Find(retainedKey);
        Require.True(retainedKey.Tag() == 41 && retainedValue.Tag() == 74, "Map lost key/value backing Data.");
        Require.True(copied.UnBind(retainedKey), "UnBind must preserve the native result.");
        // OCCT Standard_NoSuchObject derives from Standard_DomainError, which
        // the shared exception boundary maps to ArgumentException.
        Require.Throws<ArgumentException>(() => { using var absent = copied.Find(retainedKey); });
        Require.True(copied.Bind(retainedKey, retainedValue), "Map must recover after missing-key failure.");
        using var recovered = copied.Find(retainedKey);
        Require.True(recovered.Tag() == 74, "Recovered lookup lost the original value.");
        copied.Dispose();
        using var attribute = Handle_TDataStd_Integer.Set(retainedValue, 912);
        Require.True(attribute.Get() == 912, "Copied result must survive map and document disposal.");
    }
}
