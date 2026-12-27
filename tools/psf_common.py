"""Numerical helpers for measured BGGR point responses, independent of serial IO."""
import hashlib
import os
import json
from pathlib import Path
from camera_identity import ARCHIVE_CAMERA
from project_paths import bayer_config, local_file

import numpy as np

from analyze_raw8 import load_frame, diagnose
from analyze_stability_response import config
from run_stability_response import issues

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reshape_raw8(data):
    if len(data) != 512000:
        raise ValueError('Expected exactly 512000 RAW8 bytes')
    return np.frombuffer(data, dtype=np.uint8).reshape(640, 800)


def greens(raw):
    if raw.ndim != 2 or any(n % 2 for n in raw.shape):
        raise ValueError('Even 2D CFA shape required')
    return {'G1': raw[0::2, 1::2], 'G2': raw[1::2, 0::2]}


def signed_response(point, background):
    point = np.asarray(point, dtype=np.float64)
    background = np.asarray(background, dtype=np.float64)
    if point.ndim != 3 or background.ndim != 3 or point.shape[1:] != background.shape[1:]:
        raise ValueError('Expected matching N,H,W point/background stacks')
    if not np.isfinite(point).all() or not np.isfinite(background).all():
        raise ValueError('Nonfinite measurement')
    b = background.mean(axis=0)
    per_frame = point - b
    h = point.mean(axis=0) - b
    return b, per_frame, h


def unit_sum_candidate(h):
    h = np.asarray(h, dtype=np.float64)
    if not np.isfinite(h).all():
        raise ValueError('Nonfinite PSF')
    positive = np.maximum(h, 0)
    total = float(positive.sum())
    if total <= 0 or not np.isfinite(total):
        raise ValueError('Nonpositive or nonfinite normalization denominator')
    return positive, positive / total, total


def checked_frame(path):
    path = Path(path)
    raw, m, info = load_frame(path)
    reshape_raw8(Path(info['file']).read_bytes())
    errors = issues(m, m['exposure_readback_code'], raw.tobytes())
    if raw.shape != (640, 800) or m['row_stride_bytes'] != 800:
        errors.append('Unexpected RAW layout')
    if m.get('sha256') != info['sha256'] or m.get('receiver_crc32') != info['crc32']:
        errors.append('Saved SHA/receiver CRC differs from image')
    if m.get('mac') == ARCHIVE_CAMERA:
        proof_path = ROOT / 'evidence/bggr.json'
    else:
        local_report = os.environ.get('DIFFUSERCAM_BAYER_REPORT')
        if not local_report:
            raise ValueError('Set DIFFUSERCAM_BAYER_REPORT to a positive local verify_bayer.py report')
        proof_path = Path(local_report)
    proof = json.loads(proof_path.read_text(encoding='utf-8'))
    ref = bayer_config(proof)
    if proof.get('bayer_verified_by_this_test') is not True or proof.get('empirical_candidate') != 'BGGR':
        errors.append('Positive actual BGGR proof missing')
    if config(m) != config(ref):
        errors.append('Acquisition configuration differs from BGGR validation')
    if errors:
        raise ValueError(str(path) + ': ' + '; '.join(errors))
    d = diagnose(raw)
    info.update({'metadata_sha256': sha(path), 'frame_id': m['frame_id'],
                 'host_received_at': m['host_received_at'],
                 'sensor_timestamp_us': m['sensor_frame_timestamp_us'],
                 'exposure_code': m['exposure_readback_code'],
                 'gain_register': m['gain_readback_register'],
                 'adjacent_identical_rows': (np.flatnonzero(np.all(raw[1:] == raw[:-1], axis=1))+1).tolist(),
                 'same_parity_identical_rows': d['identical_rows_separated_by_two'],
                 'row_spectrum_candidates': d['row_spectrum_candidates'],
                 'receiver_diagnostics': m.get('receiver', 'not_provided'),
                 'bayer_pattern': 'BGGR', 'bayer_proof_sha256': sha(proof_path)})
    return raw, m, info


def stats(a):
    return {'minimum_dn': float(a.min()), 'mean_dn': float(a.mean()),
            'p99_dn': float(np.percentile(a, 99)),
            'p99_9_dn': float(np.percentile(a, 99.9)), 'maximum_dn': float(a.max()),
            'zero_count': int((a == 0).sum()), 'saturated_255_count': int((a == 255).sum()),
            'sample_count': int(a.size)}
