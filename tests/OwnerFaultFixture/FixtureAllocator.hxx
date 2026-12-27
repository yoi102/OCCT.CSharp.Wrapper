#pragma once
#include <cstddef>
namespace FixtureAllocator
{
void Arm(std::size_t allocation) noexcept;
void BeforeRegistry() noexcept;
std::size_t Calls() noexcept;
}
