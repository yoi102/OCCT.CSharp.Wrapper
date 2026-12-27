#include "OcafBindingOwners.hxx"
#include "BindingOwnerTraversal.hxx"
#include <TDataStd_Integer.hxx>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <array>
#include <algorithm>

namespace AllocationFault
{
thread_local bool active = false;
thread_local std::size_t failAt = 0;
thread_local std::size_t calls = 0;
thread_local std::size_t largest = 0;
thread_local std::size_t minimumFailureSize = 0;
thread_local std::size_t failedSize = 0;
struct Window
{
  explicit Window(std::size_t target, std::size_t minimumSize = 0)
  { calls = 0; largest = 0; failedSize = 0; failAt = target; minimumFailureSize = minimumSize; active = true; }
  ~Window() { active = false; }
};
}

// This executable links the unchanged production registry translation unit.
// Fail its actual std::allocator calls, without product fault hooks or replacing
// unordered_map/vector with a separate test implementation.
void* operator new(std::size_t size)
{
  if (AllocationFault::active)
  {
    ++AllocationFault::calls;
    AllocationFault::largest = (std::max)(AllocationFault::largest, size);
    if (AllocationFault::calls == AllocationFault::failAt ||
        (AllocationFault::minimumFailureSize && size >= AllocationFault::minimumFailureSize))
    { AllocationFault::failedSize = size; throw std::bad_alloc(); }
  }
  if (void* value = std::malloc(size ? size : 1)) return value;
  throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* value) noexcept { std::free(value); }
void operator delete[](void* value) noexcept { std::free(value); }
void operator delete(void* value, std::size_t) noexcept { std::free(value); }
void operator delete[](void* value, std::size_t) noexcept { std::free(value); }

