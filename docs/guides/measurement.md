# Linked resources and allocation evidence

Use two complete, unstripped bare-metal ELF executables: the same application
with instrumentation enabled and the matching disabled baseline. Keep target,
compiler, linker script, optimization/LTO, libraries, application workload and
configuration pinned. Preserve exact commands, build manifests and input hashes.
No historical byte count is inherited by a new build.

```powershell
python tools/measure_resources.py build/enabled.elf --baseline build/disabled.elf
python tools/measure_resources.py build/enabled.elf --baseline build/disabled.elf --map build/enabled.map --baseline-map build/disabled.map
```

The Python API is `measure_resources(elf_path, baseline_elf_path, ...)` and returns
a `ResourceReport`. The JSON contains complete linked totals, baseline totals and
signed differences, plus SHA-256 provenance. Missing/corrupt ELF, a relocatable
object, an incompatible baseline or ambiguous load mapping fails instead of
producing a zero-cost report. Python 3.10+ and the standard library are sufficient;
measurement does not run binutils or download tools.

## Accounting contract

This report targets bare-metal flash-load/SRAM-execution linker layouts.
`flash_bytes` counts the union of PT_LOAD physical-address file ranges, including
initialized RAM load bytes and segment padding. `allocated_section_load_bytes`
and `load_segment_padding_bytes` expose the division. It excludes ELF data that
is not loaded. It does not claim flash erase-page consumption or account for gaps
between separate load segments that a particular binary flasher might fill.

Writable allocated sections, allocated NOBITS sections and sections copied from
a different load address consume runtime RAM. Their PT_LOAD memory spans include
reserved linker gaps; `ram_segment_padding_bytes` makes these visible. Static RAM
includes initialized data, zeroed/NOBITS storage and reserved segment padding.
`.noinit` and `.noinit.*` are reported as retained RAM separately;
`static_and_retained_ram_bytes` includes both. Allocated linker stack/heap
reservations count even if unused. Debug and comment sections do not count.
Compiler padding within output sections is included.

Verify these conventions against the board linker script and startup code.
A `.noinit` name does not prove reset retention or correct initialization.
An SRAM-only loader, read-only RAM with identical VMA/LMA, alternate retention
section names, TLS/per-thread replicas, overlays or nonstandard ELF layouts need
a reviewed target-specific interpretation. Extended ELF section indices and
stripped/sectionless executables are rejected by this parser. Nonallocated
linker symbol reservations without sections/segments cannot be inferred.

`incremental_caller_stack_bytes` and `unlinked_rtos_ram_bytes` default to JSON
`null`: unknown costs. Supply measurements explicitly with
`--caller-stack-bytes N` and `--unlinked-rtos-ram-bytes N`. The latter is only extra
RTOS storage absent from the linked spans, so do not re-add a statically linked
task stack/control block. These fields are recorded separately and do not turn
an unknown workload into a total RAM claim. Record the workload, stack watermark
or instrumentation method, startup allocations, added RTOS features and their
measurement coverage alongside the report.

## Object attribution and shared drivers

GNU ld maps are optional, paired enabled/baseline attribution evidence. Complete
linked totals always come from ELF. The selected-object report covers only
recognized input-section/COMMON rows within allocated ELF output sections.
Discarded inputs and verified nonallocated debug/comment rows are excluded.
Duplicate rows use exact section/address/object identity; two real allocations
at distinct addresses remain distinct. Missing map pairs, unsupported map syntax
or allocations outside ELF coverage fail. Preserve maps from the exact same link
as their ELF; address containment alone cannot prove their build provenance.

Default object stems cover portable `lifecycle`, `config`, `transfer`, and legacy
`rtostwin`, `measurement`, `snapshot`, `encoder`, `framer`, `transport`, `profiler`,
`hooks`, `dwt`, `uart_dma`. Both `name.o`, `name.c.obj` and archive-member forms are
recognized. Select additional or renamed objects with repeated `--object` flags;
this replaces the default list. The report lists actual matched paths and
unmatched selectors. Stems can match multiple paths, so review those paths for
same-name application objects. Application `main.o` is not assumed SDK storage.

