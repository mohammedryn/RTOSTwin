cmake_minimum_required(VERSION 3.24)
project(RTOSTwinRTTConsumer C)
add_subdirectory("${RTOSTWIN_SOURCE_DIR}/sdk" sdk)
add_executable(consumer consumer.c "${SEGGER_RTT_PATH}/RTT/SEGGER_RTT.c"
  "${RTOSTWIN_SOURCE_DIR}/sdk/ports/rtt/rtt.c"
  "${RTOSTWIN_SOURCE_DIR}/sdk/ports/application/port.c")
target_link_libraries(consumer PRIVATE RTOSTwin::rtostwin)
target_include_directories(consumer PRIVATE "${SEGGER_RTT_PATH}/RTT" "${SEGGER_RTT_PATH}/Config"
  "${RTOSTWIN_SOURCE_DIR}/sdk/src" "${RTOSTWIN_SOURCE_DIR}/sdk/ports/rtt")
target_compile_definitions(consumer PRIVATE RTT_USE_ASM=0
  RTOSTWIN_APPLICATION_HEADER="rtt_bindings.example.h")
if(CMAKE_CROSSCOMPILING)
  target_link_options(consumer PRIVATE -nostartfiles --specs=nosys.specs -Wl,-e,main)
endif()
