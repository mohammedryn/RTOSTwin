cmake_minimum_required(VERSION 3.24)
project(RTOSTwinMSPM0SPIReceiver LANGUAGES C ASM)

if(NOT CMAKE_CROSSCOMPILING OR
   NOT RTOSTWIN_CPU STREQUAL "cortex-m0plus" OR
   NOT RTOSTWIN_FLOAT_ABI STREQUAL "soft")
  message(FATAL_ERROR "MSPM0 SPI receiver requires cortex-m0plus/soft Arm toolchain")
endif()

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../..")
include("${REPO_ROOT}/cmake/Dependencies.cmake")
rtostwin_require_dependency("${CMSIS_ROOT}" 2b7495b8535bdcb306dac29b9ded4cfb679d7e5c "CMSIS5.9.0")
rtostwin_require_dependency("${MSPM0_SDK_ROOT}" 8939ff5f42beb756ff42bdb2495ba9c0cfc3b8b8 "MSPM0SDK2.05.00.05")
option(RTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT
  "Build a test-only peer that retains frames to exercise READY backpressure" OFF)

add_library(mspm0_receiver_driverlib STATIC
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_common.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_gpio.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_spi.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/dl_uart.c"
  "${MSPM0_SDK_ROOT}/source/ti/driverlib/m0p/sysctl/dl_sysctl_mspm0g1x0x_g3x0x.c")
target_include_directories(mspm0_receiver_driverlib SYSTEM PUBLIC
  "${MSPM0_SDK_ROOT}/source" "${CMSIS_ROOT}/CMSIS/Core/Include")
target_compile_definitions(mspm0_receiver_driverlib PUBLIC __MSPM0G3507__)
target_compile_options(mspm0_receiver_driverlib PRIVATE -Wall -Wextra -Werror)

add_executable(firmware
  board.c main.c "../receiver.c"
  "${REPO_ROOT}/sdk/ports/spi/wire.c"
  "${MSPM0_SDK_ROOT}/source/ti/devices/msp/m0p/startup_system_files/gcc/startup_mspm0g350x_gcc.c")
target_include_directories(firmware PRIVATE
  "${CMAKE_CURRENT_LIST_DIR}/.." "${REPO_ROOT}/sdk/include"
  "${MSPM0_SDK_ROOT}/source" "${CMSIS_ROOT}/CMSIS/Core/Include")
target_compile_definitions(firmware PRIVATE __MSPM0G3507__ RTOSTWIN_SPI_CAPTURE_BYTES=128u)
if(RTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT)
  target_compile_definitions(firmware PRIVATE RTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT=1)
endif()
target_compile_options(firmware PRIVATE -Wall -Wextra -Werror)
target_link_libraries(firmware PRIVATE mspm0_receiver_driverlib)
target_link_options(firmware PRIVATE -nostartfiles --specs=nano.specs --specs=nosys.specs
  "-T${REPO_ROOT}/examples/ti_mspm0g3507/firmware.ld"
  "-Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/firmware.map" -Wl,--build-id=sha1)
set_target_properties(firmware PROPERTIES
  SUFFIX ".elf"
  LINK_DEPENDS "${REPO_ROOT}/examples/ti_mspm0g3507/firmware.ld")

add_custom_command(TARGET firmware POST_BUILD
  COMMAND "${CMAKE_OBJCOPY}" -O binary "$<TARGET_FILE:firmware>" "${CMAKE_CURRENT_BINARY_DIR}/firmware.bin"
  COMMAND "${CMAKE_SIZE}" "$<TARGET_FILE:firmware>")
