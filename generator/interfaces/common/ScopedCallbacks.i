#ifndef OCCT_SCOPED_CALLBACKS_I
#define OCCT_SCOPED_CALLBACKS_I
%{
#include "ScopedCallbacks.hxx"
%}
%rename(ScopedCallbackTransport) OCCTBinding::ScopedCallbackTransport;
%typemap(csclassmodifiers) OCCTBinding::ScopedCallbackTransport "internal static class";
%typemap(csbody) OCCTBinding::ScopedCallbackTransport "";
%typemap(csinterfaces) OCCTBinding::ScopedCallbackTransport "";
%typemap(csdispose) OCCTBinding::ScopedCallbackTransport "";
%typemap(csdisposing) OCCTBinding::ScopedCallbackTransport "";
%inline %{
namespace OCCTBinding {
class ScopedCallbackTransport {
public:
  static unsigned long long Begin() { return BeginScopedCallbacks(); }
  static void Add(unsigned long long scope, unsigned long long registration) { AddScopedCallback(scope, registration); }
  static void End(unsigned long long scope) { EndScopedCallbacks(scope); }
  static void Disable(unsigned long long registration) { DisableScopedCallback(registration); }
};
}
%}
#endif
