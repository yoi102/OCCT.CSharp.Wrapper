#include "InteropProbe.hxx"
#include <gp_Pnt.hxx>
#include <gp_Vec.hxx>

gp_Pnt ProbeTranslated(const gp_Pnt& point, const gp_Vec& vector)
{
  return point.Translated(vector);
}

double ProbeDistance(const gp_Pnt& from, const gp_Pnt& to)
{
  return from.Distance(to);
}
