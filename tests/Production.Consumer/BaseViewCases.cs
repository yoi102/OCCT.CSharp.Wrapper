// D190: a container or a reference-counted object as another of its C++ base classes, and a list in its iterator class.
using OCCT;

internal static class BaseViewCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("containers-as-their-base-class", Containers);
        yield return ("list-iterator-takes-its-list", ListIterator);
        yield return ("base-view-ends-with-its-source", Lifetime);
        yield return ("handles-as-an-uncounted-base", Handles);
    }

    private static void Containers()
    {
        using var list = new NCollection_List_int();
        using NCollection_BaseList listView = list.AsNCollection_BaseList();
        Require.True(listView.IsEmpty() && listView.Length() == 0, "The view of an empty list is not empty.");
        list.Append(5);
        list.Append(7);
        Require.True(listView.Length() == 2, "The view does not show the list itself.");
        using (var any = NCollection_BaseList_Iterator.Create(listView))
            Require.True(any.More(), "An untyped iterator finds nothing in the list.");

        using var sequence = new NCollection_Sequence_int();
        sequence.Append(1);
        using (NCollection_BaseSequence view = sequence.AsNCollection_BaseSequence())
        {
            sequence.Append(2);
            Require.True(view.Length() == 2 && !view.IsEmpty(), "The view does not show the sequence itself.");
            using var forward = NCollection_BaseSequence_Iterator.Create(view, true);
            forward.Previous();
        }

        using var map = new NCollection_Map_int();
        using NCollection_BaseMap mapView = map.AsNCollection_BaseMap();
        Require.True(map.Add(3) && mapView.Extent() == 1 && mapView.NbBuckets() > 0, "The view does not show the map itself.");
    }

    private static void ListIterator()
    {
        using var list = new NCollection_List_int();
        for (int value = 1; value <= 4; value++) list.Append(value * value);
        int sum = 0;
        using (var item = NCollection_TListIterator_int_.Create(list))
            for (; item.More(); item.Next())
            {
                sum += item.Value();
                item.SetChangeValue(item.Value() + 1);
            }
        Require.True(sum == 30 && list.First() == 2 && list.Last() == 17, $"The iterator read {sum}; the list ends with {list.Last()}.");
        var kept = NCollection_TListIterator_int_.Create(list);
        list.Dispose();
        Require.Throws<ObjectDisposedException>(() => kept.More());
    }

    private static void Lifetime()
    {
        var list = new NCollection_List_int();
        list.Append(1);
        NCollection_BaseList view = list.AsNCollection_BaseList(), copy = NCollection_BaseList.Create(view);
        view.Dispose(); // Does not own the list.
        Require.True(list.Size() == 1, "Disposing the view ended the list.");
        Require.Throws<ObjectDisposedException>(() => copy.Length()); // A copy of the base class shares the nodes.
        NCollection_BaseList second = list.AsNCollection_BaseList();
        var iterator = NCollection_BaseList_Iterator.Create(second);
        list.Dispose();
        Require.Throws<ObjectDisposedException>(() => second.Length());
        Require.Throws<ObjectDisposedException>(() => iterator.More());
        Require.Throws<ObjectDisposedException>(() => list.AsNCollection_BaseList());
    }

    private static void Handles()
    {
        using var none = new Handle_Graphic3d_MediaTextureSet();
        Require.Throws<InvalidOperationException>(() => none.AsMedia_IFrameQueue());
        var textures = Handle_Graphic3d_MediaTextureSet.Create();
        Media_IFrameQueue queue = textures.AsMedia_IFrameQueue();
        using (Handle_Media_Frame frame = queue.LockFrame())
        {
            if (!frame.IsNull()) queue.ReleaseFrame(frame);
        }
        Handle_Media_PlayerContext player = Handle_Media_PlayerContext.Create(queue); // Keeps the address of the queue.
        bool paused = false;
        double progress = -1, duration = -1;
        player.PlaybackState(ref paused, ref progress, ref duration);
        Require.True(progress == 0 && duration == 0, $"A player without input is at {progress} of {duration}.");
        textures.Dispose();
        Require.Throws<ObjectDisposedException>(() => queue.LockFrame());
        Require.Throws<ObjectDisposedException>(() => player.Pause());
    }
}
