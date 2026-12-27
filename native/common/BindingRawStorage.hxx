#pragma once
#include <cstddef>
#include <memory>
#include <string>
#include <type_traits>
#include <utility>
#include "BindingOwnerErrors.hxx"
#include "BindingOwners.hxx"
#include <NCollection_BaseAllocator.hxx>

#if defined(_WIN32)
# if defined(OCCT_WRAPPER_FOUNDATION_EXPORTS)
#  define OCCT_RAW_STORAGE_API __declspec(dllexport)
# else
#  define OCCT_RAW_STORAGE_API __declspec(dllimport)
# endif
#else
# define OCCT_RAW_STORAGE_API __attribute__((visibility("default")))
#endif

namespace OCCTBinding
{
enum class RawStorageKind { Single = 0, Array = 1, Placement = 2, Allocator = 3 };
struct RawAllocatorState;
class RawStorage;
template<class T> struct DirectAllocatorOperations;

// A transferred allocator cannot be used through another exposed Handle to
// Reset live storage. Only the two immutable global allocator families may
// coexist with other Handles; all other frozen families require exclusivity.
class AllocatorLease
{
public:
  OCCT_RAW_STORAGE_API AllocatorLease(const AllocatorLease&) noexcept;
  OCCT_RAW_STORAGE_API AllocatorLease(AllocatorLease&&) noexcept;
  OCCT_RAW_STORAGE_API ~AllocatorLease() noexcept;
  OCCT_RAW_STORAGE_API bool IsActive() const noexcept;
  OCCT_RAW_STORAGE_API std::size_t LiveBlocks() const;
  OCCT_RAW_STORAGE_API occ::handle<NCollection_BaseAllocator> RestoreHandle() const;
  OCCT_RAW_STORAGE_API OwnerSnapshot Owners() const;
  // Internal, compiler-typed transfer. No address or external pointer factory
  // appears in the SWIG declaration or generated public C# interface.
  template<class T> static AllocatorLease Take(occ::handle<T>& source)
  {
    static_assert(std::is_base_of_v<NCollection_BaseAllocator, T>);
    AllocatorLease result = TakeOwned(source.get(), &source);
    source.Nullify();
    return result;
  }
private:
  friend class RawStorage;
  template<class> friend struct DirectAllocatorOperations;
  OCCT_RAW_STORAGE_API static AllocatorLease TakeOwned(NCollection_BaseAllocator*, const void* proxy);
  OCCT_RAW_STORAGE_API void Validate() const;
  OCCT_RAW_STORAGE_API void CheckReceiver(bool (*)(const NCollection_BaseAllocator*) noexcept) const;
  template<class T> void RequireReceiver() const
  {
    static_assert(std::is_base_of_v<NCollection_BaseAllocator, T>);
    CheckReceiver([](const NCollection_BaseAllocator* value) noexcept { return dynamic_cast<const T*>(value) != nullptr; });
  }
  explicit AllocatorLease(std::shared_ptr<RawAllocatorState>) noexcept;
  std::shared_ptr<RawAllocatorState> myState;
};
template<> struct ValueOwnerTraits<AllocatorLease>
{
  template<class Policy> static OwnerSnapshot Acquire(const AllocatorLease& value) { return value.Owners(); }
};
class InvalidatedRawStorage : public InvalidatedProxy
{
public:
  const char* what() const noexcept override { return "Native raw storage owner has been released"; }
};
class UninitializedRawStorage : public InvalidatedProxy
{
public:
  const char* what() const noexcept override { return "Native raw storage byte has not been initialized"; }
};
struct RawStorageStatistics
{
  std::size_t states, blocks, bytes, placements;
};
OCCT_RAW_STORAGE_API RawStorageStatistics GetRawStorageStatistics() noexcept;

// Raw storage never contains a constructed T. It cannot be converted to an
// object proxy or a public address. The generated factory calls the reviewed
// original allocation function and binds its matching deallocation function.
// Access and release of aliases to the same allocation must be serialized.
class RawStorage
{
public:
  OCCT_RAW_STORAGE_API RawStorage(const RawStorage&) noexcept;
  OCCT_RAW_STORAGE_API RawStorage(RawStorage&&) noexcept;
  OCCT_RAW_STORAGE_API RawStorage& operator=(const RawStorage&) noexcept;
  OCCT_RAW_STORAGE_API RawStorage& operator=(RawStorage&&) noexcept;
  OCCT_RAW_STORAGE_API ~RawStorage() noexcept;
  OCCT_RAW_STORAGE_API std::size_t Length() const;
  OCCT_RAW_STORAGE_API RawStorageKind Kind() const;
  OCCT_RAW_STORAGE_API unsigned char Value(std::size_t index) const;
  OCCT_RAW_STORAGE_API void SetValue(std::size_t index, unsigned char value);
  OCCT_RAW_STORAGE_API RawStorage Share() const;
  OCCT_RAW_STORAGE_API RawStorage Slice(std::size_t offset, std::size_t length) const;

