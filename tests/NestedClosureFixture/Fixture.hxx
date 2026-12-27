#pragma once
#include <OpenGl_GraduatedTrihedron.hxx>
#include <sstream>
#include <string>

class TrihedronFixture
{
public:
  static OpenGl_GraduatedTrihedron Make() { return OpenGl_GraduatedTrihedron(); }
  static OpenGl_GraduatedTrihedron Copy(const OpenGl_GraduatedTrihedron& value) { return value; }
  static bool Distinct(const OpenGl_GraduatedTrihedron& first,const OpenGl_GraduatedTrihedron& second)
  { return &first != &second; }
  static std::string Dump(const OpenGl_GraduatedTrihedron& value)
  { std::ostringstream stream;value.DumpJson(stream,0);return stream.str(); }
private:
  TrihedronFixture() = delete;
};
