#include "OcafBindingOwners.hxx"
#include "BindingOwnerTraversal.hxx"
#include <TDataStd_Integer.hxx>
#include <iostream>
#include <memory>
#include <chrono>
#include <stdexcept>

namespace
{
void Require(bool value, const char* message)
{
  if (!value) throw std::runtime_error(message);
}

template<class T> struct Proxy
{
  std::unique_ptr<T> value;
  explicit Proxy(const T& input) : value(std::make_unique<T>(input))
  {
    OCCTBinding::TrackProxy<T, OCCTBinding::OcafOwnerPolicy>(value.get());
  }
  ~Proxy() { Reset(); }
  void Reset()
  {
    OCCTBinding::DeleteProxy(value.release());
  }
};

bool refreshFailed = false;
void RefreshError(const char*) { refreshFailed = true; }

void AttributeUpcastKeepsData()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const TDF_Label label = data->Root().FindChild(9);
  Proxy<occ::handle<TDataStd_Integer>> integer(TDataStd_Integer::Set(label, 37));
  Proxy<occ::handle<Standard_Transient>> base(*integer.value);
  integer.Reset(); data.Nullify();
  const auto value = occ::down_cast<TDataStd_Integer>(*base.value);
  Require(value->Get() == 37 && value->Label().Tag() == 9, "base Handle lost label data");
}

void NestedArrayKeepsDataAndReleasesIt()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const int baseline = data->GetRefCount();
  NCollection_Sequence<TDF_Label> labels;
  labels.Append(data->Root().FindChild(5));
  NCollection_Array2<NCollection_Sequence<TDF_Label>> grid(1, 1, 1, 1);
  grid.SetValue(1, 1, labels);
  {
    Proxy<decltype(grid)> proxy(grid);
    Require(data->GetRefCount() > baseline, "nested labels did not retain data");
    {
      OCCTBinding::RefreshOwnersOnExit<decltype(grid), OCCTBinding::OcafOwnerPolicy> guard(proxy.value.get(), RefreshError);
      NCollection_Sequence<TDF_Label> empty;
      proxy.value->SetValue(1, 1, empty);
    }
    Require(data->GetRefCount() == baseline, "cleared container retained obsolete data");
  }
}

void OutputHandleRefreshAndNullify()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const TDF_Label label = data->Root().FindChild(12);
  const occ::handle<TDataStd_Integer> stored = TDataStd_Integer::Set(label, 81);
  Proxy<occ::handle<TDF_Attribute>> output{occ::handle<TDF_Attribute>()};
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<TDF_Attribute>, OCCTBinding::OcafOwnerPolicy> guard(output.value.get(), RefreshError);
    Require(label.FindAttribute(TDataStd_Integer::GetID(), *output.value), "FindAttribute failed");
  }
  const int withOwner = data->GetRefCount();
  Require(withOwner > 1, "output Handle did not acquire a Data owner");
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<TDF_Attribute>, OCCTBinding::OcafOwnerPolicy> guard(output.value.get(), RefreshError);
    output.value->Nullify();
  }
  Require(data->GetRefCount() == withOwner - 1, "Nullify did not release output owner");
}

void ExceptionalMutationRefreshesOwners()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const int baseline = data->GetRefCount();
  Proxy<NCollection_Sequence<TDF_Label>> labels{NCollection_Sequence<TDF_Label>()};
  try
  {
    OCCTBinding::RefreshOwnersOnExit<NCollection_Sequence<TDF_Label>, OCCTBinding::OcafOwnerPolicy> guard(labels.value.get(), RefreshError);
    labels.value->Append(data->Root().FindChild(21));
    throw std::runtime_error("intentional operation failure after mutation");
  }
  catch (const std::runtime_error&) {}
  Require(data->GetRefCount() > baseline, "exception path skipped owner refresh");
  labels.Reset();
  Require(data->GetRefCount() == baseline, "released proxy left a registry owner");
}

void DestructorDoesNotRefreshFreedStorage()
{
  Proxy<occ::handle<TDF_Data>> data{occ::handle<TDF_Data>(new TDF_Data)};
  OCCTBinding::RefreshOwnersOnExit<occ::handle<TDF_Data>, OCCTBinding::OcafOwnerPolicy> guard(data.value.get(), RefreshError);
  data.Reset();
  // The guard must consult registry membership before dereferencing its pointer.
}

