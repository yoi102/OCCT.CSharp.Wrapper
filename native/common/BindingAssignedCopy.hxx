#pragma once
#include <memory>
#include <type_traits>
#include <utility>

namespace OCCTBinding
{
// Return carrier for reviewed OCCT values whose copy constructor resets result
// state while copy assignment keeps it (IntRes2d_Intersection and its family).
// The value is default-constructed and then assigned from the original, so the
// published proxy is independent and observes the same native result state.
// Ownership moves to the SWIG out typemap, which registers and tracks it like
// every other owning value proxy.
template <class T> class AssignedCopy
{
  static_assert(std::is_default_constructible_v<T>, "Assigned copy requires default construction");
  static_assert(std::is_copy_assignable_v<T>, "Assigned copy requires copy assignment");
  static_assert(std::is_nothrow_destructible_v<T>, "Assigned copy destruction must not throw");

public:
  AssignedCopy() noexcept = default;
  // SWIG holds the returned carrier in SwigValueWrapper. MSVC reports
  // __cplusplus as 199711L unless /Zc:__cplusplus is given, which selects the
  // wrapper's copying assignment; a copy therefore transfers the sole owner,
  // exactly like a move. The carrier never exists outside one generated call.
  AssignedCopy(const AssignedCopy& theOther) noexcept : myValue(std::move(theOther.myValue)) {}
  AssignedCopy& operator=(const AssignedCopy& theOther) noexcept
  {
    myValue = std::move(theOther.myValue);
    return *this;
  }

  static AssignedCopy From(const T& theOriginal)
  {
    AssignedCopy aResult;
    aResult.myValue.reset(new T());
    *aResult.myValue = theOriginal;
    return aResult;
  }

  T* Release() noexcept { return myValue.release(); }

private:
  mutable std::unique_ptr<T> myValue;
};
} // namespace OCCTBinding
