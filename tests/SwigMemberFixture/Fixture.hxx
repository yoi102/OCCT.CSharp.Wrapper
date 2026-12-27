#pragma once
#include <Standard_Transient.hxx>
#include <Standard_Handle.hxx>
#include <stdexcept>
#include <gp_Vec.hxx>
#include <gp_Trsf.hxx>
#include <gce_MakeTranslation.hxx>
#include <CSLib.hxx>
#include <gp_Dir.hxx>
#include <gp_Mat.hxx>
#include <NCollection_Sequence.hxx>
#include <NCollection_List.hxx>
#include <BRepGraphInc_Definition.hxx>

enum Phase { Idle = -2, Done = 3 };
typedef enum { AliasLow = -1, AliasHigh = 2 } AliasMode;
enum class WideUnsigned : unsigned long long { Zero = 0, High = 0x8000000000000000ULL, All = 0xffffffffffffffffULL };
enum class WideSigned : long long { Low = (-9223372036854775807LL - 1LL), Negative = -7, High = 9223372036854775807LL };
enum class ByteMode : unsigned char { Low = 0, High = 255 };
enum class SignedByteMode : signed char { Low = -128, High = 127 };
enum class ShortMode : short { Low = -32768, High = 32767 };
enum class UnsignedShortMode : unsigned short { Low = 0, High = 65535 };
enum class UnsignedIntMode : unsigned int { Low = 0, High = 0xffffffffU };
enum class BoolMode : bool { Low = false, High = true };
enum class CharacterMode : char { Low = -128, High = 127 };
enum LargeDefaultMode { LargeDefaultLow = 0, LargeDefaultHigh = 0x8000000000000000ULL, LargeDefaultAll = 0xffffffffffffffffULL };

class FlagsValue
{
  unsigned int bits;
public:
  explicit FlagsValue(unsigned int input) : bits(input) {}
  FlagsValue(const FlagsValue&) = default;
  unsigned int Bits() const { return bits; }
  FlagsValue& operator=(const FlagsValue& other) { bits = other.bits; return *this; }
  FlagsValue operator&(const FlagsValue& other) const { return FlagsValue(bits & other.bits); }
  FlagsValue& operator&=(const FlagsValue& other) { bits &= other.bits; return *this; }
  FlagsValue operator<<(int amount) const { CheckShift(amount); return FlagsValue(bits << amount); }
  FlagsValue operator>>(int amount) const { CheckShift(amount); return FlagsValue(bits >> amount); }
  FlagsValue& operator<<=(int amount) { CheckShift(amount); bits <<= amount; return *this; }
  FlagsValue& operator>>=(int amount) { CheckShift(amount); bits >>= amount; return *this; }
  FlagsValue& operator++() { ++bits; return *this; }
  FlagsValue operator++(int marker) { FlagsValue old(*this); bits += Step(marker); return old; }
  FlagsValue& operator--() { --bits; return *this; }
  FlagsValue operator--(int marker) { FlagsValue old(*this); bits -= Step(marker); return old; }
private:
  static void CheckShift(int amount) { if (amount < 0 || amount >= 32) throw std::out_of_range("fixture shift range"); }
  static unsigned int Step(int marker) { if (marker < 0) throw std::out_of_range("fixture postfix marker"); return marker == 0 ? 1U : static_cast<unsigned int>(marker); }
};

class Point
{
  double x;
public:
  enum class Kind : unsigned short { Low = 0, High = 65535 };
  Kind RoundTripKind(const Kind& input, Kind& output) const { const auto previous = output; output = input; return previous; }
  explicit operator bool() const { return x != 0; }
  explicit operator double() const { if (x < 0) throw std::runtime_error("fixture conversion failure"); return x; }
  explicit operator Kind() const { return x == 0 ? Kind::Low : Kind::High; }
  explicit Point(double value = 0) : x(value) {}
  double X() const { return x; }
  int GetType() const { return 31; }
  const Point& Child() const { return *this; }
  const Point& operator()() const { return *this; }
  double operator()(double scale) const
  {
    if (scale < 0) throw std::runtime_error("fixture call failure");
    return x * scale;
  }
  bool IsEqual(const Point& other) const { return x == other.x; }
  static bool IsEqual(const Point& first, const Point& second) { return first.x == second.x; }
  Point operator+(const Point& other) const { return Point(x + other.x); }
  Point operator-() const { return Point(-x); }
  Point operator*(double scalar) const { return Point(x * scalar); }
  Point& operator+=(const Point& other) { x += other.x; return *this; }
  bool operator==(const Point& other) const { return x == other.x; }
  Point operator/(double scalar) const
  {
    if (scalar == 0) throw std::runtime_error("fixture division by zero");
    return Point(x / scalar);
  }
};

class PointSource
{
  Point value;
public:
  explicit PointSource(double x) : value(x) {}
  operator const Point&() const & { return value; }
  explicit operator bool() && { return true; }
};

class StaticOnly
{
public:
  static inline int Global = 17;
  static int Echo() { return 71; }
  static Point Copy(const Point& value) { return value; }
  static const Point& Borrow(const Point& value) { return value; }
  static void Fail(bool fail) { if (fail) throw std::runtime_error("fixture static failure"); }
private:
  static int Echo(int = 0) { return -1; }
  void* operator new(std::size_t) = delete;
  void operator delete(void*) = delete;
};

