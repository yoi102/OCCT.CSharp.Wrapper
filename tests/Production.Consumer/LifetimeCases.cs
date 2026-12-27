using System.Runtime.CompilerServices;
using OCCT;

internal static class LifetimeCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("handle-share-upcast-downcast-parent-disposal", ShareAndCast);
        yield return ("handle-null-and-failed-downcast", NullAndFailedCast);
        yield return ("handle-disposed-receiver-and-argument", DisposedHandle);
        yield return ("shape-copy-and-derived-disposal", ShapeCopy);
        yield return ("brep-builder-compound-retains-shared-child", Compound);
        yield return ("array-bounds-copy-and-independent-element", ArrayCopy);
        yield return ("handle-array-sharing-and-backing-copy", HandleArray);
        yield return ("handle-sequence-sharing-and-null", HandleSequence);
        yield return ("ncollection-handle-adopts-independent-copy", AdoptedCopy);
        yield return ("label-container-survives-document-disposal", LabelContainer);
        yield return ("attribute-base-handle-survives-document-disposal", AttributeOwner);
        yield return ("output-handle-retains-label-data", OutputHandle);
        yield return ("ocaf-transaction-undo-redo", Transactions);
        yield return ("utf8-extended-string-and-ascii-rejection", Strings);
        yield return ("exception-thread-isolation-and-recovery", ThreadErrors);
        yield return ("ten-thousand-handle-lifetimes-and-gc", LifetimeLoop);
    }

    private static Handle_Geom_Line Line()
    {
        using var origin = new gp_Pnt(1, 2, 3);
        using var direction = new gp_Dir(1, 0, 0);
        return Handle_Geom_Line.Create(origin, direction);
    }
    private static void ShareAndCast()
    {
        using var line = Line();
        using var shared = line.Share();
        using var curve = line.AsGeom_Curve();
        using var restored = Handle_Geom_Line.DownCast(curve);
        Require.True(line.IsSameHandle(restored), "DownCast must retain object identity.");
        line.Dispose(); curve.Dispose();
        using var location = new gp_Pnt(10, 20, 30);
        shared.SetLocation(location);
        using var value = restored.Value(2);
        Require.Near(12, value.X()); Require.Near(20, value.Y()); Require.Near(30, value.Z());
    }
    private static void NullAndFailedCast()
    {
        using var empty = new Handle_Geom_Line();
        Require.True(empty.IsNull(), "Default Handle must be null.");
        Require.Throws<InvalidOperationException>(() => { using var value = empty.Value(0); });
        using var line = Line();
        using var curve = line.AsGeom_Curve();
        using var circle = Handle_Geom_Circle.DownCast(curve);
        Require.True(circle.IsNull(), "Incompatible DownCast must preserve the OCCT null result.");
        using var valid = line.Value(0);
        Require.Near(1, valid.X());
    }
    private static void DisposedHandle()
    {
        using var line = Line();
        using var copy = line.Share();
        line.Dispose(); line.Dispose();
        Require.Throws<ObjectDisposedException>(() => line.IsNull());
        Require.Throws<ObjectDisposedException>(() => copy.IsSameHandle(line));
        Require.Throws<ObjectDisposedException>(() => { using var alias = line.AsGeom_Curve(); });
        using var value = copy.Value(0);
        Require.Near(1, value.X());
    }
    private static void ShapeCopy()
    {
        using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var solid = builder.Solid();
        using var copy = new TopoDS_Shape(solid);
        Require.True(copy.IsPartner(solid), "Value copy must share TShape.");
        builder.Dispose(); solid.Dispose(); solid.Dispose();
        Require.Throws<ObjectDisposedException>(() => solid.ShapeType());
        Require.Throws<ObjectDisposedException>(() => copy.IsPartner(solid));
        Require.True(!copy.IsNull(), "Independent shape must survive parent disposal.");
        ModelingCases.Volume(copy, 6000);
    }
    private static void ArrayCopy()
    {
        using var array = new NCollection_Array1_gp_Pnt(-2, 0);
        using var point = new gp_Pnt(3, 4, 5);
        array.SetValue(-2, point); array.SetValue(-1, point); array.SetValue(0, point);
        using var copy = new NCollection_Array1_gp_Pnt(array);
        using var value = copy.Value(-2);
        point.SetX(99); array.Dispose(); copy.Dispose();
        Require.Near(3, value.X());
        using var bounds = new NCollection_Array1_gp_Pnt(1, 1);
        bounds.SetValue(1, point);
        Require.Throws<ArgumentOutOfRangeException>(() => { using var invalid = bounds.Value(0); });
        using var valid = bounds.Value(1); Require.Near(99, valid.X());
    }

    private static void Compound()
    {
        using var builder = new BRep_Builder();
        using var compound = new TopoDS_Compound();
        builder.MakeCompound(compound);
        using var box = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var solid = box.Shape();
        builder.Add(compound, solid);
        solid.Dispose(); box.Dispose(); builder.Dispose();
        ModelingCases.Valid(compound);
        ModelingCases.Volume(compound, 6000);
    }

    private static void HandleArray()
    {
        using var values = Handle_NCollection_HArray1_gp_Pnt.Create(-1, 0);
        using var point = new gp_Pnt(3, 4, 5);
        values.SetValue(-1, point); values.SetValue(0, point);
        using var shared = values.Share();
        using var baseHandle = values.AsStandard_Transient();
        using var restored = Handle_NCollection_HArray1_gp_Pnt.DownCast(baseHandle);
        using var copy = values.Array1();
        Require.True(shared.IsSameHandle(restored), "Handle container DownCast must retain identity.");
        values.Dispose(); baseHandle.Dispose();
        using var changed = new gp_Pnt(17, 4, 5);
        restored.SetValue(-1, changed);
        using var sharedValue = shared.Value(-1);
        using var copiedValue = copy.Value(-1);
        Require.Near(17, sharedValue.X());
        Require.Near(3, copiedValue.X());
        shared.Dispose(); restored.Dispose(); copy.Dispose();
        Require.Near(3, copiedValue.X());
    }

    private static void HandleSequence()
    {
        using var sequence = Handle_NCollection_HSequence_gp_Pnt.Create();
        using var point = new gp_Pnt(7, 8, 9);
        sequence.Append(point);
        using var shared = sequence.Share();
        using var copy = sequence.Sequence();
        sequence.Nullify(); sequence.Dispose();
        Require.True(shared.Length() == 1, "Nullify must release only this Handle wrapper.");
        shared.Clear();
        Require.True(copy.Length() == 1, "Sequence snapshot must be independent.");
        using var copied = copy.Value(1);
        Require.Near(7, copied.X());
        using var empty = new Handle_NCollection_HSequence_gp_Pnt();
        Require.Throws<InvalidOperationException>(() => empty.Length());
    }
    // D181: NCollection_Handle<T>(T*) deletes the object it is given, so the wrapper hands it an independent copy and
    // the argument's proxy keeps its own object (cp96-06: with the proxy's own object, 11 of 12 runs alone ended the
    // process). Both disposal orders, many times, with the argument changed after construction.
    private static void AdoptedCopy()
    {
        using var item = Handle_NCollection_HSequence_int.Create();
        item.Append(5);
        for (int i = 0; i < 200; i++)
        {
            var values = new NCollection_DynamicArray_opencascade_handle_NCollection_HSequence_int___();
            values.Append(item).Dispose();
            var holder = new NCollection_Handle_NCollection_DynamicArray_opencascade_handle_NCollection_HSequence_int____(values);
            values.Append(item).Dispose();
            using (var held = holder.OperatorDereference())
                Require.True(held.Length() == 1, "The handle must hold the copy taken at construction.");
            Require.True(values.Length() == 2, "The argument must keep its own object.");
            if (i % 2 == 0) { values.Dispose(); holder.Dispose(); }
            else
            {
                holder.Dispose();
                using (values) Require.True(values.Length() == 2, "The argument must outlive the handle.");
            }
        }
        Require.True(item.Length() == 1, "The elements are shared handles; the sequence itself is not copied.");
    }

    private static Handle_TDocStd_Document Document()
    {
        using var format = TCollection_ExtendedString.FromUtf8("BinOcaf");
        return Handle_TDocStd_Document.Create(format);
    }
    private static void LabelContainer()
    {
        using var document = Document();
        using var main = document.Main();
        using var label = main.FindChild(17);
        using var labels = new NCollection_Sequence_TDF_Label();
        labels.Append(label);
        document.Dispose(); main.Dispose(); label.Dispose();
        using var retained = labels.Value(1);
        labels.Dispose();
        Require.True(retained.Tag() == 17, "Container result lost its backing TDF_Data.");
        using var value = Handle_TDataStd_Integer.Set(retained, 42);
        Require.True(value.Get() == 42, "Retained label cannot be used after document disposal.");
    }
    private static void AttributeOwner()
    {
        using var document = Document();
        using var main = document.Main();
        using var label = main.FindChild(19);
        using var integer = Handle_TDataStd_Integer.Set(label, 123);
        using var generic = integer.AsStandard_Transient();
        document.Dispose(); main.Dispose(); label.Dispose(); integer.Dispose();
        using var restored = Handle_TDataStd_Integer.DownCast(generic);
        generic.Dispose();
        using var retainedLabel = restored.Label();
        restored.Dispose();
        Require.True(retainedLabel.Tag() == 19, "Base Handle conversion lost the backing data owner.");
    }
    private static void OutputHandle()
    {
        using var document = Document();
        using var main = document.Main();
        using var attribute = Handle_TDataStd_Integer.Set(main, 7);
        using var id = Handle_TDataStd_Integer.GetID();
        using var output = new Handle_TDF_Attribute();
        Require.True(main.FindAttribute(id, output), "FindAttribute did not populate the Handle.");
        document.Dispose(); main.Dispose(); attribute.Dispose();
        using var integer = Handle_TDataStd_Integer.DownCast(output);
        output.Nullify();
        Require.True(integer.Get() == 7, "Output Handle refresh lost its independent owner.");
        using var label = integer.Label();
        integer.Dispose();
        Require.True(label.Tag() == 1, "Returned label was borrowed from a disposed attribute.");
    }
    private static void Transactions()
    {
        using var document = Document();
        document.SetUndoLimit(10);
        using var main = document.Main();
        using var initial = Handle_TDataStd_Integer.Set(main, 10);
        document.NewCommand();
        using var changed = Handle_TDataStd_Integer.Set(main, 20);
        Require.True(document.CommitCommand(), "Expected a nonempty transaction.");
        Require.True(document.Undo(), "Undo failed.");
        Require.True(ReadInteger(main) == 10, "Undo must restore the previous value.");
        Require.True(document.Redo(), "Redo failed.");
        Require.True(ReadInteger(main) == 20, "Redo must restore the committed value.");
    }
    private static int ReadInteger(TDF_Label label)
    {
        using var id = Handle_TDataStd_Integer.GetID();
        using var output = new Handle_TDF_Attribute();
        Require.True(label.FindAttribute(id, output), "Integer attribute is absent.");
        using var integer = Handle_TDataStd_Integer.DownCast(output);
        return integer.Get();
    }
    private static void Strings()
    {
        const string value = "中文 日本語 空格 😀";
        using var text = TCollection_ExtendedString.FromUtf8(value);
        Require.True(text.ToUtf8() == value, "ExtendedString UTF-8 round trip differs.");
        Require.Throws<ArgumentException>(() => { using var ascii = TCollection_AsciiString.FromAscii(value); });
        using var valid = TCollection_AsciiString.FromAscii("OCCT 8");
        Require.True(valid.ToAscii() == "OCCT 8", "ASCII round trip differs.");
    }
    private static void ThreadErrors() => Parallel.For(0, 16, index =>
    {
        using var point = new gp_Pnt(index, 2, 3);
        for (int iteration = 0; iteration < 32; ++iteration)
        {
            Require.Throws<ArgumentOutOfRangeException>(() => point.Coord(0));
            Require.Near(index, point.X());
        }
    });
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference AbandonedProxy()
    {
        var line = Line();
        using var alias = line.Share();
        return new WeakReference(line);
    }
    private static void LifetimeLoop()
    {
        for (int index = 0; index < 10_000; ++index)
        {
            using var line = Line();
            Require.True(line.GetRefCount() == 1, "New line must have one native Handle owner.");
            using var alias = line.Share();
            Require.True(alias.GetRefCount() == 2, "Share must add exactly one native Handle owner.");
            line.Dispose();
            Require.True(alias.GetRefCount() == 1, "Dispose must release its native Handle owner.");
            using var value = alias.Value(index);
            Require.Near(index + 1, value.X());
        }
        WeakReference abandoned = AbandonedProxy();
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        Require.True(!abandoned.IsAlive, "Native tracking must not root the managed proxy.");
        // This proves behavior only. Native leak accounting is a separate gate.
    }
}
