#ifndef OCCT_ASSIGNED_COPIES_I
#define OCCT_ASSIGNED_COPIES_I
// Reviewed result values copied by default construction plus copy assignment.
// BindingAssignedCopy.hxx is included by every bridge that emits a helper
// returning OCCTBinding::AssignedCopy<T>; %import does not carry %{ %} blocks.
// Publication mirrors the value out typemaps exactly: an untracked value is
// registered as a view root (AutoSafety.i SWIGTYPE out), a retained-owner value
// is additionally tracked with its module owner policy (ownership.py).
namespace OCCTBinding { template<class T> class AssignedCopy; }
%define OCCT_ASSIGNED_COPY_COMMON(T)
%typemap(ctype) OCCTBinding::AssignedCopy< T > "void *"
%typemap(imtype) OCCTBinding::AssignedCopy< T > "global::System.IntPtr"
%typemap(cstype) OCCTBinding::AssignedCopy< T > "$typemap(cstype, T)"
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::AssignedCopy< T > {
    $typemap(cstype, T) ret = new $typemap(cstype, T)($imcall, true);$excode
    return ret;
  }
%enddef
%define OCCT_ASSIGNED_COPY_RETURN(T)
OCCT_ASSIGNED_COPY_COMMON(T)
%typemap(out, canthrow=1) OCCTBinding::AssignedCopy< T > {
  try {
    T* bindingValue = $1.Release();
    try { OCCTBinding::RegisterViewProxy(bindingValue); }
    catch (...) { OCCTBinding::DeleteProxy(bindingValue);throw; }
    $result = bindingValue;
  }
  OCCT_AUTO_CATCH
}
%enddef
%define OCCT_TRACKED_ASSIGNED_COPY_RETURN(T, POLICY)
OCCT_ASSIGNED_COPY_COMMON(T)
%typemap(out, canthrow=1) OCCTBinding::AssignedCopy< T > {
  try {
    T* bindingResult = $1.Release();
    try {
      OCCTBinding::RegisterViewProxy(bindingResult);
      OCCTBinding::TrackProxy< T, POLICY >(bindingResult);
      $result = static_cast<void*>(bindingResult);
    } catch (...) {
      OCCTBinding::DeleteProxy(bindingResult);
      throw;
    }
  }
  OCCT_AUTO_CATCH
}
%enddef
#endif
