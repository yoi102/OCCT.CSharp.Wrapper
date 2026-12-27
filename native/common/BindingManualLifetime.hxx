#pragma once
#include "BindingGuardErrors.hxx"
#include "BindingOwners.hxx"
#include <memory>
#include <typeinfo>
#include <Standard_TypeMismatch.hxx>

namespace OCCTBinding
{
// This wrapper owns a transient object outside all OCCT Handles. Only a sole
// Handle can transfer its reference here. No object address is a public API.
// Copies share the same lifecycle state and manual reference credits.
class ManualLifetime
{
public:
  OCCT_BINDING_API ManualLifetime(const ManualLifetime&) noexcept;
  OCCT_BINDING_API ManualLifetime(ManualLifetime&&) noexcept;
  OCCT_BINDING_API ~ManualLifetime() noexcept;
  OCCT_BINDING_API bool IsActive() const noexcept;
  OCCT_BINDING_API int GetRefCount() const;
  OCCT_BINDING_API occ::handle<Standard_Transient> RestoreHandle() const;

  // Internal compiler-typed adapter entry points, absent from SWIG declarations.
  OCCT_BINDING_API static ManualLifetime Take(Standard_Transient*& soleEntity, const void* handleProxy);
  OCCT_BINDING_API OwnerSnapshot Owners() const;
  template<class T> void Increment() const { RequireType<T>(); IncrementOriginal(); }
  template<class T> int Decrement() const { RequireType<T>(); return DecrementOriginal(); }
  template<class T> void Delete() const { RequireType<T>(); DeleteOriginal(); }
  template<class T> static ManualLifetime TakeExact(occ::handle<T>& source, Standard_Transient* occ::handle<T>::* member)
  {
    if (source.IsNull()) throw OCCTBinding::GuardNullObject("Null source Handle");
    // A hidden/unknown derived Delete implementation cannot enter this protocol
    // through a base Handle. The frozen category contract proves T's Delete.
    if (typeid(*source.get()) != typeid(T)) throw OCCTBinding::GuardTypeMismatch("Manual lifetime transfer requires its exact dynamic type");
    return Take(source.*member, &source);
  }
private:
  struct State;
  explicit ManualLifetime(std::shared_ptr<State>) noexcept;
  OCCT_BINDING_API Standard_Transient* RequireActive() const;
  OCCT_BINDING_API void IncrementOriginal() const;
  OCCT_BINDING_API int DecrementOriginal() const;
  OCCT_BINDING_API void DeleteOriginal() const;
  template<class T> void RequireType() const
  {
    if (!dynamic_cast<T*>(RequireActive())) throw OCCTBinding::GuardTypeMismatch("Manual lifetime receiver type mismatch");
  }
  std::shared_ptr<State> myState;
};

template<> struct ValueOwnerTraits<ManualLifetime>
{
  template<class Policy> static OwnerSnapshot Acquire(const ManualLifetime& value) { return value.Owners(); }
};
}
