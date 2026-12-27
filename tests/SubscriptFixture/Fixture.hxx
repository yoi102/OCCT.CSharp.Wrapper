#pragma once
#include <Standard_Transient.hxx>
#include <Standard_Handle.hxx>
#include <Standard_OutOfRange.hxx>
#include <Graphic3d_FrameStatsData.hxx>
#include <cstdint>

enum class SubscriptKind : unsigned long long { Share = 0, Empty = 1, High = 0x8000000000000000ULL };

class SubscriptValue
{
public:
  explicit SubscriptValue(int number) : myNumber(number) {}
  int Number() const { return myNumber; }
  void SetNumber(int number) { myNumber = number; }
private:
  int myNumber;
};

class SubscriptBox
{
public:
  SubscriptBox(int first, int second) : myValues{SubscriptValue(first), SubscriptValue(second)} {}
  const SubscriptValue& operator[](int index) const { Check(index); return myValues[index]; }
  SubscriptValue& operator[](int index) { Check(index); ++myMutableCalls; return myValues[index]; }
  int MutableCalls() const { return myMutableCalls; }
  void SetValue(int index, const SubscriptValue& value) { Check(index); myValues[index] = value; }
private:
  static void Check(int index) { if (index < 0 || index > 1) throw Standard_OutOfRange("fixture subscript bounds"); }
  SubscriptValue myValues[2];
  int myMutableCalls = 0;
};

class SubscriptObject : public Standard_Transient
{
public:
  explicit SubscriptObject(int number) : myValue(number) {}
  const SubscriptValue& operator[](int index) const
  {
    if (index != 0) throw Standard_OutOfRange("fixture Handle subscript bounds");
    return myValue;
  }
  occ::handle<SubscriptObject> operator[](SubscriptKind kind)
  {
    if (kind == SubscriptKind::Empty) return {};
    if (kind != SubscriptKind::Share) throw Standard_OutOfRange("fixture Handle subscript enum");
    return this;
  }
private:
  SubscriptValue myValue;
};

class SubscriptFactory
{
public:
  static Graphic3d_FrameStatsDataTmp MakeStats(unsigned long long counter, double timer)
  {
    Graphic3d_FrameStatsDataTmp value;
    value[static_cast<Graphic3d_FrameStatsCounter>(0)] = static_cast<size_t>(counter);
    value[static_cast<Graphic3d_FrameStatsTimer>(0)] = timer;
    return value;
  }
private:
  ~SubscriptFactory() = default;
};
