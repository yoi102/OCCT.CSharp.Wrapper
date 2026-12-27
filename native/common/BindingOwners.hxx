#pragma once
#include "BindingOwnerErrors.hxx"
#include "BindingViews.hxx"
#include <Standard_Handle.hxx>
#include <Standard_Transient.hxx>
#include <NCollection_Sequence.hxx>
#include <NCollection_Array1.hxx>
#include <NCollection_Array2.hxx>
#include <NCollection_List.hxx>
#include <NCollection_HArray1.hxx>
#include <NCollection_HArray2.hxx>
#include <NCollection_HSequence.hxx>
#include <NCollection_Map.hxx>
#include <NCollection_DataMap.hxx>
#include <NCollection_IndexedMap.hxx>
#include <NCollection_IndexedDataMap.hxx>
#include <exception>
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>
#include <stdexcept>
#include <type_traits>

#if defined(_WIN32)
#  if defined(OCCT_WRAPPER_FOUNDATION_EXPORTS)
#    define OCCT_BINDING_API __declspec(dllexport)
#  else
#    define OCCT_BINDING_API __declspec(dllimport)
#  endif
#else
#  define OCCT_BINDING_API __attribute__((visibility("default")))
#endif

namespace OCCTBinding
{
using OwnerList = std::vector<occ::handle<Standard_Transient>>;
struct OwnerSnapshot
{
  OwnerList owners;
  bool authoritative = false;
};

// A native-only leaf proxy keeps a hidden subject registered in the same
// identity entry as its ordinary managed aliases. Alias mutations therefore
// replace the subject's document owners even after all managed aliases leave.
// Its snapshots may contain leaf owners only, preventing registry pin cycles.
class OwnerDependency final : public Standard_Transient
{
public:
  OCCT_BINDING_API OwnerDependency(occ::handle<Standard_Transient> subject, OwnerSnapshot owners);
  OCCT_BINDING_API ~OwnerDependency() override;
  OCCT_BINDING_API const Standard_Transient* Subject() const noexcept;
  OCCT_BINDING_API void Refresh(OwnerSnapshot owners);
  OCCT_BINDING_API void Validate() const;
private:
  occ::handle<Standard_Transient> mySubject;
};

// Registry records count binding proxies, never OCCT's intrinsic references.
// The object itself is owned only by the caller's ordinary OCCT Handle.
OCCT_BINDING_API void Track(const void* proxy, const void* identity, OwnerSnapshot owners);
OCCT_BINDING_API void Untrack(const void* proxy) noexcept;
// Untrack that hands the owners released by the removal to the caller, which
// decides when they are destroyed (D180).
OCCT_BINDING_API OwnerList Detach(const void* proxy) noexcept;
OCCT_BINDING_API bool IsTracked(const void* proxy) noexcept;
OCCT_BINDING_API OwnerSnapshot OwnersForIdentity(const void* identity);
OCCT_BINDING_API void RequireValidProxy(const void* proxy);
OCCT_BINDING_API void RequireValidIdentity(const void* identity);
OCCT_BINDING_API void InvalidateProxy(const void* proxy) noexcept;

// Bookkeeping diagnostics for native lifecycle validation. These counts do not
// measure all OCCT allocations and are not exposed as pointer-based C# APIs.
struct RegistryStatistics
{
  std::size_t proxies;
  std::size_t identities;
  std::size_t ownerReferences;
};
OCCT_BINDING_API RegistryStatistics GetRegistryStatistics();
struct OwnerCallFrame
{
  const void* proxy;
  OwnerCallFrame* previous = nullptr;
  const void* context = nullptr;
  void (*refresh)(const void*) = nullptr;
  bool refreshed = false;
};
OCCT_BINDING_API void PushFrame(OwnerCallFrame* frame) noexcept;
OCCT_BINDING_API void PopFrame(OwnerCallFrame* frame) noexcept;
OCCT_BINDING_API OwnerSnapshot OwnersForCall();
// Retires every frame of the calling thread that names this proxy: it counts
// as refreshed and no longer names an address. Called before the proxy's
// storage is freed, because another thread may then receive that address and
// register its own proxy there (D180).
OCCT_BINDING_API void ForgetFrames(const void* proxy) noexcept;

// A scope starts after argument conversion, separating nested wrapper calls
// from their caller's frames. Refresh completes before out conversion.
class OCCT_BINDING_API OwnerCallScope
{
public:
  OwnerCallScope() noexcept;
  ~OwnerCallScope() noexcept;
  OwnerCallScope(const OwnerCallScope&) = delete;
  OwnerCallScope& operator=(const OwnerCallScope&) = delete;
  void Validate(bool allowInvalid = false) const;
  void Complete(std::exception_ptr actionError = {});
private:
  const void* myPrevious;
};

// D179 batch 7: a class whose destructor is declared but not reachable in the installed libraries.
template<class T> struct Undestroyable : std::false_type {};
template<class T, class = void> struct HasOrdinaryDelete : std::false_type {};
template<class T> struct HasOrdinaryDelete<T, std::void_t<decltype(delete std::declval<T*>())>> : std::true_type {};
// An object made by ::new, past the allocation functions of its own class.
template<class T> void DeleteGlobally(T* object)
{
  if (!object) return;
  object->~T();
  ::operator delete(static_cast<void*>(object));
}
// Everything that names the proxy's address happens before its storage is
// freed: once freed, another thread may receive the same address and register
// its own proxy there. So the frames of this thread forget the address (the
// destructor's own frame must not be refreshed by Complete), and the registry
// entry is removed. The owners the removal released stay alive in `retained`
// until the native destructor has finished, also when it throws (D180).
template<class T> void DeleteProxy(T* proxy)
{
  if (!proxy) return;
  InvalidateViewProxy(proxy);
  ForgetFrames(proxy);
  const OwnerList retained = Detach(proxy);
  if constexpr (Undestroyable<T>::value) (void)proxy;
  else if constexpr (HasOrdinaryDelete<T>::value) delete proxy;
  else if constexpr (std::is_destructible_v<T>) DeleteGlobally(proxy);
}

// D181: the argument of a constructor that takes ownership of its raw pointer
// (NCollection_Handle<T>(T*)) is an independent heap copy, so the caller's proxy
// keeps its own object, as for T&& (D179). The callee owns the copy once the
// full-expression completes; if it ends by an exception, the temporary deletes
// the copy. This relies on the callee adopting the pointer in its last throwing
// step, which NCollection_Handle does (`new Ptr(theObject)`).
template<class T> class AdoptedCopy
{
public:
  explicit AdoptedCopy(const T& value) : myCopy(new T(value)), myExceptions(std::uncaught_exceptions()) {}
  AdoptedCopy(const AdoptedCopy&) = delete;
  AdoptedCopy& operator=(const AdoptedCopy&) = delete;
  ~AdoptedCopy()
  {
    if (std::uncaught_exceptions() > myExceptions) delete myCopy;
  }
  operator T*() const noexcept { return myCopy; }
private:
  T* myCopy;
  int myExceptions;
};

// Constructors return owning raw pointers before SWIG's out typemap. If
// argument refresh fails, release that result while its type is still known.
template<class Pointer> void CompleteConstructor(OwnerCallScope& call, Pointer& result)
{
  static_assert(std::is_pointer_v<Pointer>);
  try { RegisterViewProxy(result);call.Complete(); }
  catch (...)
  {
    const auto error = std::current_exception();
    auto* doomed = std::exchange(result, nullptr);
    try { if (doomed) DeleteProxy(doomed); }
    catch (...) { throw OwnerCallFailure(error, std::current_exception()); }
    std::rethrow_exception(error);
  }
}

inline void MergeOwners(OwnerList& target, const OwnerList& source)
{
  for (const auto& owner : source)
  {
    bool found = false;
    for (const auto& existing : target)
      if (owner.get() == existing.get()) { found = true; break; }
    if (!found) target.emplace_back(owner);
  }
}

template<class T> const void* Identity(const T* value) noexcept { return value; }
template<class T> const void* Identity(const occ::handle<T>* value) noexcept
{
  return value ? static_cast<const Standard_Transient*>(value->get()) : nullptr;
}

template<class T> struct ValueOwnerTraits
{
  template<class Policy> static OwnerSnapshot Acquire(const T&) { return {{}, true}; }
};

struct DefaultOwnerPolicy
{
  template<class T> static OwnerSnapshot Acquire(const T& value) { return ValueOwnerTraits<T>::template Acquire<DefaultOwnerPolicy>(value); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<T>& value)
  {
    return OwnersForIdentity(Identity(&value));
  }
  template<class Range> static OwnerSnapshot RangeOwners(const Range& range)
  {
    OwnerSnapshot result{{}, true};
    bool hasUnknownElement = false;
    for (const auto& value : range)
    {
      OwnerSnapshot item = Acquire(value);
      MergeOwners(result.owners, item.owners);
      hasUnknownElement |= !item.authoritative;
    }
    if (hasUnknownElement) MergeOwners(result.owners, OwnersForCall().owners);
    return result;
  }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Sequence<T>& values) { return RangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Array1<T>& values) { return RangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Array2<T>& values) { return RangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_List<T>& values) { return RangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HArray1<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : RangeOwners(values->Array1()); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HArray2<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : RangeOwners(values->Array2()); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HSequence<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : RangeOwners(values->Sequence()); }
  template<class K, class H> static OwnerSnapshot Acquire(const NCollection_Map<K, H>& values) { return RangeOwners(values); }
  template<class K, class H> static OwnerSnapshot Acquire(const NCollection_IndexedMap<K, H>& values) { return RangeOwners(values); }
  template<class Map> static OwnerSnapshot DataMapOwners(const Map& values)
  {
    OwnerSnapshot result{{}, true};
    bool hasUnknownElement = false;
    for (typename Map::Iterator item(values); item.More(); item.Next())
    {
      const OwnerSnapshot keyOwners = Acquire(item.Key());
      const OwnerSnapshot valueOwners = Acquire(item.Value());
      MergeOwners(result.owners, keyOwners.owners);
      MergeOwners(result.owners, valueOwners.owners);
      hasUnknownElement |= !keyOwners.authoritative || !valueOwners.authoritative;
    }
    if (hasUnknownElement) MergeOwners(result.owners, OwnersForCall().owners);
    return result;
  }
  template<class K, class V, class H> static OwnerSnapshot Acquire(const NCollection_DataMap<K, V, H>& values) { return DataMapOwners(values); }
  template<class K, class V, class H> static OwnerSnapshot Acquire(const NCollection_IndexedDataMap<K, V, H>& values) { return DataMapOwners(values); }
};

