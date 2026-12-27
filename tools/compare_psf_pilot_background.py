"""Offline, unregistered comparison of one measured pilot and partial background."""
import argparse
import json
from pathlib import Path
import struct
import zlib

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from psf_common import checked_frame, greens, sha, stats, signed_response
from analyze_stability_response import config


def inspect_wire(path):
    data=path.read_bytes(); offset=0; complete=[]; partial=None
    header=struct.Struct('<8sHHIIII')
    while True:
        pos=data.find(b'OVCAP1\r\n',offset)
        if pos<0:break
        if len(data)-pos<header.size:
            partial={'partial_header_bytes':len(data)-pos};break
        magic,version,kind,ml,dl,mc,dc=header.unpack_from(data,pos)
        if version!=1 or ml>65536 or dl>4194304:
            offset=pos+1;continue
        start=pos+header.size; end=start+ml+dl
        if end>len(data):
            partial={'kind':kind,'expected_metadata_bytes':ml,'expected_payload_bytes':dl,
                     'received_payload_bytes':max(0,len(data)-start-ml),
                     'partial_packet_bytes':len(data)-pos};break
        meta=data[start:start+ml];payload=data[start+ml:end]
        complete.append({'kind':kind,'payload_bytes':dl,
            'metadata_crc_pass':zlib.crc32(meta)&0xffffffff==mc,
            'payload_crc_pass':zlib.crc32(payload)&0xffffffff==dc})
        offset=end
    return {'wire_bytes':len(data),'complete_packets':complete,'trailing_partial_packet':partial,
            'complete_image_packets':sum(x['kind']==2 for x in complete)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--point',type=Path,required=True)
    p.add_argument('--background',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    raw,pm,pi=checked_frame(a.point)
    point=greens(raw)
    paths=sorted(a.background.glob('frame_*.json'))
    if len(paths)<2:raise ValueError('Need >=2 complete background frames')
    backgrounds=[];br=[]
    sources=[a.point,Path(pi['file'])]
    for path in paths:
        b,m,info=checked_frame(path)
        if config(m)!=config(pm) or m['exposure_readback_code']!=pm['exposure_readback_code']:
            raise ValueError('Point/background settings differ')
        backgrounds.append(greens(b));br.append(info)
        sources.extend([path,Path(info['file'])])
    session_path=a.background/'session.json'
    sources.append(session_path)
    session=json.loads(session_path.read_text(encoding='utf-8'))
    if session.get('group')!='background_before' or not session.get('hardware_confirmation'):
        raise ValueError('Source-blocked confirmation missing')
    hashes={str(x.resolve()):sha(x) for x in sources}
    a.out.mkdir(parents=True,exist_ok=False)
    report={'type':'paused_partial_background_vs_single_pilot; not a formal PSF calibration',
        'exposure_code':pm['exposure_readback_code'],'gain_register':pm['gain_readback_register'],
        'point_pilot_frames':1,'background_complete_frames_used':len(paths),
        'background_requested_frames':session['requested_frames'],
        'background_attempted_frames_at_checkpoint':session['attempted_frames'],
        'interrupted_background_attempts':sum(not x['complete'] for x in session['attempts']),
        'formal_point_repeats_captured':0,'post_background_captured':0,
        'G1_index':'raw[0::2,1::2]','G2_index':'raw[1::2,0::2]',
        'green_shape_hw':[320,400],'dtype_signed':'float64','source_point':pi,
        'background_frames':br,'input_sha256':hashes,'planes':{},
        'processing':{'registration':False,'frame_normalization':False,'denoising':False,
            'white_balance':False,'gamma':False,'negative_clipping':False,'unit_sum_normalization':False},
        'limitations':['Single pilot, no point-source temporal stability estimate.',
            'Only 4/5 intended pre-background frames complete; no post-background comparison.',
            'Background subtraction retains coordinates and negatives; no bad-pixel removal.',
            'Visual structure does not by itself establish encoding quality or shift invariance.']}
    for k in ('G1','G2'):
        stack=np.stack([b[k] for b in backgrounds])
        mean,per,h=signed_response(point[k][None],stack)
        std=stack.astype(np.float64).std(0,ddof=1)
        arrays={'background_'+k+'_partial_mean_dn':mean,'background_'+k+'_partial_std_dn':std,
                'point_pilot_'+k+'_raw_uint8':point[k],'pilot_minus_background_'+k+'_signed_dn':h}
        for name,arr in arrays.items():
            fp=a.out/(name+'.npy');np.save(fp,arr,allow_pickle=False)
            check=np.load(fp,allow_pickle=False)
            assert check.shape==(320,400) and check.dtype==arr.dtype
            assert np.array_equal(check,arr) and np.isfinite(check).all()
        white=max(float(np.percentile(point[k],99.9)),float(np.percentile(mean,99.9)),1)
        limit=max(float(np.percentile(np.abs(h),99.5)),1)
        fig,axes=plt.subplots(1,3,figsize=(16,5.3),layout='constrained')
        for ax,img,title in zip(axes[:2],[mean,point[k]],[f'Blocked source: background mean ({len(paths)} frames)','Source on: single pilot']):
            im=ax.imshow(img,cmap='gray',vmin=0,vmax=white,interpolation='nearest')
            ax.set(title=title,xlabel='Green-plane x',ylabel='Green-plane y')
        fig.colorbar(im,ax=list(axes[:2]),shrink=.8,label=f'DN; shared display range 0..{white:g}')
        im=axes[2].imshow(h,cmap='coolwarm',vmin=-limit,vmax=limit,interpolation='nearest')
        axes[2].set(title='Pilot minus background: signed, no clipping',xlabel='Green-plane x',ylabel='Green-plane y')
        fig.colorbar(im,ax=axes[2],shrink=.8,label=f'DN; signed display range +/-{limit:g}')
        fig.suptitle(f'{k} / exposure code {pm["exposure_readback_code"]}, gain 0 / no gamma, WB, alignment or filtering')
        fig.savefig(a.out/(k+'_background_point_difference.png'),dpi=120);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,7))
        im=ax.imshow(h,cmap='coolwarm',vmin=-limit,vmax=limit,interpolation='nearest')
        ax.set(title=k+' pilot - partial background (signed DN; preliminary)',xlabel='x',ylabel='y')
        fig.colorbar(im,ax=ax,label=f'DN; display +/-{limit:g}, stored data not clipped')
        fig.tight_layout();fig.savefig(a.out/(k+'_difference_detail.png'),dpi=120);plt.close(fig)
        d={'point_stats':stats(point[k]),'background_mean_stats':stats(mean),
           'background_individual_mean_dn':stack.mean((1,2)).tolist(),
           'mean_background_temporal_std_dn':float(std.mean()),'difference_stats':stats(h),
           'negative_difference_count':int((h<0).sum()),
           'negative_difference_fraction':float((h<0).mean()),
           'difference_p1_dn':float(np.percentile(h,1)),'difference_p99_dn':float(np.percentile(h,99)),
           'signed_total_dn_sum':float(h.sum()),'raw_display_white_dn':white,
           'difference_display_limit_dn':limit}
        means=stack.mean((1,2)); net=float(h.mean()); spread=float(np.ptp(means))
        d['background_mean_peak_to_peak_dn']=spread
        d['background_frame_mean_cv_percent_ddof1']=float(means.std(ddof=1)/means.mean()*100)
        d['background_mean_range_over_abs_net_mean']=spread/abs(net) if net else None
        d['background_change_large_relative_to_net_signal']=bool(spread>.1*abs(net))
        d['interpretation']='Source signal and background drift are not independently separated by one point pilot. Do not infer PSF stability or force a normalized kernel.'
        fig,axes=plt.subplots(2,2,figsize=(11,8),layout='constrained')
        for i,ax in enumerate(axes.ravel()):
            if i>=len(stack):ax.axis('off');continue
            im=ax.imshow(stack[i],cmap='gray',vmin=0,vmax=white,interpolation='nearest')
            ax.set(title=f'Background {i+1}: mean={means[i]:.4f} DN',xlabel='x',ylabel='y')
        fig.colorbar(im,ax=list(axes.ravel()),shrink=.8,label=f'DN; same display range 0..{white:g}')
        fig.suptitle(k+' first four complete background frames; no normalization')
        fig.savefig(a.out/(k+'_background_frames_same_scale.png'),dpi=120);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8,4))
        ax.plot(np.arange(1,len(means)+1),means,'o-',label='Blocked source / background')
        ax.axhline(float(point[k].mean()),color='tab:orange',linestyle='--',label='Earlier source-on pilot')
        ax.set(xlabel='Complete background frame index',ylabel='Whole-plane mean DN',
               title=k+' background variation; point and background not simultaneous')
        ax.grid(alpha=.3);ax.legend();fig.tight_layout()
        fig.savefig(a.out/(k+'_background_mean_curve.png'),dpi=120);plt.close(fig)
        y,x=np.unravel_index(point[k].argmax(),point[k].shape)
        d['raw_point_maximum_location_green_xy']=[int(x),int(y)]
        d['background_at_raw_point_maximum_dn']=float(mean[y,x])
        d['difference_at_raw_point_maximum_dn']=float(h[y,x])
        report['planes'][k]=d
    report['wire_log_inspection']=inspect_wire(a.background/'wire.bin')
    report['source_files_unchanged']=all(sha(Path(path))==digest for path,digest in hashes.items())
    assert report['source_files_unchanged']
    (a.out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'out':str(a.out),'planes':report['planes'],
                     'source_files_unchanged':report['source_files_unchanged'],
                     'wire_log_inspection':report['wire_log_inspection']},indent=2))


if __name__=='__main__':
    main()
