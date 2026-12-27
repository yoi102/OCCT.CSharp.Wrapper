#pragma once
#include <cstring>
#include <limits>
#include <memory>
#include <ostream>
#include <streambuf>
#include <stdexcept>
#include <string>

namespace OCCTBinding
{
class BoundedOutputBuffer final : public std::streambuf
{
  std::size_t myLimit;
  std::unique_ptr<char[]> myBytes;
  std::size_t mySize = 0;
  std::size_t myPosition = 0;
  bool myExceeded = false;

  static std::size_t CheckedLimit(unsigned long long maximumBytes)
  {
    if (maximumBytes > (std::numeric_limits<std::size_t>::max)()
        || maximumBytes > static_cast<unsigned long long>((std::numeric_limits<std::streamsize>::max)())
        || maximumBytes > static_cast<unsigned long long>((std::numeric_limits<std::streamoff>::max)())
        || maximumBytes > std::string{}.max_size())
      throw std::length_error("Output byte limit exceeds the native buffer or result extent");
    return static_cast<std::size_t>(maximumBytes);
  }

  void RequireSpace(std::size_t count)
  {
    if (myExceeded || count > myLimit - myPosition)
    {
      myExceeded = true;
      throw std::length_error("Native output exceeds maximumBytes");
    }
  }

protected:
  int_type overflow(int_type value) override
  {
    if (traits_type::eq_int_type(value, traits_type::eof())) return traits_type::not_eof(value);
    RequireSpace(1);
    myBytes[myPosition++] = traits_type::to_char_type(value);
    if (myPosition > mySize) mySize = myPosition;
    return value;
  }

  std::streamsize xsputn(const char* values, std::streamsize count) override
  {
    if (count < 0)
    {
      myExceeded = true;
      throw std::length_error("Native output has a negative byte count");
    }
    const auto size = static_cast<std::size_t>(count);
    RequireSpace(size);
    if (size != 0) std::memcpy(myBytes.get() + myPosition, values, size);
    myPosition += size;
    if (myPosition > mySize) mySize = myPosition;
    return count;
  }

  pos_type seekoff(off_type offset, std::ios_base::seekdir direction,
                   std::ios_base::openmode mode = std::ios_base::in | std::ios_base::out) override
  {
    if ((mode & std::ios_base::out) == 0 || (mode & std::ios_base::in) != 0)
      return pos_type(off_type(-1));
    off_type base;
    if (direction == std::ios_base::beg) base = 0;
    else if (direction == std::ios_base::cur) base = static_cast<off_type>(myPosition);
    else if (direction == std::ios_base::end) base = static_cast<off_type>(mySize);
    else return pos_type(off_type(-1));
    const auto end = static_cast<off_type>(mySize);
    if ((offset < 0 && offset < -base) || (offset > 0 && offset > end - base))
      return pos_type(off_type(-1));
    myPosition = static_cast<std::size_t>(base + offset);
    return pos_type(static_cast<off_type>(myPosition));
  }

  pos_type seekpos(pos_type position,
                   std::ios_base::openmode mode = std::ios_base::in | std::ios_base::out) override
  {
    return seekoff(static_cast<off_type>(position), std::ios_base::beg, mode);
  }

  int sync() override { return 0; }

public:
  explicit BoundedOutputBuffer(unsigned long long maximumBytes)
    : myLimit(CheckedLimit(maximumBytes)), myBytes(myLimit == 0 ? nullptr : new char[myLimit]) {}

  std::string Copy() const
  {
    if (myExceeded) throw std::length_error("Native output exceeds maximumBytes");
    return mySize == 0 ? std::string{} : std::string(myBytes.get(), mySize);
  }
};

class BoundedOutputCapture final
{
  BoundedOutputBuffer myBuffer;
  std::ostream myStream;
public:
  explicit BoundedOutputCapture(unsigned long long maximumBytes)
    : myBuffer(maximumBytes), myStream(&myBuffer)
  {
    myStream.exceptions(std::ios::badbit | std::ios::failbit);
  }
  std::ostream& Stream() noexcept { return myStream; }
  std::string Finish() const
  {
    if (!myStream.good()) throw std::ios_base::failure("Native output capture failed");
    return myBuffer.Copy();
  }
};
}
