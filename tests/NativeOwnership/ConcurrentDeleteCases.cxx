// Two-thread cases for proxy deletion (D180, Cadoryx dumps of 2026-12-04).
//
// A generated CSharp_OCCT_delete_<T> runs these steps on one thread:
//   1. the self `in` typemap from generator/occtwrap/ownership.py pushes a
//      RefreshOwnersOnExit<T> frame for the proxy being deleted;
//   2. OCCT_AUTO_DESTRUCTOR_EXCEPTION (generator/interfaces/common/AutoSafety.i)
//      opens an OwnerCallScope and invalidates the proxy's views;
//   3. the action calls OCCTBinding::DeleteProxy, which frees the storage;
//   4. bindingCall.Complete() refreshes the frames of that scope.
// Once step 3 frees the storage, another thread (a finalizer, or any caller)
// may receive the same address and register a proxy of another type there.
// The cases below hand the freed block to a second thread at the two places
// where that happened in the dumps, deterministically: a class-specific
// operator delete keeps the block instead of freeing it, and the second
// thread's class-specific operator new returns exactly that block.
#include "BindingOwners.hxx"
#include <Standard_Transient.hxx>
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <future>
#include <iostream>
#include <new>
#include <optional>
#include <stdexcept>
#include <string>
#include <thread>
#include <utility>
#include <vector>

