// W1 window identity check, compiled apart from every OCCT header.
// Standard_Macro.hxx defines NOUSER before <windows.h>, which removes the
// user32 API (IsWindow) from bridge translation units; this file includes
// <windows.h> first and alone, so the declaration comes from the Windows SDK.
#if defined(_WIN32)
# ifndef NOMINMAX
#  define NOMINMAX
# endif
# ifndef WIN32_LEAN_AND_MEAN
#  define WIN32_LEAN_AND_MEAN
# endif
# include <windows.h>
#endif

namespace OCCTBinding
{
bool IsExistingWin32Window(void* const theHandle) noexcept
{
#if defined(_WIN32)
  return theHandle != nullptr && ::IsWindow(static_cast<HWND>(theHandle)) != FALSE;
#else
  (void)theHandle;
  return false;
#endif
}
} // namespace OCCTBinding
