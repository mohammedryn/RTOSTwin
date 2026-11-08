add_library(rtostwin STATIC
  src/core/lifecycle.c src/core/config.c src/core/stats.c src/core/transfer.c src/core/clock.c)
add_library(RTOSTwin::rtostwin ALIAS rtostwin)
target_include_directories(rtostwin PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>)
target_compile_features(rtostwin PUBLIC c_std_99)
target_compile_options(rtostwin PRIVATE -Wall -Wextra -Werror)

# Same lifecycle symbol names, different ABI: CMake consumers may select one.
set_property(TARGET rtostwin PROPERTY INTERFACE_RTOSTWIN_API modern)
set_property(TARGET rtostwin APPEND PROPERTY COMPATIBLE_INTERFACE_STRING RTOSTWIN_API)

option(RTOSTWIN_BUILD_FREERTOS_ADAPTER "Build the optional versioned FreeRTOS adapter" OFF)
if(RTOSTWIN_BUILD_FREERTOS_ADAPTER)
  add_subdirectory(adapters/freertos)
endif()
