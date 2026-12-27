#pragma once
#include "BindingGuardErrors.hxx"
#include <string>
#include <vector>
#include <stdexcept>
#include <utility>
#include <Standard_OutOfRange.hxx>

namespace OCCTBinding
{
// A call view owns the pointer array; its strings remain in the owning list.
// Only reviewed APIs borrowing argv for the duration of a call may use it.
class ArgumentCallView
{
public:
  explicit ArgumentCallView(std::vector<const char*> values):myPointers(std::move(values)) {}
  const char* const* Data() const noexcept { return myPointers.data(); }
private:
  std::vector<const char*> myPointers;
};
class Utf8Arguments
{
public:
  Utf8Arguments() = default;
  Utf8Arguments(const Utf8Arguments&) = default;
  ~Utf8Arguments() noexcept = default;
  void Add(std::string value)
  {
    if(value.find('\0')!=std::string::npos)
      throw std::invalid_argument("Native argv cannot contain embedded NUL");
    myValues.push_back(std::move(value));
  }
  void Clear() noexcept { myValues.clear(); }
  unsigned long long Count() const noexcept { return static_cast<unsigned long long>(myValues.size()); }
  std::string At(unsigned long long index) const
  {
    if(index>=myValues.size())throw OCCTBinding::GuardOutOfRange("UTF-8 argument index");
    return myValues[static_cast<std::size_t>(index)];
  }
  ArgumentCallView ForCall(int count) const
  {
    if(count<0 || static_cast<unsigned long long>(count)>Count())
      throw OCCTBinding::GuardOutOfRange("Argument count exceeds UTF-8 argument storage");
    std::vector<const char*> pointers;
    pointers.reserve(static_cast<std::size_t>(count)+1);
    for(int i=0;i<count;++i)pointers.push_back(myValues[static_cast<std::size_t>(i)].c_str());
    pointers.push_back(nullptr);
    return ArgumentCallView(std::move(pointers));
  }
private:
  std::vector<std::string> myValues;
};
}
