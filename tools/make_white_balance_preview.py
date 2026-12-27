"""Create an explicitly estimated white-balance preview; preserve source data."""
import argparse
import hashlib
import json
from pathlib import Path
from project_paths import local_file

import numpy as np
from PIL import Image, ImageDraw


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display(rgb, white):
    a = np.clip(rgb / white, 0, 1)
    a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    return Image.fromarray(np.rint(a * 255).astype(np.uint8))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('interpolation_metadata', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--min-max-dn', type=float, default=12)
    p.add_argument('--max-max-dn', type=float, default=45)
    p.add_argument('--min-channel-dn', type=float, default=2)
    p.add_argument('--saturation-threshold', type=float, default=.9)
    args = p.parse_args()
    imeta = json.loads(args.interpolation_metadata.read_text(encoding='utf-8'))
    source_meta = local_file(imeta['source_metadata'])
    meta = json.loads(source_meta.read_text(encoding='utf-8'))
    raw_path = source_meta.with_suffix('.raw')
    linear_path = args.interpolation_metadata.parent / imeta['linear_array']
    sources = [args.interpolation_metadata, source_meta, raw_path, linear_path]
    hashes = {str(x.resolve()): sha(x) for x in sources}
    if sha(raw_path) != imeta['source_raw_sha256']:
        raise ValueError('RAW SHA256 does not match interpolation provenance')
    if imeta['bayer_pattern'] != 'BGGR' or imeta['white_balance']:
        raise ValueError('Expected unbalanced, verified BGGR interpolation')
    a = np.load(linear_path, allow_pickle=False)
    if a.shape != (meta['height'], meta['width'], 3) or not np.isfinite(a).all():
        raise ValueError('Unexpected RGB shape or nonfinite samples')
    high, low = a.max(axis=2), a.min(axis=2)
    saturation = np.divide(high - low, high, out=np.zeros_like(high), where=high > 0)
    mask = ((high >= args.min_max_dn) & (high <= args.max_max_dn)
            & (low >= args.min_channel_dn) & (saturation < args.saturation_threshold))
    if mask.sum() < 1000:
        raise ValueError('Insufficient midtone samples to estimate white balance')
    means = a[mask].mean(axis=0, dtype=np.float64)
    gains = (means[1] / means).astype(np.float32)
    corrected = a * gains
    # Keep all floating point values, including values exceeding 255.
    # Clipping is restricted to separately saved display PNGs.
    white = max(float(np.percentile(corrected, 99.5)), 1.)
    args.out.mkdir(parents=True, exist_ok=False)
    before = display(a, white)
    after = display(corrected, white)
    before.save(args.out / 'before_same_display.png')
    after.save(args.out / 'estimated_white_balance.png')
    np.save(args.out / 'estimated_white_balance_linear_dn.npy', corrected, allow_pickle=False)
    Image.fromarray(mask.astype(np.uint8) * 255).save(args.out / 'estimation_sample_mask.png')
    h, w = a.shape[:2]
    panel = Image.new('RGB', (2 * w, h + 36), (22, 22, 22))
    panel.paste(before, (0, 36))
    panel.paste(after, (w, 36))
    draw = ImageDraw.Draw(panel)
    draw.text((10, 10), 'Before: no white balance', fill='white')
    draw.text((w + 10, 10), 'After: estimated WB / same display curve', fill='white')
    panel.save(args.out / 'before_after.png')
    raw = np.fromfile(raw_path, dtype=np.uint8).reshape(h, w)
    Image.fromarray(raw).save(args.out / 'raw_grayscale_unscaled.png')
    # Verify saved multiplication and source preservation, without pretending
    # scene statistics can establish correct colorimetry or a noise variance.
    saved = np.load(args.out / 'estimated_white_balance_linear_dn.npy', allow_pickle=False)
    preserved = all(sha(Path(path)) == value for path, value in hashes.items())
    exact = bool(np.array_equal(saved, a * gains))
    if not preserved or not exact:
        raise AssertionError('Source preservation or saved multiplication failed')
    report = {
        'source_metadata': str(source_meta.resolve()), 'source_sha256': hashes,
        'bayer_pattern': 'BGGR', 'exposure_code': meta['exposure_requested_driver_code'],
        'method': 'Float32 channel gains from filtered gray-world estimate, G fixed to 1',
        'reference': 'https://docs.opencv.org/4.10.0/d7/d71/classcv_1_1xphoto_1_1GrayworldWB.html',
        'implementation': 'NumPy float processing, inspired by gray-world; additional DN filters',
        'selection': {'min_max_dn': args.min_max_dn, 'max_max_dn': args.max_max_dn,
                      'min_channel_dn': args.min_channel_dn,
                      'saturation_threshold': args.saturation_threshold,
                      'saturation_definition': '(max(R,G,B)-min(R,G,B))/max(R,G,B)',
                      'selected_pixel_count': int(mask.sum())},
        'channel_order': ['R', 'G', 'B'], 'selected_mean_before_dn': means.tolist(),
        'gains_rgb': gains.tolist(),
        'selected_mean_after_dn': corrected[mask].mean(axis=0, dtype=np.float64).tolist(),
        'display_common_white_dn': white, 'display_transfer': 'common scalar then sRGB transfer',
        'display_channel_clip_fraction_before': (a >= white).mean(axis=(0, 1)).tolist(),
        'display_channel_clip_fraction_after': (corrected >= white).mean(axis=(0, 1)).tolist(),
        'raw_zero_fraction': float((raw == 0).mean()),
        'raw_saturated_fraction': float((raw == 255).mean()),
        'noise_amplitude_gain_rgb': gains.tolist(),
        'noise_caveat': 'Gain scales both signal and existing noise; no temporal noise measurement here',
        'dark_subtraction': False, 'denoising': False, 'color_matrix': False,
        'color_calibration_verified': False, 'estimated_white_balance_only': True,
        'source_files_unchanged': preserved, 'saved_float_multiplication_exact': exact,
        'limitations': [
            'Gray-world assumes selected scene averages are neutral; current scene has no verified gray card.',
            'Existing camera black clipping, CFA noise and captured saturation cannot be recovered by WB.',
            'This scene estimate must not be treated as fixed photometric calibration for DiffuserCam.',
            'No matched current-exposure dark subtraction or camera-to-sRGB color matrix applied.'
        ]
    }
    (args.out / 'white_balance.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (args.out / 'README.txt').write_text(
        'Estimated white balance preview / 估计白平衡预览\n\n'
        'before_after.png：左侧未白平衡，右侧估计白平衡；共用显示曲线。\n'
        'estimated_white_balance.png：白平衡后预览，不代表准确颜色标定。\n'
        'raw_grayscale_unscaled.png：原始采样值直接映射 0..255，不做白平衡。\n'
        'estimated_white_balance_linear_dn.npy：RGB 浮点结果，未截断，不是传感器 RAW。\n'
        'estimation_sample_mask.png：白平衡估计采用的像素。\n'
        'white_balance.json：增益、筛选规则、源文件哈希和验证结果。\n\n'
        '本次只在电脑端线性 RGB 上乘通道增益。RAW、采集 JSON、原插值数组均保留不变。\n'
        '红蓝信号及噪声会同时放大；没有降噪，也没有恢复已饱和或截黑的信息。\n'
        '准确白平衡需要同一照明下未饱和的中性灰/白参考物，先匹配扣暗再估计固定通道增益。\n'
        '准确颜色还需要颜色标定；本次没有做颜色矩阵。DiffuserCam 标定继续使用原始/扣暗四子平面。\n',
        encoding='utf-8')
    print(json.dumps({'out': str(args.out.resolve()), 'gains_rgb': gains.tolist(),
                      'selected_pixels': int(mask.sum()), 'source_files_unchanged': preserved,
                      'saved_float_multiplication_exact': exact}, indent=2))


if __name__ == '__main__':
    main()
