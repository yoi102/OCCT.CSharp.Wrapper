#pragma once
#include <cstddef>
#ifdef MUTABLE_ALLOCATOR_EXPORTS
#define MUTABLE_ALLOC_API __declspec(dllexport)
#else
#define MUTABLE_ALLOC_API __declspec(dllimport)
#endif
namespace MutableStringAllocator
{
MUTABLE_ALLOC_API void* Allocate(std::size_t size);
MUTABLE_ALLOC_API void Release(void* pointer) noexcept;
MUTABLE_ALLOC_API void Arm(int index) noexcept;
MUTABLE_ALLOC_API int Calls() noexcept;
MUTABLE_ALLOC_API int Outstanding() noexcept;
}