  // Internal C++ factories/cleanup: absent from the SWIG public declaration.
  using AllocateFunction = void* (*)(std::size_t);
  using ReleaseFunction = void (*)(void*) noexcept;
  using PlacementFunction = void* (*)(std::size_t, void*) noexcept;
  using ReleasePlacementFunction = void (*)(void*, void*) noexcept;
  using AllocatorAllocateFunction = void* (*)(std::size_t, const occ::handle<NCollection_BaseAllocator>&);
  using AllocatorReleaseFunction = void (*)(void*, const occ::handle<NCollection_BaseAllocator>&) noexcept;
  OCCT_RAW_STORAGE_API static RawStorage Allocate(std::size_t length, const char* provider,
                             RawStorageKind kind, AllocateFunction allocate, ReleaseFunction release);
  OCCT_RAW_STORAGE_API static RawStorage Place(const RawStorage& storage, std::size_t offset, std::size_t length,
                          const char* provider, PlacementFunction place, ReleasePlacementFunction release);
  OCCT_RAW_STORAGE_API void ReleaseOwned(const char* provider, RawStorageKind expectedKind) const;
  OCCT_RAW_STORAGE_API void ReleasePlacement(const char* provider) const;
  OCCT_RAW_STORAGE_API static RawStorage AllocateWithAllocator(std::size_t length, const char* provider,
      const AllocatorLease&, AllocatorAllocateFunction, AllocatorReleaseFunction);
  OCCT_RAW_STORAGE_API void ReleaseWithAllocator(const char* provider, const AllocatorLease&) const;
  OCCT_RAW_STORAGE_API void ReleaseAllocatorBlock(const AllocatorLease&, AllocatorReleaseFunction) const;
private:
  struct State;
  struct RootLease;
  struct PlacementLease;
  RawStorage(std::shared_ptr<State>, std::shared_ptr<RootLease>, std::shared_ptr<PlacementLease>,
             std::size_t offset, std::size_t length) noexcept;
  void Validate() const;
  std::size_t Position(std::size_t index) const;
  std::shared_ptr<State> myState;
  std::shared_ptr<RootLease> myRoot;
  std::shared_ptr<PlacementLease> myPlacement;
  std::size_t myOffset, myLength;
};

// Original virtual allocation methods operate on a checked native receiver.
// Direct Free also accepts an owned block made by DEFINE_NCOLLECTION_ALLOC:
// that exact frozen macro is only a call to the same allocator's virtual Free.
template<class T> struct DirectAllocatorOperations
{
  static RawStorage Allocate(std::size_t bytes, const AllocatorLease& allocator)
  {
    allocator.template RequireReceiver<T>();
    return RawStorage::AllocateWithAllocator(bytes, "NCollection allocator", allocator,
      [](std::size_t n, const occ::handle<NCollection_BaseAllocator>& a) -> void* { return static_cast<T*>(a.get())->Allocate(n); },
      [](void* p, const occ::handle<NCollection_BaseAllocator>& a) noexcept { static_cast<T*>(a.get())->Free(p); });
  }
  static RawStorage AllocateOptimal(std::size_t bytes, const AllocatorLease& allocator)
  {
    allocator.template RequireReceiver<T>();
    return RawStorage::AllocateWithAllocator(bytes, "NCollection allocator", allocator,
      [](std::size_t n, const occ::handle<NCollection_BaseAllocator>& a) -> void* { return static_cast<T*>(a.get())->AllocateOptimal(n); },
      [](void* p, const occ::handle<NCollection_BaseAllocator>& a) noexcept { static_cast<T*>(a.get())->Free(p); });
  }
  static void Free(const RawStorage& storage, const AllocatorLease& allocator)
  {
    allocator.template RequireReceiver<T>();
    storage.ReleaseAllocatorBlock(allocator,
      [](void* p, const occ::handle<NCollection_BaseAllocator>& a) noexcept { static_cast<T*>(a.get())->Free(p); });
  }
};

// Production admission requires proof of the exact original public operator
// family, macro source, size_t ABI and nonthrowing delete expressions.
template<class T> struct StandardRawAllocation
{
  static RawStorage AllocateWithAllocator(std::size_t bytes, const AllocatorLease& allocator, const char* provider)
  {
    static_assert(noexcept(T::operator delete(nullptr, std::declval<const occ::handle<NCollection_BaseAllocator>&>())));
    return RawStorage::AllocateWithAllocator(bytes, provider, allocator,
      [](std::size_t n, const occ::handle<NCollection_BaseAllocator>& a) -> void* { return T::operator new(n, a); },
      // The source contract admits only frozen allocator implementations whose
      // paired Free of a valid, exclusively owned block cannot throw. Unknown
      // overrides never enter a lease. No catch or ignored exception is used.
      [](void* p, const occ::handle<NCollection_BaseAllocator>& a) noexcept { T::operator delete(p, a); });
  }
  static RawStorage Allocate(std::size_t bytes, const char* provider)
  {
    static_assert(noexcept(T::operator delete(nullptr)));
    return RawStorage::Allocate(bytes, provider, RawStorageKind::Single,
      [](std::size_t n) -> void* { return T::operator new(n); },
      [](void* p) noexcept { T::operator delete(p); });
  }
  static RawStorage AllocateArray(std::size_t bytes, const char* provider)
  {
    static_assert(noexcept(T::operator delete[](nullptr)));
    // Direct operator new[]/delete[] calls, not an array new/delete expression:
    // no T objects, constructors, destructors or compiler array cookies exist.
    return RawStorage::Allocate(bytes, provider, RawStorageKind::Array,
      [](std::size_t n) -> void* { return T::operator new[](n); },
      [](void* p) noexcept { T::operator delete[](p); });
  }
  static RawStorage Place(std::size_t bytes, const RawStorage& parent, std::size_t offset, const char* provider)
  {
    static_assert(noexcept(T::operator new(bytes, nullptr)));
    static_assert(noexcept(T::operator delete(nullptr, nullptr)));
    return RawStorage::Place(parent, offset, bytes, provider,
      [](std::size_t n, void* p) noexcept -> void* { return T::operator new(n, p); },
      [](void* p, void* original) noexcept { T::operator delete(p, original); });
  }
};
}
