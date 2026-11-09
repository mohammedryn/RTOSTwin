"""Frozen schema-2 event vectors and schema-1 rejection."""
import json
import struct
from pathlib import Path
from rtostwin_cli.wire import decode_stream, validate_payload, DecodeLimits

ROOT = Path(__file__).resolve().parents[2]

def test_schema2_literal_blocked_ready_and_schema1_rejection():
    fixture = json.loads((ROOT / 'protocol/v2/fixtures/schema2-golden.json').read_text())['vectors'][0]
    decoded = list(decode_stream([bytes.fromhex(fixture['hex'])]))
    assert len(decoded) == 1 and decoded[0].issue is None
    assert decoded[0].payload.hex() == fixture['payload_hex']
    schema1 = bytearray(decoded[0].payload)
    struct.pack_into('<H', schema1, 2, 1)
    assert not validate_payload(3, schema1, 10, DecodeLimits())


def test_schema2_events_reject_conflicting_build():
    from rtostwin_cli.state import SessionState, apply_frame
    fixture = json.loads((ROOT / 'protocol/v2/fixtures/schema2-golden.json').read_text())['vectors'][0]
    frame = list(decode_stream([bytes.fromhex(fixture['hex'])]))[0]
    state = SessionState(session_id=frame.session_id, build={'record_schema': 1})
    result = apply_frame(state, frame)
    assert not result.accepted and result.issue == 'record_schema_mismatch'
    assert state.events == ()
