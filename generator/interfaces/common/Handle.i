#ifndef OCCT_HANDLE_POLICY_I
#define OCCT_HANDLE_POLICY_I
%{
#include <Standard_Handle.hxx>
#include <Standard_NullObject.hxx>
%}

// A parser view of the approved template. C++ always compiles the frozen header.
// No raw T* constructor, get(), operator->(), release(), or delete-T API is public.
namespace opencascade {
template<class T> class handle {
public:
  // Constructors/destructor are emitted per instance with owner registration.
  bool IsNull() const;
  void Nullify();
};
}
#endif
