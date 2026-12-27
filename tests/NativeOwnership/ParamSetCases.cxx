// Requires a newly built TKXSBase with the declared source override identity.
// Source-only until the concentrated native/runtime validation stage.
#include <Interface_ParamSet.hxx>
#include <Interface_ParamList.hxx>
#include <Interface_FileParameter.hxx>
#include <Standard_Failure.hxx>
#include <cstring>
#include <stdexcept>
#include <string>
#include <limits>

namespace
{
void Require(bool condition, const char* text)
{
  if (!condition) throw std::runtime_error(text);
}
template<class Action>
void MustFail(Action action)
{
  bool caught = false;
  try { action(); } catch (const Standard_Failure&) { caught = true; }
  Require(caught, "invalid/destroyed ParamSet operation did not fail");
}
}

int main()
{
  Interface_FileParameter empty;
  Require(empty.CValue() == nullptr, "default FileParameter pointer was not initialized");
  MustFail([] { Interface_ParamSet invalid(0); });

  // Both append overloads must retain all previous chain nodes and count once.
  occ::handle<Interface_ParamSet> chain = new Interface_ParamSet(2);
  Interface_FileParameter borrowed;
  borrowed.Init("borrowed", Interface_ParamMisc);
  for (int index = 1; index <= 12; ++index)
  {
    int count = index % 2 ? chain->Append("copied", 6, Interface_ParamMisc, index)
                         : chain->Append(borrowed);
    Require(count == index && chain->NbParams() == index, "over-capacity count is incorrect");
  }
  for (int index = 1; index <= 12; ++index)
    Require(std::strcmp(chain->Param(index).CValue(), index % 2 ? "copied" : "borrowed") == 0,
            "over-capacity append discarded an earlier chain node");
  Require(chain->Params(0, 0)->Length() == 12, "full list omitted chain entries");
  MustFail([&] { chain->Param(0); });
  MustFail([&] { chain->ChangeParam(13); });
  MustFail([&] { chain->SetParam(-1, borrowed); });
  MustFail([&] { chain->Params(2, 12); });

  // Grow a page containing both external references and actual in-page values.
  occ::handle<Interface_ParamSet> mixed = new Interface_ParamSet(10);
  mixed->Append("external", -1, Interface_ParamMisc, 41);
  mixed->Append("local", 5, Interface_ParamMisc, 42);
  const std::string large(220, 'x');
  mixed->Append(large.c_str(), static_cast<int>(large.size()), Interface_ParamMisc, 43);
  Require(std::strcmp(mixed->Param(1).CValue(), "external") == 0, "external pointer was relocated");
  Require(std::strcmp(mixed->Param(2).CValue(), "local") == 0, "internal pointer was not relocated");
  Require(mixed->Param(1).EntityNumber() == 41 && mixed->Param(2).EntityNumber() == 42,
          "relocation changed parameter metadata");
  Require(std::strcmp(mixed->Param(3).CValue(), large.c_str()) == 0, "new copied value differs");

  occ::handle<Interface_ParamSet> alias = new Interface_ParamSet(20);
  const std::string text(90, 'a');
  alias->Append(text.c_str(), 90, Interface_ParamMisc, 0);
  const char* internalInput = alias->Param(1).CValue();
  alias->Append(internalInput, 90, Interface_ParamMisc, 1); // Forces page growth.
  Require(std::strcmp(alias->Param(1).CValue(), text.c_str()) == 0
          && std::strcmp(alias->Param(2).CValue(), text.c_str()) == 0,
          "input alias was read after its old page was released");
  const int beforeInvalid = alias->NbParams();
  MustFail([&] { alias->Append("x", (std::numeric_limits<int>::max)(), Interface_ParamMisc, 0); });
  MustFail([&] { alias->Append(nullptr, 1, Interface_ParamMisc, 0); });
  Require(alias->NbParams() == beforeInvalid, "invalid length changed published count");
  alias->Append(nullptr, 0, Interface_ParamMisc, 0);
  Require(alias->Param(3).CValue() != nullptr && alias->Param(3).CValue()[0] == '\0',
          "zero-length copy must produce non-null empty text");
  alias->Append(nullptr, -1, Interface_ParamMisc, 0);
  Require(alias->Param(4).CValue() == nullptr, "negative-length null borrow changed semantics");

  occ::handle<Interface_ParamSet> deep = new Interface_ParamSet(1);
  for (int index = 1; index <= 10000; ++index)
    Require(deep->Append("x", -1, Interface_ParamMisc, index) == index, "deep chain count differs");
  Require(deep->Param(10000).EntityNumber() == 10000, "deep-chain access differs");
  deep->ChangeParam(10000).SetEntityNumber(7);
  Require(deep->Params(10000, 1)->Value(1).EntityNumber() == 7, "deep-chain slice differs");
  deep.Nullify(); // Unique chain release must not recurse through 10000 frames.

  occ::handle<Interface_ParamSet> sharedList = new Interface_ParamSet(3);
  sharedList->Append("x", -1, Interface_ParamMisc, 0);
  sharedList->Params(0, 0)->Clear();
  MustFail([&] { sharedList->Param(1); });
  MustFail([&] { sharedList->Append("y", 1, Interface_ParamMisc, 0); });
  mixed->Destroy();
  mixed->Destroy();
  Require(mixed->NbParams() == 0, "destroyed ParamSet count did not reset");
  MustFail([&] { mixed->Append(borrowed); });
  MustFail([&] { mixed->Append("x", 1, Interface_ParamMisc, 0); });
  MustFail([&] { mixed->Param(1); });
  MustFail([&] { mixed->Params(0, 0); });
  mixed.Nullify(); // Destructor repeats Destroy after the explicit calls.
}
