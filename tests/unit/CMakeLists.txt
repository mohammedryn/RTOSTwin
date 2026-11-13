if(NOT RTOSTWIN_PANIC_CAPTURE)
  add_executable(rtostwin_panic_off test_panic_off.c)
  target_link_libraries(rtostwin_panic_off PRIVATE RTOSTwin::rtostwin)
  target_compile_options(rtostwin_panic_off PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_panic_off COMMAND rtostwin_panic_off)
endif()

add_executable(rtostwin_panic_ring test_panic_ring.c ${PROJECT_SOURCE_DIR}/sdk/src/recording/ring.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic.c ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_validate.c)
target_include_directories(rtostwin_panic_ring PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/src/panic ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_panic_ring PRIVATE RTOSTWIN_HISTORY_TEST_HOOK RTOSTWIN_PANIC_CAPTURE=1 RTOSTWIN_RETAIN_HISTORY=1 RTOSTWIN_RETAIN_HISTORY_CAPACITY=4 RTOSTWIN_PROFILE=2 RTOSTWIN_COMPILED_CATEGORIES=1)
target_compile_options(rtostwin_panic_ring PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_ring COMMAND rtostwin_panic_ring)

add_executable(rtostwin_panic_with_history test_panic_with_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic.c ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_validate.c)
target_include_directories(rtostwin_panic_with_history PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/src/panic ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_panic_with_history PRIVATE RTOSTWIN_PANIC_CAPTURE=1 RTOSTWIN_RETAIN_HISTORY=1 RTOSTWIN_RETAIN_HISTORY_CAPACITY=4 RTOSTWIN_PROFILE=2 RTOSTWIN_COMPILED_CATEGORIES=1)
target_compile_options(rtostwin_panic_with_history PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_with_history COMMAND rtostwin_panic_with_history)

add_executable(rtostwin_panic_history_full test_panic_history_full.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c)
target_include_directories(rtostwin_panic_history_full PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/src/panic ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_panic_history_full PRIVATE RTOSTWIN_HISTORY_TEST_HOOK RTOSTWIN_RETAIN_HISTORY_CAPACITY=8 RTOSTWIN_COMPILED_CATEGORIES=3 RTOSTWIN_PROFILE=2)
target_compile_options(rtostwin_panic_history_full PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_history_full COMMAND rtostwin_panic_history_full)

add_executable(rtostwin_panic_history test_panic_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_history.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c)
target_include_directories(rtostwin_panic_history PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/src/panic ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_panic_history PRIVATE RTOSTWIN_HISTORY_TEST_HOOK RTOSTWIN_RETAIN_HISTORY_CAPACITY=4)
target_compile_options(rtostwin_panic_history PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_history COMMAND rtostwin_panic_history)

