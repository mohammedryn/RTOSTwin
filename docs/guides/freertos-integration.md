# FreeRTOS integration

The optional `RTOSTwin::freertos` adapter is compiled against the application's
actual FreeRTOS headers, port and configuration. The initial reviewed reference
is **V11.1.0**, single-core, with `configUSE_TRACE_FACILITY=1`. Other versions,
disabled trace facility or SMP fail with an explicit compile diagnostic.
This narrow declaration is expanded only after testing additional combinations.
Public SDK/adapter headers expose no kernel or vendor types.

Build the core normally. To enable the adapter, set
`RTOSTWIN_BUILD_FREERTOS_ADAPTER=ON` and provision `FREERTOS_KERNEL_PATH`,
`FREERTOS_PORT_DIR` and `FREERTOS_CONFIG_DIR`. CMake does not fetch dependencies.
Initialize the application-owned clock/transport, call SDK init, announce the
actual clock frequency, then call `rtostwin_freertos_attach` before starting
recording. Attach validates the kernel configuration and SDK lifecycle. In scheduler or
synchronization builds it also initializes the bounded dictionary and registers
its snapshot provider. Attachment alone does not enable kernel trace macros.

The SDK defines neither `vApplicationIdleHook` nor
`vApplicationStackOverflowHook`. Existing application implementations retain those
names and behavior. Native link tests include both application hooks to guard
against accidental takeover. When optional SDK health/worker/event hooks are
selected, explicitly call or compose the relevant SDK hook in the application's
existing hook and preserve the application's handling order. Never define a
second application hook with the same symbol or silently replace a trace macro.

The portable core needs no kernel task or allocation. Reference applications may
have their own statically allocated tasks. Legacy v1 is a separate integration:
its runtime sampling flags and dynamically created telemetry task remain visible
in the legacy guide and allocation report. Do not link both lifecycle ABIs.