void HandleContainerOwnerSurvivesUpcastAndMutation()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  const int baseline = data->GetRefCount();
  using Labels = NCollection_HSequence<TDF_Label>;
  occ::handle<Labels> raw = new Labels;
  raw->Append(data->Root().FindChild(42));
  Proxy<occ::handle<Labels>> labels(raw);
  Proxy<occ::handle<Standard_Transient>> base(*labels.value);
  raw.Nullify();
  Require(data->GetRefCount() > baseline, "Handle container did not retain label data");
  labels.Reset();
  Proxy<occ::handle<Labels>> restored(occ::down_cast<Labels>(*base.value));
  Require((*restored.value)->Value(1).Tag() == 42, "upcast Handle lost container owners");
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<Labels>, OCCTBinding::OcafOwnerPolicy> guard(restored.value.get(), RefreshError);
    (*restored.value)->Clear();
  }
  Require(data->GetRefCount() == baseline, "cleared shared HSequence retained obsolete Data");
}

void MapRetainsBothKeysAndValues()
{
  occ::handle<TDF_Data> keyData = new TDF_Data;
  occ::handle<TDF_Data> valueData = new TDF_Data;
  const int keyBaseline = keyData->GetRefCount(), valueBaseline = valueData->GetRefCount();
  const TDF_Label key = keyData->Root().FindChild(3);
  const TDF_Label value = valueData->Root().FindChild(7);
  using Map = NCollection_DataMap<TDF_Label, TDF_Label>;
  Map raw;
  raw.Bind(key, value);
  Proxy<Map> map(raw);
  Proxy<Map> copy(*map.value);
  Require(keyData->GetRefCount() > keyBaseline, "DataMap did not retain key Data");
  Require(valueData->GetRefCount() > valueBaseline, "DataMap did not retain value Data");
  copy.Reset();
  {
    OCCTBinding::RefreshOwnersOnExit<Map, OCCTBinding::OcafOwnerPolicy> guard(map.value.get(), RefreshError);
    map.value->Bind(key, TDF_Label());
  }
  Require(valueData->GetRefCount() == valueBaseline, "Rebinding retained obsolete value Data");
  Require(keyData->GetRefCount() > keyBaseline, "Rebinding released live key Data");
  {
    OCCTBinding::RefreshOwnersOnExit<Map, OCCTBinding::OcafOwnerPolicy> guard(map.value.get(), RefreshError);
    map.value->Clear();
  }
  Require(keyData->GetRefCount() == keyBaseline, "Cleared DataMap retained key Data");
}

void ThrowingDestructorReleasesOwners()
{
  struct ThrowingValue
  {
    TDF_Label label;
    bool* visited;
    ~ThrowingValue() noexcept(false)
    {
      *visited = label.Tag() == 53;
      throw std::runtime_error("expected destructor failure");
    }
  };
  struct Policy
  {
    static OCCTBinding::OwnerSnapshot Acquire(const ThrowingValue& value)
    {
      return OCCTBinding::OcafOwnerPolicy::Acquire(value.label);
    }
  };
  occ::handle<TDF_Data> data = new TDF_Data;
  bool visited = false, caught = false;
  auto* proxy = new ThrowingValue{data->Root().FindChild(53), &visited};
  OCCTBinding::TrackProxy<ThrowingValue, Policy>(proxy);
  data.Nullify(); // The registry must keep the data alive through the destructor.
  try
  {
    OCCTBinding::RefreshOwnersOnExit<ThrowingValue, Policy> guard(proxy, RefreshError);
    OCCTBinding::DeleteProxy(proxy);
  }
  catch (const std::runtime_error& error)
  {
    caught = std::string(error.what()) == "expected destructor failure";
  }
  Require(visited && caught, "destructor lost retained data or its original exception");
}

struct CountingPolicy : OCCTBinding::DefaultOwnerPolicy
{
  inline static int acquisitions = 0;
  static OCCTBinding::OwnerSnapshot Acquire(const int&) { ++acquisitions; return {{}, true}; }
};

