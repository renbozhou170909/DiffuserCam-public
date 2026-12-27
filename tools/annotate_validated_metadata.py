"""Create separate host-validated metadata; preserve original acquisition JSON and RAW."""
import argparse
import hashlib
import json
from pathlib import Path
from project_paths import bayer_config, local_file, frame_metadata

from analyze_raw8 import load_frame
from analyze_stability_response import config

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('groups',nargs='+',type=Path)
    p.add_argument('--bayer-report',type=Path,default=ROOT/'evidence/bggr.json')
    args=p.parse_args()
    proof=json.loads(args.bayer_report.read_text(encoding='utf-8'))
    if proof.get('bayer_verified_by_this_test') is not True or proof.get('empirical_candidate') != 'BGGR':
        p.error('Requires actual positive RGB/dark BGGR verification')
    reference=bayer_config(proof)
    proof_sha=hashlib.sha256(args.bayer_report.read_bytes()).hexdigest()
    count=0
    for folder in args.groups:
        out=folder/'validated_metadata'
        out.mkdir(exist_ok=False)
        paths=list(frame_metadata(folder))
        if not paths:
            raise ValueError('No actual frame metadata: '+str(folder))
        for path in paths:
            _,meta,info=load_frame(path)
            if config(meta) != config(reference):
                raise ValueError('Device/window/orientation/gain/clock differs from RGB validation: '+str(path))
            if meta.get('geometry_matches_requested') is not True:
                raise ValueError('Independent geometry missing or failed: '+str(path))
            original=path.read_bytes()
            meta['firmware_bayer_verified']=meta.get('bayer_verified')
            meta['bayer_pattern']='BGGR'
            meta['bayer_verified']=True
            meta['bayer_pattern_status']='host validated: RGB/dark empirical proof plus matching capture configuration'
            meta['raw_file']='../'+meta['raw_file']
            meta['host_validation']={'original_acquisition_metadata':str(path.resolve()),
                'original_metadata_sha256':hashlib.sha256(original).hexdigest(),
                'raw_sha256':info['sha256'],'bayer_proof':str(args.bayer_report.resolve()),
                'bayer_proof_sha256':proof_sha,
                'scope':'Exported CFA coordinates with matching device/firmware/RAW window/clocks/gain/orientation; exposure code may vary.',
                'original_metadata_modified':False,'raw_modified':False}
            (out/path.name).write_text(json.dumps(meta,indent=2),encoding='utf-8')
            count+=1
    print(json.dumps({'host_validated_metadata_files':count,'bayer_pattern':'BGGR','originals_modified':False}))


if __name__=='__main__':
    main()
