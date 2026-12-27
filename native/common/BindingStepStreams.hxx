#pragma once
#include "BindingGuardErrors.hxx"
#include <STEPControl_Reader.hxx>
#include <XSControl_WorkSession.hxx>
#include <IFSelect_WorkLibrary.hxx>
#include <StepSelect_WorkLibrary.hxx>
#include <typeinfo>

namespace OCCTBinding
{
inline opencascade::handle<IFSelect_WorkLibrary> ReviewedStepStreamLibrary(
  const STEPControl_Reader& reader)
{
  if (typeid(reader) != typeid(STEPControl_Reader))
    throw GuardDomainError("STEP stream borrowing requires a reviewed native reader type");
  const auto session = reader.WS();
  if (session.IsNull()) throw GuardNullObject("Null STEP work session");
  const auto library = session->WorkLibrary();
  // The original reader returns RetVoid for a null library. Preserve that path.
  if (!library.IsNull() && typeid(*library.get()) != typeid(StepSelect_WorkLibrary))
    throw GuardDomainError("STEP stream borrowing requires the reviewed native work library");
  return library;
}
}
