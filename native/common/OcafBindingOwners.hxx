#pragma once
#include "BindingOwners.hxx"
#include <TDF_Attribute.hxx>
#include <TDF_Data.hxx>
#include <TDF_Label.hxx>
#include <NCollection_Sequence.hxx>
#include <NCollection_Array1.hxx>
#include <NCollection_List.hxx>
#include <type_traits>

namespace OCCTBinding
{
// Qualified generated readers may specialize this native-only hook. The
// default preserves the existing conservative behavior for non-attributes.
// A prepared reader is not enabled merely because its header was emitted.
template<class T> struct OcafTransientOwnerTraits
{
  template<class Policy> static OwnerSnapshot Acquire(const occ::handle<T>&) { return {}; }
};
}

// Enabled only by a source-qualified production binding input. The generated
// specialization is defined before the policy can instantiate its root hook.
#ifdef OCCT_BINDING_PERSISTENT_OWNER_HEADER
#include OCCT_BINDING_PERSISTENT_OWNER_HEADER
#endif

namespace OCCTBinding
{
struct OcafOwnerPolicy : DefaultOwnerPolicy
{
  using DefaultOwnerPolicy::Acquire;
  template<class T> static OwnerSnapshot Acquire(const T& value) { return ValueOwnerTraits<T>::template Acquire<OcafOwnerPolicy>(value); }
  static void AddData(OwnerSnapshot& result, const TDF_Label& label)
  {
    if (label.IsNull()) return;
    const occ::handle<TDF_Data> data = label.Data();
    for (const auto& owner : result.owners)
      if (owner.get() == data.get()) return;
    result.owners.emplace_back(data);
  }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<T>& value)
  {
    if (value.IsNull()) return {{}, true};
    const auto* attribute = dynamic_cast<const TDF_Attribute*>(value.get());
    if (!attribute)
      return OcafTransientOwnerTraits<Standard_Transient>::template Acquire<OcafOwnerPolicy>(
        occ::handle<Standard_Transient>(value));
    OwnerSnapshot result{{}, true};
    AddData(result, attribute->Label());
    return result;
  }
  template<class T> static OwnerSnapshot AcquireAttribute(const occ::handle<T>& value)
  {
    static_assert(std::is_base_of_v<TDF_Attribute, T>, "Hidden owner dependencies must be actual attributes");
    return Acquire(value);
  }
  static OwnerSnapshot Acquire(const TDF_Label& label)
  {
    OwnerSnapshot result{{}, true};
    AddData(result, label);
    return result;
  }
  // Resolve recursively in this policy: calling the base RangeOwners would
  // statically dispatch label/nested-container elements to the base policy.
  template<class Range> static OwnerSnapshot OcafRangeOwners(const Range& values)
  {
    OwnerSnapshot result{{}, true};
    bool hasUnknownElement = false;
    for (const auto& value : values)
    {
      OwnerSnapshot item = Acquire(value);
      MergeOwners(result.owners, item.owners);
      hasUnknownElement |= !item.authoritative;
    }
    if (hasUnknownElement) MergeOwners(result.owners, OwnersForCall().owners);
    return result;
  }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Sequence<T>& values) { return OcafRangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Array1<T>& values) { return OcafRangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_Array2<T>& values) { return OcafRangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const NCollection_List<T>& values) { return OcafRangeOwners(values); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HArray1<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : OcafRangeOwners(values->Array1()); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HArray2<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : OcafRangeOwners(values->Array2()); }
  template<class T> static OwnerSnapshot Acquire(const occ::handle<NCollection_HSequence<T>>& values) { return values.IsNull() ? OwnerSnapshot{{}, true} : OcafRangeOwners(values->Sequence()); }
  template<class K, class H> static OwnerSnapshot Acquire(const NCollection_Map<K, H>& values) { return OcafRangeOwners(values); }
  template<class K, class H> static OwnerSnapshot Acquire(const NCollection_IndexedMap<K, H>& values) { return OcafRangeOwners(values); }
  template<class Map> static OwnerSnapshot OcafDataMapOwners(const Map& values)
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
  template<class K, class V, class H> static OwnerSnapshot Acquire(const NCollection_DataMap<K, V, H>& values) { return OcafDataMapOwners(values); }
  template<class K, class V, class H> static OwnerSnapshot Acquire(const NCollection_IndexedDataMap<K, V, H>& values) { return OcafDataMapOwners(values); }
};
}
