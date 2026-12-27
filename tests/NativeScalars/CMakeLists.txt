cmake_minimum_required(VERSION 3.24)
project(OCCTScalarFixture LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(SCALAR_GENERATED_ROOT "" CACHE PATH "Explicit generated fixture directory")
if(NOT EXISTS "${SCALAR_GENERATED_ROOT}/Scalars_wrap.cxx")
  message(FATAL_ERROR "Generate the scalar fixture with the locked SWIG first.")
endif()
add_library(OCCT.ScalarFixture SHARED "${SCALAR_GENERATED_ROOT}/Scalars_wrap.cxx")
set_target_properties(OCCT.ScalarFixture PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
  LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
