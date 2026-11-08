find_package(Git REQUIRED)
function(rtostwin_require_dependency directory expected label)
  if(NOT IS_DIRECTORY "${directory}")
    message(FATAL_ERROR "Provision ${label} and supply its documented directory")
  endif()
  execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${directory}" rev-parse HEAD
    RESULT_VARIABLE result OUTPUT_VARIABLE actual OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(NOT result EQUAL 0 OR NOT actual STREQUAL expected)
    message(FATAL_ERROR "${label} revision mismatch: expected ${expected}, found ${actual}")
  endif()
  execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${directory}" diff --quiet HEAD --
    RESULT_VARIABLE dirty)
  if(NOT dirty EQUAL 0)
    message(FATAL_ERROR "${label} contains tracked edits; reference builds require the pinned source")
  endif()
endfunction()

function(rtostwin_add_reference_kernel port_name)
  rtostwin_require_dependency("${FREERTOS_KERNEL_PATH}"
    dbf70559b27d39c1fdb68dfb9a32140b6a6777a0 "FreeRTOS11.1.0")
  set(FREERTOS_PORT_DIR "${FREERTOS_KERNEL_PATH}/portable/GCC/${port_name}")
  set(FREERTOS_CONFIG_DIR "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../examples/common/freertos")
  add_library(reference_kernel STATIC
    "${FREERTOS_KERNEL_PATH}/tasks.c" "${FREERTOS_KERNEL_PATH}/list.c"
    "${FREERTOS_KERNEL_PATH}/queue.c" "${FREERTOS_PORT_DIR}/port.c")
  if(EXISTS "${FREERTOS_PORT_DIR}/portasm.c")
    target_sources(reference_kernel PRIVATE "${FREERTOS_PORT_DIR}/portasm.c")
  endif()
  target_include_directories(reference_kernel PUBLIC
    "${FREERTOS_KERNEL_PATH}/include" "${FREERTOS_PORT_DIR}" "${FREERTOS_CONFIG_DIR}")
  target_compile_definitions(reference_kernel PUBLIC
    RTOSTWIN_EXAMPLE_CPU_HZ=${RTOSTWIN_EXAMPLE_CPU_HZ} RTOSTWIN_EXAMPLE_PRIO_BITS=${RTOSTWIN_EXAMPLE_PRIO_BITS})
  set(FREERTOS_PORT_DIR "${FREERTOS_PORT_DIR}" PARENT_SCOPE)
  set(FREERTOS_CONFIG_DIR "${FREERTOS_CONFIG_DIR}" PARENT_SCOPE)
endfunction()
