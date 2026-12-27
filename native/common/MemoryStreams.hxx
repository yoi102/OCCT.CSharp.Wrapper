#pragma once
#include "BindingUtf8.hxx"
#include <ios>
#include <memory>
#include <sstream>
#include <limits>

namespace OCCTBinding
{
struct StreamInputBytes { std::string bytes; };
enum class MemoryStreamOrigin : int { Begin=0, Current=1, End=2 };

// Each managed proxy owns one value wrapper. Share/copy retain the actual
// stream state, including both cursors and flags, rather than copying its data.
// Only call-scoped OCCT stream arguments use this adapter. Retained native
// stream references still require their own receiver ownership contract.
class NativeMemoryStream
{
  struct State
  {
    std::stringstream stream{std::ios::in | std::ios::out | std::ios::binary};
    State() { stream.exceptions(std::ios::badbit); }
  };
  std::shared_ptr<State> myState;
  static std::ios::seekdir Direction(MemoryStreamOrigin origin)
  {
    if (origin == MemoryStreamOrigin::Begin) return std::ios::beg;
    if (origin == MemoryStreamOrigin::Current) return std::ios::cur;
    if (origin == MemoryStreamOrigin::End) return std::ios::end;
    throw std::out_of_range("Stream seek origin must be 0, 1 or 2");
  }
  static long long Position(std::streampos position)
  {
    if (position == std::streampos(std::streamoff(-1))) return -1;
    const std::streamoff value = position;
    static_assert(sizeof(std::streamoff) <= sizeof(long long));
    return static_cast<long long>(value);
  }
  static std::streamoff Offset(long long value)
  {
    static_assert(std::numeric_limits<std::streamoff>::is_signed
                  && std::numeric_limits<std::streamoff>::digits <= std::numeric_limits<long long>::digits);
    if (value < (std::numeric_limits<std::streamoff>::min)() || value > (std::numeric_limits<std::streamoff>::max)())
      throw std::out_of_range("Stream offset exceeds native streamoff");
    return static_cast<std::streamoff>(value);
  }
public:
  NativeMemoryStream() : myState(std::make_shared<State>()) {}
  NativeMemoryStream(const NativeMemoryStream&) noexcept = default;
  ~NativeMemoryStream() noexcept = default;
  NativeMemoryStream Share() const noexcept { return *this; }
  void Reset(const StreamInputBytes& value)
  {
    // The argument owns an independent byte copy. Existing Share proxies
    // intentionally observe the replacement on the same stream object.
    myState->stream.str(value.bytes);
    myState->stream.clear();
  }
  CapturedStreamBytes GetBytes() const { return {myState->stream.str()}; }
  unsigned long long Length() const
  {
    // C++17 stringstream has no noncopying view; this query deliberately makes
    // an independent snapshot and does not change either cursor or error bits.
    return static_cast<unsigned long long>(myState->stream.str().size());
  }
  long long TellRead() const { return Position(myState->stream.tellg()); }
  long long TellWrite() const { return Position(myState->stream.tellp()); }
  void SeekRead(long long offset, MemoryStreamOrigin origin)
  {
    myState->stream.seekg(Offset(offset), Direction(origin));
    if (myState->stream.fail()) throw std::out_of_range("Input stream seek failed; clear state before retrying");
  }
  void SeekWrite(long long offset, MemoryStreamOrigin origin)
  {
    myState->stream.seekp(Offset(offset), Direction(origin));
    if (myState->stream.fail()) throw std::out_of_range("Output stream seek failed; clear state before retrying");
  }
  int StateBits() const
  {
    const auto state=myState->stream.rdstate();
    return ((state & std::ios::eofbit) ? 1 : 0) | ((state & std::ios::failbit) ? 2 : 0) | ((state & std::ios::badbit) ? 4 : 0);
  }
  void ClearState() { myState->stream.clear(); }
  void Write(const StreamInputBytes& value)
  {
    if (value.bytes.size() > static_cast<std::size_t>((std::numeric_limits<std::streamsize>::max)()))
      throw std::length_error("Stream write exceeds native streamsize");
    myState->stream.write(value.bytes.data(), static_cast<std::streamsize>(value.bytes.size()));
    if (myState->stream.fail()) throw std::runtime_error("Memory stream write failed");
  }
  CapturedStreamBytes Read(long long count)
  {
    if (count < 0 || static_cast<unsigned long long>(count) > static_cast<unsigned long long>((std::numeric_limits<std::streamsize>::max)())
        || static_cast<unsigned long long>(count) > static_cast<unsigned long long>((std::numeric_limits<std::size_t>::max)()))
      throw std::out_of_range("Memory stream read size is out of range");
    CapturedStreamBytes result;
    result.bytes.resize(static_cast<std::size_t>(count));
    myState->stream.read(result.bytes.data(), static_cast<std::streamsize>(count));
    const auto actual = myState->stream.gcount();
    if (actual < 0 || actual > count) throw std::runtime_error("Invalid native memory stream byte count");
    result.bytes.resize(static_cast<std::size_t>(actual));
    return result;
  }
  // Omitted from the SWIG class declaration: no public pointer/stream escape.
  std::istream& Input() const noexcept { return myState->stream; }
  std::ostream& Output() const noexcept { return myState->stream; }
};

// D179 batch 7: one C++ value whose type has no proxy (a shared stream, a VTK smart pointer, an
// optional reference, an iterator). The proxy owns the value; Address is the value itself and
// Target what it points to. Reading or writing through either is the caller's responsibility.
class NativeObject
{
  std::shared_ptr<void> myValue;
  std::intptr_t myTarget = 0;
  long long myNumber = 0;
  std::istream* myInput = nullptr;
  std::ostream* myOutput = nullptr;

