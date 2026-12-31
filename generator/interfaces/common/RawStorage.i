#ifndef OCCT_RAW_STORAGE_I
#define OCCT_RAW_STORAGE_I
%{
#include "BindingRawStorage.hxx"
#include "BindingViews.hxx"
%}
%rename(NativeStorage) OCCTBinding::RawStorage;
%rename(NativeStorageKind) OCCTBinding::RawStorageKind;
%feature("valuewrapper") OCCTBinding::RawStorage;
%pragma(csharp) imclasscode=%{
  internal interface IRawStorageOwner { object RootOwner { get; } }
%}
%typemap(csinterfaces) OCCTBinding::RawStorage "global::System.IDisposable, $imclassname.IRawStorageOwner"
%typemap(cscode) OCCTBinding::RawStorage %{
  private object retainedOwner;
  object $imclassname.IRawStorageOwner.RootOwner {
    get {
      if (nativeHandle.Handle == global::System.IntPtr.Zero)
        throw new global::System.ObjectDisposedException(nameof($csclassname));
      return retainedOwner ?? this;
    }
  }
  internal void RetainOwner(object owner) {
    if (owner is null) throw new global::System.ArgumentNullException(nameof(owner));
    retainedOwner = owner is $imclassname.IRawStorageOwner storage ? storage.RootOwner : owner;
  }
%}
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::RawStorage {
    $csclassname ret = new $csclassname($imcall, true);
    $excode
    return ret;
  }
%define OCCT_RAW_STORAGE_ALIAS_RESULT(METHOD, OWNER)
%typemap(csout, excode=SWIGEXCODE) OCCTBinding::RawStorage METHOD {
    $csclassname ret = new $csclassname($imcall, true);
    $excode
    try { ret.RetainOwner(OWNER); return ret; }
    catch { ret.Dispose(); throw; }
  }
%enddef
OCCT_RAW_STORAGE_ALIAS_RESULT(OCCTBinding::RawStorage::Share, this)
OCCT_RAW_STORAGE_ALIAS_RESULT(OCCTBinding::RawStorage::Slice, this)
%typemap(csdisposing, methodname="Dispose", methodmodifiers="protected", parameters="bool disposing") OCCTBinding::RawStorage {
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
%exception OCCTBinding::RawStorage::~RawStorage() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
namespace OCCTBinding {
enum class RawStorageKind { Single = 0, Array = 1, Placement = 2, Allocator = 3 };
class RawStorage {
public:
  ~RawStorage();
  unsigned long long Length() const;
  RawStorageKind Kind() const;
  unsigned char Value(unsigned long long index) const;
  void SetValue(unsigned long long index, unsigned char value);
  RawStorage Share() const;
  RawStorage Slice(unsigned long long offset, unsigned long long length) const;
};
}
#endif
