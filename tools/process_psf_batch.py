"""Reproduce a confirmed measured 5+10+5 BGGR PSF batch entirely offline."""
import argparse
import csv
import datetime as dt
import json
import platform
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from psf_common import checked_frame, greens, sha, stats, signed_response, unit_sum_candidate
from analyze_stability_response import config

GROUPS = ('background_before','point','background_after')
EXPECTED = {'background_before':5,'point':10,'background_after':5}


def read_group(root, name):
    frames, metadata, records, failures, sessions = [], [], [], [], []
    selection_path=root/'batch_selection.json'
    selection=json.loads(selection_path.read_text(encoding='utf-8')) if selection_path.exists() else {}
    allowed=selection.get(name,{}).get('include_batches')
    for p in sorted((root/name).glob('*/session.json')):
        s=json.loads(p.read_text(encoding='utf-8'))
        if s.get('group') != name or not s.get('hardware_confirmation'):
            raise ValueError('Missing actual hardware-stage confirmation: '+str(p))
        sessions.append({'file':str(p),'attempted':s['attempted_frames'],
                         'complete':s['complete_frames'],'valid':s['valid_frames'],
                         'failed_or_interrupted':s['failed_or_interrupted_attempts'],
                         'error':s.get('error'),'confirmation':s['hardware_confirmation'],
                         'selected_for_processing':allowed is None or p.parent.name in allowed,
                         'valid_at_capture_checkpoint':s.get('valid_frames'),
                         'interruption_inferred_from_attempts':sum(not v.get('complete') for v in s.get('attempts',[]))})
    if not sessions:
        raise ValueError('No confirmed stage sessions: '+name)
    for p in sorted((root/name).glob('*/frame_*.json')):
        if allowed is not None and p.parent.name not in allowed:
            continue
        try:
            raw,m,r=checked_frame(p)
            frames.append(greens(raw)); metadata.append(m); records.append(r)
        except Exception as e:
            failures.append({'metadata':str(p),'reason':str(e)})
    if len(frames)<2:
        raise ValueError('Need at least two valid measured frames for '+name)
    arrays={k:np.stack([x[k] for x in frames]) for k in ('G1','G2')}
    return arrays,metadata,records,failures,sessions


def highpass(a):
    p=np.pad(a,((0,0),)*(a.ndim-2)+((1,1),(1,1)),mode='reflect')
    low=np.zeros_like(a,dtype=np.float64)
    h,w=a.shape[-2:]
    for y,wy in enumerate((1,2,1)):
        for x,wx in enumerate((1,2,1)):
            low+=wy*wx*p[...,y:y+h,x:x+w]/16
    return a-low


def background_check(before, point, after):
    a=before.astype(np.float64); b=after.astype(np.float64); p=point.astype(np.float64)
    am=a.mean(0); bm=b.mean(0); delta=bm-am
    predicted=float(np.sqrt(np.mean(a.var(0,ddof=1)/len(a)+b.var(0,ddof=1)/len(b))))
    net_mean=float(p.mean()-(a.mean()+b.mean())/2)
    mean_limit=max(.05,.03*abs(net_mean))
    rms_limit=max(.2,2*predicted)
    mean_shift=float(delta.mean()); rms=float(np.sqrt(np.mean(delta**2)))
    before_range=float(np.ptp(a.mean((1,2))));after_range=float(np.ptp(b.mean((1,2))))
    return {'compatible':abs(mean_shift)<=mean_limit and rms<=rms_limit and before_range<=mean_limit and after_range<=mean_limit,
            'after_minus_before_mean_dn':mean_shift,'difference_rms_dn':rms,
            'predicted_difference_noise_rms_dn':predicted,
            'mean_shift_limit_dn':mean_limit,'difference_rms_limit_dn':rms_limit,
            'before_frame_mean_range_dn':before_range,'after_frame_mean_range_dn':after_range,
            'criteria_note':'Experiment-specific screening: mean shift and each group frame-mean range <= max(0.05 DN,3% point net mean); spatial RMS <= max(0.2 DN,2x estimated mean-difference noise).',
            'before_frame_means_dn':a.mean((1,2)).tolist(),
            'after_frame_means_dn':b.mean((1,2)).tolist(),
            'not_an_unbiased_read_noise_measurement':True}


