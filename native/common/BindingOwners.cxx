#include "BindingOwners.hxx"
#include <mutex>
#include <unordered_map>
#include <utility>

namespace
{
struct ObjectEntry
{
  size_t proxies = 0;
  size_t dependencies = 0;
  OCCTBinding::OwnerList owners;
  bool invalidated = false;
};
struct ProxyEntry
{
  const void* identity;
  bool dependency = false;
};
struct Registry
{
  std::mutex mutex;
  std::unordered_map<const void*, ProxyEntry> proxies;
  std::unordered_map<const void*, ObjectEntry> objects;
};
Registry& State()
{
  // Never destruct the bookkeeping before managed finalizers have released proxies.
  // Individual entries and their native owners are removed by Untrack.
  static Registry* state = new Registry;
  return *state;
}
thread_local OCCTBinding::OwnerCallFrame* activeFrame = nullptr;
thread_local const void* activeContext = nullptr;

using Dependencies = std::vector<occ::handle<OCCTBinding::OwnerDependency>>;
void ReadDependencies(const ObjectEntry& object, Dependencies& dependencies)
{
  if (object.invalidated) throw OCCTBinding::InvalidatedProxy();
  for (const auto& owner : object.owners)
    if (auto* dependency = dynamic_cast<OCCTBinding::OwnerDependency*>(owner.get()))
      dependencies.emplace_back(dependency);
}

void RemoveDependencies(OCCTBinding::OwnerList& owners, OCCTBinding::OwnerList& discarded)
{
  size_t count = 0;
  for (const auto& owner : owners)
    if (dynamic_cast<OCCTBinding::OwnerDependency*>(owner.get())) ++count;
  if (count == 0) return;
  discarded.reserve(count);
  size_t kept = 0;
  for (size_t index = 0; index < owners.size(); ++index)
  {
    if (dynamic_cast<OCCTBinding::OwnerDependency*>(owners[index].get()))
      discarded.emplace_back(std::move(owners[index]));
    else
    {
      if (kept != index) owners[kept] = std::move(owners[index]);
      ++kept;
    }
  }
  owners.resize(kept);
}

void TrackImpl(const void* proxy, const void* identity, OCCTBinding::OwnerSnapshot snapshot, bool dependency);

}

void OCCTBinding::RequireValidProxy(const void* proxy)
{
  Registry& state = State();
  Dependencies dependencies;
  {
    std::lock_guard<std::mutex> lock(state.mutex);
    const auto position = state.proxies.find(proxy);
    if (position == state.proxies.end()) return;
    const auto object = state.objects.find(position->second.identity);
    if (object != state.objects.end()) ReadDependencies(object->second, dependencies);
  }
  // Child validation queries the same registry. Never call it while holding
  // its mutex, and retain pins until validation completes.
  for (const auto& dependency : dependencies) dependency->Validate();
}

void OCCTBinding::RequireValidIdentity(const void* identity)
{
  Registry& state = State();
  Dependencies dependencies;
  {
    std::lock_guard<std::mutex> lock(state.mutex);
    const auto object = state.objects.find(identity);
    if (object != state.objects.end()) ReadDependencies(object->second, dependencies);
  }
  for (const auto& dependency : dependencies) dependency->Validate();
}

void OCCTBinding::InvalidateProxy(const void* proxy) noexcept
{
  Registry& state = State();
  std::lock_guard<std::mutex> lock(state.mutex);
  const auto position = state.proxies.find(proxy);
  if (position == state.proxies.end()) return;
  const auto object = state.objects.find(position->second.identity);
  if (object != state.objects.end()) object->second.invalidated = true;
}

OCCTBinding::OwnerCallScope::OwnerCallScope() noexcept : myPrevious(activeContext) { activeContext = this; }
OCCTBinding::OwnerCallScope::~OwnerCallScope() noexcept { activeContext = myPrevious; }

void OCCTBinding::OwnerCallScope::Validate(bool allowInvalid) const
{
  if (allowInvalid) return;
  for (auto* frame = activeFrame; frame && frame->context == myPrevious; frame = frame->previous)
    RequireValidProxy(frame->proxy);
}

