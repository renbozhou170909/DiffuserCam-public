"""Create a uniform white screen-drive image for repeatability measurements."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageCms


def main():
    root = Path(__file__).resolve().parents[1]
    target = root / 'runs/targets/white.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    Image.new('RGB', (1080, 1920), (255, 255, 255)).save(target, icc_profile=profile)
    with Image.open(target) as image:
        image.load()
        assert image.mode == 'RGB' and image.size == (1080, 1920)
        assert image.getextrema() == ((255, 255), (255, 255), (255, 255))
    record = {'file': target.name, 'size': [1080, 1920], 'rgb_8bit': [255, 255, 255],
              'color_space': 'sRGB', 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
              'uniform_pixel_values_verified': True,
              'purpose': 'fixed phone display target for repeatability and exposure-code response',
              'limitations': 'Uniform digital pixel values do not establish calibrated spatial luminance or spectral radiance of the physical phone display.'}
    target.with_suffix('.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
