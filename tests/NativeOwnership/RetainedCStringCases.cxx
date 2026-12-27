#include "Utf8Symbols.hxx"
#include <BRepFill_AdvancedEvolved.hxx>
#include <Interface_FileParameter.hxx>
#include <Interface_MSG.hxx>
#include <cstring>
#include <memory>
#include <stdexcept>

namespace
{
void Require(bool value, const char* message)
{
  if (!value) throw std::runtime_error(message);
}

// A typed member pointer in an explicit instantiation reads actual private
// storage for this native fixture; it does not guess layout or change OCCT.
template<class Tag, typename Tag::type Member>
struct FieldReader
{
  friend typename Tag::type Field(Tag) { return Member; }
};
struct EvolvedPath
{
  using type = const char* BRepFill_AdvancedEvolved::*;
  friend type Field(EvolvedPath);
};
template struct FieldReader<EvolvedPath, &BRepFill_AdvancedEvolved::myDebugShapesPath>;
}

int main()
{
  using OCCTBinding::Utf8Symbol;
  BRepFill_AdvancedEvolved evolved;
  Interface_FileParameter parameter;
  {
    const auto path = Utf8Symbol::Intern("retained-path-case/");
    const auto value = Utf8Symbol::Intern("retained-file-parameter-case");
    evolved.SetTemporaryDirectory(path.CString());
    parameter.Init(value.CString(), Interface_ParamMisc);
  }
  BRepFill_AdvancedEvolved copiedEvolved = evolved;
  Interface_FileParameter copiedParameter = parameter;
  parameter.Clear();
  Require(std::strcmp(copiedEvolved.*Field(EvolvedPath{}), "retained-path-case/") == 0,
          "native evolved copy lost path after symbol destruction");
  Require(std::strcmp(copiedParameter.CValue(), "retained-file-parameter-case") == 0,
          "native FileParameter copy lost borrowed value");
  parameter.Init(Utf8Symbol::Null().CString(), Interface_ParamMisc);
  Require(parameter.CValue() == nullptr, "nullable FileParameter input changed semantics");

  // Run this standalone scenario with deterministic native translation mode.
  Interface_MSG::SetMode(false, false);
  std::unique_ptr<Interface_MSG> plain, integer, twoIntegers, real, text, mixed;
  {
    const auto plainKey = Utf8Symbol::Intern("retained-message-case");
    const auto integerKey = Utf8Symbol::Intern("integer=%d");
    const auto twoKey = Utf8Symbol::Intern("pair=%d,%d");
    const auto realKey = Utf8Symbol::Intern("real=%.1f");
    const auto textKey = Utf8Symbol::Intern("text=%s");
    const auto mixedKey = Utf8Symbol::Intern("mixed=%d,%s");
    plain = std::make_unique<Interface_MSG>(plainKey.CString());
    integer = std::make_unique<Interface_MSG>(integerKey.CString(), 7);
    twoIntegers = std::make_unique<Interface_MSG>(twoKey.CString(), 3, 5);
    real = std::make_unique<Interface_MSG>(realKey.CString(), 2.5);
    text = std::make_unique<Interface_MSG>(textKey.CString(), "ok");
    mixed = std::make_unique<Interface_MSG>(mixedKey.CString(), 7, "ok");
  }
  Require(std::strcmp(plain->Value(), "retained-message-case") == 0, "message key lost bytes");
  Require(std::strcmp(integer->Value(), "integer=7") == 0, "integer formatting changed");
  Require(std::strcmp(twoIntegers->Value(), "pair=3,5") == 0, "integer-pair formatting changed");
  Require(std::strcmp(real->Value(), "real=2.5") == 0, "defaulted real formatting changed");
  Require(std::strcmp(text->Value(), "text=ok") == 0, "string formatting changed");
  Require(std::strcmp(mixed->Value(), "mixed=7,ok") == 0, "mixed formatting changed");
  // A native key-only shallow copy owns no formatted buffer; do not infer that
  // formatted Interface_MSG shallow copies are safe from this case.
  Interface_MSG keyCopy = *plain;
  plain.reset();
  Require(std::strcmp(keyCopy.Value(), "retained-message-case") == 0, "key-only native copy lost key");
}
