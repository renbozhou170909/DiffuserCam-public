"""Synthetic checks of PSF batch math; never writes to measured capture folders."""
import datetime as dt
import json
from pathlib import Path

import numpy as np
from process_psf_batch import background_check,response_metrics,highpass
from psf_common import signed_response,unit_sum_candidate


def main():
    rng=np.random.default_rng(1701);shape=(320,400)
    before=10+rng.normal(0,.2,(5,*shape));after=10+rng.normal(0,.2,(5,*shape))
    yy,xx=np.indices(shape)
    # Explicit four-pixel-period texture supplies a known high-pass positive control.
    true_h=3+10*np.exp(-((yy-160)**2+(xx-200)**2)/5000)+np.cos(np.pi*xx/2)
    scales=np.linspace(.999,1.001,10)
    point=10+scales[:,None,None]*true_h+rng.normal(0,.2,(10,*shape))
    good=background_check(before,point,after)
    assert good['compatible']
    assert not background_check(before,point,after+1)['compatible']
    unstable=before.copy();unstable[2]+=1
    assert not background_check(unstable,point,after)['compatible']
    b,per,h=signed_response(point,np.concatenate([before,after]))
    records=[{'sensor_timestamp_us':i*45000000} for i in range(10)]
    m=response_metrics(point,np.concatenate([before,after]),per,h,records)
    json.dumps(m,allow_nan=False)  # All reported diagnostics must be JSON-safe.
    expected=per.sum((1,2));cv=expected.std(ddof=1)/expected.mean()*100
    assert np.array_equal(np.asarray(m['per_frame_total_signal_dn_sum']),expected)
    assert m['cv_percent_ddof1']==cv and m['stability_screen_pass']
    assert m['highpass_texture_to_mean_noise_rms']>2
    assert np.allclose(highpass(np.ones(shape)),0)
    positive,unit,total=unit_sum_candidate(h)
    assert abs(unit.sum()-1)<1e-12 and np.array_equal(positive,np.maximum(h,0))
    out=Path(__file__).resolve().parents[1]/'runs/tests'/('psf_batch_math_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S'))
    out.mkdir(parents=True,exist_ok=False)
    np.save(out/'synthetic_signed_psf.npy',h,allow_pickle=False)
    assert np.array_equal(np.load(out/'synthetic_signed_psf.npy'),h)
    result={'synthetic_only':True,'passed':True,'background_compatibility_pass_and_fail_guards':True,
        'within_background_instability_guard':True,'energy_cv_ddof1_independently_verified':True,
        'negative_safe_subtraction_and_unit_sum':True,'highpass_flat_field_zero':True,
        'saved_array_exact':True,'not_validation_of_measured_camera_or_PSF':True}
    (out/'test_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'directory':str(out),**result},indent=2))


if __name__=='__main__':main()
