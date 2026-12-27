#include "Allocator.hxx"
#include <Windows.h>
#include <cstdlib>
#include <new>

namespace
{
SRWLOCK gate=SRWLOCK_INIT;
void* pointers[65536]{};
int outstanding=0;
thread_local int target=0,calls=0;
}
void MutableStringAllocator::Arm(int index) noexcept { target=index; calls=0; }
int MutableStringAllocator::Calls() noexcept { return calls; }
int MutableStringAllocator::Outstanding() noexcept
{
  AcquireSRWLockShared(&gate); const int result=outstanding; ReleaseSRWLockShared(&gate); return result;
}
void* MutableStringAllocator::Allocate(std::size_t size)
{
  const bool track=target>0;
  if(track && ++calls==target) { target=0; throw std::bad_alloc(); }
  void* result=std::malloc(size?size:1);
  if(!result)throw std::bad_alloc();
  if(track)
  {
    AcquireSRWLockExclusive(&gate);
    bool inserted=false;
    for(void*& slot:pointers)if(!slot) { slot=result; ++outstanding; inserted=true; break; }
    ReleaseSRWLockExclusive(&gate);
    if(!inserted)std::abort();
  }
  return result;
}
void MutableStringAllocator::Release(void* pointer) noexcept
{
  if(!pointer)return;
  AcquireSRWLockExclusive(&gate);
  for(void*& slot:pointers)if(slot==pointer) { slot=nullptr; --outstanding; break; }
  ReleaseSRWLockExclusive(&gate);
  std::free(pointer);
}
