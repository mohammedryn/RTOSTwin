"""Compile/link profile consumers; runtime/hardware evidence stays unmeasured."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

try:
    from .measure_resources import measure_resources
except ImportError:
    from measure_resources import measure_resources

ROOT=Path(__file__).resolve().parents[1]
CASES=("baseline","macro-disabled","minimal","disabled","trace-two")


def _run(arguments, *, env=None):
    result=subprocess.run([str(value) for value in arguments],capture_output=True,text=True,env=env)
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)
    return result.stdout


def _inputs():
    files=[ROOT/"sdk/CMakeLists.txt",ROOT/"cmake/toolchains/arm-none-eabi.cmake",
           ROOT/"tools/measure_resources.py",ROOT/"tools/verify_profiles.py",
           ROOT/"sdk/adapters/freertos/src/objects.c",ROOT/"sdk/adapters/freertos/src/objects.h"]
    for name in ("sdk/include","sdk/src","sdk/cmake","tests/integration/profiles"):
        files.extend(path for path in (ROOT/name).rglob("*") if path.is_file())
    return {path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(set(files))}


def _compiler_frames(destination, symbols):
    """Compiler function frames only; no caller/callee/IRQ high-water inference."""
    linked={line.split()[-1] for line in symbols.splitlines() if line.split()}
    frames={}
    for path in sorted(destination.rglob("*.su")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            location,size,qualifier=line.rsplit("\t",2)
            name=location.rsplit(":",1)[-1]
            if name not in linked: continue
            value={"bytes":int(size),"qualifier":qualifier}
            if value["bytes"]<0: raise ValueError("Negative compiler frame size")
            if name in frames and frames[name]!=value:
                raise ValueError("Ambiguous compiler stack data for "+name)
            frames[name]=value
    return frames


def _check_minimal_composition(symbols):
    """Audit linked production storage and exclude optional component families."""
    entries={}
    for line in symbols.splitlines():
        parts=line.split()
        if len(parts)==4:
            _,size,kind,name=parts
            entries[name]=(int(size,16),kind)
    expected={"rtostwin_event_storage":16*24, "rtostwin_epoch_storage":16*4,
              "rtostwin_frame_storage":2*128}
    for name,size in expected.items():
        if entries.get(name)!=(size,"b"):
            raise RuntimeError(f"Minimal linked storage {name} must be {size} bytes")
    forbidden=("rtostwin_dictionary_", "rtostwin_freertos", "rtostwin_worker",
               "rtostwin_health", "rtostwin_panic", "rtostwin_object_")
    for name in entries:
        if any(part in name.lower() for part in forbidden):
            raise RuntimeError("Minimal image includes forbidden component: "+name)


def verify(toolchain_bin, output, cpus=("cortex-m0plus","cortex-m4"), *, max_flash_bytes=6144, max_static_ram_bytes=1024):
    if any(type(limit) is not int or limit<=0 for limit in (max_flash_bytes,max_static_ram_bytes)):
        raise ValueError("Profile budgets must be positive integers")
    toolchain_bin=Path(toolchain_bin).resolve()
    output=Path(output).resolve()
    cmake=shutil.which("cmake")
    if not cmake or not shutil.which("ninja"): raise RuntimeError("Provision CMake and Ninja on PATH")
    suffix=".exe" if os.name=="nt" else ""
    compiler=toolchain_bin/("arm-none-eabi-gcc"+suffix)
    nm=toolchain_bin/("arm-none-eabi-nm"+suffix)
    if not compiler.is_file() or not nm.is_file(): raise RuntimeError("Provision the pinned Arm compiler and nm")
    output.mkdir(parents=True,exist_ok=True)
    build_root=Path(tempfile.mkdtemp(prefix="profile-build-",dir=output))
    clean_env={key:value for key,value in os.environ.items()
               if not key.upper().startswith("CMAKE_") and key.upper() not in
               {"CC","CXX","CFLAGS","CXXFLAGS","CPPFLAGS","LDFLAGS","ASMFLAGS",
                "GCC_EXEC_PREFIX","COMPILER_PATH","LIBRARY_PATH","CPATH",
                "C_INCLUDE_PATH","CPLUS_INCLUDE_PATH","OBJC_INCLUDE_PATH"}}
    before=_inputs()
    report={"schema_version":1,"kind":"compile-link-only-profile-foundation",
            "hardware_executed":False,"runtime_stack_measured":False,"runtime_allocation_interposition":False,
            "compiler_sha256":hashlib.sha256(compiler.read_bytes()).hexdigest(),
            "source_head":_run(["git","-C",ROOT,"rev-parse","HEAD"]).strip(),"inputs_sha256":before,
            "source_tree_dirty":bool(_run(["git","-C",ROOT,"status","--porcelain","--untracked-files=all","--",
                                           "sdk","cmake/toolchains","tools/measure_resources.py","tools/verify_profiles.py","tests/integration/profiles"]).strip()),
            "configured_budgets":{"flash_bytes":max_flash_bytes,"static_ram_bytes":max_static_ram_bytes},"targets":[]}
    for cpu in cpus:
        images={}
        for case in CASES:
            destination=build_root/cpu/case
            _run([cmake,"-S",ROOT/"tests/integration/profiles","-B",destination,"-G","Ninja",
                  "-DCMAKE_TOOLCHAIN_FILE="+str(ROOT/"cmake/toolchains/arm-none-eabi.cmake"),
                  "-DRTOSTWIN_TOOLCHAIN_BIN="+str(toolchain_bin),"-DRTOSTWIN_CPU="+cpu,
                  "-DRTOSTWIN_RECORD_CAPACITY=16","-DRTOSTWIN_FRAME_BYTES=128",
                  "-DRTOSTWIN_PROFILE="+("disabled" if case=="disabled" else "trace" if case=="trace-two" else "minimal"),
                  "-DRTOSTWIN_OBJECT_CAPACITY="+("2" if case=="trace-two" else "32"),
                  "-DRTOSTWIN_COMPILED_CATEGORIES="+("0" if case=="disabled" else "11" if case=="trace-two" else "1"),
                  "-DCMAKE_INTERPROCEDURAL_OPTIMIZATION=OFF",
                  "-DRTOSTWIN_FLOAT_ABI=soft","-DRTOSTWIN_FPU=",
                  "-DCMAKE_C_FLAGS_MINSIZEREL=-Os -DNDEBUG",
                  "-DRTOSTWIN_BUILD_FREERTOS_ADAPTER=OFF","-DRTOSTWIN_BUILD_LEGACY_COMPAT=OFF",
                  "-DCMAKE_BUILD_TYPE=MinSizeRel","-DRTOSTWIN_PROFILE_CASE="+case],env=clean_env)
            _run([cmake,"--build",destination],env=clean_env)
            images[case]=destination/"profile_consumer.elf"
        row={"cpu":cpu,"float_abi":"soft","optimization":"MinSizeRel (-Os)","cases":{}}
        for case in CASES[1:]:
            resource=asdict(measure_resources(images[case],images["baseline"],
                map_path=images[case].with_suffix(".map"),baseline_map_path=images["baseline"].with_suffix(".map")))
            symbols=_run([nm,"-S","--defined-only",images[case]])
            if case=="macro-disabled" and ("rtostwin" in symbols.lower() or resource["incremental"]["flash_bytes"] or resource["incremental"]["static_and_retained_ram_bytes"]):
                raise RuntimeError("Disabled instrumentation retained SDK code/storage")
            if case=="disabled":
                for line in symbols.splitlines():
                    parts=line.split()
                    if len(parts)==4 and parts[3].startswith("rtostwin") and parts[2].lower() in ("b","d"):
                        raise RuntimeError("Disabled library retained mutable SDK storage")
                    if "rtostwin_port_" in line:
                        raise RuntimeError("Disabled library retained port dependency")
            if case=="trace-two":
                entries=[line.split() for line in symbols.splitlines() if len(line.split())==4]
                expected={"rtostwin_dictionary_storage":26,"rtostwin_dictionary_candidate":26}
                if any(not any(p[3]==name and int(p[1],16)==size for p in entries) for name,size in expected.items()):
                    raise RuntimeError("Trace dictionary storage does not match configured capacity")
                if not any(p[3]=="rtostwin_object_slots" and int(p[1],16)==32 for p in entries):
                    raise RuntimeError("Trace registry storage does not match configured capacity")
            if case=="minimal":
                _check_minimal_composition(symbols)
                actual=resource["incremental"]
                if actual["flash_bytes"]>max_flash_bytes:
                    raise RuntimeError(f"Minimal image exceeds configured flash budget: {actual['flash_bytes']} > {max_flash_bytes}")
                if actual["static_and_retained_ram_bytes"]>max_static_ram_bytes:
                    raise RuntimeError(f"Minimal image exceeds configured static RAM budget: {actual['static_and_retained_ram_bytes']} > {max_static_ram_bytes}")
            row["cases"][case]={"elf":str(images[case]),"elf_sha256":hashlib.sha256(images[case].read_bytes()).hexdigest(),
                                "resources":resource,"compiler_frames":_compiler_frames(images[case].parent,symbols),
                                "defined_sdk_symbols":[line.split()[-1] for line in symbols.splitlines() if "rtostwin" in line.lower()]}
        report["targets"].append(row)
    if _inputs()!=before: raise RuntimeError("Profile inputs changed during verification")
    output.mkdir(parents=True,exist_ok=True)
    (output/"profile-results.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain-bin",type=Path,required=True)
    parser.add_argument("--output",type=Path,default=ROOT/"build/profile verification")
    parser.add_argument("--max-flash-bytes",type=int,default=6144)
    parser.add_argument("--max-static-ram-bytes",type=int,default=1024)
    args=parser.parse_args()
    try: report=verify(args.toolchain_bin,args.output,max_flash_bytes=args.max_flash_bytes,max_static_ram_bytes=args.max_static_ram_bytes)
    except (OSError,ValueError,RuntimeError) as error: parser.exit(1,str(error)+"\n")
    for target in report["targets"]:
        size=target["cases"]["minimal"]["resources"]["incremental"]
        print(f"{target['cpu']}: disabled macro 0 SDK bytes; minimal flash {size['flash_bytes']} B, static RAM {size['static_and_retained_ram_bytes']} B; stack unmeasured")
    return 0


if __name__=="__main__": raise SystemExit(main())
