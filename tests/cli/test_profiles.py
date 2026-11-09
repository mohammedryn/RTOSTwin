"""Compile/link evidence; no profile timing or runtime stack claim."""
import json
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def images(tmp_path_factory):
    configured=os.environ.get("ARM_NONE_EABI_GCC")
    compiler=Path(configured) if configured else Path(shutil.which("arm-none-eabi-gcc") or "missing-arm-tool")
    if not compiler.is_file(): pytest.skip("Provision the pinned Arm compiler for linked profile evidence")
    base=tmp_path_factory.mktemp("resource profile consumers")
    spec=importlib.util.spec_from_file_location("tools.verify_profiles",ROOT/"tools/verify_profiles.py")
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    report=module.verify(compiler.parent,base,cpus=("cortex-m0plus",))
    assert not report["hardware_executed"] and not report["runtime_stack_measured"]
    output={case:base/"cortex-m0plus"/case/"profile_consumer.elf" for case in ("baseline","macro-disabled","minimal")}
    output["nm"]=compiler.with_name(compiler.name.replace("gcc","nm"))
    output["verify"]=module.verify
    output["root"]=base
    output["compiler"]=compiler
    output["report"]=report
    return output


def measure(images,case):
    result=subprocess.run([sys.executable,str(ROOT/"tools/measure_resources.py"),str(images[case]),
                           "--baseline",str(images["baseline"])],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    return json.loads(result.stdout)


def test_disabled_macro_consumer_links_no_sdk_code_or_storage(images):
    report=measure(images,"macro-disabled")
    assert report["incremental"]["flash_bytes"]==0
    assert report["incremental"]["static_and_retained_ram_bytes"]==0
    symbols=subprocess.check_output([str(images["nm"]),"--defined-only",str(images["macro-disabled"])],text=True)
    assert "rtostwin" not in symbols.lower()


def test_default_minimal_has_no_health_worker_panic_or_object_registry(images):
    report=measure(images,"minimal")
    assert report["incremental"]["flash_bytes"]>0
    assert report["incremental"]["static_and_retained_ram_bytes"]>=16*24+2*128
    assert report["incremental"]["static_and_retained_ram_bytes"]<=1024
    assert report["incremental"]["flash_bytes"]<=6144
    assert report["incremental_caller_stack_bytes"] is None
    symbols=subprocess.check_output([str(images["nm"]),"--defined-only",str(images["minimal"])],text=True).lower()
    for family in ("rtostwin_freertos","rtostwin_health","rtostwin_panic","rtostwin_object_"):
        assert family not in symbols


@pytest.mark.parametrize("budget",["max_flash_bytes","max_static_ram_bytes"])
def test_configured_profile_budget_cannot_silently_pass(images,budget):
    with pytest.raises(RuntimeError,match="exceeds configured"):
        images["verify"](images["compiler"].parent,images["root"],cpus=("cortex-m0plus",),**{budget:1})


def test_compiler_frame_estimates_do_not_claim_measured_stack(images):
    case=images["report"]["targets"][0]["cases"]["minimal"]
    assert case["compiler_frames"]["rtostwin_poll"]["bytes"]>0
    assert case["compiler_frames"]["rtostwin_protocol_prepare"]["bytes"]>0
    assert case["resources"]["incremental_caller_stack_bytes"] is None
    assert not images["report"]["runtime_stack_measured"]

@pytest.mark.parametrize("bad", ["slots", "buffers", "dictionary", "worker", "health", "panic", "object"])
def test_minimal_composition_rejects_linked_storage_regressions(images,bad):
    module=sys.modules["tools.verify_profiles"]
    symbols=subprocess.check_output([str(images["nm"]),"-S","--defined-only",str(images["minimal"])],text=True)
    if bad == "slots":
        symbols=symbols.replace("00000180 b rtostwin_event_storage", "00000168 b rtostwin_event_storage")
    elif bad == "buffers":
        symbols=symbols.replace("00000100 b rtostwin_frame_storage", "00000080 b rtostwin_frame_storage")
    else:
        symbols += "\n2000ffff 00000004 b rtostwin_"+bad+"_storage\n"
    with pytest.raises(RuntimeError,match="Minimal"):
        module._check_minimal_composition(symbols)