namespace
{
constexpr std::uint64_t DoomedMagic = 0xD0D0D0D0D0D0D0D0ull;
constexpr std::uint64_t ReuserMagic = 0x5E5E5E5E5E5E5E5Eull;

// The block that the deleting thread released and that the other thread
// receives next. Only one block is in flight at a time.
void* releasedBlock = nullptr;
// Called by Doomed::operator delete after the native destructor finished.
std::function<void(void*)> onRelease;

struct Doomed
{
  std::uint64_t magic = DoomedMagic;
  Standard_Transient* owner;
  explicit Doomed(Standard_Transient* value) : owner(value) {}
  ~Doomed();
  static void* operator new(std::size_t size)
  {
    if (void* block = std::malloc(size)) return block;
    throw std::bad_alloc();
  }
  static void operator delete(void* block) noexcept
  {
    releasedBlock = block;
    if (onRelease) onRelease(block);
  }
};

struct Reuser
{
  std::uint64_t magic = ReuserMagic;
  Standard_Transient* owner;
  explicit Reuser(Standard_Transient* value) : owner(value) {}
  static void* operator new(std::size_t size)
  {
    static_assert(sizeof(Reuser) == sizeof(Doomed));
    if (size != sizeof(Doomed) || !releasedBlock) throw std::logic_error("No released block to reuse");
    return std::exchange(releasedBlock, nullptr);
  }
  static void operator delete(void* block) noexcept { std::free(block); }
};

std::atomic<int> foreignRefreshes{0};
std::atomic<int> ownerCountInDestructor{-1};

Doomed::~Doomed() { ownerCountInDestructor = owner->GetRefCount(); }

struct DoomedPolicy
{
  static OCCTBinding::OwnerSnapshot Acquire(const Doomed& value)
  {
    // Before the fix the deleting thread refreshed its frame here after the
    // storage had become another thread's object. Never dereference owner then.
    if (value.magic != DoomedMagic)
    {
      ++foreignRefreshes;
      return {{}, true};
    }
    return {{occ::handle<Standard_Transient>(value.owner)}, true};
  }
};

struct ReuserPolicy
{
  static OCCTBinding::OwnerSnapshot Acquire(const Reuser& value)
  {
    if (value.magic != ReuserMagic) throw std::logic_error("Reuser policy read foreign storage");
    return {{occ::handle<Standard_Transient>(value.owner)}, true};
  }
};

// The exact step sequence of a generated destructor export, with a point
// between the action and Complete at which the scheduler may run another thread.
template<class T, class Policy, class AfterAction>
void GeneratedDestructor(T* arg1, AfterAction afterAction)
{
  std::optional<OCCTBinding::RefreshOwnersOnExit<T, Policy>> bindingOwnerGuard1;
  bindingOwnerGuard1.emplace(arg1);
  OCCTBinding::OwnerCallScope bindingCall;
  OCCTBinding::InvalidateViewProxy(arg1);
  try { OCCTBinding::DeleteProxy(arg1); }
  catch (...) { bindingCall.Complete(std::current_exception()); throw; }
  afterAction();
  bindingCall.Complete();
}

// Runs on the second thread: takes the released block, registers its own
// proxy there with its own owner, and reports the proxy.
class ReusingThread
{
public:
  explicit ReusingThread(Standard_Transient* owner)
    : myOwner(owner), myThread([this] { Run(); }) {}
  ~ReusingThread() { Finish(); }
  // Called on the deleting thread at the chosen interleaving point. It may run
  // inside a noexcept operator delete, so failures are reported, not thrown.
  Reuser* ReuseNow() noexcept
  {
    try
    {
      myReuse = true;
      Signal(myGo);
      return myRegistered.get_future().get();
    }
    catch (const std::exception& error) { myError = error.what(); }
    return nullptr;
  }
  void Finish() noexcept
  {
    if (!myThread.joinable()) return;
    Signal(myGo);
    Signal(myRelease);
    myThread.join();
  }
  const std::string& Error() const noexcept { return myError; }
private:
  void Run()
  {
    try
    {
      myGo.get_future().get();
      if (!myReuse) return; // the case ended before its interleaving point
      auto* proxy = new Reuser(myOwner);
      OCCTBinding::TrackProxy<Reuser, ReuserPolicy>(proxy);
      myRegistered.set_value(proxy);
    }
    catch (...) { myRegistered.set_exception(std::current_exception()); }
    myRelease.get_future().wait();
  }
  static void Signal(std::promise<void>& promise) noexcept
  {
    try { promise.set_value(); } catch (const std::future_error&) {} // already signalled
  }
  Standard_Transient* myOwner;
  bool myReuse = false;
  std::string myError;
  std::promise<void> myGo, myRelease;
  std::promise<Reuser*> myRegistered;
  std::thread myThread; // last: starts after every member above exists
};

struct CaseResult
{
  std::vector<std::string> failures;
  void Require(bool value, const std::string& message) { if (!value) failures.push_back(message); }
};

enum class Interleaving
{
  // The other thread registers at the freed address before the deleting
  // thread leaves DeleteProxy (before the fix: between delete and Untrack).
  InsideDeleteProxy,
  // The other thread registers after DeleteProxy returned, before Complete
  // refreshes the destructor's self frame.
  BeforeComplete,
};

void RunCase(Interleaving interleaving, CaseResult& result)
{
  const occ::handle<Standard_Transient> doomedOwner = new Standard_Transient;
  const occ::handle<Standard_Transient> reuserOwner = new Standard_Transient;
  foreignRefreshes = 0;
  ownerCountInDestructor = -1;
  releasedBlock = nullptr;

  auto* doomed = new Doomed(doomedOwner.get());
  OCCTBinding::TrackProxy<Doomed, DoomedPolicy>(doomed);
  result.Require(doomedOwner->GetRefCount() == 2, "doomed proxy did not register its owner");
  const void* address = doomed;

  ReusingThread other(reuserOwner.get());
  Reuser* reused = nullptr;
  struct ResetHook { ~ResetHook() { onRelease = nullptr; } } resetHook;
  if (interleaving == Interleaving::InsideDeleteProxy)
    onRelease = [&](void*) { reused = other.ReuseNow(); };
  GeneratedDestructor<Doomed, DoomedPolicy>(doomed, [&]
  {
    if (interleaving == Interleaving::BeforeComplete) reused = other.ReuseNow();
  });
  onRelease = nullptr;

  result.Require(other.Error().empty(), "second thread failed: " + other.Error());
  result.Require(reused == address, "second thread did not receive the freed address");
  // The deleted proxy's own owners stay alive until its destructor finished.
  result.Require(ownerCountInDestructor == 2, "deleted proxy lost its owners before its destructor ran");
  result.Require(doomedOwner->GetRefCount() == 1, "deleted proxy kept its owners after deletion");
  result.Require(foreignRefreshes == 0, "destructor refreshed another thread's proxy at the freed address");
  result.Require(reused && OCCTBinding::IsTracked(reused), "destructor removed another thread's registration");
  result.Require(reuserOwner->GetRefCount() == 2, "another thread's proxy lost its registered owner");
  {
    // The snapshot holds its own references; release them before the counts below.
    const auto registered = OCCTBinding::OwnersForIdentity(address);
    result.Require(registered.owners.size() == 1 && registered.owners[0] == reuserOwner,
                   "registry no longer holds the reusing proxy's owner");
  }

  other.Finish();
  if (reused) OCCTBinding::DeleteProxy(reused);
  result.Require(reuserOwner->GetRefCount() == 1, "reusing proxy kept its owner after deletion");
  const auto counts = OCCTBinding::GetRegistryStatistics();
  result.Require(counts.proxies == 0 && counts.identities == 0 && counts.ownerReferences == 0,
                 "registry not empty after the case");
}
}

int main(int argc, char** argv)
{
  const int iterations = argc > 1 ? std::stoi(argv[1]) : 200;
  struct { const char* name; Interleaving interleaving; } cases[] = {
    {"reuse-inside-delete-proxy", Interleaving::InsideDeleteProxy},
    {"reuse-before-destructor-complete", Interleaving::BeforeComplete},
  };
  int failed = 0;
  for (const auto& item : cases)
  {
    CaseResult result;
    int iteration = 0;
    try
    {
      for (; iteration < iterations && result.failures.empty(); ++iteration) RunCase(item.interleaving, result);
    }
    catch (const std::exception& error) { result.failures.push_back(std::string("exception: ") + error.what()); }
    if (result.failures.empty())
      std::cout << item.name << ": passed; iterations=" << iterations << '\n';
    else
    {
      ++failed;
      std::cout << item.name << ": failed at iteration " << iteration << '\n';
      for (const auto& failure : result.failures) std::cout << "  - " << failure << '\n';
    }
  }
  std::cout << "native-owner-concurrent-delete: " << (failed ? "failed" : "passed")
            << "; cases=2; failed=" << failed << "; iterations=" << iterations << '\n';
  return failed ? 1 : 0;
}
