"""Compare manual focus steps using fixed ROIs on measured green CFA samples."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from analyze_raw8 import load_frame


def measure(a):
    # Suppress high-frequency sample noise before measuring image gradients.
    # This is a comparative diagnostic, not a resolution measurement.
    v = np.pad(a.astype(np.float64), 1, mode='reflect')
    b = np.zeros(a.shape, dtype=np.float64)
    for y, wy in enumerate((1, 2, 1)):
        for x, wx in enumerate((1, 2, 1)):
            b += wy * wx * v[y:y+a.shape[0], x:x+a.shape[1]] / 16
    gx = (b[1:-1, 2:] - b[1:-1, :-2]) / 2
    gy = (b[2:, 1:-1] - b[:-2, 1:-1]) / 2
    energy = float(np.mean(gx*gx + gy*gy))
    mean = float(a.mean())
    return {'mean_dn': mean, 'std_dn': float(a.std()),
            'smoothed_gradient_energy_dn2': energy,
            'gradient_energy_over_mean_squared': energy / max(mean*mean, 1e-12),
            'zero_fraction': float((a == 0).mean()),
            'saturated_fraction': float((a == 255).mean())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata', type=Path)
    p.add_argument('--reference', type=Path)
    args = p.parse_args()
    raw, meta, info = load_frame(args.metadata)
    if raw.shape != (640, 800) or meta.get('fixed_controls_match_requested') is not True:
        raise ValueError('Requires validated 800x640 fixed-control RAW8 frame')
    before = hashlib.sha256(args.metadata.read_bytes()).hexdigest()
    # BGGR green planes are kept separate: they have different spatial offsets.
    planes = {'G1': raw[::2, 1::2], 'G2': raw[1::2, ::2]}
    report = {'source_metadata': str(args.metadata.resolve()), 'raw_sha256': info['sha256'],
              'raw_roi_xyxy': [200, 160, 600, 480],
              'plane_roi_xyxy': [100, 80, 300, 240],
              'method': '3x3 binomial smoothing, central-difference gradient energy; separate green planes',
              'settings': {k: meta[k] for k in ['mac', 'firmware', 'exposure_readback_code',
                           'gain_readback_register', 'xclk_hz']},
              'green_plane_metrics': {k: measure(a[80:240, 100:300]) for k, a in planes.items()},
              'warning': 'Diagnostic only: noise, scene motion, illumination and clipping affect this score. Inspect text edges too.',
              'color_processing': 'No demosaicing, white balance or dark subtraction used for metrics.'}
    white = max(float(np.percentile(planes['G1'], 99)), 1.)
    if args.reference:
        ref = json.loads(args.reference.read_text(encoding='utf-8'))
        if ref['settings'] != report['settings']:
            raise ValueError('Reference acquisition settings differ')
        white = ref['preview_white_dn']
        report['reference'] = str(args.reference.resolve())
        report['gradient_energy_ratio_to_reference'] = {
            k: report['green_plane_metrics'][k]['smoothed_gradient_energy_dn2'] /
            max(ref['green_plane_metrics'][k]['smoothed_gradient_energy_dn2'], 1e-12)
            for k in planes}
    report['preview_white_dn'] = white
    out = args.metadata.parent / 'focus_check'
    out.mkdir(exist_ok=False)
    for name, a in planes.items():
        preview = np.rint(np.clip(a.astype(float) / white, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(preview).save(out / (name + '_display.png'))
        Image.fromarray(preview[80:240, 100:300]).resize((600, 480), Image.Resampling.NEAREST).save(
            out / (name + '_central_crop_display.png'))
    report['source_metadata_unchanged'] = hashlib.sha256(args.metadata.read_bytes()).hexdigest() == before
    report['source_raw_unchanged'] = hashlib.sha256(Path(info['file']).read_bytes()).hexdigest() == info['sha256']
    if not report['source_metadata_unchanged'] or not report['source_raw_unchanged']:
        raise AssertionError('Source changed')
    (out / 'focus_metrics.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
