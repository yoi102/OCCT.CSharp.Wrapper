#ifndef OCCT_REVIEWED_INPUTS_I
#define OCCT_REVIEWED_INPUTS_I
// Typemaps for source-reviewed inputs (generator/occtwrap/reviewed_inputs.py).
// The general policy still excludes every other raw pointer and bitset; these
// names/types reach SWIG only through a qualified reviewed contract.
// BindingReviewedInputs.hxx is included by each bridge that uses them.

// W1: existing Win32 window handle adopted as a foreign WNT_Window. The
// generator binds by-value pointers without top-level const (type_names.py).
%typemap(ctype) void *theHandle "void *"
%typemap(imtype) void *theHandle "global::System.IntPtr"
%typemap(cstype) void *theHandle "nint"
%typemap(csin) void *theHandle "$csinput"
%typemap(in, canthrow=1) void *theHandle {
  try { $1 = OCCTBinding::RequireWin32Window($input); }
  OCCT_AUTO_CATCH
}

// W5: ShapeProcess::OperationsFlags as a ulong operation mask.
%typemap(ctype) const ShapeProcess::OperationsFlags & "unsigned long long"
%typemap(imtype) const ShapeProcess::OperationsFlags & "ulong"
%typemap(cstype) const ShapeProcess::OperationsFlags & "ulong"
%typemap(csin) const ShapeProcess::OperationsFlags & "$csinput"
%typemap(in, canthrow=1) const ShapeProcess::OperationsFlags & (ShapeProcess::OperationsFlags bindingOperations) {
  try { bindingOperations = OCCTBinding::BitsetFromMask<ShapeProcess::OperationsFlags>($input); }
  OCCT_AUTO_CATCH
  $1 = &bindingOperations;
}
#endif
