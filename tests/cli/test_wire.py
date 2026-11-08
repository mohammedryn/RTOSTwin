import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))
from rtostwin_cli.wire import DecodeLimits, decode_stream

VECTORS = json.loads((Path(__file__).resolve().parents[2] / 'protocol/v2/fixtures/golden.json').read_text())['vectors']


def test_literal_accepted_vectors_across_every_split():
    for vector in VECTORS:
        if not vector['accepted']:
            continue
        data = bytes.fromhex(vector['hex'])
        for split in range(len(data) + 1):
            results = list(decode_stream([data[:split], data[split:]], DecodeLimits()))
            assert len(results) == 1 and results[0].issue is None, vector['name']
            assert results[0].type == vector['type']


def test_crc_issue_precedes_recovered_frame_and_truncation():
    data = bytes.fromhex(VECTORS[0]['hex'])
    bad = bytearray(data); bad[-1] ^= 1
    results = list(decode_stream([bytes(bad) + data + data[:10]], DecodeLimits()))
    assert [r.issue for r in results] == ['crc', None, 'truncated']


def test_rescans_rejected_candidate_and_sync_inside_payload():
    import binascii
    import struct
    data = bytes.fromhex(VECTORS[0]['hex'])
    wrapper = bytearray(data[:24] + data + b'\0\0')
    struct.pack_into('<H', wrapper, 6, len(data))
    wrapper[-2:] = b'\0\0'
    results = list(decode_stream([wrapper], DecodeLimits()))
    assert [r.issue for r in results] == ['crc', None]
    event = bytearray(bytes.fromhex(VECTORS[3]['hex']))
    event[24 + 4 + 16:24 + 4 + 18] = b'\xaa\x56'
    event[-2:] = binascii.crc_hqx(event[2:-2], 0xffff).to_bytes(2, 'little')
    assert [r.issue for r in decode_stream([event], DecodeLimits())] == [None]


def test_bounded_random_chunks_and_invalid_lengths():
    import random
    rng = random.Random(57)
    data = bytes(rng.randrange(256) for _ in range(30000))
    list(decode_stream([data], DecodeLimits(max_frame_bytes=54)))
    malformed = bytes.fromhex('aa5602010018ffff')
    assert list(decode_stream([malformed], DecodeLimits()))[0].issue == 'envelope'
