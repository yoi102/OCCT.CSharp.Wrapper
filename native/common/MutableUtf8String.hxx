#pragma once
#include <string>
#include <utility>

namespace OCCTBinding
{
// Own the actual std::string used by mutable-reference parameters. This keeps
// native aliasing and mutations (including those before an exception) intact.
// No copy-back allocation occurs after a native owning result is published.
class Utf8String
{
public:
  Utf8String() = default;
  explicit Utf8String(std::string value) : myValue(std::move(value)) {}
  Utf8String(const Utf8String&) = default;
  ~Utf8String() noexcept = default;
  std::string Get() const { return myValue; }
  void Set(std::string value) { myValue = std::move(value); }
  std::string& Mutable() noexcept { return myValue; }
private:
  std::string myValue;
};
}
