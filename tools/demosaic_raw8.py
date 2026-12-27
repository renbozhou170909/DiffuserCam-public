"""Bilinear BGGR interpolation of an actual RAW8 frame, with separate display output."""
import argparse
import hashlib
import json
from pathlib import Path
from project_paths import bayer_config, local_file

import numpy as np
from PIL import Image
from analyze_raw8 import load_frame

ROOT = Path(__file__).resolve().parents[1]
WINDOW_REGISTERS = ['0x0112','0x0117','0x0118','0x0119','0x011a','0x0132',
                    '0x0050','0x0051','0x0052','0x0053','0x0054','0x0055',
                    '0x005a','0x005b','0x005c','0x00da']


def interpolate_bggr(raw):
    a = raw.astype(np.float32)
    yy, xx = np.indices(a.shape)
    masks = [(yy % 2 == 1) & (xx % 2 == 1), (yy % 2) != (xx % 2),
             (yy % 2 == 0) & (xx % 2 == 0)]
    rgb = []
    for mask in masks:
        values = np.pad(a * mask, 1, mode='reflect')
        weights = np.pad(mask.astype(np.float32), 1, mode='reflect')
        total = np.zeros_like(a)
        norm = np.zeros_like(a)
        h, w = a.shape
        for y, wy in enumerate((1, 2, 1)):
            for x, wx in enumerate((1, 2, 1)):
                total += wy * wx * values[y:y+h, x:x+w]
                norm += wy * wx * weights[y:y+h, x:x+w]
        channel = total / norm
        channel[mask] = a[mask]  # preserve every measured sample at its CFA site
        rgb.append(channel)
    return np.stack(rgb, axis=-1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata', type=Path)
    p.add_argument('--bayer-report', type=Path, default=ROOT / 'evidence/bggr.json')
    p.add_argument('--out', type=Path, help='New RGB preview directory')
    args = p.parse_args()
    report = json.loads(args.bayer_report.read_text(encoding='utf-8'))
    if report.get('bayer_verified_by_this_test') is not True or report.get('empirical_candidate') != 'BGGR':
        raise ValueError('Requires an actual positive BGGR RGB/dark verification report')
    raw, meta, info = load_frame(args.metadata)
    ref = bayer_config(report)
    keys = ['mac','camera','firmware','camera_driver_commit','sensor_reference_commit',
            'width','height','row_stride_bytes','hmirror_register_bit','vflip_register_bit']
    if any(meta.get(key) != ref.get(key) for key in keys):
        raise ValueError('Source identity/layout/orientation differs from validated Bayer configuration')
    if any(meta['registers_bank_address'].get(key) != ref['registers_bank_address'].get(key) for key in WINDOW_REGISTERS):
        raise ValueError('Sensor RAW/window registers differ from Bayer verification')
    # Some hosts recorded register values without the derived Boolean flag.
    from run_stability_response import issues
    if not meta.get('geometry_matches_requested') or meta.get('fixed_controls_match_requested') is False or issues(meta, meta['exposure_requested_driver_code'], raw.tobytes()) or info['sha256'] != meta['sha256']:
        raise ValueError('Frame geometry or fixed controls unverified')
    rgb = interpolate_bggr(raw)
    output_dir = args.out or ROOT / 'runs' / ('rgb_' + info['sha256'][:12])
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = output_dir / args.metadata.stem
    linear_path = prefix.with_name(prefix.name + '_rgb_bilinear_linear_dn.npy')
    png_path = prefix.with_name(prefix.name + '_rgb_bilinear_display.png')
    json_path = prefix.with_name(prefix.name + '_rgb_bilinear_display_metadata.json')
    if any(path.exists() for path in (linear_path, png_path, json_path)):
        raise FileExistsError('Interpolation outputs already exist')
    np.save(linear_path, rgb, allow_pickle=False)
    white = max(float(np.percentile(rgb, 99.5)), 1.0)
    normalized = np.clip(rgb / white, 0, 1)
    srgb = np.where(normalized <= 0.0031308, normalized * 12.92,
                    1.055 * np.power(normalized, 1/2.4) - 0.055)
    Image.fromarray(np.rint(srgb * 255).astype(np.uint8)).save(png_path)
    details = {'source_metadata': str(args.metadata.resolve()), 'source_raw_sha256': info['sha256'],
               'source_raw_crc32': info['crc32'], 'bayer_pattern': 'BGGR',
               'bayer_verification_report': str(args.bayer_report.resolve()),
               'bayer_verification_report_sha256': hashlib.sha256(args.bayer_report.read_bytes()).hexdigest(),
               'method': 'bilinear interpolation; reflect boundary; sampled values retained exactly',
               'rgb_array_shape_hwc': list(rgb.shape), 'rgb_channel_order': ['R','G','B'],
               'linear_array': linear_path.name, 'linear_array_dtype': 'float32',
               'linear_units': 'interpolated RAW digital numbers, 0..255; not radiometrically calibrated',
               'display_image': png_path.name, 'display_common_white_dn': white,
               'display_transfer': 'common scalar normalization to p99.5, clip to [0,1], sRGB transfer',
               'display_only': True, 'white_balance': False, 'color_matrix': False,
               'dark_subtraction': False, 'raw_modified': False,
               'raw_zero_fraction': float(np.mean(raw == 0)),
               'raw_saturated_255_fraction': float(np.mean(raw == 255)),
               'limitation': 'Uncalibrated camera RGB; color casts are expected without white balance or a color matrix.'}
    json_path.write_text(json.dumps(details, indent=2), encoding='utf-8')
    print(json.dumps(details, indent=2))


if __name__ == '__main__':
    main()
