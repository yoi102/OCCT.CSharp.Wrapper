#include "FixtureAllocator.hxx"
#include <cstdlib>
#include <new>
namespace
{
thread_local std::size_t target = 0, calls = 0;
thread_local bool active = false;
}
void FixtureAllocator::Arm(std::size_t allocation) noexcept { target = allocation; calls = 0; active = false; }
void FixtureAllocator::BeforeRegistry() noexcept { if (target) active = true; }
std::size_t FixtureAllocator::Calls() noexcept { return calls; }

// Only this diagnostic DLL replaces allocation. The production registry stays
// unchanged and performs its real unordered_map node allocations after the
// fixture policy has supplied a complete, nonempty owner snapshot.
void* operator new(std::size_t size)
{
  if (active && ++calls == target)
  {
    target = 0; active = false;
    throw std::bad_alloc();
  }
  if (void* value = std::malloc(size ? size : 1)) return value;
  throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* value) noexcept { std::free(value); }
void operator delete[](void* value) noexcept { std::free(value); }
void operator delete(void* value, std::size_t) noexcept { std::free(value); }
void operator delete[](void* value, std::size_t) noexcept { std::free(value); }