void OCCTBinding::OwnerCallScope::Complete(std::exception_ptr actionError)
{
  std::exception_ptr refreshError;
  for (auto* frame = activeFrame; frame && frame->context == myPrevious; frame = frame->previous)
  {
    if (frame->refreshed) continue;
    frame->refreshed = true;
    try { if (frame->refresh) frame->refresh(frame->proxy); }
    catch (...)
    {
      InvalidateProxy(frame->proxy);
      if (!refreshError) refreshError = std::current_exception();
    }
  }
  if (actionError && refreshError) throw OwnerCallFailure(actionError, refreshError);
  if (refreshError) std::rethrow_exception(refreshError);
  if (actionError) std::rethrow_exception(actionError);
}

void OCCTBinding::Track(const void* proxy, const void* identity, OwnerSnapshot snapshot)
{
  TrackImpl(proxy, identity, std::move(snapshot), false);
}

namespace
{
void TrackImpl(const void* proxy, const void* identity, OCCTBinding::OwnerSnapshot snapshot, bool dependency)
{
  using namespace OCCTBinding;
  Registry& state = State();
  OwnerList releasedOwners, replacedOwners, discardedDependencies;
  std::unique_lock<std::mutex> lock(state.mutex);
  auto existing = state.proxies.find(proxy);
  const void* previous = existing == state.proxies.end() ? nullptr : existing->second.identity;
  const bool previousDependency = existing != state.proxies.end() && existing->second.dependency;
  auto destination = state.objects.end();
  if (identity) destination = state.objects.try_emplace(identity).first;
  try
  {
    bool containsSelfDependency = false;
    for (const auto& owner : snapshot.owners)
      if (auto* pin = dynamic_cast<OwnerDependency*>(owner.get()))
        if (pin->Subject() == identity) containsSelfDependency = true;
    // A snapshot that refers to its own subject through a pin must preserve
    // that subject's current leaf owners before the pin is removed.
    if (destination != state.objects.end() && (!snapshot.authoritative || containsSelfDependency))
      MergeOwners(snapshot.owners, destination->second.owners);
    // A dependency subject is a leaf. Inherited call owners may contain pins
    // to it or to other subjects; dropping all such pins prevents both self
    // and cross-subject registry cycles when a base Handle is published.
    if (identity && (dependency || destination->second.dependencies != 0))
      RemoveDependencies(snapshot.owners, discardedDependencies);
    if (existing == state.proxies.end())
      existing = state.proxies.emplace(proxy, ProxyEntry{identity, dependency}).first;
    else
      existing->second = {identity, dependency};
  }
  catch (...)
  {
    if (destination != state.objects.end() && destination->second.proxies == 0)
      state.objects.erase(destination);
    throw;
  }
  if (identity && previous != identity) ++destination->second.proxies;
  if (identity)
  {
    if (dependency && (previous != identity || !previousDependency)) ++destination->second.dependencies;
    if (!dependency && previous == identity && previousDependency) --destination->second.dependencies;
    replacedOwners.swap(destination->second.owners);
    destination->second.owners = std::move(snapshot.owners);
  }
  if (previous && previous != identity)
  {
    auto old = state.objects.find(previous);
    if (old != state.objects.end())
    {
      if (previousDependency) --old->second.dependencies;
      if (--old->second.proxies == 0)
      {
        releasedOwners.swap(old->second.owners);
        state.objects.erase(old);
      }
    }
  }
  lock.unlock();
  // Releasing Data can destroy document/attribute graphs. Do it outside the mutex.
}
}

OCCTBinding::OwnerDependency::OwnerDependency(occ::handle<Standard_Transient> subject, OwnerSnapshot owners)
  : mySubject(std::move(subject))
{
  if (mySubject.IsNull()) throw std::invalid_argument("Owner dependency requires a nonnull native subject");
  Refresh(std::move(owners));
}

OCCTBinding::OwnerDependency::~OwnerDependency()
{
  // Release the Handle while its document owners are still registered (for
  // ordinary Handle proxies DeleteProxy holds them in a local instead). The
  // entry is removed inside the destructor, before this object's storage is freed.
  mySubject.Nullify();
  Untrack(&mySubject);
}

