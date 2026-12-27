#pragma once
#include "BindingOwners.hxx"
#include <unordered_set>

namespace OCCTBinding
{
// One collector per owner refresh. Native Handle cycles are visited once;
// generated source-qualified visitors read fields without moving native state.
// This collector does not break or otherwise change OCCT's own object cycles.
class OwnerTraversal
{
public:
  explicit OwnerTraversal(OwnerList previous = {}) : myPrevious(std::move(previous)) {}

  template<class T, class Visitor>
  void Visit(const occ::handle<T>& value, Visitor&& visitor)
  {
    if (Enter(value)) std::forward<Visitor>(visitor)(*this, static_cast<const T&>(*value));
  }

  template<class T, class AcquireLeaf>
  void Attribute(const occ::handle<T>& value, AcquireLeaf&& acquire)
  {
    if (!Enter(value)) return;
    OwnerSnapshot leaf = std::forward<AcquireLeaf>(acquire)(value);
    occ::handle<OwnerDependency> pin;
    for (const auto& previous : myPrevious)
      if (auto* dependency = dynamic_cast<OwnerDependency*>(previous.get()))
        if (dependency->Subject() == static_cast<const Standard_Transient*>(value.get()))
        {
          pin = dependency;
          break;
        }
    if (pin.IsNull()) pin = new OwnerDependency(occ::handle<Standard_Transient>(value), std::move(leaf));
    else pin->Refresh(std::move(leaf));
    myResult.owners.emplace_back(pin);
  }

  void Merge(OwnerSnapshot snapshot)
  {
    MergeOwners(myResult.owners, snapshot.owners);
    myResult.authoritative &= snapshot.authoritative;
  }

  // Unknown native types retain existing/call owners conservatively. Their
  // presence remains a qualification gap, not an authoritative empty result.
  void Unknown(const Standard_Transient* subject)
  {
    Merge(OwnersForIdentity(subject));
    Merge(OwnersForCall());
    myResult.authoritative = false;
  }

  OwnerSnapshot Finish() && { return std::move(myResult); }
  std::size_t VisitedCount() const noexcept { return myVisited.size(); }

private:
  template<class T> bool Enter(const occ::handle<T>& value)
  {
    if (value.IsNull()) return false;
    const auto* identity = static_cast<const Standard_Transient*>(value.get());
    RequireValidIdentity(identity);
    return myVisited.insert(identity).second;
  }

  OwnerList myPrevious;
  OwnerSnapshot myResult{{}, true};
  std::unordered_set<const Standard_Transient*> myVisited;
};
}
