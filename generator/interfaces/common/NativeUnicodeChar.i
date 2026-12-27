#ifndef OCCT_NATIVE_UNICODE_CHAR_I
#define OCCT_NATIVE_UNICODE_CHAR_I
// D179: char16_t is one UTF-16 code unit, exactly a C# char (any 16-bit value,
// including a lone surrogate, round-trips unchanged). char32_t is a 32-bit code
// value; C++ does not restrict it to Unicode scalars, so C# keeps it as uint.
// Both cross P/Invoke as fixed-width unsigned integers; references use a local
// copy and write back on scope exit (no aliasing of distinct C++ types).
// Needs OCCTScalarWriteBack from NativeLong.i.

%typemap(ctype) char16_t, const char16_t & "unsigned short"
%typemap(imtype) char16_t, const char16_t & "ushort"
%typemap(cstype) char16_t, const char16_t & "char"
%typemap(csin) char16_t, const char16_t & "(ushort)$csinput"
%typemap(in) char16_t %{ $1 = static_cast<char16_t>($input); %}
%typemap(in) const char16_t & (char16_t nativeUnit) %{ nativeUnit = static_cast<char16_t>($input); $1 = &nativeUnit; %}
%typemap(out) char16_t %{ $result = static_cast<unsigned short>($1); %}
%typemap(out) const char16_t & %{ $result = static_cast<unsigned short>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char16_t, const char16_t & {
    char ret = (char)$imcall;$excode
    return ret;
  }
%typemap(ctype, out="unsigned short") char16_t & "unsigned short *"
%typemap(imtype, out="ushort") char16_t & "ref ushort"
%typemap(cstype, out="char") char16_t & "ref char"
%typemap(csin,
         pre="    ushort nativeUnit_$csinput = (ushort)$csinput;",
         post="      $csinput = (char)nativeUnit_$csinput;") char16_t & "ref nativeUnit_$csinput"
%typemap(in, canthrow=1) char16_t & (char16_t nativeUnit, OCCTScalarWriteBack<char16_t, unsigned short> unitWriteBack) %{
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "Character reference is null", "$1_name");
    return $null;
  }
  nativeUnit = static_cast<char16_t>(*$input);
  $1 = &nativeUnit;
  unitWriteBack.source = &nativeUnit;
  unitWriteBack.destination = $input;
%}
%typemap(out) char16_t & %{ $result = static_cast<unsigned short>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char16_t & {
    char ret = (char)$imcall;$excode
    return ret;
  }
%typecheck(SWIG_TYPECHECK_UINT16) char16_t, const char16_t & ""

%typemap(ctype) char32_t, const char32_t & "unsigned int"
%typemap(imtype) char32_t, const char32_t & "uint"
%typemap(cstype) char32_t, const char32_t & "uint"
%typemap(csin) char32_t, const char32_t & "$csinput"
%typemap(in) char32_t %{ $1 = static_cast<char32_t>($input); %}
%typemap(in) const char32_t & (char32_t nativeCode) %{ nativeCode = static_cast<char32_t>($input); $1 = &nativeCode; %}
%typemap(out) char32_t %{ $result = static_cast<unsigned int>($1); %}
%typemap(out) const char32_t & %{ $result = static_cast<unsigned int>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char32_t, const char32_t & {
    uint ret = $imcall;$excode
    return ret;
  }
%typemap(ctype, out="unsigned int") char32_t & "unsigned int *"
%typemap(imtype, out="uint") char32_t & "ref uint"
%typemap(cstype, out="uint") char32_t & "ref uint"
%typemap(csin) char32_t & "ref $csinput"
%typemap(in, canthrow=1) char32_t & (char32_t nativeCode, OCCTScalarWriteBack<char32_t, unsigned int> codeWriteBack) %{
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "Character reference is null", "$1_name");
    return $null;
  }
  nativeCode = static_cast<char32_t>(*$input);
  $1 = &nativeCode;
  codeWriteBack.source = &nativeCode;
  codeWriteBack.destination = $input;
%}
%typemap(out) char32_t & %{ $result = static_cast<unsigned int>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char32_t & {
    uint ret = $imcall;$excode
    return ret;
  }
%typecheck(SWIG_TYPECHECK_UINT32) char32_t, const char32_t & ""
#endif
