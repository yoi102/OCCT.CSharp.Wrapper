#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>
#include <memory>
#include <new>
#include <stdexcept>
#include <type_traits>

namespace OCCTBinding {

// A reference-counted class whose own operator new needs an allocator and whose operator delete
// does not release anything. The virtual destructor selects the operators of this class, so the
// last Handle releases an object created here like any other one.
template <class T>
struct GloballyAllocated : T {
  using T::T;
  static void* operator new(std::size_t bytes) { return ::operator new(bytes); }
  static void operator delete(void* address) { ::operator delete(address); }
};

// A by-value argument of a type without a proxy: the number of an enumerator, or the address of
// an object that the caller guarantees to exist for the call.
template <class T>
T FromAddress(std::intptr_t value) {
  if constexpr (std::is_enum_v<T>) return static_cast<T>(value);
  else {
    if (value == 0) throw std::invalid_argument("A null address is no object");
    return *reinterpret_cast<const T*>(value);
  }
}

// A Handle whose class is not reference counted can only be null.
template <class T>
T NullHandle(bool isNull) {
  if (!isNull) throw std::invalid_argument("This class has no reference-counted objects; pass a null Handle");
  return T();
}

// An initializer list over existing contiguous elements. Both supported standard libraries keep
// two words: first/last in the Microsoft library, first/count in libstdc++.
template <class T, class Array>
std::initializer_list<T> InitializerList(const Array& values) {
  const T* first = values.Length() > 0 ? std::addressof(values.First()) : nullptr;
  const std::size_t count = static_cast<std::size_t>(values.Length());
#if defined(_MSC_VER)
  return std::initializer_list<T>(first, first + count);
#else
  struct Words { const T* first; std::size_t count; } words{first, count};
  std::initializer_list<T> result;
  static_assert(sizeof(words) == sizeof(result) && std::is_trivially_copyable_v<std::initializer_list<T>>);
  std::memcpy(static_cast<void*>(std::addressof(result)), std::addressof(words), sizeof(words));
  return result;
#endif
}

// The values of a counted variadic call. Arguments after the counted ones are never read.
template <class Array>
int VariadicCount(const Array& values) {
  if (values.Length() > 32) throw std::invalid_argument("A variadic call takes 32 values at most");
  return values.Length();
}
template <class Array>
double VariadicItem(const Array& values, int index) {
  return index < values.Length() ? values.Value(values.Lower() + index) : 0.0;
}
template <class Array>
double* VariadicPointer(Array& values, int index) {
  return index < values.Length() ? std::addressof(values.ChangeValue(values.Lower() + index)) : nullptr;
}
template <class Array>
const char* VariadicText(const Array& values, int index) {
  return index < values.Length() ? values.Value(values.Lower() + index).ToCString() : nullptr;
}

} // namespace OCCTBinding
