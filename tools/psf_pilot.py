"""Inspect a real RAW8 point-source pilot without demosaicing or white balance."""
import argparse
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

from psf_common import checked_frame, greens, stats, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata', type=Path)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    raw, m, info = checked_frame(a.metadata)
    planes = greens(raw)
    out = a.out
    out.mkdir(parents=True, exist_ok=False)
    report = {'frame': info, 'raw_stats': stats(raw),
              'green_stats': {k: stats(v) for k, v in planes.items()},
              'width': 800, 'height': 640, 'stride': 800,
              'green_shape_hw': [320, 400], 'index_G1': 'raw[0::2,1::2]',
              'index_G2': 'raw[1::2,0::2]',
              'exposure_readback_code': m['exposure_readback_code'],
              'gain_register': m['gain_readback_register'],
              'hmirror': m['hmirror_register_bit'], 'vflip': m['vflip_register_bit'],
              'registers_bank_address': m['registers_bank_address'],
              'no_background_yet': True, 'psf_quality_not_established': True,
              'preview_note': 'Linear display scaling only. Display clipping is not RAW saturation.'}
    for name, plane in planes.items():
        Image.fromarray(plane).save(out / (name + '_unscaled.png'))
        assert np.array_equal(np.asarray(Image.open(out / (name + '_unscaled.png'))), plane)
        np.save(out / (name + '_raw_uint8.npy'), plane, allow_pickle=False)
        white = max(float(np.percentile(plane, 99.9)), 1)
        fig, ax = plt.subplots(figsize=(9, 7))
        im = ax.imshow(plane, cmap='gray', vmin=0, vmax=white, interpolation='nearest')
        ax.set(title=f'{name} point-source pilot / exposure code {m["exposure_readback_code"]}',
               xlabel='Exported green-plane x', ylabel='Exported green-plane y')
        fig.colorbar(im, ax=ax, label=f'RAW DN; display range 0..{white:g}; no gamma')
        fig.tight_layout(); fig.savefig(out / (name + '_preview.png'), dpi=120); plt.close(fig)
        fig, ax = plt.subplots(figsize=(9, 4))
        hist = np.bincount(plane.ravel(), minlength=256)
        ax.step(np.arange(256), hist, where='mid')
        ax.set(xlim=(-1,256), yscale='symlog', xlabel='Original RAW DN', ylabel='Pixel count',
               title=f'{name}: raw histogram, not display values')
        ax.grid(alpha=.25); fig.tight_layout()
        fig.savefig(out / (name + '_histogram.png'), dpi=120); plt.close(fig)
        np.savetxt(out / (name + '_histogram.csv'), np.column_stack((np.arange(256), hist)),
                   delimiter=',', header='dn,pixel_count', comments='', fmt='%d')
        np.save(out / (name + '_saturation_mask.npy'), plane == 255, allow_pickle=False)
        edge = np.zeros(plane.shape, dtype=bool)
        edge[:8] = True; edge[-8:] = True; edge[:,:8] = True; edge[:,-8:] = True
        report['green_stats'][name]['edge_band_8px_stats'] = stats(plane[edge])
        report['green_stats'][name]['display_white_dn'] = white
        yy, xx = np.nonzero(plane == 255)
        report['green_stats'][name]['saturation_bbox_xyxy'] = ([int(xx.min()), int(yy.min()),
            int(xx.max()+1), int(yy.max()+1)] if len(xx) else None)
    report['source_files_unchanged'] = (sha(a.metadata) == info['metadata_sha256'] and
                                       sha(info['file']) == info['sha256'])
    if not report['source_files_unchanged']:
        raise AssertionError('Source changed')
    (out / 'pilot_metrics.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'out': str(out.resolve()), 'raw_stats': report['raw_stats'],
                      'green_stats': report['green_stats'], 'crc32': info['crc32']}, indent=2))


if __name__ == '__main__':
    main()