class Transient : public Standard_Transient
{
  int value;
  int Value(int = 0) const { return -1; }
public:
  int PublicScore = 8;
  explicit Transient(int input) : value(input) {}
  int Value() const { return value; }
  int operator()(int delta) const
  {
    if (delta < 0) throw std::runtime_error("fixture Handle call failure");
    return value + delta;
  }
  explicit operator int() const { return value; }
  bool IsSame(const opencascade::handle<Transient>& other) { return !other.IsNull() && value == other->value; }
};

struct FieldBag
{
  int Count = 5;
  const int Limit = 12;
  unsigned int Bits : 3;
  WideUnsigned Mode = WideUnsigned::High;
  Point Position{21};
  opencascade::handle<Transient> Object{new Transient(37)};
  NCollection_Sequence<int> Items;
  static inline int Global = 9;
  static constexpr unsigned long long Maximum = 0xffffffffffffffffULL;
  void* Raw = nullptr;
  FieldBag() : Bits(1) {}
};

class CallProbe
{
  virtual int Run(int = 0) { return -1; }
public:
  virtual ~CallProbe() = default;
  virtual int Run() { return 7; }
};
class DerivedCallProbe : public CallProbe
{
public:
  int Run() override { return 13; }
  int GetType() const { return 37; }
};

class AbstractViewProbe
{
public:
  ~AbstractViewProbe() = default;
  virtual int Value() const = 0;
};
class ConcreteViewProbe : public AbstractViewProbe
{
public:
  static inline int Destroyed = 0;
  ~ConcreteViewProbe() { ++Destroyed; }
  int Value() const override { return 19; }
};

class DisposeProbe
{
public:
  virtual ~DisposeProbe() noexcept(false) { throw std::runtime_error("fixture destructor failure"); }
};
class DerivedDisposeProbe : public DisposeProbe {};

// These native owners deliberately have no generated class proxy.
class EnumOwner
{
public:
  enum Phase { Waiting = -17, Finished = 23 };
  enum class Flags : unsigned long long { Zero = 0, High = 0x8000000000000000ULL, All = 0xffffffffffffffffULL };
};
class OtherEnumOwner
{
public:
  enum Phase { Waiting = -31, Finished = 47 };
};

namespace Math {
inline NCollection_List<AliasMode> AliasList() { NCollection_List<AliasMode> values; values.Append(AliasHigh); return values; }
inline const NCollection_List<AliasMode>& AliasListRef() { static const auto values = AliasList(); return values; }
inline int EnumOverload(Phase& value) { value = Done; return 1; }
inline int EnumOverload(OtherEnumOwner::Phase& value) { value = OtherEnumOwner::Finished; return 2; }
inline int EnumOverload(WideUnsigned& value) { value = WideUnsigned::All; return 3; }
inline int EnumOverload(EnumOwner::Flags& value) { value = EnumOwner::Flags::All; return 4; }
inline int EnumOverload(int& value) { value = -101; return 5; }
inline int EnumOverload(unsigned long long& value) { value = 0xffffffffffffffffULL; return 6; }
inline BoolMode RoundTripBool(const BoolMode& input, BoolMode& output) { const auto previous = output; output = input; return previous; }
inline CharacterMode RoundTripCharacter(const CharacterMode& input, CharacterMode& output) { const auto previous = output; output = input; return previous; }
inline LargeDefaultMode RoundTripLargeDefault(const LargeDefaultMode& input, LargeDefaultMode& output) { const auto previous = output; output = input; return previous; }
inline EnumOwner::Phase RoundTripNestedPhase(const EnumOwner::Phase& input, EnumOwner::Phase& output) { const auto previous = output; output = input; return previous; }
inline EnumOwner::Flags RoundTripNestedFlags(const EnumOwner::Flags& input, EnumOwner::Flags& output) { const auto previous = output; output = input; return previous; }
inline OtherEnumOwner::Phase RoundTripOtherNestedPhase(const OtherEnumOwner::Phase& input, OtherEnumOwner::Phase& output) { const auto previous = output; output = input; return previous; }
inline WideUnsigned RoundTripWideUnsigned(const WideUnsigned& input, WideUnsigned& output) { const auto previous = output; output = input; return previous; }
inline WideSigned RoundTripWideSigned(const WideSigned& input, WideSigned& output) { const auto previous = output; output = input; return previous; }
inline ByteMode RoundTripByte(const ByteMode& input, ByteMode& output) { const auto previous = output; output = input; return previous; }
inline SignedByteMode RoundTripSignedByte(const SignedByteMode& input, SignedByteMode& output) { const auto previous = output; output = input; return previous; }
inline ShortMode RoundTripShort(const ShortMode& input, ShortMode& output) { const auto previous = output; output = input; return previous; }
inline UnsignedShortMode RoundTripUnsignedShort(const UnsignedShortMode& input, UnsignedShortMode& output) { const auto previous = output; output = input; return previous; }
inline UnsignedIntMode RoundTripUnsignedInt(const UnsignedIntMode& input, UnsignedIntMode& output) { const auto previous = output; output = input; return previous; }
inline Phase RoundTripPhase(const Phase& input, Phase& output) { const Phase previous = output; output = input; return previous; }
inline char EchoCharacter(char value, char& output) { output = value; return value; }
inline double Twice(double x) { return x * 2; }
inline void Fill(opencascade::handle<Transient>& output) { output = new Transient(11); }
}
