"""Identify, back up and program only the known classic ESP32-CAM through the XIAO bridge."""
import argparse
import datetime as dt
import hashlib
import json
import struct
import subprocess
from pathlib import Path
from project_paths import local_file

from inspect_environment import ESPTOOL, ROOT
from camera_identity import matches_camera, matches_rom, require_camera


def invoke(args, log, timeout=90):
    command = [str(ESPTOOL)] + [str(x) for x in args]
    print('esptool stage: ' + ' '.join(command[-4:]), flush=True)
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    log.write(result.stdout)
    log.flush()
    if result.returncode:
        print(result.stdout.decode('utf-8', 'replace')[-4000:], flush=True)
        raise RuntimeError(f'esptool exit={result.returncode}; complete log retained')
    return result.stdout.decode('utf-8', 'replace')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True)
    parser.add_argument('--action', choices=['identify', 'backup', 'flash'], default='identify')
    parser.add_argument('--firmware', type=Path, default=ROOT / 'build/raw8/Raw8Probe.ino.bin')
    parser.add_argument('--reuse-backup-record', type=Path,
                        help='Reuse a verified full backup from this experiment, checking identity and SHA-256')
    args = parser.parse_args()
    expected_mac = require_camera(parser)
    prefix = ['--chip', 'esp32', '--port', args.port, '--baud', '115200',
              '--before', 'no-reset', '--after', 'no-reset', '--connect-attempts', '2']
    stamp = dt.datetime.now().strftime('%Y%m%d_%H%M%S')
    report = {'port': args.port, 'action': args.action, 'expected_mac': expected_mac,
              'success': False, 'bridge_flashed': False}
    path = ROOT / 'evidence' / f'program_{stamp}'
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.with_suffix('.log').open('xb') as log:
            identity = invoke(prefix + ['--no-stub', 'read-mac'], log)
            if not matches_rom(identity, expected_mac):
                raise RuntimeError('Target identity mismatch; no flash writes performed')
            report['target_identity'] = identity
            print('Verified camera model and configured MAC.', flush=True)
            if args.action in ('backup', 'flash'):
                if args.reuse_backup_record:
                    previous = json.loads(args.reuse_backup_record.read_text(encoding='utf-8-sig'))
                    if (not matches_camera(previous.get('expected_mac'), expected_mac)
                            or not matches_rom(previous.get('target_identity', ''), expected_mac)):
                        raise RuntimeError('Backup record identity is not the camera')
                    backup = local_file(previous['backup']['path'])
                    contents = backup.read_bytes()
                    if hashlib.sha256(contents).hexdigest() != previous['backup']['sha256']:
                        raise RuntimeError('Existing full backup hash does not match its record')
                    report['reused_backup_record'] = str(args.reuse_backup_record.resolve())
                else:
                    backup = ROOT / 'backup' / f'camera_current_{stamp}.bin'
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    # Stub is loaded to RAM for flash read support; no reset, erase, or non-camera programming.
                    invoke(prefix + ['read-flash', '0', '0x400000', backup], log, timeout=1500)
                    contents = backup.read_bytes()
                if len(contents) != 4194304:
                    raise RuntimeError('Incomplete current flash backup; refusing to program')
                report['backup'] = {'path': str(backup), 'bytes': len(contents),
                                    'sha256': hashlib.sha256(contents).hexdigest()}
                print('Verified existing 4 MiB backup.' if args.reuse_backup_record else 'Current 4 MiB flash backup complete.', flush=True)
                if args.action == 'flash':
                    firmware = args.firmware.read_bytes()
                    if len(firmware) < 24 or firmware[0] != 0xe9 or struct.unpack_from('<H', firmware, 12)[0] != 0:
                        raise RuntimeError('Firmware is not a classic ESP32 application image')
                    entries = []
                    md5_valid = False
                    for off in range(0x8000, 0x8c00, 32):
                        entry = contents[off:off + 32]
                        magic, kind, subtype, start, size = struct.unpack_from('<HBBII', entry)
                        if magic == 0xebeb:
                            md5_valid = hashlib.md5(contents[0x8000:off]).digest() == entry[16:32]
                            break
                        if magic != 0x50aa:
                            break
                        entries.append({'type': kind, 'subtype': subtype, 'offset': start, 'size': size})
                    app = [e for e in entries if e['type'] == 0 and e['offset'] == 0x10000]
                    if not md5_valid or len(app) != 1 or app[0]['subtype'] != 0x10 or len(firmware) > app[0]['size']:
                        raise RuntimeError('Existing app partition is invalid or cannot contain the application')
                    expected_table = ROOT / 'build/raw8/Raw8Probe.ino.partitions.bin'
                    if contents[0x8000:0x8c00] != expected_table.read_bytes():
                        raise RuntimeError('Firmware project partition table differs from the verified camera backup')
                    current_table = path.with_suffix('.partitions.bin')
                    invoke(prefix + ['read-flash', '0x8000', '0xc00', current_table], log, timeout=120)
                    if current_table.read_bytes() != contents[0x8000:0x8c00]:
                        raise RuntimeError('Current device partition table changed since the full backup')
                    report['live_partition_table_matches_backup'] = True
                    report['partition_entries'] = entries
                    report['firmware'] = {'path': str(args.firmware), 'bytes': len(firmware),
                                          'sha256': hashlib.sha256(firmware).hexdigest(), 'offset': 0x10000}
                    output = invoke(prefix + ['write-flash', '0x10000', args.firmware], log, timeout=900)
                    if 'Hash of data verified' not in output:
                        raise RuntimeError('Missing esptool hash verification evidence')
                    report['flash_hash_verified'] = True
                    print('Application programmed at 0x10000 and hash verified; camera remains in bootloader.', flush=True)
            report['success'] = True
    except Exception as exc:
        report['error'] = str(exc)
        print('ERROR: ' + str(exc), flush=True)
    finally:
        path.with_suffix('.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
