"""Make an explicitly unvalidated effective point response from paused data.

No serial access, registration, per-frame scaling, normalization or reconstruction.
"""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path
from project_paths import local_file

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from psf_common import checked_frame, greens, signed_response, sha, stats
from analyze_stability_response import config


def plot(out, name, a, title, signed=False):
    fig,ax=plt.subplots(figsize=(9,7))
    if signed:
        white=max(float(np.percentile(np.abs(a),99.5)),.1)
        im=ax.imshow(a,cmap='coolwarm',vmin=-white,vmax=white,interpolation='nearest')
        label=f'Signed DN; display +/-{white:g}; saved measurement not clipped'
    else:
        white=max(float(np.percentile(a,99.5)),.1)
        im=ax.imshow(a,cmap='gray',vmin=0,vmax=white,interpolation='nearest')
        label=f'DN; display 0..{white:g}; negative values black for display only'
    ax.set(title=title,xlabel='Exported green-plane x',ylabel='Exported green-plane y')
    fig.colorbar(im,ax=ax,label=label)
    fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=120);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    root=a.root.resolve();out=a.out.resolve()
    if out.exists():p.error('Use a new output directory')
    setup=json.loads((root/'experiment_setup.json').read_text(encoding='utf-8'))
    working=json.loads((root/'working_settings.json').read_text(encoding='utf-8'))
    pp=local_file(working['selected_pilot_metadata'])
    raw,pm,pi=checked_frame(pp);point=greens(raw)
    bp=sorted((root/'background_before').glob('*/frame_*.json'))
    if len(bp)<2:raise ValueError('Need >=2 saved background frames')
    frames=[];records=[];metas=[]
    inputs=[pp,Path(pi['file']),root/'experiment_setup.json',root/'working_settings.json']
    for path in bp:
        b,m,r=checked_frame(path)
        if config(m)!=config(pm) or m['exposure_readback_code']!=pm['exposure_readback_code']:
            raise ValueError('Pilot/background settings differ')
        frames.append(greens(b));records.append(r);metas.append(m)
        inputs.extend([path,Path(r['file'])])
    sessions=sorted((root/'background_before').glob('*/session.json'))
    for path in sessions:
        session=json.loads(path.read_text(encoding='utf-8'))
        if session.get('group')!='background_before' or not session.get('hardware_confirmation'):
            raise ValueError('Unconfirmed background acquisition')
    inputs+=sessions
    for path in sorted((root/'logs').glob('pause_*_background_before.json')):
        if path.exists():inputs.append(path)
    hashes={str(x.resolve()):sha(x) for x in inputs}
    out.mkdir(parents=True,exist_ok=False)
    outputs={};metrics={};rows=[]
    def save(name,arr):
        path=out/(name+'.npy');np.save(path,arr,allow_pickle=False)
        b=np.load(path,allow_pickle=False)
        assert b.shape==arr.shape and b.dtype==arr.dtype and np.array_equal(b,arr) and np.isfinite(b).all()
        outputs[path.name]={'shape':list(arr.shape),'dtype':str(arr.dtype),'sha256':sha(path)}
    for k in ('G1','G2'):
        bg=np.stack([x[k] for x in frames])
        b,per,h=signed_response(point[k][None],bg)
        sensitivity=point[k].astype(np.float64)[None]-bg.astype(np.float64)
        save('background_before_'+k+'_raw_uint8',bg)
        save('background_before_'+k+'_mean',b)
        save('background_before_'+k+'_std_dn',bg.astype(np.float64).std(0,ddof=1))
        save('background_'+k+'_used',b)
        save('point_'+k+'_raw_uint8',point[k][None])
        save('point_'+k+'_mean',point[k].astype(np.float64))
        save('point_'+k+'_signed_per_frame_dn',per)
        save('psf_'+k+'_signed_dn',h)
        save('psf_'+k+'_background_reference_sensitivity_dn',sensitivity)
        # Independently reread original bytes and recompute the exact parity/mean.
        y,x=(0,1) if k=='G1' else (1,0)
        exact_p=np.fromfile(pi['file'],dtype=np.uint8).reshape(640,800)[y::2,x::2].astype(np.float64)
        exact_b=np.stack([np.fromfile(r['file'],dtype=np.uint8).reshape(640,800)[y::2,x::2]
                          for r in records]).mean(0,dtype=np.float64)
        assert np.array_equal(np.load(out/('psf_'+k+'_signed_dn.npy')),exact_p-exact_b)
        negative=int((h<0).sum());ref_means=bg.mean((1,2));norm=float(np.linalg.norm(h))
        metrics[k]={'point_raw_stats':stats(point[k]),'background_mean_stats':stats(b),
            'signed_response_stats':stats(h),'negative_count':negative,
            'negative_fraction':negative/h.size,'signed_total_dn_sum':float(h.sum()),
            'background_individual_mean_dn':ref_means.tolist(),
            'background_mean_range_dn':float(np.ptp(ref_means)),
            'background_range_over_abs_net_mean':float(np.ptp(ref_means)/abs(h.mean())) if h.mean()!=0 else None,
            'background_reference_sensitivity':[
                {'background_index':i,'net_mean_dn':float(q.mean()),
                 'relative_l2_to_all_background_mean':float(np.linalg.norm(q-h)/norm) if norm else None,
                 'minimum_dn':float(q.min()),'maximum_dn':float(q.max())}
                for i,q in enumerate(sensitivity)],
            'point_temporal_std_dn':None,'point_temporal_cv':None,
            'reason_temporal_statistics_unavailable':'Only one point-source pilot at selected exposure',
            'background_compatible_verified':False,'unit_sum_kernel_generated':False}
        plot(out,'psf_'+k+'_display_only',h,k+' provisional response / 1 point, '+str(len(bg))+' backgrounds')
        plot(out,'psf_'+k+'_signed_preview',h,k+' signed response / negatives retained',True)
        plot(out,'background_'+k+'_preview',b,k+' partial pre-background mean')
        plot(out,'point_'+k+'_preview',point[k],k+' single raw point pilot')
        plot(out,'psf_'+k+'_fixed_detail',h[80:240,100:300],
             k+' fixed detail / original offset x=100,y=80',True)
        for g,arr,rr in [('point',point[k][None],[pi]),('background_before',bg,records)]:
            for i,(q,r) in enumerate(zip(arr,rr)):
                rows.append({'group':g,'plane':k,'index':i,'frame_id':r['frame_id'],
                    'host_received_at':r['host_received_at'],'sensor_timestamp_us':r['sensor_timestamp_us'],
                    'exposure_code':r['exposure_code'],'gain_register':r['gain_register'],
                    'crc32':r['crc32'],'sha256':r['sha256'],**stats(q)})
    with (out/'frame_metrics.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    preserved=all(sha(Path(path))==digest for path,digest in hashes.items())
    assert preserved
    manifest={'created_at':dt.datetime.now().astimezone().isoformat(),
        'classification':'Provisional measured effective point response; background consistency not verified',
        'formal_psf_calibration_passed':False,'eligible_for_reconstruction_as_validated_psf':False,
        'capture_remains_paused':True,'source_setup':setup,'working_settings':working,
        'measurement_point_frames':1,'background_before_frames':len(frames),
        'background_after_frames':0,'input_sha256':hashes,'output_arrays':outputs,
        'processing':{'background':'mean of all four complete pre-background frames, including suspect frame; diagnostic only',
            'formula':'float64(point_G1) - mean(float64(background_G1)); G2 independently',
            'units':'sensor digital numbers (DN), not absolute optical flux',
            'negative_values_retained':True,'registration':False,'denoising':False,
            'frame_normalization':False,'white_balance':False,'gamma':False,
            'full_shape_hw':[320,400],'coordinate_origin':'upper left of exported green plane',
            'flip_rotation_or_center_shift_applied':False,'OTF_generated':False,
            'normalization':'none; unit-sum withheld because background consistency unverified'},
        'metrics':metrics,'raw_and_acquisition_json_unchanged':preserved,
        'verification':{'independent_raw_byte_recompute_exact':True,
            'saved_arrays_reloaded_shape_dtype_finite_exact':True},
        'software':{'script':str(Path(__file__).resolve()),'script_sha256':sha(__file__),
            'psf_common_sha256':sha(Path(__file__).with_name('psf_common.py'))},
        'limits':{'pinhole_diameter_measured':False,'field_shift_invariance_tested':False,
            'radiometric_linearity_verified':False,'strictly_monochromatic':False,
            'point_temporal_stability_tested':False,'post_background_consistency_tested':False},
        'visual_review':'Third pre-background frame has structure resembling source-on pattern; possible occlusion/leakage/state change, not a proven cause.',
        'unavailable_files':{'psf_G1_temporal_std_dn.npy':'Cannot estimate with one point frame; no fabricated zeros.',
            'background_after_G1_mean.npy':'Not acquired.',
            'psf_G1_unit_sum.npy':'Withheld: background reliability not established.'}}
    (out/'calibration_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (out/'REPORT_zh.txt').write_text(
        '临时有效点源响应：仅供观察，尚未通过正式 PSF 标定\n\n'
        '使用曝光码 320、增益 0 的 1 张点源试拍和 4 张完整前背景。正式点源重复序列、后背景尚未采集。\n'
        'G1/G2 独立按 float64 扣背景，保留完整 320×400 坐标和负值；没有配准、降噪、白平衡、Gamma 或逐帧归一化。\n'
        'G1 净均值 %.6f DN，最小 %.3f、最大 %.3f DN，负值 %d 个。\n'
        '背景各帧 G1 均值为 %s DN。第 3 张背景可见与出光图相似的结构，背景相容性尚未确认，不能自动归因于某一个硬件原因。\n'
        '所有背景均保留并纳入这张诊断均值，未静默排除。另存逐个背景作为参照的敏感性数组，不能将其标准差误当作点源时间噪声。\n'
        '未生成单位和内核：现有背景可靠性不足，不能通过截零和归一化制造通过结果。点源只有一帧，时间标准差和稳定性无法估计。\n'
        '原始 RAW/JSON 哈希不变，导出数组已回读并从原始字节独立复算核对。PNG 的显示截断不改变 NPY 测量值。\n'
        '下一步最有价值的动作：恢复时先确认遮挡是否稳定有效，再检验背景重复性；目前采集继续暂停。\n\n'
        '离线复现：python tools/make_provisional_psf.py "%s" --out "新的输出目录"\n'
        %(metrics['G1']['signed_response_stats']['mean_dn'],metrics['G1']['signed_response_stats']['minimum_dn'],
          metrics['G1']['signed_response_stats']['maximum_dn'],metrics['G1']['negative_count'],
          str(metrics['G1']['background_individual_mean_dn']),str(root)),encoding='utf-8')
    print(json.dumps({'out':str(out),'point_frames':1,'background_frames':len(frames),
        'G1':metrics['G1'],'formal_psf_calibration_passed':False,
        'raw_and_acquisition_json_unchanged':preserved},indent=2))


if __name__=='__main__':
    main()
