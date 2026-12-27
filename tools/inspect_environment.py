"""Read-only host inventory and optional UART listening; never flashes or resets."""
import argparse
import datetime as dt
import hashlib
import json
import platform
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import serial
from serial.tools import list_ports

from camera_identity import ARCHIVE_CAMERA, matches_rom, require_camera

ROOT = Path(__file__).resolve().parents[1]
USER = Path.home()
CLI = USER / 'AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
CLI = Path(os.environ.get('ARDUINO_CLI') or shutil.which('arduino-cli') or CLI)
ESPTOOL = USER / 'AppData/Local/Arduino15/packages/esp32/tools/esptool_py/5.3.1/esptool.exe'
ORIGINAL = ROOT / 'firmware/Raw8Probe'


ESPTOOL = Path(os.environ.get('ESPTOOL') or ESPTOOL)

def run(args):
    result = subprocess.run([str(a) for a in args], capture_output=True, timeout=45)
    return {'command': [str(a) for a in args], 'returncode': result.returncode,
            'stdout': result.stdout.decode('utf-8', 'replace'),
            'stderr': result.stderr.decode('utf-8', 'replace')}


def inventory():
    ports = [{'port': p.device, 'description': p.description, 'hwid': p.hwid,
              'vid': p.vid, 'pid': p.pid, 'serial_number': p.serial_number}
             for p in list_ports.comports()]
    refs = {}
    for name in ('esp32-camera', 'esp-video-components'):
        folder = ROOT / 'reference' / name
        if (folder / '.git').exists():
            refs[name] = run(['git', '-C', folder, 'rev-parse', 'HEAD'])
    library = USER / 'AppData/Local/Arduino15/packages/esp32/tools/esp32-libs/3.3.12'
    archive = library / 'lib/libespressif__esp32-camera.a'
    return {
        'observed_at': dt.datetime.now().astimezone().isoformat(),
        'os': platform.platform(), 'python': sys.version, 'python_executable': sys.executable,
        'pyserial': serial.__version__, 'serial_ports': ports,
        'usb_serial_candidates': [p for p in ports if p['vid'] is not None],
        'arduino_cli': run([CLI, 'version']) if CLI.exists() else None,
        'installed_core': '3.3.12' if (USER / 'AppData/Local/Arduino15/packages/esp32/hardware/esp32/3.3.12').exists() else None,
        'bundled_versions': (library / 'versions.txt').read_text() if (library / 'versions.txt').exists() else None,
        'bundled_camera_archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest() if archive.exists() else None,
        'reference_commits': refs,
        'project_sketch': str(ORIGINAL),
        'historical_camera_identity': {'model': 'ESP32-D0WDQ6-V3', 'revision': '3.0',
                                       'mac': ARCHIVE_CAMERA, 'flash_bytes': 4194304},
        'historical_identity_is_currently_verified': False,
        'raw8_verified': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--listen', metavar='PORT', help='Listen at 115200 without sending data')
    parser.add_argument('--seconds', type=float, default=10)
    parser.add_argument('--query-classic-esp32', metavar='PORT',
                        help='Read MAC from manually entered ROM bootloader; no reset/stub/write')
    args = parser.parse_args()
    if args.listen and args.query_classic_esp32:
        parser.error('Use only one serial operation at a time')
    selected_port = args.listen or args.query_classic_esp32
    expected_mac = require_camera(parser) if selected_port else None
    report = inventory()
    stamp = dt.datetime.now().strftime('%Y%m%d_%H%M%S')
    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    if selected_port:
        matching = [p for p in report['serial_ports'] if p['port'].casefold() == selected_port.casefold()]
        if not matching or 'BTHENUM' in matching[0]['hwid'].upper():
            parser.error('Port is absent or is Bluetooth; inspect the physical connection first')
    if args.listen:
        if not 0 < args.seconds <= 60:
            parser.error('--seconds must be > 0 and <= 60')
        uart = serial.Serial(port=None, baudrate=115200, timeout=0.2)
        uart.dtr = False
        uart.rts = False
        uart.port = args.listen
        chunks = []
        uart.open()
        try:
            end = time.monotonic() + args.seconds
            while time.monotonic() < end:
                chunk = uart.read(4096)
                if chunk:
                    chunks.append(chunk)
        finally:
            uart.close()
        data = b''.join(chunks)
        binary = evidence / f'uart_{stamp}.bin'
        binary.write_bytes(data)
        binary.with_suffix('.txt').write_text(data.decode('utf-8', 'replace'), encoding='utf-8')
        report['listen'] = {'port': args.listen, 'baud': 115200, 'bytes': len(data),
                            'wire_file': str(binary), 'sha256': hashlib.sha256(data).hexdigest()}
    if args.query_classic_esp32:
        report['rom_read_mac'] = run([ESPTOOL, '--chip', 'esp32', '--port', args.query_classic_esp32,
                                      '--baud', '115200', '--before', 'no-reset', '--after', 'no-reset',
                                      '--no-stub', '--connect-attempts', '2', 'read-mac'])
    target = evidence / f'environment_{stamp}.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(target), 'usb_serial_candidates': report['usb_serial_candidates'],
                      'raw8_verified': False}, ensure_ascii=True, indent=2))
    if 'rom_read_mac' in report:
        result = report['rom_read_mac']
        if result['returncode'] or not matches_rom(result['stdout'], expected_mac):
            print('ROM identity could not be confirmed. Inspect the private local report.')
            return result['returncode'] or 1
        print('ROM model and configured MAC match.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
