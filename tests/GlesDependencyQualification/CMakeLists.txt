cmake_minimum_required(VERSION 3.25)
project(GlesDependencyQualification LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_executable(GlesDependencyQualification main.cxx)
target_compile_definitions(GlesDependencyQualification PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN=)
target_compile_options(GlesDependencyQualification PRIVATE /EHsc /W4)
target_include_directories(GlesDependencyQualification PRIVATE
  "${DEPENDENCY_GLES}/include" "${DEPENDENCY_GLES}/include/angle"
  "${DEPENDENCY_ZLIB}/include" "${DEPENDENCY_TCL}/include")
target_link_libraries(GlesDependencyQualification PRIVATE
  "${DEPENDENCY_GLES}/lib/libEGL.lib" "${DEPENDENCY_GLES}/lib/libGLESv2.lib"
  "${DEPENDENCY_ZLIB}/lib/zlib.lib" "${DEPENDENCY_TCL}/lib/tcl86t.lib" Psapi)
