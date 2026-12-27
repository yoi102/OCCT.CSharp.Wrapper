#ifndef OCCT_MANUAL_LIFETIME_I
#define OCCT_MANUAL_LIFETIME_I
%{
#include "BindingManualLifetime.hxx"
%}
%rename(NativeTransientLifetime) OCCTBinding::ManualLifetime;
%feature("valuewrapper") OCCTBinding::ManualLifetime;
%exception OCCTBinding::ManualLifetime::~ManualLifetime() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
namespace OCCTBinding {
class ManualLifetime {
public:
  bool IsActive() const;
  int GetRefCount() const;
  opencascade::handle<Standard_Transient> RestoreHandle() const;
};
}
%extend OCCTBinding::ManualLifetime {
  ~ManualLifetime() { OCCTBinding::DeleteProxy($self); }
}
#endif
