#ifndef OCCT_NATIVE_CHAR_I
#define OCCT_NATIVE_CHAR_I
// A native char is one octet, not a UTF-16 code unit. Keep the public char
// contract with an explicit UInt16 ABI and reject input outside 0..255.
%typemap(ctype) char, const char & "unsigned short"
%typemap(imtype) char, const char & "ushort"
%typemap(cstype) char, const char & "char"
%typemap(csin) char, const char & "(ushort)$csinput"
%typemap(in, canthrow=1) char %{
  if ($input > 255) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Character does not fit a native octet", "$1_name");
    return $null;
  }
  $1 = static_cast<char>(static_cast<unsigned char>($input));
%}
%typemap(in, canthrow=1) const char & (char nativeChar) %{
  if ($input > 255) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Character does not fit a native octet", "$1_name");
    return $null;
  }
  nativeChar = static_cast<char>(static_cast<unsigned char>($input));
  $1 = &nativeChar;
%}
%typemap(out) char %{ $result = static_cast<unsigned char>($1); %}
%typemap(out) const char & %{ $result = static_cast<unsigned char>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char, const char & {
    char ret = (char)$imcall;$excode
    return ret;
  }
%typemap(ctype, out="unsigned short") char & "unsigned short *"
%typemap(imtype, out="ushort") char & "ref ushort"
%typemap(cstype, out="char") char & "ref char"
%typemap(csin,
         pre="    ushort nativeChar_$csinput = (ushort)$csinput;",
         post="      $csinput = (char)nativeChar_$csinput;") char & "ref nativeChar_$csinput"
%typemap(in, canthrow=1) char & (char nativeChar, OCCTScalarWriteBack<unsigned char, unsigned short> charWriteBack) %{
  if (!$input || *$input > 255) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, "Character reference does not fit a native octet", "$1_name");
    return $null;
  }
  nativeChar = static_cast<char>(static_cast<unsigned char>(*$input));
  $1 = &nativeChar;
  charWriteBack.source = reinterpret_cast<unsigned char*>(&nativeChar);
  charWriteBack.destination = $input;
%}
%typemap(out) char & %{ $result = static_cast<unsigned char>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) char & {
    char ret = (char)$imcall;$excode
    return ret;
  }
%typecheck(SWIG_TYPECHECK_CHAR_PTR) char & ""
#endif
