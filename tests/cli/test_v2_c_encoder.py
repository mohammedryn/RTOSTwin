"""Compare actual C serialization with vectors authored before the codecs."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "protocol/v2/fixtures/golden.json").read_text())["vectors"]


@pytest.fixture(scope="module")
def encoder(tmp_path_factory):
    compiler = shutil.which("gcc") or "C:/MinGW/bin/gcc.exe"
    destination = tmp_path_factory.mktemp("v2 C encoder") / "encoder.exe"
    subprocess.run([compiler,"-std=c99","-Wall","-Wextra","-Werror","-UNDEBUG",
                    "-I"+str(ROOT/"sdk/include"),"-I"+str(ROOT/"sdk/src"),
                    str(ROOT/"tests/unit/test_v2_protocol.c"),
                    str(ROOT/"sdk/src/protocol/v2_encoder.c"),
                    str(ROOT/"sdk/src/protocol/v2_framer.c"),"-o",str(destination)],
                   check=True,capture_output=True,text=True)
    subprocess.run([str(destination)],check=True,capture_output=True)
    return destination


@pytest.mark.parametrize("name", ["session","four_events","metadata_build","loss"])
def test_typed_c_payload_matches_independent_bytes(encoder, name):
    want = next(v for v in VECTORS if v["name"] == name)
    got = subprocess.check_output([str(encoder),name],text=True).strip()
    assert got == want["payload_hex"]


@pytest.mark.parametrize("vector", [v for v in VECTORS if v["accepted"]],ids=lambda v:v["name"])
def test_c_envelope_matches_all_seven_frozen_types(encoder, vector):
    result=subprocess.check_output([str(encoder),"frame",str(vector["type"]),
                                    vector["payload_hex"],str(vector["sequence"])],text=True).strip()
    assert result == vector["hex"]
