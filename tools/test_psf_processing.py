"""Explicit synthetic checks; outputs stay outside measured capture directories."""
import datetime as dt
import json
from pathlib import Path

import numpy as np

from psf_common import ROOT, reshape_raw8, greens, signed_response, unit_sum_candidate


def main():
    out = ROOT / 'runs/tests' / ('psf_processing_' + dt.datetime.now().strftime('%Y%m%d_%H%M%S'))
    out.mkdir(parents=True, exist_ok=False)
    raw = np.arange(512000, dtype=np.int64).astype(np.uint8).reshape(640, 800)
    assert np.array_equal(reshape_raw8(raw.tobytes()), raw)
    for data in (raw.tobytes()[:-1], raw.tobytes() + b'\x00'):
        try:
            reshape_raw8(data)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid RAW length accepted')
    g = greens(raw)
    assert g['G1'].shape == g['G2'].shape == (320, 400)
    assert np.array_equal(g['G1'], raw[0::2,1::2])
    assert np.array_equal(g['G2'], raw[1::2,0::2])
    # uint8 inputs must be converted before subtraction, including negative results.
    bg = np.full((5,320,400), 10, dtype=np.uint8)
    point = np.full((10,320,400), 9, dtype=np.uint8)
    point[:,100:110,200:210] = 25
    b, per, h = signed_response(point, bg)
    assert h.dtype == np.float64 and h.min() == -1 and h.max() == 15
    assert per.shape == (10,320,400) and b.shape == h.shape == (320,400)
    pos, unit, total = unit_sum_candidate(h)
    assert total == 1500 and abs(unit.sum()-1) < 1e-12
    assert h.min() == -1 and pos.min() == 0  # Original signed values retained.
    for name, arr in [('background',b),('per_frame_signed',per),('psf_signed',h),('unit_sum',unit)]:
        p = out / (name + '.npy')
        np.save(p,arr,allow_pickle=False)
        saved=np.load(p,allow_pickle=False)
        assert saved.shape == arr.shape and saved.dtype == arr.dtype
        assert np.isfinite(saved).all() and np.array_equal(saved,arr)
    for bad in (np.zeros((320,400)), np.full((320,400),-1.), np.full((320,400),np.nan)):
        try:
            unit_sum_candidate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid unit-sum candidate accepted')
    report={'synthetic_data_only':True,'passed':True,'measured_data':False,
            'checks':['RAW length/reshape including malformed lengths','BGGR G1/G2 exact extraction',
                      'uint8-safe floating subtraction','negative measurements retained',
                      'shape/dtype/finiteness','unit-sum normalization and invalid denominator guards',
                      'saved arrays reloaded exactly'],'directory':str(out)}
    (out/'test_result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
