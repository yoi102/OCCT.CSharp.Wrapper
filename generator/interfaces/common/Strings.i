#ifndef OCCT_STRING_ADAPTERS_I
#define OCCT_STRING_ADAPTERS_I
%{
#include <TCollection_ExtendedString.hxx>
#include <TCollection_AsciiString.hxx>
#include <vector>
%}

// Encoding adapters only. The remaining members come from the AST/SWIG pipeline.
#if !defined(OCCT_WRAPPER_EXPLICIT_STRING_TYPES) || defined(OCCT_WRAPPER_HAS_EXTENDED_STRING)
%extend TCollection_ExtendedString {
  static TCollection_ExtendedString FromUtf8(std::string text) {
    if (text.find('\0') != std::string::npos) throw std::invalid_argument("ExtendedString UTF-8 construction uses a C string and cannot contain embedded NUL");
    return TCollection_ExtendedString(text.c_str(), true);
  }
  std::string ToUtf8() const {
    std::vector<char> bytes(static_cast<size_t>($self->LengthOfCString()) + 1);
    char* output = bytes.data();
    const int count = $self->ToUTF8CString(output);
    return std::string(bytes.data(), static_cast<size_t>(count));
  }
}
#endif
#if !defined(OCCT_WRAPPER_EXPLICIT_STRING_TYPES) || defined(OCCT_WRAPPER_HAS_ASCII_STRING)
%extend TCollection_AsciiString {
  static TCollection_AsciiString FromAscii(std::string text) {
    if (text.find('\0') != std::string::npos) throw std::invalid_argument("AsciiString construction uses a C string and cannot contain embedded NUL");
    for (const unsigned char character : text)
      if (character > 127) throw std::invalid_argument("Use ExtendedString for Unicode text");
    return TCollection_AsciiString(text.c_str());
  }
  std::string ToAscii() const {
    const std::string text($self->ToCString());
    for (const unsigned char character : text)
      if (character > 127) throw std::invalid_argument("AsciiString contains non-ASCII bytes");
    return text;
  }
}
#endif
#endif
