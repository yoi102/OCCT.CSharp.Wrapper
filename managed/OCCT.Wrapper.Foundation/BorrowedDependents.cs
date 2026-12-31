using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace OCCT;

// D179: a proxy whose native object borrows storage from another proxy (an iterator
// over a container, a view into a graph) is registered here by the generated code.
// The dependent keeps every parent reachable, so a parent's finalizer cannot run
// while the dependent is alive. An explicit Dispose of a parent first disposes every
// live dependent, so later calls on it fail in managed code with
// ObjectDisposedException instead of reaching a dangling native pointer.
// D186: a parent and its dependents can become unreachable together, and the runtime
// finalizes them in any order. Some native destructors still use the parent
// (Message_ProgressScope reports to its indicator), so a parent's finalizer also
// disposes its dependents first.
// Concurrent use of one proxy and its Dispose stays outside the first-phase promise.
internal static class BorrowedDependents
{
    // The handles must outlive the moment the dependents become finalizable, and a WeakReference object
    // could itself be finalized before the parent. They are freed when the parent is disposed or finalized.
    private sealed class Children
    {
        private readonly List<GCHandle> items = new();

        internal void Add(object child)
        {
            lock (items)
            {
                Prune();
                items.Add(GCHandle.Alloc(child, GCHandleType.WeakTrackResurrection));
            }
        }

        internal bool Contains(object child)
        {
            lock (items)
                return items.Exists(handle => ReferenceEquals(handle.Target, child));
        }

        internal List<IDisposable> Take()
        {
            List<IDisposable> live = new();
            lock (items)
            {
                foreach (GCHandle handle in items)
                {
                    if (handle.Target is IDisposable child)
                        live.Add(child);
                    handle.Free();
                }
                items.Clear();
            }
            return live;
        }

        private void Prune()
        {
            // Amortized: a long-lived parent with many short-lived dependents is scanned when the list doubles.
            if (items.Count < limit)
                return;
            items.RemoveAll(static handle =>
            {
                if (handle.Target is not null)
                    return false;
                handle.Free();
                return true;
            });
            limit = Math.Max(16, items.Count * 2);
        }

        private int limit = 16;
        private bool late;

        // A parent that is not a generated proxy never takes the list. Its handles are freed one collection
        // later, because this finalizer may run before the parent's.
        ~Children()
        {
            if (items.Count == 0)
                return;
            if (!late)
            {
                late = true;
                GC.ReRegisterForFinalize(this);
                return;
            }
            foreach (GCHandle handle in items)
                handle.Free();
            items.Clear();
        }
    }

    private sealed class Parents
    {
        internal readonly List<object> Items = new();
    }

    private static readonly ConditionalWeakTable<object, Children> ChildrenOf = new();
    private static readonly ConditionalWeakTable<object, Parents> ParentsOf = new();

    internal static T Register<T>(object? parent, T child) where T : class, IDisposable
        => parent is null ? child : Register(new[] { parent }, child);

    internal static T Register<T>(object?[] parents, T child) where T : class, IDisposable
    {
        if (child is null) throw new ArgumentNullException(nameof(child));
        try
        {
            foreach (object? parent in parents)
            {
                if (parent is null || ReferenceEquals(parent, child))
                    continue;
                Parents owned = ParentsOf.GetOrCreateValue(child);
                lock (owned.Items)
                    owned.Items.Add(parent);
                ChildrenOf.GetOrCreateValue(parent).Add(child);
            }
            return child;
        }
        catch
        {
            child.Dispose();
            throw;
        }
    }

    // D179 batch 4: the receiver's native storage can keep the address of a call argument.
    // A Handle or stream argument is held through its own shared copy, so the caller may
    // dispose its proxy; a value argument has no shared copy, so the receiver becomes its
    // dependent. What is held lives as long as this receiver proxy. Another proxy of the
    // same reference-counted receiver does not extend it.
    internal static T Hold<T>(T receiver, params IDisposable?[] shares) where T : class
    {
        Parents held = ParentsOf.GetOrCreateValue(receiver);
        foreach (IDisposable? share in shares)
        {
            if (share is null)
                continue;
            lock (held.Items)
                held.Items.Add(share);
            // Nobody else knows the shared copy, so only its finalizer can find the receiver here (D186).
            ChildrenOf.GetOrCreateValue(share).Add(receiver);
        }
        return receiver;
    }

    internal static void Depend(object? parent, IDisposable receiver)
    {
        if (parent is null || ReferenceEquals(parent, receiver))
            return;
        Parents owned = ParentsOf.GetOrCreateValue(receiver);
        lock (owned.Items)
        {
            foreach (object item in owned.Items)
                if (ReferenceEquals(item, parent))
                    return;
            owned.Items.Add(parent);
        }
        ChildrenOf.GetOrCreateValue(parent).Add(receiver);
    }

    // D179 batch 6: a move-only native object was (or is about to be) moved out of one proxy
    // into another. Views into the old object would otherwise outlive the storage's new owner;
    // whatever the old proxy depends on or holds now also backs the new one.
    internal static void MoveFrom(object source, object target)
    {
        if (source is null) throw new ArgumentNullException(nameof(source));
        if (ReferenceEquals(source, target))
            return;
        InvalidateChildren(source);
        Inherit(source, target);
    }

    // D186: the target copied the native addresses the source holds, so it depends on the same
    // objects. It does not need the source itself.
    internal static void Inherit(object? source, object target)
    {
        if (source is null || ReferenceEquals(source, target) || !ParentsOf.TryGetValue(source, out Parents? owned))
            return;
        object[] items;
        lock (owned.Items)
            items = owned.Items.ToArray();
        Parents held = ParentsOf.GetOrCreateValue(target);
        foreach (object parent in items)
        {
            if (ReferenceEquals(parent, target))
                continue;
            lock (held.Items)
            {
                if (held.Items.Exists(item => ReferenceEquals(item, parent)))
                    continue;
                held.Items.Add(parent);
            }
            if (target is IDisposable && ChildrenOf.TryGetValue(parent, out Children? children) && children.Contains(source))
                children.Add(target);
        }
    }

    internal static void InvalidateChildren(object parent, bool disposing = true)
    {
        if (!ChildrenOf.TryGetValue(parent, out Children? children))
            return;
        Exception? first = null;
        foreach (IDisposable child in children.Take())
        {
            try { child.Dispose(); }
            catch (Exception error) { first ??= error; }
        }
        if (first is not null && disposing)
            throw first;
    }
}
