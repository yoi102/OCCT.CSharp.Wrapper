#ifndef OCCT_FUNCTION_ADDRESS_I
#define OCCT_FUNCTION_ADDRESS_I
// D179: a function-pointer field (the OpenGl_GlFunctions entry-point table) is read
// and assigned as its entry address, a plain C# nint. The generated accessors only
// convert the stored pointer; no wrapper code calls through it. An assigned address
// that is not a function of exactly the field's signature and calling convention is
// undefined behavior when OCCT later calls it, as in C++; 0 stores a null pointer.
%{
#include <cstdint>
#include <type_traits>
namespace OCCTBinding {
using FunctionAddress = std::intptr_t;
}
static_assert(sizeof(OCCTBinding::FunctionAddress) == sizeof(void (*)()), "Function addresses require pointer-sized integers");
%}
%typemap(ctype) OCCTBinding::FunctionAddress "intptr_t"
%typemap(imtype) OCCTBinding::FunctionAddress "nint"
%typemap(cstype) OCCTBinding::FunctionAddress "nint"
%typemap(in) OCCTBinding::FunctionAddress %{ $1 = $input; %}
%typemap(csin) OCCTBinding::FunctionAddress "$csinput"
%typemap(out) OCCTBinding::FunctionAddress %{ $result = $1; %}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::FunctionAddress {
    nint address = $imcall;$excode
    return address;
  }
#endif