def response_metrics(point, background, per, h, records):
    p=point.astype(np.float64); b=background.astype(np.float64)
    energy=per.sum((1,2)); e=float(energy.mean()); sd=float(energy.std(ddof=1))
    significant=bool(e>0 and e>5*sd/np.sqrt(len(energy)))
    cv=sd/e*100 if significant else None
    ptp=float(np.ptp(energy)/e*100) if significant else None
    times=np.array([r['sensor_timestamp_us'] for r in records],dtype=np.float64)
    minutes=(times-times[0])/60e6
    # Fit a single amplitude only for diagnostics; never apply it to measurement arrays.
    denominator=float(np.sum(h*h)); hnorm=np.sqrt(denominator)
    unaligned=[]; scaled=[]; scales=[]; correlations=[]; translations=[]
    hf=np.fft.rfft2(h-h.mean())
    for q in per:
        scale=float(np.sum(q*h)/denominator) if denominator>0 else None
        scales.append(scale)
        unaligned.append(float(np.linalg.norm(q-h)/hnorm) if hnorm>0 else None)
        scaled.append(float(np.linalg.norm(q-scale*h)/max(abs(scale)*hnorm,1e-30)) if scale is not None else None)
        correlations.append(float(np.corrcoef(q.ravel(),h.ravel())[0,1]) if np.std(q)>0 and np.std(h)>0 else None)
        phase=np.fft.rfft2(q-q.mean())*np.conj(hf)
        phase/=np.maximum(np.abs(phase),1e-12)
        peak=np.array(np.unravel_index(np.argmax(np.fft.irfft2(phase,s=h.shape)),h.shape))
        peak=np.where(peak>np.array(h.shape)//2,peak-np.array(h.shape),peak)
        translations.append(peak.astype(int).tolist())
    mean_variance=p.var(0,ddof=1)/len(p)+b.var(0,ddof=1)/len(b)
    mean_noise=float(np.sqrt(mean_variance.mean()))
    texture_excess=max(float(h.var())-float(mean_variance.mean()),0)
    ph=highpass(p); bh=highpass(b); hh=highpass(h)
    hp_noise=float(np.sqrt(np.mean(ph.var(0,ddof=1)/len(p)+bh.var(0,ddof=1)/len(b))))
    hp_texture=np.sqrt(max(float(np.mean(hh**2))-hp_noise**2,0))
    positive=np.maximum(h,0); total=float(positive.sum())
    edge=np.zeros(h.shape,dtype=bool);edge[:8]=True;edge[-8:]=True;edge[:,:8]=True;edge[:,-8:]=True
    change=(energy[1:]/energy[:-1]-1)*100 if np.all(energy[:-1]>0) else None
    steps=([{'from_index':int(i),'to_index':int(i+1),'change_percent':float(change[i])}
            for i in np.flatnonzero(np.abs(change)>3)] if change is not None else [])
    border_fraction=float(positive[edge].sum()/total) if total>0 else None
    return {'roi_green_xyxy':[0,0,400,320],'roi_note':'Full exported G1/G2 window, fixed across all frames; no spatial alignment/cropping.',
            'per_frame_total_signal_dn_sum':energy.tolist(),'mean_total_signal_dn_sum':e,
            'std_total_signal_dn_sum_ddof1':sd,'mean_signal_significant_5se':significant,
            'cv_percent_ddof1':cv,'peak_to_peak_percent':ptp,
            'stability_screen_pass':significant and cv<=1 and ptp<=3 and not steps,
            'stability_threshold_note':'CV<=1%, peak-to-peak<=3%, no adjacent >3% steps; experiment screen, not universal DiffuserCam standard.',
            'adjacent_changes_percent':change.tolist() if change is not None else None,
            'steps_exceeding_3_percent':steps,'elapsed_minutes':minutes.tolist(),
            'trend_percent_per_minute':float(np.polyfit(minutes,energy,1)[0]/e*100) if significant and minutes[-1]>0 else None,
            'unaligned_relative_l2_by_frame':unaligned,
            'single_amplitude_fit_by_frame':scales,'amplitude_removed_relative_l2_by_frame':scaled,
            'unaligned_pearson_by_frame':correlations,
            'shape_note':'Compared with same-stack mean; correlations are descriptive and optimistically biased by including the tested frame. No alignment or rescaling applied to saved PSF.',
            'translation_estimation_performed':True,
            'diagnostic_integer_translation_yx_green_pixels':translations,
            'translation_note':'Integer phase correlation to same-stack mean; not subpixel accuracy. No alignment/resampling applied.',
            'mean_measurement_noise_rms_dn':mean_noise,
            'spatial_excess_texture_rms_dn':float(np.sqrt(texture_excess)),
            'spatial_texture_to_mean_noise_rms':float(np.sqrt(texture_excess)/mean_noise) if mean_noise>0 else None,
            'highpass_excess_texture_rms_dn':float(hp_texture),'highpass_mean_noise_rms_dn':hp_noise,
            'highpass_texture_to_mean_noise_rms':float(hp_texture/hp_noise) if hp_noise>0 else None,
            'texture_metric_note':'RMS h minus 3x3 binomial-smoothed h, noise estimated from independent point/background repeats divided by counts; subtract noise variance before sqrt. Diagnostic only, not proof of encoding capability.',
            'negative_signed_count':int((h<0).sum()),'signed_min_dn':float(h.min()),'signed_max_dn':float(h.max()),
            'signed_sum_dn':float(h.sum()),'positive_sum_dn':total,
            'edge_band_width_green_pixels':8,'edge_positive_signal_fraction':border_fraction,
            'edge_signed_mean_dn':float(h[edge].mean()),'edge_signed_p99_dn':float(np.percentile(h[edge],99)),
            'edge_truncation_cannot_be_ruled_out':border_fraction is None or border_fraction>.01,
            'edge_note':'Positive-only edge energy includes noise rectification bias; finite-window effects require visual/model assessment. Never claim complete PSF from this metric.',
            'point_raw_stats':stats(p),'background_raw_stats':stats(b)}


def plot_map(out, name, a, title, signed=False):
    fig,ax=plt.subplots(figsize=(9,7))
    if signed:
        limit=max(float(np.percentile(np.abs(a),99.5)),.1)
        im=ax.imshow(a,cmap='coolwarm',vmin=-limit,vmax=limit,interpolation='nearest')
        label=f'DN; display range -{limit:.3g}..{limit:.3g}; signed data retained'
    else:
        limit=max(float(np.percentile(a,99.5)),.1)
        im=ax.imshow(a,cmap='gray',vmin=0,vmax=limit,interpolation='nearest')
        label=f'DN; display range 0..{limit:.3g}; no gamma'
    ax.set(title=title,xlabel='Exported green-plane x',ylabel='Exported green-plane y')
    fig.colorbar(im,ax=ax,label=label)
    fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=120);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():
        p.error('Use a new output directory; existing calibration is immutable')
    setup=json.loads((a.root/'experiment_setup.json').read_text(encoding='utf-8'))
    working=json.loads((a.root/'working_settings.json').read_text(encoding='utf-8'))
    source_paths=[a.root/'experiment_setup.json',a.root/'working_settings.json']
    if (a.root/'batch_selection.json').exists():source_paths.append(a.root/'batch_selection.json')
    source_paths+=sorted(a.root.glob('**/*.raw'))
    source_paths+=sorted(a.root.glob('pilot/*/frame_*.json'))
    source_paths+=sorted(a.root.glob('pilot/*/session.json'))
    for g in GROUPS:
        source_paths+=sorted((a.root/g).glob('*/frame_*.json'))
        source_paths+=sorted((a.root/g).glob('*/session.json'))
        source_paths+=sorted((a.root/g).glob('*/wire.bin'))
    inputs={str(x.resolve()):sha(x) for x in source_paths}
    data={}; metas={}; records={}; failures={}; sessions={}
    for g in GROUPS:
        data[g],metas[g],records[g],failures[g],sessions[g]=read_group(a.root,g)
    configs={config(m) for ms in metas.values() for m in ms}
    codes={m['exposure_readback_code'] for ms in metas.values() for m in ms}
    if len(configs)!=1 or codes!={working['exposure_code']}:
        raise ValueError('Formal frames have mixed controls/geometry/exposure; do not average')
    a.out.mkdir(parents=True,exist_ok=False)
    outputs={}
    def save(name,arr):
        path=a.out/(name+'.npy')
        np.save(path,arr,allow_pickle=False)
        loaded=np.load(path,allow_pickle=False)
        if loaded.dtype!=arr.dtype or loaded.shape!=arr.shape or not np.array_equal(loaded,arr) or not np.isfinite(loaded).all():
            raise AssertionError('Saved/reloaded array mismatch: '+name)
        outputs[path.name]={'shape':list(arr.shape),'dtype':str(arr.dtype),'sha256':sha(path)}
    selection=(json.loads((a.root/'batch_selection.json').read_text(encoding='utf-8'))
               if (a.root/'batch_selection.json').exists() else {})
    report={'groups':{},'planes':{},'excluded_frames':failures,'batch_selection':selection}
    for g in GROUPS:
        report['groups'][g]={'expected':EXPECTED[g],'valid':len(records[g]),
            'attempted':sum(s['attempted'] for s in sessions[g]),
            'selected_attempted':sum(s['attempted'] for s in sessions[g] if s['selected_for_processing']),
            'complete':sum(s['complete'] for s in sessions[g]),
            'failed_or_interrupted':sum(max(s['failed_or_interrupted'],s['interruption_inferred_from_attempts']) for s in sessions[g]),
            'excluded_saved_frames':len(failures[g])+sum(s['complete'] for s in sessions[g] if not s['selected_for_processing']),
            'sessions':sessions[g]}
    counts_ok=all(len(records[g])==EXPECTED[g] and not failures[g] and
                  report['groups'][g]['selected_attempted']==EXPECTED[g] for g in GROUPS)
    csv_rows=[]
    for k in ('G1','G2'):
        before=data['background_before'][k]; point=data['point'][k]; after=data['background_after'][k]
        for g in GROUPS:
            save(g+'_'+k+'_raw_uint8',data[g][k])
            save(g+'_'+k+'_mean',data[g][k].mean(0,dtype=np.float64))
            save(g+'_'+k+'_std_dn',data[g][k].astype(np.float64).std(0,ddof=1))
        bc=background_check(before,point,after)
        bg=np.concatenate((before,after)) if bc['compatible'] else before
        b,per,h=signed_response(point,bg)
        save('background_'+k+'_used',b)
        save('point_'+k+'_signed_per_frame_dn',per)
        save('psf_'+k+'_signed_dn',h)
        save('psf_'+k+'_temporal_std_dn',per.std(0,ddof=1))
        # Masks mark every observed zero/255 site without deleting any sample.
        save('point_'+k+'_ever_zero_mask',(point==0).any(0))
        save('point_'+k+'_ever_saturated_mask',(point==255).any(0))
        metrics=response_metrics(point,bg,per,h,records['point'])
        hp=metrics['highpass_texture_to_mean_noise_rms']
        eligible=(counts_ok and bc['compatible'] and metrics['mean_signal_significant_5se']
                  and metrics['stability_screen_pass'] and not (point==255).any()
                  and hp is not None and hp>=2)
        normalization={'written':False,'reason':'Background/signal/saturation/stability/texture screens must pass; no forced normalization of weak or unreliable data.'}
        if eligible:
            positive,unit,total=unit_sum_candidate(h)
            save('psf_'+k+'_nonnegative_dn',positive)
            save('psf_'+k+'_unit_sum',unit)
            if abs(float(np.load(a.out/('psf_'+k+'_unit_sum.npy')).sum())-1)>1e-12:
                raise AssertionError('Unit-sum verification failed')
            normalization={'written':True,'type':'unit sum, not L2','denominator_dn_sum':total,
                           'saved_sum':float(unit.sum()),'negative_clipping_bias_acknowledged':True}
        report['planes'][k]={'background_check':bc,
            'background_used':'combined_before_after' if bc['compatible'] else 'before_only_unvalidated_candidate',
            'response':metrics,'algorithm_candidate_eligible':bool(eligible),'normalization':normalization}
        for g in GROUPS:
            for i,(q,r) in enumerate(zip(data[g][k],records[g])):
                st=stats(q)
                csv_rows.append({'group':g,'plane':k,'index':i,'frame_id':r['frame_id'],
                    'timestamp':r['host_received_at'],'sensor_timestamp_us':r['sensor_timestamp_us'],
                    'exposure_code':r['exposure_code'],'gain_register':r['gain_register'],
                    'crc32':r['crc32'],'raw_sha256':r['sha256'],
                    'corrected_total_dn_sum':float(per[i].sum()) if g=='point' else None,**st})
        plot_map(a.out,'background_'+k+'_preview',b,k+' matched background')
        plot_map(a.out,'point_'+k+'_mean_preview',point.mean(0),k+' raw point-source mean')
        plot_map(a.out,'psf_'+k+'_signed_preview',h,k+' signed effective point response',signed=True)
        plot_map(a.out,'psf_'+k+'_temporal_std_preview',per.std(0,ddof=1),k+' temporal standard deviation (ddof=1)')
        plot_map(a.out,'psf_'+k+'_detail',h[80:240,100:300],k+' fixed central detail; offset x=100,y=80',signed=True)
        fig,ax=plt.subplots(figsize=(10,4))
        ax.plot(metrics['elapsed_minutes'],metrics['per_frame_total_signal_dn_sum'],'o-')
        ax.set(xlabel='Minutes since first point frame',ylabel='Sum of signed DN / full green window',
               title=k+' point-source signal; no per-frame normalization')
        ax.grid(alpha=.3);fig.tight_layout();fig.savefig(a.out/(k+'_signal_curve.png'),dpi=120);plt.close(fig)

        fig,ax=plt.subplots(figsize=(10,4))
        ax.plot(metrics['unaligned_relative_l2_by_frame'],'o-',label='Unaligned relative L2')
        ax.plot(metrics['amplitude_removed_relative_l2_by_frame'],'s-',label='After one amplitude fit (diagnostic only)')
        ax.set(xlabel='Point frame index',ylabel='Relative residual',title=k+' shape stability / no alignment applied')
        ax.grid(alpha=.3);ax.legend();fig.tight_layout();fig.savefig(a.out/(k+'_shape_stability.png'),dpi=120);plt.close(fig)
        plot_map(a.out,'background_'+k+'_after_minus_before',after.mean(0)-before.mean(0),
                 k+' post-background minus pre-background',signed=True)
        fig,axs=plt.subplots(1,3,figsize=(15,5),layout='constrained')
        hi=max(float(np.percentile(point.mean(0),99.5)),1.)
        for ax,img,title in zip(axs,[b,point.mean(0),h],
            ['Used matched background','Mean of 10 point frames','Signed effective point response']):
            if ax is axs[2]:
                span=max(float(np.percentile(np.abs(img),99.5)),.1)
                im=ax.imshow(img,cmap='coolwarm',vmin=-span,vmax=span,interpolation='nearest')
            else:im=ax.imshow(img,cmap='gray',vmin=0,vmax=hi,interpolation='nearest')
            ax.set(title=title,xlabel='Exported green x',ylabel='Exported green y');fig.colorbar(im,ax=ax,shrink=.75,label='DN')
        fig.suptitle(k+' / matched settings / no gamma, WB, registration or frame normalization')
        fig.savefig(a.out/(k+'_background_point_response.png'),dpi=120);plt.close(fig)
    with (a.out/'frame_metrics.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(csv_rows[0]));writer.writeheader();writer.writerows(csv_rows)
    # Recompute signed PSF independently from the saved source-byte extraction.
    for k,offset in [('G1',(0,1)),('G2',(1,0))]:
        def byte_planes(group):
            y,x=offset
            return np.stack([np.fromfile(r['file'],dtype=np.uint8).reshape(640,800)[y::2,x::2]
                             for r in records[group]]).astype(np.float64)
        independent_point=byte_planes('point')
        independent_bg=byte_planes('background_before')
        if report['planes'][k]['background_check']['compatible']:
            independent_bg=np.concatenate([independent_bg,byte_planes('background_after')])
        expected=independent_point.mean(0)-independent_bg.mean(0)
        assert np.array_equal(np.load(a.out/('psf_'+k+'_signed_dn.npy')),expected)
        assert np.array_equal(np.load(a.out/('psf_'+k+'_temporal_std_dn.npy')),
                              (independent_point-independent_bg.mean(0)).std(0,ddof=1))
    ids=[r['frame_id'] for g in GROUPS for r in records[g]]
    times=[r['sensor_timestamp_us'] for g in GROUPS for r in records[g]]
    acquisition={'selected_expected_counts_pass':counts_ok,
        'all_batches_attempted':sum(r['attempted'] for r in report['groups'].values()),
        'all_batches_complete':sum(r['complete'] for r in report['groups'].values()),
        'selected_valid_formal_frames':sum(r['valid'] for r in report['groups'].values()),
        'excluded_complete_saved_frames':sum(r['excluded_saved_frames'] for r in report['groups'].values()),
        'failed_or_interrupted_attempts':sum(r['failed_or_interrupted'] for r in report['groups'].values()),
        'selected_frame_ids_contiguous':all(v==u+1 for u,v in zip(ids,ids[1:])),
        'selected_sensor_timestamps_increase':all(v>u for u,v in zip(times,times[1:])),
        'selected_distinct_payloads':len({r['sha256'] for rs in records.values() for r in rs}),
        'counts_exclude_separate_exposure_pilots':True}
    candidate=bool(report['planes']['G1']['algorithm_candidate_eligible'])
    classification=('已获得可供后续初步重建试验的候选 PSF' if candidate else
                    '已获得点源响应，但尚不能作为通过本轮初筛的可用 PSF')
    input_preserved=all(sha(Path(path))==digest for path,digest in inputs.items())
    if not input_preserved:raise AssertionError('Measurement inputs changed during processing')
    manifest={'created_at':dt.datetime.now().astimezone().isoformat(),
        'classification':classification,'candidate_PSF_for_initial_trials':candidate,
        'high_quality_lensless_imaging_verified':False,'optics':setup['optics'],
        'working_settings':working,'actual_registers':metas['point'][0]['registers_bank_address'],
        'sensor_identity':{k:metas['point'][0][k] for k in ['mac','mcu','camera','sensor_pid','sensor_version',
            'firmware','camera_driver_commit','sensor_reference_commit','arduino_core','esp_idf']},
        'background_acquisition_method':'Opaque independent blocker over source output; phone left on at unchanged reported setting; user-confirmed stages.',
        'acquisition':acquisition,'quality':report,
        'processing':{'formula':'float64 mean(point) - float64 mean(matched background)',
            'green_shape_hw':[320,400],'G1_index':'raw[0::2,1::2]','G2_index':'raw[1::2,0::2]',
            'G1_G2_combined':False,'negative_measurements_retained':True,'unit':'DN',
            'old_dark_subtracted':False,'registration_applied':False,'per_frame_normalization':False,
            'WB_gamma_sharpening_denoising':False,'pixel_deletion':False,
            'coordinate_origin':'upper left of exported green plane; full layout retained',
            'rotated_flipped_or_recentered':False,'brightest_pixel_used_as_optical_axis':False,
            'OTF_generated':False,'normalized_kernel_type':'unit sum only if independent screens allow; never L2',
            'candidate_texture_threshold':'highpass excess texture / estimated mean variability RMS >=2; experiment-specific diagnostic, not proof of coding quality.'},
        'input_sha256':inputs,'output_arrays':outputs,
        'frames':records,'source_files_unchanged':input_preserved,
        'verification':{'saved_arrays_reloaded_exact':True,'independent_source_byte_recompute_exact':True},
        'software':{'python':platform.python_version(),'numpy':np.__version__,
            'analysis_script':str(Path(__file__).resolve()),'analysis_script_sha256':sha(__file__),
            'common_script_sha256':sha(Path(__file__).with_name('psf_common.py'))},
        'validation_limits':{'field_shift_invariance_tested':False,'pinhole_diameter_measured':False,
            'radiometric_linearity_verified':False,'strictly_monochromatic':False,
            'physical_exposure_time_units_verified':False,'full_PSF_support_captured_verified':False},
        'limits':['Finite aperture, actual phone spectrum and camera chain define effective response; not an ideal infinitesimal monochromatic point.',
            'Only current source position and approximate sensor distance tested; no calibrated physical optical axis.',
            'Black-end clipping and internal sensor processing limit noise/linearity interpretations.',
            'Edge signal and finite sensor window must be modeled; unit sum normalizes observed data only.',
            'Correlation and texture diagnostics do not alone verify coding performance or reconstruction accuracy.']}
    (a.out/'calibration_manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False),encoding='utf-8')
    (a.out/'quality_report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    gm=report['planes']['G1'];rs=gm['response'];bc=gm['background_check']
    summary=(classification+'\n\n'
        +'本轮选用前背景 %d 帧、点源 %d 帧、后背景 %d 帧；曝光码 %d、增益寄存器 0。\n'
        +'全部批次尝试 %d 次，完整保存 %d 帧；正式选用 %d 帧，排除完整旧帧 %d 张，中断 %d 次。试拍另计，排除原因保存在 batch_selection 和日志中。\n'
        +'前后背景相容性初筛：%s；后减前均值 %.6f DN。\n'
        +'G1 扣背景后总信号 CV %.6f%%，峰峰变化 %.6f%%；均以完整窗口计算，未逐帧归一化。\n'
        +'G1 高通可重复纹理/均值波动 RMS 指标：%s；定义见质量报告。\n'
        +'G1 signed 范围 %.6f 至 %.6f DN，负值 %d 个，全部保留。\n'
        +'非负单位和内核生成：%s；截负值会引入偏置，测量版 signed 数据独立保留。\n'
        +'边缘信号占正值总和比例 %s；该比例受负值截零的噪声偏置影响，不能宣称已采得完整 PSF。\n'
        +'G1/G2 分开保存；没有配准、锐化、去噪、白平衡、Gamma、自动坏点删除或根据亮峰居中。\n'
        +'相位相关只估计整数相对位移，不应用对齐。核归一化仅为算法便利，不是光通量或量子效率标定。\n'
        +'当前只能评价本位置、约 400 mm 到 sensor 的有限孔径有效响应，视场平移不变性和物理曝光线性均未验证。\n'
        +'原始输入哈希不变，NPY 已回读，并从原始字节独立复算 signed PSF 和时间标准差。\n'
        +'本轮未自动开始物体重建。下一步优先结合边界响应及实际重复稳定性决定是否做简单目标试验。\n')
    def num(v):return float(v) if v is not None else float('nan')
    summary=summary%(len(records['background_before']),len(records['point']),len(records['background_after']),working['exposure_code'],
        acquisition['all_batches_attempted'],acquisition['all_batches_complete'],acquisition['selected_valid_formal_frames'],
        acquisition['excluded_complete_saved_frames'],acquisition['failed_or_interrupted_attempts'],str(bc['compatible']),
        bc['after_minus_before_mean_dn'],num(rs['cv_percent_ddof1']),num(rs['peak_to_peak_percent']),
        str(rs['highpass_texture_to_mean_noise_rms']),rs['signed_min_dn'],rs['signed_max_dn'],rs['negative_signed_count'],
        str(gm['normalization']['written']),str(rs['edge_positive_signal_fraction']))
    (a.out/'REPORT_zh.txt').write_text(summary,encoding='utf-8')
    print(json.dumps({'out':str(a.out.resolve()),'classification':classification,'G1':gm,
        'acquisition':acquisition,'source_files_unchanged':input_preserved},indent=2),flush=True)


if __name__ == '__main__':
    main()