namespace
{
void Require(bool value, const char* message) { if (!value) throw std::runtime_error(message); }
void Counts(std::size_t proxies, std::size_t identities, std::size_t owners)
{
  const auto value = OCCTBinding::GetRegistryStatistics();
  Require(value.proxies == proxies && value.identities == identities && value.ownerReferences == owners,
          "allocator failure changed registry proxy/identity/owner counts");
}
struct Result { std::size_t allocations; bool failed; std::size_t largest; };
template<class Operation> Result Attempt(std::size_t failAt, Operation operation)
{
  bool failed = false;
  try { AllocationFault::Window window(failAt); operation(); }
  catch (const std::bad_alloc&) { failed = true; }
  return {AllocationFault::calls, failed, AllocationFault::largest};
}

Result NewLabel(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  TDF_Label label = data->Root().FindChild(1);
  const int baseline = data->GetRefCount();
  const auto result = Attempt(failAt, [&] { OCCTBinding::TrackProxy<TDF_Label, OCCTBinding::OcafOwnerPolicy>(&label); });
  Counts(result.failed ? 0 : 1, result.failed ? 0 : 1, result.failed ? 0 : 1);
  Require(data->GetRefCount() == baseline + (result.failed ? 0 : 1), "new proxy failed to roll back a Data owner");
  OCCTBinding::Untrack(&label);
  Require(data->GetRefCount() == baseline, "new proxy recovery retained Data");
  Counts(0, 0, 0);
  return result;
}

Result SharedAttribute(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const occ::handle<TDF_Attribute> attribute = TDataStd_Integer::Set(data->Root().FindChild(2), 37);
  occ::handle<TDF_Attribute> first = attribute, second = attribute;
  OCCTBinding::TrackProxy<decltype(first), OCCTBinding::OcafOwnerPolicy>(&first);
  const int baseline = data->GetRefCount();
  const auto result = Attempt(failAt, [&] { OCCTBinding::TrackProxy<occ::handle<TDF_Attribute>, OCCTBinding::OcafOwnerPolicy>(&second); });
  Counts(result.failed ? 1 : 2, 1, 1);
  Require(data->GetRefCount() == baseline, "shared registration duplicated or lost retained Data");
  OCCTBinding::Untrack(&second);
  Counts(1, 1, 1);
  OCCTBinding::Untrack(&first);
  Require(data->GetRefCount() == baseline - 1, "shared registration leaked its last owner");
  Counts(0, 0, 0);
  return result;
}

Result ConservativeMerge(std::size_t failAt)
{
  occ::handle<TDF_Data> firstData = new TDF_Data, secondData = new TDF_Data;
  const int firstBaseline = firstData->GetRefCount(), secondBaseline = secondData->GetRefCount();
  int first, second, identity;
  OCCTBinding::Track(&first, &identity, {{firstData}, true});
  const auto result = Attempt(failAt, [&] { OCCTBinding::Track(&second, &identity, {{secondData}, false}); });
  Counts(result.failed ? 1 : 2, 1, result.failed ? 1 : 2);
  Require(firstData->GetRefCount() == firstBaseline + 1, "failed owner merge changed the original owner");
  Require(secondData->GetRefCount() == secondBaseline + (result.failed ? 0 : 1), "failed owner merge retained partial snapshot");
  OCCTBinding::Untrack(&second);
  // A successful conservative merge belongs to the shared identity until an
  // authoritative refresh or its last proxy is released.
  OCCTBinding::Track(&first, &identity, {{firstData}, true});
  Require(secondData->GetRefCount() == secondBaseline, "authoritative recovery failed to release conservative owner");
  OCCTBinding::Untrack(&first);
  Require(firstData->GetRefCount() == firstBaseline, "owner merge recovery leaked Data");
  Counts(0, 0, 0);
  return result;
}

Result ChangedHandleIdentity(std::size_t failAt)
{
  occ::handle<TDF_Data> oldData = new TDF_Data, newData = new TDF_Data;
  const int oldBaseline = oldData->GetRefCount(), newBaseline = newData->GetRefCount();
  const occ::handle<TDF_Attribute> oldValue = TDataStd_Integer::Set(oldData->Root().FindChild(3), 41);
  const occ::handle<TDF_Attribute> newValue = TDataStd_Integer::Set(newData->Root().FindChild(4), 43);
  occ::handle<TDF_Attribute> proxy = oldValue;
  OCCTBinding::TrackProxy<decltype(proxy), OCCTBinding::OcafOwnerPolicy>(&proxy);
  Result result{};
  {
    OCCTBinding::RefreshOwnersOnExit<decltype(proxy), OCCTBinding::OcafOwnerPolicy> guard(&proxy);
    OCCTBinding::OwnerCallScope call;
    call.Validate();
    proxy = newValue; // Real output Handle changed before owner acquisition.
    result = Attempt(failAt, [&] { call.Complete(); });
    Counts(1, 1, 1);
    Require(oldData->GetRefCount() == oldBaseline + (result.failed ? 1 : 0), "failed identity refresh lost previous owner");
    Require(newData->GetRefCount() == newBaseline + (result.failed ? 0 : 1), "identity refresh leaked a partial new owner");
    bool invalidated = false;
    try { OCCTBinding::RequireValidProxy(&proxy); }
    catch (const OCCTBinding::InvalidatedProxy&) { invalidated = true; }
    Require(invalidated == result.failed, "actual allocator failure did not invalidate the affected proxy");
    OCCTBinding::Untrack(&proxy);
  }
  Require(oldData->GetRefCount() == oldBaseline && newData->GetRefCount() == newBaseline, "identity cleanup retained Data");
  Counts(0, 0, 0);
  return result;
}

Result CallOwnerUnion(std::size_t failAt)
{
  occ::handle<TDF_Data> firstData = new TDF_Data, secondData = new TDF_Data;
  TDF_Label first = firstData->Root().FindChild(5), second = secondData->Root().FindChild(6);
  OCCTBinding::TrackProxy<TDF_Label, OCCTBinding::OcafOwnerPolicy>(&first);
  OCCTBinding::TrackProxy<TDF_Label, OCCTBinding::OcafOwnerPolicy>(&second);
  const int firstBaseline = firstData->GetRefCount(), secondBaseline = secondData->GetRefCount();
  Result result{};
  {
    OCCTBinding::RefreshOwnersOnExit<TDF_Label, OCCTBinding::OcafOwnerPolicy> left(&first), right(&second);
    OCCTBinding::OwnerSnapshot owners;
    result = Attempt(failAt, [&] { owners = OCCTBinding::OwnersForCall(); });
    Require(owners.owners.size() == (result.failed ? 0 : 2), "call-owner union published a partial snapshot");
    owners.owners.clear();
    Counts(2, 2, 2);
    Require(firstData->GetRefCount() == firstBaseline && secondData->GetRefCount() == secondBaseline,
            "call-owner allocation failure leaked retained references");
  }
  OCCTBinding::Untrack(&second);
  OCCTBinding::Untrack(&first);
  Counts(0, 0, 0);
  return result;
}

Result NewHiddenDependency(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  occ::handle<TDF_Attribute> attribute = TDataStd_Integer::Set(data->Root().FindChild(7), 47);
  const int baseline = data->GetRefCount();
  occ::handle<OCCTBinding::OwnerDependency> pin;
  const auto result = Attempt(failAt, [&] {
    pin = new OCCTBinding::OwnerDependency(attribute, OCCTBinding::OcafOwnerPolicy::Acquire(attribute));
  });
  Counts(result.failed ? 0 : 1, result.failed ? 0 : 1, result.failed ? 0 : 1);
  Require(data->GetRefCount() == baseline + (result.failed ? 0 : 1), "hidden dependency construction retained a partial owner");
  pin.Nullify();
  Require(data->GetRefCount() == baseline, "hidden dependency construction leaked Data");
  Counts(0, 0, 0);
  return result;
}

Result HiddenDependencyValidation(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  occ::handle<TDF_Attribute> attribute = TDataStd_Integer::Set(data->Root().FindChild(8), 53);
  occ::handle<OCCTBinding::OwnerDependency> pin = new OCCTBinding::OwnerDependency(
    attribute, OCCTBinding::OcafOwnerPolicy::Acquire(attribute));
  int parent, identity;
  OCCTBinding::Track(&parent, &identity, {{pin}, true});
  const int baseline = data->GetRefCount();
  const auto result = Attempt(failAt, [&] { OCCTBinding::RequireValidProxy(&parent); });
  Counts(2, 2, 2);
  Require(data->GetRefCount() == baseline, "dependency validation allocation altered native owners");
  OCCTBinding::Untrack(&parent);
  pin.Nullify();
  Require(data->GetRefCount() == baseline - 1, "dependency validation cleanup leaked Data");
  Counts(0, 0, 0);
  return result;
}

Result HiddenDependencyCycleFiltering(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const int baseline = data->GetRefCount();
  occ::handle<TDF_Attribute> first = TDataStd_Integer::Set(data->Root().FindChild(9), 59);
  occ::handle<TDF_Attribute> second = TDataStd_Integer::Set(data->Root().FindChild(10), 61);
  occ::handle<OCCTBinding::OwnerDependency> left = new OCCTBinding::OwnerDependency(
    first, OCCTBinding::OcafOwnerPolicy::Acquire(first));
  occ::handle<OCCTBinding::OwnerDependency> right = new OCCTBinding::OwnerDependency(
    second, OCCTBinding::OcafOwnerPolicy::Acquire(second));
  occ::handle<Standard_Transient> alias(first);
  const auto result = Attempt(failAt, [&] { OCCTBinding::Track(&alias, alias.get(), {{left, right}, false}); });
  Counts(result.failed ? 2 : 3, 2, 2);
  for (const auto& owner : OCCTBinding::OwnersForIdentity(first.get()).owners)
    Require(dynamic_cast<OCCTBinding::OwnerDependency*>(owner.get()) == nullptr, "failed pin filtering published a dependency cycle");
  alias.Nullify();
  OCCTBinding::Untrack(&alias);
  left.Nullify(); right.Nullify();
  Require(data->GetRefCount() == baseline, "pin filtering fault retained discarded dependency owners");
  Counts(0, 0, 0);
  return result;
}

struct AllocationTraversalNode : Standard_Transient
{
  occ::handle<AllocationTraversalNode> next;
  occ::handle<TDF_Attribute> attribute;
};
struct VisitAllocationTraversalNode
{
  void operator()(OCCTBinding::OwnerTraversal& traversal, const AllocationTraversalNode& node) const
  {
    traversal.Attribute(node.attribute, [](const auto& value) { return OCCTBinding::OcafOwnerPolicy::Acquire(value); });
    traversal.Visit(node.next, *this);
  }
};

Result RecursiveDependencyCollection(std::size_t failAt)
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const int baseline = data->GetRefCount();
  occ::handle<AllocationTraversalNode> node = new AllocationTraversalNode;
  node->next = node;
  node->attribute = TDataStd_Integer::Set(data->Root().FindChild(11), 67);
  OCCTBinding::OwnerSnapshot owners;
  Result result{};
  {
    OCCTBinding::OwnerTraversal traversal;
    result = Attempt(failAt, [&] {
      traversal.Visit(node, VisitAllocationTraversalNode{});
      owners = std::move(traversal).Finish();
    });
  }
  owners.owners.clear();
  Counts(0, 0, 0);
  Require(data->GetRefCount() == baseline, "recursive collection fault leaked hidden owner state");
  node->next.Nullify();
  return result;
}

