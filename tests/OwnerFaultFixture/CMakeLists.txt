cmake_minimum_required(VERSION 3.25)
project(OwnerFaultFixture LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
add_library(OCCT.Wrapper.Foundation.Native SHARED
  FixtureAllocator.cxx
  "${OWNER_FAULT_GENERATED}/cpp/Foundation/Foundation_wrap.cxx"
  ../../native/common/BindingOwners.cxx ../../native/common/BindingTrace.cxx)
target_compile_definitions(OCCT.Wrapper.Foundation.Native PRIVATE OCCT_WRAPPER_FOUNDATION_EXPORTS NOMINMAX WIN32_LEAN_AND_MEAN)
target_include_directories(OCCT.Wrapper.Foundation.Native PRIVATE
  "${OWNER_FAULT_OCCT_INCLUDE}" "${CMAKE_CURRENT_SOURCE_DIR}" ../../native/common)
target_link_libraries(OCCT.Wrapper.Foundation.Native PRIVATE "${OWNER_FAULT_TKERNEL}")
if(MSVC)
  target_compile_options(OCCT.Wrapper.Foundation.Native PRIVATE /W4 /EHsc)
endif()
