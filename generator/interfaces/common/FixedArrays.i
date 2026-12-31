#ifndef OCCT_FIXED_ARRAYS_I
#define OCCT_FIXED_ARRAYS_I
%{
#include "BindingFixedArrays.hxx"
%}
%define OCCT_FIXED_ARRAY(NAME, NATIVE, MANAGED, EXTENT)
%exception OCCTBinding::NAME::NAME { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::NAME::~NAME() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%typemap(cscode) OCCTBinding::NAME %{
  public static NAME From(params MANAGED[] values) {
    if (values is null) throw new global::System.ArgumentNullException(nameof(values));
    if (values.Length != EXTENT)
      throw new global::System.ArgumentException("Fixed array length must be " + EXTENT, nameof(values));
    var result = new NAME();
    try {
      for (int i = 0; i < EXTENT; ++i) result.SetValue(i, values[i]);
      return result;
    } catch {
      result.Dispose();
      throw;
    }
  }
  public MANAGED[] ToArray() {
    var result = new MANAGED[EXTENT];
    for (int i = 0; i < EXTENT; ++i) result[i] = GetValue(i);
    return result;
  }
%}
namespace OCCTBinding {
class NAME {
public:
  NAME();
  NAME(const NAME& other);
  ~NAME();
  unsigned long long Length() const;
  NATIVE GetValue(long long index) const;
  void SetValue(long long index, NATIVE value);
};
}
%enddef
OCCT_FIXED_ARRAY(Int32Array3, int, int, 3)
OCCT_FIXED_ARRAY(BooleanArray3, bool, bool, 3)
OCCT_FIXED_ARRAY(DoubleArray2, double, double, 2)
#endif
