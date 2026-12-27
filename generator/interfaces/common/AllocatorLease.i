#ifndef OCCT_ALLOCATOR_LEASE_I
#define OCCT_ALLOCATOR_LEASE_I
%{
#include "BindingRawStorage.hxx"
%}
%rename(NativeAllocator) OCCTBinding::AllocatorLease;
%feature("valuewrapper") OCCTBinding::AllocatorLease;
%exception OCCTBinding::AllocatorLease::~AllocatorLease() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
namespace OCCTBinding {
class AllocatorLease {
public:
  bool IsActive() const;
  unsigned long long LiveBlocks() const;
  opencascade::handle<NCollection_BaseAllocator> RestoreHandle() const;
};
}
%extend OCCTBinding::AllocatorLease {
  ~AllocatorLease() { OCCTBinding::DeleteProxy($self); }
}
#endif
