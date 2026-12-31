#ifndef OCCT_AUTOSAFETY_I
#define OCCT_AUTOSAFETY_I
%include "Safety.i"
%include "ExceptionTranslation.i"
%{
#include <type_traits>
#include <utility>
#include "BindingTrace.hxx"
#include "BindingOwners.hxx"
%}

%define OCCT_AUTO_EXCEPTION(TraceAction)
  try {
    OCCTBinding::OwnerCallScope bindingCall;
    bindingCall.Validate();
    try { $action }
    catch (...) { bindingCall.Complete(std::current_exception()); throw; }
    bindingCall.Complete();
    TraceAction
  }
  OCCT_AUTO_CATCH
%enddef

%define OCCT_AUTO_CONSTRUCTOR_EXCEPTION(TraceAction)
  try {
    OCCTBinding::OwnerCallScope bindingCall;
    bindingCall.Validate();
    try { $action }
    catch (...) { bindingCall.Complete(std::current_exception()); throw; }
    OCCTBinding::CompleteConstructor(bindingCall, result);
    TraceAction
  }
  OCCT_AUTO_CATCH
%enddef

%define OCCT_AUTO_DESTRUCTOR_EXCEPTION
  try {
    OCCTBinding::OwnerCallScope bindingCall;
    OCCTBinding::InvalidateViewProxy(arg1);
    try { $action }
    catch (...) { bindingCall.Complete(std::current_exception()); throw; }
    bindingCall.Complete();
  }
  OCCT_AUTO_CATCH
%enddef

// Default C# value conversion executes outside %exception's $action. A native
// copy/assignment or allocation here must not escape through P/Invoke.
%typemap(in, canthrow=1) SWIGTYPE ($&1_type argp) {
  argp = ($&1_ltype)$input;
  if (!argp) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "Attempt to dereference null $1_type", 0);
    return $null;
  }
  try { $1 = *argp; }
  OCCT_AUTO_CATCH
}

%typemap(out, canthrow=1) SWIGTYPE {
  try {
    $1_ltype* bindingValue = new $1_ltype($1);
    try { OCCTBinding::RegisterViewProxy(bindingValue); }
    catch (...) { OCCTBinding::DeleteProxy(bindingValue);throw; }
    $result = bindingValue;
  }
  OCCT_AUTO_CATCH
}

%exception { OCCT_AUTO_EXCEPTION(;) }

// SWIG's overload check includes the injected receiver pointer. Distinguish
// that implicit parameter from an explicit const T& so instance F(T&) and
// static F(T&, T&) both survive with their native names and C# signatures.
// This affects overload analysis only, not marshaling or native argument types.
%typemap(typecheck, precedence=2001) SWIGTYPE *self "";

%typemap(csbody_derived) SWIGTYPE %{
  private global::System.Runtime.InteropServices.HandleRef nativeHandle;
  private global::System.Runtime.InteropServices.HandleRef swigCPtr {
    get {
      if (nativeHandle.Handle == global::System.IntPtr.Zero)
        throw new global::System.ObjectDisposedException(((object)this).GetType().FullName);
      return nativeHandle;
    }
  }
  internal $csclassname(global::System.IntPtr pointer, bool owns)
      : base($imclassname.$csclazznameSWIGUpcast(pointer), owns) {
    nativeHandle = new global::System.Runtime.InteropServices.HandleRef(this, pointer);
  }
  internal static global::System.Runtime.InteropServices.HandleRef getCPtr($csclassname obj) {
    if (obj is null) throw new global::System.ArgumentNullException(nameof(obj));
    return obj.swigCPtr;
  }
%}

%typemap(csdisposing_derived, methodname="Dispose", methodmodifiers="protected", parameters="bool disposing") SWIGTYPE {
    global::OCCT.BorrowedDependents.InvalidateChildren(this, disposing);
    lock (this) {
      try {
        if (nativeHandle.Handle != global::System.IntPtr.Zero && swigCMemOwn) {
          swigCMemOwn = false;
          $imcall;
          if ($imclassname.SWIGPendingException.Pending) {
            var error = $imclassname.SWIGPendingException.Retrieve();
            if (disposing) throw error;
          }
        }
      } finally {
        nativeHandle = new global::System.Runtime.InteropServices.HandleRef(null, global::System.IntPtr.Zero);
        base.Dispose(disposing);
      }
    }
  }
#endif
