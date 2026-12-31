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
            if (disposed) throw new ObjectDisposedException(GetType().FullName);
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

#if NETSTANDARD2_0
    private const string NativeLibraryName = "OCCT.Wrapper.Foundation.Native.dll";
#else
    private const string NativeLibraryName = "OCCT.Wrapper.Foundation.Native";
#endif
    [DllImport(NativeLibraryName, EntryPoint = "OCCTBinding_SetScopedCallbackDispatch", CallingConvention = CallingConvention.Cdecl)]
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

    private readonly struct Lease
    {
        internal readonly ScopedCallbackRegistration Registration;
        internal readonly IDisposable NativePin;

        internal Lease(ScopedCallbackRegistration registration, IDisposable nativePin)
        {
            Registration = registration;
            NativePin = nativePin;
        }
    }

    private static void Rethrow(Exception error)
    {
#if NETSTANDARD2_0
        ExceptionDispatchInfo.Capture(error).Throw();
#else
        ExceptionDispatchInfo.Throw(error);
#endif
    }

    private static bool IsPersistenceKind(uint kind) => kind >= 1000 && kind <= 1024;

    public static void Invoke(Action action, params ScopedCallbackRegistration[] registrations)
    {
        if (action is null) throw new ArgumentNullException(nameof(action));
        ValidateSynchronous(action);
        Invoke(() => { action(); return true; }, registrations);
    }

    public static TResult Invoke<TResult>(Func<TResult> action, params ScopedCallbackRegistration[] registrations)
    {
        if (action is null) throw new ArgumentNullException(nameof(action));
        if (registrations is null) throw new ArgumentNullException(nameof(registrations));
        ValidateSynchronous(action);
        if (current is not null) throw new InvalidOperationException("Nested or reentrant scoped callback invocations are not supported.");
        if (typeof(System.Threading.Tasks.Task).IsAssignableFrom(typeof(TResult)))
            throw new InvalidOperationException("Scoped native callbacks require a synchronous action.");
        string? resultTypeName = typeof(TResult).IsGenericType ? typeof(TResult).GetGenericTypeDefinition().FullName : typeof(TResult).FullName;
        if (resultTypeName is "System.Threading.Tasks.ValueTask" or "System.Threading.Tasks.ValueTask`1")
            throw new InvalidOperationException("Scoped native callbacks do not accept ValueTask actions.");
        EnsureRouter();
        var invocation = new Invocation();
        var leases = new List<Lease>();
        ulong nativeScope = 0;
        TResult result = default!;
        Exception? actionError = null, cleanupError = null;
        current = invocation;
        try
        {
            foreach (var registration in registrations)
            {
                if (registration is null) throw new ArgumentNullException(nameof(registration));
                if (invocation.Registrations.ContainsKey(registration.NativeId))
                    throw new ArgumentException("Callback registration repeated in one invocation.", nameof(registrations));
                invocation.Registrations[registration.NativeId] = registration;
                var pin = registration.Acquire();
                try { leases.Add(new Lease(registration, pin)); }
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
        if (invocation.CallbackFallbackError is { } originalError) Rethrow(originalError);
        if (actionError is not null) Rethrow(actionError);
        if (cleanupError is not null) Rethrow(cleanupError);
        return result;
    }
}