void BucketGrowthFailure(bool sharedIdentity, std::size_t minimumSize)
{
  std::array<int, 4096> tokens{};
  int identity;
  std::size_t inserted = 0;
  bool failed = false;
  try
  {
    // Earlier node/vector measurements establish a lower bound that lets
    // those allocations succeed. The next larger allocation is a real hash
    // bucket array, in the identity map or the shared-identity proxy map.
    AllocationFault::Window window(0, minimumSize);
    for (; inserted < tokens.size(); ++inserted)
      OCCTBinding::Track(&tokens[inserted], sharedIdentity ? &identity : &tokens[inserted], {{}, true});
  }
  catch (const std::bad_alloc&) { failed = true; }
  const auto bucketBytes = AllocationFault::failedSize;
  Require(failed && inserted > 0 && inserted < tokens.size() && bucketBytes >= minimumSize,
          "actual hash bucket allocation failure was not observed");
  Counts(inserted, sharedIdentity ? 1 : inserted, 0);
  Require(!OCCTBinding::IsTracked(&tokens[inserted]), "bucket failure published a partial proxy");
  // Normal recovery must perform the same insertion and real table growth.
  OCCTBinding::Track(&tokens[inserted], sharedIdentity ? &identity : &tokens[inserted], {{}, true});
  Counts(inserted + 1, sharedIdentity ? 1 : inserted + 1, 0);
  for (std::size_t index = 0; index <= inserted; ++index) OCCTBinding::Untrack(&tokens[index]);
  Counts(0, 0, 0);
  std::cout << "allocator-bucket: " << (sharedIdentity ? "proxy" : "identity")
            << "; successful_before_fault=" << inserted << "; failed_bytes=" << bucketBytes << '\n';
}
}