```powershell
python tools/measure_resources.py build/enabled.elf --baseline build/disabled.elf --map build/enabled.map --baseline-map build/disabled.map --object lifecycle --object config --object transfer --object shared_uart
```

Shared UART/DMA drivers, newly required runtime/library code and changes to the
application can contribute to the complete image delta. Include selected shared
driver stems for attribution, and explain their enabled/baseline changes. A
selected SDK object total is not the application differential; linker padding
also remains outside selected input-object ownership.

## Allocation evidence scopes

```powershell
python tools/audit_allocations.py --source-only
python tools/audit_allocations.py --elf build/enabled.elf
python tools/audit_allocations.py --compatibility-v1 --source-only
python tools/audit_allocations.py --source sdk/src/core/lifecycle.c --source sdk/src/core/transfer.c --elf build/enabled.elf
```

`audit_allocations(source_paths, elf_path, ...)` reports three separate evidence
categories. Default CLI modern source coverage enumerates direct `.c` files in
`sdk/src/core`, `sdk/ports/cortex_m` and `sdk/ports/application`. It reports exact
files/hashes, missing/empty roots and allocation identifiers; it excludes
compatibility, tests, examples, archives and third-party subtrees. Extend this
supported-root list when adding modules, or pass every intended `--source`.
The explicit `--compatibility-v1` list includes the real legacy `rtostwin.c`
lifecycle, all core modules, hooks and STM32 glue.

- Source evidence strips C comments, strings and character literals before
  finding allocation call-like identifiers. It is conservative: declarations,
  macro definitions and inactive preprocessor branches can be findings. It does
  not preprocess, follow aliases/function pointers, scan implicit dependencies
  or prove a call graph. Extra allocation identifiers can be selected with
  repeated `--allocation-name` flags, which replace the default list.
- ELF evidence scans undefined allocation names from an unstripped `.symtab`
  (and dynamic symbols when present). Missing ELF in full mode is an error.
  Resolved/static allocation functions, linked wrappers and indirect calls can
  disappear from undefined symbols; an empty list is not linked no-allocation
  proof. Report selected identifiers and investigate library/startup paths.
- Runtime-interposition evidence is always `not-run` here. An instrumented
  executable, validated allocator wrappers, exercised startup/hot/drain/error
  paths and a recorded workload are separate evidence. A clean source scan or
  undefined-symbol scan does not imply runtime zero allocation.

Exit 0 means no findings within the stated scan scope. Exit 1 reports source or
undefined allocation findings. Exit 2 is invalid input or incomplete supported
source-root coverage. Default identifiers include libc allocation/free calls and
allocating FreeRTOS constructors. The compatibility lifecycle calls `xTaskCreate`
at startup; the default compatibility audit therefore returns 1. A narrower
hot-path source scan must not hide that startup cost in a total RAM claim.

The STM32 wrappers delegate to these Python tools. `measure_agent_size.ps1`
retains the `-MapFile` argument and adds required `-ElfFile` and
`-BaselineElfFile`; optional attribution also requires `-BaselineMapFile`.
`no_malloc_audit.ps1` retains its historical no-argument source-only v1 scope,
now explicitly labeled in JSON, and supports `-Source`, `-ElfFile`,
`-AllocationName` and `-SourceOnly`. Both propagate Python exit status.

## Verification and limits

Run `python -m pytest tests/cli/test_resource_tools.py -q`. Exact synthetic linked
ELF/map fixtures check known bytes, `.noinit`, duplicate/distinct rows, linker
padding, source scope and missing evidence. If `ARM_NONE_EABI_GCC` names an Arm
cross compiler (or it is on PATH), the suite additionally compiles/links a tiny
Cortex-M fixture and checks its RAM layout against independent GNU objdump
VMA/LMA output. This uses the configured toolchain without downloads. The initial
validation used Arm GNU Toolchain 13.3.Rel1, GCC 13.3.1 20240614.

These are tooling and linked-fixture results. They do not establish a board's
footprint, CPU overhead, caller stack, timing, RTOS startup cost, runtime
zero-allocation or hardware behavior. Preserve new application measurements as
new evidence and retain historical evidence unchanged.
