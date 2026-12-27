"""Create traceable, signed-float, BGGR-plane derivatives without modifying captures."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from project_paths import bayer_config, local_file

import numpy as np
from analyze_raw8 import load_frame
from analyze_stability_response import config, dark_arguments
from run_stability_response import issues

ROOT=Path(__file__).resolve().parents[1]
PLANE_ORDER=['B','G1','G2','R']
OFFSETS=[(0,0),(0,1),(1,0),(1,1)]
PLAN={'repeat40':(40,20),'response20':(20,3),'response10':(10,3),'return40':(40,3)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path,value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)


def write_npz(path,**values):
    with path.open('xb') as f:
        np.savez_compressed(f,**values)


def split_bggr(array):
    return np.stack([array[y::2,x::2] for y,x in OFFSETS])


def portable(value):
    path = Path(value).resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def snapshot(paths):
    return {portable(p):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(set(paths))}


def read_checked(path,code,reference):
    raw,m,info=load_frame(path)
    errors=issues(m,code,raw.tobytes())
    if errors:
        raise ValueError(str(path)+': '+'; '.join(errors))
    if info['sha256']!=m.get('sha256') or info['crc32']!=m.get('receiver_crc32'):
        raise ValueError('Stored acquisition hash/CRC differs: '+str(path))
    if config(m)!=config(reference):
        raise ValueError('Identity/firmware/geometry/gain/clocks/window/orientation differ: '+str(path))
    return raw,m,info


def cohort(group,index):
    if group=='repeat40':
        return ('repeat40_before_step','before_step') if index<7 else ('repeat40_after_step','after_step')
    return group,'after_step_chronology_only'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--acquisition',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bayer-proof',type=Path,default=ROOT/'evidence/bggr.json')
    p.add_argument('--analysis',type=Path,required=True)
    p.add_argument('--decision',type=Path,required=True)
    dark_arguments(p)
    args=p.parse_args()
    dark_folders={i:getattr(args, f"dark{i}") for i in (40,20,10)}
    session_path=args.acquisition/'session.json'
    session=json.loads(session_path.read_text(encoding='utf-8'))
    proof=json.loads(args.bayer_proof.read_text(encoding='utf-8'))
    analysis=json.loads(args.analysis.read_text(encoding='utf-8'))
    decision=json.loads(args.decision.read_text(encoding='utf-8'))
    if not session.get('success') or len(session.get('frames',[]))!=29:
        p.error('Requires completed formal 29-frame acquisition')
    if not proof.get('bayer_verified_by_this_test') or proof.get('empirical_candidate')!='BGGR':
        p.error('Actual BGGR RGB/dark proof required')
    if [(s['frame_numbers_one_based']) for s in decision['repeat40_segments']] != [[1,7],[8,20]]:
        p.error('Reviewed brightness segmentation differs from the supported recipe')
    reference=bayer_config(proof)
    source_dirs=[args.acquisition]+list(dark_folders.values())
    destination=args.out.resolve()
    for source in source_dirs:
        resolved=source.resolve()
        if destination==resolved or resolved in destination.parents or destination in resolved.parents:
            p.error('Output must be separate from all original capture directories')
    paths=[q for folder in source_dirs for q in folder.rglob('*') if q.is_file()]
    paths += [args.bayer_proof,args.analysis,args.decision]
    before=snapshot(paths)
    args.out.mkdir(parents=True,exist_ok=False)
    write_json(args.out/'input_manifest.json',before)
    provenance=args.out/'provenance';provenance.mkdir()
    for name,source in [('bayer_proof.json',args.bayer_proof),('prior_analysis.json',args.analysis),
                        ('data_use_decision.json',args.decision)]:
        (provenance/name).write_bytes(source.read_bytes())
    darks={}
    for code,folder in dark_folders.items():
        files=sorted(folder.glob('frame_*.json'))
        if len(files)!=3:
            raise ValueError('Expected exactly three actual dark frames per exposure code')
        samples=[];sources=[]
        for f in files:
            raw,m,info=read_checked(f,code,reference)
            samples.append(raw)
            sources.append({'metadata':portable(f),'metadata_sha256':sha(f),
                            'raw_file':portable(info['file']),'raw_sha256':info['sha256'],'crc32':info['crc32']})
        stack=np.stack(samples)
        mean=stack.mean(axis=0,dtype=np.float64).astype(np.float32)
        std=stack.astype(np.float64).std(axis=0,ddof=1).astype(np.float32)
        zero_count=np.sum(stack==0,axis=0,dtype=np.uint8)
        target=args.out/'dark_references'/f'code_{code:04d}'
        target.mkdir(parents=True)
        write_npz(target/'dark_reference.npz',mean_mosaic_dn=mean,mean_bggr_planes_dn=split_bggr(mean),
                  temporal_sample_std_mosaic_dn=std,zero_count_mosaic=zero_count)
        descriptor={'exposure_code':code,'gain_register':0,'dark_frames':3,'source_frames':sources,
            'mean_computation':'mean in float64, stored as float32',
            'dtype':'float32','units':'RAW digital numbers (DN)','bayer_pattern':'BGGR',
            'plane_order':PLANE_ORDER,'plane_offsets_yx':OFFSETS,
            'global_mean_dn':float(mean.mean(dtype=np.float64)),
            'zero_sample_fraction':float(np.mean(stack==0)),
            'dark_reference_zero_clipped':bool(np.any(stack==0)),
            'caution':'Temporal sample standard deviation uses ddof=1 but zero censoring and three samples prevent an unbiased read-noise claim.'}
        write_json(target/'metadata.json',descriptor)
        darks[code]=(mean,descriptor,(target/'dark_reference.npz').relative_to(args.out).as_posix())
    records=[];cohorts={};seen=[]
    for group,(code,count) in PLAN.items():
        files=sorted((args.acquisition/group).glob('frame_*.json'))
        if len(files)!=count:
            raise ValueError('Unexpected formal group length: '+group)
        target=args.out/'frames'/group;target.mkdir(parents=True)
        dark,descriptor,dark_relative=darks[code]
        for index,path in enumerate(files):
            raw,m,info=read_checked(path,code,reference)
            if m['exposure_readback_code']!=descriptor['exposure_code']:
                raise ValueError('Dark exposure code mismatch')
            corrected=raw.astype(np.float32)-dark
            planes=split_bggr(corrected)
            negative=corrected<0
            label,phase=cohort(group,index)
            flags=['physical_exposure_units_unverified','dark_reference_zero_clipped',
                   'sensor_temperature_match_unverified']
            if group=='repeat40':flags += ['full20_brightness_screening_failed','posthoc_plateau_segmentation']
            else:flags += ['illumination_equivalence_across_sweep_unverified']
            if group=='repeat40' and index==7:flags.append('brightness_step_boundary')
            if np.any(raw==0):flags.append('raw_zero_samples_present')
            if np.any(raw==255):flags.append('raw_saturated_samples_present')
            if np.any(negative):flags.append('negative_after_dark_samples_retained')
            npz=target/(path.stem+'.npz')
            write_npz(npz,corrected_mosaic_dn=corrected,bggr_planes_dn=planes,
                      raw_zero_mask=raw==0,raw_saturated_mask=raw==255,negative_after_dark_mask=negative)
            roi=corrected[160:480,200:600]
            stats={'minimum_dn':float(corrected.min()),'maximum_dn':float(corrected.max()),
                   'mean_dn':float(corrected.mean(dtype=np.float64)),
                   'negative_samples':int(negative.sum()),'raw_zero_samples':int((raw==0).sum()),
                   'raw_saturated_samples':int((raw==255).sum()),
                   'roi_mean_dn':float(roi.mean(dtype=np.float64)),
                   'roi_plane_mean_dn':[float(roi[y::2,x::2].mean(dtype=np.float64)) for y,x in OFFSETS]}
            record={'source_metadata':portable(path),'source_metadata_sha256':sha(path),
                'source_raw_file':portable(info['file']),'source_raw_sha256':info['sha256'],'source_crc32':info['crc32'],
                'frame_id':m['frame_id'],'sensor_frame_timestamp_us':m['sensor_frame_timestamp_us'],
                'exposure_code':code,'exposure_units':m['exposure_units'],'gain_register':m['gain_readback_register'],
                'source_group':group,'source_group_frame_number_one_based':index+1,
                'cohort':label,'illumination_phase_label':phase,
                'npz_file':npz.relative_to(args.out).as_posix(),'npz_sha256':sha(npz),
                'dark_reference':dark_relative,'bayer_pattern':'BGGR','plane_order':PLANE_ORDER,
                'plane_offsets_yx':OFFSETS,'mosaic_shape_hw':[640,800],'plane_shape_chw':[4,320,400],
                'dtype':'float32','units':'DN after matched mean-dark subtraction',
                'quality':{'input_integrity_pass':True,'bayer_provenance_pass':True,'dark_match_pass':True,
                           'usable_for_offline_processing':True,'flags':flags},'statistics':stats}
            write_json(target/(path.stem+'.json'),record)
            records.append(record);cohorts.setdefault(label,[]).append(record)
            seen.append(path.relative_to(args.acquisition).as_posix())
    if seen != [f['metadata'].replace('\\','/') for f in session['frames']]:
        raise ValueError('Processed ordering differs from successful acquisition session')
    finish(args,before,darks,records,cohorts,analysis)


def finish(args,before,darks,records,cohorts,analysis):
    grouping={}
    for name,frames in cohorts.items():
        means=np.array([r['statistics']['roi_mean_dn'] for r in frames])
        grouping[name]={'frames':len(frames),'exposure_code':frames[0]['exposure_code'],
            'npz_files':[r['npz_file'] for r in frames],
            'roi_mean_dn_by_frame':means.tolist(),'roi_group_mean_dn':float(means.mean()),
            'roi_mean_cv_percent':float(means.std()/abs(means.mean())*100),
            'negative_samples':sum(r['statistics']['negative_samples'] for r in frames),
            'interpretation':'Reviewed grouping for offline use; it does not override the full20 brightness result.'}
    write_json(args.out/'groups.json',grouping)
    index={'schema':'ov2640-preprocessed-raw8-v1','created_at':dt.datetime.now().astimezone().isoformat(),
        'source_acquisition':portable(args.acquisition),'frames_processed':len(records),'matched_dark_frames':9,
        'processor_sha256':sha(Path(__file__)),'numpy_version':np.__version__,
        'operation':'float32(raw) - float32(mean_float64(matched_dark_frames))',
        'negative_values_clipped':False,'normalization_applied':False,'brightness_step_compensated':False,
        'white_balance_applied':False,'demosaic_applied':False,'bad_pixel_replacement_applied':False,
        'bayer_pattern':'BGGR','plane_order':PLANE_ORDER,'plane_offsets_yx':OFFSETS,
        'pixel_mapping':'planes[k,v,u] = corrected_mosaic[2*v+offset_y[k], 2*u+offset_x[k]]',
        'roi_mosaic_xyxy':[200,160,600,480],'roi_plane_xyxy':[100,80,300,240],
        'negative_samples_retained':sum(r['statistics']['negative_samples'] for r in records),
        'global_minimum_dn':min(r['statistics']['minimum_dn'] for r in records),
        'full20_brightness_screening':analysis['brightness_screening'],
        'limits':['Three dark frames per setting and zero clipping limit dark/noise interpretation.',
                  'Temperature and absolute exposure time are uncalibrated.',
                  'Brightness segment labels do not establish identical illumination across segments.',
                  'This is preprocessing, not PSF calibration or reconstruction.'],
        'records':records}
    write_json(args.out/'dataset.json',index)
    make_summary(args.out,index,grouping)
    after=snapshot([local_file(p) for p in before])
    if before!=after:
        raise RuntimeError('Original input file hashes changed during processing')
    write_json(args.out/'source_preservation.json',{'original_files_checked':len(before),
        'all_original_hashes_unchanged':True,'snapshot_file':'input_manifest.json'})
    manifest={p.relative_to(args.out).as_posix(): {'bytes':p.stat().st_size,'sha256':sha(p)}
              for p in sorted(args.out.rglob('*')) if p.is_file()}
    write_json(args.out/'output_manifest.json',manifest)
    print(json.dumps({'directory':str(args.out.resolve()),'frames':len(records),'dark_frames':9,
        'cohorts':{k:v['frames'] for k,v in grouping.items()},
        'negative_samples_retained':index['negative_samples_retained'],
        'minimum_dn':index['global_minimum_dn'],'original_files_unchanged':len(before)},indent=2))


def make_summary(out,index,groups):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4.2))
    for name,offset,color in [('repeat40_before_step',1,'tab:blue'),('repeat40_after_step',8,'tab:orange')]:
        y=groups[name]['roi_mean_dn_by_frame']
        axes[0].plot(np.arange(offset,offset+len(y)),y,'o-',label=name,color=color)
    axes[0].set(xlabel='Frame number in original 20-frame run',ylabel='Dark-corrected central ROI mean (DN)',
                title='Two labeled plateaus; no brightness compensation')
    axes[0].legend(fontsize=8);axes[0].grid(alpha=.25)
    for group in ['response10','response20','return40']:
        values=np.array([r['statistics']['roi_plane_mean_dn'] for r in index['records'] if r['source_group']==group])
        axes[1].plot(PLANE_ORDER,values.mean(0),'o-',label=group)
    axes[1].set(ylabel='Dark-corrected signal (DN)',title='Separate CFA samples; greens remain independent')
    axes[1].legend();axes[1].grid(alpha=.25)
    fig.tight_layout();fig.savefig(out/'preprocessing_summary.png',dpi=150);plt.close(fig)
    lines=['# RAW8 离线预处理结果与使用说明','',
        '本目录为独立派生数据，原始 RAW、采集 JSON、wire 和原有预览未修改。处理了正式白屏实验的 29 帧；每个曝光码使用对应的 3 帧暗场，共 9 帧。此前 RGB 验证及其他场景仍保留作原始证据，不混入这个白屏数据集。','',
        '## 处理定义','',
        '`dark_mean = dark_stack.mean(axis=0, dtype=float64).astype(float32)`',
        '`corrected = raw.astype(float32) - dark_mean`','',
        '输出单位为扣暗后的 DN。负值不截断，也不加偏置；没有亮度归一化、阶跃补偿、白平衡、插值或坏点替换。float32 的小数有正常的浮点舍入，并不改变保留原始 RAW 的要求。',
        '',f"实际保留 {index['negative_samples_retained']} 个负采样，最低 {index['global_minimum_dn']:.3f} DN。它们出现在码 10 组；negative_after_dark_mask 标出其位置。",'',
        '## 数组与分组','',
        '每帧 `frames/<原组名>/frame_XXXX.npz` 包含：',
        '- `corrected_mosaic_dn`：float32，形状 `(640,800)`，仍是 Bayer 马赛克。',
        '- `bggr_planes_dn`：float32，形状 `(4,320,400)`，顺序严格为 **B、G1、G2、R**。',
        '- `raw_zero_mask`、`raw_saturated_mask`、`negative_after_dark_mask`：形状 `(640,800)` 的布尔质量标记，不删除或改写对应采样。','',
        'B=原图偶行偶列，G1=偶行奇列，G2=奇行偶列，R=奇行奇列。两个绿色平面不合并；各平面样本是直接切片，没有 RGB 插值。中央 ROI 在原图为 `y=160:480,x=200:600`，在子平面为 `y=80:240,x=100:300`。','',
        '| 分组 | 帧数 | 曝光码 | 扣暗后 ROI 均值 DN | ROI 均值 CV |','|---|---:|---:|---:|---:|']
    for name,g in groups.items():
        lines.append(f"| {name} | {g['frames']} | {g['exposure_code']} | {g['roi_group_mean_dn']:.5f} | {g['roi_mean_cv_percent']:.5f}% |")
    lines += ['', '前 7 帧和后 13 帧是两个独立分组；后续曝光响应及返回 40 也各自保留，不自动合并。分段是观察到阶跃后的探索性标注，整段 20 帧的稳定性失败结果仍在 dataset.json 中。',
        '', '![预处理概览](preprocessing_summary.png)','',
        '## Python 读取示例','',
        '```python','from pathlib import Path','import json','import numpy as np',
        f'root = Path(r"{portable(out)}")',
        'dataset = json.loads((root / "dataset.json").read_text(encoding="utf-8"))',
        'groups = json.loads((root / "groups.json").read_text(encoding="utf-8"))',
        'paths = groups["repeat40_after_step"]["npz_files"]',
        'with np.load(root / paths[0], allow_pickle=False) as frame:',
        '    mosaic = frame["corrected_mosaic_dn"]',
        '    B, G1, G2, R = frame["bggr_planes_dn"]',
        '    negative = frame["negative_after_dark_mask"]',
        '    roi_B = B[80:240, 100:300]',
        '# 保持 float32 和原有符号；不要转成 uint8 或把负值裁成 0。',
        '```','',
        '若同曝光同亮度分组需要均值，可只堆叠该组的 `bggr_planes_dn` 再对帧轴求平均；不要把前后两个亮度平台或不同曝光码混合为同一照明参考。','',
        '## 元数据、质量与追溯','',
        '- `dataset.json` 为总索引；`groups.json` 为五个分组的文件列表和统计。',
        '- 每帧 JSON 含原始 RAW/JSON 的路径与 SHA、暗场引用、BGGR 坐标映射、曝光码和质量标记。',
        '- `dark_references/code_XXXX/dark_reference.npz` 含实际使用的平均暗场、四平面暗场、样本标准差及零值计数。',
        '- `provenance` 保留此前 Bayer 验证、稳定性分析及不重采决定。',
        '- `input_manifest.json` 与 `source_preservation.json` 证明处理前后原始文件散列相同；`output_manifest.json` 记录派生文件散列。','',
        '质量标记是分析信息，不等于自动拒绝像素。全体帧的输入完整性、Bayer 来源和暗场匹配均须通过才处理；阶跃边界、原始零值/饱和及负值单独记录。暗场零端截断、仅 3 帧暗场、温度与物理曝光单位未标定等限制保留。本结果可用于后续离线处理接口，不代表已完成 PSF 标定。','',
        '复现脚本：`tools/preprocess_raw8.py`；独立数值核验：`tools/verify_preprocessed_raw8.py`。输出目录须是新目录，现有结果不会被覆盖。']
    (out/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
