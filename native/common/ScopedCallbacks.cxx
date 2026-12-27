#include "ScopedCallbacks.hxx"
#include <limits>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <unordered_map>

namespace
{
using namespace OCCTBinding;
struct Registry
{
  std::mutex mutex;
  ScopedCallbackId next = 1;
  std::unordered_map<ScopedCallbackId, std::weak_ptr<ScopedCallbackControl>> controls;
};
std::atomic<ScopedCallbackDispatch> router{nullptr};
Registry& State() { static auto* state = new Registry; return *state; }
ScopedCallbackId Next()
{
  auto& state = State();
  std::lock_guard<std::mutex> guard(state.mutex);
  if (state.next == (std::numeric_limits<ScopedCallbackId>::max)())
    throw std::overflow_error("Scoped callback identity space exhausted");
  return state.next++;
}
std::shared_ptr<ScopedCallbackControl> Find(ScopedCallbackId id)
{
  auto& state = State();
  std::lock_guard<std::mutex> guard(state.mutex);
  const auto item = state.controls.find(id);
  return item == state.controls.end() ? nullptr : item->second.lock();
}
struct Invocation
{
  ScopedCallbackId id = 0;
  std::thread::id thread = std::this_thread::get_id();
  std::unordered_map<ScopedCallbackId, std::shared_ptr<ScopedCallbackControl>> controls;
  ScopedCallbackFrame* frame = nullptr;
};
thread_local std::unique_ptr<Invocation> invocation;
Invocation& RequireInvocation(ScopedCallbackId id)
{
  if (!invocation || invocation->id != id || invocation->thread != std::this_thread::get_id())
    throw ScopedCallbackInvalidState();
  return *invocation;
}
}

OCCTBinding::ScopedCallbackControl::ScopedCallbackControl(ScopedCallbackId identity, unsigned int category) noexcept
  : id(identity), kind(category) {}
OCCTBinding::ScopedCallbackControl::~ScopedCallbackControl()
{
  auto& state = State();
  std::lock_guard<std::mutex> guard(state.mutex);
  state.controls.erase(id);
}
std::shared_ptr<OCCTBinding::ScopedCallbackControl> OCCTBinding::CreateScopedCallbackControl(unsigned int kind)
{
  if (kind == 0) throw std::invalid_argument("Callback kind must be nonzero");
  auto control = std::make_shared<ScopedCallbackControl>(Next(), kind);
  {
    auto& state = State();
    std::lock_guard<std::mutex> guard(state.mutex);
    state.controls.emplace(control->id, control);
  }
  return control;
}
OCCTBinding::ScopedCallbackId OCCTBinding::BeginScopedCallbacks()
{
  if (invocation) throw ScopedCallbackInvalidState();
  auto value = std::make_unique<Invocation>();
  value->id = Next();
  const auto id = value->id;
  invocation = std::move(value);
  return id;
}
void OCCTBinding::AddScopedCallback(ScopedCallbackId scope, ScopedCallbackId registration)
{
  auto& current = RequireInvocation(scope);
  if (current.frame) throw ScopedCallbackInvalidState();
  auto control = Find(registration);
  if (!control || !control->enabled.load()) throw ScopedCallbackInvalidState();
  if (!current.controls.emplace(registration, std::move(control)).second)
    throw std::invalid_argument("Callback registration repeated in one invocation");
}
void OCCTBinding::EndScopedCallbacks(ScopedCallbackId scope)
{
  auto& current = RequireInvocation(scope);
  if (current.frame) throw ScopedCallbackInvalidState();
  invocation.reset();
}
void OCCTBinding::DisableScopedCallback(ScopedCallbackId registration)
{
  if (auto control = Find(registration)) control->enabled.store(false);
}
OCCTBinding::ScopedCallbackFrame::ScopedCallbackFrame(std::shared_ptr<ScopedCallbackControl> value, Standard_Transient& object, unsigned int action)
  : control(std::move(value)), subject(object), context(Next()), operation(action),
    previous(invocation ? invocation->frame : nullptr)
{
  if (!invocation || invocation->thread != std::this_thread::get_id()
      || !control || !control->enabled.load() || !invocation->controls.count(control->id))
    throw ScopedCallbackInvalidState();
  if (previous && (!IsPersistenceCallbackKind(control->kind)
                   || !IsPersistenceCallbackKind(previous->control->kind)))
    throw ScopedCallbackInvalidState();
  for (auto* active = previous; active; active = active->previous)
    if (&active->subject == &subject && active->operation == operation)
      throw ScopedCallbackInvalidState();
  // The scope pins an independent native Handle, not just the same C# proxy.
  RequireValidIdentity(static_cast<const Standard_Transient*>(&subject));
  invocation->frame = this;
}
OCCTBinding::ScopedCallbackFrame::~ScopedCallbackFrame()
{
  if (invocation && invocation->frame == this) invocation->frame = previous;
}
void OCCTBinding::ScopedCallbackFrame::Dispatch(bool segment)
{
  const auto dispatch = router.load();
  if (!dispatch) throw ScopedCallbackInvalidState();
  if (dispatch(control->id, context, control->kind, segment ? 1 : 0) != 0)
    throw std::runtime_error("Managed scoped callback failed; the invocation scope retains its original exception");
}
Standard_Transient& OCCTBinding::RequireScopedCallbackState(ScopedCallbackId registration, ScopedCallbackId context, unsigned int kind)
{
  if (!invocation || !invocation->frame || invocation->thread != std::this_thread::get_id())
    throw ScopedCallbackInvalidState();
  auto& frame = *invocation->frame;
  if (frame.context != context || frame.control->id != registration || frame.control->kind != kind || !frame.control->enabled.load())
    throw ScopedCallbackInvalidState();
  RequireValidIdentity(static_cast<const Standard_Transient*>(&frame.subject));
  return frame.subject;
}
extern "C" void OCCTBinding_SetScopedCallbackDispatch(OCCTBinding::ScopedCallbackDispatch dispatch) noexcept
{
  // One rooted process-lifetime managed router. Individual delegates are never
  // stored as raw function pointers in retained OCCT objects.
  router.store(dispatch);
}
