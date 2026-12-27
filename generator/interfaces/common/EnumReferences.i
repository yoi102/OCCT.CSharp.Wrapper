#ifndef OCCT_ENUM_REFERENCES_I
#define OCCT_ENUM_REFERENCES_I
// Signed-int32 enum fallback. Other fixed widths receive explicit per-enum
// typemaps from enum_abi.py. Use native temporaries, never pointer reinterpretation.
%typemap(ctype, out="int") enum SWIGTYPE & "int *"
%typemap(imtype, out="int") enum SWIGTYPE & "ref int"
%typemap(cstype, out="$*csclassname") enum SWIGTYPE & "ref $*csclassname"
%typemap(csin,
         pre="    int enumValue_$csinput = (int)$csinput;",
         post="      $csinput = ($*csclassname)enumValue_$csinput;") enum SWIGTYPE & "ref enumValue_$csinput"
%typemap(in) enum SWIGTYPE & ($*1_ltype enumValue) %{
  static_assert(sizeof($*1_ltype) == sizeof(int), "Enum reference width differs from the approved ABI");
  enumValue = static_cast<$*1_ltype>(*$input);
  $1 = &enumValue;
%}
%typemap(argout) enum SWIGTYPE & %{ *$input = static_cast<int>(*$1); %}
// Const enum references already use SWIG's by-value input typemap. Prevent
// the mutable fallback from writing back through that scalar input.
%typemap(argout) const enum SWIGTYPE & ""
%typemap(out) enum SWIGTYPE & %{ $result = static_cast<int>(*$1); %}
%typemap(csout, excode=SWIGEXCODE) enum SWIGTYPE & {
    $*csclassname ret = ($*csclassname)$imcall;$excode
    return ret;
  }
// C# overloads distinguish enum identities even when their P/Invoke storage
// widths are equal. SWIG's pointer precedence compares the native types, as
// its standard C# enum maps do; scalar precedence collapses them and drops APIs.
// This only controls overload comparison, not the scalar ABI above.
%typecheck(SWIG_TYPECHECK_POINTER) enum SWIGTYPE & ""
#endif
