"""Independent roundtrip/numerical checks of real derived RAW data and source preservation."""
import argparse
import hashlib
import json
from pathlib import Path
from project_paths import local_file

import numpy as np


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--out',type=Path,help='New verification JSON path; existing records are not overwritten')
    args=parser.parse_args()
    root=args.directory
    dataset=json.loads((root/'dataset.json').read_text(encoding='utf-8'))
    groups=json.loads((root/'groups.json').read_text(encoding='utf-8'))
    inputs=json.loads((root/'input_manifest.json').read_text(encoding='utf-8'))
    outputs=json.loads((root/'output_manifest.json').read_text(encoding='utf-8'))
    for name,entry in inputs.items():
        p=local_file(name)
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
    for name,entry in outputs.items():
        p=root/name
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
    assert dataset['plane_order']==['B','G1','G2','R'] and dataset['bayer_pattern']=='BGGR'
    offsets={'B':(0,0),'G1':(0,1),'G2':(1,0),'R':(1,1)}
    darks={};dark64={}
    for folder in sorted((root/'dark_references').iterdir()):
        m=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
        stack=[]
        for source in m['source_frames']:
            p=local_file(source['raw_file'])
            assert sha(p)==source['raw_sha256']
            assert sha(local_file(source['metadata']))==source['metadata_sha256']
            sm=json.loads(local_file(source['metadata']).read_text(encoding='utf-8'))
            assert sm['exposure_readback_code']==m['exposure_code'] and sm['gain_readback_register']==0
            stack.append(np.fromfile(p,dtype=np.uint8).reshape(640,800))
        # An integer sum is an independent reference for the saved mean.
        stack=np.stack(stack)
        mean64=stack.sum(axis=0,dtype=np.uint16).astype(np.float64)/len(stack)
        mean32=mean64.astype(np.float32)
        sample_std=np.sqrt(((stack.astype(np.float64)-mean64)**2).sum(axis=0)/(len(stack)-1)).astype(np.float32)
        with np.load(folder/'dark_reference.npz',allow_pickle=False) as z:
            assert np.array_equal(z['mean_mosaic_dn'],mean32)
            assert np.allclose(z['temporal_sample_std_mosaic_dn'],sample_std,atol=1e-6,rtol=1e-6)
            assert np.array_equal(z['zero_count_mosaic'],(stack==0).sum(axis=0))
            for i,(_, (y,x)) in enumerate(offsets.items()):
                assert np.array_equal(z['mean_bggr_planes_dn'][i],mean32[y::2,x::2])
        darks[m['exposure_code']]=mean32;dark64[m['exposure_code']]=mean64
    negative=0;maximum_error=0.0;checked=[]
    for record in dataset['records']:
        source=local_file(record['source_raw_file'])
        assert sha(source)==record['source_raw_sha256']
        assert sha(local_file(record['source_metadata']))==record['source_metadata_sha256']
        raw=np.fromfile(source,dtype=np.uint8).reshape(640,800)
        code=record['exposure_code']
        expected=np.subtract(raw.astype(np.float32),darks[code],dtype=np.float32)
        truth64=raw.astype(np.float64)-dark64[code]
        with np.load(root/record['npz_file'],allow_pickle=False) as z:
            a=z['corrected_mosaic_dn'];planes=z['bggr_planes_dn']
            assert a.dtype==np.float32 and a.shape==(640,800)
            assert planes.dtype==np.float32 and planes.shape==(4,320,400)
            assert np.array_equal(a,expected)
            rebuilt=np.empty_like(a)
            for i,(_, (y,x)) in enumerate(offsets.items()):
                assert np.array_equal(planes[i],a[y::2,x::2])
                rebuilt[y::2,x::2]=planes[i]
            assert np.array_equal(rebuilt,a)
            for key,mask in [('raw_zero_mask',raw==0),('raw_saturated_mask',raw==255),
                             ('negative_after_dark_mask',expected<0)]:
                assert z[key].dtype==np.bool_ and np.array_equal(z[key],mask)
            n=int(np.sum(expected<0));negative+=n
            assert record['statistics']['negative_samples']==n
            error=float(np.max(np.abs(a.astype(np.float64)-truth64)))
            maximum_error=max(maximum_error,error)
            assert error<=3.1e-5
        checked.append(record['npz_file'])
    expected_counts={'repeat40_before_step':7,'repeat40_after_step':13,'response20':3,'response10':3,'return40':3}
    assert {k:v['frames'] for k,v in groups.items()}==expected_counts
    grouped=[path for v in groups.values() for path in v['npz_files']]
    assert len(grouped)==len(set(grouped))==29 and set(grouped)==set(checked)
    for record in dataset['records']:
        expected_group=record['source_group']
        if expected_group=='repeat40':
            expected_group='repeat40_before_step' if record['source_group_frame_number_one_based']<=7 else 'repeat40_after_step'
        assert record['cohort']==expected_group
        assert record['npz_file'] in groups[expected_group]['npz_files']
    assert negative==dataset['negative_samples_retained']==15
    assert dataset['global_minimum_dn']==-3.0
    result={'passed':True,'verifier_sha256':sha(Path(__file__)),
        'actual_frames_checked':len(checked),'matched_dark_references_checked':len(darks),
        'original_files_hash_unchanged':len(inputs),'derived_manifest_files_hash_pass':len(outputs),
        'float32_subtraction_exact_to_saved_dark':True,'all_four_planes_reconstruct_mosaic_exactly':True,
        'quality_masks_exact':True,'cohort_assignment_and_disjointness_pass':True,
        'negative_samples_preserved':negative,'minimum_dn':-3.0,
        'maximum_abs_error_from_float64_rational_dark_dn':maximum_error,
        'note':'Checks use actual saved captures; the expected count of 15 negatives applies to this reviewed dataset.'}
    path=args.out or root/'verification.json'
    if path.exists():
        parser.error('Verification output exists; pass --out with a new JSON filename')
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
