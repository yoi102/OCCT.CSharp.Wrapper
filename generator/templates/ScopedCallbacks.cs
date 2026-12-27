using System;
using System.Collections.Generic;
using System.Runtime.ExceptionServices;
using System.Runtime.InteropServices;

namespace OCCT;

/// <summary>A callback target that can be pinned by a synchronous native call scope.</summary>
public abstract class ScopedCallbackRegistration : IDisposable
{
    private readonly object sync = new();
    private bool disposed;
    private int leases;
    internal readonly ulong NativeId;
    internal readonly uint NativeKind;

    internal ScopedCallbackRegistration(ulong id, uint kind)
    {
        NativeId = id;
        NativeKind = kind;
        ScopedCallbackScope.EnsureRouter();
    }

    internal IDisposable Acquire()
    {
        lock (sync)
        {
            ObjectDisposedException.ThrowIf(disposed, this);
            if (leases != 0) throw new InvalidOperationException("A callback registration is already in use.");
            IDisposable pin = PinNative(); // Independent owning Handle, not GC.KeepAlive of the same proxy.
            leases = 1;
            return pin;
        }
    }

    internal void ReleaseLease()
    {
        lock (sync) { leases = 0; }
    }

    internal abstract void Dispatch(ulong context, bool segment);
    internal abstract IDisposable PinNative();
    internal abstract void ReleaseNative();

    public void Dispose()
    {
        lock (sync)
        {
            if (disposed) return;
            if (leases != 0) throw new InvalidOperationException("A callback registration cannot be disposed during an active native invocation.");
            ScopedCallbackTransport.Disable(NativeId);
            disposed = true;
            ReleaseNative();
        }
        GC.SuppressFinalize(this);
    }
}

/// <summary>Owns a tool Handle and callback; attach Tool through the ordinary OCCT setter.</summary>
public sealed class ScopedCallbackRegistration<TTool> : ScopedCallbackRegistration where TTool : class, IDisposable
{
    private readonly TTool tool;
    private readonly Func<IDisposable> pin;
    private readonly Action<ulong, ulong, bool> callback;

    internal ScopedCallbackRegistration(TTool tool, ulong id, uint kind, Func<IDisposable> pin,
        Action<ulong, ulong, bool> callback) : base(id, kind)
    {
        this.tool = tool;
        this.pin = pin;
        this.callback = callback;
    }

    public TTool Tool => tool;
    internal override IDisposable PinNative() => pin();
    internal override void ReleaseNative() => tool.Dispose();
    internal override void Dispatch(ulong context, bool segment) => callback(NativeId, context, segment);
}

/// <summary>Runs a synchronous native action, pins callback targets and rethrows the original callback error.</summary>
public static class ScopedCallbackScope
{
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int DispatchDelegate(ulong registration, ulong context, uint kind, int segment);
    private static readonly DispatchDelegate Router = Dispatch;
    private static readonly object RouterSync = new();
    private static bool routerRegistered;
    [ThreadStatic] private static Invocation? current;

    private sealed class Invocation
    {
        internal readonly Dictionary<ulong, ScopedCallbackRegistration> Registrations = new();
        internal ExceptionDispatchInfo? CallbackError;
        internal Exception? CallbackFallbackError;
        internal bool InCallback;
        internal uint CallbackKind;
    }

    [DllImport("OCCT.Wrapper.Foundation.Native", EntryPoint = "OCCTBinding_SetScopedCallbackDispatch", CallingConvention = CallingConvention.Cdecl)]
    private static extern void RegisterRouter(DispatchDelegate router);

    internal static void EnsureRouter()
    {
        lock (RouterSync)
        {
            if (routerRegistered) return;
            RegisterRouter(Router);
            routerRegistered = true;
        }
    }

    internal static void ValidateSynchronous(Delegate callback)
    {
        foreach (Delegate part in callback.GetInvocationList())
            if (part.Method.IsDefined(typeof(System.Runtime.CompilerServices.AsyncStateMachineAttribute), false))
                throw new InvalidOperationException("Scoped native callbacks require synchronous delegates.");
    }