template<class T, class Policy = DefaultOwnerPolicy>
void TrackProxy(const T* proxy)
{
  RequireValidIdentity(Identity(proxy));
  OwnerSnapshot owners = Policy::Acquire(*proxy);
  if (!owners.authoritative) MergeOwners(owners.owners, OwnersForCall().owners);
  Track(proxy, Identity(proxy), std::move(owners));
}

// Generated actions explicitly refresh before publishing their return value.
// Destruction only removes the argument frame; it never sets a pending error.
template<class T, class Policy = DefaultOwnerPolicy>
class RefreshOwnersOnExit
{
public:
  using ErrorCallback = void (*)(const char*);
  explicit RefreshOwnersOnExit(const T* proxy) noexcept : myProxy(proxy), myError(nullptr), myFrame{proxy}
  {
    myFrame.refresh = Refresh;
    PushFrame(&myFrame);
  }
  // Kept for native clients using an ordinary C++ RAII guard, without a SWIG
  // pending exception channel. Generated wrappers use explicit call completion.
  RefreshOwnersOnExit(const T* proxy, ErrorCallback error) noexcept : RefreshOwnersOnExit(proxy) { myError = error; }
  RefreshOwnersOnExit(const RefreshOwnersOnExit&) = delete;
  RefreshOwnersOnExit& operator=(const RefreshOwnersOnExit&) = delete;
  ~RefreshOwnersOnExit() noexcept
  {
    if (myError && !myFrame.refreshed && myProxy && IsTracked(myProxy))
    {
      try { TrackProxy<T, Policy>(myProxy); }
      catch (const std::exception& error) { myError(error.what()); }
      catch (...) { myError("Failed to retain native binding owners"); }
    }
    PopFrame(&myFrame);
  }
private:
  static void Refresh(const void* value)
  {
    if (value && IsTracked(value)) TrackProxy<T, Policy>(static_cast<const T*>(value));
  }
  const T* myProxy;
  ErrorCallback myError;
  OwnerCallFrame myFrame;
};
}
