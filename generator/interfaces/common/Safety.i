// All policy lives in generator inputs; generated sources are never patched.
%{
#include <Standard_Failure.hxx>
#include <Standard_OutOfRange.hxx>
#include <Standard_DomainError.hxx>
#include <exception>
%}
%include "ExceptionCallbacks.i"

%exception {
  try {
    $action
  } catch (const Standard_OutOfRange& error) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, error.what(), "index");
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_DomainError& error) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentException, error.what(), "value");
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_Failure& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpInvalidOperationException, error.what());
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const std::exception& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpApplicationException, error.what());
    return $null;
  } catch (...) {
    SWIG_CSharpSetPendingException(SWIG_CSharpApplicationException, "Unknown native exception");
    return $null;
  }
}

%typemap(csbody) SWIGTYPE %{
  private global::System.Runtime.InteropServices.HandleRef nativeHandle;
  protected bool swigCMemOwn;

  private global::System.Runtime.InteropServices.HandleRef swigCPtr {
    get {
      if (nativeHandle.Handle == global::System.IntPtr.Zero)
        throw new global::System.ObjectDisposedException(((object)this).GetType().FullName);
      return nativeHandle;
    }
  }

  internal $csclassname(global::System.IntPtr pointer, bool owns) {
    swigCMemOwn = owns;
    nativeHandle = new global::System.Runtime.InteropServices.HandleRef(this, pointer);
  }

  internal static global::System.Runtime.InteropServices.HandleRef getCPtr($csclassname obj) {
    if (obj is null) throw new global::System.ArgumentNullException(nameof(obj));
    return obj.swigCPtr;
  }
%}

%typemap(csdisposing, methodname="Dispose", methodmodifiers="protected", parameters="bool disposing") SWIGTYPE {
    // D179, D186: borrowed dependents (iterators/views) are disposed before this owner, in the finalizer too.
    global::OCCT.BorrowedDependents.InvalidateChildren(this, disposing);
    lock (this) {
      if (nativeHandle.Handle == global::System.IntPtr.Zero) return;
      try {
        if (swigCMemOwn) {
          swigCMemOwn = false;
          $imcall;
          if ($imclassname.SWIGPendingException.Pending) {
            var error = $imclassname.SWIGPendingException.Retrieve();
            if (disposing) throw error;
          }
        }
      } finally {
        nativeHandle = new global::System.Runtime.InteropServices.HandleRef(null, global::System.IntPtr.Zero);
      }
    }
  }