add_executable(rtostwin_panic_capture test_panic_capture.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_validate.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c)
target_include_directories(rtostwin_panic_capture PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/panic ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_options(rtostwin_panic_capture PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_capture COMMAND rtostwin_panic_capture)

add_executable(rtostwin_panic_slot test_panic_slot.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_validate.c
  ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_slot.c)
target_compile_definitions(rtostwin_panic_slot PRIVATE RTOSTWIN_PANIC_SLOT_TEST_HOOK)
target_include_directories(rtostwin_panic_slot PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/panic)
target_compile_options(rtostwin_panic_slot PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_panic_slot COMMAND rtostwin_panic_slot)

foreach(panic_suite panic_crc panic_validate)
  add_executable(rtostwin_${panic_suite} test_${panic_suite}.c
    ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_crc.c)
  if(panic_suite STREQUAL "panic_validate")
    target_sources(rtostwin_${panic_suite} PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/panic/panic_validate.c)
  endif()
  target_include_directories(rtostwin_${panic_suite} PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/panic)
  target_compile_options(rtostwin_${panic_suite} PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_${panic_suite} COMMAND rtostwin_${panic_suite})
endforeach()

math(EXPR RTOSTWIN_HEALTH_OFF_TEST "${RTOSTWIN_COMPILED_CATEGORIES} & 16")
if(NOT RTOSTWIN_PROFILE STREQUAL "flight")
  add_executable(rtostwin_flight_off test_flight_off.c)
  target_link_libraries(rtostwin_flight_off PRIVATE RTOSTwin::rtostwin)
  target_compile_options(rtostwin_flight_off PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_flight_off COMMAND rtostwin_flight_off)
endif()
if(NOT RTOSTWIN_HEALTH_OFF_TEST)
  add_executable(rtostwin_health_off test_health_off.c)
  target_link_libraries(rtostwin_health_off PRIVATE RTOSTwin::rtostwin)
  target_compile_options(rtostwin_health_off PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_health_off COMMAND rtostwin_health_off)
endif()
if(RTOSTWIN_PROFILE STREQUAL "disabled")
  add_executable(rtostwin_disabled_profile test_disabled_profile.c)
  target_link_libraries(rtostwin_disabled_profile PRIVATE RTOSTwin::rtostwin)
  target_compile_options(rtostwin_disabled_profile PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_disabled_profile COMMAND rtostwin_disabled_profile)
  return()
endif()

if(RTOSTWIN_PROFILE STREQUAL "flight")
  set(flight_suites flight_boundaries)
  if(RTOSTWIN_RECORD_CAPACITY EQUAL 16)
    list(APPEND flight_suites flight flight_failure)
  endif()
  foreach(suite IN LISTS flight_suites)
    add_executable(rtostwin_${suite} test_${suite}.c fakes/fake_port.c)
    target_link_libraries(rtostwin_${suite} PRIVATE RTOSTwin::rtostwin)
    target_include_directories(rtostwin_${suite} PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
    target_compile_options(rtostwin_${suite} PRIVATE -Wall -Wextra -Werror -UNDEBUG)
    add_test(NAME rtostwin_${suite} COMMAND rtostwin_${suite})
  endforeach()
  return()
endif()

add_executable(rtostwin_config test_config.c)
target_link_libraries(rtostwin_config PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_config PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/core)
target_compile_options(rtostwin_config PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_config COMMAND rtostwin_config)

add_executable(rtostwin_lifecycle test_lifecycle.c fakes/fake_port.c)
target_link_libraries(rtostwin_lifecycle PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_lifecycle PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/core)
target_compile_options(rtostwin_lifecycle PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_lifecycle COMMAND rtostwin_lifecycle)

enable_language(CXX)
add_executable(rtostwin_public_headers test_public_headers.cpp fakes/fake_port.c)
target_link_libraries(rtostwin_public_headers PRIVATE RTOSTwin::rtostwin)
target_compile_options(rtostwin_public_headers PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_public_headers COMMAND rtostwin_public_headers)

add_executable(rtostwin_lock test_lock.c ${PROJECT_SOURCE_DIR}/sdk/ports/cortex_m/lock.c)
target_include_directories(rtostwin_lock PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${CMAKE_CURRENT_SOURCE_DIR}/fakes)
target_compile_definitions(rtostwin_lock PRIVATE RTOSTWIN_CMSIS_HEADER="cmsis_intrinsics.h")
target_compile_options(rtostwin_lock PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_lock COMMAND rtostwin_lock)

add_executable(rtostwin_clock test_clock.c fakes/fake_port.c)
target_link_libraries(rtostwin_clock PRIVATE RTOSTwin::rtostwin)
target_compile_options(rtostwin_clock PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_clock COMMAND rtostwin_clock)

add_executable(rtostwin_timer_port test_timer_port.c ${PROJECT_SOURCE_DIR}/sdk/ports/cortex_m/clock_timer.c)
target_link_libraries(rtostwin_timer_port PRIVATE RTOSTwin::rtostwin)
target_compile_options(rtostwin_timer_port PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_timer_port COMMAND rtostwin_timer_port)

add_executable(rtostwin_dwt_port test_dwt_port.c ${PROJECT_SOURCE_DIR}/sdk/ports/cortex_m/clock_dwt.c)
target_link_libraries(rtostwin_dwt_port PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_dwt_port PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/fakes)
target_compile_definitions(rtostwin_dwt_port PRIVATE RTOSTWIN_DWT_AVAILABLE=1 RTOSTWIN_DEVICE_HEADER="dwt_device.h")
target_compile_options(rtostwin_dwt_port PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_dwt_port COMMAND rtostwin_dwt_port)


add_executable(rtostwin_application_port test_application_port.c ${PROJECT_SOURCE_DIR}/sdk/ports/application/port.c)
target_include_directories(rtostwin_application_port PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/ports/application)
target_compile_definitions(rtostwin_application_port PRIVATE RTOSTWIN_APPLICATION_HEADER="bindings.example.h")
target_compile_options(rtostwin_application_port PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_application_port COMMAND rtostwin_application_port)

add_executable(rtostwin_freertos_adapter test_freertos_adapter.c fakes/fake_port.c
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/adapter.c
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/trace_hooks.c)
target_link_libraries(rtostwin_freertos_adapter PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_freertos_adapter PRIVATE
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src ${PROJECT_SOURCE_DIR}/sdk/src ${CMAKE_CURRENT_SOURCE_DIR}/fakes/freertos)
target_compile_options(rtostwin_freertos_adapter PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_freertos_adapter COMMAND rtostwin_freertos_adapter)

foreach(suite recorder overflow)
  add_executable(rtostwin_${suite} test_${suite}.c fakes/fake_port.c)
  target_link_libraries(rtostwin_${suite} PRIVATE RTOSTwin::rtostwin)
  target_include_directories(rtostwin_${suite} PRIVATE
    ${PROJECT_SOURCE_DIR}/sdk/src/core ${PROJECT_SOURCE_DIR}/sdk/src/recording)
  target_compile_options(rtostwin_${suite} PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_${suite} COMMAND rtostwin_${suite})
endforeach()


add_executable(rtostwin_preemption test_preemption.c)
target_link_libraries(rtostwin_preemption PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_preemption PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/recording)
target_compile_options(rtostwin_preemption PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_preemption COMMAND rtostwin_preemption)

math(EXPR RTOSTWIN_TEST_APPLICATION_CATEGORY "${RTOSTWIN_COMPILED_CATEGORIES} & 1")
# This fixture requires two records per frame, one BUILD chunk and queued old
# records after consuming two; other configurations keep the general tests.
if(RTOSTWIN_TEST_APPLICATION_CATEGORY AND RTOSTWIN_FRAME_BYTES EQUAL 128 AND RTOSTWIN_RECORD_CAPACITY GREATER 2)
add_executable(rtostwin_metadata_steady test_metadata_steady.c fakes/fake_port.c)
target_link_libraries(rtostwin_metadata_steady PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_metadata_steady PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_metadata_steady PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_metadata_steady COMMAND rtostwin_metadata_steady)
endif()

add_executable(rtostwin_v2_protocol test_v2_protocol.c)
target_link_libraries(rtostwin_v2_protocol PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_v2_protocol PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_v2_protocol PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_v2_protocol COMMAND rtostwin_v2_protocol)

add_library(rtostwin_measured_framer OBJECT ${PROJECT_SOURCE_DIR}/sdk/src/protocol/v2_framer.c)
target_include_directories(rtostwin_measured_framer PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_definitions(rtostwin_measured_framer PRIVATE memmove=rtostwin_test_memmove)
target_compile_options(rtostwin_measured_framer PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_executable(rtostwin_v2_in_place test_v2_in_place.c $<TARGET_OBJECTS:rtostwin_measured_framer>)
target_link_libraries(rtostwin_v2_in_place PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_v2_in_place PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_v2_in_place PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_v2_in_place COMMAND rtostwin_v2_in_place)

add_executable(rtostwin_record_epochs test_record_epochs.c fakes/fake_port.c)
target_link_libraries(rtostwin_record_epochs PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_record_epochs PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_record_epochs PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_record_epochs COMMAND rtostwin_record_epochs)

add_executable(rtostwin_frame_builder test_frame_builder.c fakes/fake_port.c)
target_link_libraries(rtostwin_frame_builder PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_frame_builder PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_frame_builder PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_frame_builder COMMAND rtostwin_frame_builder)

add_executable(rtostwin_metadata test_metadata.c fakes/fake_port.c)
target_link_libraries(rtostwin_metadata PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_metadata PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_metadata PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_metadata COMMAND rtostwin_metadata)

add_executable(rtostwin_poll test_poll.c)
target_link_libraries(rtostwin_poll PRIVATE RTOSTwin::rtostwin)
target_compile_options(rtostwin_poll PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_poll COMMAND rtostwin_poll)

add_executable(rtostwin_disabled_macro test_disabled.c fakes/fake_port.c)
target_link_libraries(rtostwin_disabled_macro PRIVATE RTOSTwin::rtostwin)
target_compile_definitions(rtostwin_disabled_macro PRIVATE RTOSTWIN_DISABLE_INSTRUMENTATION=1)
target_compile_options(rtostwin_disabled_macro PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_disabled_macro COMMAND rtostwin_disabled_macro)

math(EXPR RTOSTWIN_TEST_ISR_CATEGORY "${RTOSTWIN_COMPILED_CATEGORIES} & 4")
if(RTOSTWIN_TEST_ISR_CATEGORY)
add_executable(rtostwin_freertos_events test_freertos_events.c fakes/fake_port.c)
target_link_libraries(rtostwin_freertos_events PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_freertos_events PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src/recording ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_freertos_events PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_freertos_events COMMAND rtostwin_freertos_events)
endif()

math(EXPR RTOSTWIN_TEST_MAP_CATEGORY "${RTOSTWIN_COMPILED_CATEGORIES} & 10")
if(RTOSTWIN_TEST_MAP_CATEGORY)
add_executable(rtostwin_freertos_objects test_freertos_objects.c fakes/fake_port.c
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c)
target_link_libraries(rtostwin_freertos_objects PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_freertos_objects PRIVATE
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src ${PROJECT_SOURCE_DIR}/sdk/include
  ${PROJECT_SOURCE_DIR}/sdk/src/core ${PROJECT_BINARY_DIR}/sdk/generated/include)
target_compile_definitions(rtostwin_freertos_objects PRIVATE RTOSTWIN_USE_BUILD_CONFIG=1)
target_compile_options(rtostwin_freertos_objects PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_freertos_objects COMMAND rtostwin_freertos_objects)
endif()

if(RTOSTWIN_TEST_MAP_CATEGORY AND RTOSTWIN_OBJECT_CAPACITY GREATER_EQUAL 10)
add_executable(rtostwin_object_map_provider test_object_map_provider.c fakes/fake_port.c)
target_link_libraries(rtostwin_object_map_provider PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_object_map_provider PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_object_map_provider PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_object_map_provider COMMAND rtostwin_object_map_provider)
endif()

math(EXPR RTOSTWIN_TEST_HOOK_CATEGORIES "${RTOSTWIN_COMPILED_CATEGORIES} & 11")
if(RTOSTWIN_TEST_HOOK_CATEGORIES EQUAL 11 AND RTOSTWIN_OBJECT_CAPACITY GREATER_EQUAL 3)
add_executable(rtostwin_trace_hooks test_trace_hooks.c fakes/fake_port.c
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/trace_hooks.c)
target_link_libraries(rtostwin_trace_hooks PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_trace_hooks PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src
  ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include)
target_compile_options(rtostwin_trace_hooks PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_trace_hooks COMMAND rtostwin_trace_hooks)
endif()

add_executable(rtostwin_object_exhaustion test_object_exhaustion.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c)
target_include_directories(rtostwin_object_exhaustion PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src)
target_compile_definitions(rtostwin_object_exhaustion PRIVATE RTOSTWIN_PROFILE=2 RTOSTWIN_COMPILED_CATEGORIES=2 RTOSTWIN_OBJECT_TOKEN_GENERATION_MAX=2 RTOSTWIN_OBJECT_TRANSACTION_MAX=8)
target_compile_options(rtostwin_object_exhaustion PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_object_exhaustion COMMAND rtostwin_object_exhaustion)

add_executable(rtostwin_object_id_exhaustion test_object_id_exhaustion.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c)
target_include_directories(rtostwin_object_id_exhaustion PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src)
target_compile_definitions(rtostwin_object_id_exhaustion PRIVATE RTOSTWIN_PROFILE=2 RTOSTWIN_COMPILED_CATEGORIES=2 RTOSTWIN_OBJECT_ID_MAX=2)
target_compile_options(rtostwin_object_id_exhaustion PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_object_id_exhaustion COMMAND rtostwin_object_id_exhaustion)

add_executable(rtostwin_pause_exhaustion test_pause_exhaustion.c fakes/fake_port.c)
target_link_libraries(rtostwin_pause_exhaustion PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_pause_exhaustion PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_pause_exhaustion PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_pause_exhaustion COMMAND rtostwin_pause_exhaustion)

add_executable(rtostwin_example_service test_example_service.c fakes/fake_port.c
  ${PROJECT_SOURCE_DIR}/examples/common/application_service.c)
target_link_libraries(rtostwin_example_service PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_example_service PRIVATE ${PROJECT_SOURCE_DIR}/examples/common)
target_compile_options(rtostwin_example_service PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_example_service COMMAND rtostwin_example_service)

add_executable(rtostwin_object_capacity test_object_capacity.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c)
target_include_directories(rtostwin_object_capacity PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src)
target_compile_definitions(rtostwin_object_capacity PRIVATE RTOSTWIN_PROFILE=2 RTOSTWIN_COMPILED_CATEGORIES=2 RTOSTWIN_OBJECT_CAPACITY=2)
target_compile_options(rtostwin_object_capacity PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_object_capacity COMMAND rtostwin_object_capacity)
add_executable(rtostwin_static_worker test_static_worker.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/worker.c)
target_include_directories(rtostwin_static_worker PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include ${CMAKE_CURRENT_SOURCE_DIR}/fakes/freertos)
target_compile_options(rtostwin_static_worker PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_static_worker COMMAND rtostwin_static_worker)
add_executable(rtostwin_static_worker_off test_static_worker_off.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/worker.c)
target_include_directories(rtostwin_static_worker_off PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include ${CMAKE_CURRENT_SOURCE_DIR}/fakes/freertos)
target_compile_definitions(rtostwin_static_worker_off PRIVATE configSUPPORT_STATIC_ALLOCATION=0)
target_compile_options(rtostwin_static_worker_off PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_static_worker_off COMMAND rtostwin_static_worker_off)

add_executable(rtostwin_uplink test_uplink.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/application/uplink.c ${PROJECT_SOURCE_DIR}/sdk/ports/application/port.c)
target_link_libraries(rtostwin_uplink PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_uplink PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/ports/application)
target_compile_definitions(rtostwin_uplink PRIVATE RTOSTWIN_APPLICATION_HEADER="uplink_bindings.example.h")
target_compile_options(rtostwin_uplink PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_uplink COMMAND rtostwin_uplink)

add_executable(rtostwin_uplink_exhaustion test_uplink_exhaustion.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/application/uplink.c)
target_include_directories(rtostwin_uplink_exhaustion PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_uplink_exhaustion PRIVATE RTOSTWIN_UPLINK_TRANSFER_ID_MAX=2)
target_compile_options(rtostwin_uplink_exhaustion PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_uplink_exhaustion COMMAND rtostwin_uplink_exhaustion)

add_executable(rtostwin_rtt test_rtt.c ${PROJECT_SOURCE_DIR}/sdk/ports/rtt/rtt.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/application/port.c)
target_link_libraries(rtostwin_rtt PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_rtt PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src
  ${PROJECT_SOURCE_DIR}/sdk/ports/rtt ${CMAKE_CURRENT_SOURCE_DIR}/fakes/rtt)
target_compile_definitions(rtostwin_rtt PRIVATE RTOSTWIN_APPLICATION_HEADER="rtt_bindings.example.h")
target_compile_options(rtostwin_rtt PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_rtt COMMAND rtostwin_rtt)

add_executable(rtostwin_transport_uart_dma test_transport_uart_dma.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/stm32f4/uart_dma.c)
target_link_libraries(rtostwin_transport_uart_dma PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_transport_uart_dma PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_definitions(rtostwin_transport_uart_dma PRIVATE
  RTOSTWIN_F401_DMA_DEVICE_HEADER="fakes/stm32f4_dma.h"
  RTOSTWIN_F401_DMA_RAM_BEGIN=1 RTOSTWIN_F401_DMA_RAM_END=UINTPTR_MAX)
target_compile_options(rtostwin_transport_uart_dma PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_transport_uart_dma COMMAND rtostwin_transport_uart_dma)

add_executable(rtostwin_transport_stm32f4_spi test_transport_stm32f4_spi.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/stm32f4/spi_irq.c)
target_include_directories(rtostwin_transport_stm32f4_spi PRIVATE
  ${PROJECT_SOURCE_DIR}/sdk/include ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_definitions(rtostwin_transport_stm32f4_spi PRIVATE
  STM32F401xE RTOSTWIN_F401_SPI_DEVICE_HEADER="fakes/stm32f4_spi.h")
target_compile_options(rtostwin_transport_stm32f4_spi PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_transport_stm32f4_spi COMMAND rtostwin_transport_stm32f4_spi)

add_executable(rtostwin_uart_dma_ram test_uart_dma_ram.c ${PROJECT_SOURCE_DIR}/sdk/ports/stm32f4/uart_dma.c)
target_include_directories(rtostwin_uart_dma_ram PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_definitions(rtostwin_uart_dma_ram PRIVATE RTOSTWIN_F401_DMA_DEVICE_HEADER="fakes/stm32f4_dma.h")
target_compile_options(rtostwin_uart_dma_ram PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_uart_dma_ram COMMAND rtostwin_uart_dma_ram)

add_executable(rtostwin_spi_link test_spi_link.c ${PROJECT_SOURCE_DIR}/sdk/ports/spi/wire.c
  ${PROJECT_SOURCE_DIR}/examples/spi_receiver/receiver.c)
target_include_directories(rtostwin_spi_link PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include
  ${PROJECT_SOURCE_DIR}/examples/spi_receiver)
target_compile_options(rtostwin_spi_link PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_spi_link COMMAND rtostwin_spi_link)
add_executable(rtostwin_health_runtime test_health_runtime.c ${PROJECT_SOURCE_DIR}/sdk/src/health/runtime.c)
target_include_directories(rtostwin_health_runtime PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_health_runtime PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_health_runtime COMMAND rtostwin_health_runtime)

add_executable(rtostwin_health_stack test_health_stack.c ${PROJECT_SOURCE_DIR}/sdk/src/health/stack.c)
target_include_directories(rtostwin_health_stack PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
target_compile_options(rtostwin_health_stack PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_health_stack COMMAND rtostwin_health_stack)

math(EXPR RTOSTWIN_TEST_HEALTH_CATEGORY "${RTOSTWIN_COMPILED_CATEGORIES} & 16")
if(RTOSTWIN_TEST_HEALTH_CATEGORY)
  add_executable(rtostwin_health_wire test_health_wire.c fakes/fake_port.c)
  target_link_libraries(rtostwin_health_wire PRIVATE RTOSTwin::rtostwin)
  target_compile_options(rtostwin_health_wire PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_health_wire COMMAND rtostwin_health_wire)
endif()

if(RTOSTWIN_TEST_HEALTH_CATEGORY)
  foreach(suite schedule capture)
    add_executable(rtostwin_health_${suite} test_health_${suite}.c ${PROJECT_SOURCE_DIR}/sdk/src/health/health.c ${PROJECT_SOURCE_DIR}/sdk/src/health/runtime.c)
    target_link_libraries(rtostwin_health_${suite} PRIVATE RTOSTwin::rtostwin)
    target_include_directories(rtostwin_health_${suite} PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src)
    target_compile_options(rtostwin_health_${suite} PRIVATE -Wall -Wextra -Werror -UNDEBUG)
    add_test(NAME rtostwin_health_${suite} COMMAND rtostwin_health_${suite})
  endforeach()
endif()

if(RTOSTWIN_TEST_HEALTH_CATEGORY)
  add_executable(rtostwin_freertos_health test_freertos_health.c
    ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/health.c
    ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c
    ${PROJECT_SOURCE_DIR}/sdk/src/health/stack.c)
  target_include_directories(rtostwin_freertos_health PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/sdk/src
    ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src ${CMAKE_CURRENT_SOURCE_DIR}/fakes/freertos)
  target_compile_definitions(rtostwin_freertos_health PRIVATE RTOSTWIN_PROFILE=3 configGENERATE_RUN_TIME_STATS=1)
  target_compile_options(rtostwin_freertos_health PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_freertos_health COMMAND rtostwin_freertos_health)
endif()

# These suites explicitly exercise application event recording and budgets.
# Health-only profiles select none of that category; their behavior is covered
# by rtostwin_health_wire and the health-only C-to-host integration fixture.
math(EXPR RTOSTWIN_TEST_APPLICATION_CATEGORY "${RTOSTWIN_COMPILED_CATEGORIES} & 1")
if(NOT RTOSTWIN_TEST_APPLICATION_CATEGORY)
  set_tests_properties(rtostwin_recorder rtostwin_overflow rtostwin_preemption
    rtostwin_record_epochs rtostwin_metadata rtostwin_poll rtostwin_example_service
    PROPERTIES DISABLED TRUE)
endif()

if(RTOSTWIN_TEST_HEALTH_CATEGORY)
  add_executable(rtostwin_freertos_health_epoch test_freertos_health_epoch.c fakes/fake_port.c
    ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/health.c ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src/objects.c)
  target_link_libraries(rtostwin_freertos_health_epoch PRIVATE RTOSTwin::rtostwin)
  target_include_directories(rtostwin_freertos_health_epoch PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src
    ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/include ${PROJECT_SOURCE_DIR}/sdk/adapters/freertos/src ${CMAKE_CURRENT_SOURCE_DIR}/fakes/freertos)
  target_compile_definitions(rtostwin_freertos_health_epoch PRIVATE configGENERATE_RUN_TIME_STATS=1)
  target_compile_options(rtostwin_freertos_health_epoch PRIVATE -Wall -Wextra -Werror -UNDEBUG)
  add_test(NAME rtostwin_freertos_health_epoch COMMAND rtostwin_freertos_health_epoch)
endif()
add_executable(rtostwin_spi_controller test_spi_controller.c ${PROJECT_SOURCE_DIR}/sdk/ports/spi/controller.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/spi/wire.c ${PROJECT_SOURCE_DIR}/examples/spi_receiver/receiver.c)
target_include_directories(rtostwin_spi_controller PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include ${PROJECT_SOURCE_DIR}/examples/spi_receiver)
target_compile_options(rtostwin_spi_controller PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_spi_controller COMMAND rtostwin_spi_controller)
add_executable(rtostwin_spi_capture ${PROJECT_SOURCE_DIR}/tests/integration/spi_controller_capture.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/spi/controller.c ${PROJECT_SOURCE_DIR}/sdk/ports/spi/wire.c
  ${PROJECT_SOURCE_DIR}/sdk/ports/application/port.c ${PROJECT_SOURCE_DIR}/examples/spi_receiver/receiver.c)
target_link_libraries(rtostwin_spi_capture PRIVATE RTOSTwin::rtostwin)
target_include_directories(rtostwin_spi_capture PRIVATE ${PROJECT_SOURCE_DIR}/sdk/src ${PROJECT_SOURCE_DIR}/sdk/ports/application ${PROJECT_SOURCE_DIR}/examples/spi_receiver)
target_compile_definitions(rtostwin_spi_capture PRIVATE RTOSTWIN_APPLICATION_HEADER="spi_bindings.example.h")
target_compile_options(rtostwin_spi_capture PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_spi_capture COMMAND rtostwin_spi_capture)
add_executable(rtostwin_spi_exhaustion test_spi_exhaustion.c ${PROJECT_SOURCE_DIR}/sdk/ports/spi/controller.c ${PROJECT_SOURCE_DIR}/sdk/ports/spi/wire.c)
target_include_directories(rtostwin_spi_exhaustion PRIVATE ${PROJECT_SOURCE_DIR}/sdk/include)
target_compile_definitions(rtostwin_spi_exhaustion PRIVATE RTOSTWIN_SPI_TOKEN_MAX=1)
target_compile_options(rtostwin_spi_exhaustion PRIVATE -Wall -Wextra -Werror -UNDEBUG)
add_test(NAME rtostwin_spi_exhaustion COMMAND rtostwin_spi_exhaustion)
