"""Offline verification of the curated OV2640 archive or a new RAW8 directory."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import numpy as np
from analyze_raw8 import load_frame
from project_paths import ROOT, local_file

def check(ok, context):
    if not ok:
        raise ValueError(str(context))

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def frame(raw, row=None):
    path = raw.with_suffix('.json')
    image, m, info = load_frame(path)
    check(m['raw_file'] == raw.name, path)
    check(m['sha256'] == info['sha256'] and m['receiver_crc32'] == info['crc32'], raw)
    check(m['camera'] == 'OV2640' and m['sensor_pid'] == 0x26, raw)
    check(image.shape == (640,800) and m['row_stride_bytes'] == 800, raw)
    check(m['href_rising_edges_last_frame'] == 640 and m['pclk_edges_during_href_last_frame'] == 512000, raw)
    check(m['exposure_requested_driver_code'] == m['exposure_readback_code'], path)
    check(m['received_bytes'] == info['file_bytes'] == 512000, raw)
    if row is not None:
        check(info['sha256'] == row['sha256'] and digest(path) == row['metadata_sha256'], path)
        check(int(row['gain_index']) == m['gain_requested_driver_index'] and
              int(row['gain_register']) == m['gain_readback_register'] and
              int(row['exposure_code']) == m['exposure_readback_code'], path)
        check(local_file(row['source']) == raw and ROOT / row['metadata'] == path, raw)
    return image, m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--folder',type=Path,help='Check only RAW/JSON pairs in a fresh acquisition directory')
    args=ap.parse_args()
    if args.folder:
        files = sorted(args.folder.rglob('*.raw'))
        check(files,'No RAW8 data')
        for p in files:
            frame(p)
        print('Verified RAW8 files:',len(files))
        return
    with (ROOT/'index/frames.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    from optics import catalogue, measurement, numeric_hash, rebuild

    with (ROOT/'index/references.csv').open(encoding='utf-8-sig',newline='') as f:
        refs = list(csv.DictReader(f))
    index = catalogue()
    frames = index['frames']
    kernels = index['psfs']
    backgrounds = index['backgrounds']
    inventory = {r['raw']: r for r in rows + refs}
    paths = {ROOT / p for p in inventory}
    stored = {p for p in (ROOT/'data').rglob('*.raw') if 'inbox' not in p.parts}
    meta = {p for p in (ROOT/'data').rglob('*.json') if 'inbox' not in p.parts}
    check(stored == paths, stored.symmetric_difference(paths))
    check(meta == {p.with_suffix('.json') for p in stored}, 'Unexpected RAW/JSON pairing')
    check(len(rows) == 94 and len(inventory) == len(rows)+len(refs), 'Archive count or duplicate path')
    check(len({r['sha256'] for r in inventory.values()}) == len(inventory), 'Repeated RAW content')
    check([r['id'] for r in rows] == list(frames) == [f'{i:03d}' for i in range(1,95)], 'IDs')
    for raw,r in inventory.items():
        _, m = frame(ROOT/raw,r)
        check(m.get('mac')=='camera-01' and m.get('host_received_at') is None and
              'host_port' not in m and not r['time'], 'Unexpected private metadata in '+raw)
        check(int(r['frame_id']) == m['frame_id'] and r['crc32'] == m['receiver_crc32'], raw)
    counts = Counter(r['category'] for r in rows)
    check(counts=={'01_Point':35,'02_Letters':39,'03_Shapes':20},counts)
    kinds = Counter(r['kind'] for r in refs)
    check(kinds=={'background/psf':52,'background/scene':20,'calibration':23,'companion':4}, kinds)
    catalog_paths = {r['raw'] for r in rows}
    def codes(files):
        return {int(inventory[p]['exposure_code']) for p in files}
    for key,bg in backgrounds.items():
        files = bg['files']
        check(codes(files) == {bg['exposure']} and len(set(files)) == len(files), key)
        check(all('/background/' in p for p in files), key)
        catalog_paths.update(files)
    saved = set((ROOT/'data').rglob('psf/*.npy'))
    check(len(kernels)==34 and saved=={ROOT/k['file'] for k in kernels.values()}, 'PSF inventory')
    for key,k in kernels.items():
        p = ROOT/k['file']
        check(digest(p)==k['sha256'], p)
        check(codes(k['points']) == {k['exposure']}, key)
        check(all('/point/' in f or '/calibration/' in f for f in k['points']), key)
        check(len(k['points']) == len(set(k['points'])), key)
        if k['background']:
            check(backgrounds[k['background']]['exposure'] == k['exposure'], key)
        catalog_paths.update(k['points'])
        h = np.load(p,allow_pickle=False)
        check(h.shape==(320,400) and np.isfinite(h).all(), p)
        check(np.array_equal(h,rebuild(index,key)), p)
        if k['mode'].endswith('sum1'):
            check(abs(h.sum()-1)<1e-12, p)
    check(set(index['setups'])=={a['setup'] for a in frames.values()},'Setup mismatch')
    used_bg = {k['background'] for k in kernels.values()}
    used_psfs = set()
    measured = 0
    for row in rows:
        i = row['id']
        a = frames[i]
        check(a['id']==i and a['raw']==row['raw'] and a['setup']==Path(row['raw']).parts[1], i)
        check(a['exposure']==int(row['exposure_code']),i)
        check(set(a['psf']) <= kernels.keys(),i)
        used_psfs.update(a['psf'])
        used_bg.add(a['background'])
        catalog_paths.update(a['companion'])
        if a['background']:
            match = backgrounds[a['background']]['exposure'] == a['exposure']
            check(match == (i not in {'085','086','087'}), i)
        if a['kind']=='measurement':
            check(codes([a['raw']]+a['companion']) == {a['exposure']},i)
            check(numeric_hash(measurement(index,i))==a['measurement_sha256_f64le'],i)
            measured += 1
        elif a['kind']=='calibration':
            k = kernels[a['psf'][0]]
            check(a['raw'] in k['points'] and a['background']==k['background'], i)
        else:
            check(i=='088' and not a['psf'] and a['background'] is None, i)
    check(used_psfs == kernels.keys() and used_bg-{None} == backgrounds.keys(),'Unused reference')
    check(catalog_paths == set(inventory), 'Unlinked file')
    check(measured == 59, 'Unexpected scene measurement count')
    for i in range(1,28):
        key = f'P{i:02d}'
        point = frames[f'{i+4:03d}']
        letter = frames[f'{i+39:03d}']
        check(point['psf']==[key] and point['background']=='Black_'+key,key)
        check(key in point['raw'] and key in letter['raw'],key)
        check(letter['psf']==['h0','h1'] and letter['background']=='Cross6',key)
    check(frames['089']['dictionary']==[f'P{i:02d}' for i in range(1,28)], 'Dictionary')
    check({i for i,a in frames.items() if not a['background']} == {'033','073','088','090'}, 'Background gaps')
    mapping = json.loads((ROOT/'index/path_map.json').read_text(encoding='utf-8'))
    for old,target in mapping.items():
        check(local_file(old)==ROOT/target and (ROOT/target).is_file(),old)
    print(json.dumps(dict(verified_frames=len(rows), categories=counts, auxiliary_frames=kinds,
                          total_raw=len(inventory), duplicate_payloads=0, groups=len(index['setups']),
                          psfs_recomputed=len(kernels), matched_point_positions=27,
                          signed_psfs=sum(k['mode']=='signed' for k in kernels.values()),
                          normalized_psfs=sum(k['mode'].endswith('sum1') for k in kernels.values()),
                          measurements_verified=measured, no_psf=['088'],
                          no_background=['033','073','088','090'], path_aliases=len(mapping)),indent=2))


if __name__=='__main__':
    main()
