"""Offline RAW8 integrity diagnostics. This cannot establish sensor provenance or CFA by itself."""
import argparse
import hashlib
import json
import zlib
from pathlib import Path
from project_paths import frame_metadata

import numpy as np
from PIL import Image


def load_frame(meta_file):
    meta_file = Path(meta_file)
    meta = json.loads(meta_file.read_text(encoding='utf-8-sig'))
    if meta.get('pixel_format') != 'BAYER_RAW8' or meta.get('bit_depth') != 8:
        raise ValueError('Metadata must explicitly declare BAYER_RAW8, 8-bit; this is not proof of RAW')
    width, height = int(meta['width']), int(meta['height'])
    stride = int(meta['row_stride_bytes'])
    if width < 2 or height < 2 or stride < width:
        raise ValueError('Invalid dimensions/stride')
    raw_file = meta_file.parent / meta['raw_file']
    data = raw_file.read_bytes()
    if len(data) != height * stride or int(meta['valid_data_length']) != width * height:
        raise ValueError(f'Invalid lengths: file={len(data)}, layout={stride}*{height}, valid={meta["valid_data_length"]}')
    signature_suspected = data[:2] == b'\xff\xd8' or data[:8] == b'\x89PNG\r\n\x1a\n'
    actual_crc = f'{zlib.crc32(data) & 0xffffffff:08x}'
    expected_crc = str(meta['sender_crc32']).lower().removeprefix('0x').zfill(8)
    if actual_crc != expected_crc:
        raise ValueError(f'Sender/receiver CRC32 mismatch: {expected_crc} != {actual_crc}')
    image = np.frombuffer(data, np.uint8).reshape(height, stride)[:, :width]
    return image, meta, {'file': str(raw_file.resolve()), 'metadata': str(meta_file.resolve()),
                         'sha256': hashlib.sha256(data).hexdigest(), 'crc32': actual_crc,
                         'transport_crc_matches': True, 'file_bytes': len(data),
                         'encoded_image_signature_suspected': signature_suspected,
                         'valid_pixel_bytes': width * height, 'padding_bytes_per_row': stride - width}


