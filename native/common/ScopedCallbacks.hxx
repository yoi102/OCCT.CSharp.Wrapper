#pragma once
#include "BindingOwners.hxx"
#include <atomic>
#include <cstdint>
#include <memory>

namespace OCCTBinding
{
// These IDs are private transport values, never native addresses. C# callback
// targets are strongly pinned by the managed synchronous invocation scope.
using ScopedCallbackId = unsigned long long;
using ScopedCallbackDispatch = int (*)(ScopedCallbackId, ScopedCallbackId, unsigned int, int);

class ScopedCallbackInvalidState final : public InvalidatedProxy
{
public:
  const char* what() const noexcept override { return "Native callback state is inactive, expired, reentrant or belongs to another thread"; }
};

class ScopedCallbackControl final
{
public:
  OCCT_BINDING_API ScopedCallbackControl(ScopedCallbackId id, unsigned int kind) noexcept;
  OCCT_BINDING_API ~ScopedCallbackControl();
  const ScopedCallbackId id;
  const unsigned int kind;
  std::atomic<bool> enabled{true};
};

OCCT_BINDING_API std::shared_ptr<ScopedCallbackControl> CreateScopedCallbackControl(unsigned int kind);
OCCT_BINDING_API ScopedCallbackId BeginScopedCallbacks();
OCCT_BINDING_API void AddScopedCallback(ScopedCallbackId scope, ScopedCallbackId registration);
OCCT_BINDING_API void EndScopedCallbacks(ScopedCallbackId scope);
OCCT_BINDING_API void DisableScopedCallback(ScopedCallbackId registration);
OCCT_BINDING_API Standard_Transient& RequireScopedCallbackState(ScopedCallbackId registration, ScopedCallbackId context, unsigned int kind);

inline bool IsPersistenceCallbackKind(unsigned int kind) noexcept
{
  return kind >= 1000 && kind <= 1024;
}

class ScopedCallbackFrame final
{
public:
  OCCT_BINDING_API ScopedCallbackFrame(std::shared_ptr<ScopedCallbackControl> control, Standard_Transient& subject, unsigned int operation = 0);
  OCCT_BINDING_API ~ScopedCallbackFrame();
  ScopedCallbackFrame(const ScopedCallbackFrame&) = delete;
  ScopedCallbackFrame& operator=(const ScopedCallbackFrame&) = delete;
  OCCT_BINDING_API void Dispatch(bool segment);
  const std::shared_ptr<ScopedCallbackControl> control;
  Standard_Transient& subject;
  const ScopedCallbackId context;
  const unsigned int operation;
  ScopedCallbackFrame* const previous;
};
}

extern "C" OCCT_BINDING_API void OCCTBinding_SetScopedCallbackDispatch(OCCTBinding::ScopedCallbackDispatch dispatch) noexcept;
