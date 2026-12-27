#ifndef OCCT_MUTABLE_UTF8_STRING_PROXY_I
#define OCCT_MUTABLE_UTF8_STRING_PROXY_I
// Included once by Foundation; other modules receive only its %import.
%{
#include "MutableUtf8String.hxx"
%}
%exception OCCTBinding::Utf8String::Utf8String { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::Utf8String::~Utf8String() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%typemap(cscode) OCCTBinding::Utf8String %{
  public string Value { get => Get(); set => Set(value); }
%}
namespace OCCTBinding {
class Utf8String {
public:
  Utf8String();
  explicit Utf8String(std::string value);
  Utf8String(const Utf8String& other);
  ~Utf8String();
  std::string Get() const;
  void Set(std::string value);
};
}
#endif
