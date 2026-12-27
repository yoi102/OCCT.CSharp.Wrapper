#pragma once
#include "../MutableStringFixture/Allocator.hxx"
#include <string>
#include <stdexcept>

class ArgumentVectorFixture
{
public:
  static std::string Observe(int count,const char* const* argv)
  {
    if(argv[count]!=nullptr)throw std::runtime_error("argv terminator missing");
    std::string result;
    for(int i=0;i<count;++i) { if(i)result+='|';result+=argv[i]; }
    return result;
  }
  static int ThrowAfter(int count,const char* const* argv,bool fail)
  {
    if(argv[count]!=nullptr)throw std::runtime_error("argv terminator missing");
    if(fail)throw std::runtime_error("argv native failure");
    return count;
  }
  static void ArmAllocation(int index) { MutableStringAllocator::Arm(index); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
private:
  ArgumentVectorFixture()=delete;
};
