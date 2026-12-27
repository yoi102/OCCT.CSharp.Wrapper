#pragma once
#include <ViewerTest_CmdParser.hxx>
#include <atomic>
#include <stdexcept>
#include "Allocator.hxx"

class MutableStringOwner
{
public:
  MutableStringOwner(std::string& text, bool fail) : myValue(text)
  {
    text += "|constructor";
    if (fail) throw std::runtime_error("mutable constructor failed after mutation");
    ++live;
  }
  MutableStringOwner(const MutableStringOwner& other) : myValue(other.myValue) { ++live; }
  ~MutableStringOwner() noexcept { --live; }
  std::string Value() const { return myValue; }
  inline static std::atomic<int> live{0};
private:
  std::string myValue;
};

class MutableStringFixture
{
public:
  static void ArmAllocation(int index) { MutableStringAllocator::Arm(index); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
  static void Populate(ViewerTest_CmdParser& parser, const std::string& text)
  {
    if (text.find('\0')!=std::string::npos) throw std::invalid_argument("Native argv cannot contain embedded NUL");
    const char* args[]={"command","-text",text.c_str()};
    parser.Parse(3,args);
  }
  static void Append(std::string& text, const std::string& suffix) { text+=suffix; }
  static void Malformed(std::string& text) { text.assign(1,static_cast<char>(0x80)); }
  static bool Alias(std::string& first, std::string& second)
  {
    const bool same=&first==&second;
    first="first"; second+="|second";
    return same;
  }
  static int Overload(const std::string&) { return 1; }
  static int Overload(std::string& text) { text+="|mutable"; return 2; }
  static void FailAfter(std::string& text, bool fail)
  {
    text+="|before-error";
    if (fail) throw std::runtime_error("native mutation retained");
  }
  static int LiveOwners() { return MutableStringOwner::live.load(); }
private:
  ~MutableStringFixture()=default;
};
