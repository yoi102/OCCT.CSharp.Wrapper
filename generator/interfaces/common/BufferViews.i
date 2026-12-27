#ifndef OCCT_BUFFER_VIEWS_I
#define OCCT_BUFFER_VIEWS_I
%{
#include "BindingViews.hxx"
%}
%pragma(csharp) imclasscode=%{
  internal interface IBufferViewOwner { object RootOwner { get; } }
%}
namespace OCCTBinding {
template<class T> class BufferView {
public:
  ~BufferView();
  unsigned long long Length() const;
  bool IsReadOnly() const;
  T Value(unsigned long long index) const;
  void SetValue(unsigned long long index,const T& value);
  BufferView Share() const;
};
}
%define OCCT_BUFFER_VIEW(T, NAME)
%feature("valuewrapper") OCCTBinding::BufferView<T>;
%exception OCCTBinding::BufferView<T>::~BufferView() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%typemap(csinterfaces) OCCTBinding::BufferView<T> "global::System.IDisposable, $imclassname.IBufferViewOwner"
%typemap(cscode) OCCTBinding::BufferView<T> %{
  private object retainedOwner;
  object $imclassname.IBufferViewOwner.RootOwner => retainedOwner;
  internal void RetainOwner(object owner) {
    retainedOwner = owner is $imclassname.IBufferViewOwner view ? view.RootOwner : owner;
    if (retainedOwner == null) throw new global::System.ObjectDisposedException("Buffer view owner");
  }
%}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::BufferView<T> {
    $csclassname ret = new $csclassname($imcall, true);
    $excode
    ret.RetainOwner(this);
    return ret;
  }
%typemap(csdisposing, methodname="Dispose", methodmodifiers="protected", parameters="bool disposing") OCCTBinding::BufferView<T> {
    lock (this) {
      if (nativeHandle.Handle == global::System.IntPtr.Zero) return;
      try {
        if (swigCMemOwn) {
          swigCMemOwn = false;
          $imcall;
          if ($imclassname.SWIGPendingException.Pending) {
            var error = $imclassname.SWIGPendingException.Retrieve();
            if (disposing) throw error;
          }
        }
      } finally {
        nativeHandle = new global::System.Runtime.InteropServices.HandleRef(null, global::System.IntPtr.Zero);
        retainedOwner = null;
      }
    }
  }
%template(NAME) OCCTBinding::BufferView<T>;
%enddef
OCCT_BUFFER_VIEW(double, DoubleBufferView)
OCCT_BUFFER_VIEW(unsigned long long, UInt64BufferView)
OCCT_BUFFER_VIEW(int, Int32BufferView)
OCCT_BUFFER_VIEW(float, Float32BufferView)
OCCT_BUFFER_VIEW(short, Int16BufferView)
OCCT_BUFFER_VIEW(unsigned int, UInt32BufferView)
OCCT_BUFFER_VIEW(unsigned char, UInt8BufferView)
OCCT_BUFFER_VIEW(bool, BooleanBufferView)
#endif
