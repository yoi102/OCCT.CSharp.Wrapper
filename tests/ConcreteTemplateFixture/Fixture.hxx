#pragma once
#include <NCollection_Vec2.hxx>
#include <NCollection_Vec3.hxx>
#include <NCollection_Vec4.hxx>
#include <Standard_Failure.hxx>
#include <stdexcept>
#include "../../native/common/BindingViews.hxx"
#include "../MutableStringFixture/Allocator.hxx"

class ConcreteTemplateFixture
{
public:
  static NCollection_Vec2<int> CopyInt(const NCollection_Vec2<int>& value) { return value; }
  static NCollection_Vec2<double> CopyDouble(const NCollection_Vec2<double>& value) { return value; }
  static NCollection_Vec3<float> CopyFloat(const NCollection_Vec3<float>& value) { return value; }
  static NCollection_Vec2<float> CopyFloatPair(const NCollection_Vec2<float>& value) { return value; }
  static NCollection_Vec2<short> CopyShortPair(const NCollection_Vec2<short>& value) { return value; }
  static NCollection_Vec2<unsigned int> CopyUIntPair(const NCollection_Vec2<unsigned int>& value) { return value; }
  static NCollection_Vec3<int> CopyInt3(const NCollection_Vec3<int>& value) { return value; }
  static NCollection_Vec3<double> CopyDouble3(const NCollection_Vec3<double>& value) { return value; }
  static NCollection_Vec4<int> CopyInt4(const NCollection_Vec4<int>& value) { return value; }
  static NCollection_Vec4<float> CopyFloat4(const NCollection_Vec4<float>& value) { return value; }
  static NCollection_Vec4<double> CopyDouble4(const NCollection_Vec4<double>& value) { return value; }
  static NCollection_Vec2<bool> CopyBool2(const NCollection_Vec2<bool>& value) { return value; }
  static NCollection_Vec3<bool> CopyBool3(const NCollection_Vec3<bool>& value) { return value; }
  static NCollection_Vec4<bool> CopyBool4(const NCollection_Vec4<bool>& value) { return value; }
  static NCollection_Vec2<unsigned char> CopyByte2(const NCollection_Vec2<unsigned char>& value) { return value; }
  static NCollection_Vec3<unsigned char> CopyByte3(const NCollection_Vec3<unsigned char>& value) { return value; }
  static NCollection_Vec4<unsigned char> CopyByte4(const NCollection_Vec4<unsigned char>& value) { return value; }
  static NCollection_Vec2<unsigned long long> CopyUInt64_2(const NCollection_Vec2<unsigned long long>& value) { return value; }
  static NCollection_Vec3<unsigned long long> CopyUInt64_3(const NCollection_Vec3<unsigned long long>& value) { return value; }
  static NCollection_Vec4<unsigned long long> CopyUInt64_4(const NCollection_Vec4<unsigned long long>& value) { return value; }
  static unsigned long long ViewOwners() { return OCCTBinding::GetViewRegistryStatistics().owners; }
  static unsigned long long ViewAliases() { return OCCTBinding::GetViewRegistryStatistics().aliases; }
  static unsigned long long ViewStates() { return OCCTBinding::GetViewRegistryStatistics().states; }
  static void ArmAllocation(int point) { MutableStringAllocator::Arm(point); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
  static void Throw(int kind)
  {
    if (kind == 1) throw std::bad_alloc();
    if (kind == 2) throw std::runtime_error("concrete template diagnostic failure");
    if (kind == 3) throw Standard_Failure("concrete template OCCT failure");
  }
private:
  ConcreteTemplateFixture() = delete;
};
