#ifndef OCCT_UTF8_EXCEPTION_CALLBACKS_I
#define OCCT_UTF8_EXCEPTION_CALLBACKS_I
%insert(runtime) %{
#include "BindingGuardErrors.hxx"
#include <atomic>
typedef void (SWIGSTDCALL* OCCTNativeOriginCallback)(const char*);
static std::atomic<OCCTNativeOriginCallback> OCCTNativeOriginRouter{nullptr};
extern "C" SWIGEXPORT void SWIGSTDCALL OCCTBinding_RegisterExceptionOrigin(OCCTNativeOriginCallback callback) noexcept {
  OCCTNativeOriginRouter.store(callback);
}
static void SWIGUNUSED OCCT_MarkNativeStandardFailure(const Standard_Failure& error) noexcept {
  try {
    if (dynamic_cast<const OCCTBinding::BindingGuardError*>(&error)) return;
    const auto callback = OCCTNativeOriginRouter.load();
    const char* type = error.ExceptionType();
    if (callback && type) callback(type);
  } catch (...) { /* Metadata failure must never unwind through the C ABI. */ }
}
%}
// Appended after SWIG 4.5.1's standard helper initialization. Keep the same
// native registration functions and pending state, with explicit UTF-8 message
// and parameter-name marshaling instead of the platform's ANSI default.
%pragma(csharp) imclasscode=%{
  protected class Utf8ExceptionHelper {
    [global::System.Runtime.InteropServices.UnmanagedFunctionPointer(global::System.Runtime.InteropServices.CallingConvention.Winapi)]
    private delegate void NativeOriginDelegate(global::System.IntPtr nativeType);
    private static readonly NativeOriginDelegate nativeOrigin = MarkNativeOrigin;
    [global::System.Runtime.InteropServices.DllImport("$dllimport", EntryPoint="OCCTBinding_RegisterExceptionOrigin", CallingConvention=global::System.Runtime.InteropServices.CallingConvention.Winapi)]
    private static extern void RegisterOrigin(NativeOriginDelegate callback);
    private static void MarkNativeOrigin(global::System.IntPtr nativeType) {
      try {
        var error = SWIGPendingException.Retrieve();
        if (error == null) return;
        // Restore the same pending object before allocating metadata. No TLS
        // origin cache survives to contaminate a later exception or module.
        SWIGPendingException.Set(error);
        var type = global::System.Runtime.InteropServices.Marshal.PtrToStringUTF8(nativeType);
        if (type == null) return;
        error.Data["OCCT.Native.Type"] = type;
        error.Data["OCCT.Native.StandardFailure"] = true;
      } catch { /* Preserve the translated exception if metadata allocation fails. */ }
    }
    public delegate void MessageDelegate(
      [global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPUTF8Str)] string message);
    public delegate void ArgumentDelegate(
      [global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPUTF8Str)] string message,
      [global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPUTF8Str)] string paramName);
    static readonly MessageDelegate[] messages = {
      m => SWIGPendingException.Set(new global::System.ApplicationException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.ArithmeticException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.DivideByZeroException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.IndexOutOfRangeException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.InvalidCastException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.InvalidOperationException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.IO.IOException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.NullReferenceException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.OutOfMemoryException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.OverflowException(m, SWIGPendingException.Retrieve())),
      m => SWIGPendingException.Set(new global::System.SystemException(m, SWIGPendingException.Retrieve()))
    };
    static readonly ArgumentDelegate[] arguments = {
      (m, p) => SWIGPendingException.Set(new global::System.ArgumentException(m, p, SWIGPendingException.Retrieve())),
      (m, p) => { var e = SWIGPendingException.Retrieve(); if (e != null) m += " Inner Exception: " + e.Message;
                  SWIGPendingException.Set(new global::System.ArgumentNullException(p, m)); },
      (m, p) => { var e = SWIGPendingException.Retrieve(); if (e != null) m += " Inner Exception: " + e.Message;
                  SWIGPendingException.Set(new global::System.ArgumentOutOfRangeException(p, m)); }
    };
    [global::System.Runtime.InteropServices.DllImport("$dllimport", EntryPoint="SWIGRegisterExceptionCallbacks_$module")]
    static extern void Register(MessageDelegate a, MessageDelegate b, MessageDelegate c, MessageDelegate d,
                                MessageDelegate e, MessageDelegate f, MessageDelegate g, MessageDelegate h,
                                MessageDelegate i, MessageDelegate j, MessageDelegate k);
    [global::System.Runtime.InteropServices.DllImport("$dllimport", EntryPoint="SWIGRegisterExceptionArgumentCallbacks_$module")]
    static extern void RegisterArguments(ArgumentDelegate a, ArgumentDelegate b, ArgumentDelegate c);
    static Utf8ExceptionHelper() {
      Register(messages[0], messages[1], messages[2], messages[3], messages[4], messages[5],
               messages[6], messages[7], messages[8], messages[9], messages[10]);
      RegisterArguments(arguments[0], arguments[1], arguments[2]);
      RegisterOrigin(nativeOrigin);
    }
  }
  protected static Utf8ExceptionHelper utf8ExceptionHelper = new Utf8ExceptionHelper();
%}
#endif
