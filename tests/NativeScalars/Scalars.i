%module ScalarFixture
%include "common/Scalars.i"
%{
#include <stdexcept>
%}
%exception {
  try { $action }
  catch (const std::exception& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpApplicationException, error.what());
    return $null;
  }
}
%inline %{
int NativeLongBits() { return sizeof(long) * 8; }
long EchoLong(long value) { return value; }
unsigned long EchoUnsignedLong(unsigned long value) { return value; }
long ReadLong(const long& value) { return value; }
void ChangeLong(long& value) { value = -17; }
void ChangeUnsignedLong(unsigned long& value) { value = 19; }
void ChangeThenThrow(long& value) { value = -23; throw std::runtime_error("scalar mutation"); }
%}
