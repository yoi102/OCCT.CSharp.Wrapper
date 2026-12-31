#ifndef OCCT_UTF8_POLICY_I
#define OCCT_UTF8_POLICY_I
%include <std_string.i>
%include "ExceptionTranslation.i"
%{
#include <cstdlib>
#include <cstring>
#include <type_traits>
#include "BindingUtf8.hxx"
#include "BindingLifetimes.hxx"
#include "MutableUtf8String.hxx"
#include "ArgumentVectors.hxx"
static_assert(std::is_nothrow_default_constructible_v<std::string> && std::is_nothrow_destructible_v<std::string>,
              "UTF-8 marshaling requires nonthrowing string temporary lifetime");
static_assert(std::is_nothrow_default_constructible_v<OCCTBinding::NullableUtf8>
              && std::is_nothrow_destructible_v<OCCTBinding::NullableUtf8>,
              "Nullable UTF-8 snapshots require nonthrowing temporary lifetime");
static_assert(std::is_nothrow_default_constructible_v<OCCTBinding::CapturedStreamBytes>
              && std::is_nothrow_destructible_v<OCCTBinding::CapturedStreamBytes>,
              "Captured stream bytes require nonthrowing temporary lifetime");
%}
%typemap(ctype) OCCTBinding::CapturedStreamBytes "void *"
%typemap(imtype) OCCTBinding::CapturedStreamBytes "global::System.IntPtr"
%typemap(cstype) OCCTBinding::CapturedStreamBytes "byte[]"
%typemap(out, canthrow=1) OCCTBinding::CapturedStreamBytes {
  void* allocation = OCCTBinding::CopyUtf8Packet($1.bytes);
  if (!allocation) {
    SWIG_CSharpSetPendingException(SWIG_CSharpOutOfMemoryException, "Stream byte allocation failed");
    return $null;
  }
  $result = allocation;
}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::CapturedStreamBytes {
    global::System.IntPtr pointer = $imcall;
    try {
      $excode
      return global::OCCT.Utf8Interop.DecodeBytes(pointer);
    } finally {
      $imclassname.OCCT_FreeUtf8(pointer);
    }
  }
%typemap(ctype) OCCTBinding::NullableUtf8 "void *"
%typemap(imtype) OCCTBinding::NullableUtf8 "global::System.IntPtr"
%typemap(cstype) OCCTBinding::NullableUtf8 "string"
%typemap(out, canthrow=1) OCCTBinding::NullableUtf8 {
  if ($1.isNull) {
    $result = nullptr;
  } else {
    void* allocation = OCCTBinding::CopyUtf8Packet($1.bytes);
    if (!allocation) {
      SWIG_CSharpSetPendingException(SWIG_CSharpOutOfMemoryException, "UTF-8 allocation failed");
      return $null;
    }
    $result = allocation;
  }
}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::NullableUtf8 {
    global::System.IntPtr pointer = $imcall;
    try {
      $excode
      return pointer == global::System.IntPtr.Zero ? null! : global::OCCT.Utf8Interop.Decode(pointer);
    } finally {
      $imclassname.OCCT_FreeUtf8(pointer);
    }
  }
%typemap(in, canthrow=1) std::string {
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "null string", 0);
    return $null;
  }
  try { $1.assign(OCCTBinding::Utf8PacketData($input), OCCTBinding::Utf8PacketLength($input)); }
  OCCT_AUTO_CATCH
}
%typemap(in, canthrow=1) const std::string & (std::string temporary) {
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "null string", 0);
    return $null;
  }
  try { temporary.assign(OCCTBinding::Utf8PacketData($input), OCCTBinding::Utf8PacketLength($input)); $1 = &temporary; }
  OCCT_AUTO_CATCH
}
%typemap(imtype, out="global::System.IntPtr", inattributes="[global::System.Runtime.InteropServices.In, global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPArray, ArraySubType=global::System.Runtime.InteropServices.UnmanagedType.U1)]") const char * "byte[]"
%typemap(csin) const char * "global::OCCT.Utf8Interop.EncodeNullTerminated($csinput)"
%typemap(ctype) std::string "void *"
%typemap(ctype) const std::string & "void *"
%typemap(imtype, out="global::System.IntPtr", inattributes="[global::System.Runtime.InteropServices.In, global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPArray, ArraySubType=global::System.Runtime.InteropServices.UnmanagedType.U1)]") std::string "byte[]"
%typemap(csin) std::string "global::OCCT.Utf8Interop.Encode($csinput)"
%typemap(imtype, inattributes="[global::System.Runtime.InteropServices.In, global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPArray, ArraySubType=global::System.Runtime.InteropServices.UnmanagedType.U1)]") const std::string & "byte[]"
%typemap(csin) const std::string & "global::OCCT.Utf8Interop.Encode($csinput)"
// A mutable native string is an owning reference object. Repeated parameters
// can alias the same object; native mutations survive a translated exception.
%typemap(ctype) std::string & "void *"
%typemap(imtype) std::string & "global::System.Runtime.InteropServices.HandleRef"
%typemap(cstype) std::string & "global::OCCT.Utf8String"
%typemap(csin) std::string & "global::OCCT.Utf8String.getCPtr($csinput)"
%typemap(in, canthrow=1) std::string & {
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "null mutable string", 0);
    return $null;
  }
  $1 = &static_cast<OCCTBinding::Utf8String*>($input)->Mutable();
}
%typecheck(SWIG_TYPECHECK_POINTER) std::string & ""
%typemap(out, canthrow=1) std::string {
  void* allocation = OCCTBinding::CopyUtf8Packet($1);
  if (!allocation) {
    SWIG_CSharpSetPendingException(SWIG_CSharpOutOfMemoryException, "UTF-8 allocation failed");
    return $null;
  }
  $result = allocation;
}
%typemap(csout, excode=SWIGEXCODE) std::string {
    global::System.IntPtr pointer = $imcall;
    try {
      $excode
      return global::OCCT.Utf8Interop.Decode(pointer);
    } finally {
      $imclassname.OCCT_FreeUtf8(pointer);
    }
  }
%typemap(imtype) void *OCCT_utf8Allocation "global::System.IntPtr"
%typemap(cstype) void *OCCT_utf8Allocation "global::System.IntPtr"
%typemap(csin) void *OCCT_utf8Allocation "$csinput"
%csmethodmodifiers OCCT_FreeUtf8 "internal";
%inline %{
void OCCT_FreeUtf8(void* OCCT_utf8Allocation) noexcept { std::free(OCCT_utf8Allocation); }
%}
#endif
