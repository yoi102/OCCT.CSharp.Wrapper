#ifndef OCCT_UTF8_SYMBOLS_I
#define OCCT_UTF8_SYMBOLS_I
// Foundation owns the immutable process store. Imports share the same type.
%exception OCCTBinding::Utf8Symbol::Utf8Symbol { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::Utf8Symbol::~Utf8Symbol() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%feature("valuewrapper") OCCTBinding::Utf8Symbol;
%feature("cs:attributes") OCCTBinding::Utf8Symbol::Get() const %{
[return: global::System.Diagnostics.CodeAnalysis.MaybeNull]
%}
namespace OCCTBinding {
class Utf8Symbol {
public:
  Utf8Symbol();
  Utf8Symbol(const Utf8Symbol& other);
  ~Utf8Symbol();
  static Utf8Symbol Intern(std::string value);
  static Utf8Symbol Null();
  bool IsNull() const;
  OCCTBinding::NullableUtf8 Get() const;
  static unsigned long long InternedCount();
  static unsigned long long InternedBytes();
};
}
#endif