int main(int argc, char** argv)
{
  try
  {
    if (argc == 2)
    {
      char* end = nullptr;
      const auto target = static_cast<std::size_t>(std::strtoull(argv[1], &end, 10));
      Require(end && *end == '\0' && target <= 64, "invalid bootstrap allocation index");
      const auto bootstrap = Attempt(target, [] { Counts(0, 0, 0); });
      Require(target ? bootstrap.failed && bootstrap.allocations == target : !bootstrap.failed && bootstrap.allocations > 0,
              "measured registry bootstrap allocation failure was not observed");
      Counts(0, 0, 0); // Retry the real static initialization after failure.
      std::cout << "registry-bootstrap: passed; requested=" << target << "; bootstrap_allocations=" << bootstrap.allocations << '\n';
      return 0;
    }
    Require(argc == 1, "invalid allocator fixture arguments");
    // First-use static initialization must also recover after its real heap
    // allocation fails, without leaving an initialized but null registry.
    const auto bootstrap = Attempt(1, [] { Counts(0, 0, 0); });
    Require(bootstrap.failed && bootstrap.allocations == 1, "registry bootstrap allocation did not fail");
    Counts(0, 0, 0);
    // Warm the registry/buckets before arming failures. Every tested insertion
    // still uses its actual node allocations; bootstrap OOM is a separate gate.
    int token;
    OCCTBinding::TrackProxy(&token);OCCTBinding::Untrack(&token);
    Counts(0, 0, 0);
    using Case = Result (*)(std::size_t);
    const Case scenarios[] = {NewLabel, SharedAttribute, ConservativeMerge, ChangedHandleIdentity, CallOwnerUnion,
      NewHiddenDependency, HiddenDependencyValidation, HiddenDependencyCycleFiltering, RecursiveDependencyCollection};
    const char* names[] = {"new-label", "shared-attribute", "conservative-merge", "changed-handle-identity", "call-owner-union",
      "new-hidden-dependency", "hidden-dependency-validation", "hidden-dependency-cycle-filtering", "recursive-dependency-collection"};
    constexpr int iterations = 10000;
    std::size_t faults = 0;
    std::size_t largestOrdinaryAllocation = 0;
    for (std::size_t scenario = 0; scenario < sizeof(scenarios) / sizeof(scenarios[0]); ++scenario)
    {
      const auto measured = scenarios[scenario](0);
      largestOrdinaryAllocation = (std::max)(largestOrdinaryAllocation, measured.largest);
      Require(!measured.failed && measured.allocations > 0, "registry allocation point was not actually measured");
      for (int iteration = 0; iteration < iterations; ++iteration)
      {
        for (std::size_t allocation = 1; allocation <= measured.allocations; ++allocation)
        {
          const auto result = scenarios[scenario](allocation);
          Require(result.failed && result.allocations == allocation, "a measured real allocator failure was not observed");
          ++faults;
        }
        const auto recovered = scenarios[scenario](0);
        Require(!recovered.failed && recovered.allocations == measured.allocations, "allocator error contaminated recovery or allocation shape");
      }
      std::cout << "allocator-case: " << names[scenario] << "; allocations=" << measured.allocations << "; iterations=" << iterations << '\n';
    }
    BucketGrowthFailure(false, largestOrdinaryAllocation + 1);
    BucketGrowthFailure(true, largestOrdinaryAllocation + 1);
    Counts(0, 0, 0);
    std::cout << "native-owner-allocator: passed; scenarios=9; faults=" << faults
              << "; bootstrap_faults=1; bucket_faults=2; proxies=0; identities=0; ownerReferences=0\n";
    return 0;
  }
  catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
