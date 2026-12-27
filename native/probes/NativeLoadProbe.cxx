#include <gp_Pnt.hxx>
#include <gp.hxx>
#include <Standard_Version.hxx>

extern "C" __declspec(dllexport) double OcctProbeDistance()
{
  return gp::Origin().Distance(gp_Pnt(3, 4, 0));
}
extern "C" __declspec(dllexport) int OcctProbeVersion() { return OCC_VERSION_HEX; }
