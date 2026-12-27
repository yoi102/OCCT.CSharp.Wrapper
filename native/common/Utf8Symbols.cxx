#include "Utf8Symbols.hxx"
#include <limits>
#include <mutex>
#include <unordered_set>
#include <utility>

namespace
{
struct SymbolPool
{
  std::mutex mutex;
  std::unordered_set<std::string> strings;
  unsigned long long bytes = 0;
};
SymbolPool& Pool()
{
  // Native raw-pointer borrowers can outlive all managed proxies and module
  // finalizers. This explicit symbol store lasts until process termination.
  static SymbolPool* const pool = new SymbolPool;
  return *pool;
}
}

OCCTBinding::Utf8Symbol OCCTBinding::Utf8Symbol::Intern(std::string value)
{
  if (value.find('\0') != std::string::npos)
    throw std::invalid_argument("A native UTF-8 symbol cannot contain embedded NUL");
  auto& pool = Pool();
  std::lock_guard<std::mutex> lock(pool.mutex);
  const auto found = pool.strings.find(value);
  if (found != pool.strings.end()) return Utf8Symbol(&*found);
  constexpr auto maximum = (std::numeric_limits<unsigned long long>::max)();
  if (pool.bytes == maximum || value.size() > maximum - pool.bytes - 1)
    throw std::length_error("UTF-8 symbol byte count overflow");
  const auto bytes = static_cast<unsigned long long>(value.size()) + 1;
  const auto inserted = pool.strings.emplace(std::move(value));
  // unordered_set rehash preserves references and pointers to its elements;
  // strings are never modified or erased after insertion.
  if (inserted.second) pool.bytes += bytes;
  return Utf8Symbol(&*inserted.first);
}

OCCTBinding::NullableUtf8 OCCTBinding::Utf8Symbol::Get() const
{
  return CopyNullableCString(CString());
}

unsigned long long OCCTBinding::Utf8Symbol::InternedCount()
{
  auto& pool = Pool();
  std::lock_guard<std::mutex> lock(pool.mutex);
  return static_cast<unsigned long long>(pool.strings.size());
}

unsigned long long OCCTBinding::Utf8Symbol::InternedBytes()
{
  auto& pool = Pool();
  std::lock_guard<std::mutex> lock(pool.mutex);
  return pool.bytes;
}