const Standard_Transient* OCCTBinding::OwnerDependency::Subject() const noexcept { return mySubject.get(); }

void OCCTBinding::OwnerDependency::Refresh(OwnerSnapshot owners)
{
  RequireValidIdentity(mySubject.get());
  if (!owners.authoritative) throw std::invalid_argument("Owner dependency requires authoritative leaf owners");
  for (const auto& owner : owners.owners)
    if (dynamic_cast<OwnerDependency*>(owner.get()))
      throw std::invalid_argument("Owner dependency snapshots must contain leaf owners only");
  TrackImpl(&mySubject, mySubject.get(), std::move(owners), true);
}

void OCCTBinding::OwnerDependency::Validate() const { RequireValidProxy(&mySubject); }

void OCCTBinding::Untrack(const void* proxy) noexcept
{
  // Releasing Data can destroy document/attribute graphs. Detach returns the
  // owners, so they are destroyed here, outside the registry mutex.
  const OwnerList releasedOwners = Detach(proxy);
}

OCCTBinding::OwnerList OCCTBinding::Detach(const void* proxy) noexcept
{
  Registry& state = State();
  OwnerList releasedOwners;
  std::unique_lock<std::mutex> lock(state.mutex);
  auto position = state.proxies.find(proxy);
  if (position == state.proxies.end()) return releasedOwners;
  const void* identity = position->second.identity;
  const bool dependency = position->second.dependency;
  state.proxies.erase(position);
  if (identity)
  {
    auto object = state.objects.find(identity);
    if (object != state.objects.end())
    {
      if (dependency) --object->second.dependencies;
      if (--object->second.proxies == 0)
      {
        releasedOwners.swap(object->second.owners);
        state.objects.erase(object);
      }
    }
  }
  lock.unlock();
  return releasedOwners;
}

bool OCCTBinding::IsTracked(const void* proxy) noexcept
{
  Registry& state = State();
  std::lock_guard<std::mutex> lock(state.mutex);
  return state.proxies.find(proxy) != state.proxies.end();
}

OCCTBinding::OwnerSnapshot OCCTBinding::OwnersForIdentity(const void* identity)
{
  Registry& state = State();
  std::lock_guard<std::mutex> lock(state.mutex);
  auto object = state.objects.find(identity);
  return {object == state.objects.end() ? OwnerList{} : object->second.owners, false};
}

OCCTBinding::RegistryStatistics OCCTBinding::GetRegistryStatistics()
{
  Registry& state = State();
  std::lock_guard<std::mutex> lock(state.mutex);
  RegistryStatistics result{state.proxies.size(), state.objects.size(), 0};
  for (const auto& item : state.objects) result.ownerReferences += item.second.owners.size();
  return result;
}

void OCCTBinding::PushFrame(OwnerCallFrame* frame) noexcept
{
  frame->previous = activeFrame;
  frame->context = activeContext;
  activeFrame = frame;
}

void OCCTBinding::PopFrame(OwnerCallFrame* frame) noexcept
{
  if (activeFrame == frame) activeFrame = frame->previous;
}

void OCCTBinding::ForgetFrames(const void* proxy) noexcept
{
  if (!proxy) return;
  // Frames of all scopes on this thread, including callers that re-entered
  // the binding: none of them may refresh, validate or read owners through
  // an address whose storage is about to be freed.
  for (OwnerCallFrame* frame = activeFrame; frame; frame = frame->previous)
    if (frame->proxy == proxy)
    {
      frame->refreshed = true;
      frame->proxy = nullptr;
    }
}

OCCTBinding::OwnerSnapshot OCCTBinding::OwnersForCall()
{
  Registry& state = State();
  std::lock_guard<std::mutex> lock(state.mutex);
  OwnerSnapshot result;
  for (OwnerCallFrame* frame = activeFrame; frame; frame = frame->previous)
  {
    auto proxy = state.proxies.find(frame->proxy);
    if (proxy == state.proxies.end()) continue;
    auto object = state.objects.find(proxy->second.identity);
    if (object != state.objects.end()) MergeOwners(result.owners, object->second.owners);
  }
  return result;
}
