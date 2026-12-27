%module InteropProbe
%import "Foundation.i"
%include "common/Safety.i"
%{
#include <gp_Pnt.hxx>
#include <gp_Vec.hxx>
#include "InteropProbe.hxx"
%}
%include "InteropProbe.hxx"
