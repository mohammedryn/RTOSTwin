set(RTOSTWIN_SDK_VERSION 0.2.0)
set(RTOSTWIN_RECORD_CAPACITY 16 CACHE STRING "Compiled event slots")
set(RTOSTWIN_OBJECT_CAPACITY 32 CACHE STRING "Compiled object dictionary entries")
set(RTOSTWIN_FRAME_BYTES 128 CACHE STRING "Compiled frame buffer bytes")
set(RTOSTWIN_COMPILED_CATEGORIES 1 CACHE STRING "Compiled category mask")
foreach(setting RTOSTWIN_RECORD_CAPACITY RTOSTWIN_FRAME_BYTES RTOSTWIN_COMPILED_CATEGORIES RTOSTWIN_OBJECT_CAPACITY)
  if(NOT "${${setting}}" MATCHES "^(0x[0-9a-fA-F]+|[0-9]+)$")
    message(FATAL_ERROR "${setting} must be an unsigned integer")
  endif()
  math(EXPR ${setting} "${${setting}}")
endforeach()
if(RTOSTWIN_OBJECT_CAPACITY LESS 1 OR RTOSTWIN_OBJECT_CAPACITY GREATER 32)
  message(FATAL_ERROR "RTOSTWIN_OBJECT_CAPACITY must be between 1 and 32")
endif()
if(RTOSTWIN_RECORD_CAPACITY LESS 1 OR RTOSTWIN_RECORD_CAPACITY GREATER 65535 OR
   RTOSTWIN_FRAME_BYTES LESS 54 OR RTOSTWIN_FRAME_BYTES GREATER 65535 OR
   RTOSTWIN_COMPILED_CATEGORIES LESS 0 OR RTOSTWIN_COMPILED_CATEGORIES GREATER 4294967295)
  message(FATAL_ERROR "SDK capacities/category mask exceed their public field limits")
endif()
set(RTOSTWIN_BUILD_IS_ARM 0)
set(RTOSTWIN_BUILD_HARD_FLOAT 0)
set(RTOSTWIN_PACKAGE_CPU native)
set(RTOSTWIN_PACKAGE_FLOAT_ABI native)
set(RTOSTWIN_PACKAGE_FPU "")
if(DEFINED RTOSTWIN_CPU)
  set(RTOSTWIN_BUILD_IS_ARM 1)
  set(RTOSTWIN_PACKAGE_CPU "${RTOSTWIN_CPU}")
  set(RTOSTWIN_PACKAGE_FLOAT_ABI "${RTOSTWIN_FLOAT_ABI}")
  set(RTOSTWIN_PACKAGE_FPU "${RTOSTWIN_FPU}")
  if(RTOSTWIN_FLOAT_ABI STREQUAL "hard")
    set(RTOSTWIN_BUILD_HARD_FLOAT 1)
  endif()
endif()
configure_file(cmake/build_config.h.in generated/include/rtostwin/build_config.h @ONLY)

include(GNUInstallDirs)
include(CMakePackageConfigHelpers)
# GNU/LLVM ar defaults differ across provisioned platforms. Keep SDK member and
# symbol-index timestamps deterministic without changing application targets.
if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
  set(CMAKE_C_ARCHIVE_CREATE "<CMAKE_AR> qcD <TARGET> <LINK_FLAGS> <OBJECTS>")
  set(CMAKE_C_ARCHIVE_APPEND "<CMAKE_AR> qD <TARGET> <LINK_FLAGS> <OBJECTS>")
  set(CMAKE_C_ARCHIVE_FINISH "<CMAKE_RANLIB> -D <TARGET>")
endif()
add_library(rtostwin STATIC
  src/core/clock32.c src/core/lifecycle.c src/core/config.c src/core/stats.c src/core/transfer.c src/core/clock.c src/core/poll.c
  src/recording/ring.c src/recording/recorder.c
  src/protocol/v2_encoder.c src/protocol/v2_framer.c src/protocol/metadata.c)
target_include_directories(rtostwin PRIVATE src)
add_library(RTOSTwin::rtostwin ALIAS rtostwin)
target_include_directories(rtostwin PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<BUILD_INTERFACE:${CMAKE_CURRENT_BINARY_DIR}/generated/include>
  $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)
target_compile_definitions(rtostwin PUBLIC RTOSTWIN_USE_BUILD_CONFIG=1)
target_compile_features(rtostwin PUBLIC c_std_99)
target_compile_options(rtostwin PRIVATE -Wall -Wextra -Werror)

# Same lifecycle symbol names, different ABI: CMake consumers may select one.
set_property(TARGET rtostwin PROPERTY INTERFACE_RTOSTWIN_API modern)
set_property(TARGET rtostwin APPEND PROPERTY COMPATIBLE_INTERFACE_STRING RTOSTWIN_API)

option(RTOSTWIN_BUILD_FREERTOS_ADAPTER "Build the optional versioned FreeRTOS adapter" OFF)
if(RTOSTWIN_BUILD_FREERTOS_ADAPTER)
  add_subdirectory(adapters/freertos)
endif()
option(RTOSTWIN_BUILD_LEGACY_COMPAT "Build separate application-configured v1 compatibility archive" OFF)
if(RTOSTWIN_BUILD_LEGACY_COMPAT)
  add_subdirectory(compat/v1)
endif()

install(TARGETS rtostwin EXPORT RTOSTwinTargets ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(DIRECTORY include/rtostwin DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/generated/include/rtostwin/build_config.h"
  DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/rtostwin)
configure_package_config_file(cmake/RTOSTwinConfig.cmake.in
  "${CMAKE_CURRENT_BINARY_DIR}/RTOSTwinConfig.cmake"
  INSTALL_DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RTOSTwin)
write_basic_package_version_file("${CMAKE_CURRENT_BINARY_DIR}/RTOSTwinConfigVersion.cmake"
  VERSION ${RTOSTWIN_SDK_VERSION} COMPATIBILITY SameMajorVersion)
install(EXPORT RTOSTwinTargets NAMESPACE RTOSTwin:: DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RTOSTwin)
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/RTOSTwinConfig.cmake"
  "${CMAKE_CURRENT_BINARY_DIR}/RTOSTwinConfigVersion.cmake"
  DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RTOSTwin)
