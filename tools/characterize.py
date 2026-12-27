"""Summarize actual dark/illuminated RAW8 repeats without claiming unverified exposure units."""
import argparse
import json
from pathlib import Path
from project_paths import frame_metadata

import numpy as np

from analyze_raw8 import load_frame


def read_group(folder):
    frames = [load_frame(p) for p in list(frame_metadata(folder))]
    if not frames:
        raise ValueError('No actual frame metadata in ' + str(folder))
    stack = np.stack([f[0] for f in frames]).astype(np.float32)
    controls = [(f[1].get('exposure_readback_code'), f[1].get('gain_readback_register'),
                 f[1]['registers_bank_address'].get('0x0111'), f[1]['registers_bank_address'].get('0x00d3'),
                 f[1]['registers_bank_address'].get('0x0104')) for f in frames]
    if len(set(controls)) != 1:
        raise ValueError('Controls differ within group')
    means = stack.mean(axis=(1,2), dtype=np.float64)
    temporal = stack.std(axis=0, ddof=1) if len(frames)>1 else None
    stats = {'directory': str(folder.resolve()), 'frames': len(frames), 'controls_exposure_gain_clkrc_dvp_reg04': list(controls[0]),
             'frame_means_dn': means.tolist(), 'frame_mean_std_dn': float(means.std()) if len(frames)>1 else None,
             'zero_fraction': float(np.mean(stack==0)), 'saturated_255_fraction': float(np.mean(stack==255)),
             'minimum_dn': int(stack.min()), 'maximum_dn': int(stack.max()),
             'mean_pixel_temporal_std_dn': float(temporal.mean()) if temporal is not None else None,
             'parity_yx': {}}
    for y in range(2):
        for x in range(2):
            plane = stack[:, y::2, x::2]
            stats['parity_yx'][f'{y}{x}'] = {'mean_dn': float(plane.mean(dtype=np.float64)),
                'zero_fraction': float(np.mean(plane==0)), 'saturated_255_fraction': float(np.mean(plane==255)),
                'mean_pixel_temporal_std_dn': float(temporal[y::2,x::2].mean()) if temporal is not None else None}
    return stack, stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dark', required=True, type=Path)
    p.add_argument('--illuminated', nargs='*', type=Path, default=[])
    p.add_argument('--out', required=True, type=Path)
    args = p.parse_args()
    if args.out.exists():
        p.error('Report output already exists')
    dark, dark_stats = read_group(args.dark)
    dark_mean = dark.mean(axis=0)
    report = {'dark': dark_stats, 'illuminated_groups': [],
              'exposure_units': 'unverified sensor register code; not microseconds',
              'quantitative_exposure_time_linearity': 'not claimed',
              'limitations': ['Temporal dark noise is censored where samples clip at 0; it is not an unbiased sensor read-noise estimate.',
                              'Saturation, illumination drift, source flicker and frame timing must be assessed before PSF calibration.']}
    for folder in args.illuminated:
        frames, stats = read_group(folder)
        if frames.shape[1:] != dark.shape[1:]:
            raise ValueError('Dark and illuminated layouts differ')
        # Preserve negative differences for analysis rather than clipping them away.
        signal = frames - dark_mean
        h,w=signal.shape[1:]
        y0,y1=(h//4)&~1,(3*h//4)&~1
        x0,x1=(w//4)&~1,(3*w//4)&~1
        roi = signal[:,y0:y1,x0:x1]
        roi_means = roi.mean(axis=(1,2),dtype=np.float64)
        stats['dark_subtracted_central_roi_mean_dn_by_frame'] = roi_means.tolist()
        stats['central_roi_mean_cv'] = float(roi_means.std()/abs(roi_means.mean())) if abs(roi_means.mean())>1e-9 else None
        stats['dark_exposure_matches'] = stats['controls_exposure_gain_clkrc_dvp_reg04'][0] == dark_stats['controls_exposure_gain_clkrc_dvp_reg04'][0]
        stats['dark_other_controls_match'] = stats['controls_exposure_gain_clkrc_dvp_reg04'][1:] == dark_stats['controls_exposure_gain_clkrc_dvp_reg04'][1:]
        if not stats['dark_exposure_matches']:
            stats['dark_subtraction_limitation'] = 'Dark reference uses a different exposure code; trend is exploratory, not a matched-dark linearity test.'
        report['illuminated_groups'].append(stats)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(args.out.resolve()),'dark_frames':len(dark),'illuminated_groups':len(args.illuminated)}))


if __name__=='__main__':
    main()
