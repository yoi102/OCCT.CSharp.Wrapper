#ifndef OCCT_SCALARS_I
#define OCCT_SCALARS_I
%include <stdint.i>
%include <typemaps.i>
%include "EnumReferences.i"

%define OCCT_SCALAR_REFERENCE(TYPE)
%apply TYPE &INPUT { const TYPE & };
%apply TYPE &INOUT { TYPE & };
%enddef
OCCT_SCALAR_REFERENCE(bool)
OCCT_SCALAR_REFERENCE(signed char)
OCCT_SCALAR_REFERENCE(unsigned char)
OCCT_SCALAR_REFERENCE(short)
OCCT_SCALAR_REFERENCE(unsigned short)
OCCT_SCALAR_REFERENCE(int)
OCCT_SCALAR_REFERENCE(unsigned int)
%include "NativeLong.i"
%include "NativeChar.i"
%include "NativeUnicodeChar.i"
%include "FunctionAddress.i"
%include "RawPointers.i"
OCCT_SCALAR_REFERENCE(long long)
OCCT_SCALAR_REFERENCE(unsigned long long)
OCCT_SCALAR_REFERENCE(float)
OCCT_SCALAR_REFERENCE(double)

// Every currently planned RID is 64-bit. SWIG must spell size_t/ptrdiff_t as the
// platform does: as a template argument (NCollection_Array1<size_t>) a different
// spelling is a different C++ type. LP64 (linux/osx, -DOCCT_LP64) uses long,
// LLP64 (win-x64) long long. NativeLong.i keeps the managed type 64-bit either way.
#ifdef OCCT_LP64
typedef unsigned long size_t;
typedef long ptrdiff_t;
namespace std {
typedef unsigned long size_t;
typedef long ptrdiff_t;
}
#else
typedef unsigned long long size_t;
typedef long long ptrdiff_t;
namespace std {
typedef unsigned long long size_t;
typedef long long ptrdiff_t;
}
#endif

// SWIG's built-in C# typemaps for size_t are 32-bit (uint) and would truncate sizes,
// capacities and type identities. Every RID here is 64-bit: use the same managed
// ulong/long that overload planning and the overflow checks already assume.
%apply unsigned long long { size_t, std::size_t };
%apply long long { ptrdiff_t, std::ptrdiff_t };
%apply const unsigned long long & { const size_t &, const std::size_t & };
%apply const long long & { const ptrdiff_t &, const std::ptrdiff_t & };
%apply unsigned long long &INOUT { size_t &, std::size_t & };
%apply long long &INOUT { ptrdiff_t &, std::ptrdiff_t & };
#endif
