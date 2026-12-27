#include "OCCTDocumentCursorFixture.hxx"
#include <TDataStd_Integer.hxx>
#include <TDataStd_Name.hxx>
#include <windows.h>
#include <tlhelp32.h>
#include <iostream>
#include <memory>
#include <stdexcept>

namespace
{
using Policy = OCCTBinding::OcafOwnerPolicy;
void Require(bool condition, const char* message) { if (!condition) throw std::runtime_error(message); }
template<class T> struct Dispose { void operator()(T* value) const { OCCTBinding::DeleteProxy(value); } };
template<class T> using Proxy = std::unique_ptr<T, Dispose<T>>;
template<class T> Proxy<T> Track(T* value)
{
  Proxy<T> result(value);
  OCCTBinding::TrackProxy<T, Policy>(value);
  return result;
}
template<class T, class Action> void Call(T* receiver, Action action)
{
  OCCTBinding::RefreshOwnersOnExit<T, Policy> guard(receiver);
  OCCTBinding::OwnerCallScope scope;
  scope.Validate();
  action();
  scope.Complete();
}
void ChildCopyAndReinitialize()
{
  std::cerr << "STEP child construct-data" << std::endl;
  occ::handle<TDF_Data> first = new TDF_Data, second = new TDF_Data;
  auto root = first->Root();
  root.FindChild(10).FindChild(11);
  root.FindChild(20);
  std::cerr << "STEP child track-original" << std::endl;
  auto cursor = Track(new TDF_ChildIterator(root, true));
  Call(cursor.get(), [&] { cursor->Next(); });
  std::cerr << "STEP child track-copy" << std::endl;
  auto copy = Track(new TDF_ChildIterator(*cursor));
  cursor.reset();
  first.Nullify();
  std::cerr << "STEP child original-disposed" << std::endl;
  Require(copy->Value().Tag() == 11, "copy lost its independently retained document");
  Call(copy.get(), [&] { copy->NextBrother(); });
  std::cerr << "STEP child next-brother" << std::endl;
  Require(copy->Value().Tag() == 20, "NextBrother changed native traversal order");
  second->Root().FindChild(30);
  Call(copy.get(), [&] { copy->Initialize(second->Root()); });
  std::cerr << "STEP child reinitialized" << std::endl;
  Require(copy->Value().Tag() == 30, "Initialize did not replace the cursor");
  Call(copy.get(), [&] { copy->Next(); });
  std::cerr << "STEP child exhausted" << std::endl;
  Require(!copy->More() && copy->Value().IsNull(), "exhausted label value must remain null");
  Require(second->GetRefCount() == 1, "exhausted cursor retained an unused document");
}
void ChildIdFilteringAndOwners()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  auto root = data->Root();
  TDataStd_Integer::Set(root.FindChild(10), 10);
  root.FindChild(20);
  TDataStd_Integer::Set(root.FindChild(30), 30);
  auto cursor = Track(new TDF_ChildIDIterator(root, TDataStd_Integer::GetID()));
  Call(cursor.get(), [&] { cursor->NextBrother(); });
  auto copy = Track(new TDF_ChildIDIterator(*cursor));
  cursor.reset(); data.Nullify();
  Require(copy->Value()->Label().Tag() == 30, "filtered copy lost its current attribute or label");
  Call(copy.get(), [&] { copy->Next(); });
  Call(copy.get(), [&] { copy->Next(); copy->NextBrother(); });
  Require(!copy->More() && copy->Value().IsNull(), "native exhausted ChildID Next must remain safe");
}
void RemovedAttributeAndTailOwners()
{
  std::cerr << "STEP attributes construct-data" << std::endl;
  occ::handle<TDF_Data> data = new TDF_Data;
  auto label = data->Root().FindChild(41);
  occ::handle<TDataStd_Name> head = new TDataStd_Name;
  head->Set(TCollection_ExtendedString("first"));
  occ::handle<TDataStd_Integer> tail = new TDataStd_Integer;
  tail->Set(42);
  label.AddAttribute(head, true);
  label.AddAttribute(tail, true);
  head.Nullify(); tail.Nullify();
  std::cerr << "STEP attributes track-cursor" << std::endl;
  auto cursor = Track(new TDF_AttributeIterator(label));
  std::cerr << "STEP attributes track-copy" << std::endl;
  auto copy = Track(new TDF_AttributeIterator(*cursor));
  std::cerr << "STEP attributes track-alias" << std::endl;
  auto alias = Track(new occ::handle<TDF_Attribute>(cursor->Value()));
  std::cerr << "STEP attributes forget" << std::endl;
  Call(alias.get(), [&] { label.ForgetAttribute(*alias); });
  Require((*alias)->Label().IsNull(), "fixture must detach the current native attribute");
  std::cerr << "STEP attributes release-alias" << std::endl;
  alias.reset();
  std::cerr << "STEP attributes release-original" << std::endl;
  cursor.reset();
  std::cerr << "STEP attributes release-data refs=" << data->GetRefCount() << std::endl;
  data.Nullify();
  std::cerr << "STEP attributes validate-copy" << std::endl;
  OCCTBinding::RequireValidProxy(copy.get());
  Require(copy->More() && copy->Value()->Label().IsNull(), "removed current attribute was released");
  std::cerr << "STEP attributes next" << std::endl;
  Call(copy.get(), [&] { copy->Next(); });
  std::cerr << "STEP attributes tail-value" << std::endl;
  auto current = copy->Value();
  Require(!current.IsNull() && current->Label().Tag() == 41, "detached attribute lost the native tail or its Data");
  auto integer = occ::down_cast<TDataStd_Integer>(current);
  Require(!integer.IsNull(), "tail native attribute has an unexpected type");
  Require(integer->Get() == 42, "tail native value differs");
  std::cerr << "STEP attributes exhaust" << std::endl;
  Call(copy.get(), [&] { copy->Next(); copy->Next(); });
  Require(!copy->More() && copy->Value().IsNull(), "native exhausted attribute Next must remain safe");
}
void ReinitializeReleasesOldPins()
{
  occ::handle<TDF_Data> first = new TDF_Data, second = new TDF_Data;
  TDataStd_Integer::Set(first->Root(), 1);
  TDataStd_Integer::Set(second->Root(), 2);
  auto cursor = Track(new TDF_AttributeIterator(first->Root()));
  Call(cursor.get(), [&] { cursor->Initialize(second->Root()); });
  Require(first->GetRefCount() == 1, "Initialize retained the previous document pins");
  second.Nullify();
  Require(occ::down_cast<TDataStd_Integer>(cursor->Value())->Get() == 2, "reinitialized cursor lost new owners");
}
void InvalidAttributeIdentityStopsCursor()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  TDataStd_Integer::Set(data->Root(), 1);
  auto cursor = Track(new TDF_AttributeIterator(data->Root()));
  auto alias = Track(new occ::handle<TDF_Attribute>(cursor->Value()));
  OCCTBinding::InvalidateProxy(alias.get());
  bool rejected = false;
  try { OCCTBinding::RequireValidProxy(cursor.get()); }
  catch (const OCCTBinding::InvalidatedProxy&) { rejected = true; }
  Require(rejected, "cursor ignored the shared attribute identity invalidation");
}
void NativeDefaultStatesAndGeneratedGuards()
{
  auto child = Track(new TDF_ChildIterator);
  auto filtered = Track(new TDF_ChildIDIterator);
  auto attributes = Track(new TDF_AttributeIterator);
  Require(!child->More() && child->Value().IsNull(), "default child state changed");
  Require(!filtered->More() && filtered->Value().IsNull(), "default ChildID state changed");
  Require(!attributes->More() && attributes->Value().IsNull(), "default attribute state changed");
  Call(filtered.get(), [&] { filtered->Next(); filtered->NextBrother(); });
  Call(attributes.get(), [&] { attributes->Next(); });
  OCCTDocumentCursorFixture::CheckNullAndExhaustedGuards();
}
void PrintLoadedModules()
{
  HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, GetCurrentProcessId());
  if (snapshot == INVALID_HANDLE_VALUE) throw std::runtime_error("module snapshot failed");
  MODULEENTRY32W entry{};
  entry.dwSize = sizeof(entry);
  if (!Module32FirstW(snapshot, &entry)) { CloseHandle(snapshot); throw std::runtime_error("module enumeration failed"); }
  do {
    if (entry.szModule[0] == L'T' && entry.szModule[1] == L'K') std::wcout << L"LOADED " << entry.szExePath << L'\n';
  } while (Module32NextW(snapshot, &entry));
  CloseHandle(snapshot);
}
}
int main()
{
  try {
    const std::pair<const char*, void(*)()> cases[] = {
      {"child-copy-reinitialize", ChildCopyAndReinitialize}, {"child-id-filter-owners", ChildIdFilteringAndOwners},
      {"removed-attribute-tail-owners", RemovedAttributeAndTailOwners}, {"reinitialize-releases-pins", ReinitializeReleasesOldPins},
      {"identity-invalidation", InvalidAttributeIdentityStopsCursor}, {"defaults-and-guards", NativeDefaultStatesAndGeneratedGuards}};
    for (const auto& test : cases) {
      std::cerr << "RUN " << test.first << std::endl;
      test.second();
      const auto counts = OCCTBinding::GetRegistryStatistics();
      Require(counts.proxies == 0 && counts.identities == 0 && counts.ownerReferences == 0, "registry did not return to zero");
      std::cout << "PASS " << test.first << std::endl;
    }
    PrintLoadedModules();
    return 0;
  } catch (const Standard_Failure& error) { std::cerr << error.what() << '\n'; }
    catch (const std::exception& error) { std::cerr << error.what() << '\n'; }
  return 1;
}
