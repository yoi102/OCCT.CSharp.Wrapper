#pragma once
// Native validation for source-reviewed inputs (generator/occtwrap/reviewed_inputs.py).
// No <windows.h> here: bridge translation units include OCCT first, and
// Standard_Macro.hxx defines NOUSER, so user32 declarations are unavailable.
// The window check lives in BindingWin32Window.cxx, linked only into the
// bridge that owns a reviewed window-handle input.
#include <Standard_DomainError.hxx>
#include <bitset>
#include <cstddef>
#include <cstring>

namespace OCCTBinding
{
// W1: an existing window adopted by OCCT as a foreign window. Only the OS
// window identity is checked; the wrapper never dereferences the value.
bool IsExistingWin32Window(void* const theHandle) noexcept;

inline void* RequireWin32Window(void* const theHandle)
{
  if (!IsExistingWin32Window(theHandle))
  {
    throw Standard_DomainError("Window handle does not identify an existing window");
  }
  return theHandle;
}

// W5: bit i of the managed mask selects enumerator value i of the reviewed
// operation enum; bits outside the native bitset width are rejected.
template <class Bitset> Bitset BitsetFromMask(const unsigned long long theMask)
{
  constexpr std::size_t aWidth = Bitset().size();
  static_assert(aWidth > 0 && aWidth <= 64, "Operation mask must fit 64 bits");
  if constexpr (aWidth < 64)
  {
    if ((theMask >> aWidth) != 0)
    {
      throw Standard_DomainError("Operation mask has bits outside the native operation set");
    }
  }
  return Bitset(theMask);
}

// D183: an end pointer into theText, given as the text that follows that position.
inline const char* TextSuffix(const char* const theText, const char* const theRest)
{
  if (theText == nullptr || theRest == nullptr)
  {
    throw Standard_DomainError("A text and its rest must not be null");
  }
  const std::size_t aLength = std::strlen(theText);
  const std::size_t aRest   = std::strlen(theRest);
  if (aRest > aLength || std::memcmp(theText + (aLength - aRest), theRest, aRest) != 0)
  {
    throw Standard_DomainError("The end text is not the rest of the start text");
  }
  return theText + (aLength - aRest);
}
} // namespace OCCTBinding