  template<class T> static auto PointerOf(T& value, int) -> decltype(reinterpret_cast<std::intptr_t>(value.Get()))
  { return reinterpret_cast<std::intptr_t>(value.Get()); }
  template<class T> static auto PointerOf(T& value, long) -> decltype(reinterpret_cast<std::intptr_t>(value.get()))
  { return reinterpret_cast<std::intptr_t>(value.get()); }
  template<class T> static auto PointerOf(T& value, long long)
    -> decltype(reinterpret_cast<std::intptr_t>(std::addressof(value->get())))
  { return value ? reinterpret_cast<std::intptr_t>(std::addressof(value->get())) : 0; }
  template<class T> static auto PointerOf(T& value, double)
    -> decltype(reinterpret_cast<std::intptr_t>(std::addressof(value->second.get())))
  { return value ? reinterpret_cast<std::intptr_t>(std::addressof(value->second.get())) : 0; }
  template<class T> static std::intptr_t PointerOf(T& value, ...) { return reinterpret_cast<std::intptr_t>(std::addressof(value)); }
public:
  NativeObject() noexcept = default;
  NativeObject(const NativeObject&) noexcept = default;
  ~NativeObject() noexcept = default;
  bool IsNull() const noexcept { return myTarget == 0; }
  std::intptr_t Address() const noexcept { return reinterpret_cast<std::intptr_t>(myValue.get()); }
  std::intptr_t Target() const noexcept { return myTarget; }
  long long Number() const noexcept { return myNumber; }
  CapturedStreamBytes Read(long long count)
  {
    if (!myInput) throw std::logic_error("The native object is no input stream");
    if (count < 0) throw std::out_of_range("Stream read size is out of range");
    CapturedStreamBytes result;
    result.bytes.resize(static_cast<std::size_t>(count));
    myInput->read(result.bytes.data(), static_cast<std::streamsize>(count));
    result.bytes.resize(static_cast<std::size_t>(myInput->gcount()));
    return result;
  }
  void Write(const StreamInputBytes& value)
  {
    if (!myOutput) throw std::logic_error("The native object is no output stream");
    myOutput->write(value.bytes.data(), static_cast<std::streamsize>(value.bytes.size()));
    myOutput->flush();
    if (myOutput->fail()) throw std::runtime_error("Stream write failed");
  }
  // Omitted from the SWIG class declaration.
  template<class T> static NativeObject OwnPointing(T&& value, std::intptr_t target)
  {
    NativeObject result;
    result.myValue = std::make_shared<std::decay_t<T>>(std::forward<T>(value));
    result.myTarget = target;
    return result;
  }
  template<class T> static NativeObject Own(T&& value)
  {
    using Value = std::decay_t<T>;
    NativeObject result;
    auto owned = std::make_shared<Value>(std::forward<T>(value));
    if constexpr (std::is_enum_v<Value>) result.myNumber = static_cast<long long>(*owned);
    if constexpr (std::is_same_v<Value, std::shared_ptr<std::istream>>) result.myInput = owned->get();
    if constexpr (std::is_same_v<Value, std::shared_ptr<std::ostream>>) result.myOutput = owned->get();
    result.myTarget = PointerOf(*owned, 0);
    result.myValue = std::move(owned);
    return result;
  }
};
}
