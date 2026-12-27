#pragma once
namespace FixtureAllocator
{
void Install() noexcept;
int AnsiCodePage() noexcept;
void ArmNew(int target) noexcept;
void ArmMalloc(int target) noexcept;
int NewCalls() noexcept;
int MallocCalls() noexcept;
int TrackedNewLive() noexcept;
int MallocLive() noexcept;
}
