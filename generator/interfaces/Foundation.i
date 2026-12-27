%module OCCTFoundation
%include "common/Safety.i"
%{
#include <gp_Pnt.hxx>
#include <gp_Vec.hxx>
#include "FoundationDiagnostics.hxx"
%}

// Curated declarations match the frozen headers. C++ compiles the real headers.
class gp_Vec;
class gp_Pnt {
public:
  gp_Pnt();
  gp_Pnt(double x, double y, double z);
  double X() const;
  double Y() const;
  double Z() const;
  double Coord(int index) const;
  void SetCoord(int index, double value);
  double Distance(const gp_Pnt& other) const;
  void Translate(const gp_Vec& vector);
  gp_Pnt Translated(const gp_Vec& vector) const;
  gp_Pnt Mirrored(const gp_Pnt& center) const;
};
class gp_Vec {
public:
  gp_Vec();
  gp_Vec(double x, double y, double z);
  gp_Vec(const gp_Pnt& from, const gp_Pnt& to);
  double X() const;
  double Y() const;
  double Z() const;
  double Magnitude() const;
  double Dot(const gp_Vec& other) const;
  void Normalize();
};

// Diagnostic adapter functions are not counted as OCCT API coverage.
%include "FoundationDiagnostics.hxx"
