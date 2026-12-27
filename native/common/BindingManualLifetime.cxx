#include "BindingGuardErrors.hxx"
#include "BindingManualLifetime.hxx"
#include <limits>
#include <utility>
#include <Standard_DomainError.hxx>

namespace OCCTBinding
{
struct ManualLifetime::State
{
  explicit State(OwnerSnapshot value) : owners(std::move(value)) {}
  ~State() noexcept
  {
    if (!object) return;
    // Only frozen Standard_Transient's noexcept counter operations and qualified
    // default Delete are used. Its virtual destructor is nonthrowing. Handles
    // cannot coexist with this state; all manual credits belong to this state.
    while (object->GetRefCount() > 0) object->Standard_Transient::DecrementRefCounter();
    auto* value = std::exchange(object, nullptr);
    value->Standard_Transient::Delete();
  }
  Standard_Transient* object = nullptr;
  OwnerSnapshot owners;
};

ManualLifetime::ManualLifetime(std::shared_ptr<State> value) noexcept : myState(std::move(value)) {}
ManualLifetime::ManualLifetime(const ManualLifetime&) noexcept = default;
ManualLifetime::ManualLifetime(ManualLifetime&&) noexcept = default;
ManualLifetime::~ManualLifetime() noexcept = default;
bool ManualLifetime::IsActive() const noexcept { return myState && myState->object; }
Standard_Transient* ManualLifetime::RequireActive() const
{
  if (!IsActive()) throw InvalidatedProxy();
  return myState->object;
}
int ManualLifetime::GetRefCount() const { return RequireActive()->GetRefCount(); }
OwnerSnapshot ManualLifetime::Owners() const { return myState ? myState->owners : OwnerSnapshot{{}, true}; }
ManualLifetime ManualLifetime::Take(Standard_Transient*& source, const void* proxy)
{
  RequireValidProxy(proxy);
  if (!source) throw OCCTBinding::GuardNullObject("Null source Handle");
  OwnerSnapshot owners = OwnersForIdentity(source);
  MergeOwners(owners.owners, OwnersForCall().owners);
  // Allocate all potentially throwing metadata before emptying the Handle.
  // A failure leaves the original proxy and its reference count unchanged.
  auto state = std::make_shared<State>(std::move(owners));
  if (source->GetRefCount() != 1) throw OCCTBinding::GuardDomainError("Manual lifetime requires the sole native reference");
  auto* object = source;
  source = nullptr;
  object->Standard_Transient::DecrementRefCounter();
  state->object = object;
  return ManualLifetime(std::move(state));
}
void ManualLifetime::IncrementOriginal() const
{
  auto* value = RequireActive();
  if (value->GetRefCount() == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Reference counter overflow");
  value->Standard_Transient::IncrementRefCounter();
}
int ManualLifetime::DecrementOriginal() const
{
  auto* value = RequireActive();
  if (value->GetRefCount() <= 0) throw OCCTBinding::GuardDomainError("Manual reference counter is already zero");
  return value->Standard_Transient::DecrementRefCounter();
}
void ManualLifetime::DeleteOriginal() const
{
  auto* value = RequireActive();
  if (value->GetRefCount() != 0) throw OCCTBinding::GuardDomainError("Release manual references before Delete");
  myState->object = nullptr;
  value->Standard_Transient::Delete();
}
occ::handle<Standard_Transient> ManualLifetime::RestoreHandle() const
{
  auto* value = RequireActive();
  if (value->GetRefCount() != 0) throw OCCTBinding::GuardDomainError("Release manual references before restoring a Handle");
  occ::handle<Standard_Transient> result(value);
  myState->object = nullptr;
  return result;
}
}
