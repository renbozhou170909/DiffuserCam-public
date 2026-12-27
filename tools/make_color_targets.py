"""Create exact RGB primary PNG stimuli for the phone display CFA test."""
import hashlib
import json
import zipfile
from pathlib import Path

from PIL import Image, ImageCms

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ROOT / 'runs/targets'


def main():
    TARGETS.mkdir(parents=True, exist_ok=True)
    colors = {'red': (255, 0, 0), 'green': (0, 255, 0), 'blue': (0, 0, 255)}
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    manifest = {'purpose': 'Phone display RGB target for empirical Bayer parity verification',
                'size': [1080, 1920], 'mode': 'RGB', 'color_space': 'sRGB',
                'physical_display_spectrum_or_luminance_calibrated': False, 'images': {}}
    for name, rgb in colors.items():
        path = TARGETS / (name + '.png')
        Image.new('RGB', (1080, 1920), rgb).save(path, icc_profile=profile)
        with Image.open(path) as check:
            check.load()
            assert check.mode == 'RGB' and check.size == (1080, 1920)
            assert check.getextrema() == tuple((v, v) for v in rgb)
        manifest['images'][name] = {'file': path.name, 'rgb_8bit': list(rgb),
                                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                    'uniform_pixel_values_verified': True}
    (TARGETS / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    with zipfile.ZipFile(TARGETS / 'phone_rgb_targets.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in colors:
            archive.write(TARGETS / (name + '.png'), name + '.png')
        archive.write(TARGETS / 'manifest.json', 'manifest.json')
    print(json.dumps({'directory': str(TARGETS), 'verified_uniform_images': list(colors)}, indent=2))


if __name__ == '__main__':
    main()