void NestedCallsRefreshTheirOwnFrames()
{
  int outerValue = 1, innerValue = 2;
  OCCTBinding::TrackProxy(&outerValue);
  OCCTBinding::TrackProxy(&innerValue);
  CountingPolicy::acquisitions = 0;
  {
    OCCTBinding::RefreshOwnersOnExit<int, CountingPolicy> outer(&outerValue);
    OCCTBinding::OwnerCallScope outerCall;
    outerCall.Validate();
    {
      OCCTBinding::RefreshOwnersOnExit<int, CountingPolicy> inner(&innerValue);
      OCCTBinding::OwnerCallScope innerCall;
      innerCall.Validate();
      innerCall.Complete();
      innerCall.Complete();
      Require(CountingPolicy::acquisitions == 1, "nested call refreshed caller frames or refreshed twice");
    }
    outerCall.Complete();
    Require(CountingPolicy::acquisitions == 2, "outer call did not refresh its own frame");
  }
  OCCTBinding::Untrack(&innerValue);
  OCCTBinding::Untrack(&outerValue);
}

struct FailingLabelPolicy : OCCTBinding::OcafOwnerPolicy
{
  static OCCTBinding::OwnerSnapshot Acquire(const TDF_Label&) { throw std::bad_alloc(); }
};

void FailedLabelRefreshRejectsDanglingStorage()
{
  occ::handle<TDF_Data> previous = new TDF_Data;
  occ::handle<TDF_Data> replacement = new TDF_Data;
  const int baseline = previous->GetRefCount();
  Proxy<TDF_Label> label(previous->Root().FindChild(61));
  {
    OCCTBinding::RefreshOwnersOnExit<TDF_Label, FailingLabelPolicy> guard(label.value.get());
    OCCTBinding::OwnerCallScope call;
    call.Validate();
    *label.value = replacement->Root().FindChild(62);
    bool failed = false;
    try { call.Complete(); } catch (const std::bad_alloc&) { failed = true; }
    Require(failed, "controlled label refresh did not fail");
    Require(previous->GetRefCount() > baseline, "failed refresh released the previously retained owner");
    replacement.Nullify(); // label now refers to freed Data. Never dereference it.
    bool blocked = false, acquireBlocked = false;
    try { call.Validate(); } catch (const OCCTBinding::InvalidatedProxy&) { blocked = true; }
    try { OCCTBinding::TrackProxy<TDF_Label, OCCTBinding::OcafOwnerPolicy>(label.value.get()); }
    catch (const OCCTBinding::InvalidatedProxy&) { acquireBlocked = true; }
    Require(blocked && acquireBlocked, "invalid label reached its dangling native storage");
    label.Reset(); // deleting TDF_Label itself does not access the referenced Data.
  }
  Require(previous->GetRefCount() == baseline, "invalid label disposal retained obsolete owner");
}

struct FailingHandlePolicy : OCCTBinding::OcafOwnerPolicy
{
  static OCCTBinding::OwnerSnapshot Acquire(const occ::handle<NCollection_HSequence<TDF_Label>>&)
  { throw std::runtime_error("controlled-handle-refresh"); }
};

void FailedRefreshInvalidatesSharedAliases()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  using Labels = NCollection_HSequence<TDF_Label>;
  occ::handle<Labels> raw = new Labels;
  raw->Append(data->Root().FindChild(71));
  Proxy<occ::handle<Labels>> labels(raw);
  Proxy<occ::handle<Standard_Transient>> base(*labels.value);
  raw.Nullify();
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<Labels>, FailingHandlePolicy> guard(labels.value.get());
    OCCTBinding::OwnerCallScope call;
    call.Validate();
    bool failed = false;
    try { call.Complete(); } catch (const std::runtime_error&) { failed = true; }
    bool blocked = false, aliasBlocked = false;
    try { OCCTBinding::RequireValidProxy(base.value.get()); }
    catch (const OCCTBinding::InvalidatedProxy&) { blocked = true; }
    occ::handle<Standard_Transient> alias(*base.value);
    try { OCCTBinding::TrackProxy(&alias); }
    catch (const OCCTBinding::InvalidatedProxy&) { aliasBlocked = true; }
    Require(failed && blocked && aliasBlocked && !OCCTBinding::IsTracked(&alias), "failed shared identity allowed an existing or new alias");
    labels.Reset();
  }
  base.Reset();
  Require(data->GetRefCount() == 1, "invalid Handle aliases retained Data after disposal");
}

