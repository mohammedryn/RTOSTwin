"""Pinned compiler frame budget, not a whole-call-stack measurement."""
import os
from pathlib import Path
import pytest
from tools.verify_profiles import verify


def test_m0plus_protocol_prepare_compiler_frame_budget(tmp_path):
    compiler = os.environ.get("ARM_NONE_EABI_GCC")
    if not compiler or not Path(compiler).is_file():
        pytest.skip("pinned Arm compiler is not provisioned")
    report = verify(Path(compiler).parent, tmp_path, cpus=("cortex-m0plus",))
    frame = report["targets"][0]["cases"]["minimal"]["compiler_frames"]["rtostwin_protocol_prepare"]
    assert frame["qualifier"] == "static"
    assert frame["bytes"] <= 160, f"protocol_prepare compiler frame is {frame['bytes']} bytes (budget 160)"
