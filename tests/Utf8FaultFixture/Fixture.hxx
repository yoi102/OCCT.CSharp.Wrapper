#pragma once
#include <string>
#include <atomic>
#include <stdexcept>
#include <TCollection_ExtendedString.hxx>
#include <TCollection_AsciiString.hxx>

namespace Utf8Fixture
{
inline std::atomic<int> calls{0};
inline std::atomic<int> owners{0};
inline std::string EchoValue(std::string text) { ++calls; return std::string(text); }
inline std::string EchoReference(const std::string& text) { ++calls; return std::string(text); }
inline const std::string& BorrowReference(const std::string& text) { ++calls; return text; }
inline std::string Embedded() { ++calls; return std::string("a\0b", 3) + u8" \u6C49\u5B57 \U0001F680"; }
inline std::string Malformed() { ++calls; return std::string("\xF0\x80\x80\x80", 4); }
inline std::string MalformedVariant(int index)
{
  ++calls;
  const std::string values[] = {"\x80", "\xC0\xAF", "\xE2\x82", "\xED\xA0\x80", "\xF4\x90\x80\x80", "\xF5\x80\x80\x80"};
  if (index < 0 || index >= 6) throw std::invalid_argument("invalid malformed UTF-8 fixture index");
  return values[index];
}
inline std::string CString(const char* text) { ++calls; return std::string(text); }
inline std::string Fail(bool fail) { ++calls; if (fail) throw std::runtime_error(u8"controlled-UTF8-action \u6C49\u5B57 \U0001F680"); return "ok"; }
inline const char* ArgumentMessage() { return u8"\u53C2\u6570 \u6C49\u5B57 \U0001F680"; }
inline const char* ArgumentName() { return u8"\u540D\u79F0"; }
}

class Utf8Owner
{
public:
  explicit Utf8Owner(std::string text) : myText(std::move(text)) { ++Utf8Fixture::owners; }
  Utf8Owner(const Utf8Owner& other) : myText(other.myText) { ++Utf8Fixture::owners; }
  ~Utf8Owner() noexcept { --Utf8Fixture::owners; }
  std::string Value() const { ++Utf8Fixture::calls; return myText; }
  const std::string& Text() const { ++Utf8Fixture::calls; return myText; }
private:
  std::string myText;
};
