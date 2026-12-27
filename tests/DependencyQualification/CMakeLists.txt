cmake_minimum_required(VERSION 3.25)
project(DependencyQualification LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
find_package(VTK 9.3 REQUIRED COMPONENTS CommonCore CommonDataModel RenderingCore RenderingOpenGL2)
add_executable(DependencyQualification main.cxx)
target_compile_definitions(DependencyQualification PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN)
target_include_directories(DependencyQualification PRIVATE
  "${DEPENDENCY_TCL}/include" "${DEPENDENCY_TK}/include" "${DEPENDENCY_FREETYPE}/include/freetype2")
target_link_libraries(DependencyQualification PRIVATE
  "${DEPENDENCY_TCL}/lib/tcl86t.lib" "${DEPENDENCY_TK}/lib/tk86t.lib"
  "${DEPENDENCY_FREETYPE}/lib/freetype.lib" Psapi
  VTK::CommonCore VTK::CommonDataModel VTK::RenderingCore VTK::RenderingOpenGL2)
vtk_module_autoinit(TARGETS DependencyQualification MODULES ${VTK_LIBRARIES})