void HiddenDependencyFollowsAttributeReassociation()
{
  occ::handle<TDF_Data> first = new TDF_Data;
  occ::handle<TDF_Data> second = new TDF_Data;
  const TDF_Label from = first->Root().FindChild(81);
  const TDF_Label to = second->Root().FindChild(82);
  occ::handle<TDF_Attribute> attribute = TDataStd_Integer::Set(from, 19);
  Proxy<occ::handle<TDF_Attribute>> managed(attribute);
  occ::handle<OCCTBinding::OwnerDependency> pin = new OCCTBinding::OwnerDependency(
    attribute, OCCTBinding::OcafOwnerPolicy::Acquire(attribute));
  Proxy<occ::handle<Standard_Transient>> parent(occ::handle<Standard_Transient>(new Standard_Transient));
  OCCTBinding::Track(parent.value.get(), parent.value->get(), {{pin}, true});
  pin.Nullify();
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<TDF_Attribute>, OCCTBinding::OcafOwnerPolicy> guard(managed.value.get());
    OCCTBinding::OwnerCallScope call;
    call.Validate();
    from.ForgetAttribute(attribute);
    to.AddAttribute(attribute);
    call.Complete();
  }
  Require(first->GetRefCount() == 1, "hidden dependency retained an obsolete document snapshot");
  managed.Reset();
  Require(second->GetRefCount() == 2, "managed alias disposal released a hidden subject's document");
  OCCTBinding::RequireValidProxy(parent.value.get());
  Require(attribute->Label().Tag() == 82, "hidden attribute lost its new label");
  parent.Reset();
  Require(second->GetRefCount() == 1, "hidden dependency leaked its document after parent disposal");
}

void HiddenDependencyPropagatesInvalidation()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  occ::handle<TDF_Attribute> attribute = TDataStd_Integer::Set(data->Root().FindChild(83), 23);
  Proxy<occ::handle<TDF_Attribute>> managed(attribute);
  occ::handle<OCCTBinding::OwnerDependency> pin = new OCCTBinding::OwnerDependency(
    attribute, OCCTBinding::OcafOwnerPolicy::Acquire(attribute));
  Proxy<occ::handle<Standard_Transient>> parent(occ::handle<Standard_Transient>(new Standard_Transient));
  OCCTBinding::Track(parent.value.get(), parent.value->get(), {{pin}, true});
  pin.Nullify();
  Proxy<occ::handle<Standard_Transient>> alias(*parent.value);
  OCCTBinding::InvalidateProxy(managed.value.get());
  for (const void* proxy : {static_cast<const void*>(parent.value.get()), static_cast<const void*>(alias.value.get())})
  {
    bool blocked = false;
    try { OCCTBinding::RequireValidProxy(proxy); }
    catch (const OCCTBinding::InvalidatedProxy&) { blocked = true; }
    Require(blocked, "hidden subject invalidation did not reach a parent alias");
  }
  managed.Reset(); parent.Reset(); alias.Reset();
  Require(data->GetRefCount() == 1, "invalid hidden dependency retained document owners after disposal");
}

void HiddenSubjectsRejectSelfAndCrossPinCycles()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  occ::handle<TDF_Attribute> first = TDataStd_Integer::Set(data->Root().FindChild(84), 29);
  occ::handle<TDF_Attribute> second = TDataStd_Integer::Set(data->Root().FindChild(85), 31);
  occ::handle<OCCTBinding::OwnerDependency> pinA = new OCCTBinding::OwnerDependency(
    first, OCCTBinding::OcafOwnerPolicy::Acquire(first));
  occ::handle<OCCTBinding::OwnerDependency> pinB = new OCCTBinding::OwnerDependency(
    second, OCCTBinding::OcafOwnerPolicy::Acquire(second));
  // Simulate conservative base-Handle output owners inherited from a caller
  // that owns both hidden subjects. A leaf identity must acquire neither pin.
  occ::handle<Standard_Transient> baseA(first), baseB(second);
  OCCTBinding::Track(&baseA, baseA.get(), {{pinA}, true});
  Require(data->GetRefCount() == 3, "authoritative self-pin filtering dropped a live subject's document");
  OCCTBinding::Untrack(&baseA);
  OCCTBinding::Track(&baseA, baseA.get(), {{pinA, pinB}, false});
  OCCTBinding::Track(&baseB, baseB.get(), {{pinA, pinB}, false});
  for (const auto* identity : {baseA.get(), baseB.get()})
    for (const auto& owner : OCCTBinding::OwnersForIdentity(identity).owners)
      Require(dynamic_cast<OCCTBinding::OwnerDependency*>(owner.get()) == nullptr, "leaf identity formed a pin cycle");
  pinA.Nullify(); pinB.Nullify();
  baseA.Nullify(); baseB.Nullify();
  OCCTBinding::Untrack(&baseA); OCCTBinding::Untrack(&baseB);
  Require(data->GetRefCount() == 1, "self/cross hidden dependency pins leaked registry owners");
}

