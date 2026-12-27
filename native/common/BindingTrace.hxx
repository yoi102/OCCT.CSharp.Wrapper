#pragma once
#include <string>

#if defined(_WIN32)
#  if defined(OCCT_WRAPPER_FOUNDATION_EXPORTS)
#    define OCCT_TRACE_API __declspec(dllexport)
#  else
#    define OCCT_TRACE_API __declspec(dllimport)
#  endif
#else
#  define OCCT_TRACE_API __attribute__((visibility("default")))
#endif

namespace OCCTBinding
{
// Explicit, per-thread diagnostic scopes. Disabled during ordinary application
// calls; no callback crosses the native boundary. Worker threads are not implied.
OCCT_TRACE_API void BeginMemberTrace();
OCCT_TRACE_API void RecordMemberCall(const char* bindingId) noexcept;
OCCT_TRACE_API std::string EndMemberTrace();
}
