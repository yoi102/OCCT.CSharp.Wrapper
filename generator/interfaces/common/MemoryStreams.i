#ifndef OCCT_NATIVE_MEMORY_STREAM_I
#define OCCT_NATIVE_MEMORY_STREAM_I
%{
#include "MemoryStreams.hxx"
static_assert(std::is_nothrow_default_constructible_v<OCCTBinding::StreamInputBytes>
              && std::is_nothrow_destructible_v<OCCTBinding::StreamInputBytes>);
static_assert(std::is_nothrow_copy_constructible_v<OCCTBinding::NativeMemoryStream>
              && std::is_nothrow_destructible_v<OCCTBinding::NativeMemoryStream>);
%}
%feature("valuewrapper") OCCTBinding::NativeMemoryStream;
%feature("valuewrapper") OCCTBinding::NativeObject;
%exception OCCTBinding::NativeObject::NativeObject { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::NativeObject::~NativeObject() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%rename(ReadNative) OCCTBinding::NativeObject::Read;
%csmethodmodifiers OCCTBinding::NativeObject::Read "private";
%typemap(cscode) OCCTBinding::NativeObject %{
  public byte[] Read(long count) {
    _ = swigCPtr;
    if (count < 0 || count > global::OCCT.Utf8Interop.MaxArrayLength)
      throw new global::System.ArgumentOutOfRangeException(nameof(count));
    return ReadNative(count);
  }
%}
%typemap(ctype) OCCTBinding::MemoryStreamOrigin "int"
%typemap(imtype) OCCTBinding::MemoryStreamOrigin "int"
%typemap(cstype) OCCTBinding::MemoryStreamOrigin "global::System.IO.SeekOrigin"
%typemap(csin) OCCTBinding::MemoryStreamOrigin "(int)$csinput"
%typemap(in) OCCTBinding::MemoryStreamOrigin { $1 = static_cast<OCCTBinding::MemoryStreamOrigin>($input); }
%typecheck(SWIG_TYPECHECK_INT32) OCCTBinding::MemoryStreamOrigin ""
%typemap(ctype) const OCCTBinding::StreamInputBytes & "void *"
%typemap(imtype, inattributes="[global::System.Runtime.InteropServices.In, global::System.Runtime.InteropServices.MarshalAs(global::System.Runtime.InteropServices.UnmanagedType.LPArray, ArraySubType=global::System.Runtime.InteropServices.UnmanagedType.U1)]") const OCCTBinding::StreamInputBytes & "byte[]"
%typemap(cstype) const OCCTBinding::StreamInputBytes & "byte[]"
%typemap(csin) const OCCTBinding::StreamInputBytes & "global::OCCT.Utf8Interop.EncodeBytes($csinput)"
%typemap(in, canthrow=1) const OCCTBinding::StreamInputBytes & (OCCTBinding::StreamInputBytes temporary) {
  if (!$input) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentNullException, "null stream bytes", 0);
    return $null;
  }
  try {
    temporary.bytes.assign(OCCTBinding::Utf8PacketData($input), OCCTBinding::Utf8PacketLength($input));
    $1 = &temporary;
  }
  OCCT_AUTO_CATCH
}
%typecheck(SWIG_TYPECHECK_STRING) const OCCTBinding::StreamInputBytes & ""
%exception OCCTBinding::NativeMemoryStream::NativeMemoryStream { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::NativeMemoryStream::~NativeMemoryStream() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%rename(ReadNative) OCCTBinding::NativeMemoryStream::Read;
%csmethodmodifiers OCCTBinding::NativeMemoryStream::Read "private";
%typemap(cscode) OCCTBinding::NativeMemoryStream %{
  public byte[] Read(long count) {
    _ = swigCPtr;
    if (count < 0 || count > global::OCCT.Utf8Interop.MaxArrayLength)
      throw new global::System.ArgumentOutOfRangeException(nameof(count));
    return ReadNative(count);
  }
%}
namespace OCCTBinding {
class NativeMemoryStream {
public:
  NativeMemoryStream();
  NativeMemoryStream(const NativeMemoryStream& other);
  ~NativeMemoryStream();
  NativeMemoryStream Share() const;
  void Reset(const OCCTBinding::StreamInputBytes& value);
  OCCTBinding::CapturedStreamBytes GetBytes() const;
  unsigned long long Length() const;
  long long TellRead() const;
  long long TellWrite() const;
  void SeekRead(long long offset, OCCTBinding::MemoryStreamOrigin origin);
  void SeekWrite(long long offset, OCCTBinding::MemoryStreamOrigin origin);
  int StateBits() const;
  void ClearState();
  void Write(const OCCTBinding::StreamInputBytes& value);
  OCCTBinding::CapturedStreamBytes Read(long long count);
};
class NativeObject {
public:
  NativeObject();
  NativeObject(const NativeObject& other);
  ~NativeObject();
  bool IsNull() const;
  OCCTBinding::NativeAddress Address() const;
  OCCTBinding::NativeAddress Target() const;
  long long Number() const;
  OCCTBinding::CapturedStreamBytes Read(long long count);
  void Write(const OCCTBinding::StreamInputBytes& value);
};
}
#endif
