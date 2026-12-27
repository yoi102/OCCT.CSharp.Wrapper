#pragma once
#include <Standard_Transient.hxx>
#include <Standard_Handle.hxx>
#include <NCollection_List.hxx>
#include <stdexcept>
#include <new>

namespace NestedFixture {
class FaultValue {
public:
  FaultValue() : myNumber(0) {
    if (myFailDefault) {
      if (myAllocationFault) throw std::bad_alloc();
      throw std::runtime_error("fault-default");
    }
    ++myLive;
  }
  explicit FaultValue(int number) : myNumber(number) { ++myLive; }
  FaultValue(const FaultValue& other) : myNumber(other.myNumber) { CopyTick(); ++myLive; }
  FaultValue& operator=(const FaultValue& other) { CopyTick(); myNumber = other.myNumber; return *this; }
  ~FaultValue() noexcept { --myLive; }
  int Number() const { return myNumber; }
  static FaultValue Make(int number) { return FaultValue(number); }
  static int Consume(FaultValue value) { return value.myNumber; }
  static void Reset(int failAt, bool failDefault) { myCopies = 0; myFailAt = failAt; myFailDefault = failDefault; }
  static int Copies() { return myCopies; }
  static int Live() { return myLive; }
  static void ArmAllocationFailure(bool active) { myAllocationFault = active; }
private:
  static void CopyTick() {
    if (++myCopies == myFailAt) {
      if (myAllocationFault) throw std::bad_alloc();
      throw std::runtime_error("fault-copy-or-assign");
    }
  }
  int myNumber;
  inline static int myCopies = 0;
  inline static int myLive = 0;
  inline static int myFailAt = 0;
  inline static bool myFailDefault = false;
  inline static bool myAllocationFault = false;
};
class Outer {
public:
  struct Value {
    enum class Mode : unsigned long long { Low = 0, High = 0x8000000000000000ULL };
    explicit Value(int number = 0) : myNumber(number) {}
    int Number() const { return myNumber; }
    Value& SetNumber(int number) { myNumber = number; return *this; }
    Value Next() const { return Value(myNumber + 1); }
    Mode Echo(Mode mode) const { return mode; }
    int PublicCount = 3;
    Mode Flag = Mode::High;
    int Grid[2][3] = {{1, 2, 3}, {4, 5, 6}};
    const int ReadOnly[2] = {7, 8};
    inline static unsigned long long StaticValues[2] = {0, 0xffffffffffffffffULL};
  private:
    int myNumber;
  };
  struct Level {
    struct Value {
      explicit Value(int number) : Number(number) {}
      int Number;
    };
  };
  class Borrowed {
    int* myBorrowed = nullptr;
  public:
    static int StaticPing() { return 17; }
    inline static int Global[2] = {17, 19};
  };
  class Node : public Standard_Transient {
  public:
    explicit Node(int number) : myNumber(number) {}
    int Number() const { return myNumber; }
    void SetNumber(int number) { myNumber = number; }
    double Samples[2] = {1.0, 2.0};
  private:
    int myNumber;
  };
  Outer() = delete;
};
class Other {
public:
  struct Value {
    explicit Value(int number) : Count(number) {}
    int Count;
  };
};
}