    private static int Dispatch(ulong registration, ulong context, uint kind, int segment)
    {
        Invocation? invocation = current;
        if (invocation is null) return 1;
        try
        {
            if (invocation.CallbackFallbackError is not null) return 1;
            if (invocation.InCallback && !(IsPersistenceKind(kind) && IsPersistenceKind(invocation.CallbackKind))
                || !invocation.Registrations.TryGetValue(registration, out var target)
                || target.NativeKind != kind)
                throw new InvalidOperationException("Invalid, reentrant or expired native callback registration.");
            bool previousInCallback = invocation.InCallback;
            uint previousKind = invocation.CallbackKind;
            invocation.InCallback = true;
            invocation.CallbackKind = kind;
            try { target.Dispatch(context, segment != 0); }
            finally { invocation.InCallback = previousInCallback; invocation.CallbackKind = previousKind; }
            return 0;
        }
        catch (Exception error)
        {
            // Never unwind a managed exception across reverse P/Invoke. Keep
            // its exact identity/stack for the outer Invoke, including when an
            // OCCT catch converts native failure to a status and continues.
            invocation.CallbackFallbackError ??= error;
            try { invocation.CallbackError ??= ExceptionDispatchInfo.Capture(error); }
            catch { /* The original exception reference is retained even if EDI allocation fails. */ }
            return 1;
        }
    }

    private static bool IsPersistenceKind(uint kind) => kind >= 1000 && kind <= 1024;

    public static void Invoke(Action action, params ScopedCallbackRegistration[] registrations)
    {
        ArgumentNullException.ThrowIfNull(action);
        ValidateSynchronous(action);
        Invoke(() => { action(); return true; }, registrations);
    }

    public static TResult Invoke<TResult>(Func<TResult> action, params ScopedCallbackRegistration[] registrations)
    {
        ArgumentNullException.ThrowIfNull(action);
        ArgumentNullException.ThrowIfNull(registrations);
        ValidateSynchronous(action);
        if (current is not null) throw new InvalidOperationException("Nested or reentrant scoped callback invocations are not supported.");
        if (typeof(System.Threading.Tasks.Task).IsAssignableFrom(typeof(TResult)))
            throw new InvalidOperationException("Scoped native callbacks require a synchronous action.");
        if (typeof(TResult) == typeof(System.Threading.Tasks.ValueTask) || typeof(TResult).IsGenericType &&
            typeof(TResult).GetGenericTypeDefinition() == typeof(System.Threading.Tasks.ValueTask<>))
            throw new InvalidOperationException("Scoped native callbacks do not accept ValueTask actions.");
        EnsureRouter();
        var invocation = new Invocation();
        var leases = new List<(ScopedCallbackRegistration Registration, IDisposable NativePin)>();
        ulong nativeScope = 0;
        TResult result = default!;
        Exception? actionError = null, cleanupError = null;
        current = invocation;
        try
        {
            foreach (var registration in registrations)
            {
                ArgumentNullException.ThrowIfNull(registration);
                if (!invocation.Registrations.TryAdd(registration.NativeId, registration))
                    throw new ArgumentException("Callback registration repeated in one invocation.", nameof(registrations));
                var pin = registration.Acquire();
                try { leases.Add((registration, pin)); }
                catch { try { pin.Dispose(); } finally { registration.ReleaseLease(); } throw; }
            }
            nativeScope = ScopedCallbackTransport.Begin();
            foreach (var registration in invocation.Registrations.Values) ScopedCallbackTransport.Add(nativeScope, registration.NativeId);
            result = action();
        }
        catch (Exception error) { actionError = error; }
        finally
        {
            try
            {
                if (nativeScope != 0) ScopedCallbackTransport.End(nativeScope);
            }
            catch (Exception error) { cleanupError = error; }
            for (int i = leases.Count - 1; i >= 0; --i)
            {
                var lease = leases[i];
                try { lease.NativePin.Dispose(); }
                catch (Exception error) { cleanupError ??= error; }
                finally { lease.Registration.ReleaseLease(); }
            }
            current = null;
        }
        invocation.CallbackError?.Throw();
        if (invocation.CallbackFallbackError is { } originalError) ExceptionDispatchInfo.Throw(originalError);
        if (actionError is not null) ExceptionDispatchInfo.Throw(actionError);
        if (cleanupError is not null) ExceptionDispatchInfo.Throw(cleanupError);
        return result;
    }
}
