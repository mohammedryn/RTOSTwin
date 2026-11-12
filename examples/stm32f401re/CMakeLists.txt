cmake_minimum_required(VERSION 3.24)
project(RTOSTwinF401Reference LANGUAGES C ASM)
if(NOT CMAKE_CROSSCOMPILING OR NOT RTOSTWIN_CPU STREQUAL "cortex-m4" OR
   NOT RTOSTWIN_FLOAT_ABI STREQUAL "hard" OR NOT RTOSTWIN_FPU STREQUAL "fpv4-sp-d16")
  message(FATAL_ERROR "F401 reference requires the Arm toolchain, cortex-m4/hard/fpv4-sp-d16")
endif()
set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../..")
include("${REPO_ROOT}/cmake/Dependencies.cmake")
rtostwin_require_dependency("${CMSIS_ROOT}" 2b7495b8535bdcb306dac29b9ded4cfb679d7e5c "CMSIS5.9.0")
rtostwin_require_dependency("${STM32_DEVICE_ROOT}" 5f41fb29d22773896c780052bf61e47fc924d524 "STM32 deviceF4v2.6.10")
set(RTOSTWIN_EXAMPLE_CPU_HZ 84000000u)
set(RTOSTWIN_EXAMPLE_PRIO_BITS 4)
set(RTOSTWIN_REFERENCE_TRANSPORT "UART" CACHE STRING "F401 reference transport (UART or SPI)")
set_property(CACHE RTOSTWIN_REFERENCE_TRANSPORT PROPERTY STRINGS UART SPI)
if(NOT RTOSTWIN_REFERENCE_TRANSPORT STREQUAL "UART" AND
   NOT RTOSTWIN_REFERENCE_TRANSPORT STREQUAL "SPI")
  message(FATAL_ERROR "RTOSTWIN_REFERENCE_TRANSPORT must be UART or SPI")
endif()
rtostwin_add_reference_kernel(ARM_CM4F)
set(RTOSTWIN_BUILD_FREERTOS_ADAPTER ON CACHE BOOL "" FORCE)
add_subdirectory("${REPO_ROOT}/sdk" sdk)
target_compile_definitions(rtostwin_freertos PRIVATE
  RTOSTWIN_EXAMPLE_CPU_HZ=84000000u RTOSTWIN_EXAMPLE_PRIO_BITS=4)
add_executable(firmware board.c ../common/main.c ../common/application_service.c
  "${STM32_DEVICE_ROOT}/Source/Templates/gcc/startup_stm32f401xe.s"
  "${STM32_DEVICE_ROOT}/Source/Templates/system_stm32f4xx.c"
  "${REPO_ROOT}/sdk/ports/cortex_m/lock.c" "${REPO_ROOT}/sdk/ports/cortex_m/clock_dwt.c")
if(RTOSTWIN_REFERENCE_TRANSPORT STREQUAL "UART")
  target_sources(firmware PRIVATE "${REPO_ROOT}/sdk/ports/stm32f4/uart_dma.c")
else()
  target_sources(firmware PRIVATE
    "${REPO_ROOT}/sdk/ports/spi/controller.c"
    "${REPO_ROOT}/sdk/ports/spi/wire.c"
    "${REPO_ROOT}/sdk/ports/stm32f4/spi_irq.c")
  target_compile_definitions(firmware PRIVATE RTOSTWIN_REFERENCE_TRANSPORT_SPI=1)
endif()
target_link_libraries(firmware PRIVATE RTOSTwin::freertos reference_kernel)
target_include_directories(firmware PRIVATE ../common "${CMSIS_ROOT}/CMSIS/Core/Include" "${STM32_DEVICE_ROOT}/Include")
target_compile_definitions(firmware PRIVATE STM32F401xE RTOSTWIN_DWT_AVAILABLE=1 RTOSTWIN_DEVICE_HEADER="stm32f4xx.h")
target_compile_options(firmware PRIVATE -Wall -Wextra -Werror)
target_link_options(firmware PRIVATE -nostartfiles --specs=nano.specs --specs=nosys.specs
  "-T${CMAKE_CURRENT_LIST_DIR}/firmware.ld" "-Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/firmware.map" -Wl,--build-id=sha1)
set_target_properties(firmware PROPERTIES SUFFIX ".elf" LINK_DEPENDS "${CMAKE_CURRENT_LIST_DIR}/firmware.ld")
add_custom_command(TARGET firmware POST_BUILD
  COMMAND "${CMAKE_OBJCOPY}" -O binary $<TARGET_FILE:firmware> "${CMAKE_CURRENT_BINARY_DIR}/firmware.bin"
  COMMAND "${CMAKE_SIZE}" $<TARGET_FILE:firmware>)
