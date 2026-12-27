"""Validate actual dark RAW8 groups and summarize censored dark statistics.

No exposure-time calibration or unbiased read-noise claim is made.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from project_paths import frame_metadata

import numpy as np
from PIL import Image
from analyze_raw8 import load_frame
from characterize import read_group


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('groups', nargs='+', type=Path)
    p.add_argument('--out', type=Path, required=True, help='New report directory')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    entries, arrays, all_meta, configs = [], [], [], []
    window_keys = ['0x0112','0x0117','0x0118','0x0119','0x011a','0x0132',
                   '0x0050','0x0051','0x0052','0x0053','0x0054','0x0055',
                   '0x005a','0x005b','0x005c','0x00da']
    for folder in args.groups:
        stack, stats = read_group(folder)
        arrays.append(stack)
        paths = list(frame_metadata(folder))
        frames = []
        preview_dir = args.out / ('preview_' + folder.name)
        preview_dir.mkdir(exist_ok=True)
        for path in paths:
            raw, meta, info = load_frame(path)
            all_meta.append(meta)
            regs = meta['registers_bank_address']
            receiver = meta.get('receiver', {})
            errors_zero = all(receiver.get(k) == 0 for k in ('event_overflows','fb_overflows','short_frames'))
            sccb_zero = all(meta.get(k) == 0 for k in ('sccb_read_errors_since_boot','sccb_write_errors_since_boot'))
            geometry_ok = (meta.get('geometry_matches_requested') is True and
                           meta.get('href_rising_edges_last_frame') == meta['height'] and
                           meta.get('pclk_edges_during_href_last_frame') == meta['width']*meta['height'])
            controls_ok = (meta.get('fixed_controls_match_requested') is True and
                           not regs['0x0113'] & 5 and meta['gain_readback_register'] == 0)
            sha_ok = info['sha256'] == meta.get('sha256')
            crc_ok = info['crc32'] == meta.get('receiver_crc32') == meta.get('sender_crc32')
            frames.append({'metadata': str(path.resolve()), 'frame_id': meta['frame_id'],
                           'sender_crc32': meta['sender_crc32'], 'sha256': info['sha256'],
                           'layout_crc_sha_pass': sha_ok and crc_ok,
                           'independent_geometry_pass': geometry_ok, 'fixed_controls_pass': controls_ok,
                           'receiver_errors_zero': errors_zero, 'sccb_errors_zero': sccb_zero,
                           'sensor_frame_timestamp_us': meta['sensor_frame_timestamp_us'],
                           'host_received_at': meta['host_received_at']})
            config = (meta['mac'],meta['firmware'],meta['camera_driver_commit'],meta['sensor_reference_commit'],
                      meta['width'],meta['height'],meta['row_stride_bytes'],meta['xclk_hz'],
                      meta['gain_readback_register'],regs['0x0111'],regs['0x00d3'],regs['0x0104'] & ~3,
                      tuple(regs.get(k) for k in window_keys))
            configs.append(config)
            target = preview_dir / (path.stem + '_raw8_grayscale_unscaled.png')
            if target.exists():
                if not np.array_equal(np.asarray(Image.open(target)), raw):
                    raise ValueError('Existing grayscale preview differs from RAW')
            else:
                Image.fromarray(raw).save(target)
            if not np.array_equal(np.asarray(Image.open(target)), raw):
                raise ValueError('Grayscale PNG roundtrip differs from RAW')
        stats['frames_detail'] = frames
        ids = [f['frame_id'] for f in frames]
        stats['sequence_contiguous'] = all(b == a+1 for a,b in zip(ids, ids[1:]))
        stats['all_frame_checks_pass'] = all(all(f[k] for k in ('layout_crc_sha_pass','independent_geometry_pass',
            'fixed_controls_pass','receiver_errors_zero','sccb_errors_zero')) for f in frames)
        stats['at_least_three_frames'] = len(frames) >= 3
        stats['samples_above_16_dn'] = int(np.sum(stack > 16))
        stats['identity_grayscale_previews'] = str(preview_dir.resolve())
        means = stack.mean(axis=0)
        top = np.argsort(means.ravel())[-8:][::-1]
        stats['highest_mean_dark_samples_for_inspection'] = [
            {'x':int(i%means.shape[1]), 'y':int(i//means.shape[1]),
             'values_dn':stack[:,i//means.shape[1],i%means.shape[1]].astype(int).tolist()}
            for i in top]
        entries.append(stats)
    ids = [m['frame_id'] for m in all_meta]
    times = [m['sensor_frame_timestamp_us'] for m in all_meta]
    report = {'generated_at': dt.datetime.now().astimezone().isoformat(),
              'analysis_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'numpy_version': np.__version__,
              'groups': entries, 'total_frames': len(all_meta),
              'same_device_gain_clock_window_orientation': len(set(configs)) == 1,
              'global_frame_ids_contiguous': all(b == a+1 for a,b in zip(ids, ids[1:])),
              'sensor_frame_timestamps_increase': all(b > a for a,b in zip(times,times[1:])),
              'all_groups_pass_integrity': all(s['all_frame_checks_pass'] for s in entries),
              'all_groups_have_three_frames': all(s['at_least_three_frames'] for s in entries),
              'exposure_units': 'unverified sensor register code; not microseconds',
              'dark_occlusion': 'user confirmed opaque lens coverage; not independently measured optically',
              'bayer_proof': 'Dark frames alone cannot prove CFA. Prior RGB/dark verification is a separate report.',
              'limitations': ['Zero-clipped samples censor the dark distribution; temporal standard deviation is not unbiased read noise.',
                             'Three samples per setting do not establish long-term stability or thermal equilibrium.',
                             'Bright dark pixels are retained as measured; no bad-pixel correction or classification is applied.',
                             'No illuminated response data or physical exposure-time calibration is supplied by this dark batch.',
                             'Nine dark frames do not satisfy the separate continuous 20-frame test.'],
              'suitable_for_psf_calibration': 'not established by this dark batch'}
    (args.out/'dark_batch.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    # Plots show absolute measured DN, not independently stretched camera images.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(entries),2,figsize=(11,3.1*len(entries)),squeeze=False)
    for row, (stats, stack) in enumerate(zip(entries, arrays)):
        code = stats['controls_exposure_gain_clkrc_dvp_reg04'][0]
        axes[row,0].plot(np.arange(1,len(stack)+1),stats['frame_means_dn'],'o-')
        axes[row,0].set(title=f'Exposure register code {code}: dark frame mean',xlabel='Frame within group',ylabel='Mean DN')
        axes[row,0].grid(alpha=.25)
        for y,x in ((0,0),(0,1),(1,0),(1,1)):
            hist=np.bincount(stack[:,y::2,x::2].astype(np.uint8).ravel(),minlength=256)
            axes[row,1].plot(np.arange(17),hist[:17]/hist.sum(),'.-',label=f'parity {y}{x}')
        axes[row,1].set(title='Dark histogram (DN 0..16 shown; full data retained)',xlabel='RAW digital number',ylabel='Sample fraction')
        axes[row,1].legend(fontsize=8);axes[row,1].grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(args.out/'dark_statistics.png',dpi=160)
    plt.close(fig)
    lines=['# 暗场采集报告','',f"生成时间：{report['generated_at']}",'',
           '| 曝光寄存器码 | 帧数 | 逐帧均值 DN | 帧均值标准差 DN | 零值比例 | 最大 DN |',
           '|---|---:|---|---:|---:|---:|']
    for s in entries:
        code=s['controls_exposure_gain_clkrc_dvp_reg04'][0]
        std=s['frame_mean_std_dn']
        lines.append(f"| {code} | {s['frames']} | {', '.join(f'{m:.5f}' for m in s['frame_means_dn'])} | {std:.5f} | {s['zero_fraction']:.2%} | {s['maximum_dn']} |")
    lines += ['',f"总计 {len(all_meta)} 帧；所有帧完整性检查通过：{report['all_groups_pass_integrity']}；设备/增益/时钟/窗口/翻转一致：{report['same_device_gain_clock_window_orientation']}。",
              '', '逐帧 CRC、SHA-256、独立行/采样计数、固定控制回读、接收及 SCCB 错误检查见 [dark_batch.json](dark_batch.json)。无拉伸的灰度 PNG 在报告目录的 preview_ 子目录；原始 RAW 与采集 JSON 未修改。',
              '', '![暗场统计](dark_statistics.png)', '',
              '零端截断会使暗场噪声统计偏小，不能据此报告无偏读出噪声。曝光参数仅为寄存器码，尚未确认微秒单位；本批只有暗场，不支持曝光响应线性结论。每档 3 帧也不能替代 20 帧连续性和稳定照明重复测试，尚不能宣布适合 PSF 标定。',
              '', '采集目录：']
    lines += [f"- `{s['directory']}`" for s in entries]
    (args.out/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'report_directory':str(args.out.resolve()),'total_frames':len(all_meta),
                      'integrity_pass':report['all_groups_pass_integrity'],
                      'same_configuration':report['same_device_gain_clock_window_orientation']}))
    return 0 if report['all_groups_pass_integrity'] and report['all_groups_have_three_frames'] and len(set(configs))==1 else 1


if __name__=='__main__':
    raise SystemExit(main())
