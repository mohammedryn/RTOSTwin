cmake_minimum_required(VERSION 3.24)
project(RTOSTwinMSPM0Reference LANGUAGES C ASM)
if(NOT CMAKE_CROSSCOMPILING OR NOT RTOSTWIN_CPU STREQUAL "cortex-m0plus" OR
   NOT RTOSTWIN_FLOAT_ABI STREQUAL "soft")
  message(FATAL_ERROR "MSPM0 reference requires Arm toolchain, cortex-m0plus/soft")
endif()
set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../..")
include("${REPO_ROOT}/cmake/Dependencies.cmake")
rtostwin_require_dependency("${CMSIS_ROOT}" 2b7495b8535bdcb306dac29b9ded4cfb679d7e5c "CMSIS5.9.0")
rtostwin_require_dependency("${MSPM0_SDK_ROOT}" 8939ff5f42beb756ff42bdb2495ba9c0cfc3b8b8 "MSPM0SDK2.05.00.05")
set(RTOSTWIN_EXAMPLE_CPU_HZ 32000000u)
set(RTOSTWIN_EXAMPLE_PRIO_BITS 2)
rtostwin_add_reference_kernel(ARM_CM0)
set(RTOSTWIN_BUILD_FREERTOS_ADAPTER ON CACHE BOOL "" FORCE)
add_subdirectory("${REPO_ROOT}/sdk" sdk)
target_compile_definitions(rtostwin_freertos PRIVATE
  RTOSTWIN_EXAMPLE_CPU_HZ=32000000u RTOSTWIN_EXAMPLE_PRIO_BITS=2)
add_library(reference_driverlib STATIC
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_common.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_timer.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/m0p/sysctl/dl_sysctl_mspm0g1x0x_g3x0x.c")
target_include_directories(reference_driverlib SYSTEM PUBLIC
  "${MSPM0_SDK_ROOT}/source" "${CMSIS_ROOT}/CMSIS/Core/Include")
target_compile_definitions(reference_driverlib PUBLIC __MSPM0G3507__)
add_executable(firmware board.c ../common/main.c ../common/application_service.c
  "${MSPM0_SDK_ROOT}/source/ti/devices/msp/m0p/startup_system_files/gcc/startup_mspm0g350x_gcc.c"
  "${REPO_ROOT}/sdk/ports/cortex_m/lock.c" "${REPO_ROOT}/sdk/ports/cortex_m/clock_timer.c")
target_link_libraries(firmware PRIVATE RTOSTwin::freertos reference_kernel reference_driverlib)
target_include_directories(firmware PRIVATE ../common)
target_compile_options(firmware PRIVATE -Wall -Wextra -Werror)
target_link_options(firmware PRIVATE -nostartfiles --specs=nano.specs --specs=nosys.specs
  "-T${CMAKE_CURRENT_LIST_DIR}/firmware.ld" "-Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/firmware.map" -Wl,--build-id=sha1)
set_target_properties(firmware PROPERTIES SUFFIX ".elf" LINK_DEPENDS "${CMAKE_CURRENT_LIST_DIR}/firmware.ld")
add_custom_command(TARGET firmware POST_BUILD
  COMMAND "${CMAKE_OBJCOPY}" -O binary $<TARGET_FILE:firmware> "${CMAKE_CURRENT_BINARY_DIR}/firmware.bin"
  COMMAND "${CMAKE_SIZE}" $<TARGET_FILE:firmware>)
