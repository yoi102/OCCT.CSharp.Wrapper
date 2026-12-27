# Diagnostic inputs for the real product configure_bridge function.
add_library(OCCT.Wrapper.HeaderWnt.Native SHARED "${CMAKE_CURRENT_LIST_DIR}/Wnt.cxx")
configure_bridge(OCCT.Wrapper.HeaderWnt.Native)
target_include_directories(OCCT.Wrapper.HeaderWnt.Native PRIVATE ${HEADER_CONTEXT_INCLUDE_DIRS})
add_library(OCCT.Wrapper.HeaderOpenGl.Native SHARED "${CMAKE_CURRENT_LIST_DIR}/OpenGl.cxx")
configure_bridge(OCCT.Wrapper.HeaderOpenGl.Native)
target_include_directories(OCCT.Wrapper.HeaderOpenGl.Native PRIVATE ${HEADER_CONTEXT_INCLUDE_DIRS})
