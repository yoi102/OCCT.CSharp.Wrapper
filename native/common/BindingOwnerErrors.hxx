#pragma once
#include <exception>
#include <cstdio>

namespace OCCTBinding
{
class InvalidatedProxy : public std::exception
{
public:
  const char* what() const noexcept override
  {
    return "Native owner retention failed; dispose this proxy before using a replacement";
  }
};

// Independent of the registry DLL so standalone exception typemaps can use
// these types without introducing a dependency on registry implementation.
class OwnerCallFailure : public std::exception
{
public:
  OwnerCallFailure(std::exception_ptr action, std::exception_ptr refresh) noexcept
  {
    char actionMessage[1401], refreshMessage[1401];
    Message(actionMessage, sizeof(actionMessage), action);
    Message(refreshMessage, sizeof(refreshMessage), refresh);
    std::snprintf(myMessage, sizeof(myMessage),
      "Native action failed: %.1400s; owner refresh/cleanup failed: %.1400s; affected proxies are invalidated",
      actionMessage, refreshMessage);
  }
  const char* what() const noexcept override { return myMessage; }
private:
  static void Message(char* target, std::size_t size, std::exception_ptr error) noexcept
  {
    try { if (error) std::rethrow_exception(error); }
    // MSVC can rethrow a copy owned by this catch. Copy what() before leaving
    // the handler rather than returning a pointer into the destroyed copy.
    catch (const std::exception& value) { std::snprintf(target, size, "%s", value.what() ? value.what() : "native exception"); return; }
    catch (...) { std::snprintf(target, size, "%s", "unknown native exception"); return; }
    std::snprintf(target, size, "%s", "no native exception");
  }
  char myMessage[3072];
};
}
