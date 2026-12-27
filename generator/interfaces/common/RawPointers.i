#ifndef OCCT_RAW_POINTERS_I
#define OCCT_RAW_POINTERS_I
// D179 batch 4: pointers whose extent or lifetime C++ does not declare. The caller is
// responsible for length, alignment and lifetime (docs/decisions.md). Arrays are pinned
// by the runtime for one call; addresses are plain nint values that the wrapper never
// dereferences, owns or turns into a proxy.
%{
#include <cstdint>
#include <memory>
#include <mutex>
#include <set>
#include <stdexcept>
#include <type_traits>
#include <Standard_Handle.hxx>
namespace OCCTBinding {
using NativeAddress = std::intptr_t;
template<class T> struct ElementPointer { T* data; };
using DoubleArray = ElementPointer<double>;
using SingleArray = ElementPointer<float>;
using Int32Elements = ElementPointer<std::int32_t>;
using UInt32Elements = ElementPointer<std::uint32_t>;
using Int16Elements = ElementPointer<std::int16_t>;
using UInt16Elements = ElementPointer<std::uint16_t>;
using Int64Elements = ElementPointer<long long>;
using UInt64Elements = ElementPointer<unsigned long long>;
using SByteElements = ElementPointer<signed char>;
using ByteElements = ElementPointer<unsigned char>;
// A T*& argument: the pointer is read before and written back after the original call.
template<class T> class AddressReference {
public:
  explicit AddressReference(NativeAddress& address) : myAddress(address), myPointer(reinterpret_cast<T>(address)) {}
  AddressReference(const AddressReference&) = delete;
  AddressReference& operator=(const AddressReference&) = delete;
  ~AddressReference() { myAddress = reinterpret_cast<NativeAddress>(myPointer); }
  T& Pointer() { return myPointer; }
private:
  NativeAddress& myAddress;
  T myPointer;
};
template<class T> NativeAddress ToAddress(T pointer) {
  static_assert(std::is_pointer_v<T>);
  return reinterpret_cast<NativeAddress>(pointer);
}
// A constant `void *` with this value, at an address that stays valid: a template over `void *` keeps the address of
// the argument it was given, and a converted argument is a temporary (D189). One per value, never freed.
inline void* const& PointerSlot(void* value) {
  static std::mutex guard;
  static std::set<void*>& slots = *new std::set<void*>();
  const std::lock_guard<std::mutex> lock(guard);
  return *slots.insert(value).first;
}
// A returned reference-counted object, or null. Zero references mean that no Handle manages it (a member, an
// element of a container, an object that its owner deletes, a static object): one reference, never released,
// keeps the Handles from deleting it. An object that Handles manage has one already and is freed by them (D189).
template<class T> opencascade::handle<std::remove_const_t<T>> HandleOfMember(T* value) {
  auto* const object = const_cast<std::remove_const_t<T>*>(value);
  if (object != nullptr && object->GetRefCount() == 0) object->IncrementRefCounter();
  return opencascade::handle<std::remove_const_t<T>>(object);
}
}
static_assert(sizeof(OCCTBinding::NativeAddress) == sizeof(void*), "Native addresses require pointer-sized integers");
%}
%typemap(ctype) OCCTBinding::NativeAddress "intptr_t"
%typemap(imtype) OCCTBinding::NativeAddress "nint"
%typemap(cstype) OCCTBinding::NativeAddress "nint"
%typemap(in) OCCTBinding::NativeAddress %{ $1 = $input; %}
%typemap(csin) OCCTBinding::NativeAddress "$csinput"
%typemap(out) OCCTBinding::NativeAddress %{ $result = $1; %}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::NativeAddress {
    nint address = $imcall;$excode
    return address;
  }
%typemap(ctype) OCCTBinding::NativeAddress & "intptr_t *"
%typemap(imtype) OCCTBinding::NativeAddress & "ref nint"
%typemap(cstype) OCCTBinding::NativeAddress & "ref nint"
%typemap(in) OCCTBinding::NativeAddress & %{ $1 = $input; %}
%typemap(csin) OCCTBinding::NativeAddress & "ref $csinput"

%define OCCT_RAW_ELEMENTS(NAME, CTYPE, CSTYPE)
%typemap(ctype) OCCTBinding::NAME #CTYPE " *"
%typemap(imtype) OCCTBinding::NAME #CSTYPE "[]"
%typemap(cstype) OCCTBinding::NAME #CSTYPE "[]"
%typemap(in) OCCTBinding::NAME %{ $1 = OCCTBinding::NAME{$input}; %}
%typemap(csin) OCCTBinding::NAME "$csinput"
%enddef
OCCT_RAW_ELEMENTS(DoubleArray, double, double)
OCCT_RAW_ELEMENTS(SingleArray, float, float)
OCCT_RAW_ELEMENTS(Int32Elements, int32_t, int)
OCCT_RAW_ELEMENTS(UInt32Elements, uint32_t, uint)
OCCT_RAW_ELEMENTS(Int16Elements, int16_t, short)
OCCT_RAW_ELEMENTS(UInt16Elements, uint16_t, ushort)
OCCT_RAW_ELEMENTS(Int64Elements, long long, long)
OCCT_RAW_ELEMENTS(UInt64Elements, unsigned long long, ulong)
OCCT_RAW_ELEMENTS(SByteElements, signed char, sbyte)
OCCT_RAW_ELEMENTS(ByteElements, unsigned char, byte)
#endif
