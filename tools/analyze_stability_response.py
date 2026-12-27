"""Analyze measured RAW repeats and matched-dark exposure-code response.

Brightness screening thresholds are experiment-specific diagnostics, not camera
specifications or a guarantee of suitability for DiffuserCam calibration.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from analyze_raw8 import load_frame, diagnose
from run_stability_response import issues, WINDOW_KEYS

ROOT = Path(__file__).resolve().parents[1]
def dark_arguments(parser):
    for code in (40,20,10):
        parser.add_argument('--dark'+str(code),type=Path,required=True,
                            help='Matching dark frames at exposure code '+str(code))

CV_LIMIT_PERCENT = 1.0
PTP_LIMIT_PERCENT = 3.0
RETURN_LIMIT_PERCENT = 3.0


def config(meta):
    regs=meta['registers_bank_address']
    return (meta['mac'],meta['firmware'],meta['camera_driver_commit'],meta['sensor_reference_commit'],
            meta['width'],meta['height'],meta['row_stride_bytes'],meta['xclk_hz'],
            meta['gain_readback_register'],regs['0x0111'],regs['0x00d3'],regs['0x0104'] & ~3,
            tuple(regs.get(k) for k in WINDOW_KEYS))


def load_group(folder, code):
    paths=sorted(folder.glob('frame_*.json'))
    if not paths:
        raise ValueError('No actual frames: '+str(folder))
    arrays,metadata,records=[],[],[]
    for path in paths:
        raw,m,info=load_frame(path)
        errors=issues(m,code,raw.tobytes())
        if info['sha256'] != m.get('sha256'):
            errors.append('RAW SHA-256 differs from acquisition metadata')
        if info['crc32'] != m.get('receiver_crc32'):
            errors.append('Receiver CRC metadata mismatch')
        if errors:
            raise ValueError(str(path)+': '+'; '.join(errors))
        arrays.append(raw.astype(np.float32));metadata.append(m)
        d=diagnose(raw)
        records.append({'metadata':str(path.resolve()),'raw_file':info['file'],'sha256':info['sha256'],
                        'crc32':info['crc32'],'frame_id':m['frame_id'],
                        'sensor_timestamp_us':m['sensor_frame_timestamp_us'],
                        'host_received_at':m['host_received_at'],
                        'identical_adjacent_rows':(np.flatnonzero(np.all(raw[1:]==raw[:-1],axis=1))+1).tolist(),
                        'identical_rows_separated_by_two':d['identical_rows_separated_by_two'],
                        'row_spectrum_candidates':d['row_spectrum_candidates']})
    if len(set(config(m) for m in metadata)) != 1:
        raise ValueError('Controls/window/identity change within '+str(folder))
    return np.stack(arrays),metadata,records


def measure(folder,code,dark_folder):
    stack,metas,records=load_group(folder,code)
    dark,dark_meta,dark_records=load_group(dark_folder,code)
    if config(metas[0]) != config(dark_meta[0]):
        raise ValueError('Matched dark has different device/gain/clocks/window/orientation')
    dark_mean=dark.mean(axis=0,dtype=np.float64)
    signal=stack.astype(np.float64)-dark_mean
    roi=stack[:,160:480,200:600]
    corrected=signal[:,160:480,200:600]
    means=corrected.mean(axis=(1,2))
    plane_means=np.array([corrected[:,y::2,x::2].mean(axis=(1,2))
                          for y,x in ((0,0),(0,1),(1,0),(1,1))]).T
    green=(corrected[:,0::2,1::2]+corrected[:,1::2,0::2])/2
    normalized=green/np.maximum(green.mean(axis=(1,2))[:,None,None],1e-12)
    row_profiles=normalized.mean(axis=2)
    residual=row_profiles-row_profiles.mean(axis=0)
    ids=[m['frame_id'] for m in metas]
    ts=np.array([m['sensor_frame_timestamp_us'] for m in metas],dtype=np.float64)
    minutes=(ts-ts[0])/60e6
    mean=float(means.mean())
    cv=float(means.std()/abs(mean)*100) if mean else None
    ptp=float(np.ptp(means)/abs(mean)*100) if mean else None
    saturation=[float(np.mean(a==255)) for a in roi]
    adjacent_change=(means[1:]/means[:-1]-1)*100
    large_steps=np.flatnonzero(np.abs(adjacent_change)>PTP_LIMIT_PERCENT)
    stats={'directory':str(folder.resolve()),'exposure_code':code,'frames':len(stack),
           'matched_dark_directory':str(dark_folder.resolve()),'matched_dark_frames':len(dark),
           'roi_xyxy':[200,160,600,480], 'parity_yx':['00','01','10','11'],
           'dark_subtracted_roi_mean_dn_by_frame':means.tolist(),
           'dark_subtracted_subplane_mean_dn_by_frame':plane_means.tolist(),
           'dark_subtracted_subplane_group_mean_dn':plane_means.mean(axis=0).tolist(),
           'dark_subtracted_roi_group_mean_dn':mean,'roi_mean_std_dn':float(means.std()),
           'roi_mean_cv_percent':cv,'roi_mean_peak_to_peak_percent':ptp,
           'adjacent_roi_mean_change_percent':adjacent_change.tolist(),
           'steps_exceeding_three_percent':[{'from_frame':int(i+1),'to_frame':int(i+2),
               'change_percent':float(adjacent_change[i])} for i in large_steps],
           'roi_saturation_fraction_by_frame':saturation,
           'roi_zero_fraction_by_frame':[float(np.mean(a==0)) for a in roi],
           'roi_negative_after_dark_fraction':float(np.mean(corrected<0)),
           'mean_pixel_temporal_std_roi_dn':float(roi.std(axis=0,ddof=1).mean()) if len(stack)>1 else None,
           'elapsed_first_to_last_minutes':float(minutes[-1]),
           'sensor_elapsed_minutes_by_frame':minutes.tolist(),
           'linear_brightness_trend_percent_per_minute':float(np.polyfit(minutes,means,1)[0]/mean*100) if len(stack)>1 and minutes[-1]>0 and mean else None,
           'normalized_green_row_profile_residual_rms_percent':float(np.sqrt(np.mean(residual**2))*100),
           'normalized_green_row_profile_residual_max_percent':float(np.max(np.abs(residual))*100),
           'normalized_green_row_profile_note':'Residual after per-frame green brightness normalization and subtraction of mean row profile; includes noise, motion and real illumination changes.',
           'contiguous_frame_ids':all(b==a+1 for a,b in zip(ids,ids[1:])),
           'timestamps_increase':bool(np.all(np.diff(ts)>0)),
           'distinct_payloads':len({r['sha256'] for r in records}),
           'frames_detail':records,'dark_frames_detail':dark_records}
    # Identity gray PNGs are separate from enhanced previews and RAW files.
    target=folder/'raw_preview'
    target.mkdir(exist_ok=True)
    for index,raw in enumerate(stack):
        path=target/f'frame_{index:04d}_raw8_grayscale_unscaled.png'
        if not path.exists():
            Image.fromarray(raw.astype(np.uint8)).save(path)
        if not np.array_equal(np.asarray(Image.open(path)),raw):
            raise ValueError('Identity grayscale PNG differs from RAW')
    return stats,metas,means,plane_means,residual


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('acquisition',type=Path)
    p.add_argument('--out',type=Path,required=True)
    dark_arguments(p)
    args=p.parse_args()
    session=json.loads((args.acquisition/'session.json').read_text(encoding='utf-8'))
    if not session.get('success') or len(session.get('frames',[])) != 29:
        p.error('Requires a completed 29-frame acquisition; partial runs remain evidence, not a completed test')
    results={}
    for name,code,count in [('repeat40',40,20),('response20',20,3),('response10',10,3),('return40',40,3)]:
        results[name]=measure(args.acquisition/name,code,getattr(args,f"dark{code}"))
        if results[name][0]['frames'] != count:
            raise ValueError('Unexpected number of actual frames in '+name)
    metas=[m for value in results.values() for m in value[1]]
    if len(set(config(m) for m in metas)) != 1:
        raise ValueError('Device/window/orientation/gain/clock configuration changed across sweep')
    ids=[m['frame_id'] for m in metas]
    times=[m['sensor_frame_timestamp_us'] for m in metas]
    pre40=results['repeat40'][3][-3:].mean(axis=0)
    s20=results['response20'][3].mean(axis=0)
    s10=results['response10'][3].mean(axis=0)
    post40=results['return40'][3].mean(axis=0)
    first40=results['repeat40'][3][:3].mean(axis=0)
    response={'parity_yx':['00','01','10','11'],
              'code40_reference':'last three repeat40 frames, before the exposure changes',
              'signal_dn_code10':s10.tolist(),'signal_dn_code20':s20.tolist(),
              'signal_dn_code40_before':pre40.tolist(),'signal_dn_code40_return':post40.tolist(),
              'ratio_signal20_to_signal10':(s20/s10).tolist(),
              'ratio_signal40_before_to_signal20':(pre40/s20).tolist(),
              'ratio_signal40_return_to_signal20':(post40/s20).tolist(),
              'monotonic_increasing_with_code_by_plane':((s10<s20)&(s20<pre40)&(s20<post40)).tolist(),
              'return40_change_from_pre_sweep_percent':((post40/pre40-1)*100).tolist(),
              'return40_change_from_first_three_repeat_percent':((post40/first40-1)*100).tolist(),
              'physical_exposure_time_linearity_verified':False,
              'interpretation':'Ratios describe signal versus register code only. Integration-time units and screen radiance were not calibrated.'}
    repeat=results['repeat40'][0]
    return_diff=float((results['return40'][2].mean()/results['repeat40'][2][-3:].mean()-1)*100)
    screening={'scope':'Experiment-specific brightness diagnostics, not sensor specifications or PSF acceptance criteria',
               'repeat_cv_limit_percent':CV_LIMIT_PERCENT,'repeat_peak_to_peak_limit_percent':PTP_LIMIT_PERCENT,
               'return40_change_limit_percent':RETURN_LIMIT_PERCENT,
               'repeat_cv_pass':repeat['roi_mean_cv_percent'] <= CV_LIMIT_PERCENT,
               'repeat_peak_to_peak_pass':repeat['roi_mean_peak_to_peak_percent'] <= PTP_LIMIT_PERCENT,
               'return40_change_percent':float(return_diff),'return40_pass':abs(return_diff) <= RETURN_LIMIT_PERCENT}
    all_records=[r for value in results.values() for r in value[0]['frames_detail']]
    integrity={'complete_frames':len(metas),'contiguous_frame_ids_all_29':all(b==a+1 for a,b in zip(ids,ids[1:])),
               'sensor_timestamps_increase':all(b>a for a,b in zip(times,times[1:])),
               'repeat20_contiguous_ids':repeat['contiguous_frame_ids'],
               'repeat20_distinct_payloads':repeat['distinct_payloads'],
               'all_raw_length_crc_sha_controls_geometry_pass':True,
               'frames_with_identical_rows_separated_by_two':[r['metadata'] for r in all_records if r['identical_rows_separated_by_two']],
               'frames_with_identical_adjacent_rows':[r['metadata'] for r in all_records if r['identical_adjacent_rows']],
               'all_central_rois_unsaturated':all(max(value[0]['roi_saturation_fraction_by_frame']) == 0 for value in results.values()),
               'sampling_note':'Sequential single-frame requests with complete-frame serial transfer between requests; intervening sensor video frames were not sampled.'}
    notes_path=args.acquisition/'acquisition_notes.json'
    notes=json.loads(notes_path.read_text(encoding='utf-8')) if notes_path.exists() else None
    report={'acquisition_directory':str(args.acquisition.resolve()),'source_session':session,
            'acquisition_notes':notes,
            'analysis_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'integrity':integrity,'groups':{k:v[0] for k,v in results.items()},
            'response':response,'brightness_screening':screening,
            'limitations':['Only three dark samples per setting; matching controls do not establish equal sensor temperature.',
                           'Phone emission and timing are uncalibrated. Scene motion, screen flicker and sensor drift cannot be separated from these images alone.',
                           'The dark distribution clips at zero. Small signals near black may be biased after dark subtraction.',
                           'No physical exposure-time linearity or complete PSF calibration suitability is claimed.'],
            'suitable_for_psf_calibration':'not established solely by these tests'}
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'stability_response.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    make_figures(results,response,args.out)
    write_report(report,args.out)
    print(json.dumps({'report_directory':str(args.out.resolve()),'integrity':integrity,
                      'brightness_screening':screening,'response':response},indent=2))


def make_figures(results,response,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    r=results['repeat40']
    stats,metas,means,planes,residual=r
    t=np.array(stats['sensor_elapsed_minutes_by_frame'])
    fig,axes=plt.subplots(3,1,figsize=(10,10))
    axes[0].plot(t,means,'o-')
    axes[0].set(title='20 RAW captures: matched-dark-corrected central ROI',xlabel='Elapsed minutes',ylabel='Mean signal DN')
    colors=['tab:blue','tab:green','olive','tab:red']
    labels=['B (00)','G1 (01)','G2 (10)','R (11)']
    for i,(label,color) in enumerate(zip(labels,colors)):
        axes[1].plot(t,(planes[:,i]/planes[:3,i].mean()-1)*100,'o-',label=label,color=color)
    axes[1].set(xlabel='Elapsed minutes',ylabel='Change from first 3 frames (%)')
    axes[1].legend(ncol=4)
    limit=max(float(np.max(np.abs(residual))*100),.01)
    im=axes[2].imshow(residual.T*100,origin='upper',aspect='auto',cmap='coolwarm',vmin=-limit,vmax=limit,
                       extent=[.5,len(means)+.5,480,160])
    axes[2].set(xlabel='Frame number',ylabel='Sensor row in central ROI',
                title='Green row-profile residual after brightness normalization')
    fig.colorbar(im,ax=axes[2],label='Relative row-profile residual (%)')
    for ax in axes[:2]:ax.grid(alpha=.25)
    fig.tight_layout();fig.savefig(out/'stability.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.4))
    values=np.array([response['signal_dn_code10'],response['signal_dn_code20'],response['signal_dn_code40_before']])
    post=np.array(response['signal_dn_code40_return'])
    for i,(label,color) in enumerate(zip(labels,colors)):
        axes[0].plot([10,20,40],values[:,i],'o-',label=label,color=color)
        axes[0].plot(40,post[i],marker='x',color=color,markersize=9)
        axes[1].plot([10,20,40],values[:,i]/np.array([10,20,40]),'o-',label=label,color=color)
    axes[0].set(xlabel='Exposure register code (not calibrated time)',ylabel='Dark-corrected signal DN',
                title='Exposure-code response; x marker = return to code 40')
    axes[1].set(xlabel='Exposure register code',ylabel='Signal DN / register code',
                title='Descriptive proportionality to code only')
    for ax in axes:ax.grid(alpha=.25);ax.legend()
    fig.tight_layout();fig.savefig(out/'exposure_code_response.png',dpi=160);plt.close(fig)


def write_report(report,out):
    repeat=report['groups']['repeat40']
    response=report['response']
    screen=report['brightness_screening']
    integrity=report['integrity']
    lines=['# 20 帧稳定性与曝光码响应实测报告','',
           f"采集目录：`{report['acquisition_directory']}`。用户使用固定手机全屏白色目标，已关闭自动亮度、护眼模式和自动锁屏；屏幕实际辐亮度和闪烁未作独立标定。",'',
           '相机为已确认的经典 ESP32-CAM＋OV2640，XIAO 仅作固定 115200 串口桥。长序列只初始化一次 RAW，之后只改变曝光码。增益寄存器为 0、CLKRC=7、DVP 分频=3，窗口与方向保持一致。每档使用本机已采集的同曝光码、同配置三帧平均暗场，浮点扣除并保留负值。','',
           '## 数据完整性','',
           f"共 {integrity['complete_frames']} 帧，全部通过 RAW 长度、发送/接收 CRC、SHA-256、640 行/512,000 采样独立计数和控制寄存器检查；接收及 SCCB 错误为 0。跨 29 帧序号连续：{integrity['contiguous_frame_ids_all_29']}，时间戳递增：{integrity['sensor_timestamps_increase']}。",'',
           f"20 帧组有 {integrity['repeat20_distinct_payloads']} 个不同 payload；包含相隔两行完全重复行的帧数：{len(integrity['frames_with_identical_rows_separated_by_two'])}。中央 ROI 全部未饱和：{integrity['all_central_rois_unsaturated']}。",'',
           f"包含相邻完全重复行的帧数：{len(integrity['frames_with_identical_adjacent_rows'])}。归一化绿色行轮廓残差用于观察随帧变化的行结构，不能单独排除所有周期条纹或像素错位。",'',
           '这些是串口逐帧传输间隔下的连续采集请求，不是相邻 VSYNC 的连续视频帧；不据此推算视频丢帧率。重复行和行频谱均是诊断线索，不能单独排除所有像素排列问题。','',
           '## 固定曝光码 40 的 20 帧','',
           f"中央 ROI 为 x=[200,600)、y=[160,480)。首帧至末帧覆盖 {repeat['elapsed_first_to_last_minutes']:.2f} 分钟。",'',
           '| 指标 | 测量结果 |','|---|---:|',
           f"| 扣暗后平均信号 | {repeat['dark_subtracted_roi_group_mean_dn']:.5f} DN |",
           f"| 逐帧 ROI 均值标准差 | {repeat['roi_mean_std_dn']:.5f} DN |",
           f"| ROI 均值变异系数 CV | {repeat['roi_mean_cv_percent']:.4f}% |",
           f"| ROI 均值峰峰变化 | {repeat['roi_mean_peak_to_peak_percent']:.4f}% |",
           f"| 线性亮度趋势（描述量） | {repeat['linear_brightness_trend_percent_per_minute']:.4f}%/分钟 |",
           f"| 归一化绿色行轮廓残差 RMS | {repeat['normalized_green_row_profile_residual_rms_percent']:.4f}% |",'',
           f"本次预设的亮度排查门槛为 CV≤{CV_LIMIT_PERCENT}%、峰峰变化≤{PTP_LIMIT_PERCENT}%、返回 40 的变化≤{RETURN_LIMIT_PERCENT}%。对应通过状态：{screen['repeat_cv_pass']}、{screen['repeat_peak_to_peak_pass']}、{screen['return40_pass']}。它们是实验诊断门槛，不是器件规格或 PSF 标定验收标准。",'',
           f"相邻帧变化超过 3% 的事件：{repeat['steps_exceeding_three_percent']}。所有帧均纳入总体统计，不以删掉阶跃帧或挑选较平稳片段替代完整 20 帧判定。",'',
           '![固定曝光稳定性](stability.png)','',
           '## 曝光码响应','',
           '40 的前参照使用改变曝光之前的最后三帧；之后依次采 20、10、返回 40，各三帧。下表是同参数暗场扣除后的中央 ROI 子平面平均值，未做显示拉伸或白平衡。','',
           '| 子平面（BGGR） | 码 10 DN | 码 20 DN | 码 40 前 DN | 码 40 返回 DN | S20/S10 | S40前/S20 |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for i,label in enumerate(['B (00)','G1 (01)','G2 (10)','R (11)']):
        lines.append(f"| {label} | {response['signal_dn_code10'][i]:.4f} | {response['signal_dn_code20'][i]:.4f} | {response['signal_dn_code40_before'][i]:.4f} | {response['signal_dn_code40_return'][i]:.4f} | {response['ratio_signal20_to_signal10'][i]:.4f} | {response['ratio_signal40_before_to_signal20'][i]:.4f} |")
    lines += ['',f"四个子平面随曝光码单调增加：{response['monotonic_increasing_with_code_by_plane']}。返回 40 相对扫曝光前的 ROI 平均信号变化：{screen['return40_change_percent']:.4f}%。",'',
              '![曝光码响应](exposure_code_response.png)','',
              '**物理曝光时长单位仍未确认，不能把 10/20/40 当作微秒，或依据上述比值宣称曝光时间线性。** 此外，手机光输出、目标微移和传感器漂移在这些观测中无法完全分离；三帧暗场不能证明相同传感器温度，黑端截断会影响弱信号。','',
              '本批数据完成了重复采集与曝光码响应测量。是否适合 PSF 标定仍需结合光源稳定性、空间条纹/运动、黑端截断和实际 PSF 信噪比判断。逐帧数据、寄存器、时间戳、暗场来源及限制见 [机器可读报告](stability_response.json)。原始 RAW 与采集 JSON 未修改，无拉伸灰度图另存于各组 raw_preview。']
    (out/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
