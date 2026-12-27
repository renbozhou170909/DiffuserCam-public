"""Transport checks using fragmented synthetic packets; no hardware validation."""
import io
import json
import struct
import time
import zlib

from capture import HEADER, MAGIC, Receiver, ROOT


class FragmentedPort:
    def __init__(self, data):
        self.data = bytearray(data)

    @property
    def in_waiting(self):
        return len(self.data)

    def read(self, count):
        result = bytes(self.data[:min(count, 7)])
        del self.data[:len(result)]
        return result


def frame(data):
    meta = json.dumps({'event': 'frame', 'received_bytes': len(data),
                       'sender_crc32': f'{zlib.crc32(data) & 0xffffffff:08x}'}).encode()
    return HEADER.pack(MAGIC, 1, 2, len(meta), len(data), zlib.crc32(meta), zlib.crc32(data)) + meta + data


def main():
    data = bytes(range(256)) * 20
    packet = frame(data)
    wire = io.BytesIO()
    rx = Receiver(FragmentedPort(b'boot log\r\n' + packet), wire)
    kind, meta, received = rx.packet(time.monotonic() + 2)
    assert kind == 2 and received == data and wire.getvalue().endswith(data)
    checks = {'fragmented_reads_and_leading_boot_log': True}
    for label, offset, message in [('metadata_corruption', HEADER.size + 5, 'Metadata CRC'),
                                    ('payload_corruption', len(packet) - 1, 'payload CRC')]:
        damaged = bytearray(packet)
        damaged[offset] ^= 1
        try:
            Receiver(FragmentedPort(damaged), io.BytesIO()).packet(time.monotonic() + 2)
            raise AssertionError(label + ' was accepted')
        except ValueError as exc:
            assert message in str(exc)
        checks[label + '_rejected'] = True
    result = {'hardware_verified': False, 'test_data': 'synthetic in-memory transport', 'checks': checks}
    (ROOT / 'runs').mkdir(parents=True, exist_ok=True)
    (ROOT / 'runs/protocol-software-checks.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
