#pragma once

// Internal type access for exact compiler-observed factory implementations.
// C++17 explicit-instantiation arguments may name private/protected types.
// Public C# declarations never consume these aliases, and no object is created.
namespace OCCTBinding::OwnerStorage
{
template<class T> struct TypeIdentity { using type = T; };

template<class Tag, class T> struct TypeAccess
{
  friend auto BindingOwnerType(Tag) noexcept { return TypeIdentity<T>{}; }
};
}
