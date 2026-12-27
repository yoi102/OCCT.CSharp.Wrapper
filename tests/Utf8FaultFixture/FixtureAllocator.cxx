#include "FixtureAllocator.hxx"
#include <Windows.h>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <limits>
#include <new>

namespace
{
using MallocFunction = void* (__cdecl*)(std::size_t);
using FreeFunction = void (__cdecl*)(void*);
MallocFunction RealMalloc() noexcept
{
  static const auto function = reinterpret_cast<MallocFunction>(GetProcAddress(GetModuleHandleW(L"ucrtbase.dll"), "malloc"));
  if (!function) std::abort();
  return function;
}
FreeFunction RealFree() noexcept
{
  static const auto function = reinterpret_cast<FreeFunction>(GetProcAddress(GetModuleHandleW(L"ucrtbase.dll"), "free"));
  if (!function) std::abort();
  return function;
}
constexpr std::uint64_t Magic = 0x555446384641554CULL;
struct alignas(16) Header { std::uint64_t magic; bool mallocAllocation; bool trackedNew; };
thread_local int newTarget = 0, mallocTarget = 0, newCalls = 0, mallocCalls = 0;
std::atomic<int> newLive{0}, mallocLive{0};

void* Allocate(std::size_t size, bool isMalloc)
{
  int& target = isMalloc ? mallocTarget : newTarget;
  int& calls = isMalloc ? mallocCalls : newCalls;
  const bool tracked = target > 0;
  if (tracked && ++calls == target)
  {
    target = 0;
    if (isMalloc) return nullptr;
    throw std::bad_alloc();
  }
  if (size > (std::numeric_limits<std::size_t>::max)() - sizeof(Header))
  { if (isMalloc) return nullptr; throw std::bad_alloc(); }
  auto* header = static_cast<Header*>(RealMalloc()(sizeof(Header) + (size ? size : 1)));
  if (!header) { if (isMalloc) return nullptr; throw std::bad_alloc(); }
  header->magic = Magic;header->mallocAllocation = isMalloc;header->trackedNew = !isMalloc && tracked;
  if (isMalloc) ++mallocLive;
  if (header->trackedNew) ++newLive;
  return header + 1;
}
void Release(void* value) noexcept
{
  if (!value) return;
  auto* header = static_cast<Header*>(value) - 1;
  if (header->magic != Magic) std::abort(); // Never free an unobserved allocator's pointer.
  if (header->mallocAllocation) --mallocLive;
  if (header->trackedNew) --newLive;
  header->magic = 0;RealFree()(header);
}
}

void FixtureAllocator::ArmNew(int target) noexcept { newTarget = target;newCalls = 0; }
void FixtureAllocator::ArmMalloc(int target) noexcept { mallocTarget = target;mallocCalls = 0; }
int FixtureAllocator::NewCalls() noexcept { return newCalls; }
int FixtureAllocator::MallocCalls() noexcept { return mallocCalls; }
int FixtureAllocator::TrackedNewLive() noexcept { return newLive.load(); }
int FixtureAllocator::MallocLive() noexcept { return mallocLive.load(); }
int FixtureAllocator::AnsiCodePage() noexcept { return static_cast<int>(GetACP()); }

void* operator new(std::size_t size) { return Allocate(size, false); }
void* operator new[](std::size_t size) { return Allocate(size, false); }
void operator delete(void* value) noexcept { Release(value); }
void operator delete[](void* value) noexcept { Release(value); }
void operator delete(void* value, std::size_t) noexcept { Release(value); }
void operator delete[](void* value, std::size_t) noexcept { Release(value); }

// MSVC test DLL only: calls forward directly to the actual UCRT exports,
// avoiding recursion through this module's import slots.
extern "C" void* __cdecl Utf8FixtureMalloc(std::size_t size) { return Allocate(size, true); }
extern "C" void __cdecl Utf8FixtureFree(void* value) { Release(value); }
void FixtureAllocator::Install() noexcept
{
  static bool installed = false;
  if (installed) return;
  HMODULE module = nullptr;
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         reinterpret_cast<LPCWSTR>(&newLive), &module)) std::abort();
  auto* base = reinterpret_cast<unsigned char*>(module);
  const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
  if (dos->e_magic != IMAGE_DOS_SIGNATURE || dos->e_lfanew <= 0) std::abort();
  const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(base + dos->e_lfanew);
  if (nt->Signature != IMAGE_NT_SIGNATURE || nt->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR64_MAGIC) std::abort();
  const auto directory = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
  if (!directory.VirtualAddress || directory.VirtualAddress + directory.Size > nt->OptionalHeader.SizeOfImage) std::abort();
  auto* descriptor = reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base + directory.VirtualAddress);
  unsigned int patched = 0;
  for (std::size_t row = 0; row < directory.Size / sizeof(IMAGE_IMPORT_DESCRIPTOR) && descriptor[row].Name; ++row)
  {
    if (!descriptor[row].OriginalFirstThunk) continue;
    const auto* names = reinterpret_cast<const IMAGE_THUNK_DATA64*>(base + descriptor[row].OriginalFirstThunk);
    auto* slots = reinterpret_cast<IMAGE_THUNK_DATA64*>(base + descriptor[row].FirstThunk);
    for (std::size_t index = 0; names[index].u1.AddressOfData; ++index)
    {
      if (IMAGE_SNAP_BY_ORDINAL64(names[index].u1.Ordinal)) continue;
      const auto* name = reinterpret_cast<const IMAGE_IMPORT_BY_NAME*>(base + names[index].u1.AddressOfData);
      ULONGLONG replacement = 0, original = 0;
      if (std::strcmp(reinterpret_cast<const char*>(name->Name), "malloc") == 0)
      { replacement = reinterpret_cast<ULONGLONG>(&Utf8FixtureMalloc);original = reinterpret_cast<ULONGLONG>(RealMalloc()); }
      else if (std::strcmp(reinterpret_cast<const char*>(name->Name), "free") == 0)
      { replacement = reinterpret_cast<ULONGLONG>(&Utf8FixtureFree);original = reinterpret_cast<ULONGLONG>(RealFree()); }
      if (!replacement) continue;
      if (slots[index].u1.Function != original) std::abort();
      DWORD protection = 0, ignored = 0;
      if (!VirtualProtect(&slots[index].u1.Function, sizeof(ULONGLONG), PAGE_READWRITE, &protection)) std::abort();
      slots[index].u1.Function = replacement;
      if (!VirtualProtect(&slots[index].u1.Function, sizeof(ULONGLONG), protection, &ignored)) std::abort();
      ++patched;
    }
  }
  if (patched != 2) std::abort();
  installed = true;
}