struct OwnerTraversalNode : Standard_Transient
{
  occ::handle<OwnerTraversalNode> next;
  occ::handle<TDF_Attribute> attribute;
};
struct VisitOwnerTraversalNode
{
  void operator()(OCCTBinding::OwnerTraversal& traversal, const OwnerTraversalNode& node) const
  {
    traversal.Attribute(node.attribute, [](const auto& value) { return OCCTBinding::OcafOwnerPolicy::Acquire(value); });
    traversal.Visit(node.next, *this);
  }
};

void RecursiveOwnerTraversalVisitsCyclesOnce()
{
  occ::handle<TDF_Data> data = new TDF_Data;
  occ::handle<OwnerTraversalNode> first = new OwnerTraversalNode;
  occ::handle<OwnerTraversalNode> second = new OwnerTraversalNode;
  first->next = second; second->next = first;
  first->attribute = TDataStd_Integer::Set(data->Root().FindChild(86), 37);
  second->attribute = first->attribute;
  {
    OCCTBinding::OwnerTraversal traversal;
    traversal.Visit(first, VisitOwnerTraversalNode{});
    Require(traversal.VisitedCount() == 3, "recursive collector revisited native graph or shared attribute");
    const auto snapshot = std::move(traversal).Finish();
    Require(snapshot.authoritative && snapshot.owners.size() == 1, "recursive collector duplicated a shared attribute pin");
    Require(data->GetRefCount() == 2, "recursive collector did not retain its document");
    const auto proxies = OCCTBinding::GetRegistryStatistics().proxies;
    OCCTBinding::OwnerTraversal refresh(snapshot.owners);
    refresh.Visit(first, VisitOwnerTraversalNode{});
    const auto refreshed = std::move(refresh).Finish();
    Require(refreshed.owners.size() == 1 && refreshed.owners[0] == snapshot.owners[0], "owner refresh did not reuse its hidden proxy");
    Require(OCCTBinding::GetRegistryStatistics().proxies == proxies, "owner refresh duplicated hidden registry proxies");
  }
  Require(data->GetRefCount() == 1, "recursive collector leaked a hidden document owner");
  // Preserve OCCT semantics: the binding traversal never edits native cycles.
  first->next.Nullify(); second->next.Nullify();
}

void RequireRegistryEmpty()
{
  const auto counts = OCCTBinding::GetRegistryStatistics();
  Require(counts.proxies == 0, "released proxies remain registered");
  Require(counts.identities == 0, "released native identities remain registered");
  Require(counts.ownerReferences == 0, "released proxies retain native Data owners");
}
}

int main()
{
  try
  {
    RequireRegistryEmpty();
    const auto start = std::chrono::steady_clock::now();
    constexpr int iterations = 10000;
    for (int iteration = 0; iteration < iterations; ++iteration)
    {
      AttributeUpcastKeepsData();
      NestedArrayKeepsDataAndReleasesIt();
      OutputHandleRefreshAndNullify();
      ExceptionalMutationRefreshesOwners();
      DestructorDoesNotRefreshFreedStorage();
      HandleContainerOwnerSurvivesUpcastAndMutation();
      MapRetainsBothKeysAndValues();
      ThrowingDestructorReleasesOwners();
      NestedCallsRefreshTheirOwnFrames();
      FailedLabelRefreshRejectsDanglingStorage();
      FailedRefreshInvalidatesSharedAliases();
      HiddenDependencyFollowsAttributeReassociation();
      HiddenDependencyPropagatesInvalidation();
      HiddenSubjectsRejectSelfAndCrossPinCycles();
      RecursiveOwnerTraversalVisitsCyclesOnce();
      RequireRegistryEmpty();
    }
    Require(!refreshFailed, "refresh reported a pending native error");
    const auto elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    std::cout << "native-owner-registry: passed; scenarios=15; iterations=" << iterations
              << "; proxies=0; identities=0; ownerReferences=0; seconds=" << elapsed << '\n';
    return 0;
  }
  catch (const std::exception& error)
  {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
