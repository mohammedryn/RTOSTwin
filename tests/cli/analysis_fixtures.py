"""Independent frozen bytes for offline-analysis regressions."""
import binascii
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT/'protocol/v2/fixtures/golden.json').read_text())['vectors']


def frame(kind, payload, sequence, stamp=0, session=0x11223344):
    header = struct.pack('<2sBBBBHIIQ', b'\xaa\x56', 2, kind, 0, 24, len(payload), session, sequence, stamp)
    return header + payload + struct.pack('<H', binascii.crc_hqx(header[2:] + payload, 0xffff))


def golden_bytes():
    return b''.join(bytes.fromhex(v['hex']) for v in VECTORS[:10])


def panic_bytes(firmware_id=None, pc=0x08001235, lr=0x08001001):
    data = bytearray(b''.join(bytes.fromhex(v['payload_hex'])[16:] for v in VECTORS[7:10]))
    validity = struct.unpack_from('<I', data, 52)[0] | 1
    struct.pack_into('<I', data, 52, validity)
    struct.pack_into('<I', data, 88, lr)
    struct.pack_into('<I', data, 92, pc)
    if firmware_id is not None:
        data[8:28] = firmware_id
    struct.pack_into('<I', data, 248, zlib.crc32(data[4:248]))
    return bytes(data)


def panic_stream(body):
    prefix = b''.join(bytes.fromhex(v['hex']) for v in VECTORS[:3])
    chunks = [body[i:i+86] for i in range(0, 256, 86)]
    for index, chunk in enumerate(chunks):
        payload = struct.pack('<HBBIHHI', 1, 0, 0, 99, index, len(chunks), 256) + chunk
        prefix += frame(7, payload, 3 + index)
    return prefix
