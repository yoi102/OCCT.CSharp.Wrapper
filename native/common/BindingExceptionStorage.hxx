#pragma once
#include "BindingOwners.hxx"
#include <memory>
#include <utility>
#include <string>
#include <stdexcept>

namespace OCCTBinding
{
// OCCT exception copies share StringRef counters that are not atomic. A single
// Foundation-owned recursive guard also covers CLR finalizer entry points.
// Its constructor cannot throw before SWIG argument-conversion catch blocks.
class ExceptionStorageGuard
{
public:
  OCCT_BINDING_API ExceptionStorageGuard() noexcept;
  OCCT_BINDING_API ~ExceptionStorageGuard() noexcept;
  ExceptionStorageGuard(const ExceptionStorageGuard&) = delete;
  ExceptionStorageGuard& operator=(const ExceptionStorageGuard&) = delete;
};

// The original call is evaluated under the wrapper's action guard. Keep the
// same guard throughout the independent byte copy, including allocation failure.
inline std::string CopyExceptionCString(const char* value)
{
  ExceptionStorageGuard guard;
  if (!value) throw std::runtime_error("OCCT exception string returned null");
  return std::string(value);
}

// Mirrors the frozen SwigValueWrapper conversion/reset contract. The guard is
// the first member, so native temporaries are destroyed before its last unlock,
// including conversions and unwinding outside %exception's action block.
template<class T> class LockedExceptionValue
{
public:
  LockedExceptionValue() noexcept = default;
  LockedExceptionValue(const LockedExceptionValue&) = delete;
  LockedExceptionValue& operator=(const LockedExceptionValue&) = delete;
  LockedExceptionValue& operator=(const T& value)
  { auto next = std::make_unique<T>(value); myValue = std::move(next); return *this; }
  LockedExceptionValue& operator=(T&& value)
  { auto next = std::make_unique<T>(std::move(value)); myValue = std::move(next); return *this; }
  operator T&&() const { return std::move(*myValue); }
  T* operator&() const noexcept { return myValue.get(); }
  static void reset(LockedExceptionValue& target, T* value) { target.myValue.reset(value); }
private:
  ExceptionStorageGuard myGuard;
  std::unique_ptr<T> myValue;
};
}
