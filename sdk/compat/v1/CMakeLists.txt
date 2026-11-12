if(NOT IS_DIRECTORY "${RTOSTWIN_V1_CONFIG_DIR}" OR NOT RTOSTWIN_V1_INCLUDE_DIRS)
  message(FATAL_ERROR "V1 compatibility requires explicit config, kernel, HAL and device include paths")
endif()
add_library(rtostwin_v1 STATIC rtostwin.c
  core/encoder.c core/framer.c core/measurement.c core/profiler.c
  core/snapshot.c core/transport.c hal/stm32/dwt.c hal/stm32/uart_dma.c)
add_library(RTOSTwin::compat_v1 ALIAS rtostwin_v1)
target_include_directories(rtostwin_v1 PUBLIC include "${RTOSTWIN_V1_CONFIG_DIR}"
  PRIVATE core "${CMAKE_CURRENT_SOURCE_DIR}/../../../protocol/v1" ${RTOSTWIN_V1_INCLUDE_DIRS})
target_compile_features(rtostwin_v1 PUBLIC c_std_99)
target_compile_options(rtostwin_v1 PRIVATE -Wall -Wextra -Werror)
set_property(TARGET rtostwin_v1 PROPERTY INTERFACE_RTOSTWIN_API v1)
set_property(TARGET rtostwin_v1 APPEND PROPERTY COMPATIBLE_INTERFACE_STRING RTOSTWIN_API)
option(RTOSTWIN_V1_OWN_APPLICATION_HOOKS "Opt in to the legacy application's hook definitions" OFF)
if(RTOSTWIN_V1_OWN_APPLICATION_HOOKS)
  target_sources(rtostwin_v1 PRIVATE freertos/hooks.c)
endif()
