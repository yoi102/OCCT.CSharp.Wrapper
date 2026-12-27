#include "Allocator.hxx"
#include <new>
// Same test-only functions in both diagnostic bridges; one common controller
// owns the tracking table, so cross-DLL string reallocations/free stay paired.
// Raw UCRT-compatible pointers permit ordinary unmodified OCCT allocations.
void* operator new(std::size_t size) { return MutableStringAllocator::Allocate(size); }
void* operator new[](std::size_t size) { return MutableStringAllocator::Allocate(size); }
void operator delete(void* pointer) noexcept { MutableStringAllocator::Release(pointer); }
void operator delete[](void* pointer) noexcept { MutableStringAllocator::Release(pointer); }
void operator delete(void* pointer,std::size_t) noexcept { MutableStringAllocator::Release(pointer); }
void operator delete[](void* pointer,std::size_t) noexcept { MutableStringAllocator::Release(pointer); }
