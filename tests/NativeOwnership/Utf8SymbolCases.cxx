#include "Utf8Symbols.hxx"
#include <Draw_Drawable3D.hxx>
#include <cstring>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace
{
void Require(bool value, const char* message)
{
  if (!value) throw std::runtime_error(message);
}
struct NativeBorrower
{
  const char* name = nullptr;
  void Name(const char* value) noexcept { name = value; }
};
class Drawable final : public Draw_Drawable3D
{
public:
  Drawable() = default;
  Drawable(const Drawable&) = default;
  void DrawOn(Draw_Display&) const override {}
  void Name(const char* const value) override
  {
    ++calls;
    Draw_Drawable3D::Name(value);
  }
  int calls = 0;
};
}

int main()
{
  using OCCTBinding::Utf8Symbol;
  const auto initial = Utf8Symbol::InternedCount();
  const auto initialBytes = Utf8Symbol::InternedBytes();
  NativeBorrower original;
  const char* address = nullptr;
  {
    auto token = Utf8Symbol::Intern("symbol-lifetime-case");
    original.Name(token.CString());
    address = token.CString();
    auto alias = token;
    Require(alias.CString() == address, "value copy changed symbol identity");
  }
  NativeBorrower nativeCopy = original;
  Require(std::strcmp(nativeCopy.name, "symbol-lifetime-case") == 0, "native borrower lost bytes after wrapper destruction");
  auto again = Utf8Symbol::Intern("symbol-lifetime-case");
  Require(again.CString() == address, "equal symbols were not deduplicated");
  Require(Utf8Symbol::InternedCount() == initial + 1, "duplicate intern grew the pool");
  Require(Utf8Symbol::InternedBytes() == initialBytes + std::strlen(address) + 1, "payload accounting differs");
  occ::handle<Drawable> drawable = new Drawable;
  occ::handle<Draw_Drawable3D> externalHolder = drawable;
  {
    const auto token = Utf8Symbol::Intern("symbol-native-drawable");
    externalHolder->Name(token.CString());
  }
  Require(drawable->calls == 1, "original native virtual setter was bypassed");
  occ::handle<Drawable> drawableCopy = new Drawable(*drawable);
  drawable.Nullify();
  Require(std::strcmp(externalHolder->Name(), "symbol-native-drawable") == 0,
          "external native Handle lost name after symbol/source proxy lifetime");
  externalHolder.Nullify();
  Require(std::strcmp(static_cast<const Draw_Drawable3D&>(*drawableCopy).Name(), "symbol-native-drawable") == 0,
          "native shallow drawable copy lost its name");
  for (int index = 0; index < 10000; ++index)
    Utf8Symbol::Intern("symbol-rehash-" + std::to_string(index));
  Require(address == again.CString() && std::strcmp(address, "symbol-lifetime-case") == 0, "rehash invalidated a retained pointer");
  original.Name(Utf8Symbol::Null().CString());
  Require(original.name == nullptr && nativeCopy.name == address, "rebinding affected a native copy");
  auto empty = Utf8Symbol::Intern("");
  Require(!empty.IsNull() && empty.CString() != nullptr && !empty.Get().isNull && empty.Get().bytes.empty(), "empty symbol collapsed to null");
  Require(Utf8Symbol::Null().IsNull() && Utf8Symbol::Null().Get().isNull, "null symbol collapsed to empty");
  const auto countBeforeNul = Utf8Symbol::InternedCount();
  bool rejected = false;
  try { Utf8Symbol::Intern(std::string("a\0b", 3)); }
  catch (const std::invalid_argument&) { rejected = true; }
  Require(rejected && Utf8Symbol::InternedCount() == countBeforeNul, "embedded NUL changed the pool or was accepted");
  const auto countBeforeThreads = Utf8Symbol::InternedCount();
  std::vector<std::thread> workers;
  for (int worker = 0; worker < 4; ++worker)
    workers.emplace_back([] {
      for (int iteration = 0; iteration < 10000; ++iteration)
        Utf8Symbol::Intern("symbol-parallel-deduplication");
    });
  for (auto& worker : workers) worker.join();
  Require(Utf8Symbol::InternedCount() == countBeforeThreads + 1, "parallel intern did not deduplicate");
}
