#include "BindingExceptionStorage.hxx"

// One process-wide exclusive lock serializes access to OCCT's shared
// exception message storage. Both backends use a statically initialized
// primitive, so no constructor runs before the first guarded call.
#if defined(_WIN32)
#include <Windows.h>

namespace
{
SRWLOCK exceptionStorageLock = SRWLOCK_INIT;
thread_local unsigned int exceptionStorageDepth = 0;
void LockExceptionStorage() noexcept { AcquireSRWLockExclusive(&exceptionStorageLock); }
void UnlockExceptionStorage() noexcept { ReleaseSRWLockExclusive(&exceptionStorageLock); }
}
#elif defined(__unix__) || defined(__APPLE__)
#include <pthread.h>
#include <cstdlib>

namespace
{
pthread_mutex_t exceptionStorageLock = PTHREAD_MUTEX_INITIALIZER;
thread_local unsigned int exceptionStorageDepth = 0;
void LockExceptionStorage() noexcept
{
  if (pthread_mutex_lock(&exceptionStorageLock) != 0) std::abort();
}
void UnlockExceptionStorage() noexcept
{
  if (pthread_mutex_unlock(&exceptionStorageLock) != 0) std::abort();
}
}
#else
#error Exception storage synchronization has no backend for this platform
#endif

namespace OCCTBinding
{
ExceptionStorageGuard::ExceptionStorageGuard() noexcept
{
  if (exceptionStorageDepth++ == 0) LockExceptionStorage();
}
ExceptionStorageGuard::~ExceptionStorageGuard() noexcept
{
  if (--exceptionStorageDepth == 0) UnlockExceptionStorage();
}
}
