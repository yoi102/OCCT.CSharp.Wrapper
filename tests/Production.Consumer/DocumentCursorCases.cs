using OCCT;

internal static class DocumentCursorCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("document-child-cursor-copy-and-parent-dispose", Children);
        yield return ("document-filtered-cursor-native-exhaustion", Filtered);
        yield return ("document-attribute-cursor-removed-current-tail", Attributes);
        yield return ("document-node-child-cursor-independent-copies", NodeCursor);
    }

    private static void Children()
    {
        using var data = Handle_TDF_Data.Create();
        using var root = data.Root();
        using var ten = root.FindChild(10);
        using var eleven = ten.FindChild(11);
        using var twenty = root.FindChild(20);
        using var original = new TDF_ChildIterator(root, true);
        original.Next();
        using var copy = new TDF_ChildIterator(original);
        original.Dispose(); ten.Dispose(); eleven.Dispose(); twenty.Dispose(); root.Dispose(); data.Dispose();
        using (var current = copy.Value()) Require.True(current.Tag() == 11, "Copied cursor lost its current document label.");
        copy.NextBrother();
        using (var current = copy.Value()) Require.True(current.Tag() == 20, "NextBrother changed native order.");
        copy.Next();
        using (var current = copy.Value()) Require.True(!copy.More() && current.IsNull(), "Exhausted label must be null.");
        // GuardNoMoreObject is a Standard_DomainError: the established channel maps it to ArgumentException.
        Require.Throws<ArgumentException>(() => copy.Next());
        copy.Dispose(); copy.Dispose();
        Require.Throws<ObjectDisposedException>(() => copy.More());
        Require.Throws<ObjectDisposedException>(() => { using var value = new TDF_ChildIterator(copy); });
        using var empty = new TDF_Label();
        Require.Throws<InvalidOperationException>(() => { using var value = new TDF_ChildIterator(empty); });
    }

    private static void Filtered()
    {
        using var data = Handle_TDF_Data.Create();
        using var root = data.Root();
        using var first = root.FindChild(10);
        using var absent = root.FindChild(20);
        using var last = root.FindChild(30);
        using var a = Handle_TDataStd_Integer.Set(first, 10);
        using var b = Handle_TDataStd_Integer.Set(last, 30);
        using var id = Handle_TDataStd_Integer.GetID();
        using var iterator = new TDF_ChildIDIterator(root, id);
        iterator.NextBrother();
        using var copy = new TDF_ChildIDIterator(iterator);
        iterator.Dispose(); first.Dispose(); absent.Dispose(); last.Dispose(); a.Dispose(); b.Dispose(); root.Dispose(); data.Dispose();
        using var value = copy.Value();
        using var label = value.Label();
        Require.True(copy.More() && label.Tag() == 30, "Filtered native cursor lost its owners.");
        copy.Next(); copy.Next(); copy.NextBrother();
        using var empty = copy.Value();
        Require.True(!copy.More() && empty.IsNull(), "Native exhausted filtered iteration changed.");
        using var keptLabel = value.Label();
        Require.True(keptLabel.Tag() == 30, "Returned attribute depended on the advanced cursor.");
    }

    private static void Attributes()
    {
        using var data = Handle_TDF_Data.Create();
        using var root = data.Root();
        using var integer = Handle_TDataStd_Integer.Create();
        integer.Set(42);
        using var nameText = TCollection_ExtendedString.FromUtf8("cursor");
        using var name = Handle_TDataStd_Name.Create();
        name.Set(nameText);
        using var nameAttribute = name.AsTDF_Attribute();
        using var integerAttribute = integer.AsTDF_Attribute();
        root.AddAttribute(nameAttribute, true);
        root.AddAttribute(integerAttribute, true);
        using var original = new TDF_AttributeIterator(root);
        using var copy = new TDF_AttributeIterator(original);
        using var detached = original.Value();
        root.ForgetAttribute(detached);
        original.Dispose(); detached.Dispose(); integerAttribute.Dispose(); nameAttribute.Dispose();
        integer.Dispose(); name.Dispose(); root.Dispose(); data.Dispose();
        using (var value = copy.Value())
        using (var label = value.Label()) Require.True(copy.More() && label.IsNull(), "Removed current native attribute was released.");
        copy.Next();
        using var next = copy.Value();
        using var tail = Handle_TDataStd_Integer.DownCast(next);
        using var tailLabel = next.Label();
        Require.True(!tail.IsNull() && tail.Get() == 42 && !tailLabel.IsNull(), "Removed current attribute lost its original native tail.");
        copy.Next(); copy.Next();
        using var empty = copy.Value();
        Require.True(!copy.More() && empty.IsNull(), "Exhausted native attribute Next must remain safe.");
    }

    private static void NodeCursor()
    {
        using var data = Handle_TDF_Data.Create();
        using var root = data.Root();
        using var child = root.FindChild(51);
        using var cursor = new TDF_ChildIterator(root);
        using var node = new XCAFPrs_DocumentNode();
        node.SetField_ChildIter(cursor);
        using var returned = node.GetField_ChildIter();
        cursor.Dispose(); node.Dispose(); child.Dispose(); root.Dispose(); data.Dispose();
        using var current = returned.Value();
        Require.True(returned.More() && current.Tag() == 51, "Node field getter did not return an independent owning cursor.");
    }
}