def diagnose(image):
    planes = {f'{y}{x}': image[y::2, x::2] for y in range(2) for x in range(2)}
    same_parity_rows = np.all(image[2:] == image[:-2], axis=1)
    row_means = image.mean(axis=1)
    # Remove even/odd CFA mean before looking for periodic row structure.
    row_residual = row_means.copy()
    for parity in range(2):
        row_residual[parity::2] -= row_residual[parity::2].mean()
    spectrum = np.abs(np.fft.rfft(row_residual))
    spectrum[0] = 0
    peaks = np.argsort(spectrum)[-5:][::-1]
    return {
        'mean_dn': float(image.mean()), 'std_dn': float(image.std()),
        'min_dn': int(image.min()), 'max_dn': int(image.max()),
        'zero_fraction': float(np.mean(image == 0)),
        'saturated_255_fraction': float(np.mean(image == 255)),
        'subplanes_yx': {name: {'mean_dn': float(p.mean()), 'std_dn': float(p.std()),
                                'median_dn': float(np.median(p))} for name, p in planes.items()},
        'identical_rows_separated_by_two': (np.flatnonzero(same_parity_rows) + 2).tolist(),
        'row_spectrum_candidates': [{'cycles_per_frame': int(i),
                                     'period_rows': float(image.shape[0] / i),
                                     'amplitude': float(spectrum[i])} for i in peaks if i > 0],
        'interpretation': 'Duplicate rows / spectral peaks are flags, not proof of corruption; flat scenes and real scene content can cause them.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metadata', nargs='+', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--previews', type=Path, help='Separate display-only percentile-stretched grayscale PNGs')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output already exists; use a new report filename')
    records = []
    metadata_files = []
    for entry in args.metadata:
        metadata_files.extend(list(frame_metadata(entry)) if entry.is_dir() else [entry])
    if not metadata_files:
        parser.error('No frame metadata found')
    controls, layouts, ids, frame_times = [], [], [], []
    for index, meta_file in enumerate(metadata_files):
        try:
            image, meta, info = load_frame(meta_file)
            info.update(diagnose(image))
            info.update({'frame_id': meta.get('frame_id'), 'sample_label': meta.get('sample_label'),
                         'layout_and_crc_pass': True, 'bayer_raw8_confirmed': False})
            info['independent_geometry_matches'] = meta.get('geometry_matches_requested')
            info['fixed_controls_match_requested'] = meta.get('fixed_controls_match_requested')
            info['receiver_diagnostics'] = meta.get('receiver')
            layouts.append((meta['width'],meta['height'],meta['row_stride_bytes']))
            controls.append((meta.get('exposure_readback_code'),meta.get('gain_readback_register'),
                             meta.get('registers_bank_address',{}).get('0x0111'),
                             meta.get('registers_bank_address',{}).get('0x00d3')))
            ids.append(meta.get('frame_id'))
            frame_times.append(meta.get('sensor_frame_timestamp_us'))
            if args.previews:
                args.previews.mkdir(parents=True, exist_ok=True)
                target = args.previews / f'{index:04d}_{meta_file.stem}_display_only.png'
                if target.exists():
                    raise ValueError('Preview output already exists')
                low, high = np.percentile(image, [1, 99])
                preview = np.clip((image.astype(float) - low) * 255 / max(high - low, 1), 0, 255).astype(np.uint8)
                Image.fromarray(preview).save(target)
                info['display_preview'] = str(target.resolve())
            records.append(info)
        except (ValueError, KeyError, OSError, TypeError) as exc:
            records.append({'metadata': str(meta_file), 'layout_and_crc_pass': False, 'error': str(exc)})
    valid = [r for r in records if r['layout_and_crc_pass']]
    means = [r['mean_dn'] for r in valid]
    report = {'frames_requested': len(records), 'frames_valid_layout_and_crc': len(valid),
              'distinct_valid_payloads': len({r['sha256'] for r in valid}),
              'frame_mean_std_dn': float(np.std(means)) if means else None,
              'bayer_raw8_confirmed': False, 'suitable_for_psf_calibration': 'not_assessed',
              'required_further_evidence': ['sensor mode and register readback',
                                            'red/green/blue target subplane responses with matching controls',
                                            'fixed exposure/gain readback, dark and repeated illuminated frames'],
              'frames': records}
    report['sequence_contiguous_in_input_order'] = bool(ids) and len(ids)==len(records) and all(isinstance(v,int) for v in ids) and all(b==a+1 for a,b in zip(ids,ids[1:]))
    report['sensor_timestamps_increase'] = bool(frame_times) and len(frame_times)==len(records) and all(isinstance(v,(int,float)) for v in frame_times) and all(b>a for a,b in zip(frame_times,frame_times[1:]))
    report['layouts_consistent'] = len(set(layouts))==1
    report['fixed_register_controls_consistent'] = len(set(controls))==1 and all(v is not None for c in controls for v in c)
    report['independent_geometry_all_pass'] = bool(valid) and all(f['independent_geometry_matches'] is True for f in valid)
    report['fixed_controls_all_pass'] = bool(valid) and all(f['fixed_controls_match_requested'] is True for f in valid)
    report['receiver_errors_all_zero'] = bool(valid) and all(f.get('receiver_diagnostics') is not None and all(f['receiver_diagnostics'].get(k)==0 for k in ('event_overflows','fb_overflows','short_frames')) for f in valid)
    report['twenty_frame_repeat_protocol_satisfied'] = (len(records)>=20 and len(valid)==len(records) and
        report['sequence_contiguous_in_input_order'] and report['sensor_timestamps_increase'] and
        report['layouts_consistent'] and report['fixed_register_controls_consistent'] and
        report['independent_geometry_all_pass'] and report['fixed_controls_all_pass'] and report['receiver_errors_all_zero'])
    report['artifact_review_required'] = 'Inspect display previews, duplicate rows and row-spectrum candidates using the actual scene. Correct lengths, CRCs, counters and sequence alone do not rule out pixel ordering defects.'
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(args.out.resolve()), 'valid': len(valid), 'total': len(records)}, indent=2))
    return 0 if len(valid) == len(records) else 1


if __name__ == '__main__':
    raise SystemExit(main())
