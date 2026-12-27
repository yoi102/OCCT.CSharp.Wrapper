#include "FoundationDiagnostics.hxx"
#include <Standard_Version.hxx>
#include <Standard_Failure.hxx>
#include <stdexcept>

int OcctVersionHex() { return OCC_VERSION_HEX; }

void ThrowNativeFailure(int kind)
{
  if (kind == 0) throw Standard_Failure("OCCT diagnostic failure");
  if (kind == 1) throw std::runtime_error("C++ diagnostic failure");
  if (kind == 2) throw 42;
}
