# Building and consuming the SDK

Use CMake3.24+, Ninja and the [pinned dependencies](dependencies.md). Normal
builds are offline after provisioning. Native checks use `host-debug`; actual
reference firmware commands are in the [F401](../../examples/stm32f401re/README.md)
and [MSPM0](../../examples/ti_mspm0g3507/README.md) guides.

For a native SDK package:

```text
cmake -S . -B "build/sdk build" -G Ninja -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=MinSizeRel -DRTOSTWIN_RECORD_CAPACITY=16 -DRTOSTWIN_FRAME_BYTES=128
cmake --build "build/sdk build"
cmake --install "build/sdk build" --prefix "build/sdk install"
```

The install contains the archive, public headers, matching generated build
configuration and CMake package files. A consumer uses:

```cmake
find_package(RTOSTwin CONFIG REQUIRED)
target_link_libraries(application PRIVATE RTOSTwin::rtostwin)
```

Supply the install prefix via `CMAKE_PREFIX_PATH`. For a source build, use
`add_subdirectory(path/to/RTOSTwin/sdk)` and link the same target name. The
application supplies the four [port functions](../architecture/ports.md).
FreeRTOS is optional; its selected kernel/configuration remain application-owned.
If built, the installed optional adapter is `RTOSTwin::freertos`.

The configured record/frame/category capacities travel with the target and
installed headers. Conflicting application macros or a generated expected
fingerprint fail compilation. Runtime ABI/size/token validation remains active.
Status storage is uint32_t, independent of compiler enum layout. Arm package
consumption additionally checks pointer width and selected
CPU/FPU/float ABI; use the matching toolchain/configuration for the consumer.
Do not mix the modern and v1 lifecycle implementations in one image.

SDK archives explicitly use deterministic GNU/LLVM archive mode, including the
symbol index; platform defaults must not inject wall-clock member timestamps.
Absolute paths and compiler command spelling remain provenance, not functional
artifact identity. The CLI additionally records normalized configuration/source
identity and the actual archive hash.

The native integration tests install a32slot package, link and run a separate
consumer through paths with spaces, and reject mismatching capacities/fingerprint.
Core archives for seven Cortex-M selections have compiled; package/firmware
linking, physical board behavior and resource measurements are separate evidence.
The initial board guides clearly describe which physical backends are pending.

Cross presets are `arm-cm0`, `arm-cm0plus`, `arm-cm3`, `arm-cm4`, `arm-cm7`,
`arm-cm23` and `arm-cm33`. Set `ARM_GCC_BIN` to the pinned compiler directory.
Each builds a soft-ABI core archive. Run the full installed-consumer matrix with:

```text
python tools/verify_cross_builds.py --toolchain-bin "<tools>/bin"
```

The matrix installs each archive, links a separate consumer through space paths
and rejects a wrong float ABI. It never executes target code. Its JSON results
remain generated under `build/`; board support requires separate evidence.

For v1 source integration, explicitly enable `RTOSTWIN_BUILD_LEGACY_COMPAT` and
supply `RTOSTWIN_V1_CONFIG_DIR` and `RTOSTWIN_V1_INCLUDE_DIRS` for the application's
actual kernel/HAL/device headers. Link `RTOSTwin::compat_v1` alone. It retains the
legacy STM32/DWT assumptions and dynamic telemetry-task startup, and is not
installed as part of the modern package. Application-hook definitions are opt-in
with `RTOSTWIN_V1_OWN_APPLICATION_HOOKS`; the default preserves application hooks.
CMake rejects an image linking both lifecycle targets before compilation.
