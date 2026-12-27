#pragma once
#include <TCollection_ExtendedString.hxx>
#include "../MutableStringFixture/Allocator.hxx"

class OwnedStringFixture
{
public:
  struct Box
  {
    TCollection_ExtendedString Name;
    Box() = default;
    explicit Box(const TCollection_ExtendedString& value):Name(value) {}
  };
  struct Borrowed { int* Value=nullptr; };
  static Box Make(const TCollection_ExtendedString& value) { return Box(value); }
  static void ArmAllocation(int index) { MutableStringAllocator::Arm(index); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
private:
  OwnedStringFixture()=delete;
};
