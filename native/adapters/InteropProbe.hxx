#pragma once
class gp_Pnt;
class gp_Vec;
gp_Pnt ProbeTranslated(const gp_Pnt& point, const gp_Vec& vector);
double ProbeDistance(const gp_Pnt& from, const gp_Pnt& to);
