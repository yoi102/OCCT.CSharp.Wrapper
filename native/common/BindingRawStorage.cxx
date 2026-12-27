#include "BindingGuardErrors.hxx"
#include "BindingRawStorage.hxx"
#include <algorithm>
#include <atomic>
#include <new>
#include <limits>
#include <stdexcept>
#include <vector>
#include <Standard_OutOfRange.hxx>
#include <Standard_DomainError.hxx>
#include <Standard_TypeMismatch.hxx>
#include <NCollection_HeapAllocator.hxx>
#include <NCollection_IncAllocator.hxx>
#include <NCollection_AccAllocator.hxx>
#include <NCollection_AlignedAllocator.hxx>
#include <NCollection_WinHeapAllocator.hxx>
#include <typeinfo>
#include <mutex>

namespace OCCTBinding
{
namespace
{
std::atomic<std::size_t> states{0}, blocks{0}, bytes{0}, placements{0};

// The protected AccAllocator field has a protected nested type. Deducing its
// pointer-to-member as an explicit-instantiation argument preserves that exact
// compiler type without an offset, layout cast, or exposed private type.
struct AccBlockSizeTag { friend constexpr auto AllocatorMember(AccBlockSizeTag) noexcept; };
struct AlignmentTag { friend constexpr auto AllocatorMember(AlignmentTag) noexcept; };
#if defined(_WIN32) || defined(__WIN32__)
struct WinHeapTag { friend constexpr auto AllocatorMember(WinHeapTag) noexcept; };
#endif
template<class Tag, auto Member> struct AllocatorFieldAccess
{ friend constexpr auto AllocatorMember(Tag) noexcept { return Member; } };
template struct AllocatorFieldAccess<AccBlockSizeTag, &NCollection_AccAllocator::myBlockSize>;
template struct AllocatorFieldAccess<AlignmentTag, &NCollection_AlignedAllocator::myAlignment>;
// OCCT declares the dedicated heap handle only on Windows (same guard as
// NCollection_WinHeapAllocator.hxx); elsewhere the allocator uses the ordinary heap.
#if defined(_WIN32) || defined(__WIN32__)
template struct AllocatorFieldAccess<WinHeapTag, &NCollection_WinHeapAllocator::myHeapH>;
#endif

bool ValidateAllocator(NCollection_BaseAllocator& value)
{
  const auto& type = typeid(value);
  if (type == typeid(NCollection_BaseAllocator) || type == typeid(NCollection_HeapAllocator)) return true;
  if (type == typeid(NCollection_IncAllocator)) return false;
  if (type == typeid(NCollection_WinHeapAllocator))
  {
#if defined(_WIN32) || defined(__WIN32__)
    if (!(static_cast<NCollection_WinHeapAllocator&>(value).*AllocatorMember(WinHeapTag{})))
      throw OCCTBinding::GuardDomainError("Dedicated allocator heap creation failed");
#endif
    return false;
  }
  if (type == typeid(NCollection_AlignedAllocator))
  {
    const std::size_t alignment = static_cast<NCollection_AlignedAllocator&>(value).*AllocatorMember(AlignmentTag{});
    if (!alignment || (alignment & (alignment-1))) throw OCCTBinding::GuardDomainError("Allocator alignment must be a nonzero power of two");
    return false;
  }
  if (type == typeid(NCollection_AccAllocator))
  {
    const auto size = static_cast<std::size_t>(static_cast<NCollection_AccAllocator&>(value).*AllocatorMember(AccBlockSizeTag{}));
    if (!size || size > static_cast<std::size_t>((std::numeric_limits<std::ptrdiff_t>::max)()))
      throw OCCTBinding::GuardDomainError("Accumulating allocator block size is invalid");
    return false;
  }
  throw OCCTBinding::GuardTypeMismatch("Allocator storage requires an exact reviewed dynamic allocator type");
}
}

struct RawAllocatorState
{
  RawAllocatorState(NCollection_BaseAllocator* value, OwnerSnapshot dependencies)
    : allocator(value), owners(std::move(dependencies)) {}
  occ::handle<NCollection_BaseAllocator> allocator;
  OwnerSnapshot owners;
  // Different storage roots may be finalized by the CLR while the caller
  // allocates another block. Serialize allocator calls and restoration even
  // though concurrent calls/Dispose on one proxy remain unsupported.
  std::mutex mutex;
  std::atomic<bool> active{true};
  std::size_t liveBlocks = 0;
};
AllocatorLease::AllocatorLease(std::shared_ptr<RawAllocatorState> value) noexcept : myState(std::move(value)) {}
AllocatorLease::AllocatorLease(const AllocatorLease&) noexcept = default;
AllocatorLease::AllocatorLease(AllocatorLease&&) noexcept = default;
AllocatorLease::~AllocatorLease() noexcept = default;
bool AllocatorLease::IsActive() const noexcept { return myState && myState->active.load(std::memory_order_acquire); }
void AllocatorLease::Validate() const { if (!IsActive()) throw InvalidatedRawStorage(); }
void AllocatorLease::CheckReceiver(bool (*accept)(const NCollection_BaseAllocator*) noexcept) const
{
  Validate();
  std::lock_guard<std::mutex> guard(myState->mutex);
  Validate();
  if (!accept || !accept(myState->allocator.get()))
    throw OCCTBinding::GuardTypeMismatch("Native allocator receiver does not match the original method");
}
std::size_t AllocatorLease::LiveBlocks() const
{
  Validate();
  std::lock_guard<std::mutex> guard(myState->mutex);
  Validate();
  return myState->liveBlocks;
}
OwnerSnapshot AllocatorLease::Owners() const { return myState ? myState->owners : OwnerSnapshot{{}, true}; }
AllocatorLease AllocatorLease::TakeOwned(NCollection_BaseAllocator* value, const void* proxy)
{
  RequireValidProxy(proxy);
  if (!value) throw OCCTBinding::GuardNullObject("Null allocator Handle");
  const bool immutableShared = ValidateAllocator(*value);
  if (value->GetRefCount() == (std::numeric_limits<int>::max)())
    throw OCCTBinding::GuardOutOfRange("Allocator Handle reference count would overflow");
  if (!immutableShared && value->GetRefCount() != 1)
    throw OCCTBinding::GuardDomainError("Allocator transfer requires the sole native Handle");
  auto owners = OwnersForIdentity(value);
  MergeOwners(owners.owners, OwnersForCall().owners);
  // All allocating metadata is prepared before the caller nullifies its Handle.
  return AllocatorLease(std::make_shared<RawAllocatorState>(value, std::move(owners)));
}
occ::handle<NCollection_BaseAllocator> AllocatorLease::RestoreHandle() const
{
  Validate();
  std::lock_guard<std::mutex> guard(myState->mutex);
  Validate();
  if (myState->liveBlocks) throw OCCTBinding::GuardDomainError("Release all allocator storage before restoring its Handle");
  myState->active.store(false, std::memory_order_release);
  return std::move(myState->allocator);
}

struct RawStorage::State
{
  State(std::size_t size, std::string identity, RawStorageKind mode, ReleaseFunction free)
    : length(size), provider(std::move(identity)), kind(mode), release(free) { ++states; }
  ~State() noexcept { Close(); --states; }
  void Adopt(void* address) noexcept
  { pointer = address; adopted = true; ++blocks; bytes += length; }
  void Close(AllocatorReleaseFunction originalFree = nullptr) noexcept
  {
    if (!alive) return;
    alive = false;
    if (adopted)
    {
      if (allocator)
      {
        std::lock_guard<std::mutex> guard(allocator->mutex);
        (originalFree ? originalFree : allocatorRelease)(pointer, allocator->allocator);
        --allocator->liveBlocks;
      }
      else release(pointer);
      --blocks; bytes -= length; pointer = nullptr; adopted = false;
    }
  }
  bool Initialized(std::size_t position) const noexcept
  {
    for (const auto& range : initialized)
    { if (position < range.first) return false; if (position < range.second) return true; }
    return false;
  }
  void MarkWritten(std::size_t position)
  {
    // Perform every potentially throwing metadata allocation before writing
    // the byte. A failed SetValue cannot mark unread storage initialized.
    auto next = std::lower_bound(initialized.begin(), initialized.end(), position,
      [](const auto& range, std::size_t point) { return range.second < point; });
    if (next != initialized.end() && next->first <= position && position < next->second) return;
    if (next != initialized.end() && next->second == position)
    {
      ++next->second;
      auto after = next + 1;
      if (after != initialized.end() && next->second == after->first)
      { next->second = after->second; initialized.erase(after); }
    }
    else if (next != initialized.end() && position + 1 == next->first) next->first = position;
    else initialized.insert(next, {position, position + 1});
  }
  std::size_t length;
  std::string provider;
  RawStorageKind kind;
  ReleaseFunction release;
  std::shared_ptr<RawAllocatorState> allocator;
  AllocatorReleaseFunction allocatorRelease = nullptr;
  void* pointer = nullptr;
  bool alive = true, adopted = false;
  std::vector<std::pair<std::size_t, std::size_t>> initialized;
};
struct RawStorage::RootLease
{
  explicit RootLease(std::shared_ptr<State> value) noexcept : state(std::move(value)) {}
  ~RootLease() noexcept { state->Close(); }
  std::shared_ptr<State> state;
};
struct RawStorage::PlacementLease
{
  PlacementLease(std::string identity, ReleasePlacementFunction free)
    : provider(std::move(identity)), release(free) { ++placements; }
  ~PlacementLease() noexcept { Close(); --placements; }
  void Close() noexcept
  { if (active) { active = false; release(pointer, original); } }
  std::string provider;
  ReleasePlacementFunction release;
  void* pointer = nullptr;
  void* original = nullptr;
  bool active = false;
};

RawStorageStatistics GetRawStorageStatistics() noexcept
{ return {states.load(), blocks.load(), bytes.load(), placements.load()}; }
RawStorage::RawStorage(std::shared_ptr<State> state, std::shared_ptr<RootLease> root,
                       std::shared_ptr<PlacementLease> placement, std::size_t offset, std::size_t length) noexcept
  : myState(std::move(state)), myRoot(std::move(root)), myPlacement(std::move(placement)), myOffset(offset), myLength(length) {}
RawStorage::RawStorage(const RawStorage&) noexcept = default;
RawStorage::RawStorage(RawStorage&&) noexcept = default;
RawStorage& RawStorage::operator=(const RawStorage&) noexcept = default;
RawStorage& RawStorage::operator=(RawStorage&&) noexcept = default;
RawStorage::~RawStorage() noexcept = default;
void RawStorage::Validate() const
{ if (!myState || !myState->alive || (myPlacement && !myPlacement->active)) throw InvalidatedRawStorage(); }
std::size_t RawStorage::Length() const { Validate(); return myLength; }
RawStorageKind RawStorage::Kind() const
{ Validate(); return myPlacement ? RawStorageKind::Placement : myState->kind; }
std::size_t RawStorage::Position(std::size_t index) const
{
  Validate();
  if (index >= myLength) throw OCCTBinding::GuardOutOfRange("Native raw storage index");
  return myOffset + index; // Offset+length was checked without overflow at creation.
}
unsigned char RawStorage::Value(std::size_t index) const
{
  const std::size_t position = Position(index);
  if (!myState->Initialized(position)) throw UninitializedRawStorage();
  return static_cast<const unsigned char*>(myState->pointer)[position];
}
void RawStorage::SetValue(std::size_t index, unsigned char value)
{
  const std::size_t position = Position(index);
  myState->MarkWritten(position);
  static_cast<unsigned char*>(myState->pointer)[position] = value;
}
RawStorage RawStorage::Share() const
{ Validate(); return RawStorage(myState, nullptr, myPlacement, myOffset, myLength); }
RawStorage RawStorage::Slice(std::size_t offset, std::size_t length) const
{
  Validate();
  if (offset > myLength || length > myLength - offset) throw OCCTBinding::GuardOutOfRange("Native raw storage slice");
  return RawStorage(myState, nullptr, myPlacement, myOffset + offset, length);
}
RawStorage RawStorage::Allocate(std::size_t length, const char* provider, RawStorageKind kind,
                               AllocateFunction allocate, ReleaseFunction release)
{
  if (!provider || !*provider || !allocate || !release
      || (kind != RawStorageKind::Single && kind != RawStorageKind::Array))
    throw std::invalid_argument("Unqualified native allocation provider");
  if (length > static_cast<std::size_t>((std::numeric_limits<std::ptrdiff_t>::max)()))
    throw std::length_error("Native raw storage length exceeds the representable object extent");
  auto state = std::make_shared<State>(length, provider, kind, release);
  void* pointer = allocate(length);
  if (!pointer && length) throw std::bad_alloc();
  state->Adopt(pointer);
  auto lease = std::make_shared<RootLease>(state);
  return RawStorage(std::move(state), std::move(lease), nullptr, 0, length);
}
RawStorage RawStorage::Place(const RawStorage& storage, std::size_t offset, std::size_t length,
                            const char* provider, PlacementFunction place, ReleasePlacementFunction release)
{
  storage.Validate();
  if (!provider || !*provider || !place || !release) throw std::invalid_argument("Unqualified placement allocation provider");
  if (offset > storage.myLength || length > storage.myLength - offset)
    throw OCCTBinding::GuardOutOfRange("Native placement storage extent");
  auto lease = std::make_shared<PlacementLease>(provider, release);
  const std::size_t absolute = storage.myOffset + offset;
  void* address = absolute ? static_cast<unsigned char*>(storage.myState->pointer) + absolute : storage.myState->pointer;
  lease->original = address;
  void* result = place(length, address);
  lease->pointer = result; lease->active = true;
  if (result != address) throw std::logic_error("Native placement allocation did not preserve the reviewed address");
  return RawStorage(storage.myState, nullptr, std::move(lease), absolute, length);
}
RawStorage RawStorage::AllocateWithAllocator(std::size_t length, const char* provider, const AllocatorLease& lease,
                                           AllocatorAllocateFunction allocate, AllocatorReleaseFunction release)
{
  lease.Validate();
  std::unique_lock<std::mutex> guard(lease.myState->mutex);
  lease.Validate();
  if (!provider || !*provider || !allocate || !release) throw std::invalid_argument("Unqualified allocator storage provider");
  if (length > static_cast<std::size_t>((std::numeric_limits<std::ptrdiff_t>::max)()))
    throw std::length_error("Allocator raw storage length exceeds the representable object extent");
  const auto* allocatorObject = lease.myState->allocator.get();
  // AccAllocator's zero-size allocation can return the end of its backing
  // block, which its original Free does not accept as a valid allocation.
  if (typeid(*allocatorObject) == typeid(NCollection_AccAllocator) && length == 0)
    throw std::invalid_argument("Accumulating allocator requires a nonzero paired allocation extent");
  if (typeid(*allocatorObject) == typeid(NCollection_IncAllocator)
      && length > (std::numeric_limits<unsigned int>::max)())
    throw std::length_error("Incremental allocator size exceeds its native unsigned block size");
  if (lease.myState->liveBlocks >= static_cast<std::size_t>((std::numeric_limits<int>::max)()))
    throw std::length_error("Allocator live block counter would overflow");
  auto state = std::make_shared<State>(length, provider, RawStorageKind::Allocator, nullptr);
  state->allocator = lease.myState;
  state->allocatorRelease = release;
  void* pointer = allocate(length, state->allocator->allocator);
  if (!pointer) throw std::bad_alloc();
  state->Adopt(pointer);
  ++state->allocator->liveBlocks;
  // A failing RootLease metadata allocation cleans up the adopted native block
  // through State::Close, which takes the same allocator mutex.
  guard.unlock();
  auto root = std::make_shared<RootLease>(state);
  return RawStorage(std::move(state), std::move(root), nullptr, 0, length);
}
void RawStorage::ReleaseWithAllocator(const char* provider, const AllocatorLease& lease) const
{
  lease.Validate();
  if (!myState || myState->allocator != lease.myState)
    throw std::invalid_argument("Native allocator storage context mismatch");
  ReleaseOwned(provider, RawStorageKind::Allocator);
}
void RawStorage::ReleaseAllocatorBlock(const AllocatorLease& lease, AllocatorReleaseFunction originalFree) const
{
  lease.Validate();
  if (!originalFree || !myState || myState->allocator != lease.myState || !myRoot
      || myState->kind != RawStorageKind::Allocator || myPlacement || myOffset != 0 || myLength != myState->length)
    throw std::invalid_argument("Native allocator Free requires its own complete allocation root");
  // Check the context/root before replacing the callback. Valid allocator
  // blocks can be freed through their base or original derived receiver; a
  // foreign allocator, an interior slice and ordinary-new storage cannot.
  myState->Close(originalFree);
}
void RawStorage::ReleaseOwned(const char* provider, RawStorageKind expectedKind) const
{
  if (!myState || !myRoot || !provider || myState->provider != provider || myState->kind != expectedKind
      || myOffset != 0 || myLength != myState->length || myPlacement)
    throw std::invalid_argument("Native allocation/deallocation provider or kind mismatch");
  myState->Close();
}
void RawStorage::ReleasePlacement(const char* provider) const
{
  if (!myPlacement || !provider || myPlacement->provider != provider)
    throw std::invalid_argument("Native placement provider mismatch");
  myPlacement->Close();
}
}
