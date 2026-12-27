#pragma once
#include "BindingViews.hxx"
#include "BindingNumericConversions.hxx"
#include <NCollection_Vec2.hxx>
#include "../MutableStringFixture/Allocator.hxx"
#include <atomic>
#include <vector>
#include <cstddef>
#include <new>
#include <cstdint>

namespace BufferFixtureInternals { inline std::atomic<int> liveOwners{0}; }
class BufferOwner
{
public:
  explicit BufferOwner(size_t length=4) : values(length,3.) { ++BufferFixtureInternals::liveOwners; }
  BufferOwner(const BufferOwner& other) : values(other.values) { ++BufferFixtureInternals::liveOwners; }
  ~BufferOwner() noexcept { --BufferFixtureInternals::liveOwners; }
  const double* Read() const noexcept { return values.data(); }
  double* Write() noexcept { return values.data(); }
  size_t Size() const noexcept { return values.size(); }
  void Resize(size_t length) { values.resize(length,0.); }
private:
  std::vector<double> values;
};
class DerivedOwner : public BufferOwner
{
public:
  explicit DerivedOwner(size_t length) : BufferOwner(length) {}
};
class UIntOwner
{
public:
  UIntOwner() { ++BufferFixtureInternals::liveOwners; }
  UIntOwner(const UIntOwner& other) : values{other.values[0],other.values[1]} { ++BufferFixtureInternals::liveOwners; }
  ~UIntOwner() noexcept { --BufferFixtureInternals::liveOwners; }
  const unsigned long long* Read() const noexcept { return values; }
  unsigned long long* Write() noexcept { return values; }
private:
  unsigned long long values[2]={(1ULL<<63)|7ULL,~0ULL};
};
class Int16Owner
{
public:
  Int16Owner() { ++BufferFixtureInternals::liveOwners; }
  Int16Owner(const Int16Owner& other) : values{other.values[0],other.values[1]} { ++BufferFixtureInternals::liveOwners; }
  ~Int16Owner() noexcept { --BufferFixtureInternals::liveOwners; }
  const short* Read() const noexcept { return values; }
  short* Write() noexcept { return values; }
private:
  short values[2]={-32768,32767};
};
class UInt32Owner
{
public:
  UInt32Owner() { ++BufferFixtureInternals::liveOwners; }
  UInt32Owner(const UInt32Owner& other) : values{other.values[0],other.values[1]} { ++BufferFixtureInternals::liveOwners; }
  ~UInt32Owner() noexcept { --BufferFixtureInternals::liveOwners; }
  const unsigned int* Read() const noexcept { return values; }
  unsigned int* Write() noexcept { return values; }
private:
  unsigned int values[2]={0x80000007U,0xffffffffU};
};
class UInt8Owner
{
public:
  UInt8Owner() { ++BufferFixtureInternals::liveOwners; }
  UInt8Owner(const UInt8Owner& other) : values{other.values[0],other.values[1]} { ++BufferFixtureInternals::liveOwners; }
  ~UInt8Owner() noexcept { --BufferFixtureInternals::liveOwners; }
  const unsigned char* Read() const noexcept { return values; }
  unsigned char* Write() noexcept { return values; }
private:
  unsigned char values[2]={128,255};
};
class BooleanOwner
{
public:
  BooleanOwner() { ++BufferFixtureInternals::liveOwners; }
  BooleanOwner(const BooleanOwner& other) : values{other.values[0],other.values[1]} { ++BufferFixtureInternals::liveOwners; }
  ~BooleanOwner() noexcept { --BufferFixtureInternals::liveOwners; }
  const bool* Read() const noexcept { return values; }
  bool* Write() noexcept { return values; }
private:
  bool values[2]={true,false};
};
class NullOwner
{
public:
  explicit NullOwner(bool fail) : bad(fail) {}
  const double* Read() const noexcept { return bad?nullptr:&value; }
private:
  bool bad;double value=7.;
};
class SignedOwner
{
public:
  explicit SignedOwner(bool fail) : bad(fail) {}
  const double* Read() const noexcept { return &value; }
  int Size() const noexcept { return bad?-1:1; }
private:
  bool bad;double value=7.;
};
class ArenaOwner : public BufferOwner
{
public:
  explicit ArenaOwner(double value) : BufferOwner(4) { Write()[0]=value; }
  ArenaOwner(const ArenaOwner&)=delete;
  static void* operator new(size_t length)
  {
    if(occupied || length>sizeof(arena))throw std::bad_alloc();
    occupied=true;++allocations;return arena;
  }
  static void operator delete(void* pointer) noexcept
  {
    if(pointer!=arena)std::abort();occupied=false;
  }
  static bool Reused() noexcept { return allocations>1; }
private:
  alignas(std::max_align_t) inline static std::byte arena[1024]{};
  inline static bool occupied=false;
  inline static unsigned int allocations=0;
};
class OffsetPrefix
{
public:
  virtual ~OffsetPrefix()=default;
  std::uint64_t padding[4]{};
};
class OffsetDerived : public OffsetPrefix,public BufferOwner
{
public:
  OffsetDerived() : BufferOwner(4) {}
};

class BufferViewFixture
{
public:
  static BufferOwner MakeOwner(size_t length) { return BufferOwner(length); }
  static bool VerifyOffsetLifetime();
  // Diagnostic helpers call the original OCCT converting constructor after
  // the production domain guard. They are not public OCCT declaration slots.
  static short ConvertInt16(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<short,2>(source);
    return NCollection_Vec2<short>(source).x();
  }
  static unsigned int ConvertUInt32(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<unsigned int,2>(source);
    return NCollection_Vec2<unsigned int>(source).x();
  }
  static unsigned char ConvertUInt8(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<unsigned char,2>(source);
    return NCollection_Vec2<unsigned char>(source).x();
  }
  static bool ConvertBoolean(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<bool,2>(source);
    return NCollection_Vec2<bool>(source).x();
  }
  static unsigned long long ConvertUInt64(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<unsigned long long,2>(source);
    return NCollection_Vec2<unsigned long long>(source).x();
  }
  static long long ConvertInt64(double value)
  {
    const NCollection_Vec2<double> source(value,value);
    OCCTBinding::RequireDefinedVectorConversion<long long,2>(source);
    return NCollection_Vec2<long long>(source).x();
  }
  static bool ArenaReused() { return ArenaOwner::Reused(); }
  static int LiveOwners() { return BufferFixtureInternals::liveOwners.load(); }
  static size_t RegisteredOwners() { return OCCTBinding::GetViewRegistryStatistics().owners; }
  static size_t RegisteredAliases() { return OCCTBinding::GetViewRegistryStatistics().aliases; }
  static size_t LiveStates() { return OCCTBinding::GetViewRegistryStatistics().states; }
  static void ArmAllocation(int point) { MutableStringAllocator::Arm(point); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
private:
  ~BufferViewFixture()=default;
};
