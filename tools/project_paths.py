"""Resolve portable frame IDs and local paths independently of the checkout name."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

@lru_cache(maxsize=1)
def _paths():
    return json.loads((ROOT / 'index/path_map.json').read_text(encoding='utf-8'))

def local_file(value):
    """Recognize published source aliases and preserve local paths for new sessions."""
    tail = str(value).replace(chr(92), '/')
    if not tail.startswith(('runs/', 'data/', 'captures/', 'evidence/', 'positions/', 'backup/', 'build/')):
        return Path(value)
    if '..' in Path(tail).parts or Path(tail).anchor:
        raise ValueError('Unexpected path in record: ' + value)
    mapping = _paths()
    if tail in mapping:
        return ROOT / mapping[tail]
    name = '/'.join(tail.split('/')[:2])
    if name in mapping:
        return ROOT / mapping[name] / tail[len(name)+1:]
    if tail.startswith(('captures/', 'positions/')):
        raise FileNotFoundError('No local measurement for ' + tail)
    return ROOT / tail

def frame_metadata(directory):
    """Support frame_0000, frame and labeled RAW8 records, ignoring session JSON."""
    for raw in sorted(Path(directory).glob('*.raw')):
        item = raw.with_suffix('.json')
        if not item.is_file():
            raise FileNotFoundError(item)
        yield item


def bayer_config(report):
    """Read the sensor configuration, or an explicit measurement in a new report."""
    if 'reference_config' in report:
        return report['reference_config']
    source = local_file(report['groups']['red'][0]['file'])
    return json.loads(source.read_text(encoding='utf-8-sig'))
