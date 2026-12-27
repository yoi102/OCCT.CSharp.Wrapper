#pragma once
#include <cstddef>
#include <stdexcept>
#include <type_traits>

namespace OCCTBinding
{
// Owned, zero-initialized native arrays. Elements() is internal C++ only; the
// SWIG input exposes value access, never a pointer or an arbitrary address.
// Passing the same proxy twice preserves native aliasing, including writes
// before a native exception. Copy construction intentionally copies values.
template<class T, std::size_t Extent> class FixedArray
{
  static_assert(Extent > 0 && Extent <= 1024);
  static_assert(std::is_same_v<T,int> || std::is_same_v<T,bool> || std::is_same_v<T,double>);
public:
  using Array = T[Extent];
  FixedArray() noexcept = default;
  FixedArray(const FixedArray&) noexcept = default;
  FixedArray& operator=(const FixedArray&) noexcept = default;
  ~FixedArray() noexcept = default;
  unsigned long long Length() const noexcept { return Extent; }
  T GetValue(long long index) const { return myElements[CheckedIndex(index)]; }
  void SetValue(long long index, T value) { myElements[CheckedIndex(index)] = value; }
  Array& Elements() noexcept { return myElements; }
  const Array& Elements() const noexcept { return myElements; }
private:
  static std::size_t CheckedIndex(long long index)
  {
    if (index < 0 || static_cast<unsigned long long>(index) >= Extent)
      throw std::out_of_range("Fixed array index out of range");
    return static_cast<std::size_t>(index);
  }
  T myElements[Extent]{};
};
using Int32Array3 = FixedArray<int,3>;
using BooleanArray3 = FixedArray<bool,3>;
using DoubleArray2 = FixedArray<double,2>;
static_assert(sizeof(int) == 4 && sizeof(bool) == 1 && sizeof(double) == 8);
}
