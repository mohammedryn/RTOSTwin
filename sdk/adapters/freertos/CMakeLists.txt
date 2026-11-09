foreach(required FREERTOS_KERNEL_PATH FREERTOS_PORT_DIR FREERTOS_CONFIG_DIR)
  if(NOT IS_DIRECTORY "${${required}}")
    message(FATAL_ERROR "${required} must name a provisioned reference dependency/configuration directory")
  endif()
endforeach()
add_library(rtostwin_freertos STATIC src/adapter.c src/trace_hooks.c)
math(EXPR RTOSTWIN_FREERTOS_REGISTRY_CATEGORIES "${RTOSTWIN_COMPILED_CATEGORIES} & 10")
if(RTOSTWIN_FREERTOS_REGISTRY_CATEGORIES)
  target_sources(rtostwin_freertos PRIVATE src/objects.c)
endif()
add_library(RTOSTwin::freertos ALIAS rtostwin_freertos)
target_link_libraries(rtostwin_freertos PUBLIC RTOSTwin::rtostwin)
target_include_directories(rtostwin_freertos PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
target_include_directories(rtostwin_freertos PRIVATE
  "${CMAKE_CURRENT_SOURCE_DIR}/../../src"
  "${FREERTOS_KERNEL_PATH}/include" "${FREERTOS_PORT_DIR}" "${FREERTOS_CONFIG_DIR}")
target_compile_options(rtostwin_freertos PRIVATE -Wall -Wextra -Werror)
set_target_properties(rtostwin_freertos PROPERTIES EXPORT_NAME freertos)
install(TARGETS rtostwin_freertos EXPORT RTOSTwinTargets ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(FILES include/rtostwin_freertos.h include/rtostwin_freertos_trace.h DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