Reference dependency: [FreeRTOS-Kernel V11.1.0](https://github.com/FreeRTOS/FreeRTOS-Kernel/tree/V11.1.0),
peeled commit `dbf70559b27d39c1fdb68dfb9a32140b6a6777a0`, MIT license.
Native fake-header tests exercise diagnostics/lifecycle only; real reference
header and firmware builds are recorded separately in the progress report.


## Opt-in trace bindings

The reviewed subset is FreeRTOS 11.1.0 single-core. Before creating instrumented
kernel objects, call init, attach and start. Reserve the task `uxTaskNumber` and
queue `uxQueueNumber` fields exclusively for this adapter; the application must
not also use them for another tracer. `uxTCBNumber` remains kernel-owned. An
application must explicitly include `rtostwin_freertos_trace.h` from its
FreeRTOSConfig, define `RTOSTWIN_FREERTOS_TRACE_ENABLE`, set
`INCLUDE_xTaskGetCurrentTaskHandle=1`, and provide a context predicate
`RTOSTWIN_FREERTOS_IN_ISR()` that is safe in ordinary maskable interrupts.
Queue sets are not supported when synchronization hooks are enabled. Compile
both the kernel sources and adapter with the same SDK generated build config
and category mask. Disabled-category helper macros are no-ops. Task create/delete
bindings remain active in synchronization-only builds because resource events
need task identities; scheduler state bindings are disabled. Explicitly compose existing trace macros: these
helpers never redefine or silently replace them. For example, if no other tracer
owns the macros, bind the following names to the corresponding helpers:

```c
#define traceTASK_CREATE(t) RTOSTWIN_TRACE_TASK_CREATE(t)
#define traceTASK_DELETE(t) RTOSTWIN_TRACE_TASK_DELETE(t)
#define traceTASK_SWITCHED_IN() RTOSTWIN_TRACE_TASK_SWITCHED_IN()
#define traceMOVED_TASK_TO_READY_STATE(t) RTOSTWIN_TRACE_TASK_READY(t)
#define traceTASK_DELAY() RTOSTWIN_TRACE_TASK_DELAY()
#define traceTASK_DELAY_UNTIL(t) RTOSTWIN_TRACE_TASK_DELAY()
#define traceQUEUE_CREATE(q) RTOSTWIN_TRACE_QUEUE_CREATE(q)
#define traceQUEUE_DELETE(q) RTOSTWIN_TRACE_QUEUE_DELETE(q)
#define traceQUEUE_SEND(q) RTOSTWIN_TRACE_QUEUE_SEND(q)
#define traceQUEUE_RECEIVE(q) RTOSTWIN_TRACE_QUEUE_RECEIVE(q)
#define traceENTER_xQueueSemaphoreTake(q,t) RTOSTWIN_TRACE_MUTEX_REQUEST(((Queue_t *)(q)))
#define traceBLOCKING_ON_QUEUE_RECEIVE(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
#define traceBLOCKING_ON_QUEUE_SEND(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
#define traceBLOCKING_ON_QUEUE_PEEK(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
```

The task create hook writes its own token to `uxTaskNumber`, not the kernel
`uxTCBNumber`. Queue creation assigns `uxQueueNumber` without first reading its
uninitialized value. Create/delete and switch events cover traced task lifetimes;
delay and the three queue-block sites report observed blocking; moved-to-ready
reports ready, including ISR context. A READY for a running task is idempotent.
Normal queues and nonrecursive mutex request/acquire/release in task context are
covered; the mutex's initial kernel give is suppressed. Queue ISR operations,
queue sets, recursive mutex operations, semaphores, task suspension/resumption,
notification and event-group blocking and other kernel families are unsupported.
An unobserved switch-out is not interpreted as blocking or readiness. Resource
operations without a known identity report recorder loss; they do not manufacture
an identity. Names are currently empty and displayed as unknown.

The registry has 32 slots. Registration and lookup use a free list and indexed
versioned tokens, with no allocation, scan, name copy, formatting or transport in
hooks. Each object lifetime gets a new ID, and slots retire before token generation
wrap. When the map transaction counter is exhausted, deletion still proceeds but
the dictionary fails closed until a new capture. Snapshotting copies one fixed
entry per saved-mask critical section and checks the version afterward; mutation
returns BUSY for later retry. The full-category core reserves two 386-byte map
buffers; app-only builds do not compile them. Snapshot work and optional names
belong outside hooks. The source and profile footprint require target measurement.

A new SDK init invalidates existing object bindings while preserving slot token
generations so stale fields cannot alias new objects. Existing live tasks and
resources must be rebound explicitly before events can be attributed, under
application-controlled kernel exclusion. Until then their events are marked lost.
After attach and before start, call `rtostwin_trace_rebind(kind)` once per
live supported object and write the returned nonzero token with FreeRTOS
`vTaskSetTaskNumber` or `vQueueSetQueueNumber`. Kinds are task=1, queue=2 and
nonrecursive mutex=3. A zero return means the object is unbound. Applications
must ensure each live object is rebound exactly once; no bulk enumeration is
provided. The saved-mask port
contract applies to ordinary task/ISR contexts only; fault and NMI are excluded.
Refer to [ISR event integration](../design/isr-events.md) for nesting limits.
Hardware timing and stack measurements remain separate gates.

## Optional static service worker

Set `RTOSTWIN_STATIC_WORKER=ON` together with the trace or health profile and the FreeRTOS
adapter to compile this opt-in feature. In CLI configuration use
`[sdk] static_worker = 1` with `[rtos] kind = "freertos"`. Selection creates no
task; call `rtostwin_freertos_worker_start` explicitly from task context after
kernel/port setup. The SDK does not start it from init, start or record.

Include `rtostwin_freertos_worker.h` after making the pinned FreeRTOS headers and
application configuration available. Initialize `rtostwin_worker_config_t` with
`RTOSTWIN_WORKER_CONFIG_INIT`, then provide a `StaticTask_t`, a `StackType_t`
array and its depth in elements, at least `configMINIMAL_STACK_SIZE`, priority
below `configMAX_PRIORITIES`, nonzero period in ticks and a positive poll record
budget. The config object itself may be temporary; task and stack buffers remain exclusively owned by the worker for
the remaining system lifetime. The worker is a singleton and there is no worker
deletion or restart API. SDK stop and reinit do not delete it: it continues to
call the same bounded poll, allowing stopped READY data to drain. Reinitialization
may return BUSY while any poll or transfer is active. Do not externally delete or
reuse its task or stack storage; restart the system to reclaim them.

The configured floor is the FreeRTOS idle-task minimum, not a universal proof
that a particular port's initial context or this worker's runtime call depth fits.
Provide a valid FreeRTOS port configuration, size the worker stack for its actual
workload, and measure its runtime high-water mark on the target.

A failed task creation returns NOT_READY and allows retry. Repeated or concurrent
starts return BUSY. Static allocation disabled returns UNSUPPORTED without dynamic
fallback. Each iteration polls once and delays its own task by the specified ticks,
including when poll returns BUSY, FULL or UNSUPPORTED. Relative delay avoids
catch-up spinning. Priority is exactly the caller's choice; higher priorities can
interfere with application scheduling and sampling rate never changes priority.
`INCLUDE_vTaskDelay` and `configSUPPORT_STATIC_ALLOCATION` must be enabled for an
operational worker. No heap, default stack or implicit task is provided.

The linked cost includes the worker control data and the caller's `StaticTask_t`
and stack array; their sizes depend on FreeRTOS configuration and ABI. Compiler
frames, declared stack allocation and static storage are not runtime stack usage or
measured MCU overhead. Hardware timing and stack measurements remain separate gates.

## Health provider and static stack ranges

With category bit 16, task create/delete hooks maintain identity lifetimes without
emitting scheduler events. The application owns the trace-number fields and must
bind the same hooks as described above. Call `rtostwin_freertos_attach`, then
`rtostwin_freertos_health_init`, register each known live task with its handle and
trace token, and supply `rtostwin_freertos_health_source()` in the generic health
configuration. Registration validates the token against the live task; the
application must serialize registration with deletion. Hooks themselves do not
scan or copy names, access stacks, enumerate tasks or send data.

When runtime stats are enabled, known handles are checked against the registry and
the pinned kernel's `ulTaskGetRunTimeCounter` is read under one short saved-mask
critical section per task. Registry and registration versions are checked around
the snapshot. The application supplies a total counter reader, maximum rate,
width and skew allowance. Update the epoch with
`rtostwin_freertos_health_counter_epoch` atomically with a counter reset, using
application-controlled exclusion so no sample can straddle the reset. The
adapter does not infer resets. With runtime stats disabled it reports runtime and
CPU unknown. The total reader runs outside SDK masks; it and any application
traceENTER/traceRETURN macros must remain bounded. The pinned FreeRTOS kernel
commits task runtime at switch-out, so the currently running task, including the
idle task, can lag. ISR time is attributed according to the kernel's task-counter
accounting; no ISR-exclusive or physical utilization is inferred.

Optional stack ranges are explicitly registered static storage, low address
first, in 32-bit FreeRTOS words using the configured fill pattern. The caller must
keep the entire range allocated even after task deletion until sampling is
quiescent. Each step reads at most 64 words outside the SDK mask and validates
identity, registry version and health context before and after. An incomplete
scan restarts after an epoch, pause or other health-context invalidation. A dynamic
stack without a lifetime pin is
unsupported; register no range for it. The result is an observed fill-pattern
prefix, potentially spanning multiple polls and concurrent stack activity; it is
not exact instantaneous use or proof against overflow. Unsupported or incomplete
fields remain unknown, and high-water values are not manufactured from handles.

All source, registry and candidate arrays are fixed at object capacity; the
immutable health body is `24 + 16 * capacity` bytes. The adapter retains known
handle/token/range records and scan state; application stacks and source context
are caller-owned, and the optional worker adds its separately supplied task and
stack storage. No retained panic storage is introduced. Compiler frame sizes,
linked storage and hardware high-water/timing require separate measurement.
