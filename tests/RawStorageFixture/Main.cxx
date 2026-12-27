#include <Windows.h>
#include <winnls.h>
#include <stringapiset.h>
#include "BindingRawStorage.hxx"
#include "Allocator.hxx"
#include <gp_Pnt.hxx>
#include <Geom_CartesianPoint.hxx>
#include <Standard_OutOfRange.hxx>
#include <Standard_OutOfMemory.hxx>
#include <array>
#include <fstream>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

using namespace OCCTBinding;
namespace
{
void Require(bool value, const char* message) { if (!value) throw std::runtime_error(message); }
template<class Error, class Action> void Expect(Action action)
{ try { action(); } catch (const Error&) { return; } throw std::runtime_error("Expected raw storage error was not thrown"); }
void Zero()
{
  const auto values = GetRawStorageStatistics();
  Require(values.states == 0 && values.blocks == 0 && values.bytes == 0 && values.placements == 0, "Raw storage or lease leaked");
  Require(MutableStringAllocator::Outstanding() == 0, "Tracked ordinary allocation leaked");
}
struct OperatorCounts { int single = 0, array = 0, freeSingle = 0, freeArray = 0, place = 0, freePlace = 0; } counts;
// No object of this type can be constructed or destroyed. Its raw operators
// delegate to the actual frozen gp_Pnt OCCT allocation functions.
class AbstractAllocation
{
public:
  static void* operator new(std::size_t n) { ++counts.single; return gp_Pnt::operator new(n); }
  static void operator delete(void* p) noexcept { ++counts.freeSingle; gp_Pnt::operator delete(p); }
  static void* operator new[](std::size_t n) { ++counts.array; return gp_Pnt::operator new[](n); }
  static void operator delete[](void* p) noexcept { ++counts.freeArray; gp_Pnt::operator delete[](p); }
  static void* operator new(std::size_t n, void* p) noexcept { ++counts.place; return gp_Pnt::operator new(n, p); }
  static void operator delete(void* p, void* original) noexcept { ++counts.freePlace; gp_Pnt::operator delete(p, original); }
  virtual void NoObject() = 0;
private:
  AbstractAllocation() = delete;
  virtual ~AbstractAllocation() = delete;
};
bool mismatchReleased = false;
void* MismatchingPlacement(std::size_t, void* original) noexcept { return static_cast<unsigned char*>(original) + 1; }
void ReleaseMismatch(void* returned, void* original) noexcept
{ mismatchReleased = static_cast<unsigned char*>(returned) == static_cast<unsigned char*>(original) + 1; }

template<class T> void Behavior(const char* provider)
{
  auto root = StandardRawAllocation<T>::Allocate(32, provider);
  Require(root.Length() == 32 && root.Kind() == RawStorageKind::Single, "Single raw storage shape changed");
  Expect<UninitializedRawStorage>([&] { (void)root.Value(0); });
  // Non-monotonic writes test independent range merging and preserve holes.
  const std::array<std::size_t, 8> order{5, 0, 7, 1, 2, 6, 3, 4};
  for (auto i : order) root.SetValue(i, static_cast<unsigned char>(241 + i));
  for (std::size_t i = 0; i < order.size(); ++i) Require(root.Value(i) == 241 + i, "Initialized bytes changed");
  Expect<UninitializedRawStorage>([&] { (void)root.Value(8); });
  Expect<Standard_OutOfRange>([&] { (void)root.Value((std::numeric_limits<std::size_t>::max)()); });
  Expect<Standard_OutOfRange>([&] { (void)root.Slice(1, (std::numeric_limits<std::size_t>::max)()); });
  Expect<Standard_OutOfRange>([&] { (void)root.Slice(33, 0); });
  auto emptySlice = root.Slice(32, 0); Require(emptySlice.Length() == 0, "Zero length suffix slice lost");
  auto shared = root.Share(); auto sliced = root.Slice(1, 6);
  Require(sliced.Value(0) == 242 && sliced.Value(5) == 247, "Slice offset or extent changed");
  sliced.SetValue(0, 255); Require(root.Value(1) == 255 && shared.Value(1) == 255, "Alias writes are not shared");
  Expect<std::invalid_argument>([&] { shared.ReleaseOwned(provider, RawStorageKind::Single); });
  Expect<std::invalid_argument>([&] { root.ReleaseOwned("wrong-provider", RawStorageKind::Single); });
  Expect<std::invalid_argument>([&] { root.ReleaseOwned(provider, RawStorageKind::Array); });
  Expect<Standard_OutOfRange>([&] { (void)StandardRawAllocation<T>::Place(31, root, 2, provider); });
  auto placed = StandardRawAllocation<T>::Place(4, sliced, 1, provider); auto placedShare = placed.Share();
  Require(placed.Kind() == RawStorageKind::Placement && placed.Value(0) == root.Value(2), "Placement offset changed");
  placed.SetValue(1, 0); Require(root.Value(3) == 0, "Placement did not address the original storage");
  Expect<std::invalid_argument>([&] { placed.ReleasePlacement("wrong-placement-provider"); });
  placed.ReleasePlacement(provider); placed.ReleasePlacement(provider);
  Expect<InvalidatedRawStorage>([&] { (void)placedShare.Length(); });
  Require(root.Value(3) == 0, "Placement cleanup released the owning allocation");
  mismatchReleased = false;
  Expect<std::logic_error>([&] { (void)RawStorage::Place(root, 0, 1, "mismatch", MismatchingPlacement, ReleaseMismatch); });
  Require(mismatchReleased, "Failed placement did not call cleanup with the original address argument");
  root.ReleaseOwned(provider, RawStorageKind::Single); root.ReleaseOwned(provider, RawStorageKind::Single);
  Expect<InvalidatedRawStorage>([&] { (void)root.Length(); });
  Expect<InvalidatedRawStorage>([&] { (void)shared.Value(0); });
  Expect<InvalidatedRawStorage>([&] { (void)sliced.Share(); });
  auto array = StandardRawAllocation<T>::AllocateArray(16, provider);
  array.SetValue(15, 128); Require(array.Value(15) == 128 && array.Kind() == RawStorageKind::Array, "Raw array bytes changed");
  Expect<std::invalid_argument>([&] { array.ReleaseOwned(provider, RawStorageKind::Single); });
  array.ReleaseOwned(provider, RawStorageKind::Array);
  auto zero = StandardRawAllocation<T>::Allocate(0, provider);
  Require(zero.Length() == 0, "Zero allocation extent changed");
  Expect<Standard_OutOfRange>([&] { zero.SetValue(0, 1); });
  auto zeroPlacement = StandardRawAllocation<T>::Place(0, zero, 0, provider);
  Require(zeroPlacement.Length() == 0, "Zero placement extent changed");
}
int Fault(const std::string& mode, int point)
{
  int observed = 0; bool failed = false;
  {
    auto input = StandardRawAllocation<AbstractAllocation>::Allocate(64, "fault-input");
    input.SetValue(0, 7);
    std::optional<RawStorage> result;
    MutableStringAllocator::Arm(point);
    try
    {
      if (mode == "single") result.emplace(StandardRawAllocation<AbstractAllocation>::Allocate(64, "single"));
      else if (mode == "array") result.emplace(StandardRawAllocation<AbstractAllocation>::AllocateArray(64, "array"));
      else if (mode == "placement") result.emplace(StandardRawAllocation<AbstractAllocation>::Place(4, input, 0, "placement"));
      else if (mode == "write-interval") input.SetValue(5, 255);
      else if (mode == "share") result.emplace(input.Share());
      else if (mode == "slice") result.emplace(input.Slice(0, 1));
      else throw std::runtime_error("Unknown native allocation fault mode");
    }
    catch (const std::bad_alloc&) { failed = true; }
    observed = MutableStringAllocator::Calls(); MutableStringAllocator::Arm(0); result.reset();
    Require(input.Length() == 64 && input.Value(0) == 7, "Allocation failure corrupted its input");
    if (mode == "write-interval")
    {
      if (failed) Expect<UninitializedRawStorage>([&] { (void)input.Value(5); });
      else Require(input.Value(5) == 255, "Successful interval write lost its byte");
    }
  }
  Require(point == (std::numeric_limits<int>::max)() ? !failed : failed && observed == point,
          "Allocation failure point was not observed exactly");
  Zero(); return observed;
}
std::string Escape(const std::string& value)
{
  std::string out;
  for (char c : value) { if (c == '\\' || c == '"') out += '\\'; out += c; }
  return out;
}
std::string ModulePath(const wchar_t* name)
{
  wchar_t path[32768]{};
  const DWORD length = GetModuleFileNameW(name ? GetModuleHandleW(name) : nullptr, path, 32768);
  Require(length > 0 && length < 32768, "Loaded TKernel path not available");
  const int bytesNeeded = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path, static_cast<int>(length), nullptr, 0, nullptr, nullptr);
  Require(bytesNeeded > 0, "Loaded path UTF-8 conversion failed");
  std::string text(static_cast<std::size_t>(bytesNeeded), '\0');
  Require(WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path, static_cast<int>(length), text.data(), bytesNeeded, nullptr, nullptr) == bytesNeeded,
          "Loaded path UTF-8 conversion was incomplete");
  return text;
}
}
int main(int argc, char** argv)
{
  if (argc != 2) return 2;
  try
  {
    Zero();
    int faultPoints = 0;
    for (const std::string mode : {"single", "array", "placement", "write-interval", "share", "slice"})
    {
      const int points = Fault(mode, (std::numeric_limits<int>::max)());
      for (int point = 1; point <= points; ++point) for (int repeat = 0; repeat < 10; ++repeat) (void)Fault(mode, point);
      (void)Fault(mode, (std::numeric_limits<int>::max)()); faultPoints += points;
      std::cout << "native-raw-fault=" << mode << ", points=" << points << '\n';
    }
    for (int iteration = 0; iteration < 10000; ++iteration)
    {
      Behavior<gp_Pnt>("gp_Pnt"); Behavior<Geom_CartesianPoint>("Geom_CartesianPoint"); Behavior<AbstractAllocation>("abstract-raw"); Zero();
    }
    // Refuse sizes whose offset arithmetic cannot represent an object extent,
    // and separately force the unmodified OCCT allocator to report real OOM.
    Expect<std::length_error>([] { (void)StandardRawAllocation<gp_Pnt>::Allocate((std::numeric_limits<std::size_t>::max)(), "gp_Pnt"); });
    bool realOom = false;
    try { (void)StandardRawAllocation<gp_Pnt>::Allocate(std::size_t{1} << 60, "gp_Pnt"); }
    catch (const Standard_OutOfMemory&) { realOom = true; }
    catch (const std::bad_alloc&) { realOom = true; }
    Require(realOom, "Original OCCT allocator did not reject impossible virtual extent"); Zero();
    Require(counts.single == counts.freeSingle && counts.array == counts.freeArray && counts.place == counts.freePlace,
            "Raw operator calls and matching cleanup were not paired");
    std::ofstream report(argv[1], std::ios::out | std::ios::trunc);
    Require(report.good(), "Native result path could not be opened");
    report << "{\"status\":\"passed_native_raw_storage_core_only\",\"iterations\":10000,\"fault_modes\":6,\"allocation_points\":"
           << faultPoints << ",\"allocation_failures\":" << faultPoints * 10 << ",\"real_occt_oom\":true,\"loaded_kernel\":\""
           << Escape(ModulePath(L"TKernel.dll")) << "\",\"loaded_allocator\":\"" << Escape(ModulePath(L"OCCT.RawStorageAllocator.Native.dll"))
           << "\",\"loaded_executable\":\"" << Escape(ModulePath(nullptr)) << "\",\"single_calls\":" << counts.single << ",\"single_releases\":" << counts.freeSingle
           << ",\"array_calls\":" << counts.array << ",\"array_releases\":" << counts.freeArray
           << ",\"placement_calls\":" << counts.place << ",\"placement_releases\":" << counts.freePlace
           << ",\"outstanding_states\":0,\"outstanding_blocks\":0,\"outstanding_bytes\":0,\"outstanding_placements\":0} \n";
    report.close(); Require(!report.fail(), "Native result write failed");
    std::cout << "PASS native raw storage core: actual OCCT allocators, no constructed objects, initialized ranges, matching frees and 10000 loops\n";
    return 0;
  }
  catch (const Standard_Failure& error) { std::cerr << "OCCT: " << error.what() << '\n'; return 1; }
  catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
