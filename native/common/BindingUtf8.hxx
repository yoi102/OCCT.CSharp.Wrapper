#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>

namespace OCCTBinding
{
// One fixed little-endian uint64 length followed by exactly that many bytes.
// String callers apply UTF-8; captured stream bytes have no text interpretation.
// Input is a pinned CLR byte array; output is one native allocation.
// This layout does not depend on native pointer alignment or sizeof(long).
inline constexpr std::size_t Utf8HeaderSize = 8;
struct CapturedStreamBytes
{
  std::string bytes;
};
// Null and empty are distinct results. Source-qualified getters copy bytes
// while the original receiver and its owning fields are still alive.
struct NullableUtf8
{
  bool isNull = true;
  std::string bytes;
};
inline NullableUtf8 CopyNullableCString(const char* value)
{
  NullableUtf8 result;
  if (value)
  {
    result.bytes.assign(value);
    result.isNull = false;
  }
  return result;
}
// Copy during the original call while its receiver/arguments are alive.
// Only source-qualified C-string APIs use this, never arbitrary char buffers.
inline std::string CopyNonNullCString(const char* value)
{
  if (!value) throw std::invalid_argument("Original C-string getter returned null");
  return std::string(value);
}
// D179: OCCT UTF-16 strings (char16_t / Standard_ExtString). Inputs arrive as the
// existing UTF-8 managed string and live as a temporary for one original call;
// results are copied immediately. Malformed sequences fail instead of being replaced.
inline std::u16string Utf8ToUtf16(const std::string& value)
{
  std::u16string result;
  result.reserve(value.size());
  for (std::size_t index = 0; index < value.size();)
  {
    const unsigned char lead = static_cast<unsigned char>(value[index]);
    std::uint32_t code = 0;
    std::size_t extra = 0;
    if (lead < 0x80) { code = lead; }
    else if ((lead & 0xE0) == 0xC0) { code = lead & 0x1F; extra = 1; }
    else if ((lead & 0xF0) == 0xE0) { code = lead & 0x0F; extra = 2; }
    else if ((lead & 0xF8) == 0xF0) { code = lead & 0x07; extra = 3; }
    else throw std::invalid_argument("Invalid UTF-8 lead byte for UTF-16 argument");
    for (std::size_t offset = 1; offset <= extra; ++offset)
    {
      if (index + offset >= value.size()) throw std::invalid_argument("Truncated UTF-8 sequence for UTF-16 argument");
      const unsigned char next = static_cast<unsigned char>(value[index + offset]);
      if ((next & 0xC0) != 0x80) throw std::invalid_argument("Invalid UTF-8 continuation byte for UTF-16 argument");
      code = (code << 6) | (next & 0x3F);
    }
    static const std::uint32_t minimum[] = {0, 0x80, 0x800, 0x10000};
    if (code < minimum[extra] || code > 0x10FFFF || (code >= 0xD800 && code <= 0xDFFF))
      throw std::invalid_argument("Invalid UTF-8 code point for UTF-16 argument");
    if (code >= 0x10000)
    {
      code -= 0x10000;
      result.push_back(static_cast<char16_t>(0xD800 + (code >> 10)));
      result.push_back(static_cast<char16_t>(0xDC00 + (code & 0x3FF)));
    }
    else
    {
      result.push_back(static_cast<char16_t>(code));
    }
    index += extra + 1;
  }
  return result;
}
inline NullableUtf8 CopyNullableUtf16(const char16_t* value)
{
  NullableUtf8 result;
  if (!value) return result;
  result.isNull = false;
  for (const char16_t* cursor = value; *cursor; ++cursor)
  {
    std::uint32_t code = *cursor;
    if (code >= 0xD800 && code <= 0xDBFF)
    {
      const std::uint32_t low = cursor[1];
      if (low < 0xDC00 || low > 0xDFFF) throw std::range_error("Unpaired UTF-16 high surrogate in OCCT string");
      code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
      ++cursor;
    }
    else if (code >= 0xDC00 && code <= 0xDFFF)
    {
      throw std::range_error("Unpaired UTF-16 low surrogate in OCCT string");
    }
    if (code < 0x80) result.bytes.push_back(static_cast<char>(code));
    else if (code < 0x800) { result.bytes.push_back(static_cast<char>(0xC0 | (code >> 6))); result.bytes.push_back(static_cast<char>(0x80 | (code & 0x3F))); }
    else if (code < 0x10000) { result.bytes.push_back(static_cast<char>(0xE0 | (code >> 12))); result.bytes.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F))); result.bytes.push_back(static_cast<char>(0x80 | (code & 0x3F))); }
    else { result.bytes.push_back(static_cast<char>(0xF0 | (code >> 18))); result.bytes.push_back(static_cast<char>(0x80 | ((code >> 12) & 0x3F))); result.bytes.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F))); result.bytes.push_back(static_cast<char>(0x80 | (code & 0x3F))); }
  }
  return result;
}
// D179 batch 6: a UTF-16 view has a length, not a terminator; embedded zeros are characters.
inline std::string Utf16ViewToUtf8(std::u16string_view value)
{
  std::string result;
  for (;;)
  {
    const std::size_t zero = value.find(char16_t(0));
    result += CopyNullableUtf16(std::u16string(value.substr(0, zero)).c_str()).bytes;
    if (zero == std::u16string_view::npos) return result;
    result.push_back(char(0));
    value.remove_prefix(zero + 1);
  }
}
static_assert(sizeof(std::size_t) <= sizeof(std::uint64_t));
inline std::size_t Utf8PacketLength(const void* packet)
{
  const auto* bytes = static_cast<const unsigned char*>(packet);
  std::uint64_t length = 0;
  for (unsigned int index = 0; index < Utf8HeaderSize; ++index)
    length |= static_cast<std::uint64_t>(bytes[index]) << (index * 8);
  if (length > (std::numeric_limits<std::size_t>::max)()) throw std::length_error("UTF-8 input exceeds native size_t");
  return static_cast<std::size_t>(length);
}
inline const char* Utf8PacketData(const void* packet) noexcept
{
  return static_cast<const char*>(packet) + Utf8HeaderSize;
}
inline constexpr std::size_t Utf8PacketSize(std::size_t length) noexcept
{
  return length <= (std::numeric_limits<std::size_t>::max)() - Utf8HeaderSize ? length + Utf8HeaderSize : 0;
}
inline void* CopyUtf8Packet(const std::string& value) noexcept
{
  const std::size_t size = Utf8PacketSize(value.size());
  if (!size) return nullptr;
  auto* packet = static_cast<unsigned char*>(std::malloc(size));
  if (!packet) return nullptr;
  const auto length = static_cast<std::uint64_t>(value.size());
  for (unsigned int index = 0; index < Utf8HeaderSize; ++index)
    packet[index] = static_cast<unsigned char>(length >> (index * 8));
  if (!value.empty()) std::memcpy(packet + Utf8HeaderSize, value.data(), value.size());
  return packet;
}
static_assert(Utf8PacketSize((std::numeric_limits<std::size_t>::max)()) == 0);
static_assert(Utf8PacketSize(0) == Utf8HeaderSize);
}
