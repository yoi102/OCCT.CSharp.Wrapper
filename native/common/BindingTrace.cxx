#include "BindingTrace.hxx"
#include <set>
#include <stdexcept>

namespace
{
struct TraceState
{
  bool active = false;
  bool failed = false;
  std::set<std::string> bindings;
};
thread_local TraceState trace;
}

void OCCTBinding::BeginMemberTrace()
{
  if (trace.active) throw std::logic_error("A binding member trace is already active on this thread.");
  trace.bindings.clear();
  trace.failed = false;
  trace.active = true;
}

void OCCTBinding::RecordMemberCall(const char* bindingId) noexcept
{
  if (!trace.active || trace.failed) return;
  try { trace.bindings.emplace(bindingId); }
  catch (...) { trace.failed = true; }
}

std::string OCCTBinding::EndMemberTrace()
{
  if (!trace.active) throw std::logic_error("No binding member trace is active on this thread.");
  trace.active = false;
  std::set<std::string> bindings;
  bindings.swap(trace.bindings);
  if (trace.failed) throw std::runtime_error("Binding member trace allocation failed; no coverage may be claimed.");
  std::string result;
  for (const auto& binding : bindings) { result += binding; result += '\n'; }
  return result;
}
