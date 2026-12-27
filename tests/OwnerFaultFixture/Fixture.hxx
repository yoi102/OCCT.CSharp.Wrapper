#pragma once
#include "BindingOwners.hxx"
#include "FixtureAllocator.hxx"
#include <Standard_OutOfRange.hxx>
#include <Standard_OutOfMemory.hxx>
#include <new>
#include <stdexcept>
#include <type_traits>

class RetainedFixtureOwner : public Standard_Transient
{
public:
  RetainedFixtureOwner() { ++LiveCount; }
  ~RetainedFixtureOwner() override { --LiveCount; }
  inline static int LiveCount = 0;
};

class TrackedFault
{
public:
  explicit TrackedFault(int value) : myValue(value), myOwner(new RetainedFixtureOwner) { ++LiveCount; }
  TrackedFault(const TrackedFault& other) : myValue(other.myValue), myOwner(other.myOwner) { CopyTick(); ++LiveCount; }
  TrackedFault& operator=(const TrackedFault& other) { CopyTick(); myValue = other.myValue; myOwner = other.myOwner; return *this; }
  ~TrackedFault() noexcept { --LiveCount; }
  int Number() const { ++NativeCalls; return myValue; }
  TrackedFault Snapshot() const { ++NativeCalls; return *this; }
  int MaybeFail(bool fail) const
  {
    ++NativeCalls;
    if (fail) throw std::runtime_error("controlled-action-failure");
    return myValue;
  }
  static TrackedFault Make(int number) { return TrackedFault(number); }
  static int Consume(TrackedFault value) { return value.myValue; }
  const occ::handle<Standard_Transient>& RetainedOwner() const { return myOwner; }
  inline static int LiveCount = 0;
  inline static int Copies = 0;
  inline static int CopyFaultAt = 0;
  inline static bool OwnerFault = false;
  inline static int FailureKind = 0;
  inline static int NativeCalls = 0;
  inline static const TrackedFault* RefreshFaultTarget = nullptr;
  inline static int RefreshSkips = 0;
  static void ThrowFault()
  {
    if (FailureKind == 1) throw Standard_OutOfRange("controlled-owner-range");
    if (FailureKind == 2) throw std::runtime_error("controlled-owner-runtime");
    if (FailureKind == 3) throw Standard_OutOfMemory("controlled-owner-memory");
    throw std::bad_alloc();
  }
private:
  static void CopyTick() { ++NativeCalls; if (++Copies == CopyFaultAt) ThrowFault(); }
  int myValue;
  occ::handle<Standard_Transient> myOwner;
};
static_assert(std::is_copy_constructible_v<TrackedFault> && std::is_copy_assignable_v<TrackedFault>
              && std::is_nothrow_destructible_v<TrackedFault>);

// A real policy-acquisition failure exercises the production ownership typemap.
// No fault hooks or alternative registry implementation enter product sources.
struct FixtureOwnerPolicy : OCCTBinding::DefaultOwnerPolicy
{
  static OCCTBinding::OwnerSnapshot Acquire(const TrackedFault& value)
  {
    if (TrackedFault::RefreshFaultTarget == &value)
    {
      if (TrackedFault::RefreshSkips > 0) --TrackedFault::RefreshSkips;
      else
      {
        TrackedFault::RefreshFaultTarget = nullptr;
        TrackedFault::ThrowFault();
      }
    }
    if (TrackedFault::OwnerFault) TrackedFault::ThrowFault();
    OCCTBinding::OwnerSnapshot result{{value.RetainedOwner()}, true};
    FixtureAllocator::BeforeRegistry();
    return result;
  }
};

class OwnerFaultControl
{
public:
  static void ArmRegistryFault(int allocation) { FixtureAllocator::Arm(static_cast<std::size_t>(allocation)); }
  static int RegistryFaultCalls() { return static_cast<int>(FixtureAllocator::Calls()); }
  static void SetFailureKind(int kind) { TrackedFault::FailureKind = kind; }
  static void ArmRefreshFault(const TrackedFault& value, bool enabled)
  {
    TrackedFault::RefreshFaultTarget = enabled ? &value : nullptr;
    TrackedFault::RefreshSkips = enabled ? 1 : 0;
  }
  static int NativeCalls() { return TrackedFault::NativeCalls; }
  static void Reset(int copyFaultAt, bool ownerFault)
  {
    TrackedFault::Copies = 0;
    TrackedFault::CopyFaultAt = copyFaultAt;
    TrackedFault::OwnerFault = ownerFault;
    TrackedFault::RefreshFaultTarget = nullptr;
    TrackedFault::RefreshSkips = 0;
  }
  static int Live() { return TrackedFault::LiveCount; }
  static int NativeOwners() { return RetainedFixtureOwner::LiveCount; }
  static int Proxies() { return static_cast<int>(OCCTBinding::GetRegistryStatistics().proxies); }
  static int Identities() { return static_cast<int>(OCCTBinding::GetRegistryStatistics().identities); }
  static int Owners() { return static_cast<int>(OCCTBinding::GetRegistryStatistics().ownerReferences); }
private:
  OwnerFaultControl() = delete;
};
