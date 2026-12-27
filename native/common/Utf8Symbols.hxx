#pragma once
#include "BindingOwners.hxx"
#include "BindingUtf8.hxx"
#include <string>

namespace OCCTBinding
{
// An explicit process-lifetime symbol. Disposing a binding proxy destroys only
// its value wrapper: native borrowers and shallow copies keep valid bytes.
// The immutable pool retains one entry per distinct non-null UTF-8 byte string.
class Utf8Symbol
{
public:
  Utf8Symbol() noexcept = default;
  Utf8Symbol(const Utf8Symbol&) noexcept = default;
  ~Utf8Symbol() noexcept = default;
  OCCT_BINDING_API static Utf8Symbol Intern(std::string value);
  static Utf8Symbol Null() noexcept { return {}; }
  bool IsNull() const noexcept { return myValue == nullptr; }
  OCCT_BINDING_API NullableUtf8 Get() const;
  OCCT_BINDING_API static unsigned long long InternedCount();
  // UTF-8 payload plus one terminator per entry, excluding allocator/hash costs.
  OCCT_BINDING_API static unsigned long long InternedBytes();
  // Native-only: absent from SWIG's public declarations.
  const char* CString() const noexcept { return myValue ? myValue->c_str() : nullptr; }
  unsigned long long ByteLength() const noexcept { return myValue ? static_cast<unsigned long long>(myValue->size()) : 0; }
private:
  explicit Utf8Symbol(const std::string* value) noexcept : myValue(value) {}
  const std::string* myValue = nullptr;
};
}
