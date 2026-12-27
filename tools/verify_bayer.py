"""Compare actual RGB target captures using parity planes; never infer CFA from appearance."""
import argparse
import itertools
import json
from pathlib import Path
from project_paths import frame_metadata

import numpy as np

from analyze_raw8 import load_frame

PATTERNS = {'RGGB': (0, 3, (1, 2)), 'BGGR': (3, 0, (1, 2)),
            'GRBG': (1, 2, (0, 3)), 'GBRG': (2, 1, (0, 3))}
CONTROL_REGISTERS = ['0x0100','0x0104','0x0110','0x0111','0x0113','0x0145',
                     '0x0112','0x0117','0x0118','0x0119','0x011a','0x0132',
                     '0x0050','0x0051','0x0052','0x0053','0x0054','0x0055',
                     '0x005a','0x005b','0x005c','0x00d3','0x00da']


def resolve(inputs):
    result = []
    for entry in inputs:
        if entry.is_dir():
            result.extend(list(frame_metadata(entry)))
        else:
            result.append(entry)
    if not result:
        raise ValueError('No capture frame metadata found')
    return result


def planes(image):
    h, w = image.shape
    y0, y1 = (h // 4) & ~1, (3 * h // 4) & ~1
    x0, x1 = (w // 4) & ~1, (3 * w // 4) & ~1
    if y1 - y0 < 16 or x1 - x0 < 16:
        raise ValueError('Central ROI too small')
    roi = image[y0:y1, x0:x1]
    means = np.array([roi[y::2, x::2].mean() for y in range(2) for x in range(2)])
    return means, float(np.mean(roi == 255)), [x0, y0, x1, y1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for color in ('red', 'green', 'blue', 'dark'):
        p.add_argument('--' + color, nargs='+', type=Path, required=color != 'dark')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error('Report output already exists')
    groups, controls, geometry, warnings = {}, [], [], []
    for color in ('red', 'green', 'blue', 'dark'):
        entries = getattr(args, color)
        if not entries:
            continue
        frames = []
        for path in resolve(entries):
            image, meta, info = load_frame(path)
            means, saturated, roi = planes(image)
            controls.append(tuple(meta['registers_bank_address'].get(k) for k in CONTROL_REGISTERS))
            geometry.append((meta['width'],meta['height'],meta['row_stride_bytes']))
            if meta.get('geometry_matches_requested') is not True:
                warnings.append(str(path) + ': missing/failed independent geometry check')
            if meta.get('fixed_controls_match_requested') is not True:
                warnings.append(str(path) + ': fixed controls unverified')
            receiver = meta.get('receiver', {})
            if any(receiver.get(key) != 0 for key in ('event_overflows','fb_overflows','short_frames')):
                warnings.append(str(path) + ': receiver errors or missing diagnostics')
            if any(meta.get(key) != 0 for key in ('sccb_read_errors_since_boot','sccb_write_errors_since_boot')):
                warnings.append(str(path) + ': sensor register I/O errors or missing diagnostics')
            if saturated > 0.01:
                warnings.append(str(path) + ': >1% saturated ROI pixels')
            frames.append({'file': str(path.resolve()), 'subplane_mean_dn': means.tolist(),
                           'saturated_fraction': saturated, 'roi_xyxy': roi})
        groups[color] = frames
    controls_match = len(set(controls)) == 1 and all(value is not None for value in controls[0])
    geometry_matches = len(set(geometry)) == 1
    if not controls_match:
        warnings.append('Gain/exposure/clocks/window/flip register configurations differ or are absent')
    if not geometry_matches:
        warnings.append('Capture layouts differ')
    if any(len(groups[c]) < 2 for c in ('red','green','blue')):
        warnings.append('Need at least two actual captures of each color for confirmation')
    dark = np.mean([f['subplane_mean_dn'] for f in groups['dark']], axis=0) if groups.get('dark') else np.zeros(4)
    if not groups.get('dark'):
        warnings.append('Matched dark frames absent; dark subtraction not assessed')
    responses = {}
    for color in ('red','green','blue'):
        corrected = np.array([f['subplane_mean_dn'] for f in groups[color]]) - dark
        corrected = np.maximum(corrected, 0)
        sums = corrected.sum(axis=1)
        if np.any(sums <= 4):
            warnings.append(color + ': insufficient signal above dark')
        normalized = corrected / np.maximum(sums[:,None], 1e-12)
        responses[color] = {'dark_subtracted_mean_dn': corrected.mean(axis=0).tolist(),
                            'normalized_response': normalized.mean(axis=0).tolist(),
                            'normalized_frame_std': normalized.std(axis=0).tolist()}
    candidates = []
    for name, (r, b, greens) in PATTERNS.items():
        red = np.array(responses['red']['normalized_response'])
        blue = np.array(responses['blue']['normalized_response'])
        green = np.array(responses['green']['normalized_response'])
        ratios = {'red_R_over_other_max': float(red[r] / max(np.delete(red,r).max(),1e-12)),
                  'blue_B_over_other_max': float(blue[b] / max(np.delete(blue,b).max(),1e-12)),
                  'green_G_min_over_RB_max': float(min(green[list(greens)]) / max(green[r],green[b],1e-12))}
        candidates.append({'pattern': name, 'dominance_ratios': ratios,
                           'all_three_colors_support': all(v >= 1.15 for v in ratios.values())})
    supported = [c['pattern'] for c in candidates if c['all_three_colors_support']]
    result = {'subplane_order_yx': ['00','01','10','11'], 'groups': groups,
              'controls_match': controls_match, 'layouts_match': geometry_matches,
              'responses': responses, 'candidate_tests': candidates, 'warnings': warnings,
              'empirical_candidate': supported[0] if len(supported)==1 else None,
              'bayer_verified_by_this_test': len(supported)==1 and not warnings,
              'interpretation': 'A positive test requires known RGB physical targets, a matched dark, repeated samples, fixed controls and independent geometry; sensor provenance still depends on firmware/register evidence.',
              'suitable_for_psf_calibration': 'requires additional dark/stability/response assessment'}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'report': str(args.out.resolve()),'candidate': result['empirical_candidate'],
                       'verified': result['bayer_verified_by_this_test'],'warnings': warnings},indent=2))


if __name__ == '__main__':
    main()
