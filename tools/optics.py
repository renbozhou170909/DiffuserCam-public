"""Query the self-contained optical catalogue and reproduce its G1 measurements."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from project_paths import ROOT


def catalogue():
    return json.loads((ROOT / 'index/optics.json').read_text(encoding='utf-8'))


def g1_mean(files, bits=64):
    """Extract BGGR G1 from unmodified RAW8, without clipping or interpolation."""
    planes = [np.fromfile(ROOT / p, np.uint8).reshape(640, 800)[::2, 1::2] for p in files]
    return np.mean(planes, axis=0, dtype=np.float32 if bits == 32 else np.float64)


def subtract(catalog, files, background, bits=64):
    y = g1_mean(files, bits)
    if background is not None:
        y -= g1_mean(catalog['backgrounds'][background]['files'], bits)
    return y.astype(np.float64)


def rebuild(catalog, key):
    k = catalog['psfs'][key]
    h = subtract(catalog, k['points'], k['background'], k['mean_bits'])
    if k['mode'] in ('sum1', 'uncorrected_sum1'):
        h /= h.sum()
    elif k['mode'] != 'signed':
        raise ValueError(k['mode'])
    return h


def measurement(catalog, number):
    """Return the historical scene input, with no implicit substitution of missing data."""
    item = catalog['frames'][str(number).zfill(3)]
    if item['kind'] != 'measurement':
        raise ValueError('No recorded scene measurement for this ID')
    return subtract(catalog, [item['raw']] + item['companion'], item['background'])


def numeric_hash(array):
    return hashlib.sha256(np.ascontiguousarray(array, dtype='<f8').tobytes()).hexdigest()


def lookup(number):
    catalog = catalogue()
    item = catalog['frames'][str(number).zfill(3)]
    keys = item.get('dictionary', item['psf'])
    kernels = {key: catalog['psfs'][key] for key in keys}
    bg = {item['background']} | {k['background'] for k in kernels.values()}
    return dict(frame=item, psfs=kernels, backgrounds={
        k: catalog['backgrounds'][k] for k in sorted(bg - {None})
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('id', type=int, help='Preview ID 001 to 094')
    args = parser.parse_args()
    if not 1 <= args.id <= 94:
        parser.error('Expected a frame ID between 001 and 094')
    print(json.dumps(lookup(args.id), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
