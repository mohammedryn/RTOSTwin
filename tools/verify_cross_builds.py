"""Compile/link SDK package consumers; this never executes target firmware."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {"cm0": "cortex-m0", "cm0plus": "cortex-m0plus", "cm3": "cortex-m3",
           "cm4": "cortex-m4", "cm7": "cortex-m7", "cm23": "cortex-m23", "cm33": "cortex-m33"}


def run(arguments, env, *, diagnostic=None):
    result = subprocess.run([str(item) for item in arguments], cwd=ROOT, env=env,
                            capture_output=True, text=True)
    output = result.stdout + result.stderr
    if diagnostic:
        if result.returncode == 0 or diagnostic not in output:
            raise RuntimeError("Expected negative check failed:\n" + output)
    elif result.returncode:
        raise RuntimeError("Build command failed:\n" + output)
    return output


def verify(toolchain_bin, output):
    cmake = shutil.which("cmake")
    if not cmake or not shutil.which("ninja"):
        raise RuntimeError("Provision CMake and Ninja on PATH")
    env = dict(os.environ, ARM_GCC_BIN=str(toolchain_bin))
    output = output.resolve()
    results = []
    for short, cpu in TARGETS.items():
        preset = "arm-" + short
        build = ROOT / "build" / preset
        install = output / short / "SDK install"
        consumer = output / short / "consumer build"
        run([cmake, "--preset", preset], env)
        run([cmake, "--build", "--preset", preset], env)
        run([cmake, "--install", build, "--prefix", install], env)
        run([cmake, "-S", ROOT / "tests/integration/package_consumer", "-B", consumer, "-G", "Ninja",
             "-DCMAKE_TOOLCHAIN_FILE=" + str(ROOT / "cmake/toolchains/arm-none-eabi.cmake"),
             "-DRTOSTWIN_TOOLCHAIN_BIN=" + str(toolchain_bin), "-DRTOSTWIN_CPU=" + cpu,
             "-DCMAKE_PREFIX_PATH=" + str(install)], env)
        run([cmake, "--build", consumer], env)
        archive = install / "lib/librtostwin.a"
        if not archive.is_file():
            raise RuntimeError("Expected SDK archive was not installed: " + str(archive))
        results.append({"preset": preset, "cpu": cpu, "float_abi": "soft",
                        "archive_sha256": hashlib.file_digest(archive.open("rb"), "sha256").hexdigest(),
                        "consumer_linked": True, "executed_on_hardware": False})
        print(preset + ": archive/install/consumer link PASS", flush=True)
    run([cmake, "-S", ROOT / "tests/integration/package_consumer", "-B", output / "wrong ABI", "-G", "Ninja",
         "-DCMAKE_TOOLCHAIN_FILE=" + str(ROOT / "cmake/toolchains/arm-none-eabi.cmake"),
         "-DRTOSTWIN_TOOLCHAIN_BIN=" + str(toolchain_bin), "-DRTOSTWIN_CPU=cortex-m4",
         "-DRTOSTWIN_FLOAT_ABI=hard", "-DRTOSTWIN_FPU=fpv4-sp-d16",
         "-DCMAKE_PREFIX_PATH=" + str(output / "cm4/SDK install")], env,
        diagnostic="RTOSTwin archive CPU/FPU/float ABI mismatch")
    report = {"schema_version": 1, "kind": "compile-link-only", "targets": results,
              "wrong_float_abi_rejected": True}
    output.mkdir(parents=True, exist_ok=True)
    (output / "cross-results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain-bin", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "build/cross verification")
    args = parser.parse_args()
    try:
        verify(args.toolchain_bin.resolve(), args.output)
    except (RuntimeError, OSError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
