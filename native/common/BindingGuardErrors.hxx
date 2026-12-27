#pragma once
#include <Standard_OutOfRange.hxx>
#include <Standard_TypeMismatch.hxx>
#include <Standard_NullObject.hxx>
#include <Standard_DomainError.hxx>
#include <Standard_NoSuchObject.hxx>
#include <Standard_NoMoreObject.hxx>
#include <Standard_ProgramError.hxx>

namespace OCCTBinding
{
// Preserve the established native catch family and .NET mapping while keeping
// binding-authored preconditions distinct from failures thrown by OCCT itself.
class BindingGuardError
{
public:
  virtual ~BindingGuardError() = default;
};
#define OCCT_BINDING_GUARD(Name) \
  class Guard##Name final : public Standard_##Name, public BindingGuardError \
  { public: using Standard_##Name::Standard_##Name; }
OCCT_BINDING_GUARD(OutOfRange);
OCCT_BINDING_GUARD(TypeMismatch);
OCCT_BINDING_GUARD(NullObject);
OCCT_BINDING_GUARD(DomainError);
OCCT_BINDING_GUARD(NoSuchObject);
OCCT_BINDING_GUARD(NoMoreObject);
OCCT_BINDING_GUARD(ProgramError);
#undef OCCT_BINDING_GUARD
}
