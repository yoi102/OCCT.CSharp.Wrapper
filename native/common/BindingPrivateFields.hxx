#pragma once

// A compiler-typed pointer-to-member, never an offset/reinterpret_cast. C++17
// permits private names as explicit-instantiation arguments ([temp.explicit]).
// Generated tags are confined to source-hash-reviewed ownership contracts;
// neither tags, member pointers nor object addresses enter the SWIG surface.
namespace OCCTBinding::IteratorStorage
{
template<class Tag, typename Tag::Type Member> struct FieldAccess
{
  friend constexpr typename Tag::Type BindingMember(Tag) noexcept { return Member; }
};
}
