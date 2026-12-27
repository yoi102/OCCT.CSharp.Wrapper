#include "Fixture.hxx"
#include "BindingOwners.hxx"
#include "BufferDiagnosticTraits.hxx"
#include <memory>

bool BufferViewFixture::VerifyOffsetLifetime()
{
  // Real nonzero public-base offset. The specialization is generated from
  // this header's actual Clang hierarchy by the production trait function.
  auto* owner=new OffsetDerived;
  try { OCCTBinding::RegisterViewProxy(owner); }
  catch(...) { delete owner;throw; }
  auto* base=static_cast<BufferOwner*>(owner);
  if(static_cast<const void*>(owner)==static_cast<const void*>(base))
  { OCCTBinding::DeleteProxy(owner);throw std::logic_error("Expected a nonzero native public-base offset"); }
  auto view=OCCTBinding::BufferView<double>::Create(base,
    [](const void* pointer)->const double* {return static_cast<const BufferOwner*>(pointer)->Read();},
    [](void* pointer)->double* {return static_cast<BufferOwner*>(pointer)->Write();},
    [](const void* pointer)->size_t {return static_cast<const BufferOwner*>(pointer)->Size();});
  view.SetValue(1,19.);
  const bool correct=base->Read()[1]==19.;
  OCCTBinding::DeleteProxy(owner);
  bool rejected=false;
  try { (void)view.Value(1); } catch(const OCCTBinding::InvalidatedBufferView&) { rejected=true; }
  return correct && rejected;
}
