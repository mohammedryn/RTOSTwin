import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.decode import decode_capture
from rtostwin_cli.perfetto import export_perfetto
from analysis_fixtures import golden_bytes, VECTORS


def test_perfetto_is_standard_json_with_explicit_clock_domains(tmp_path):
    source = tmp_path/'raw.bin'; source.write_bytes(golden_bytes())
    trace = export_perfetto(decode_capture(source))
    json.dumps(trace, allow_nan=False)
    observed = [e for e in trace['traceEvents'] if e['ph'] != 'M']
    assert len(observed) == 4 and all(e['ph'] == 'i' for e in observed)
    assert all(isinstance(e['args']['timestamp_ticks'], str) for e in observed)
    assert trace['metadata']['cross_domain_alignment'] == 'unavailable'


def test_unknown_clock_has_no_fabricated_trace_positions(tmp_path):
    source = tmp_path/'late.bin'; source.write_bytes(bytes.fromhex(VECTORS[3]['hex']))
    trace = export_perfetto(decode_capture(source))
    assert not [e for e in trace['traceEvents'] if e['ph'] != 'M']
    assert trace['metadata']['omitted_unknown_time_events'] == 4


def test_rollback_and_epoch_have_independent_origins(tmp_path):
    from dataclasses import replace
    source = tmp_path/'raw.bin'; source.write_bytes(golden_bytes())
    capture = decode_capture(source)
    event = capture.events[0]
    events = (replace(event, timestamp=1000), replace(event, timestamp=900),
              replace(event, timestamp=800, epoch=event.epoch+1))
    trace = export_perfetto(replace(capture, events=events))
    observations = [e for e in trace['traceEvents'] if e['ph'] == 'i']
    assert len({e['pid'] for e in observations}) == 3
    assert all(e['ts'] == 0 for e in observations)


def test_unrepresentable_time_keeps_omission_count_and_raw_capture(tmp_path):
    from dataclasses import replace
    source = tmp_path/'raw.bin'; source.write_bytes(golden_bytes())
    capture = decode_capture(source); event = capture.events[0]
    trace = export_perfetto(replace(capture, events=(replace(event, timestamp=0, frequency_hz=1),
                                                     replace(event, timestamp=2**63, frequency_hz=1))))
    assert trace['metadata']['omitted_out_of_range_events'] == 1
    assert len([e for e in trace['traceEvents'] if e['ph'] == 'i']) == 1
