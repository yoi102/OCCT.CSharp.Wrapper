#pragma once

// Native ownership inspection only. Explicit-instantiation arguments may name
// private/protected members in C++17. The compiler retains their real declaring
// type and adjusts inherited member access; no offsets or reinterpreted pointers
// are used. Deduced field types never enter a SWIG declaration or public proxy.
namespace OCCTBinding::OwnerStorage
{
template<class Tag, auto Member> struct FieldAccess
{
  friend const auto& BindingOwnerField(Tag, const typename Tag::Receiver& value) noexcept
  {
    return value.*Member;
  }
};
}
