"""Synthetic software checks only; no camera data or hardware validation."""
import json
import tempfile
import zlib
from pathlib import Path

import numpy as np

from analyze_raw8 import load_frame, diagnose


def main():
    checks = {}
    with tempfile.TemporaryDirectory(prefix='ov2640_software_check_') as directory:
        folder = Path(directory)
        # Distinct row/column values expose incorrect stride removal and CFA indexing.
        source = np.arange(80, dtype=np.uint8).reshape(8, 10)
        wire = np.pad(source, ((0, 0), (0, 2)), constant_values=231).tobytes()
        binary = folder / 'synthetic.bin'
        metadata = folder / 'synthetic.json'
        binary.write_bytes(wire)
        meta = {'pixel_format': 'BAYER_RAW8', 'bit_depth': 8, 'width': 10, 'height': 8,
                'row_stride_bytes': 12, 'valid_data_length': 80, 'raw_file': binary.name,
                'sender_crc32': f'{zlib.crc32(wire) & 0xffffffff:08x}'}
        metadata.write_text(json.dumps(meta), encoding='utf-8')
        image, _, info = load_frame(metadata)
        assert np.array_equal(image, source)
        assert info['padding_bytes_per_row'] == 2
        checks['row_padding_removed_without_pixel_loss'] = True
        planes = diagnose(image)['subplanes_yx']
        assert planes['00']['mean_dn'] == float(source[::2, ::2].mean())
        assert planes['11']['mean_dn'] == float(source[1::2, 1::2].mean())
        checks['parity_planes_preserved'] = True
        changed = bytearray(wire)
        changed[20] ^= 1
        binary.write_bytes(changed)
        try:
            load_frame(metadata)
            raise AssertionError('Corrupt payload was accepted')
        except ValueError as exc:
            assert 'CRC32 mismatch' in str(exc)
        checks['one_bit_transport_error_rejected'] = True
        binary.write_bytes(wire[:-1])
        try:
            load_frame(metadata)
            raise AssertionError('Truncated payload was accepted')
        except ValueError as exc:
            assert 'Invalid lengths' in str(exc)
        checks['truncated_frame_rejected'] = True
    result = {'test_data': 'temporary synthetic bytes; deleted after checks',
              'hardware_verified': False, 'raw8_capture_verified': False, 'checks': checks}
    target = Path(__file__).resolve().parents[1] / 'runs/analysis-software-checks.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
