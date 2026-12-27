#ifndef OCCT_NATIVE_LONG_I
#define OCCT_NATIVE_LONG_I
// Stable C# Int64/UInt64 contract on LLP64 and LP64. Never alias a 64-bit
// managed ref to a Windows 32-bit native long reference.
%{
#include <limits>
template<class Native, class Abi> struct OCCTScalarWriteBack
{
  Native* source = nullptr;
  Abi* destination = nullptr;
  ~OCCTScalarWriteBack() noexcept
  {
    if (source && destination) *destination = static_cast<Abi>(*source);
  }
};
%}

%define OCCT_NATIVE_LONG(TYPE, ABI, MANAGED)
%apply ABI { TYPE };
%apply ABI &INPUT { const TYPE & };
%apply ABI &INOUT { TYPE & };
%typemap(ctype) TYPE "ABI"
%typemap(imtype) TYPE "MANAGED"
%typemap(cstype) TYPE "MANAGED"
%typemap(in, canthrow=1) TYPE {
  if ($input < static_cast<ABI>((std::numeric_limits<TYPE>::min)()) ||
      $input > static_cast<ABI>((std::numeric_limits<TYPE>::max)())) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Value does not fit native TYPE on this platform", "$1_name");
    return $null;
  }
  $1 = static_cast<TYPE>($input);
}
%typemap(in, canthrow=1) const TYPE & (TYPE nativeValue) {
  if ($input < static_cast<ABI>((std::numeric_limits<TYPE>::min)()) ||
      $input > static_cast<ABI>((std::numeric_limits<TYPE>::max)())) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Value does not fit native TYPE on this platform", "$1_name");
    return $null;
  }
  nativeValue = static_cast<TYPE>($input);
  $1 = &nativeValue;
}
%typemap(in, canthrow=1) TYPE & (TYPE nativeValue, OCCTScalarWriteBack<TYPE, ABI> writeBack) {
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "Missing native scalar reference", "$1_name");
    return $null;
  }
  if (*$input < static_cast<ABI>((std::numeric_limits<TYPE>::min)()) ||
      *$input > static_cast<ABI>((std::numeric_limits<TYPE>::max)())) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Value does not fit native TYPE on this platform", "$1_name");
    return $null;
  }
  nativeValue = static_cast<TYPE>(*$input);
  $1 = &nativeValue;
  writeBack.source = &nativeValue;
  writeBack.destination = $input;
}
%enddef

OCCT_NATIVE_LONG(long, long long, long)
OCCT_NATIVE_LONG(unsigned long, unsigned long long, ulong)
#endif
