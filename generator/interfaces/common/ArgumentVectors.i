#ifndef OCCT_ARGUMENT_VECTORS_I
#define OCCT_ARGUMENT_VECTORS_I
%exception OCCTBinding::Utf8Arguments::Utf8Arguments { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::Utf8Arguments::~Utf8Arguments() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%typemap(cscode) OCCTBinding::Utf8Arguments %{
  public static Utf8Arguments From(params string[] values) {
    if (values is null) throw new global::System.ArgumentNullException(nameof(values));
    var result = new Utf8Arguments();
    try {
      foreach (var value in values) result.Add(value);
      return result;
    } catch {
      result.Dispose();
      throw;
    }
  }
%}
namespace OCCTBinding {
class Utf8Arguments {
public:
  Utf8Arguments();
  Utf8Arguments(const Utf8Arguments& other);
  ~Utf8Arguments();
  void Add(std::string value);
  void Clear();
  unsigned long long Count() const;
  std::string At(unsigned long long index) const;
};
}
#endif
